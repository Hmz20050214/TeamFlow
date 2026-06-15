"""
任务 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ---------- 任务请求 ----------
class TaskCreateRequest(BaseModel):
    board_id: Optional[int] = Field(None, description="所属看板列ID")
    parent_id: Optional[int] = Field(None, description="父任务ID")
    title: str = Field(..., min_length=1, max_length=200, description="任务标题")
    description: Optional[str] = Field(None, description="任务描述")
    priority: str = Field("medium", description="优先级: urgent/high/medium/low")
    assignee_id: Optional[int] = Field(None, description="负责人ID")
    due_date: Optional[datetime] = Field(None, description="截止日期")
    estimated_hours: Optional[float] = Field(None, ge=0, description="预估工时")
    tags: Optional[List[str]] = Field(None, description="标签列表")


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None)
    board_id: Optional[int] = Field(None)
    status: Optional[str] = Field(None, description="todo/in_progress/in_review/done")
    priority: Optional[str] = Field(None, description="urgent/high/medium/low")
    assignee_id: Optional[int] = Field(None)
    due_date: Optional[datetime] = Field(None)
    estimated_hours: Optional[float] = Field(None, ge=0)
    actual_hours: Optional[float] = Field(None, ge=0)
    tags: Optional[List[str]] = Field(None)
    is_completed: Optional[bool] = Field(None)


class TaskReorderRequest(BaseModel):
    board_id: int = Field(..., description="目标看板列ID")
    task_ids: List[int] = Field(..., description="排序后的任务ID列表")


# ---------- 任务依赖 ----------
class AddDependencyRequest(BaseModel):
    depends_on_task_id: int = Field(..., description="前置任务ID")


# ---------- 任务筛选 ----------
class TaskFilterRequest(BaseModel):
    status: Optional[str] = Field(None, description="任务状态")
    priority: Optional[str] = Field(None, description="优先级")
    assignee_id: Optional[int] = Field(None, description="负责人")
    board_id: Optional[int] = Field(None, description="看板列")
    due_before: Optional[datetime] = Field(None, description="截止日期之前")
    due_after: Optional[datetime] = Field(None, description="截止日期之后")
    keyword: Optional[str] = Field(None, description="关键词搜索")
    tags: Optional[List[str]] = Field(None, description="标签筛选")


# ---------- 响应 ----------
class TaskLogResponse(BaseModel):
    id: int
    task_id: int
    user_id: int
    action: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    comment: Optional[str] = None
    create_time: datetime

    class Config:
        from_attributes = True


class TaskDependencyResponse(BaseModel):
    id: int
    task_id: int
    depends_on_task_id: int

    class Config:
        from_attributes = True


class TaskResponse(BaseModel):
    id: int
    project_id: int
    board_id: Optional[int] = None
    parent_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    assignee_id: Optional[int] = None
    creator_id: int
    sort_order: int
    due_date: Optional[datetime] = None
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None
    tags: Optional[list] = None
    is_completed: bool
    create_time: datetime
    update_time: datetime
    # 关联数据
    children: List["TaskResponse"] = []
    dependencies: List[TaskDependencyResponse] = []
    logs: List[TaskLogResponse] = []

    class Config:
        from_attributes = True


class TaskSimpleResponse(BaseModel):
    """精简任务响应，用于列表展示"""
    id: int
    project_id: int
    board_id: Optional[int] = None
    parent_id: Optional[int] = None
    title: str
    status: str
    priority: str
    assignee_id: Optional[int] = None
    sort_order: int
    due_date: Optional[datetime] = None
    is_completed: bool
    tags: Optional[list] = None
    child_count: int = 0

    class Config:
        from_attributes = True
