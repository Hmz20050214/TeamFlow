"""
用户相关 Pydantic 请求/响应模型
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


# ---------- 注册 ----------
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    confirm_password: str = Field(..., description="确认密码")

    def passwords_match(self) -> bool:
        return self.password == self.confirm_password


# ---------- 登录 ----------
class LoginRequest(BaseModel):
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


# ---------- 刷新令牌 ----------
class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., description="refresh_token")


# ---------- 密码重置 ----------
class PasswordResetRequest(BaseModel):
    old_password: str = Field(..., description="旧密码")
    new_password: str = Field(..., min_length=6, max_length=128, description="新密码")
    confirm_password: str = Field(..., description="确认新密码")


# ---------- 用户信息响应 ----------
class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    avatar: Optional[str] = None
    is_active: bool
    skill_tags: Optional[str] = None

    class Config:
        from_attributes = True


# ---------- 更新用户技能标签 ----------
class UpdateSkillTagsRequest(BaseModel):
    skill_tags: list[str] = Field(default_factory=list, description="技能标签列表，如 ['Python','Vue','Docker']")


# ---------- 令牌响应 ----------
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class RefreshTokenResponse(BaseModel):
    access_token: str
