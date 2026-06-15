"""
文件管理接口路由
"""
from fastapi import APIRouter, Depends, UploadFile, File as FileParam, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.schemas.file import FileResponse, FileVersionResponse
from app.services.file_service import FileService

router = APIRouter()


@router.post("/upload/{project_id}", response_model=ApiResponse[FileResponse], summary="上传文件")
async def upload_file(
    project_id: int,
    file: UploadFile = FileParam(...),
    task_id: int = Query(None, description="关联任务ID"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = await FileService.upload(db, project_id, user.id, file, task_id)
    return ApiResponse.created(data=data, message="文件上传成功")


@router.get("/{file_id}/download", response_model=ApiResponse, summary="获取下载链接")
async def download_file(file_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    url = await FileService.download_url(db, file_id)
    return ApiResponse.ok(data={"url": url})


@router.delete("/{file_id}", response_model=ApiResponse, summary="删除文件")
async def delete_file(file_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await FileService.delete(db, file_id)
    return ApiResponse.ok(message="文件已删除")


@router.get("/project/{project_id}", response_model=ApiResponse[list[FileResponse]], summary="项目文件列表")
async def get_project_files(project_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await FileService.get_project_files(db, project_id)
    return ApiResponse.ok(data=data)


@router.post("/{file_id}/versions", response_model=ApiResponse[FileResponse], summary="上传新版本")
async def upload_new_version(
    file_id: int,
    file: UploadFile = FileParam(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = await FileService.upload_new_version(db, file_id, user.id, file)
    return ApiResponse.created(data=data, message="新版本上传成功")


@router.get("/{file_id}/versions", response_model=ApiResponse[list[FileVersionResponse]], summary="获取文件版本历史")
async def get_versions(file_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await FileService.get_versions(db, file_id)
    return ApiResponse.ok(data=data)


@router.post("/{file_id}/versions/{version}/rollback", response_model=ApiResponse[FileResponse], summary="回退文件版本")
async def rollback_version(file_id: int, version: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    data = await FileService.rollback_version(db, file_id, version)
    return ApiResponse.ok(data=data, message=f"已回退到版本 {version}")
