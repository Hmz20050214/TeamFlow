"""
认证业务逻辑层
登录、注册、令牌刷新、密码重置、登出
"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.dao.user_dao import UserDAO
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.redis_client import add_token_to_blacklist
from app.core.exceptions import BusinessException, UnauthorizedException
from app.schemas.user import (
    RegisterRequest, LoginRequest, PasswordResetRequest,
    TokenResponse, UserResponse,
)
from app.core.config import get_settings
from app.models.user import User

settings = get_settings()


class AuthService:

    @staticmethod
    async def register(db: AsyncSession, req: RegisterRequest) -> TokenResponse:
        """用户注册 — 校验唯一性、加密密码、生成双令牌"""
        # 校验两次密码一致
        if not req.passwords_match():
            raise BusinessException(message="两次输入的密码不一致")

        # 校验用户名唯一
        if await UserDAO.get_by_username(db, req.username):
            raise BusinessException(message="用户名已被注册")

        # 校验邮箱唯一
        if await UserDAO.get_by_email(db, req.email):
            raise BusinessException(message="邮箱已被注册")

        # 加密密码并创建用户
        password_hash = hash_password(req.password)
        user = await UserDAO.create(db, req.username, req.email, password_hash)

        # 生成令牌
        access_token = create_access_token(user.id, user.role.value)
        refresh_token = create_refresh_token(user.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
        )

    @staticmethod
    async def login(db: AsyncSession, req: LoginRequest) -> TokenResponse:
        """用户登录 — 验证密码、生成双令牌"""
        user = await UserDAO.get_by_username(db, req.username)
        if not user:
            raise UnauthorizedException(message="用户名或密码错误")

        if not verify_password(req.password, user.password_hash):
            raise UnauthorizedException(message="用户名或密码错误")

        if not user.is_active:
            raise BusinessException(message="账号已被禁用，请联系管理员")

        access_token = create_access_token(user.id, user.role.value)
        refresh_token = create_refresh_token(user.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
        )

    @staticmethod
    async def refresh_token(db: AsyncSession, refresh_token_str: str) -> dict:
        """刷新 access_token — 校验 refresh_token 有效性"""
        payload = decode_token(refresh_token_str)
        if not payload or payload.get("type") != "refresh":
            raise UnauthorizedException(message="无效的刷新令牌")

        user_id = int(payload["sub"])
        user = await UserDAO.get_by_id(db, user_id)
        if not user:
            raise UnauthorizedException(message="用户不存在")

        access_token = create_access_token(user.id, user.role.value)
        return {"access_token": access_token}

    @staticmethod
    async def reset_password(db: AsyncSession, user_id: int, req: PasswordResetRequest) -> None:
        """重置密码 — 验证旧密码、更新新密码"""
        if req.new_password != req.confirm_password:
            raise BusinessException(message="两次输入的新密码不一致")

        user = await UserDAO.get_by_id(db, user_id)
        if not user:
            raise BusinessException(message="用户不存在")

        if not verify_password(req.old_password, user.password_hash):
            raise BusinessException(message="旧密码错误")

        new_hash = hash_password(req.new_password)
        await UserDAO.update_password(db, user, new_hash)

    @staticmethod
    async def logout(access_token: str, refresh_token: str) -> None:
        """登出 — 将 access_token 和 refresh_token 加入 Redis 黑名单"""
        # access_token 剩余有效期估算（设为2小时，与创建时一致）
        await add_token_to_blacklist(access_token, settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
        # refresh_token 剩余有效期
        await add_token_to_blacklist(refresh_token, settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400)

    @staticmethod
    async def get_current_user(db: AsyncSession, user_id: int) -> UserResponse:
        """获取当前登录用户信息"""
        user = await UserDAO.get_by_id(db, user_id)
        if not user:
            raise BusinessException(message="用户不存在")
        return UserResponse.model_validate(user)

    @staticmethod
    async def update_skill_tags(db: AsyncSession, user: User, skill_tags: list[str]) -> User:
        """更新用户技能标签 — 将列表存为 JSON 字符串"""
        import json
        tags_json = json.dumps(skill_tags, ensure_ascii=False)
        user = await UserDAO.update_skill_tags(db, user, tags_json)
        return user
