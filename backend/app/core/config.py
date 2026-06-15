"""
TeamFlow 全局配置管理
所有敏感配置通过环境变量注入，提供 .env.example 模板
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用全局配置，自动读取 .env 文件与环境变量"""

    # --- 应用 ---
    APP_NAME: str = "TeamFlow"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"
    API_PREFIX: str = "/api/v1"

    # --- 数据库（默认使用 SQLite 本地开发，生产环境用 MySQL）---
    DATABASE_URL: str = "sqlite+aiosqlite:///./teamflow.db"
    # 示例 MySQL URL: mysql+aiomysql://teamflow:teamflow123@127.0.0.1:3306/teamflow

    # --- Redis（可选，不可用时自动降级）---
    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    # --- RabbitMQ ---
    RABBITMQ_HOST: str = "127.0.0.1"
    RABBITMQ_PORT: int = 5672
    RABBITMQ_USER: str = "teamflow"
    RABBITMQ_PASSWORD: str = "teamflow123"

    # --- MinIO ---
    MINIO_ENDPOINT: str = "127.0.0.1:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin123"
    MINIO_BUCKET: str = "teamflow"
    MINIO_SECURE: bool = False

    # --- JWT ---
    JWT_SECRET_KEY: str = "jwt-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- 豆包 AI ---
    DOUBAO_API_KEY: str = ""
    DOUBAO_MODEL: str = "glm-4-7-251222"
    DOUBAO_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    AI_ENABLED: bool = False

    # --- Celery ---
    CELERY_BROKER_URL: str = "amqp://teamflow:teamflow123@127.0.0.1:5672//"
    CELERY_RESULT_BACKEND: str = "redis://:teamflow123@127.0.0.1:6379/1"

    # --- 限流 ---
    RATE_LIMIT_PER_MINUTE: int = 60

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """单例模式获取配置，避免重复读取"""
    return Settings()
