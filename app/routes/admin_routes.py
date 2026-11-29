from flask import Blueprint, request
from app.extensions import db
from app.models import ACTIVE_RESERVATION_STATUSES, Reservation, User
from app.services.reservation_service import (
    admin_update_reservation_status,
    list_all_reservations,
)
from app.utils.decorators import admin_required, get_authenticated_user
from app.utils.responses import error_response, success_response
from app.utils.validators import parse_json_body, validate_required_fields

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/reservations")
@admin_required
def admin_list_reservations():
    """List all reservations with optional filters (admin only)."""
    result = list_all_reservations(request.args.to_dict())
    return success_response(
        "All reservations retrieved successfully",
        data=result,
        status_code=200,
    )


@admin_bp.patch("/reservations/<int:reservation_id>/status")
@admin_required
def admin_change_reservation_status(reservation_id: int):
    """Approve, reject, cancel, or complete a reservation (admin only)."""
    admin_user, err = get_authenticated_user()
    if err:
        return err

    data, json_err = parse_json_body()
    if json_err:
        return error_response(json_err, "INVALID_JSON", 400)

    missing = validate_required_fields(data, ["status"])
    if missing:
        return error_response("Missing required field: status", "MISSING_FIELDS", 400)

    reservation = admin_update_reservation_status(
        reservation_id=reservation_id,
        new_status=str(data["status"]).strip(),
        admin_user=admin_user,
        remarks=data.get("remarks"),
    )
    return success_response(
        f"Reservation status updated to {reservation.status}",
        data={
            "reservation_id": reservation.id,
            "status": reservation.status,
            "reservation": reservation.to_dict(include_details=True),
        },
        status_code=200,
    )


@admin_bp.get("/users")
@admin_required
def admin_list_users():
    """List all registered users with optional role and active-status filters."""
    query = User.query

    role = request.args.get("role")
    if role:
        if role not in ("customer", "admin"):
            return error_response("Invalid role filter", "INVALID_FILTER", 400)
        query = query.filter(User.role == role)

    is_active_param = request.args.get("is_active")
    if is_active_param is not None:
        if is_active_param.lower() in ("true", "1"):
            query = query.filter(User.is_active.is_(True))
        elif is_active_param.lower() in ("false", "0"):
            query = query.filter(User.is_active.is_(False))
        else:
            return error_response("is_active must be true or false", "INVALID_FILTER", 400)

    try:
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(100, max(1, int(request.args.get("per_page", 10))))
    except ValueError:
        return error_response("page and per_page must be integers", "INVALID_PAGINATION", 400)

    pagination = query.order_by(User.id.asc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return success_response(
        "Users retrieved successfully",
        data={
            "users": [u.to_dict() for u in pagination.items],
            "pagination": {
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total_items": pagination.total,
                "total_pages": pagination.pages,
            },
        },
        status_code=200,
    )


@admin_bp.get("/users/<int:user_id>")
@admin_required
def admin_get_user(user_id: int):
    """Get details for a specific user (admin only)."""
    user = User.query.get(user_id)
    if not user:
        return error_response("User not found", "USER_NOT_FOUND", 404)
    return success_response(
        "User retrieved successfully",
        data={"user": user.to_dict()},
        status_code=200,
    )


@admin_bp.patch("/users/<int:user_id>/status")
@admin_required
def admin_update_user_status(user_id: int):
    """Activate or deactivate a user account (admin only)."""
    admin_user, err = get_authenticated_user()
    if err:
        return err

    data, json_err = parse_json_body()
    if json_err:
        return error_response(json_err, "INVALID_JSON", 400)

    if "is_active" not in data or not isinstance(data["is_active"], bool):
        return error_response(
            "Field 'is_active' must be a boolean",
            "INVALID_INPUT",
            400,
        )

    user = User.query.get(user_id)
    if not user:
        return error_response("User not found", "USER_NOT_FOUND", 404)

    if user.id == admin_user.id and not data["is_active"]:
        return error_response(
            "Administrators cannot deactivate their own account",
            "SELF_DEACTIVATION_NOT_ALLOWED",
            400,
        )

    user.is_active = data["is_active"]
    db.session.commit()
    state_label = "activated" if user.is_active else "deactivated"
    return success_response(
        f"User account {state_label} successfully",
        data={"user": user.to_dict()},
        status_code=200,
    )


@admin_bp.delete("/users/<int:user_id>")
@admin_required
def admin_delete_user(user_id: int):
    """Delete a user account when permitted (admin only)."""
    admin_user, err = get_authenticated_user()
    if err:
        return err

    user = User.query.get(user_id)
    if not user:
        return error_response("User not found", "USER_NOT_FOUND", 404)

    if user.id == admin_user.id:
        return error_response(
            "Administrators cannot delete their own account",
            "SELF_DELETE_NOT_ALLOWED",
            400,
        )

    active_reservations = Reservation.query.filter(
        Reservation.user_id == user.id,
        Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
    ).count()
    if active_reservations > 0:
        return error_response(
            "Cannot delete user with active reservations",
            "USER_HAS_ACTIVE_RESERVATIONS",
            409,
        )

    db.session.delete(user)
    db.session.commit()
    return success_response("User deleted successfully", status_code=200)
