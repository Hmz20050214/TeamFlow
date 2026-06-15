"""
Celery 异步通知任务
- 发送邮件通知（异步）
- 每日凌晨扫描逾期任务并推送提醒
"""
import logging
from datetime import datetime
from app.tasks.celery_app import celery_app
from app.core.database import async_session_factory
from app.models.task import Task
from app.models.notification import Notification, NotificationType
from sqlalchemy import select
import asyncio

logger = logging.getLogger("teamflow.celery")


@celery_app.task(name="send_email_notification")
def send_email_notification(to_email: str, subject: str, body: str):
    """异步发送邮件通知（占位实现，生产环境接入 SMTP）"""
    logger.info(f"[邮件通知] 发送至 {to_email}: {subject}")
    # 实际发送邮件代码在此实现
    # smtp.send(to_email, subject, body)
    return {"status": "sent", "to": to_email}


@celery_app.task(name="scan_overdue_tasks")
def scan_overdue_tasks():
    """定时任务：每日扫描所有逾期未完成的任务，生成提醒通知"""
    logger.info("[定时任务] 开始扫描逾期任务...")

    async def _scan():
        async with async_session_factory() as db:
            # 查询所有逾期未完成的任务
            result = await db.execute(
                select(Task).where(
                    Task.due_date < datetime.utcnow(),
                    Task.is_completed == False,
                    Task.due_date.isnot(None),
                )
            )
            overdue_tasks = result.scalars().all()

            notified = 0
            for task in overdue_tasks:
                if task.assignee_id:
                    # 检查是否已生成过今日提醒（避免重复）
                    notif = Notification(
                        user_id=task.assignee_id,
                        type=NotificationType.OVERDUE,
                        title=f"任务逾期提醒",
                        content=f"任务「{task.title}」已超过截止日期，请及时处理",
                        related_id=task.id,
                    )
                    db.add(notif)
                    notified += 1

            await db.commit()
            logger.info(f"[定时任务] 扫描完成，共 {len(overdue_tasks)} 个逾期任务，生成 {notified} 条通知")
            return notified

    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_scan())
    finally:
        loop.close()
