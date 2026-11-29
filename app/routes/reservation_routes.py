from flask import Blueprint, request
from app.services.reservation_service import (
    book_reservation,
    cancel_reservation,
    get_reservation_for_user,
    get_user_reservations,
)
from app.utils.decorators import active_user_required, get_authenticated_user
from app.utils.responses import error_response, success_response
from app.utils.validators import parse_json_body, validate_required_fields

reservation_bp = Blueprint("reservations", __name__, url_prefix="/api/reservations")


@reservation_bp.post("")
@active_user_required
def create_reservation():
    """Create a new room reservation for the authenticated user."""
    user, err = get_authenticated_user()
    if err:
        return err

    data, json_err = parse_json_body()
    if json_err:
        return error_response(json_err, "INVALID_JSON", 400)

    required = [
        "room_id",
        "reservation_date",
        "start_time",
        "end_time",
        "attendees",
        "purpose",
    ]
    missing = validate_required_fields(data, required)
    if missing:
        return error_response(
            f"Missing required fields: {', '.join(missing)}",
            "MISSING_FIELDS",
            400,
        )

    try:
        room_id = int(data["room_id"])
    except (TypeError, ValueError):
        return error_response("room_id must be a valid integer", "INVALID_ROOM_ID", 400)

    reservation = book_reservation(
        user_id=user.id,
        room_id=room_id,
        reservation_date=data["reservation_date"],
        start_time=data["start_time"],
        end_time=data["end_time"],
        attendees=data["attendees"],
        purpose=data["purpose"],
    )

    return success_response(
        "Reservation created successfully",
        data={
            "reservation_id": reservation.id,
            "status": reservation.status,
            "reservation": reservation.to_dict(include_details=True),
        },
        status_code=201,
    )


@reservation_bp.get("")
@active_user_required
def list_my_reservations():
    """List reservations belonging to the authenticated user."""
    user, err = get_authenticated_user()
    if err:
        return err

    result = get_user_reservations(user.id, request.args.to_dict())
    return success_response(
        "Reservations retrieved successfully",
        data=result,
        status_code=200,
    )


@reservation_bp.get("/<int:reservation_id>")
@active_user_required
def get_reservation(reservation_id: int):
    """Retrieve a single reservation with audit logs."""
    user, err = get_authenticated_user()
    if err:
        return err

    reservation = get_reservation_for_user(reservation_id, user)
    data = reservation.to_dict(include_details=True)
    data["logs"] = [log.to_dict() for log in reservation.logs]
    return success_response(
        "Reservation retrieved successfully",
        data={"reservation": data},
        status_code=200,
    )


@reservation_bp.patch("/<int:reservation_id>/cancel")
@active_user_required
def cancel_my_reservation(reservation_id: int):
    """Cancel an eligible reservation."""
    user, err = get_authenticated_user()
    if err:
        return err

    remarks = None
    if request.is_json:
        body = request.get_json(silent=True)
        if isinstance(body, dict):
            remarks = body.get("remarks")

    reservation = cancel_reservation(reservation_id, user, remarks=remarks)
    return success_response(
        "Reservation cancelled successfully",
        data={
            "reservation_id": reservation.id,
            "status": reservation.status,
            "reservation": reservation.to_dict(include_details=True),
        },
        status_code=200,
    )
