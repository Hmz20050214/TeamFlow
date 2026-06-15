"""
任务模型
包含任务（Task）、任务依赖（TaskDependency）、任务操作日志（TaskLog）
"""
from datetime import datetime
from sqlalchemy import String, BigInteger, ForeignKey, Enum as SAEnum, Text, Float, JSON, DateTime, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class TaskStatus(str, enum.Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"


class TaskPriority(str, enum.Enum):
    URGENT = "urgent"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Task(BaseModel):
    __tablename__ = "task"

    project_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("project.id"), nullable=False, comment="所属项目")
    board_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("kanban_board.id"), nullable=True, comment="所属看板列")
    parent_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("task.id"), nullable=True, comment="父任务ID（无限级子任务）"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="任务标题")
    description: Mapped[str] = mapped_column(Text, nullable=True, comment="任务描述（支持Markdown）")
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(TaskStatus), default=TaskStatus.TODO, nullable=False, comment="任务状态"
    )
    priority: Mapped[TaskPriority] = mapped_column(
        SAEnum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False, comment="优先级"
    )
    assignee_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=True, comment="负责人"
    )
    creator_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False, comment="创建人"
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="拖拽排序序号")
    due_date: Mapped[datetime] = mapped_column(DateTime, nullable=True, comment="截止日期")
    estimated_hours: Mapped[float] = mapped_column(Float, nullable=True, comment="预估工时")
    actual_hours: Mapped[float] = mapped_column(Float, nullable=True, comment="实际工时")
    tags: Mapped[dict] = mapped_column(JSON, nullable=True, comment="标签列表 JSON 数组")
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否完成")

    project = relationship("Project", back_populates="tasks")
    board = relationship("KanbanBoard", back_populates="tasks")
    assignee = relationship("User", back_populates="assigned_tasks", foreign_keys=[assignee_id])
    children = relationship("Task", back_populates="parent", cascade="all, delete-orphan")
    parent = relationship("Task", back_populates="children", remote_side="[Task.id]")
    dependencies = relationship("TaskDependency", back_populates="task", foreign_keys="TaskDependency.task_id", cascade="all, delete-orphan")
    logs = relationship("TaskLog", back_populates="task", cascade="all, delete-orphan")


class TaskDependency(BaseModel):
    """任务依赖关系 — 前置任务未完成时阻塞当前任务"""
    __tablename__ = "task_dependency"

    task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("task.id"), nullable=False, comment="当前任务"
    )
    depends_on_task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("task.id"), nullable=False, comment="前置依赖任务"
    )

    task = relationship("Task", back_populates="dependencies", foreign_keys=[task_id])


class TaskLog(BaseModel):
    """任务操作日志 — 全量留痕"""
    __tablename__ = "task_log"

    task_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("task.id"), nullable=False, comment="关联任务")
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False, comment="操作人")
    action: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="操作类型: create/update/delete/status_change/assign/comment"
    )
    old_value: Mapped[str] = mapped_column(Text, nullable=True, comment="变更前值 JSON")
    new_value: Mapped[str] = mapped_column(Text, nullable=True, comment="变更后值 JSON")
    comment: Mapped[str] = mapped_column(Text, nullable=True, comment="操作备注")

    task = relationship("Task", back_populates="logs")
