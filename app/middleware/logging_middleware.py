import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Write one log line per request: method, path, status and time taken."""

    async def dispatch(self, request, call_next):
        start = time.perf_counter()
        status_code = 500  # used if the request crashes before a response exists
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.info(
                "%s %s -> %s (%.1f ms)",
                request.method, request.url.path, status_code, duration_ms,
            )
