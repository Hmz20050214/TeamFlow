"""
项目与看板 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ---------- 项目请求 ----------
class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="项目名称")
    description: Optional[str] = Field(None, description="项目描述")


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="项目名称")
    description: Optional[str] = Field(None, description="项目描述")
    status: Optional[str] = Field(None, description="项目状态: active/archived")


# ---------- 项目成员 ----------
class AddMemberRequest(BaseModel):
    user_id: int = Field(..., description="用户ID")
    role: str = Field("member", description="角色: admin/member/guest")


class UpdateMemberRequest(BaseModel):
    role: str = Field(..., description="角色: admin/member/guest")


# ---------- 看板列 ----------
class BoardCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="列名称")
    color: str = Field("#0066cc", max_length=20, description="颜色")


class BoardUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, description="列名称")
    color: Optional[str] = Field(None, description="颜色")
    sort_order: Optional[int] = Field(None, description="排序序号")


class BoardReorderRequest(BaseModel):
    board_ids: List[int] = Field(..., description="排序后的列ID列表")


# ---------- 响应 ----------
class BoardResponse(BaseModel):
    id: int
    project_id: int
    name: str
    color: str
    sort_order: int
    create_time: datetime

    class Config:
        from_attributes = True


class MemberResponse(BaseModel):
    id: int
    user_id: int
    username: str = ""
    email: str = ""
    role: str
    avatar: Optional[str] = None

    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    status: str
    owner_id: int
    create_time: datetime
    update_time: datetime
    member_count: int = 0
    task_count: int = 0

    class Config:
        from_attributes = True
