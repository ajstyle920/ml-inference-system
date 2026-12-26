import json
import logging
import time

import redis

from app.core.config import settings
from app.core.metrics import CACHE_LOOKUPS

logger = logging.getLogger(__name__)

# Short timeouts, so a slow Redis cannot hold up a prediction for long.
redis_client = (
    redis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    if settings.REDIS_URL
    else None
)


class CircuitBreaker:
    """Stops using Redis for a few seconds after it fails.

    Without this, every request would wait for the timeout while Redis is frozen.
    """

    def __init__(self, pause_seconds: float = 5):
        self.pause_seconds = pause_seconds
        self.is_failing = False
        self.next_try = 0.0

    def allows_call(self) -> bool:
        if not self.is_failing:
            return True
        if time.monotonic() < self.next_try:
            return False
        # The pause is over. This request tests Redis, the others still skip it.
        self.next_try = time.monotonic() + self.pause_seconds
        return True

    def record_success(self) -> None:
        self.is_failing = False

    def record_failure(self) -> None:
        self.is_failing = True
        self.next_try = time.monotonic() + self.pause_seconds


breaker = CircuitBreaker()


def get_cached_prediction(key: str) -> float | None:
    """Return the cached price, or None if the model has to calculate it."""
    if redis_client is None:
        return None
    if not breaker.allows_call():
        CACHE_LOOKUPS.labels("unavailable").inc()
        return None

    try:
        value = redis_client.get(key)
    except redis.RedisError as exc:
        breaker.record_failure()
        CACHE_LOOKUPS.labels("unavailable").inc()
        logger.warning("Redis failed, using the model instead: %s", exc)
        return None

    breaker.record_success()
    try:
        # json.loads only reads data. eval() would have executed it as code.
        price = float(json.loads(value)) if value is not None else None
    except (ValueError, TypeError):
        logger.warning("Ignored an invalid cache entry")
        price = None

    CACHE_LOOKUPS.labels("miss" if price is None else "hit").inc()
    return price


def set_cached_prediction(key: str, value: float) -> None:
    """Save the price with an expiry time. A cache failure never breaks a request."""
    if redis_client is None or not breaker.allows_call():
        return
    try:
        redis_client.set(key, json.dumps(value), ex=settings.CACHE_TTL_SECONDS)
        breaker.record_success()
    except redis.RedisError as exc:
        breaker.record_failure()
        logger.warning("Could not save to the cache: %s", exc)


def cache_status() -> str:
    if redis_client is None:
        return "disabled"
    try:
        redis_client.ping()
        return "up"
    except redis.RedisError:
        return "down"
