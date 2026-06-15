"""
文件管理业务逻辑层 — MinIO 对象存储
"""
import uuid
from datetime import datetime
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from minio import Minio
from minio.error import S3Error

from app.core.config import get_settings
from app.core.exceptions import BusinessException, NotFoundException
from app.models.file import File, FileVersion
from app.schemas.file import FileResponse, FileVersionResponse

settings = get_settings()


def get_minio_client() -> Minio:
    """获取 MinIO 客户端实例"""
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )


async def ensure_bucket():
    """确保 MinIO bucket 存在，不存在则创建"""
    client = get_minio_client()
    if not client.bucket_exists(settings.MINIO_BUCKET):
        client.make_bucket(settings.MINIO_BUCKET)


class FileService:

    @staticmethod
    async def upload(db: AsyncSession, project_id: int, uploader_id: int, file: UploadFile, task_id: int = None) -> FileResponse:
        """上传文件到 MinIO，记录文件信息和版本"""
        client = get_minio_client()
        await ensure_bucket()

        # 生成唯一存储路径：bucket/project_id/uuid_filename
        ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else ""
        object_name = f"{project_id}/{uuid.uuid4().hex}.{ext}" if ext else f"{project_id}/{uuid.uuid4().hex}"

        # 读取文件内容
        content = await file.read()
        file_size = len(content)

        # 上传到 MinIO
        client.put_object(
            settings.MINIO_BUCKET, object_name,
            data=file.file, length=file_size,
            content_type=file.content_type,
        )

        # 在数据库中记录文件
        db_file = File(
            project_id=project_id,
            task_id=task_id,
            uploader_id=uploader_id,
            filename=file.filename,
            file_path=object_name,
            file_size=file_size,
            mime_type=file.content_type,
            version=1,
        )
        db.add(db_file)
        await db.flush()

        # 记录初始版本
        version_record = FileVersion(
            file_id=db_file.id,
            version=1,
            file_path=object_name,
            file_size=file_size,
            uploader_id=uploader_id,
        )
        db.add(version_record)
        await db.flush()

        return FileResponse.model_validate(db_file)

    @staticmethod
    async def download_url(db: AsyncSession, file_id: int) -> str:
        """生成文件下载预签名 URL（1小时有效）"""
        db_file = await FileService._get_file(db, file_id)
        client = get_minio_client()
        try:
            url = client.presigned_get_object(settings.MINIO_BUCKET, db_file.file_path, expires=60 * 60)
            return url
        except S3Error as e:
            raise BusinessException(message=f"文件下载失败: {e}")

    @staticmethod
    async def delete(db: AsyncSession, file_id: int) -> None:
        """软删除文件"""
        db_file = await FileService._get_file(db, file_id)
        db_file.is_deleted = True
        await db.flush()

    @staticmethod
    async def get_project_files(db: AsyncSession, project_id: int) -> list[FileResponse]:
        """获取项目下所有文件列表"""
        result = await db.execute(
            select(File).where(File.project_id == project_id, File.is_deleted == False)
        )
        files = list(result.scalars().all())
        return [FileResponse.model_validate(f) for f in files]

    @staticmethod
    async def upload_new_version(db: AsyncSession, file_id: int, uploader_id: int, file: UploadFile) -> FileResponse:
        """上传文件新版本"""
        db_file = await FileService._get_file(db, file_id)
        client = get_minio_client()

        ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else ""
        object_name = f"{db_file.project_id}/{uuid.uuid4().hex}.{ext}" if ext else f"{db_file.project_id}/{uuid.uuid4().hex}"

        content = await file.read()
        file_size = len(content)

        client.put_object(
            settings.MINIO_BUCKET, object_name,
            data=file.file, length=file_size, content_type=file.content_type,
        )

        new_version = db_file.version + 1
        db_file.file_path = object_name
        db_file.filename = file.filename
        db_file.file_size = file_size
        db_file.mime_type = file.content_type
        db_file.version = new_version

        version_record = FileVersion(
            file_id=file_id,
            version=new_version,
            file_path=object_name,
            file_size=file_size,
            uploader_id=uploader_id,
        )
        db.add(version_record)
        await db.flush()

        return FileResponse.model_validate(db_file)

    @staticmethod
    async def get_versions(db: AsyncSession, file_id: int) -> list[FileVersionResponse]:
        """获取文件所有历史版本"""
        result = await db.execute(
            select(FileVersion).where(FileVersion.file_id == file_id).order_by(FileVersion.version.desc())
        )
        return [FileVersionResponse.model_validate(v) for v in result.scalars().all()]

    @staticmethod
    async def rollback_version(db: AsyncSession, file_id: int, version: int) -> FileResponse:
        """回退到指定版本"""
        db_file = await FileService._get_file(db, file_id)
        result = await db.execute(
            select(FileVersion).where(FileVersion.file_id == file_id, FileVersion.version == version)
        )
        target_version = result.scalar_one_or_none()
        if not target_version:
            raise NotFoundException(message="指定版本不存在")

        db_file.file_path = target_version.file_path
        db_file.file_size = target_version.file_size
        db_file.version = target_version.version
        await db.flush()

        return FileResponse.model_validate(db_file)

    @staticmethod
    async def _get_file(db: AsyncSession, file_id: int) -> File:
        result = await db.execute(select(File).where(File.id == file_id))
        db_file = result.scalar_one_or_none()
        if not db_file or db_file.is_deleted:
            raise NotFoundException(message="文件不存在或已删除")
        return db_file
