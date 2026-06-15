"""
项目与看板接口路由
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.schemas.project import (
    ProjectCreateRequest, ProjectUpdateRequest, ProjectResponse,
    AddMemberRequest, UpdateMemberRequest, MemberResponse,
    BoardCreateRequest, BoardUpdateRequest, BoardResponse, BoardReorderRequest,
)
from app.services.project_service import ProjectService

router = APIRouter()


# ---- 项目 CRUD ----
@router.post("", response_model=ApiResponse[ProjectResponse], summary="创建项目")
async def create_project(req: ProjectCreateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.create_project(db, user.id, req)
    return ApiResponse.created(data=data, message="项目创建成功")


@router.get("", response_model=ApiResponse, summary="获取项目列表")
async def list_projects(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    keyword: str = Query("", description="搜索关键词"),
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user),
):
    data = await ProjectService.get_user_projects(db, user.id, page, page_size, keyword)
    return ApiResponse.ok(data=data)


@router.get("/{project_id}", response_model=ApiResponse[ProjectResponse], summary="获取项目详情")
async def get_project(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.get_project(db, project_id)
    return ApiResponse.ok(data=data)


@router.put("/{project_id}", response_model=ApiResponse[ProjectResponse], summary="更新项目")
async def update_project(project_id: int, req: ProjectUpdateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.update_project(db, project_id, user.id, req)
    return ApiResponse.ok(data=data, message="项目更新成功")


# ---- 成员管理 ----
@router.post("/{project_id}/members", response_model=ApiResponse[MemberResponse], summary="添加成员")
async def add_member(project_id: int, req: AddMemberRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.add_member(db, project_id, user.id, req.user_id, req.role)
    return ApiResponse.created(data=data, message="成员添加成功")


@router.get("/{project_id}/members", response_model=ApiResponse[list[MemberResponse]], summary="获取成员列表")
async def get_members(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.get_members(db, project_id)
    return ApiResponse.ok(data=data)


@router.delete("/{project_id}/members/{target_user_id}", response_model=ApiResponse, summary="移除成员")
async def remove_member(project_id: int, target_user_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await ProjectService.remove_member(db, project_id, user.id, target_user_id)
    return ApiResponse.ok(message="成员已移除")


# ---- 看板列管理 ----
@router.post("/{project_id}/boards", response_model=ApiResponse[BoardResponse], summary="新增看板列")
async def create_board(project_id: int, req: BoardCreateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.create_board(db, project_id, req)
    return ApiResponse.created(data=data, message="看板列创建成功")


@router.get("/{project_id}/boards", response_model=ApiResponse[list[BoardResponse]], summary="获取看板列")
async def get_boards(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.get_boards(db, project_id)
    return ApiResponse.ok(data=data)


@router.put("/{project_id}/boards/{board_id}", response_model=ApiResponse[BoardResponse], summary="更新看板列")
async def update_board(project_id: int, board_id: int, req: BoardUpdateRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await ProjectService.update_board(db, board_id, req)
    return ApiResponse.ok(data=data, message="看板列更新成功")


@router.delete("/{project_id}/boards/{board_id}", response_model=ApiResponse, summary="删除看板列")
async def delete_board(project_id: int, board_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await ProjectService.delete_board(db, board_id)
    return ApiResponse.ok(message="看板列已删除")


@router.put("/{project_id}/boards/reorder", response_model=ApiResponse, summary="看板列排序")
async def reorder_boards(project_id: int, req: BoardReorderRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await ProjectService.reorder_boards(db, project_id, req.board_ids)
    return ApiResponse.ok(message="排序已更新")
