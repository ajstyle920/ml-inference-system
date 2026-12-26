from fastapi import APIRouter

from app.cache.redis_cache import cache_status
from app.services.model_service import MODEL_VERSION

router = APIRouter()


@router.get("/health")
def health():
    # Status stays "ok" when the cache is down, because predictions still work.
    return {"status": "ok", "model_version": MODEL_VERSION, "cache": cache_status()}
