"""
项目业务逻辑层
"""
from sqlalchemy.ext.asyncio import AsyncSession
from app.dao.project_dao import ProjectDAO, ProjectMemberDAO, KanbanBoardDAO
from app.core.exceptions import BusinessException, ForbiddenException, NotFoundException
from app.schemas.project import (
    ProjectCreateRequest, ProjectUpdateRequest, ProjectResponse, MemberResponse, BoardResponse,
    BoardCreateRequest, BoardUpdateRequest,
)
from app.core.response import PaginatedData


class ProjectService:

    @staticmethod
    async def create_project(db: AsyncSession, user_id: int, req: ProjectCreateRequest) -> ProjectResponse:
        project = await ProjectDAO.create(db, req.name, req.description or "", user_id)
        return ProjectService._to_response(project)

    @staticmethod
    async def get_user_projects(db: AsyncSession, user_id: int, page: int = 1, page_size: int = 20, keyword: str = "") -> dict:
        """获取用户项目列表，支持搜索"""
        if keyword:
            projects, total = await ProjectDAO.search(db, keyword, user_id, page, page_size)
        else:
            projects, total = await ProjectDAO.get_user_projects(db, user_id, page, page_size)
        return PaginatedData(
            items=[ProjectService._to_response(p) for p in projects],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size,
        ).model_dump()

    @staticmethod
    async def get_project(db: AsyncSession, project_id: int) -> ProjectResponse:
        project = await ProjectDAO.get_by_id(db, project_id)
        if not project:
            raise NotFoundException(message="项目不存在")
        return ProjectService._to_response(project)

    @staticmethod
    async def update_project(db: AsyncSession, project_id: int, user_id: int, req: ProjectUpdateRequest) -> ProjectResponse:
        project = await ProjectDAO.get_by_id(db, project_id)
        if not project:
            raise NotFoundException(message="项目不存在")
        if project.owner_id != user_id:
            role = await ProjectMemberDAO.get_user_role(db, project_id, user_id)
            if role != "admin":
                raise ForbiddenException(message="仅项目管理员可修改项目信息")
        await ProjectDAO.update(db, project, **req.model_dump(exclude_none=True))
        return ProjectService._to_response(project)

    # ---- 成员管理 ----
    @staticmethod
    async def add_member(db: AsyncSession, project_id: int, adder_id: int, user_id: int, role: str) -> MemberResponse:
        role_hierarchy = await ProjectMemberDAO.get_user_role(db, project_id, adder_id)
        if role_hierarchy not in ("admin",):
            project = await ProjectDAO.get_by_id(db, project_id)
            if not project or project.owner_id != adder_id:
                raise ForbiddenException(message="仅项目管理员可邀请成员")
        existing = await ProjectMemberDAO.get_member(db, project_id, user_id)
        if existing:
            raise BusinessException(message="该用户已是项目成员")
        member = await ProjectMemberDAO.add_member(db, project_id, user_id, role)
        return MemberResponse(
            id=member.id, user_id=member.user_id, role=member.role.value,
            username=member.user.username if member.user else "",
            email=member.user.email if member.user else "",
            avatar=member.user.avatar if member.user else None,
        )

    @staticmethod
    async def get_members(db: AsyncSession, project_id: int) -> list[MemberResponse]:
        members = await ProjectMemberDAO.get_members(db, project_id)
        return [
            MemberResponse(
                id=m.id, user_id=m.user_id, role=m.role.value,
                username=m.user.username if m.user else "",
                email=m.user.email if m.user else "",
                avatar=m.user.avatar if m.user else None,
            )
            for m in members
        ]

    @staticmethod
    async def remove_member(db: AsyncSession, project_id: int, operator_id: int, target_user_id: int) -> None:
        role = await ProjectMemberDAO.get_user_role(db, project_id, operator_id)
        if role not in ("admin",) and not await ProjectService._is_owner(db, project_id, operator_id):
            raise ForbiddenException(message="仅项目管理员可移除成员")
        # 不允许移除项目创建者
        project = await ProjectDAO.get_by_id(db, project_id)
        if project and project.owner_id == target_user_id:
            raise BusinessException(message="不能移除项目创建者")
        member = await ProjectMemberDAO.get_member(db, project_id, target_user_id)
        if not member:
            raise NotFoundException(message="该用户不是项目成员")
        await ProjectMemberDAO.remove_member(db, member)

    # ---- 看板列 ----
    @staticmethod
    async def create_board(db: AsyncSession, project_id: int, req: BoardCreateRequest) -> BoardResponse:
        board = await KanbanBoardDAO.create(db, project_id, req.name, req.color)
        return BoardResponse.model_validate(board)

    @staticmethod
    async def get_boards(db: AsyncSession, project_id: int) -> list[BoardResponse]:
        boards = await KanbanBoardDAO.get_by_project(db, project_id)
        return [BoardResponse.model_validate(b) for b in boards]

    @staticmethod
    async def update_board(db: AsyncSession, board_id: int, req: BoardUpdateRequest) -> BoardResponse:
        board = await KanbanBoardDAO.get_by_id(db, board_id)
        if not board:
            raise NotFoundException(message="看板列不存在")
        await KanbanBoardDAO.update(db, board, **req.model_dump(exclude_none=True))
        return BoardResponse.model_validate(board)

    @staticmethod
    async def delete_board(db: AsyncSession, board_id: int) -> None:
        board = await KanbanBoardDAO.get_by_id(db, board_id)
        if not board:
            raise NotFoundException(message="看板列不存在")
        await KanbanBoardDAO.delete(db, board)

    @staticmethod
    async def reorder_boards(db: AsyncSession, project_id: int, board_ids: list[int]) -> None:
        await KanbanBoardDAO.reorder(db, board_ids)

    # ---- 工具方法 ----
    @staticmethod
    async def _is_owner(db: AsyncSession, project_id: int, user_id: int) -> bool:
        project = await ProjectDAO.get_by_id(db, project_id)
        return project is not None and project.owner_id == user_id

    @staticmethod
    def _to_response(project) -> ProjectResponse:
        try:
            member_count = len(project.members)
        except Exception:
            member_count = 0
        try:
            task_count = len(project.tasks)
        except Exception:
            task_count = 0
        return ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            status=project.status.value if hasattr(project.status, 'value') else project.status,
            owner_id=project.owner_id,
            create_time=project.create_time,
            update_time=project.update_time,
            member_count=member_count,
            task_count=task_count,
        )
