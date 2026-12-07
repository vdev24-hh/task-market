from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.shared.database import get_session
from src.users.models import User, UserRole
from src.users.service import AuthService


async def get_optional_current_user(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    session_id: Annotated[
        str | None, Cookie(alias=settings.SESSION_COOKIE_NAME)
    ] = None,
) -> User | None:
    if not session_id:
        return None

    db_session = await AuthService(session).get_valid_session(session_id)
    if db_session is None:
        return None

    user = await session.get(User, db_session.user_id)
    if not user or not user.is_active:
        return None

    request.state.user_id = str(user.id)
    return user


async def get_current_user(
    user: Annotated[User | None, Depends(get_optional_current_user)],
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    return user


async def get_admin_user(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not admin",
        )
    return user


OptionalUserDep = Annotated[User | None, Depends(get_optional_current_user)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
AdminUserRouterDep = Depends(get_admin_user)
