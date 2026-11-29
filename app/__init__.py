import os
from flask import Flask
from app.config import config_by_name
from app.errors.handlers import register_error_handlers
from app.extensions import cors, db, jwt, migrate
from app.routes import register_blueprints


def create_app(config_name: str | None = None) -> Flask:
    """Application factory for ReserveHub."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # Import models so SQLAlchemy/Flask-Migrate register all metadata
    from app import models  # noqa: F401

    # Register blueprints and error handlers
    register_blueprints(app)
    register_error_handlers(app)

    @app.get("/api/health")
    def health_check():
        return {
            "success": True,
            "message": "ReserveHub API is running",
            "data": {"status": "healthy"},
        }, 200

    return app
