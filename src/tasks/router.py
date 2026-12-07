from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.proposals.service import ProposalService
from src.shared.database import get_session
from src.shared.templates import templates
from src.users import CurrentUserDep, OptionalUserDep

from .models import TaskStatus
from .service import TaskService

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("", response_class=HTMLResponse)
async def tasks_list(
    request: Request,
    current_user: OptionalUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 10,
):
    service = TaskService(session)
    tasks, total = await service.list_open_tasks(
        offset=(page - 1) * per_page,
        limit=per_page,
    )
    total_pages = max(1, (total + per_page - 1) // per_page)

    return templates.TemplateResponse(
        request=request,
        name="tasks/list.html",
        context={
            "is_guest": not current_user,
            "tasks": tasks,
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    )


@router.post("/create")
async def create_task(
    current_user: CurrentUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
    title: Annotated[str, Form(min_length=1, max_length=200)],
    description: Annotated[str, Form(min_length=1, max_length=10_000)],
    budget: Annotated[
        Decimal,
        Form(gt=0, le=Decimal("99999999999999.99")),
    ],
):
    service = TaskService(session)
    task = await service.create_task(
        title=title,
        description=description,
        budget=budget,
        client_id=current_user.id,
    )
    return RedirectResponse(
        url=f"/tasks/{task.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/{task_id}/finish")
async def finish_task(
    task_id: int,
    current_user: CurrentUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
    new_status: Annotated[TaskStatus, Form()],
):
    service = TaskService(session)
    await service.finish(
        new_status=new_status,
        task_id=task_id,
        current_user_id=current_user.id,
    )
    return RedirectResponse(
        url=f"/tasks/{task_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/{task_id}")
async def get_task(
    request: Request,
    task_id: int,
    current_user: OptionalUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    task_service = TaskService(session)
    proposal_service = ProposalService(session)
    task = await task_service.get_task(
        task_id=task_id,
        current_user=current_user,
    )
    if task is None:
        return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)

    shown_proposals = []
    if current_user is not None:
        proposals = await proposal_service.list_task_proposals(task_id=task_id)
        if current_user.id == task.client_id:
            shown_proposals = proposals
        else:
            shown_proposals = [
                p for p in proposals if p.contractor_id == current_user.id
            ]

    return templates.TemplateResponse(
        request=request,
        name="tasks/task.html",
        context={
            "is_guest": not current_user,
            "task": task,
            "current_user": current_user,
            "is_task_client": current_user is not None
            and current_user.id == task.client_id,
            "is_task_contractor": current_user is not None
            and current_user.id == task.contractor_id,
            "proposals": shown_proposals,
        },
    )
