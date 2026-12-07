import secrets
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.shared.security import hash_password, verify_password

from .models import Session, User
from .schemas import UserRegister


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def register(self, data: UserRegister) -> User:
        stmt = select(User).where(
            (User.email == data.email) | (User.username == data.username)
        )
        existing_user = await self.session.scalar(stmt)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email or username already exists",
            )

        user = User(
            email=data.email,
            username=data.username,
            hashed_password=hash_password(data.password),
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def authenticate(self, email: str, password: str) -> User:
        stmt = select(User).where(User.email == email)
        user = await self.session.scalar(stmt)

        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled",
            )
        return user

    async def create_session(self, user_id: int) -> Session:
        now = datetime.now(UTC)

        await self.session.execute(
            delete(Session).where(
                Session.user_id == user_id,
                Session.expires_at < now,
            )
        )

        db_session = Session(
            session_id=secrets.token_urlsafe(48),
            user_id=user_id,
            expires_at=now + timedelta(seconds=settings.SESSION_COOKIE_MAX_AGE),
            last_seen_at=now,
        )
        self.session.add(db_session)
        await self.session.commit()
        await self.session.refresh(db_session)
        return db_session

    async def get_valid_session(self, session_id: str) -> Session | None:
        now = datetime.now(UTC)
        stmt = select(Session).where(
            Session.session_id == session_id,
            Session.expires_at > now,
        )
        db_session = await self.session.scalar(stmt)
        if db_session is None:
            return None

        if (now - db_session.last_seen_at).total_seconds() > 3600:
            db_session.last_seen_at = now
            db_session.expires_at = now + timedelta(
                seconds=settings.SESSION_COOKIE_MAX_AGE
            )
            await self.session.commit()

        return db_session

    async def revoke_session(self, session_id: str) -> None:
        await self.session.execute(
            delete(Session).where(Session.session_id == session_id)
        )
        await self.session.commit()
