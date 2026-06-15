"""
通知接口路由
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse, PaginatedData
from app.models.user import User
from app.schemas.notification import NotificationResponse, NotificationUnreadCount
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get("", response_model=ApiResponse, summary="获取通知列表")
async def get_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    notifications, total = await NotificationService.get_user_notifications(db, user.id, page, page_size, unread_only)
    data = PaginatedData(
        items=[NotificationResponse.model_validate(n) for n in notifications],
        total=total, page=page, page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    ).model_dump()
    return ApiResponse.ok(data=data)


@router.get("/unread-count", response_model=ApiResponse[NotificationUnreadCount], summary="获取未读通知数")
async def get_unread_count(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    count = await NotificationService.get_unread_count(db, user.id)
    return ApiResponse.ok(data=NotificationUnreadCount(count=count))


@router.put("/{notification_id}/read", response_model=ApiResponse, summary="标记为已读")
async def mark_as_read(notification_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await NotificationService.mark_as_read(db, notification_id, user.id)
    return ApiResponse.ok(message="已标记为已读")


@router.put("/read-all", response_model=ApiResponse, summary="全部标记为已读")
async def mark_all_as_read(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await NotificationService.mark_all_as_read(db, user.id)
    return ApiResponse.ok(message="全部标记为已读")
