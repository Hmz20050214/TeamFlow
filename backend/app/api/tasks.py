"""
任务管理接口路由
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.schemas.task import (
    TaskCreateRequest, TaskUpdateRequest, TaskReorderRequest,
    TaskResponse, TaskSimpleResponse, TaskLogResponse, AddDependencyRequest,
)
from app.services.task_service import TaskService

router = APIRouter()


# ---- 任务 CRUD ----
@router.post("/project/{project_id}", response_model=ApiResponse[TaskResponse], summary="创建任务")
async def create_task(project_id: int, req: TaskCreateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await TaskService.create_task(db, project_id, user.id, req)
    return ApiResponse.created(data=data, message="任务创建成功")


@router.get("/{task_id}", response_model=ApiResponse[TaskResponse], summary="获取任务详情")
async def get_task(task_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await TaskService.get_task(db, task_id)
    return ApiResponse.ok(data=data)


@router.put("/{task_id}", response_model=ApiResponse[TaskResponse], summary="更新任务")
async def update_task(task_id: int, req: TaskUpdateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await TaskService.update_task(db, task_id, user.id, req)
    return ApiResponse.ok(data=data, message="任务更新成功")


@router.delete("/{task_id}", response_model=ApiResponse, summary="删除任务")
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await TaskService.delete_task(db, task_id)
    return ApiResponse.ok(message="任务已删除")


# ---- 看板列下的任务 ----
@router.get("/board/{board_id}", response_model=ApiResponse[list[TaskSimpleResponse]], summary="获取看板列任务")
async def get_board_tasks(board_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await TaskService.get_tasks_by_board(db, board_id)
    return ApiResponse.ok(data=data)


@router.put("/reorder", response_model=ApiResponse, summary="任务拖拽排序")
async def reorder_tasks(req: TaskReorderRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await TaskService.reorder_tasks(db, req)
    return ApiResponse.ok(message="排序已更新")


# ---- 任务筛选与搜索 ----
@router.get("/project/{project_id}/filter", response_model=ApiResponse, summary="多条件筛选任务")
async def filter_tasks(
    project_id: int,
    status: str = Query(None), priority: str = Query(None),
    assignee_id: int = Query(None), board_id: int = Query(None),
    keyword: str = Query(None), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    filters = {k: v for k, v in {
        "status": status, "priority": priority, "assignee_id": assignee_id,
        "board_id": board_id, "keyword": keyword,
    }.items() if v is not None}
    data = await TaskService.filter_tasks(db, project_id, filters, page, page_size)
    return ApiResponse.ok(data=data)


# ---- 子任务 ----
@router.post("/{parent_id}/subtask", response_model=ApiResponse[TaskResponse], summary="创建子任务")
async def create_subtask(parent_id: int, req: TaskCreateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    task = await TaskService.get_task(db, parent_id)
    data = await TaskService.create_subtask(db, task.project_id, parent_id, user.id, req)
    return ApiResponse.created(data=data, message="子任务创建成功")


# ---- 任务依赖 ----
@router.post("/{task_id}/dependencies", response_model=ApiResponse, summary="添加任务依赖")
async def add_dependency(task_id: int, req: AddDependencyRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await TaskService.add_dependency(db, task_id, req)
    return ApiResponse.created(message="依赖关系添加成功")


@router.delete("/{task_id}/dependencies/{dep_id}", response_model=ApiResponse, summary="移除任务依赖")
async def remove_dependency(task_id: int, dep_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await TaskService.remove_dependency(db, dep_id)
    return ApiResponse.ok(message="依赖关系已移除")


# ---- 操作日志 ----
@router.get("/{task_id}/logs", response_model=ApiResponse[list[TaskLogResponse]], summary="获取任务操作日志")
async def get_task_logs(task_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await TaskService.get_task_logs(db, task_id)
    return ApiResponse.ok(data=data)
