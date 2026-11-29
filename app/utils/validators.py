import re
from datetime import date, datetime, time
from flask import request

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def is_valid_email(email: str) -> bool:
    """Validate email format."""
    if not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def parse_date(value: str) -> date | None:
    """Parse an ISO date string (YYYY-MM-DD)."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_time(value: str) -> time | None:
    """Parse a time string in HH:MM or HH:MM:SS format."""
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(cleaned, fmt).time()
        except ValueError:
            continue
    return None


def parse_json_body() -> tuple[dict | None, str | None]:
    """Safely extract a JSON object from the current Flask request."""
    if not request.is_json:
        return None, "Request Content-Type must be application/json"
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return None, "Malformed or empty JSON request body"
    return data, None


def validate_required_fields(data: dict, required_fields: list[str]) -> list[str]:
    """Return list of missing or blank required field names."""
    missing: list[str] = []
    for field in required_fields:
        if field not in data or data[field] is None:
            missing.append(field)
        elif isinstance(data[field], str) and not data[field].strip():
            missing.append(field)
    return missing
