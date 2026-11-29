from datetime import date, time
from app.errors.handlers import AppError
from app.extensions import db
from app.models import (
    ACTIVE_RESERVATION_STATUSES,
    VALID_RESERVATION_STATUSES,
    Reservation,
    ReservationLog,
    Room,
    User,
)
from app.utils.validators import parse_date, parse_time

VALID_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "Pending": ("Confirmed", "Rejected", "Cancelled"),
    "Confirmed": ("Cancelled", "Completed"),
    "Rejected": (),
    "Cancelled": (),
    "Completed": (),
}


def book_reservation(
    user_id: int,
    room_id: int,
    reservation_date,
    start_time,
    end_time,
    attendees,
    purpose: str,
) -> Reservation:
    """
    Create a new room reservation after validating all business rules.

    Structured into clear sequential checks for white-box testability:
    1. User validation
    2. Room existence
    3. Room active status
    4. Date validation
    5. Time validation
    6. Capacity validation
    7. Operating-hours validation
    8. Reservation overlap checking (with row-level lock)
    9. Successful booking & audit log creation
    """
    # 1. User validation
    user = User.query.get(user_id)
    if not user or not user.is_active:
        raise AppError("Authenticated active user is required", "USER_INVALID", 401)

    # 2. Room existence (acquire row lock to serialize concurrent bookings for this room)
    room = Room.query.filter_by(id=room_id).with_for_update().first()
    if not room:
        raise AppError("Room not found", "ROOM_NOT_FOUND", 404)

    # 3. Room active status
    if room.status != "active":
        raise AppError("Cannot reserve an inactive room", "ROOM_INACTIVE", 422)

    # 4. Date validation
    parsed_date = (
        reservation_date
        if isinstance(reservation_date, date)
        else parse_date(str(reservation_date))
    )
    if not parsed_date:
        raise AppError("Invalid reservation date (expected YYYY-MM-DD)", "INVALID_DATE", 400)
    if parsed_date < date.today():
        raise AppError("Reservation date cannot be in the past", "PAST_DATE", 422)

    # 5. Time validation
    parsed_start = (
        start_time if isinstance(start_time, time) else parse_time(str(start_time))
    )
    parsed_end = end_time if isinstance(end_time, time) else parse_time(str(end_time))
    if not parsed_start or not parsed_end:
        raise AppError("Invalid start_time or end_time (expected HH:MM)", "INVALID_TIME", 400)
    if parsed_start >= parsed_end:
        raise AppError("Start time must be earlier than end time", "INVALID_TIME_RANGE", 400)

    # 6. Capacity validation
    try:
        parsed_attendees = int(attendees)
    except (TypeError, ValueError):
        raise AppError("Attendees must be a valid integer", "INVALID_ATTENDEES", 400)
    if parsed_attendees < 1:
        raise AppError("Attendees must be at least 1", "INVALID_ATTENDEES", 400)
    if parsed_attendees > room.capacity:
        raise AppError(
            f"Attendees ({parsed_attendees}) exceed room capacity ({room.capacity})",
            "CAPACITY_EXCEEDED",
            422,
        )

    if not isinstance(purpose, str) or not purpose.strip():
        raise AppError("Reservation purpose cannot be empty", "INVALID_PURPOSE", 400)

    # 7. Operating-hours validation
    if parsed_start < room.opening_time or parsed_end > room.closing_time:
        raise AppError(
            f"Reservation must fall within room operating hours "
            f"({room.opening_time.strftime('%H:%M')} - {room.closing_time.strftime('%H:%M')})",
            "OUTSIDE_OPERATING_HOURS",
            422,
        )

    # 8. Reservation overlap checking
    overlapping = Reservation.query.filter(
        Reservation.room_id == room.id,
        Reservation.reservation_date == parsed_date,
        Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
        Reservation.start_time < parsed_end,
        Reservation.end_time > parsed_start,
    ).first()
    if overlapping:
        raise AppError(
            "Room is already reserved during this time",
            "RESERVATION_CONFLICT",
            409,
        )

    # 9. Successful booking
    reservation = Reservation(
        user_id=user.id,
        room_id=room.id,
        reservation_date=parsed_date,
        start_time=parsed_start,
        end_time=parsed_end,
        attendees=parsed_attendees,
        purpose=purpose.strip(),
        status="Pending",
    )
    db.session.add(reservation)
    db.session.flush()

    log_entry = ReservationLog(
        reservation_id=reservation.id,
        old_status=None,
        new_status="Pending",
        changed_by=user.id,
        remarks="Reservation created",
    )
    db.session.add(log_entry)
    db.session.commit()
    return reservation


def get_user_reservations(user_id: int, filters: dict) -> dict:
    """List reservations belonging to a specific customer."""
    query = Reservation.query.filter_by(user_id=user_id)

    status = filters.get("status")
    if status:
        if status not in VALID_RESERVATION_STATUSES:
            raise AppError("Invalid reservation status filter", "INVALID_FILTER", 400)
        query = query.filter(Reservation.status == status)

    try:
        page = max(1, int(filters.get("page", 1)))
        per_page = min(100, max(1, int(filters.get("per_page", 10))))
    except ValueError:
        raise AppError("page and per_page must be integers", "INVALID_PAGINATION", 400)

    pagination = query.order_by(
        Reservation.reservation_date.desc(),
        Reservation.start_time.desc(),
    ).paginate(page=page, per_page=per_page, error_out=False)

    return {
        "reservations": [r.to_dict(include_details=True) for r in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_items": pagination.total,
            "total_pages": pagination.pages,
        },
    }


def get_reservation_for_user(reservation_id: int, current_user: User) -> Reservation:
    """Retrieve a reservation if the caller is the owner or an administrator."""
    reservation = Reservation.query.get(reservation_id)
    if not reservation:
        raise AppError("Reservation not found", "RESERVATION_NOT_FOUND", 404)

    if current_user.role != "admin" and reservation.user_id != current_user.id:
        raise AppError(
            "You do not have permission to view this reservation",
            "FORBIDDEN",
            403,
        )
    return reservation


def cancel_reservation(
    reservation_id: int,
    current_user: User,
    remarks: str | None = None,
) -> Reservation:
    """Cancel an eligible reservation (Pending or Confirmed)."""
    reservation = Reservation.query.get(reservation_id)
    if not reservation:
        raise AppError("Reservation not found", "RESERVATION_NOT_FOUND", 404)

    if current_user.role != "admin" and reservation.user_id != current_user.id:
        raise AppError(
            "You can only cancel your own reservations",
            "FORBIDDEN",
            403,
        )

    if "Cancelled" not in VALID_TRANSITIONS.get(reservation.status, ()):
        raise AppError(
            f"Cannot cancel a reservation with status '{reservation.status}'",
            "INVALID_STATUS_TRANSITION",
            422,
        )

    old_status = reservation.status
    reservation.status = "Cancelled"

    log_entry = ReservationLog(
        reservation_id=reservation.id,
        old_status=old_status,
        new_status="Cancelled",
        changed_by=current_user.id,
        remarks=remarks or "Cancelled by user",
    )
    db.session.add(log_entry)
    db.session.commit()
    return reservation


def list_all_reservations(filters: dict) -> dict:
    """Admin: list all reservations with filtering by status, date, room, or customer."""
    query = Reservation.query

    status = filters.get("status")
    if status:
        if status not in VALID_RESERVATION_STATUSES:
            raise AppError("Invalid reservation status filter", "INVALID_FILTER", 400)
        query = query.filter(Reservation.status == status)

    date_str = filters.get("date")
    if date_str:
        parsed_date = parse_date(date_str)
        if not parsed_date:
            raise AppError("Invalid date filter (expected YYYY-MM-DD)", "INVALID_FILTER", 400)
        query = query.filter(Reservation.reservation_date == parsed_date)

    room_id = filters.get("room_id")
    if room_id:
        try:
            query = query.filter(Reservation.room_id == int(room_id))
        except ValueError:
            raise AppError("room_id must be an integer", "INVALID_FILTER", 400)

    user_id = filters.get("user_id")
    if user_id:
        try:
            query = query.filter(Reservation.user_id == int(user_id))
        except ValueError:
            raise AppError("user_id must be an integer", "INVALID_FILTER", 400)

    try:
        page = max(1, int(filters.get("page", 1)))
        per_page = min(100, max(1, int(filters.get("per_page", 10))))
    except ValueError:
        raise AppError("page and per_page must be integers", "INVALID_PAGINATION", 400)

    pagination = query.order_by(
        Reservation.reservation_date.desc(),
        Reservation.start_time.desc(),
    ).paginate(page=page, per_page=per_page, error_out=False)

    return {
        "reservations": [r.to_dict(include_details=True) for r in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_items": pagination.total,
            "total_pages": pagination.pages,
        },
    }


def admin_update_reservation_status(
    reservation_id: int,
    new_status: str,
    admin_user: User,
    remarks: str | None = None,
) -> Reservation:
    """Admin: transition a reservation status (Confirmed, Rejected, Cancelled, Completed)."""
    if new_status not in VALID_RESERVATION_STATUSES:
        raise AppError(
            f"Invalid status. Must be one of: {', '.join(VALID_RESERVATION_STATUSES)}",
            "INVALID_STATUS",
            400,
        )

    reservation = Reservation.query.get(reservation_id)
    if not reservation:
        raise AppError("Reservation not found", "RESERVATION_NOT_FOUND", 404)

    allowed_next = VALID_TRANSITIONS.get(reservation.status, ())
    if new_status not in allowed_next:
        raise AppError(
            f"Invalid status transition from '{reservation.status}' to '{new_status}'",
            "INVALID_STATUS_TRANSITION",
            422,
        )

    # When approving, lock the room and verify no conflicting active reservation exists
    if new_status == "Confirmed":
        Room.query.filter_by(id=reservation.room_id).with_for_update().first()
        conflict = Reservation.query.filter(
            Reservation.id != reservation.id,
            Reservation.room_id == reservation.room_id,
            Reservation.reservation_date == reservation.reservation_date,
            Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
            Reservation.start_time < reservation.end_time,
            Reservation.end_time > reservation.start_time,
        ).first()
        if conflict:
            raise AppError(
                "Cannot approve reservation because it conflicts with another active reservation",
                "RESERVATION_CONFLICT",
                409,
            )

    old_status = reservation.status
    reservation.status = new_status

    log_entry = ReservationLog(
        reservation_id=reservation.id,
        old_status=old_status,
        new_status=new_status,
        changed_by=admin_user.id,
        remarks=remarks or f"Status updated to {new_status} by administrator",
    )
    db.session.add(log_entry)
    db.session.commit()
    return reservation
