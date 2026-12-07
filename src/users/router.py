from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Form, Request, status
from fastapi.exceptions import HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.shared.database import get_session
from src.shared.templates import templates

from .schemas import UserRegister
from .service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="users/login.html")


@router.post("/login")
async def login_submit(
    session: Annotated[AsyncSession, Depends(get_session)],
    email: Annotated[str, Form(max_length=255)],
    password: Annotated[str, Form(max_length=128)],
    agreement: Annotated[bool, Form()] = False,
):
    if not agreement:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agreement is required",
        )

    service = AuthService(session)
    user = await service.authenticate(email=email, password=password)
    db_session = await service.create_session(user_id=user.id)

    response = RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=db_session.session_id,
        max_age=settings.SESSION_COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        path="/",
    )
    return response


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="users/register.html")


@router.post("/register")
async def register_submit(
    session: Annotated[AsyncSession, Depends(get_session)],
    email: Annotated[str, Form(max_length=255)],
    username: Annotated[str, Form(min_length=3, max_length=50)],
    password: Annotated[str, Form(min_length=8, max_length=128)],
    agreement: Annotated[bool, Form()] = False,
):
    service = AuthService(session)
    await service.register(
        UserRegister(
            email=email, username=username, password=password, agreement=agreement
        )
    )
    return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/logout")
async def logout(
    session: Annotated[AsyncSession, Depends(get_session)],
    session_id: Annotated[
        str | None, Cookie(alias=settings.SESSION_COOKIE_NAME)
    ] = None,
):
    if session_id:
        await AuthService(session).revoke_session(session_id)
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(settings.SESSION_COOKIE_NAME, path="/")
    return response
