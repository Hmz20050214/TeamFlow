"""
任务数据访问层
"""
from sqlalchemy import select, func, or_, and_, case
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from app.models.task import Task, TaskDependency, TaskLog, TaskStatus
from app.models.user import User
from typing import Optional


class TaskDAO:

    @staticmethod
    async def create(db: AsyncSession, project_id: int, creator_id: int, **kwargs) -> Task:
        task = Task(project_id=project_id, creator_id=creator_id, **kwargs)
        db.add(task)
        await db.flush()
        return task

    @staticmethod
    async def get_by_id(db: AsyncSession, task_id: int) -> Task | None:
        result = await db.execute(
            select(Task)
            .options(
                joinedload(Task.children),
                joinedload(Task.dependencies),
                joinedload(Task.logs),
            )
            .where(Task.id == task_id)
        )
        return result.unique().scalar_one_or_none()

    @staticmethod
    async def get_by_project(db: AsyncSession, project_id: int) -> list[Task]:
        result = await db.execute(
            select(Task).where(Task.project_id == project_id, Task.parent_id.is_(None)).order_by(Task.sort_order)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_by_board(db: AsyncSession, board_id: int) -> list[Task]:
        result = await db.execute(
            select(Task).where(Task.board_id == board_id, Task.parent_id.is_(None)).order_by(Task.sort_order)
        )
        return list(result.scalars().all())

    @staticmethod
    async def update(db: AsyncSession, task: Task, **kwargs) -> None:
        for k, v in kwargs.items():
            if v is not None and hasattr(task, k):
                setattr(task, k, v)
        await db.flush()

    @staticmethod
    async def delete(db: AsyncSession, task: Task) -> None:
        await db.delete(task)
        await db.flush()

    @staticmethod
    async def get_max_sort_order(db: AsyncSession, board_id: int) -> int:
        result = await db.execute(
            select(func.max(Task.sort_order)).where(Task.board_id == board_id)
        )
        return result.scalar() or 0

    @staticmethod
    async def reorder(db: AsyncSession, board_id: int, task_ids: list[int]) -> None:
        # 批量查询后逐个更新，避免 N 次独立 SELECT
        result = await db.execute(select(Task).where(Task.id.in_(task_ids)))
        task_map = {t.id: t for t in result.scalars().all()}
        for idx, task_id in enumerate(task_ids):
            if task_id in task_map:
                task_map[task_id].sort_order = idx
                task_map[task_id].board_id = board_id
        await db.flush()

    @staticmethod
    async def filter_tasks(
        db: AsyncSession, project_id: int,
        status: str = None, priority: str = None, assignee_id: int = None,
        board_id: int = None, keyword: str = None,
        page: int = 1, page_size: int = 20
    ) -> tuple[list[Task], int]:
        """多条件组合筛选 + 关键词搜索"""
        conditions = [Task.project_id == project_id]
        if status:
            conditions.append(Task.status == status)
        if priority:
            conditions.append(Task.priority == priority)
        if assignee_id:
            conditions.append(Task.assignee_id == assignee_id)
        if board_id:
            conditions.append(Task.board_id == board_id)
        if keyword:
            conditions.append(or_(Task.title.contains(keyword), Task.description.contains(keyword)))

        count_q = select(func.count()).select_from(Task).where(and_(*conditions))
        total = (await db.execute(count_q)).scalar() or 0

        q = select(Task).where(and_(*conditions)).order_by(Task.sort_order).offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(q)
        return list(result.scalars().all()), total

    @staticmethod
    async def get_overdue_tasks(db: AsyncSession, user_id: int) -> list[Task]:
        """获取用户所有逾期未完成的任务"""
        from datetime import datetime
        result = await db.execute(
            select(Task).where(
                Task.assignee_id == user_id,
                Task.due_date < datetime.utcnow(),
                Task.is_completed == False,
            )
        )
        return list(result.scalars().all())


class TaskDependencyDAO:

    @staticmethod
    async def add(db: AsyncSession, task_id: int, depends_on_task_id: int) -> TaskDependency:
        dep = TaskDependency(task_id=task_id, depends_on_task_id=depends_on_task_id)
        db.add(dep)
        await db.flush()
        return dep

    @staticmethod
    async def remove(db: AsyncSession, dependency: TaskDependency) -> None:
        await db.delete(dependency)
        await db.flush()

    @staticmethod
    async def get_by_id(db: AsyncSession, dep_id: int) -> TaskDependency | None:
        result = await db.execute(select(TaskDependency).where(TaskDependency.id == dep_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_dependencies(db: AsyncSession, task_id: int) -> list[TaskDependency]:
        result = await db.execute(select(TaskDependency).where(TaskDependency.task_id == task_id))
        return list(result.scalars().all())

    @staticmethod
    async def is_dependency_completed(db: AsyncSession, task_id: int) -> bool:
        """检查任务的所有前置依赖是否已完成"""
        deps = await TaskDependencyDAO.get_dependencies(db, task_id)
        for dep in deps:
            dep_task = await TaskDAO.get_by_id(db, dep.depends_on_task_id)
            if dep_task and not dep_task.is_completed:
                return False
        return True


class TaskLogDAO:

    @staticmethod
    async def create(db: AsyncSession, task_id: int, user_id: int, action: str, old_value: str = None, new_value: str = None, comment: str = None) -> TaskLog:
        log = TaskLog(task_id=task_id, user_id=user_id, action=action, old_value=old_value, new_value=new_value, comment=comment)
        db.add(log)
        await db.flush()
        return log

    @staticmethod
    async def get_by_task(db: AsyncSession, task_id: int) -> list[TaskLog]:
        result = await db.execute(
            select(TaskLog).where(TaskLog.task_id == task_id).order_by(TaskLog.create_time.desc())
        )
        return list(result.scalars().all())
