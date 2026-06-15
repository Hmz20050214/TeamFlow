"""
Celery 异步任务配置
使用 RabbitMQ 作为消息队列，Redis 作为结果后端
"""
from celery import Celery
from celery.schedules import crontab
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "teamflow",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.notification_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# 定时任务调度
celery_app.conf.beat_schedule = {
    # 每天凌晨 2:00 扫描逾期任务
    "scan-overdue-tasks-daily": {
        "task": "app.tasks.notification_tasks.scan_overdue_tasks",
        "schedule": crontab(hour=2, minute=0),
    },
}
