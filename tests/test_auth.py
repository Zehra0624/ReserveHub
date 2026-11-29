def test_register_customer_success(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "New Customer",
            "email": "newuser@test.local",
            "password": "Password@123",
        },
    )
    payload = response.get_json()
    assert response.status_code == 201
    assert payload["success"] is True
    assert payload["data"]["user"]["email"] == "newuser@test.local"
    assert payload["data"]["user"]["role"] == "customer"
    assert "password_hash" not in payload["data"]["user"]


def test_register_duplicate_email(client, customer_user):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Duplicate User",
            "email": customer_user.email,
            "password": "Password@123",
        },
    )
    payload = response.get_json()
    assert response.status_code == 409
    assert payload["success"] is False
    assert payload["error_code"] == "DUPLICATE_EMAIL"


def test_register_invalid_email(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Bad Email User",
            "email": "not-an-email",
            "password": "Password@123",
        },
    )
    payload = response.get_json()
    assert response.status_code == 400
    assert payload["success"] is False
    assert payload["error_code"] == "INVALID_EMAIL"


def test_login_success(client, customer_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": customer_user.email,
            "password": "Customer@123",
        },
    )
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["success"] is True
    assert "access_token" in payload["data"]
    assert payload["data"]["user"]["email"] == customer_user.email
    assert "password_hash" not in payload["data"]["user"]


def test_login_invalid_password(client, customer_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": customer_user.email,
            "password": "WrongPassword",
        },
    )
    payload = response.get_json()
    assert response.status_code == 401
    assert payload["success"] is False
    assert payload["error_code"] == "INVALID_CREDENTIALS"


def test_me_missing_token(client):
    response = client.get("/api/auth/me")
    payload = response.get_json()
    assert response.status_code == 401
    assert payload["success"] is False
    assert payload["error_code"] == "UNAUTHORIZED"


def test_me_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    payload = response.get_json()
    assert response.status_code == 401
    assert payload["success"] is False
    assert payload["error_code"] == "INVALID_TOKEN"


def test_logout_revokes_token(client, customer_token):
    logout_res = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert logout_res.status_code == 200

    me_res = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    payload = me_res.get_json()
    assert me_res.status_code == 401
    assert payload["error_code"] == "TOKEN_REVOKED"


def test_admin_authorization_enforced(client, customer_token, admin_token):
    cust_res = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert cust_res.status_code == 403
    assert cust_res.get_json()["error_code"] == "FORBIDDEN"

    admin_res = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_res.status_code == 200
    assert admin_res.get_json()["success"] is True
