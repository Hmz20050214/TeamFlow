"""
TeamFlow 后端入口
FastAPI 应用初始化、中间件注册、路由挂载
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.database import engine, Base

settings = get_settings()
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化资源，关闭时释放资源"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"{settings.APP_NAME} v{settings.APP_VERSION} 启动中...")

    # 自动创建数据库表（开发/首次启动用，生产环境请用 Alembic 迁移）
    import app.models  # noqa: F401 — 确保所有模型注册到 Base.metadata
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表检查/创建完成")

    yield
    logger.info(f"{settings.APP_NAME} 已关闭")


# ---------- 创建 FastAPI 应用 ----------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="智能团队任务协作平台 API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------- CORS 跨域配置 ----------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite 默认端口
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- 注册全局异常处理器 ----------
register_exception_handlers(app)

# ---------- 注册访问日志中间件 ----------
from app.middleware.logging import AccessLogMiddleware
app.add_middleware(AccessLogMiddleware)

# ---------- 注册限流中间件 ----------
from app.middleware.rate_limit import RateLimitMiddleware
app.add_middleware(RateLimitMiddleware)

# ---------- 健康检查接口 ----------
@app.get("/health", tags=["系统"])
async def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}


# ---------- 挂载业务模块路由 ----------
from app.api.auth import router as auth_router
from app.api.projects import router as project_router
from app.api.tasks import router as task_router
from app.api.files import router as file_router
from app.api.notifications import router as notification_router
from app.api.stats import router as stats_router
from app.api.audit import router as audit_router
from app.api.ai import router as ai_router

app.include_router(auth_router, prefix=f"{settings.API_PREFIX}/auth", tags=["认证"])
app.include_router(project_router, prefix=f"{settings.API_PREFIX}/projects", tags=["项目"])
app.include_router(task_router, prefix=f"{settings.API_PREFIX}/tasks", tags=["任务"])
app.include_router(file_router, prefix=f"{settings.API_PREFIX}/files", tags=["文件"])
app.include_router(notification_router, prefix=f"{settings.API_PREFIX}/notifications", tags=["通知"])
app.include_router(stats_router, prefix=f"{settings.API_PREFIX}/stats", tags=["统计"])
app.include_router(audit_router, prefix=f"{settings.API_PREFIX}/audit", tags=["审计"])
app.include_router(ai_router, prefix=f"{settings.API_PREFIX}/ai", tags=["AI 智能助手"])

# ---------- WebSocket Socket.IO 挂载 ----------
import socketio
from app.core.socketio_server import sio
socketio_app = socketio.ASGIApp(sio, other_asgi_app=app)

# 将 Socket.IO 路径挂载到 FastAPI
app.mount("/ws", socketio_app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
