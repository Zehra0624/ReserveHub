from datetime import date, datetime, time, timedelta

import pytest

from app.errors.handlers import AppError
from app.extensions import db
from app.models import Reservation, ReservationLog
from app.services.reservation_service import cancel_reservation


def create_test_reservation(user, room, status="Pending"):
    """Create and persist a reservation for a white-box test."""
    reservation = Reservation(
        user_id=user.id,
        room_id=room.id,
        reservation_date=date.today() + timedelta(days=3),
        start_time=time(10, 0),
        end_time=time(11, 0),
        attendees=2,
        purpose="White-box cancellation test",
        status=status,
    )
    db.session.add(reservation)
    db.session.commit()
    return reservation


def test_wb01_reservation_does_not_exist(app, clean_database, customer_user):
    """Path P1: missing reservation -> RESERVATION_NOT_FOUND."""
    with app.app_context():
        with pytest.raises(AppError, match="Reservation not found"):
            cancel_reservation(99999, customer_user)


def test_wb02_user_cannot_cancel_another_customers_reservation(
    app, clean_database, customer_user, second_customer_user, sample_rooms
):
    """Path P2: reservation exists, but caller is not its owner/admin."""
    with app.app_context():
        reservation = create_test_reservation(second_customer_user, sample_rooms["active"])

        with pytest.raises(AppError, match="only cancel your own reservations"):
            cancel_reservation(reservation.id, customer_user)


def test_wb03_rejected_reservation_cannot_be_cancelled(
    app, clean_database, customer_user, sample_rooms
):
    """Path P3: owner is authorized, but status transition is not allowed."""
    with app.app_context():
        reservation = create_test_reservation(
            customer_user, sample_rooms["active"], status="Rejected"
        )

        with pytest.raises(AppError, match="Cannot cancel a reservation"):
            cancel_reservation(reservation.id, customer_user)


def test_wb04_owner_successfully_cancels_pending_reservation(
    app, clean_database, customer_user, sample_rooms
):
    """Path P4: owner cancels a Pending reservation successfully."""
    with app.app_context():
        reservation = create_test_reservation(
            customer_user, sample_rooms["active"], status="Pending"
        )

        result = cancel_reservation(reservation.id, customer_user)

        assert result.status == "Cancelled"

        log_entry = ReservationLog.query.filter_by(
            reservation_id=reservation.id,
            new_status="Cancelled",
        ).first()
        assert log_entry is not None
        assert log_entry.old_status == "Pending"
        assert log_entry.changed_by == customer_user.id


def test_wb05_admin_successfully_cancels_confirmed_reservation(
    app, clean_database, customer_user, admin_user, sample_rooms
):
    """Additional P4 coverage: an administrator can cancel a Confirmed booking."""
    with app.app_context():
        reservation = create_test_reservation(
            customer_user, sample_rooms["active"], status="Confirmed"
        )

        result = cancel_reservation(reservation.id, admin_user)

        assert result.status == "Cancelled"

        log_entry = ReservationLog.query.filter_by(
            reservation_id=reservation.id,
            new_status="Cancelled",
        ).first()
        assert log_entry is not None
        assert log_entry.old_status == "Confirmed"
        assert log_entry.changed_by == admin_user.id
