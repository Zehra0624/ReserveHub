from datetime import date, time, timedelta
import pytest
from flask_jwt_extended import create_access_token
from app import create_app
from app.extensions import db
from app.models import Room, User


@pytest.fixture(scope="session")
def app():
    """Create a Flask application configured for isolated MySQL testing."""
    flask_app = create_app("testing")
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture(autouse=True)
def clean_database(app):
    """Reset all table rows before each test for full isolation."""
    with app.app_context():
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()
        yield
        db.session.rollback()


@pytest.fixture()
def client(app):
    """Provide a Flask test client."""
    return app.test_client()


@pytest.fixture()
def customer_user(app):
    """Create and return a primary active customer user."""
    user = User(
        name="Test Customer",
        email="customer@test.local",
        role="customer",
        is_active=True,
    )
    user.set_password("Customer@123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def second_customer_user(app):
    """Create and return a secondary active customer user."""
    user = User(
        name="Other Customer",
        email="other@test.local",
        role="customer",
        is_active=True,
    )
    user.set_password("Customer@123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def admin_user(app):
    """Create and return an active administrator user."""
    user = User(
        name="Test Admin",
        email="admin@test.local",
        role="admin",
        is_active=True,
    )
    user.set_password("Admin@123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def sample_rooms(app):
    """Create active and inactive sample rooms for testing."""
    active_room = Room(
        room_name="Alpha Meeting Room",
        room_number="T-101",
        room_type="Meeting Room",
        location="Building A - Floor 1",
        capacity=10,
        description="Standard test meeting room",
        equipment="Projector, Whiteboard",
        opening_time=time(8, 0),
        closing_time=time(20, 0),
        status="active",
    )
    inactive_room = Room(
        room_name="Maintenance Lab",
        room_number="T-102",
        room_type="Computer Lab",
        location="Building B - Floor 2",
        capacity=20,
        description="Currently under maintenance",
        equipment="20 Workstations",
        opening_time=time(9, 0),
        closing_time=time(18, 0),
        status="inactive",
    )
    db.session.add_all([active_room, inactive_room])
    db.session.commit()
    return {"active": active_room, "inactive": inactive_room}


@pytest.fixture()
def customer_token(app, customer_user):
    """Generate a JWT access token for the primary customer."""
    return create_access_token(
        identity=str(customer_user.id),
        additional_claims={"role": customer_user.role, "email": customer_user.email},
    )


@pytest.fixture()
def second_customer_token(app, second_customer_user):
    """Generate a JWT access token for the secondary customer."""
    return create_access_token(
        identity=str(second_customer_user.id),
        additional_claims={
            "role": second_customer_user.role,
            "email": second_customer_user.email,
        },
    )


@pytest.fixture()
def admin_token(app, admin_user):
    """Generate a JWT access token for the administrator."""
    return create_access_token(
        identity=str(admin_user.id),
        additional_claims={"role": admin_user.role, "email": admin_user.email},
    )


@pytest.fixture()
def future_date_str():
    """Return an ISO date string 3 days in the future."""
    return (date.today() + timedelta(days=3)).isoformat()
