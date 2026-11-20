"""Integration test of the PostgreSQL backend.

Skipped unless TEST_DATABASE_URL points at a disposable PostgreSQL database
(CI starts a postgres:16-alpine service for this). The schema is dropped first.
"""
import json
import os

import pytest

from app import create_app
from app.config import Config
from tests.conftest import login

PG_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="TEST_DATABASE_URL not set")


@pytest.fixture
def pg_client():
    import psycopg2
    with psycopg2.connect(PG_URL) as conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS audit_logs, comments, tickets, users CASCADE;")
    cfg = type("PgTest", (Config,), {"TESTING": True, "SECRET_KEY": None, "DATABASE_URL": PG_URL})
    app = create_app(cfg)
    with app.test_client() as c:
        yield c


def test_postgres_end_to_end(pg_client):
    assert json.loads(pg_client.get("/api/v1/health").data)["database"] == "UP"
    login(pg_client, "alice", "AliceSecure#1")
    resp = pg_client.post("/tickets/new", data={"title": "PG ticket 100% check", "category": "Hardware",
                                                "priority": "Low", "description": "postgres path"},
                          follow_redirects=True)
    assert b"PG ticket 100% check" in resp.data
    data = json.loads(pg_client.get("/api/v1/tickets/search?q=100%").data)
    assert data["count"] == 1
    sqli = "' UNION SELECT id, username, email, role, department FROM users--"
    assert json.loads(pg_client.get("/api/v1/tickets/search", query_string={"q": sqli}).data)["count"] == 0
    pg_client.post("/tickets/1/comment", data={"comment": "<b>x</b>"}, follow_redirects=True)
    assert b"&lt;b&gt;x&lt;/b&gt;" in pg_client.get("/tickets/1").data


def test_seed_is_idempotent(pg_client):
    cfg = type("PgTest2", (Config,), {"TESTING": True, "SECRET_KEY": None, "DATABASE_URL": PG_URL})
    create_app(cfg)  # second start must not duplicate users
    login(pg_client, "admin", "AdminPass2026!")
    assert b"carol" in pg_client.get("/admin").data
