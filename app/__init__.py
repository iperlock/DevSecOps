from flask import Flask
from app.config import Config
from app.database import close_db, init_db
from app.seed_data import seed_database
from app.metrics import init_metrics
import os

def create_app(config_class=Config):
    """Application factory for HelpDesk ticketing system."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize Prometheus metrics & telemetry hooks
    init_metrics(app)

    # Register database teardown
    app.teardown_appcontext(close_db)

    # Context processor for templates
    @app.context_processor
    def inject_security_state():
        return {
            'security_patched': app.config.get('SECURITY_PATCH_ENABLED', False)
        }

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.tickets import tickets_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(api_bp)

    # Ensure database is initialized and seeded
    with app.app_context():
        db_path = app.config.get('DATABASE_PATH', 'helpdesk.db')
        seed_database(db_path)

    return app
