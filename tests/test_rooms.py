def test_list_active_rooms(client, sample_rooms):
    response = client.get("/api/rooms")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["success"] is True
    rooms = payload["data"]["rooms"]
    assert len(rooms) == 1
    assert rooms[0]["room_number"] == sample_rooms["active"].room_number


def test_get_existing_room(client, sample_rooms):
    room_id = sample_rooms["active"].id
    response = client.get(f"/api/rooms/{room_id}")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["data"]["room"]["id"] == room_id


def test_get_nonexistent_room(client):
    response = client.get("/api/rooms/99999")
    payload = response.get_json()
    assert response.status_code == 404
    assert payload["success"] is False
    assert payload["error_code"] == "ROOM_NOT_FOUND"


def test_create_room_admin_success(client, admin_token):
    response = client.post(
        "/api/rooms",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "room_name": "Seminar Room Beta",
            "room_number": "SH-501",
            "room_type": "Seminar Hall",
            "location": "Building C - Floor 1",
            "capacity": 50,
            "description": "Large seminar hall",
            "equipment": "Projector, Mic",
            "opening_time": "08:00",
            "closing_time": "20:00",
        },
    )
    payload = response.get_json()
    assert response.status_code == 201
    assert payload["success"] is True
    assert payload["data"]["room"]["room_number"] == "SH-501"


def test_create_room_duplicate_number(client, admin_token, sample_rooms):
    response = client.post(
        "/api/rooms",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "room_name": "Duplicate Room",
            "room_number": sample_rooms["active"].room_number,
            "room_type": "Meeting Room",
            "location": "Building A",
            "capacity": 8,
            "opening_time": "08:00",
            "closing_time": "18:00",
        },
    )
    payload = response.get_json()
    assert response.status_code == 409
    assert payload["error_code"] == "DUPLICATE_ROOM_NUMBER"


def test_create_room_invalid_capacity(client, admin_token):
    response = client.post(
        "/api/rooms",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "room_name": "Zero Cap Room",
            "room_number": "MR-999",
            "room_type": "Meeting Room",
            "location": "Building A",
            "capacity": 0,
            "opening_time": "08:00",
            "closing_time": "18:00",
        },
    )
    payload = response.get_json()
    assert response.status_code == 400
    assert payload["error_code"] == "INVALID_CAPACITY"


def test_update_room_admin_success(client, admin_token, sample_rooms):
    room_id = sample_rooms["active"].id
    response = client.put(
        f"/api/rooms/{room_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"room_name": "Updated Alpha Room", "capacity": 15},
    )
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["data"]["room"]["room_name"] == "Updated Alpha Room"
    assert payload["data"]["room"]["capacity"] == 15


def test_delete_room_admin_success(client, admin_token, sample_rooms):
    room_id = sample_rooms["inactive"].id
    response = client.delete(
        f"/api/rooms/{room_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.get_json()["success"] is True


def test_unauthorized_room_creation_by_customer(client, customer_token):
    response = client.post(
        "/api/rooms",
        headers={"Authorization": f"Bearer {customer_token}"},
        json={
            "room_name": "Unauthorized Room",
            "room_number": "MR-404",
            "room_type": "Meeting Room",
            "location": "Building A",
            "capacity": 5,
            "opening_time": "08:00",
            "closing_time": "18:00",
        },
    )
    assert response.status_code == 403
    assert response.get_json()["error_code"] == "FORBIDDEN"
