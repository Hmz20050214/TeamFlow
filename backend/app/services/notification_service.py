"""
通知业务逻辑层
"""
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import NotFoundException
from app.models.notification import Notification, NotificationType
from app.schemas.notification import NotificationResponse


class NotificationService:

    @staticmethod
    async def create(db: AsyncSession, user_id: int, type: NotificationType, title: str, content: str = None, related_id: int = None) -> NotificationResponse:
        notif = Notification(
            user_id=user_id, type=type, title=title, content=content, related_id=related_id
        )
        db.add(notif)
        await db.flush()
        return NotificationResponse.model_validate(notif)

    @staticmethod
    async def get_user_notifications(db: AsyncSession, user_id: int, page: int = 1, page_size: int = 20, unread_only: bool = False) -> tuple[list[Notification], int]:
        """获取用户通知列表"""
        conditions = [Notification.user_id == user_id]
        if unread_only:
            conditions.append(Notification.is_read == False)

        count_q = select(func.count()).select_from(Notification).where(*conditions)
        total = (await db.execute(count_q)).scalar() or 0

        q = select(Notification).where(*conditions).order_by(Notification.create_time.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(q)
        return list(result.scalars().all()), total

    @staticmethod
    async def mark_as_read(db: AsyncSession, notification_id: int, user_id: int) -> None:
        """标记单条通知为已读"""
        result = await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id))
        notif = result.scalar_one_or_none()
        if not notif:
            raise NotFoundException(message="通知不存在")
        notif.is_read = True
        await db.flush()

    @staticmethod
    async def mark_all_as_read(db: AsyncSession, user_id: int) -> None:
        """批量标记所有通知为已读"""
        await db.execute(
            update(Notification).where(Notification.user_id == user_id, Notification.is_read == False).values(is_read=True)
        )
        await db.flush()

    @staticmethod
    async def get_unread_count(db: AsyncSession, user_id: int) -> int:
        """获取未读通知数量"""
        count_q = select(func.count()).select_from(Notification).where(Notification.user_id == user_id, Notification.is_read == False)
        result = await db.execute(count_q)
        return result.scalar() or 0
