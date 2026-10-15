import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    """Base application configuration."""
    # Fictional secret key for session management (Intentionally hardcoded fallback for pipeline secret scanning demonstration)
    SECRET_KEY = os.getenv("SECRET_KEY", "fictional-helpdesk-session-secret-key-99881122")
    
    # Internal API test key (Fictional sensitive secret for Gitleaks scanning demonstration)
    INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "fictional_token_secops_live_test_7f8a9b0c1d2e")
    
    # Database path
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "helpdesk.db"))
    DATABASE_URL = os.getenv("DATABASE_URL", None)
    
    # Application settings
    APP_NAME = "SecDesk - TEK-UP HelpDesk"
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))
