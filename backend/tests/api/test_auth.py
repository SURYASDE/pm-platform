from tests.api.conftest import API


def test_register_login_and_me(client, signup):
    user = signup("alice")
    response = client.get(f"{API}/auth/me", headers=user["headers"])
    assert response.status_code == 200
    assert response.json()["data"]["email"] == "alice@example.com"


def test_register_duplicate_email_conflicts(client, signup):
    signup("alice")
    response = client.post(
        f"{API}/auth/register",
        json={"email": "ALICE@example.com", "full_name": "Again", "password": "password123"},
    )
    assert response.status_code == 409
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "conflict"


def test_register_rejects_short_password_with_error_shape(client):
    response = client.post(
        f"{API}/auth/register",
        json={"email": "bob@example.com", "full_name": "Bob", "password": "short"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "validation_error"
    assert any(d["field"] == "password" for d in body["error"]["details"])


def test_login_with_wrong_password_is_unauthorized(client, signup):
    signup("alice")
    response = client.post(f"{API}/auth/login", json={"email": "alice@example.com", "password": "nope-nope"})
    assert response.status_code == 401


def test_protected_endpoint_needs_a_valid_token(client):
    assert client.get(f"{API}/projects").status_code == 401
    bad = client.get(f"{API}/projects", headers={"Authorization": "Bearer not-a-real-token"})
    assert bad.status_code == 401


def test_logout_revokes_the_token(client, signup):
    user = signup("alice")
    assert client.post(f"{API}/auth/logout", headers=user["headers"]).status_code == 204
    after = client.get(f"{API}/auth/me", headers=user["headers"])
    assert after.status_code == 401
    assert "revoked" in after.json()["error"]["message"]
