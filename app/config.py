import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name, default="false"):
    return os.getenv(name, default).strip().lower() in ("true", "1", "yes")


class Config:
    """Application configuration.

    Remediation of VULN-05 (hardcoded secrets): no secret has a default value in
    source code. SECRET_KEY must be injected at runtime (.env for local dev,
    Docker Compose env, or a Kubernetes Secret). create_app() refuses to start
    without it (fail closed).
    """

    SECRET_KEY = os.getenv("SECRET_KEY")
    INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

    # Database: PostgreSQL when DATABASE_URL is set (Compose / Kubernetes),
    # otherwise a local SQLite file (developer workstation and unit tests).
    DATABASE_URL = os.getenv("DATABASE_URL")
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "helpdesk.db"))

    APP_NAME = os.getenv("APP_NAME", "SecDesk - TEK-UP HelpDesk")
    # Remediation of VULN-04: debug mode is OFF unless explicitly enabled.
    DEBUG = _env_bool("FLASK_DEBUG", "false")
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))

    # Session cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set SESSION_COOKIE_SECURE=true when served over HTTPS (ingress / TLS).
    SESSION_COOKIE_SECURE = _env_bool("SESSION_COOKIE_SECURE", "false")
    PERMANENT_SESSION_LIFETIME = 3600
