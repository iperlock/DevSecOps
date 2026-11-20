"""Database access layer.

Two backends behind one small interface:
  * PostgreSQL 16 when DATABASE_URL is set (Docker Compose, Kubernetes).
  * SQLite file otherwise (local development and the unit-test suite).

All application SQL uses '?' placeholders; for PostgreSQL they are translated to
'%s'. Values are ALWAYS passed separately from the SQL text (parameterised
queries), which is the remediation of VULN-01 (SQL injection).
"""
import sqlite3
import time

from flask import g, current_app

try:  # psycopg2 is only needed when DATABASE_URL points at PostgreSQL
    import psycopg2
    import psycopg2.extras
except ImportError:  # pragma: no cover
    psycopg2 = None

SEED_LOCK_ID = 424242  # pg_advisory_lock key: one replica/worker seeds at a time

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    department TEXT DEFAULT 'Engineering',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'Medium',
    status TEXT NOT NULL DEFAULT 'Open',
    description TEXT NOT NULL,
    author_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    assigned_to INTEGER DEFAULT NULL REFERENCES users (id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL REFERENCES tickets (id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    comment TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER DEFAULT NULL,
    action TEXT NOT NULL,
    ip_address TEXT DEFAULT '127.0.0.1',
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

POSTGRES_SCHEMA = (
    SQLITE_SCHEMA
    .replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
)


class _Result:
    """Uniform cursor wrapper (fetchone / fetchall / lastrowid)."""

    def __init__(self, cursor, lastrowid=None):
        self._cursor = cursor
        self.lastrowid = lastrowid if lastrowid is not None else getattr(cursor, "lastrowid", None)

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()


class Database:
    """Thin connection wrapper hiding SQLite / PostgreSQL differences."""

    def __init__(self, raw, kind):
        self.raw = raw
        self.kind = kind

    def execute(self, sql, params=()):
        if self.kind == "sqlite":
            return _Result(self.raw.execute(sql, tuple(params)))

        params = tuple(params)
        # Only escape/translate when values are bound (psycopg2 interpolates then).
        pg_sql = sql.replace("%", "%%").replace("?", "%s") if params else sql
        is_insert = pg_sql.lstrip().upper().startswith("INSERT")
        if is_insert and "RETURNING" not in pg_sql.upper():
            pg_sql = pg_sql.rstrip().rstrip(";") + " RETURNING id"
        cur = self.raw.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute(pg_sql, params or None)
        if is_insert:
            return _Result(cur, lastrowid=cur.fetchone()[0])
        return _Result(cur)

    def executescript(self, script):
        if self.kind == "sqlite":
            self.raw.executescript(script)
        else:
            with self.raw.cursor() as cur:
                cur.execute(script)

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()


def connect(config):
    """Open a new connection from a Flask config mapping."""
    url = config.get("DATABASE_URL")
    if url:
        if psycopg2 is None:
            raise RuntimeError("DATABASE_URL is set but psycopg2 is not installed")
        return Database(psycopg2.connect(url, connect_timeout=5), "postgres")
    raw = sqlite3.connect(config.get("DATABASE_PATH", "helpdesk.db"),
                          detect_types=sqlite3.PARSE_DECLTYPES)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys = ON;")
    return Database(raw, "sqlite")


def connect_with_retry(config, attempts=20, delay=2.0):
    """At container start the database may still be booting: retry briefly."""
    last_error = None
    for _ in range(attempts):
        try:
            return connect(config)
        except Exception as exc:  # noqa: BLE001 - surface the last error below
            last_error = exc
            time.sleep(delay)
    raise RuntimeError(f"Database unreachable after {attempts} attempts: {type(last_error).__name__}")


def get_db():
    """Request-scoped connection."""
    if "db" not in g:
        g.db = connect(current_app.config)
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_schema(db):
    db.executescript(POSTGRES_SCHEMA if db.kind == "postgres" else SQLITE_SCHEMA)
    db.commit()


def acquire_seed_lock(db):
    if db.kind == "postgres":
        db.execute("SELECT pg_advisory_lock(?)", (SEED_LOCK_ID,))


def release_seed_lock(db):
    if db.kind == "postgres":
        db.execute("SELECT pg_advisory_unlock(?)", (SEED_LOCK_ID,))
        db.commit()
