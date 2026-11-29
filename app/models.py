from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions import db


def utc_now() -> datetime:
    """Return current UTC datetime (naive for MySQL DATETIME compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


VALID_USER_ROLES = ("customer", "admin")
VALID_ROOM_TYPES = (
    "Meeting Room",
    "Conference Room",
    "Study Room",
    "Computer Lab",
    "Seminar Hall",
)
VALID_ROOM_STATUSES = ("active", "inactive")
VALID_RESERVATION_STATUSES = (
    "Pending",
    "Confirmed",
    "Rejected",
    "Cancelled",
    "Completed",
)
ACTIVE_RESERVATION_STATUSES = ("Pending", "Confirmed")


class User(db.Model):
    """User account model for both customers and administrators."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    reservations = db.relationship(
        "Reservation",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    status_changes = db.relationship(
        "ReservationLog",
        back_populates="changer",
        lazy="dynamic",
        foreign_keys="ReservationLog.changed_by",
    )

    def set_password(self, password: str) -> None:
        """Hash and store a plain-text password using Werkzeug."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plain-text password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        """Serialize user without exposing password_hash."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Room(db.Model):
    """Reservable room model."""

    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_name = db.Column(db.String(100), nullable=False, index=True)
    room_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    room_type = db.Column(db.String(50), nullable=False, index=True)
    location = db.Column(db.String(100), nullable=False, index=True)
    capacity = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=True)
    equipment = db.Column(db.Text, nullable=True)
    opening_time = db.Column(db.Time, nullable=False)
    closing_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    reservations = db.relationship(
        "Reservation",
        back_populates="room",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        """Serialize room details."""
        return {
            "id": self.id,
            "room_name": self.room_name,
            "room_number": self.room_number,
            "room_type": self.room_type,
            "location": self.location,
            "capacity": self.capacity,
            "description": self.description,
            "equipment": self.equipment,
            "opening_time": self.opening_time.strftime("%H:%M") if self.opening_time else None,
            "closing_time": self.closing_time.strftime("%H:%M") if self.closing_time else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Reservation(db.Model):
    """Room reservation model."""

    __tablename__ = "reservations"
    __table_args__ = (
        db.Index("ix_reservations_room_date_status", "room_id", "reservation_date", "status"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    reservation_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    attendees = db.Column(db.Integer, nullable=False)
    purpose = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = db.relationship("User", back_populates="reservations")
    room = db.relationship("Room", back_populates="reservations")
    logs = db.relationship(
        "ReservationLog",
        back_populates="reservation",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="ReservationLog.created_at.asc()",
    )

    def to_dict(self, include_details: bool = False) -> dict:
        """Serialize reservation details."""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "room_id": self.room_id,
            "reservation_date": self.reservation_date.isoformat() if self.reservation_date else None,
            "start_time": self.start_time.strftime("%H:%M") if self.start_time else None,
            "end_time": self.end_time.strftime("%H:%M") if self.end_time else None,
            "attendees": self.attendees,
            "purpose": self.purpose,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_details:
            data["user"] = (
                {"id": self.user.id, "name": self.user.name, "email": self.user.email}
                if self.user
                else None
            )
            data["room"] = (
                {
                    "id": self.room.id,
                    "room_name": self.room.room_name,
                    "room_number": self.room.room_number,
                    "room_type": self.room.room_type,
                    "location": self.room.location,
                }
                if self.room
                else None
            )
        return data


class ReservationLog(db.Model):
    """Audit log for reservation status transitions."""

    __tablename__ = "reservation_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reservation_id = db.Column(
        db.Integer,
        db.ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    old_status = db.Column(db.String(20), nullable=True)
    new_status = db.Column(db.String(20), nullable=False)
    changed_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    remarks = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    reservation = db.relationship("Reservation", back_populates="logs")
    changer = db.relationship("User", back_populates="status_changes", foreign_keys=[changed_by])

    def to_dict(self) -> dict:
        """Serialize reservation status change log."""
        return {
            "id": self.id,
            "reservation_id": self.reservation_id,
            "old_status": self.old_status,
            "new_status": self.new_status,
            "changed_by": self.changed_by,
            "remarks": self.remarks,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TokenBlocklist(db.Model):
    """Revoked JWT token identifiers (JTI) for logout support."""

    __tablename__ = "token_blocklist"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    token_type = db.Column(db.String(20), nullable=False, default="access")
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
