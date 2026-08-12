import uuid
import logging
import contextvars
from fastapi import Request, Response

# 1. Create the thread-safe context variable
correlation_id_var = contextvars.ContextVar("correlation_id", default="UNKNOWN")

# 2. Create the filter that attaches the ID to log records
class CorrelationIdFilter(logging.Filter):
    def filter(self, record):
        record.correlation_id = correlation_id_var.get()
        return True

# 3. The pure async middleware function (no decorators)
async def correlation_id_middleware(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    token = correlation_id_var.set(correlation_id)
    
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"HTTP Request Picked Up: {request.method} {request.url.path}")
        response: Response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        logger.info(f"HTTP Response Generated. Status: {response.status_code}")
        return response
    finally:
        correlation_id_var.reset(token)