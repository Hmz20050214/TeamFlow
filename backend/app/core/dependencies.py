"""
FastAPI 依赖注入 — JWT 鉴权与权限校验
每个需要认证的接口通过 Depends(get_current_user) 获取当前用户
"""
from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import decode_token
from app.core.redis_client import is_token_blacklisted
from app.core.exceptions import UnauthorizedException, ForbiddenException
from app.dao.user_dao import UserDAO
from app.models.user import User


async def get_current_user(
    authorization: str = Header(..., description="Bearer {access_token}"),
    db: AsyncSession = Depends(get_db),
) -> User:
    """从 Authorization 头解析 JWT 令牌，返回当前登录用户"""
    # 解析 Bearer token
    if not authorization.startswith("Bearer "):
        raise UnauthorizedException(message="认证格式错误，需要 Bearer token")

    token = authorization[7:]

    # 校验黑名单
    if await is_token_blacklisted(token):
        raise UnauthorizedException(message="令牌已失效，请重新登录")

    # 解码 JWT
    payload = decode_token(token)
    if not payload:
        raise UnauthorizedException(message="令牌无效或已过期")

    if payload.get("type") != "access":
        raise UnauthorizedException(message="请使用 access_token 访问")

    user_id = int(payload["sub"])
    user = await UserDAO.get_by_id(db, user_id)
    if not user:
        raise UnauthorizedException(message="用户不存在")

    if not user.is_active:
        raise ForbiddenException(message="账号已被禁用")

    return user


def require_role(*roles: str):
    """角色权限校验工厂函数 — 系统级角色控制（super_admin/admin/user）"""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.value not in roles:
            raise ForbiddenException(message="权限不足，无法执行此操作")
        return current_user
    return role_checker


# 常用权限组合
RequireSuperAdmin = require_role("super_admin")
RequireAdmin = require_role("super_admin", "admin")
