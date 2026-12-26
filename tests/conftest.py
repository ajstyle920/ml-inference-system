"""Shared setup for all tests. Pytest loads this file automatically."""
import os
from pathlib import Path

# Test-only settings. They must be set before the app is imported,
# because the app refuses to start without them.
os.environ["API_KEY"] = "test-api-key"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret"
os.environ["ADMIN_USERNAME"] = "test-user"
os.environ["ADMIN_PASSWORD"] = "test-password"
os.environ["REDIS_URL"] = ""  # tests never touch a real Redis
os.environ["MODEL_PATH"] = str(
    Path(__file__).parent.parent / "app" / "models" / "model.joblib"
)

import pytest
import redis
from fastapi.testclient import TestClient

from app.cache import redis_cache
from app.main import app


class FakeRedis:
    """A dictionary that behaves like the small part of Redis we use."""

    def __init__(self):
        self.data = {}
        self.expiry = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, ex=None):
        self.data[key] = value
        self.expiry[key] = ex

    def ping(self):
        return True


class BrokenRedis:
    """A Redis that is down: every call fails. It counts how often it was called."""

    calls = 0

    def _fail(self, *args, **kwargs):
        self.calls += 1
        raise redis.ConnectionError("Redis is down")

    get = set = ping = _fail


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def fresh_breaker(monkeypatch):
    """Each test starts with a circuit breaker that has not seen any failure."""
    breaker = redis_cache.CircuitBreaker()
    monkeypatch.setattr(redis_cache, "breaker", breaker)
    return breaker


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(redis_cache, "redis_client", fake)
    return fake


@pytest.fixture
def broken_redis(monkeypatch):
    broken = BrokenRedis()
    monkeypatch.setattr(redis_cache, "redis_client", broken)
    return broken


@pytest.fixture
def headers(client):
    """Log in and return the headers that /predict needs."""
    response = client.post(
        "/login", json={"username": "test-user", "password": "test-password"}
    )
    return {"api-key": "test-api-key", "token": response.json()["access_token"]}


@pytest.fixture
def car():
    return {
        "company": "Maruti",
        "year": 2014,
        "owner": "First",
        "fuel": "Diesel",
        "seller_type": "Individual",
        "transmission": "Manual",
        "km_driven": 145500,
        "mileage_mpg": 55,
        "engine_cc": 1248,
        "max_power_bhp": 74,
        "torque_nm": 190,
        "seats": 5,
    }
