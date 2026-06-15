"""
请求日志中间件
记录每个请求的方法、路径、耗时和状态码
"""
import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("teamflow.access")


class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = (time.perf_counter() - start) * 1000  # 毫秒
        logger.info(
            f"{request.method} {request.url.path} | {response.status_code} | {elapsed:.1f}ms | {request.client.host}"
        )
        return response
