"""
通知模型
多类型通知：任务指派、@提及、逾期提醒、系统公告
"""
from sqlalchemy import String, BigInteger, ForeignKey, Enum as SAEnum, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class NotificationType(str, enum.Enum):
    TASK_ASSIGN = "task_assign"       # 任务指派
    AT_MENTION = "at_mention"         # @提及
    OVERDUE = "overdue"               # 逾期提醒
    SYSTEM = "system"                 # 系统公告
    PROJECT_INVITE = "project_invite" # 项目邀请
    COMMENT = "comment"               # 评论通知
    STATUS_CHANGE = "status_change"   # 状态变更


class Notification(BaseModel):
    __tablename__ = "notification"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False, comment="接收用户"
    )
    type: Mapped[NotificationType] = mapped_column(
        SAEnum(NotificationType), nullable=False, comment="通知类型"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="通知标题")
    content: Mapped[str] = mapped_column(Text, nullable=True, comment="通知内容")
    related_id: Mapped[int] = mapped_column(
        BigInteger, nullable=True, comment="关联业务ID（任务ID/项目ID等）"
    )
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否已读")

    user = relationship("User", back_populates="notifications")
