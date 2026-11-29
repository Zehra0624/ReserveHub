from typing import Any
from flask import jsonify


def success_response(
    message: str,
    data: Any = None,
    status_code: int = 200,
):
    """Build a standardized JSON success response."""
    payload: dict[str, Any] = {
        "success": True,
        "message": message,
    }
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status_code


def error_response(
    message: str,
    error_code: str = "BAD_REQUEST",
    status_code: int = 400,
    details: Any = None,
):
    """Build a standardized JSON error response."""
    payload: dict[str, Any] = {
        "success": False,
        "message": message,
        "error_code": error_code,
    }
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code
