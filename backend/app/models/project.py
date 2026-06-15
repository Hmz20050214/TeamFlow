"""
项目与看板模型
包含项目（Project）、项目成员（ProjectMember）、看板列（KanbanBoard）
"""
from sqlalchemy import String, BigInteger, ForeignKey, Enum as SAEnum, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class ProjectStatus(str, enum.Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class ProjectMemberRole(str, enum.Enum):
    """项目级角色"""
    ADMIN = "admin"       # 管理员 — 可管理项目设置、成员
    MEMBER = "member"     # 成员 — 可操作任务
    GUEST = "guest"       # 访客 — 只读


class Project(BaseModel):
    __tablename__ = "project"

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="项目名称")
    description: Mapped[str] = mapped_column(Text, nullable=True, comment="项目描述")
    status: Mapped[ProjectStatus] = mapped_column(
        SAEnum(ProjectStatus), default=ProjectStatus.ACTIVE, nullable=False, comment="项目状态"
    )
    owner_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False, comment="创建者"
    )

    owner = relationship("User", back_populates="projects")
    members = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
    boards = relationship("KanbanBoard", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    files = relationship("File", back_populates="project", cascade="all, delete-orphan")


class ProjectMember(BaseModel):
    __tablename__ = "project_member"

    project_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("project.id"), nullable=False, comment="项目ID")
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False, comment="用户ID")
    role: Mapped[ProjectMemberRole] = mapped_column(
        SAEnum(ProjectMemberRole), default=ProjectMemberRole.MEMBER, nullable=False, comment="项目角色"
    )

    project = relationship("Project", back_populates="members")
    user = relationship("User", back_populates="member_of")


class KanbanBoard(BaseModel):
    """看板列 — 项目下的任务分组列"""
    __tablename__ = "kanban_board"

    project_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("project.id"), nullable=False, comment="所属项目")
    name: Mapped[str] = mapped_column(String(50), nullable=False, comment="列名称")
    color: Mapped[str] = mapped_column(String(20), default="#0066cc", comment="列标识颜色")
    sort_order: Mapped[int] = mapped_column(default=0, comment="排序序号")

    project = relationship("Project", back_populates="boards")
    tasks = relationship("Task", back_populates="board", lazy="dynamic")
