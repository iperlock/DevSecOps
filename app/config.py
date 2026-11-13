import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    """Base application configuration."""
    # Security patch toggle (Milestone 7 before/after remediation demonstration)
    SECURITY_PATCH_ENABLED = os.getenv("SECURITY_PATCH_ENABLED", "false").lower() in ("true", "1")

    # Fictional secret key for session management (Intentionally hardcoded fallback for pipeline secret scanning demonstration)
    if SECURITY_PATCH_ENABLED:
        SECRET_KEY = os.getenv("SECRET_KEY", "prod-secure-randomly-injected-token-2026")
        INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "")
    else:
        # Pre-remediation exposed fictional test keys
        SECRET_KEY = os.getenv("SECRET_KEY", "fictional-helpdesk-session-secret-key-99881122")
        INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "fictional_token_secops_live_test_7f8a9b0c1d2e")

    # Database configuration (supports SQLite locally or PostgreSQL in container/k8s)
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "helpdesk.db"))
    DATABASE_URL = os.getenv("DATABASE_URL", None)

    # Application settings
    APP_NAME = "SecDesk - TEK-UP HelpDesk"
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))
