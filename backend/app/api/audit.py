"""
系统审计日志接口
仅管理员可查询
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.dependencies import get_current_user, RequireAdmin
from app.core.response import ApiResponse, PaginatedData
from app.models.user import User
from app.models.audit_log import AuditLog

router = APIRouter()


@router.get("", response_model=ApiResponse, summary="查询审计日志")
async def get_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str = Query(None, description="操作类型"),
    resource_type: str = Query(None, description="资源类型"),
    user_id: int = Query(None, description="操作人ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
):
    """管理员查询全平台审计日志"""
    conditions = []
    if action:
        conditions.append(AuditLog.action == action)
    if resource_type:
        conditions.append(AuditLog.resource_type == resource_type)
    if user_id:
        conditions.append(AuditLog.user_id == user_id)

    count_q = select(func.count()).select_from(AuditLog)
    q = select(AuditLog)
    if conditions:
        from sqlalchemy import and_
        count_q = count_q.where(and_(*conditions))
        q = q.where(and_(*conditions))

    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(
        q.order_by(AuditLog.create_time.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    logs = result.scalars().all()

    data = PaginatedData(
        items=[{
            "id": log.id, "user_id": log.user_id, "action": log.action,
            "resource_type": log.resource_type, "resource_id": log.resource_id,
            "detail": log.detail, "ip_address": log.ip_address,
            "create_time": log.create_time.isoformat(),
        } for log in logs],
        total=total, page=page, page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    ).model_dump()
    return ApiResponse.ok(data=data)
