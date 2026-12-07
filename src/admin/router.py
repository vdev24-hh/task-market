from typing import Annotated

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.database import get_session
from src.shared.templates import templates
from src.tasks.models import TaskStatus
from src.tasks.service import TaskService
from src.users import AdminUserRouterDep

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[AdminUserRouterDep],
)


@router.get("", response_class=HTMLResponse)
async def admin_index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="admin/index.html",
    )


@router.get("/tasks", response_class=HTMLResponse)
async def admin_tasks(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 10,
):
    parsed_status: TaskStatus | None = None
    if status_filter:
        try:
            parsed_status = TaskStatus(status_filter)
        except ValueError:
            parsed_status = None

    service = TaskService(session)
    tasks, total = await service.list_tasks_for_moderation(
        status=parsed_status,
        offset=(page - 1) * per_page,
        limit=per_page,
    )
    total_pages = max(1, (total + per_page - 1) // per_page)
    current_url = str(request.url)

    return templates.TemplateResponse(
        request=request,
        name="admin/tasks.html",
        context={
            "tasks": tasks,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages,
            "status_filter": parsed_status.value if parsed_status else "",
            "all_statuses": list(TaskStatus),
            "current_url": current_url,
        },
    )


@router.post("/tasks/{task_id}/publish")
async def admin_publish_task(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
    next_url: Annotated[str, Form()] = "",
):
    service = TaskService(session)
    await service.change_task_publication_status(task_id, TaskStatus.OPEN)
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/admin/tasks"
    return RedirectResponse(
        url=next_url,
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/tasks/{task_id}/unpublish")
async def admin_unpublish_task(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
    next_url: Annotated[str, Form()] = "",
):
    service = TaskService(session)
    await service.change_task_publication_status(task_id, TaskStatus.PENDING)
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/admin/tasks"
    return RedirectResponse(
        url=next_url,
        status_code=status.HTTP_303_SEE_OTHER,
    )
