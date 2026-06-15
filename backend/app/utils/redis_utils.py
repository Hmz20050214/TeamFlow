"""
Redis 高级工具集
- 热点数据缓存装饰器
- 滑动窗口限流
- 分布式锁
Redis 不可用时全部自动降级，不阻塞主业务
"""
import json
import time
import asyncio
import functools
from typing import Callable
from app.core.redis_client import get_redis, _redis_available
import logging

logger = logging.getLogger("teamflow.redis")


# ---------- 缓存装饰器 ----------
def cache_result(prefix: str, ttl: int = 300):
    """缓存异步函数结果到 Redis，Redis 不可用时跳过缓存直接执行"""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            if not _redis_available:
                return await func(*args, **kwargs)

            key_parts = [prefix] + [str(a) for a in args] + [f"{k}={v}" for k, v in sorted(kwargs.items())]
            cache_key = ":".join(key_parts)

            try:
                r = await get_redis()
                cached = await r.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception:
                pass

            result = await func(*args, **kwargs)
            try:
                r = await get_redis()
                await r.setex(cache_key, ttl, json.dumps(result, default=str))
            except Exception:
                pass
            return result
        return wrapper
    return decorator


# ---------- 滑动窗口限流 ----------
async def check_rate_limit(key: str, max_requests: int = 60, window_seconds: int = 60) -> bool:
    """Redis 不可用时始终放行"""
    if not _redis_available:
        return True
    try:
        r = await get_redis()
        now = time.time()
        window_start = now - window_seconds

        pipe = r.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        pipe.zadd(key, {str(now): now})
        pipe.expire(key, window_seconds + 10)
        results = await pipe.execute()

        return results[1] < max_requests
    except Exception:
        return True


# ---------- 分布式锁（简化：Redis 不可用时跳过锁）----------
class RedisDistributedLock:

    def __init__(self, resource_key: str, ttl: int = 10):
        self.redis_key = f"lock:{resource_key}"
        self.ttl = ttl
        self.lock_value = str(time.time())

    async def acquire(self) -> bool:
        if not _redis_available:
            return True
        try:
            r = await get_redis()
            result = await r.set(self.redis_key, self.lock_value, nx=True, ex=self.ttl)
            return bool(result)
        except Exception:
            return True

    async def release(self):
        if not _redis_available:
            return
        try:
            r = await get_redis()
            lua_script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
            """
            await r.eval(lua_script, 1, self.redis_key, self.lock_value)
        except Exception:
            pass

    async def __aenter__(self):
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.release()
