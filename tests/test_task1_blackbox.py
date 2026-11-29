from datetime import date, timedelta
import pytest

def auth(token):
    """Return an Authorization header for a JWT."""
    return {"Authorization": f"Bearer {token}"}

def booking_data(room_id, booking_date, **overrides):
    """Build a valid reservation request, then apply test-specific changes."""
    data = {
        "room_id": room_id,
        "reservation_date": booking_date,
        "start_time": "10:00",
        "end_time": "11:00",
        "attendees": 5,
        "purpose": "University group meeting",
    }
    data.update(overrides)
    return data

def create_booking(client, token, room_id, booking_date, **overrides):
    """Submit a reservation through the public REST API."""
    return client.post(
        "/api/reservations",
        headers=auth(token),
        json=booking_data(room_id, booking_date, **overrides),
    )


# ---------------------------------------------------------------------------
# 1. EQUIVALENCE PARTITIONING (EP)
# Room capacity is 10. Test one representative from each input partition.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "attendees, expected_status, expected_error",
    [
        pytest.param(5, 201, None, id="valid-count"),
        pytest.param(0, 400, "INVALID_ATTENDEES", id="zero-invalid"),
        pytest.param(-3, 400, "INVALID_ATTENDEES", id="negative-invalid"),
        pytest.param(11, 422, "CAPACITY_EXCEEDED", id="over-capacity"),
        pytest.param("abc", 400, "INVALID_ATTENDEES", id="non-numeric"),
    ],
)
def test_ep_attendee_equivalence_classes(
    client, customer_token, sample_rooms, future_date_str,
    attendees, expected_status, expected_error
):
    response = create_booking(
        client, customer_token, sample_rooms["active"].id,
        future_date_str, attendees=attendees
    )

    assert response.status_code == expected_status
    if expected_error:
        assert response.get_json()["error_code"] == expected_error
    else:
        assert response.get_json()["data"]["status"] == "Pending"


# ---------------------------------------------------------------------------
# 2. BOUNDARY VALUE ANALYSIS (BVA)
# Valid attendee range for the test room: 1 through 10 inclusive.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "attendees, expected_status, expected_error",
    [
        pytest.param(0, 400, "INVALID_ATTENDEES", id="minimum-minus-one"),
        pytest.param(1, 201, None, id="minimum"),
        pytest.param(2, 201, None, id="minimum-plus-one"),
        pytest.param(9, 201, None, id="maximum-minus-one"),
        pytest.param(10, 201, None, id="maximum"),
        pytest.param(11, 422, "CAPACITY_EXCEEDED", id="maximum-plus-one"),
    ],
)
def test_bva_room_capacity_boundaries(
    client, customer_token, sample_rooms, future_date_str,
    attendees, expected_status, expected_error
):
    response = create_booking(
        client, customer_token, sample_rooms["active"].id,
        future_date_str, attendees=attendees
    )

    assert response.status_code == expected_status
    if expected_error:
        assert response.get_json()["error_code"] == expected_error
    else:
        assert response.get_json()["data"]["status"] == "Pending"


# ---------------------------------------------------------------------------
# 3. DECISION TABLE TESTING
# Each case changes one important booking condition from the valid rule.
# ---------------------------------------------------------------------------

def test_dt01_all_booking_conditions_satisfied(
    client, customer_token, sample_rooms, future_date_str
):
    response = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    assert response.status_code == 201
    assert response.get_json()["data"]["status"] == "Pending"


def test_dt02_past_date_makes_booking_ineligible(
    client, customer_token, sample_rooms
):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    response = create_booking(
        client, customer_token, sample_rooms["active"].id, yesterday
    )
    assert response.status_code == 422
    assert response.get_json()["error_code"] == "PAST_DATE"


def test_dt03_outside_operating_hours_makes_booking_ineligible(
    client, customer_token, sample_rooms, future_date_str
):
    response = create_booking(
        client, customer_token, sample_rooms["active"].id,
        future_date_str, start_time="06:00", end_time="07:00"
    )
    assert response.status_code == 422
    assert response.get_json()["error_code"] == "OUTSIDE_OPERATING_HOURS"


def test_dt04_overlapping_reservation_makes_booking_ineligible(
    client, customer_token, second_customer_token, sample_rooms, future_date_str
):
    room_id = sample_rooms["active"].id
    first = create_booking(
        client, customer_token, room_id, future_date_str,
        start_time="09:00", end_time="11:00"
    )
    assert first.status_code == 201

    second = create_booking(
        client, second_customer_token, room_id, future_date_str,
        start_time="10:00", end_time="12:00"
    )
    assert second.status_code == 409
    assert second.get_json()["error_code"] == "RESERVATION_CONFLICT"


def test_dt05_unauthenticated_customer_cannot_book(
    client, sample_rooms, future_date_str
):
    response = client.post(
        "/api/reservations",
        json=booking_data(sample_rooms["active"].id, future_date_str)
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# 4. STATE TRANSITION TESTING
# Supported transitions:
# Pending -> Confirmed / Rejected / Cancelled
# Confirmed -> Cancelled / Completed
# Rejected, Cancelled, Completed -> no further transitions
# ---------------------------------------------------------------------------

def test_st01_pending_to_confirmed(
    client, customer_token, admin_token, sample_rooms, future_date_str
):
    created = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    reservation_id = created.get_json()["data"]["reservation_id"]

    response = client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Confirmed"}
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "Confirmed"


def test_st02_pending_to_cancelled(
    client, customer_token, sample_rooms, future_date_str
):
    created = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    reservation_id = created.get_json()["data"]["reservation_id"]

    response = client.patch(
        f"/api/reservations/{reservation_id}/cancel",
        headers=auth(customer_token)
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "Cancelled"


def test_st03_confirmed_to_completed(
    client, customer_token, admin_token, sample_rooms, future_date_str
):
    created = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    reservation_id = created.get_json()["data"]["reservation_id"]

    confirmed = client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Confirmed"}
    )
    assert confirmed.status_code == 200

    completed = client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Completed"}
    )
    assert completed.status_code == 200
    assert completed.get_json()["data"]["status"] == "Completed"


def test_st04_completed_reservation_cannot_be_cancelled(
    client, customer_token, admin_token, sample_rooms, future_date_str
):
    created = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    reservation_id = created.get_json()["data"]["reservation_id"]

    client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Confirmed"}
    )
    client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Completed"}
    )

    response = client.patch(
        f"/api/reservations/{reservation_id}/cancel",
        headers=auth(customer_token)
    )
    assert response.status_code == 422
    assert response.get_json()["error_code"] == "INVALID_STATUS_TRANSITION"


def test_st05_rejected_reservation_cannot_be_confirmed_again(
    client, customer_token, admin_token, sample_rooms, future_date_str
):
    created = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    reservation_id = created.get_json()["data"]["reservation_id"]

    rejected = client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Rejected"}
    )
    assert rejected.status_code == 200

    response = client.patch(
        f"/api/admin/reservations/{reservation_id}/status",
        headers=auth(admin_token),
        json={"status": "Confirmed"}
    )
    assert response.status_code == 422
    assert response.get_json()["error_code"] == "INVALID_STATUS_TRANSITION"


# ---------------------------------------------------------------------------
# 5. SCENARIO-BASED TESTING
# Execute the normal customer journey from login through viewing the booking.
# ---------------------------------------------------------------------------

def test_sb01_complete_customer_booking_journey(
    client, app, customer_user, sample_rooms, future_date_str
):
    # Step 1: Customer logs in.
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "customer@test.local",
            "password": "Customer@123"
        }
    )
    assert login_response.status_code == 200
    token = login_response.get_json()["data"]["access_token"]

    # Step 2: Customer browses rooms.
    rooms_response = client.get("/api/rooms")
    assert rooms_response.status_code == 200

    # Step 3: Customer checks the selected room's availability.
    room_id = sample_rooms["active"].id
    availability_response = client.get(
        f"/api/rooms/{room_id}/availability",
        query_string={
            "date": future_date_str,
            "start_time": "10:00",
            "end_time": "11:00"
        }
    )
    assert availability_response.status_code == 200

    # Step 4: Customer creates the reservation.
    booking_response = create_booking(
        client, token, room_id, future_date_str,
        start_time="10:00", end_time="11:00",
        attendees=5, purpose="University group meeting"
    )
    assert booking_response.status_code == 201
    reservation_id = booking_response.get_json()["data"]["reservation_id"]
    assert booking_response.get_json()["data"]["status"] == "Pending"

    # Step 5: Customer views their reservations and finds the new booking.
    list_response = client.get(
        "/api/reservations", headers=auth(token)
    )
    assert list_response.status_code == 200
    reservations = list_response.get_json()["data"]["reservations"]
    assert any(item["id"] == reservation_id for item in reservations)


# ---------------------------------------------------------------------------
# 6. ERROR GUESSING
# Probe malformed input, missing records, inactive rooms, access control,
# and overlapping bookings.
# ---------------------------------------------------------------------------

def test_eg01_invalid_date_format(
    client, customer_token, sample_rooms, future_date_str
):
    response = create_booking(
        client, customer_token, sample_rooms["active"].id,
        "28/11/2026"
    )
    assert response.status_code == 400
    assert response.get_json()["error_code"] == "INVALID_DATE"



def test_eg02_empty_reservation_purpose(
    client, customer_token, sample_rooms, future_date_str
):
    response = create_booking(
        client,
        customer_token,
        sample_rooms["active"].id,
        future_date_str,
        purpose="   "
    )

    assert response.status_code == 400
    assert response.get_json()["error_code"] == "MISSING_FIELDS"



def test_eg03_nonexistent_room(
    client, customer_token, future_date_str
):
    response = create_booking(
        client, customer_token, 99999, future_date_str
    )
    assert response.status_code == 404
    assert response.get_json()["error_code"] == "ROOM_NOT_FOUND"


def test_eg04_inactive_room(
    client, customer_token, sample_rooms, future_date_str
):
    response = create_booking(
        client, customer_token, sample_rooms["inactive"].id, future_date_str
    )
    assert response.status_code == 422
    assert response.get_json()["error_code"] == "ROOM_INACTIVE"


def test_eg05_customer_cannot_cancel_another_customers_reservation(
    client, customer_token, second_customer_token, sample_rooms, future_date_str
):
    created = create_booking(
        client, customer_token, sample_rooms["active"].id, future_date_str
    )
    reservation_id = created.get_json()["data"]["reservation_id"]

    response = client.patch(
        f"/api/reservations/{reservation_id}/cancel",
        headers=auth(second_customer_token)
    )
    assert response.status_code == 403
    assert response.get_json()["error_code"] == "FORBIDDEN"


def test_eg06_overlapping_reservation_is_rejected(
    client, customer_token, second_customer_token, sample_rooms, future_date_str
):
    room_id = sample_rooms["active"].id
    first = create_booking(
        client, customer_token, room_id, future_date_str,
        start_time="09:00", end_time="11:00"
    )
    assert first.status_code == 201

    second = create_booking(
        client, second_customer_token, room_id, future_date_str,
        start_time="10:30", end_time="11:30"
    )
    assert second.status_code == 409
    assert second.get_json()["error_code"] == "RESERVATION_CONFLICT"
