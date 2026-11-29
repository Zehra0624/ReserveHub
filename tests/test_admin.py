def test_admin_list_and_get_users(client, admin_token, customer_user):
    list_res = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert list_res.status_code == 200
    users = list_res.get_json()["data"]["users"]
    assert len(users) >= 2

    detail_res = client.get(
        f"/api/admin/users/{customer_user.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert detail_res.status_code == 200
    assert detail_res.get_json()["data"]["user"]["email"] == customer_user.email


def test_admin_toggle_user_status(client, admin_token, customer_user):
    deactivate_res = client.patch(
        f"/api/admin/users/{customer_user.id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"is_active": False},
    )
    assert deactivate_res.status_code == 200
    assert deactivate_res.get_json()["data"]["user"]["is_active"] is False

    activate_res = client.patch(
        f"/api/admin/users/{customer_user.id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"is_active": True},
    )
    assert activate_res.status_code == 200
    assert activate_res.get_json()["data"]["user"]["is_active"] is True


def test_admin_delete_user(client, admin_token, second_customer_user):
    del_res = client.delete(
        f"/api/admin/users/{second_customer_user.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert del_res.status_code == 200
    assert del_res.get_json()["success"] is True


def test_admin_list_reservations_and_statistics(
    client, customer_token, admin_token, sample_rooms, future_date_str
):
    booking = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {customer_token}"},
        json={
            "room_id": sample_rooms["active"].id,
            "reservation_date": future_date_str,
            "start_time": "14:00",
            "end_time": "15:00",
            "attendees": 3,
            "purpose": "Project review",
        },
    )
    assert booking.status_code == 201

    res_list = client.get(
        "/api/admin/reservations?status=Pending",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_list.status_code == 200
    assert len(res_list.get_json()["data"]["reservations"]) == 1

    stats_res = client.get(
        "/api/admin/statistics",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert stats_res.status_code == 200
    stats = stats_res.get_json()["data"]
    assert stats["total_rooms"] == 2
    assert stats["active_rooms"] == 1
    assert stats["total_customers"] == 1
    assert stats["total_reservations"] == 1
    assert stats["pending_reservations"] == 1


def test_customer_cannot_access_admin_statistics(client, customer_token):
    res = client.get(
        "/api/admin/statistics",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert res.status_code == 403
    assert res.get_json()["error_code"] == "FORBIDDEN"
