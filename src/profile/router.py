from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.database import get_session
from src.shared.templates import templates
from src.tasks.service import TaskService
from src.users import CurrentUserDep

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    current_user: CurrentUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
    page_published: Annotated[int, Query(ge=1)] = 1,
    page_taken: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 10,
):
    service = TaskService(session)

    published, published_total = await service.list_tasks_by_client(
        current_user.id,
        offset=(page_published - 1) * per_page,
        limit=per_page,
    )
    taken, taken_total = await service.list_tasks_by_contractor(
        current_user.id,
        offset=(page_taken - 1) * per_page,
        limit=per_page,
    )

    published_total_pages = max(1, (published_total + per_page - 1) // per_page)
    taken_total_pages = max(1, (taken_total + per_page - 1) // per_page)

    return templates.TemplateResponse(
        request=request,
        name="profile/index.html",
        context={
            "user": current_user,
            "published": published,
            "taken": taken,
            "page_published": page_published,
            "page_taken": page_taken,
            "per_page": per_page,
            "published_total": published_total,
            "taken_total": taken_total,
            "published_total_pages": published_total_pages,
            "taken_total_pages": taken_total_pages,
        },
    )
