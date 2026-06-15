"""
数据库连接管理 (SQLAlchemy 2.0 异步模式)
支持连接池、自动重连
"""
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings

settings = get_settings()

# 根据数据库类型设置引擎参数
_db_url = settings.DATABASE_URL
_connect_args = {}
if "sqlite" in _db_url:
    _connect_args["check_same_thread"] = False

# 异步引擎，自动管理连接池
engine = create_async_engine(
    _db_url,
    echo=False,
    connect_args=_connect_args,
    pool_size=5 if "sqlite" in _db_url else 20,
    pool_pre_ping="sqlite" not in _db_url,
)

# SQLite 性能优化：启用 WAL 模式，允许并发读写
if "sqlite" in _db_url:
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA cache_size=-8000")  # 8MB cache
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

# 异步会话工厂
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类，所有模型继承此类"""
    pass


async def get_db() -> AsyncSession:
    """FastAPI 依赖注入：获取数据库会话，请求结束后自动关闭"""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
