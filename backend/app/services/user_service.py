"""Database-backed user operations, used by the auth routes."""
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.utils.ids import safe_uuid


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    user_uuid = safe_uuid(user_id)
    if user_uuid is None:
        return None
    result = await db.execute(select(User).where(User.id == user_uuid))
    return result.scalar_one_or_none()


async def create_user(db: AsyncSession, email: str, hashed_password: str, full_name: str) -> User:
    user = User(email=email, hashed_password=hashed_password, full_name=full_name)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def set_reset_token(db: AsyncSession, user: User, expires_minutes: int = 60) -> str:
    token = secrets.token_urlsafe(32)
    user.reset_token = token
    user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    await db.commit()
    return token


async def get_user_by_valid_reset_token(db: AsyncSession, token: str) -> User | None:
    result = await db.execute(select(User).where(User.reset_token == token))
    user = result.scalar_one_or_none()
    if user is None or user.reset_token_expires_at is None:
        return None
    if user.reset_token_expires_at < datetime.now(timezone.utc):
        return None
    return user


async def update_password(db: AsyncSession, user: User, hashed_password: str) -> None:
    user.hashed_password = hashed_password
    user.reset_token = None
    user.reset_token_expires_at = None
    await db.commit()
