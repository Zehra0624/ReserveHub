"""Database initialization and seeding script for ReserveHub."""

import os
import sys
from datetime import time
from pathlib import Path

from dotenv import load_dotenv

# Ensure project root is on sys.path when executed directly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv()

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Room, User  # noqa: E402


SAMPLE_CUSTOMERS = [
    {
        "name": "Alice Johnson",
        "email": "alice@reservehub.local",
        "password": "Customer@123",
    },
    {
        "name": "Bob Smith",
        "email": "bob@reservehub.local",
        "password": "Customer@123",
    },
]

SAMPLE_ROOMS = [
    {
        "room_name": "Alpha Meeting Room",
        "room_number": "T-101",
        "room_type": "Meeting Room",
        "location": "Building A - Floor 1",
        "capacity": 10,
        "description": "Standard test meeting room for team discussions, meetings, and collaborative sessions.",
        "equipment": "Projector, Whiteboard",
        "opening_time": time(8, 0),
        "closing_time": time(20, 0),
        "status": "active",
    },
    {
        "room_name": "Executive Boardroom A",
        "room_number": "MR-101",
        "room_type": "Meeting Room",
        "location": "Building A - Floor 1",
        "capacity": 12,
        "description": "Medium-sized meeting room equipped for team syncs and client calls.",
        "equipment": "4K Display, Whiteboard, Conference Phone",
        "opening_time": time(8, 0),
        "closing_time": time(20, 0),
        "status": "active",
    },
    {
        "room_name": "Summit Conference Hall",
        "room_number": "CR-201",
        "room_type": "Conference Room",
        "location": "Building A - Floor 2",
        "capacity": 40,
        "description": "Large conference room suitable for departmental presentations and workshops.",
        "equipment": "Dual Projectors, Podium, Wireless Microphones, Video Conferencing",
        "opening_time": time(8, 0),
        "closing_time": time(21, 0),
        "status": "active",
    },
    {
        "room_name": "Quiet Study Pod 1",
        "room_number": "SR-102",
        "room_type": "Study Room",
        "location": "Library Wing - Floor 1",
        "capacity": 4,
        "description": "Small quiet study room for focused group assignments.",
        "equipment": "Whiteboard, Power Outlets",
        "opening_time": time(7, 0),
        "closing_time": time(22, 0),
        "status": "active",
    },
    {
        "room_name": "Quiet Study Pod 2",
        "room_number": "SR-103",
        "room_type": "Study Room",
        "location": "Library Wing - Floor 1",
        "capacity": 6,
        "description": "Collaborative study room with screen sharing support.",
        "equipment": "LED Monitor, HDMI Cable, Whiteboard",
        "opening_time": time(7, 0),
        "closing_time": time(22, 0),
        "status": "active",
    },
    {
        "room_name": "Systems Computer Lab",
        "room_number": "CL-301",
        "room_type": "Computer Lab",
        "location": "Tech Center - Floor 3",
        "capacity": 30,
        "description": "High-performance workstation lab for coding sessions and practical exams.",
        "equipment": "30 Workstations, Projector, Gigabit Ethernet",
        "opening_time": time(8, 30),
        "closing_time": time(19, 30),
        "status": "active",
    },
    {
        "room_name": "AI & Data Lab",
        "room_number": "CL-302",
        "room_type": "Computer Lab",
        "location": "Tech Center - Floor 3",
        "capacity": 24,
        "description": "Specialized computer lab for data science and machine learning workshops.",
        "equipment": "24 GPU Workstations, Smart Board",
        "opening_time": time(9, 0),
        "closing_time": time(18, 0),
        "status": "active",
    },
    {
        "room_name": "Grand Seminar Hall",
        "room_number": "SH-401",
        "room_type": "Seminar Hall",
        "location": "Main Auditorium - Floor 4",
        "capacity": 120,
        "description": "Tiered seminar hall for guest lectures and academic symposia.",
        "equipment": "Stage Audio System, Dual Screens, Recording Rig",
        "opening_time": time(8, 0),
        "closing_time": time(20, 0),
        "status": "active",
    },
    {
        "room_name": "Innovation Huddle Room",
        "room_number": "MR-105",
        "room_type": "Meeting Room",
        "location": "Building B - Floor 1",
        "capacity": 8,
        "description": "Compact brainstorming room with writable glass walls.",
        "equipment": "Glass Whiteboard, TV Screen",
        "opening_time": time(8, 0),
        "closing_time": time(19, 0),
        "status": "active",
    },
]


def seed_database() -> None:
    """Create tables if needed and seed admin, customers, and sample rooms."""
    app = create_app(os.getenv("FLASK_ENV", "development"))

    admin_name = os.getenv("ADMIN_NAME", "System Administrator")
    admin_email = os.getenv("ADMIN_EMAIL", "admin@reservehub.local").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD")

    if not admin_password:
        raise RuntimeError(
            "ADMIN_PASSWORD environment variable must be set before running seed.py."
        )

    with app.app_context():
        db.create_all()

        # Seed Administrator
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(
                name=admin_name,
                email=admin_email,
                role="admin",
                is_active=True,
            )
            admin.set_password(admin_password)
            db.session.add(admin)
            print(f"Created admin user: {admin_email}")
        else:
            print(f"Admin user already exists: {admin_email}")

        # Seed Customers
        for customer_data in SAMPLE_CUSTOMERS:
            email = customer_data["email"].strip().lower()
            existing = User.query.filter_by(email=email).first()
            if not existing:
                customer = User(
                    name=customer_data["name"],
                    email=email,
                    role="customer",
                    is_active=True,
                )
                customer.set_password(customer_data["password"])
                db.session.add(customer)
                print(f"Created customer user: {email}")
            else:
                print(f"Customer user already exists: {email}")

        # Seed Rooms
        for room_data in SAMPLE_ROOMS:
            existing_room = Room.query.filter_by(room_number=room_data["room_number"]).first()
            if not existing_room:
                room = Room(**room_data)
                db.session.add(room)
                print(f"Created room: {room_data['room_number']} ({room_data['room_name']})")
            else:
                print(f"Room already exists: {room_data['room_number']}")

        db.session.commit()
        print("Database seeding completed successfully.")


if __name__ == "__main__":
    seed_database()
