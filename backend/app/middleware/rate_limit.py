"""
滑动窗口接口限流中间件
基于 IP 地址 + Redis 有序集合实现
"""
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from app.utils.redis_utils import check_rate_limit
from app.core.config import get_settings

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """全局限流中间件 — 按客户端 IP 限制请求频率"""

    def __init__(self, app, max_requests: int = None, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests or settings.RATE_LIMIT_PER_MINUTE
        self.window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next):
        # 跳过静态资源和健康检查
        if request.url.path in ("/health", "/docs", "/redoc", "/openapi.json"):
            return await call_next(request)

        # 获取客户端 IP
        client_ip = request.client.host if request.client else "unknown"
        rate_key = f"rate_limit:{client_ip}"

        # 检查限流
        allowed = await check_rate_limit(rate_key, self.max_requests, self.window_seconds)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"code": 429, "message": "请求过于频繁，请稍后重试", "data": None},
            )

        return await call_next(request)
