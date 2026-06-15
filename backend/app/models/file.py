"""
文件管理模型
包含文件（File）、文件版本（FileVersion）
"""
from sqlalchemy import String, BigInteger, ForeignKey, Integer, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class File(BaseModel):
    __tablename__ = "file"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("project.id"), nullable=False, comment="所属项目"
    )
    task_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("task.id"), nullable=True, comment="关联任务（可选）"
    )
    uploader_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False, comment="上传者"
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False, comment="原始文件名")
    file_path: Mapped[str] = mapped_column(String(500), nullable=False, comment="MinIO对象路径")
    file_size: Mapped[int] = mapped_column(Integer, default=0, comment="文件大小(字节)")
    mime_type: Mapped[str] = mapped_column(String(100), nullable=True, comment="MIME类型")
    version: Mapped[int] = mapped_column(Integer, default=1, comment="当前版本号")
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, comment="软删除标记")

    project = relationship("Project", back_populates="files")
    versions = relationship("FileVersion", back_populates="file", lazy="dynamic", cascade="all, delete-orphan")


class FileVersion(BaseModel):
    """文件版本历史"""
    __tablename__ = "file_version"

    file_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("file.id"), nullable=False, comment="关联文件")
    version: Mapped[int] = mapped_column(Integer, nullable=False, comment="版本号")
    file_path: Mapped[str] = mapped_column(String(500), nullable=False, comment="该版本MinIO路径")
    file_size: Mapped[int] = mapped_column(Integer, default=0, comment="该版本文件大小")
    uploader_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False, comment="上传者")

    file = relationship("File", back_populates="versions")
