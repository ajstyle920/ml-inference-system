import json
import redis
from app.core.config import settings

redis_client = redis.Redis.from_url(settings.REDIS_URL)

#we will assume that the input and response are alredy stored in cached server.
def get_cached_prediction(key: str):
    cached = redis_client.get(key)
    if cached:
        return json.loads(cached)
    return None


def set_cached_prediction(key: str, value: dict, expiry: int = 3600):
    redis_client.setex(key, expiry, json.dumps(value))