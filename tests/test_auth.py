from jose import jwt

from app.core.security import create_access_token


def test_correct_login_returns_a_token(client):
    response = client.post(
        "/login", json={"username": "test-user", "password": "test-password"}
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_wrong_password_is_rejected(client):
    response = client.post(
        "/login", json={"username": "test-user", "password": "wrong"}
    )
    assert response.status_code == 401


def test_wrong_api_key_is_rejected(client, headers, car):
    headers["api-key"] = "wrong"
    assert client.post("/predict", json=car, headers=headers).status_code == 403


def test_token_signed_with_another_secret_is_rejected(client, headers, car):
    headers["token"] = jwt.encode({"sub": "test-user"}, "secret", algorithm="HS256")
    assert client.post("/predict", json=car, headers=headers).status_code == 401


def test_expired_token_is_rejected(client, headers, car):
    headers["token"] = create_access_token({"sub": "test-user"}, expire_minutes=-1)
    assert client.post("/predict", json=car, headers=headers).status_code == 401
