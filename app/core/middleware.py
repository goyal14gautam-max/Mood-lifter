import time
import uuid
import logging
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.metrics import metrics_store

logger = logging.getLogger('moodsong.request')


class TraceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        trace_id = str(uuid.uuid4())
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            'request',
            extra={
                'trace_id': trace_id,
                'path': request.url.path,
                'method': request.method,
                'status': response.status_code,
                'duration_ms': duration_ms,
            },
        )
        metrics_store.record(request.url.path, response.status_code, duration_ms)
        response.headers['x-trace-id'] = trace_id
        return response
