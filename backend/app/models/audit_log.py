"""
系统审计日志模型
全平台关键操作留痕，支持管理员按条件查询
"""
from sqlalchemy import String, BigInteger, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseModel


class AuditLog(BaseModel):
    __tablename__ = "audit_log"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=True, comment="操作用户ID（系统操作可为空）")
    action: Mapped[str] = mapped_column(String(50), nullable=False, comment="操作类型: create/update/delete/login/logout/export")
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="资源类型: user/project/task/file/board")
    resource_id: Mapped[int] = mapped_column(BigInteger, nullable=True, comment="资源ID")
    detail: Mapped[str] = mapped_column(Text, nullable=True, comment="操作详情描述")
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True, comment="客户端IP")
    extra: Mapped[dict] = mapped_column(JSON, nullable=True, comment="额外信息 JSON")
