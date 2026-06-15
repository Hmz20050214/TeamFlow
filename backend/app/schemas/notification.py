"""
通知 Pydantic 模型
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    type: str
    title: str
    content: Optional[str] = None
    related_id: Optional[int] = None
    is_read: bool
    create_time: datetime

    class Config:
        from_attributes = True


class NotificationUnreadCount(BaseModel):
    count: int
