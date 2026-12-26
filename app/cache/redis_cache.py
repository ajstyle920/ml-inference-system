import json
import logging

import redis

from app.core.config import settings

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


def get_cached_prediction(key: str) -> float | None:
    """Return the cached price, or None if it is not cached or Redis is down."""
    if redis_client is None:
        return None
    try:
        value = redis_client.get(key)
        # json.loads only reads data. eval() would have executed it as code.
        return float(json.loads(value)) if value is not None else None
    except (redis.RedisError, ValueError, TypeError) as exc:
        logger.warning("Cache read failed, using the model instead: %s", exc)
        return None


def set_cached_prediction(key: str, value: float) -> None:
    """Save the price with an expiry time. A cache failure never breaks a request."""
    if redis_client is None:
        return
    try:
        redis_client.set(key, json.dumps(value), ex=settings.CACHE_TTL_SECONDS)
    except redis.RedisError as exc:
        logger.warning("Cache write failed: %s", exc)


def cache_status() -> str:
    if redis_client is None:
        return "disabled"
    try:
        redis_client.ping()
        return "up"
    except redis.RedisError:
        return "down"
