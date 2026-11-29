from datetime import date, timedelta


def _create_booking(client, token, room_id, reservation_date, start_time="10:00", end_time="11:00", attendees=4):
    return client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "room_id": room_id,
            "reservation_date": reservation_date,
            "start_time": start_time,
            "end_time": end_time,
            "attendees": attendees,
            "purpose": "Team sprint planning",
        },
    )


def test_successful_booking(client, customer_token, sample_rooms, future_date_str):
    res = _create_booking(client, customer_token, sample_rooms["active"].id, future_date_str)
    payload = res.get_json()
    assert res.status_code == 201
    assert payload["success"] is True
    assert payload["data"]["status"] == "Pending"
    assert "reservation_id" in payload["data"]


def test_booking_missing_room(client, customer_token, future_date_str):
    res = _create_booking(client, customer_token, 99999, future_date_str)
    assert res.status_code == 404
    assert res.get_json()["error_code"] == "ROOM_NOT_FOUND"


def test_booking_inactive_room(client, customer_token, sample_rooms, future_date_str):
    res = _create_booking(client, customer_token, sample_rooms["inactive"].id, future_date_str)
    assert res.status_code == 422
    assert res.get_json()["error_code"] == "ROOM_INACTIVE"


def test_booking_past_date(client, customer_token, sample_rooms):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    res = _create_booking(client, customer_token, sample_rooms["active"].id, yesterday)
    assert res.status_code == 422
    assert res.get_json()["error_code"] == "PAST_DATE"


def test_booking_invalid_time_range(client, customer_token, sample_rooms, future_date_str):
    res = _create_booking(
        client,
        customer_token,
        sample_rooms["active"].id,
        future_date_str,
        start_time="11:00",
        end_time="11:00",
    )
    assert res.status_code == 400
    assert res.get_json()["error_code"] == "INVALID_TIME_RANGE"


def test_booking_attendees_below_minimum(client, customer_token, sample_rooms, future_date_str):
    res = _create_booking(
        client,
        customer_token,
        sample_rooms["active"].id,
        future_date_str,
        attendees=0,
    )
    assert res.status_code == 400
    assert res.get_json()["error_code"] == "INVALID_ATTENDEES"


def test_booking_attendees_above_capacity(client, customer_token, sample_rooms, future_date_str):
    over_capacity = sample_rooms["active"].capacity + 1
    res = _create_booking(
        client,
        customer_token,
        sample_rooms["active"].id,
        future_date_str,
        attendees=over_capacity,
    )
    assert res.status_code == 422
    assert res.get_json()["error_code"] == "CAPACITY_EXCEEDED"


def test_booking_outside_operating_hours(client, customer_token, sample_rooms, future_date_str):
    res = _create_booking(
        client,
        customer_token,
        sample_rooms["active"].id,
        future_date_str,
        start_time="06:00",
        end_time="09:00",
    )
    assert res.status_code == 422
    assert res.get_json()["error_code"] == "OUTSIDE_OPERATING_HOURS"


def test_overlapping_booking_rejected(client, customer_token, second_customer_token, sample_rooms, future_date_str):
    room_id = sample_rooms["active"].id
    first = _create_booking(client, customer_token, room_id, future_date_str, "09:00", "11:00")
    assert first.status_code == 201

    overlap = _create_booking(client, second_customer_token, room_id, future_date_str, "10:00", "12:00")
    assert overlap.status_code == 409
    assert overlap.get_json()["error_code"] == "RESERVATION_CONFLICT"


def test_back_to_back_booking_allowed(client, customer_token, second_customer_token, sample_rooms, future_date_str):
    room_id = sample_rooms["active"].id
    first = _create_booking(client, customer_token, room_id, future_date_str, "09:00", "10:00")
    assert first.status_code == 201

    second = _create_booking(client, second_customer_token, room_id, future_date_str, "10:00", "11:00")
    assert second.status_code == 201


def test_customer_cancellation(client, customer_token, sample_rooms, future_date_str):
    booking = _create_booking(client, customer_token, sample_rooms["active"].id, future_date_str)
    res_id = booking.get_json()["data"]["reservation_id"]

    cancel_res = client.patch(
        f"/api/reservations/{res_id}/cancel",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    payload = cancel_res.get_json()
    assert cancel_res.status_code == 200
    assert payload["data"]["status"] == "Cancelled"


def test_unauthorized_cancellation_other_customer(
    client, customer_token, second_customer_token, sample_rooms, future_date_str
):
    booking = _create_booking(client, customer_token, sample_rooms["active"].id, future_date_str)
    res_id = booking.get_json()["data"]["reservation_id"]

    cancel_res = client.patch(
        f"/api/reservations/{res_id}/cancel",
        headers={"Authorization": f"Bearer {second_customer_token}"},
    )
    assert cancel_res.status_code == 403
    assert cancel_res.get_json()["error_code"] == "FORBIDDEN"


def test_admin_approval_and_invalid_transition(
    client, customer_token, admin_token, sample_rooms, future_date_str
):
    booking = _create_booking(client, customer_token, sample_rooms["active"].id, future_date_str)
    res_id = booking.get_json()["data"]["reservation_id"]

    approve_res = client.patch(
        f"/api/admin/reservations/{res_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "Confirmed", "remarks": "Approved for meeting"},
    )
    assert approve_res.status_code == 200
    assert approve_res.get_json()["data"]["status"] == "Confirmed"

    complete_res = client.patch(
        f"/api/admin/reservations/{res_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "Completed"},
    )
    assert complete_res.status_code == 200
    assert complete_res.get_json()["data"]["status"] == "Completed"

    invalid_cancel = client.patch(
        f"/api/reservations/{res_id}/cancel",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert invalid_cancel.status_code == 422
    assert invalid_cancel.get_json()["error_code"] == "INVALID_STATUS_TRANSITION"


def test_admin_rejection(client, customer_token, admin_token, sample_rooms, future_date_str):
    booking = _create_booking(client, customer_token, sample_rooms["active"].id, future_date_str)
    res_id = booking.get_json()["data"]["reservation_id"]

    reject_res = client.patch(
        f"/api/admin/reservations/{res_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "Rejected", "remarks": "Room reserved for maintenance"},
    )
    assert reject_res.status_code == 200
    assert reject_res.get_json()["data"]["status"] == "Rejected"
