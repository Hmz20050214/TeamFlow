"""
Redis 客户端封装（可选）
Redis 不可用时自动降级，不影响核心业务（注册/登录/任务管理）
"""
import redis.asyncio as aioredis
import logging
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger("teamflow.redis")

_redis_pool = None
_redis_available = False

try:
    _redis_pool = aioredis.ConnectionPool.from_url(
        f"redis://:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
        max_connections=10,
        decode_responses=True,
    )
    _redis_available = True
    logger.info("Redis 连接成功")
except Exception:
    _redis_available = False
    logger.warning("Redis 不可用，黑名单/缓存/限流功能将自动降级")


async def get_redis() -> aioredis.Redis:
    return aioredis.Redis(connection_pool=_redis_pool) if _redis_pool else None


async def add_token_to_blacklist(token: str, expire_seconds: int) -> None:
    if not _redis_available:
        return
    try:
        r = await get_redis()
        await r.setex(f"blacklist:token:{token}", expire_seconds, "1")
    except Exception:
        pass


async def is_token_blacklisted(token: str) -> bool:
    if not _redis_available:
        return False
    try:
        r = await get_redis()
        return await r.exists(f"blacklist:token:{token}") > 0
    except Exception:
        return False
