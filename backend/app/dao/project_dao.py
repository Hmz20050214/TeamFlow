"""
项目与看板数据访问层
"""
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.project import Project, ProjectMember, ProjectMemberRole, KanbanBoard, ProjectStatus
from app.models.task import Task


class ProjectDAO:

    @staticmethod
    async def create(db: AsyncSession, name: str, description: str, owner_id: int) -> Project:
        project = Project(name=name, description=description, owner_id=owner_id)
        db.add(project)
        await db.flush()
        # 创建者自动成为项目管理员
        member = ProjectMember(project_id=project.id, user_id=owner_id, role=ProjectMemberRole.ADMIN)
        db.add(member)
        # 创建默认看板列
        default_boards = [
            KanbanBoard(project_id=project.id, name="待办", color="#0066cc", sort_order=0),
            KanbanBoard(project_id=project.id, name="进行中", color="#ff9500", sort_order=1),
            KanbanBoard(project_id=project.id, name="已完成", color="#34c759", sort_order=2),
        ]
        db.add_all(default_boards)
        await db.flush()
        return project

    @staticmethod
    async def get_by_id(db: AsyncSession, project_id: int) -> Project | None:
        result = await db.execute(
            select(Project)
            .options(selectinload(Project.members), selectinload(Project.tasks))
            .where(Project.id == project_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_projects(db: AsyncSession, user_id: int, page: int = 1, page_size: int = 20) -> tuple[list[Project], int]:
        """获取用户参与的项目列表（分页），按更新时间倒序"""
        # 用户是创建者 OR 项目成员
        member_project_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == user_id).subquery()
        count_q = select(func.count()).select_from(Project).where(
            or_(Project.owner_id == user_id, Project.id.in_(select(member_project_ids.c.project_id)))
        )
        total = (await db.execute(count_q)).scalar() or 0

        q = select(Project).options(
            selectinload(Project.members), selectinload(Project.tasks)
        ).where(
            or_(Project.owner_id == user_id, Project.id.in_(select(member_project_ids.c.project_id)))
        ).order_by(Project.update_time.desc()).offset((page - 1) * page_size).limit(page_size)

        result = await db.execute(q)
        return list(result.unique().scalars().all()), total

    @staticmethod
    async def update(db: AsyncSession, project: Project, **kwargs) -> None:
        for k, v in kwargs.items():
            if v is not None and hasattr(project, k):
                setattr(project, k, v)
        await db.flush()

    @staticmethod
    async def search(db: AsyncSession, keyword: str, user_id: int, page: int = 1, page_size: int = 20) -> tuple[list[Project], int]:
        """按关键词搜索用户参与的项目"""
        member_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == user_id).subquery()
        base_filter = or_(Project.owner_id == user_id, Project.id.in_(select(member_ids.c.project_id)))
        keyword_filter = Project.name.contains(keyword)

        count_q = select(func.count()).select_from(Project).where(base_filter & keyword_filter)
        total = (await db.execute(count_q)).scalar() or 0

        q = select(Project).where(base_filter & keyword_filter).order_by(Project.update_time.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(q)
        return list(result.scalars().all()), total


class ProjectMemberDAO:

    @staticmethod
    async def add_member(db: AsyncSession, project_id: int, user_id: int, role: str) -> ProjectMember:
        member = ProjectMember(project_id=project_id, user_id=user_id, role=ProjectMemberRole(role))
        db.add(member)
        await db.flush()
        return member

    @staticmethod
    async def get_member(db: AsyncSession, project_id: int, user_id: int) -> ProjectMember | None:
        result = await db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_members(db: AsyncSession, project_id: int) -> list[ProjectMember]:
        result = await db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id)
        )
        return list(result.scalars().all())

    @staticmethod
    async def remove_member(db: AsyncSession, member: ProjectMember) -> None:
        await db.delete(member)
        await db.flush()

    @staticmethod
    async def update_role(db: AsyncSession, member: ProjectMember, role: str) -> None:
        member.role = ProjectMemberRole(role)
        await db.flush()

    @staticmethod
    async def get_user_role(db: AsyncSession, project_id: int, user_id: int) -> str | None:
        """获取用户在项目中的角色，若为项目创建者返回 admin"""
        member = await ProjectMemberDAO.get_member(db, project_id, user_id)
        if member:
            return member.role.value
        # 检查是否为项目创建者
        project = await ProjectDAO.get_by_id(db, project_id)
        if project and project.owner_id == user_id:
            return "admin"
        return None


class KanbanBoardDAO:

    @staticmethod
    async def create(db: AsyncSession, project_id: int, name: str, color: str, sort_order: int = 0) -> KanbanBoard:
        board = KanbanBoard(project_id=project_id, name=name, color=color, sort_order=sort_order)
        db.add(board)
        await db.flush()
        return board

    @staticmethod
    async def get_by_id(db: AsyncSession, board_id: int) -> KanbanBoard | None:
        result = await db.execute(select(KanbanBoard).where(KanbanBoard.id == board_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_project(db: AsyncSession, project_id: int) -> list[KanbanBoard]:
        result = await db.execute(
            select(KanbanBoard).where(KanbanBoard.project_id == project_id).order_by(KanbanBoard.sort_order)
        )
        return list(result.scalars().all())

    @staticmethod
    async def update(db: AsyncSession, board: KanbanBoard, **kwargs) -> None:
        for k, v in kwargs.items():
            if v is not None and hasattr(board, k):
                setattr(board, k, v)
        await db.flush()

    @staticmethod
    async def delete(db: AsyncSession, board: KanbanBoard) -> None:
        await db.delete(board)
        await db.flush()

    @staticmethod
    async def reorder(db: AsyncSession, board_ids: list[int]) -> None:
        """批量更新看板列排序"""
        result = await db.execute(select(KanbanBoard).where(KanbanBoard.id.in_(board_ids)))
        board_map = {b.id: b for b in result.scalars().all()}
        for idx, board_id in enumerate(board_ids):
            if board_id in board_map:
                board_map[board_id].sort_order = idx
        await db.flush()
