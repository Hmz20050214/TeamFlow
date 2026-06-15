"""
模型统一导出
导入所有模型，确保 Alembic 能检测到完整的 Base.metadata
"""
from app.models.base import BaseModel
from app.models.user import User, SystemRole
from app.models.project import Project, ProjectMember, ProjectMemberRole, ProjectStatus, KanbanBoard
from app.models.task import Task, TaskStatus, TaskPriority, TaskDependency, TaskLog
from app.models.file import File, FileVersion
from app.models.notification import Notification, NotificationType
from app.models.audit_log import AuditLog

__all__ = [
    "BaseModel",
    "User", "SystemRole",
    "Project", "ProjectMember", "ProjectMemberRole", "ProjectStatus", "KanbanBoard",
    "Task", "TaskStatus", "TaskPriority", "TaskDependency", "TaskLog",
    "File", "FileVersion",
    "Notification", "NotificationType",
]
