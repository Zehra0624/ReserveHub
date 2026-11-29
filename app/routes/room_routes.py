from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models import User
from app.services.room_service import (
    check_room_availability,
    create_room,
    delete_room,
    get_room_by_id,
    list_rooms,
    set_room_status,
    update_room,
)
from app.utils.decorators import admin_required
from app.utils.responses import error_response, success_response
from app.utils.validators import parse_json_body, validate_required_fields

room_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")


def _is_admin_request() -> bool:
    """Check if the current request carries a valid administrator JWT."""
    try:
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        if not identity:
            return False
        user = User.query.get(int(identity))
        return bool(user and user.is_active and user.role == "admin")
    except Exception:
        return False


@room_bp.get("")
def get_rooms():
    """List rooms with search, filtering, availability filtering, and pagination."""
    include_inactive = _is_admin_request()
    result = list_rooms(request.args.to_dict(), include_inactive=include_inactive)
    return success_response("Rooms retrieved successfully", data=result, status_code=200)


@room_bp.get("/<int:room_id>")
def get_room(room_id: int):
    """Retrieve a single room's details by ID."""
    room = get_room_by_id(room_id)
    return success_response(
        "Room retrieved successfully",
        data={"room": room.to_dict()},
        status_code=200,
    )


@room_bp.get("/<int:room_id>/availability")
def get_room_availability(room_id: int):
    """Check room availability for a given date and optional time range."""
    date_str = request.args.get("date", "")
    start_time_str = request.args.get("start_time")
    end_time_str = request.args.get("end_time")

    if not date_str:
        return error_response("Query parameter 'date' is required", "MISSING_FIELDS", 400)

    availability = check_room_availability(
        room_id=room_id,
        date_str=date_str,
        start_time_str=start_time_str,
        end_time_str=end_time_str,
    )
    return success_response(
        "Room availability retrieved successfully",
        data=availability,
        status_code=200,
    )


@room_bp.post("")
@admin_required
def create_new_room():
    """Create a new room (admin only)."""
    data, err = parse_json_body()
    if err:
        return error_response(err, "INVALID_JSON", 400)

    required = [
        "room_name",
        "room_number",
        "room_type",
        "location",
        "capacity",
        "opening_time",
        "closing_time",
    ]
    missing = validate_required_fields(data, required)
    if missing:
        return error_response(
            f"Missing required fields: {', '.join(missing)}",
            "MISSING_FIELDS",
            400,
        )

    room = create_room(data)
    return success_response(
        "Room created successfully",
        data={"room": room.to_dict()},
        status_code=201,
    )


@room_bp.put("/<int:room_id>")
@admin_required
def update_existing_room(room_id: int):
    """Update room information (admin only)."""
    data, err = parse_json_body()
    if err:
        return error_response(err, "INVALID_JSON", 400)

    room = update_room(room_id, data)
    return success_response(
        "Room updated successfully",
        data={"room": room.to_dict()},
        status_code=200,
    )


@room_bp.patch("/<int:room_id>/status")
@admin_required
def update_room_status(room_id: int):
    """Activate or deactivate a room (admin only)."""
    data, err = parse_json_body()
    if err:
        return error_response(err, "INVALID_JSON", 400)

    missing = validate_required_fields(data, ["status"])
    if missing:
        return error_response("Missing required field: status", "MISSING_FIELDS", 400)

    room = set_room_status(room_id, data["status"])
    return success_response(
        f"Room status updated to {room.status}",
        data={"room": room.to_dict()},
        status_code=200,
    )


@room_bp.delete("/<int:room_id>")
@admin_required
def remove_room(room_id: int):
    """Delete a room (admin only)."""
    delete_room(room_id)
    return success_response("Room deleted successfully", status_code=200)
