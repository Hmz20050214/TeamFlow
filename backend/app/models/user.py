"""
用户模型
系统级角色：super_admin（超级管理员）、admin（管理员）、user（普通用户）
"""
from sqlalchemy import String, Boolean, Text, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class SystemRole(str, enum.Enum):
    """系统级角色枚举"""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    USER = "user"


class User(BaseModel):
    __tablename__ = "user"

    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True, comment="用户名")
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, comment="邮箱")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="bcrypt密码哈希")
    role: Mapped[SystemRole] = mapped_column(
        SAEnum(SystemRole), default=SystemRole.USER, nullable=False, comment="系统角色"
    )
    avatar: Mapped[str] = mapped_column(String(500), nullable=True, comment="头像URL")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    # 成员技能标签（JSON数组字符串，如 '["Python","Vue","Docker"]'），供研发Agent做任务分配匹配
    skill_tags: Mapped[str] = mapped_column(Text, nullable=True, default="[]", comment="技能标签JSON数组")

    # 关联
    projects = relationship("Project", back_populates="owner", lazy="dynamic")
    member_of = relationship("ProjectMember", back_populates="user", lazy="dynamic")
    assigned_tasks = relationship("Task", back_populates="assignee", foreign_keys="Task.assignee_id", lazy="dynamic")
    notifications = relationship("Notification", back_populates="user", lazy="dynamic")
