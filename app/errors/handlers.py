from flask import Flask
from werkzeug.exceptions import HTTPException
from app.extensions import jwt
from app.models import TokenBlocklist
from app.utils.responses import error_response


class AppError(Exception):
    """Base application exception carrying structured HTTP error metadata."""

    def __init__(
        self,
        message: str,
        error_code: str = "APP_ERROR",
        status_code: int = 400,
        details=None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details


def register_error_handlers(app: Flask) -> None:
    """Register global HTTP, domain, and JWT error handlers on the Flask app."""

    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError):
        return error_response(
            message=exc.message,
            error_code=exc.error_code,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.errorhandler(400)
    def handle_bad_request(exc):
        message = getattr(exc, "description", "Bad request")
        return error_response(message, "BAD_REQUEST", 400)

    @app.errorhandler(404)
    def handle_not_found(exc):
        return error_response("Requested resource was not found", "NOT_FOUND", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(exc):
        return error_response("HTTP method not allowed for this endpoint", "METHOD_NOT_ALLOWED", 405)

    @app.errorhandler(422)
    def handle_unprocessable(exc):
        message = getattr(exc, "description", "Unprocessable entity")
        return error_response(message, "UNPROCESSABLE_ENTITY", 422)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        return error_response(
            exc.description or "HTTP error",
            "HTTP_ERROR",
            exc.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        app.logger.exception("Unhandled server exception: %s", exc)
        return error_response(
            "An unexpected internal server error occurred",
            "INTERNAL_SERVER_ERROR",
            500,
        )

    # JWT error and blocklist callbacks
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload) -> bool:
        jti = jwt_payload.get("jti")
        if not jti:
            return True
        return TokenBlocklist.query.filter_by(jti=jti).first() is not None

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return error_response("Authentication token has expired", "TOKEN_EXPIRED", 401)

    @jwt.invalid_token_loader
    def invalid_token_callback(error_string):
        return error_response("Invalid authentication token", "INVALID_TOKEN", 401)

    @jwt.unauthorized_loader
    def missing_token_callback(error_string):
        return error_response("Authentication token is required", "UNAUTHORIZED", 401)

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return error_response("Authentication token has been revoked", "TOKEN_REVOKED", 401)
