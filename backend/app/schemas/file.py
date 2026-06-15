"""
文件管理 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FileVersionResponse(BaseModel):
    id: int
    file_id: int
    version: int
    file_size: int
    uploader_id: int
    create_time: datetime

    class Config:
        from_attributes = True


class FileResponse(BaseModel):
    id: int
    project_id: int
    task_id: Optional[int] = None
    uploader_id: int
    filename: str
    file_size: int
    mime_type: Optional[str] = None
    version: int
    is_deleted: bool
    create_time: datetime
    update_time: datetime

    class Config:
        from_attributes = True
