"""
认证接口路由
注册、登录、刷新令牌、密码重置、登出、获取当前用户
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.response import ApiResponse
from app.models.user import User
from app.schemas.user import (
    RegisterRequest, LoginRequest, RefreshTokenRequest, PasswordResetRequest,
    TokenResponse, RefreshTokenResponse, UserResponse, UpdateSkillTagsRequest,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=ApiResponse[TokenResponse], summary="用户注册")
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """新用户注册，返回 access_token + refresh_token"""
    data = await AuthService.register(db, req)
    return ApiResponse.created(data=data, message="注册成功")


@router.post("/login", response_model=ApiResponse[TokenResponse], summary="用户登录")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录，返回双令牌"""
    data = await AuthService.login(db, req)
    return ApiResponse.ok(data=data, message="登录成功")


@router.post("/refresh", response_model=ApiResponse[RefreshTokenResponse], summary="刷新令牌")
async def refresh(req: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    """使用 refresh_token 换取新的 access_token"""
    data = await AuthService.refresh_token(db, req.refresh_token)
    return ApiResponse.ok(data=data, message="令牌刷新成功")


@router.post("/logout", response_model=ApiResponse, summary="用户登出")
async def logout(current_user: User = Depends(get_current_user)):
    """登出，前端清除 localStorage 即可"""
    return ApiResponse.ok(message="登出成功")


@router.post("/reset-password", response_model=ApiResponse, summary="重置密码")
async def reset_password(
    req: PasswordResetRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """当前登录用户修改密码"""
    await AuthService.reset_password(db, current_user.id, req)
    return ApiResponse.ok(message="密码修改成功，请重新登录")


@router.get("/me", response_model=ApiResponse[UserResponse], summary="获取当前用户")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return ApiResponse.ok(data=UserResponse.model_validate(current_user))


@router.put("/me/skill-tags", response_model=ApiResponse[UserResponse], summary="更新个人技能标签")
async def update_skill_tags(
    req: UpdateSkillTagsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新当前用户的技能标签列表，供研发Agent做智能分配使用"""
    user = await AuthService.update_skill_tags(db, current_user, req.skill_tags)
    return ApiResponse.ok(data=UserResponse.model_validate(user), message="技能标签更新成功")
