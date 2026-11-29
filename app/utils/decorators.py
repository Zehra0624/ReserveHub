from functools import wraps
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models import User
from app.utils.responses import error_response


def get_authenticated_user() -> tuple[User | None, tuple | None]:
    """Load the currently authenticated active user from JWT identity."""
    identity = get_jwt_identity()
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None, error_response("Invalid authentication token", "INVALID_TOKEN", 401)

    user = User.query.get(user_id)
    if not user:
        return None, error_response("Authenticated user not found", "USER_NOT_FOUND", 401)
    if not user.is_active:
        return None, error_response("User account is deactivated", "ACCOUNT_INACTIVE", 403)
    return user, None


def active_user_required(fn):
    """Ensure the request has a valid JWT for an active user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user, err = get_authenticated_user()
        if err:
            return err
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    """Ensure the request has a valid JWT belonging to an active administrator."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user, err = get_authenticated_user()
        if err:
            return err
        if user.role != "admin":
            return error_response(
                "Administrator privileges are required for this action",
                "FORBIDDEN",
                403,
            )
        return fn(*args, **kwargs)

    return wrapper
