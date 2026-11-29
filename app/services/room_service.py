from datetime import date, time
from sqlalchemy import or_
from app.errors.handlers import AppError
from app.extensions import db
from app.models import (
    ACTIVE_RESERVATION_STATUSES,
    VALID_ROOM_STATUSES,
    VALID_ROOM_TYPES,
    Reservation,
    Room,
)
from app.utils.validators import parse_date, parse_time


def _validate_room_fields(
    room_name: str,
    room_number: str,
    room_type: str,
    location: str,
    capacity,
    opening_time_str: str,
    closing_time_str: str,
    status: str = "active",
    exclude_room_id: int | None = None,
) -> tuple[int, time, time]:
    """Validate room payload fields and return parsed (capacity, opening_time, closing_time)."""
    if not isinstance(room_name, str) or not room_name.strip():
        raise AppError("Room name cannot be empty", "INVALID_ROOM_NAME", 400)

    if not isinstance(room_number, str) or not room_number.strip():
        raise AppError("Room number cannot be empty", "INVALID_ROOM_NUMBER", 400)

    if room_type not in VALID_ROOM_TYPES:
        raise AppError(
            f"Invalid room type. Must be one of: {', '.join(VALID_ROOM_TYPES)}",
            "INVALID_ROOM_TYPE",
            400,
        )

    if not isinstance(location, str) or not location.strip():
        raise AppError("Location cannot be empty", "INVALID_LOCATION", 400)

    try:
        parsed_capacity = int(capacity)
    except (TypeError, ValueError):
        raise AppError("Capacity must be a valid integer", "INVALID_CAPACITY", 400)

    if parsed_capacity < 1:
        raise AppError("Capacity must be at least 1", "INVALID_CAPACITY", 400)

    opening_time = parse_time(str(opening_time_str))
    closing_time = parse_time(str(closing_time_str))
    if not opening_time or not closing_time:
        raise AppError(
            "Opening time and closing time must be in HH:MM format",
            "INVALID_TIME_FORMAT",
            400,
        )

    if opening_time >= closing_time:
        raise AppError(
            "Opening time must be earlier than closing time",
            "INVALID_OPERATING_HOURS",
            400,
        )

    if status not in VALID_ROOM_STATUSES:
        raise AppError(
            f"Invalid room status. Must be one of: {', '.join(VALID_ROOM_STATUSES)}",
            "INVALID_ROOM_STATUS",
            400,
        )

    existing = Room.query.filter_by(room_number=room_number.strip()).first()
    if existing and existing.id != exclude_room_id:
        raise AppError("Room number already exists", "DUPLICATE_ROOM_NUMBER", 409)

    return parsed_capacity, opening_time, closing_time


def create_room(data: dict) -> Room:
    """Create and persist a new room."""
    status = str(data.get("status", "active")).strip().lower()
    capacity, opening_time, closing_time = _validate_room_fields(
        room_name=data["room_name"],
        room_number=data["room_number"],
        room_type=data["room_type"],
        location=data["location"],
        capacity=data["capacity"],
        opening_time_str=data["opening_time"],
        closing_time_str=data["closing_time"],
        status=status,
    )

    room = Room(
        room_name=data["room_name"].strip(),
        room_number=data["room_number"].strip(),
        room_type=data["room_type"],
        location=data["location"].strip(),
        capacity=capacity,
        description=data.get("description"),
        equipment=data.get("equipment"),
        opening_time=opening_time,
        closing_time=closing_time,
        status=status,
    )
    db.session.add(room)
    db.session.commit()
    return room


def get_room_by_id(room_id: int) -> Room:
    """Fetch a room by ID or raise 404 AppError."""
    room = Room.query.get(room_id)
    if not room:
        raise AppError("Room not found", "ROOM_NOT_FOUND", 404)
    return room


def list_rooms(filters: dict, include_inactive: bool = False) -> dict:
    """List rooms with search, filtering, availability filtering, and pagination."""
    query = Room.query

    requested_status = filters.get("status")
    if requested_status:
        if requested_status not in VALID_ROOM_STATUSES:
            raise AppError("Invalid status filter", "INVALID_FILTER", 400)
        if not include_inactive and requested_status == "inactive":
            raise AppError("Customers cannot browse inactive rooms", "FORBIDDEN", 403)
        query = query.filter(Room.status == requested_status)
    elif not include_inactive:
        query = query.filter(Room.status == "active")

    search = filters.get("search")
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Room.room_name.ilike(pattern),
                Room.room_number.ilike(pattern),
                Room.location.ilike(pattern),
            )
        )

    room_type = filters.get("room_type")
    if room_type:
        query = query.filter(Room.room_type == room_type)

    location = filters.get("location")
    if location:
        query = query.filter(Room.location.ilike(f"%{location.strip()}%"))

    min_capacity = filters.get("min_capacity")
    if min_capacity is not None and min_capacity != "":
        try:
            min_cap_val = int(min_capacity)
        except ValueError:
            raise AppError("min_capacity must be an integer", "INVALID_FILTER", 400)
        query = query.filter(Room.capacity >= min_cap_val)

    max_capacity = filters.get("max_capacity")
    if max_capacity is not None and max_capacity != "":
        try:
            max_cap_val = int(max_capacity)
        except ValueError:
            raise AppError("max_capacity must be an integer", "INVALID_FILTER", 400)
        query = query.filter(Room.capacity <= max_cap_val)

    # Optional availability filter by date + start_time + end_time
    date_str = filters.get("date")
    start_str = filters.get("start_time")
    end_str = filters.get("end_time")

    if any([date_str, start_str, end_str]):
        if not all([date_str, start_str, end_str]):
            raise AppError(
                "date, start_time, and end_time must all be provided together for availability filtering",
                "INVALID_AVAILABILITY_FILTER",
                400,
            )
        target_date = parse_date(date_str)
        req_start = parse_time(start_str)
        req_end = parse_time(end_str)
        if not target_date or not req_start or not req_end:
            raise AppError("Invalid date or time format", "INVALID_FORMAT", 400)
        if req_start >= req_end:
            raise AppError("start_time must be earlier than end_time", "INVALID_TIME_RANGE", 400)

        conflicting_room_ids = (
            db.session.query(Reservation.room_id)
            .filter(
                Reservation.reservation_date == target_date,
                Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
                Reservation.start_time < req_end,
                Reservation.end_time > req_start,
            )
            .subquery()
        )
        query = query.filter(
            Room.opening_time <= req_start,
            Room.closing_time >= req_end,
            ~Room.id.in_(conflicting_room_ids),
        )

    try:
        page = max(1, int(filters.get("page", 1)))
        per_page = min(100, max(1, int(filters.get("per_page", 10))))
    except ValueError:
        raise AppError("page and per_page must be integers", "INVALID_PAGINATION", 400)

    pagination = query.order_by(Room.id.asc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )

    return {
        "rooms": [room.to_dict() for room in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_items": pagination.total,
            "total_pages": pagination.pages,
        },
    }


def update_room(room_id: int, data: dict) -> Room:
    """Update an existing room's details."""
    room = get_room_by_id(room_id)

    room_name = data.get("room_name", room.room_name)
    room_number = data.get("room_number", room.room_number)
    room_type = data.get("room_type", room.room_type)
    location = data.get("location", room.location)
    capacity = data.get("capacity", room.capacity)
    opening_time_str = data.get(
        "opening_time",
        room.opening_time.strftime("%H:%M") if room.opening_time else "",
    )
    closing_time_str = data.get(
        "closing_time",
        room.closing_time.strftime("%H:%M") if room.closing_time else "",
    )
    status = str(data.get("status", room.status)).strip().lower()

    parsed_capacity, opening_time, closing_time = _validate_room_fields(
        room_name=room_name,
        room_number=room_number,
        room_type=room_type,
        location=location,
        capacity=capacity,
        opening_time_str=opening_time_str,
        closing_time_str=closing_time_str,
        status=status,
        exclude_room_id=room.id,
    )

    room.room_name = room_name.strip()
    room.room_number = room_number.strip()
    room.room_type = room_type
    room.location = location.strip()
    room.capacity = parsed_capacity
    room.opening_time = opening_time
    room.closing_time = closing_time
    room.status = status

    if "description" in data:
        room.description = data["description"]
    if "equipment" in data:
        room.equipment = data["equipment"]

    db.session.commit()
    return room


def set_room_status(room_id: int, status: str) -> Room:
    """Activate or deactivate a room."""
    room = get_room_by_id(room_id)
    cleaned_status = str(status).strip().lower()
    if cleaned_status not in VALID_ROOM_STATUSES:
        raise AppError(
            f"Invalid room status. Must be one of: {', '.join(VALID_ROOM_STATUSES)}",
            "INVALID_ROOM_STATUS",
            400,
        )
    room.status = cleaned_status
    db.session.commit()
    return room


def delete_room(room_id: int) -> None:
    """Delete a room if it has no active (Pending or Confirmed) reservations."""
    room = get_room_by_id(room_id)
    active_count = Reservation.query.filter(
        Reservation.room_id == room.id,
        Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
    ).count()
    if active_count > 0:
        raise AppError(
            "Cannot delete room with active reservations",
            "ROOM_HAS_ACTIVE_RESERVATIONS",
            409,
        )

    db.session.delete(room)
    db.session.commit()


def check_room_availability(
    room_id: int,
    date_str: str,
    start_time_str: str | None = None,
    end_time_str: str | None = None,
) -> dict:
    """Check room availability for a specific date and optional time window."""
    room = get_room_by_id(room_id)

    target_date = parse_date(date_str)
    if not target_date:
        raise AppError("Invalid or missing date (expected YYYY-MM-DD)", "INVALID_DATE", 400)

    if target_date < date.today():
        raise AppError("Cannot check availability for a past date", "PAST_DATE", 400)

    active_bookings = (
        Reservation.query.filter(
            Reservation.room_id == room.id,
            Reservation.reservation_date == target_date,
            Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
        )
        .order_by(Reservation.start_time.asc())
        .all()
    )

    reserved_slots = [
        {
            "reservation_id": b.id,
            "start_time": b.start_time.strftime("%H:%M"),
            "end_time": b.end_time.strftime("%H:%M"),
            "status": b.status,
        }
        for b in active_bookings
    ]

    result = {
        "room": room.to_dict(),
        "date": target_date.isoformat(),
        "room_active": room.status == "active",
        "reserved_slots": reserved_slots,
    }

    if start_time_str is not None or end_time_str is not None:
        if not start_time_str or not end_time_str:
            raise AppError(
                "Both start_time and end_time must be provided together",
                "INVALID_TIME_RANGE",
                400,
            )
        req_start = parse_time(start_time_str)
        req_end = parse_time(end_time_str)
        if not req_start or not req_end:
            raise AppError("Invalid time format (expected HH:MM)", "INVALID_TIME_FORMAT", 400)
        if req_start >= req_end:
            raise AppError("start_time must be earlier than end_time", "INVALID_TIME_RANGE", 400)

        is_available = True
        reason = None

        if room.status != "active":
            is_available = False
            reason = "Room is currently inactive"
        elif req_start < room.opening_time or req_end > room.closing_time:
            is_available = False
            reason = (
                f"Requested time must be within operating hours "
                f"({room.opening_time.strftime('%H:%M')} - {room.closing_time.strftime('%H:%M')})"
            )
        else:
            for b in active_bookings:
                if b.start_time < req_end and b.end_time > req_start:
                    is_available = False
                    reason = "Room is already reserved during this time"
                    break

        result["requested_slot"] = {
            "start_time": req_start.strftime("%H:%M"),
            "end_time": req_end.strftime("%H:%M"),
            "is_available": is_available,
            "reason": reason,
        }

    return result
