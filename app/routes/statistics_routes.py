from flask import Blueprint
from app.models import Reservation, Room, User
from app.utils.decorators import admin_required
from app.utils.responses import success_response

statistics_bp = Blueprint("statistics", __name__, url_prefix="/api/admin")


@statistics_bp.get("/statistics")
@admin_required
def get_statistics():
    """Return high-level room, customer, and reservation statistics (admin only)."""
    data = {
        "total_rooms": Room.query.count(),
        "active_rooms": Room.query.filter_by(status="active").count(),
        "total_customers": User.query.filter_by(role="customer").count(),
        "total_reservations": Reservation.query.count(),
        "pending_reservations": Reservation.query.filter_by(status="Pending").count(),
        "confirmed_reservations": Reservation.query.filter_by(status="Confirmed").count(),
        "cancelled_reservations": Reservation.query.filter_by(status="Cancelled").count(),
        "completed_reservations": Reservation.query.filter_by(status="Completed").count(),
    }
    return success_response(
        "Statistics retrieved successfully",
        data=data,
        status_code=200,
    )
