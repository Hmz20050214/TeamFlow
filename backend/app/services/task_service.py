"""
任务业务逻辑层
"""
import json
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.dao.task_dao import TaskDAO, TaskDependencyDAO, TaskLogDAO
from app.core.exceptions import BusinessException, NotFoundException, ForbiddenException
from app.schemas.task import (
    TaskCreateRequest, TaskUpdateRequest, TaskReorderRequest,
    TaskResponse, TaskSimpleResponse, TaskLogResponse, AddDependencyRequest,
)
from app.core.response import PaginatedData
from app.models.task import Task


class TaskService:

    @staticmethod
    async def create_task(db: AsyncSession, project_id: int, creator_id: int, req: TaskCreateRequest) -> TaskResponse:
        data = req.model_dump(exclude_none=True)
        # 设置默认排序
        if req.board_id:
            max_order = await TaskDAO.get_max_sort_order(db, req.board_id)
            data["sort_order"] = max_order + 1
        # 处理 tags 为 JSON
        if data.get("tags"):
            data["tags"] = json.dumps(data["tags"])
        task = await TaskDAO.create(db, project_id, creator_id, **data)

        # 记录创建日志
        await TaskLogDAO.create(db, task.id, creator_id, "create", comment=f"创建了任务「{task.title}」")
        return await TaskService._get_task_response(db, task.id)

    @staticmethod
    async def get_task(db: AsyncSession, task_id: int) -> TaskResponse:
        task = await TaskDAO.get_by_id(db, task_id)
        if not task:
            raise NotFoundException(message="任务不存在")
        return TaskService._to_response(task)

    @staticmethod
    async def update_task(db: AsyncSession, task_id: int, user_id: int, req: TaskUpdateRequest) -> TaskResponse:
        task = await TaskDAO.get_by_id(db, task_id)
        if not task:
            raise NotFoundException(message="任务不存在")

        updates = req.model_dump(exclude_none=True)
        # 将 tags 转为 JSON 字符串存储
        if "tags" in updates and updates["tags"] is not None:
            updates["tags"] = json.dumps(updates["tags"])

        # 记录变更日志（将重要变更写入注释）
        changes = []
        if "status" in updates:
            changes.append(f"状态: {task.status.value} → {updates['status']}")
        if "assignee_id" in updates:
            changes.append(f"负责人已变更")
        if "priority" in updates:
            changes.append(f"优先级: {task.priority.value} → {updates['priority']}")

        await TaskDAO.update(db, task, **updates)

        if changes:
            await TaskLogDAO.create(db, task.id, user_id, "update", comment="; ".join(changes))
        return await TaskService._get_task_response(db, task.id)

    @staticmethod
    async def delete_task(db: AsyncSession, task_id: int) -> None:
        task = await TaskDAO.get_by_id(db, task_id)
        if not task:
            raise NotFoundException(message="任务不存在")
        await TaskDAO.delete(db, task)

    @staticmethod
    async def reorder_tasks(db: AsyncSession, req: TaskReorderRequest) -> None:
        await TaskDAO.reorder(db, req.board_id, req.task_ids)

    @staticmethod
    async def get_tasks_by_board(db: AsyncSession, board_id: int) -> list[TaskSimpleResponse]:
        tasks = await TaskDAO.get_by_board(db, board_id)
        return [TaskService._to_simple_response(t) for t in tasks]

    @staticmethod
    async def get_tasks_by_project(db: AsyncSession, project_id: int) -> list[TaskSimpleResponse]:
        tasks = await TaskDAO.get_by_project(db, project_id)
        return [TaskService._to_simple_response(t) for t in tasks]

    @staticmethod
    async def filter_tasks(db: AsyncSession, project_id: int, filters: dict, page: int = 1, page_size: int = 20) -> dict:
        tasks, total = await TaskDAO.filter_tasks(db, project_id, **filters, page=page, page_size=page_size)
        return PaginatedData(
            items=[TaskService._to_simple_response(t) for t in tasks],
            total=total, page=page, page_size=page_size,
            total_pages=(total + page_size - 1) // page_size,
        ).model_dump()

    # ---- 子任务 ----
    @staticmethod
    async def create_subtask(db: AsyncSession, project_id: int, parent_id: int, creator_id: int, req: TaskCreateRequest) -> TaskResponse:
        parent = await TaskDAO.get_by_id(db, parent_id)
        if not parent:
            raise NotFoundException(message="父任务不存在")
        data = req.model_dump(exclude_none=True)
        data["parent_id"] = parent_id
        if data.get("tags"):
            data["tags"] = json.dumps(data["tags"])
        task = await TaskDAO.create(db, project_id, creator_id, **data)
        await TaskLogDAO.create(db, task.id, creator_id, "create", comment=f"在「{parent.title}」下创建了子任务")
        return await TaskService._get_task_response(db, task.id)

    @staticmethod
    async def get_subtasks(db: AsyncSession, parent_id: int) -> list[TaskSimpleResponse]:
        result = await db.execute(
            select(Task).where(Task.parent_id == parent_id).order_by(Task.sort_order)
        )
        tasks = list(result.scalars().all())
        return [TaskService._to_simple_response(t) for t in tasks]

    # ---- 任务依赖 ----
    @staticmethod
    async def add_dependency(db: AsyncSession, task_id: int, req: AddDependencyRequest) -> None:
        if task_id == req.depends_on_task_id:
            raise BusinessException(message="任务不能依赖自身")
        dep = await TaskDependencyDAO.add(db, task_id, req.depends_on_task_id)
        await TaskLogDAO.create(db, task_id, 0, "dependency_add", comment=f"添加了前置依赖任务 #{req.depends_on_task_id}")

    @staticmethod
    async def remove_dependency(db: AsyncSession, dep_id: int) -> None:
        dep = await TaskDependencyDAO.get_by_id(db, dep_id)
        if not dep:
            raise NotFoundException(message="依赖关系不存在")
        await TaskDependencyDAO.remove(db, dep)

    # ---- 操作日志 ----
    @staticmethod
    async def get_task_logs(db: AsyncSession, task_id: int) -> list[TaskLogResponse]:
        logs = await TaskLogDAO.get_by_task(db, task_id)
        return [TaskLogResponse.model_validate(l) for l in logs]

    # ---- 工具方法 ----
    @staticmethod
    async def _get_task_response(db: AsyncSession, task_id: int) -> TaskResponse:
        task = await TaskDAO.get_by_id(db, task_id)
        return TaskService._to_response(task)

    @staticmethod
    def _to_response(task, _depth: int = 0) -> TaskResponse:
        """将 ORM 对象转为 Pydantic 响应，_depth 控制子任务递归深度以避免 N+1"""
        return TaskResponse(
            id=task.id, project_id=task.project_id,
            board_id=task.board_id, parent_id=task.parent_id,
            title=task.title, description=task.description,
            status=task.status.value if hasattr(task.status, 'value') else task.status,
            priority=task.priority.value if hasattr(task.priority, 'value') else task.priority,
            assignee_id=task.assignee_id, creator_id=task.creator_id,
            sort_order=task.sort_order, due_date=task.due_date,
            estimated_hours=task.estimated_hours, actual_hours=task.actual_hours,
            tags=json.loads(task.tags) if isinstance(task.tags, str) else task.tags,
            is_completed=task.is_completed,
            create_time=task.create_time, update_time=task.update_time,
            # 仅根任务（_depth=0）展开子任务/依赖/日志；子任务跳过以避免 lazy-load 触发 MissingGreenlet
            children=[TaskService._to_response(c, _depth + 1) for c in (task.children or [])] if _depth == 0 else [],
            dependencies=[
                {"id": d.id, "task_id": d.task_id, "depends_on_task_id": d.depends_on_task_id}
                for d in (task.dependencies or [])
            ] if _depth == 0 else [],
            logs=[TaskLogResponse.model_validate(l) for l in (task.logs or [])] if _depth == 0 else [],
        )

    @staticmethod
    def _to_simple_response(task) -> TaskSimpleResponse:
        child_count = 0
        try:
            child_count = len(list(task.children))
        except Exception:
            pass
        return TaskSimpleResponse(
            id=task.id, project_id=task.project_id,
            board_id=task.board_id, parent_id=task.parent_id,
            title=task.title,
            status=task.status.value if hasattr(task.status, 'value') else task.status,
            priority=task.priority.value if hasattr(task.priority, 'value') else task.priority,
            assignee_id=task.assignee_id, sort_order=task.sort_order,
            due_date=task.due_date, is_completed=task.is_completed,
            tags=json.loads(task.tags) if isinstance(task.tags, str) else task.tags,
            child_count=child_count,
        )
