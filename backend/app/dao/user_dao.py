"""
用户数据访问层
封装所有用户相关的数据库操作
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User


class UserDAO:
    """用户数据访问对象"""

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: int) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_username(db: AsyncSession, username: str) -> User | None:
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> User | None:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def create(db: AsyncSession, username: str, email: str, password_hash: str) -> User:
        user = User(username=username, email=email, password_hash=password_hash)
        db.add(user)
        await db.flush()
        return user

    @staticmethod
    async def update_password(db: AsyncSession, user: User, new_password_hash: str) -> None:
        user.password_hash = new_password_hash
        await db.flush()

    @staticmethod
    async def update_skill_tags(db: AsyncSession, user: User, tags_json: str) -> User:
        user.skill_tags = tags_json
        await db.flush()
        return user

    @staticmethod
    async def get_all(db: AsyncSession, skip: int = 0, limit: int = 20) -> list[User]:
        result = await db.execute(select(User).offset(skip).limit(limit))
        return list(result.scalars().all())
