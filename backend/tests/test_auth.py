from tests.conftest import register


def test_register_returns_token_and_user_without_password(client):
    response = client.post(
        "/api/auth/register", json={"full_name": " Alex Demir ", "email": "Alex@Example.com", "password": "correct-horse-battery"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    assert body["user"]["email"] == "alex@example.com"  # lowercased
    assert body["user"]["full_name"] == "Alex Demir"
    assert body["user"]["role"] == "student"
    assert "password" not in str(body).lower().replace("password_hash", "")
    assert "password_hash" not in body["user"]
    assert body["user"]["created_at"].endswith("Z")


def test_password_is_stored_hashed(client, db_session):
    register(client)
    from app.modules.auth.model import User

    stored = db_session.query(User).one()
    assert stored.password_hash != "correct-horse-battery"
    assert stored.password_hash.startswith("$argon2")


def test_duplicate_email_is_conflict(client):
    register(client)
    response = client.post(
        "/api/auth/register", json={"full_name": "Other", "email": "ALEX@example.com", "password": "another-password-1"}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_register_validation_uses_error_format(client):
    response = client.post("/api/auth/register", json={"full_name": "A", "email": "not-an-email", "password": "short"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    fields = {d["field"] for d in error["details"]}
    assert {"email", "password"} <= fields


def test_login_success_and_failures_look_the_same(client):
    register(client)
    ok = client.post("/api/auth/login", json={"email": "alex@example.com", "password": "correct-horse-battery"})
    assert ok.status_code == 200 and ok.json()["access_token"]

    wrong_password = client.post("/api/auth/login", json={"email": "alex@example.com", "password": "nope-nope-nope"})
    unknown_email = client.post("/api/auth/login", json={"email": "who@example.com", "password": "nope-nope-nope"})
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_requires_a_valid_token(client, alex):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    response = alex.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json()["email"] == "alex@example.com"


def test_unauthenticated_requests_get_401_in_error_format(client):
    response = client.get("/api/courses")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
