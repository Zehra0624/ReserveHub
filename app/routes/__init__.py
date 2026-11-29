from flask import Flask
from app.routes.admin_routes import admin_bp
from app.routes.auth_routes import auth_bp
from app.routes.reservation_routes import reservation_bp
from app.routes.room_routes import room_bp
from app.routes.statistics_routes import statistics_bp


def register_blueprints(app: Flask) -> None:
    """Register all API route blueprints with the Flask application."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(room_bp)
    app.register_blueprint(reservation_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(statistics_bp)
