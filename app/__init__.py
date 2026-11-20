import secrets

from flask import Flask

from app.config import Config
from app.database import close_db
from app.metrics import init_metrics
from app.seed_data import seed_database

# Content Security Policy: no inline/third-party scripts may execute (defence in
# depth against stored XSS, VULN-02). Inline *styles* are allowed because the
# templates use style attributes; they cannot run code.
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'; "
    "form-action 'self'; frame-ancestors 'none'"
)


def create_app(config_class=Config):
    """Application factory for the SecDesk HelpDesk."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Fail closed (VULN-05 remediation): never fall back to a hardcoded key.
    if not app.config.get("SECRET_KEY"):
        if app.config.get("TESTING"):
            app.config["SECRET_KEY"] = secrets.token_hex(32)
        else:
            raise RuntimeError(
                "SECRET_KEY is not set. Inject it via the environment "
                "(run 'python scripts/generate_env.py' for local development)."
            )

    init_metrics(app)
    app.teardown_appcontext(close_db)

    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        response.headers["Server"] = "secdesk"
        if response.mimetype == "text/html":
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    from app.routes.auth import auth_bp
    from app.routes.tickets import tickets_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(api_bp)

    seed_database(app.config)
    return app
