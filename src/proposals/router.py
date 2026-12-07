from typing import Annotated

from fastapi import APIRouter, Depends, Form, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.database import get_session
from src.users import CurrentUserDep

from .service import ProposalService

router = APIRouter(prefix="/proposals", tags=["Proposals"])


@router.post("/create")
async def create_proposal(
    current_user: CurrentUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
    task_id: Annotated[int, Form(gt=0)],
    letter: Annotated[str, Form(min_length=1, max_length=5_000)],
):
    service = ProposalService(session)
    await service.create_proposal(
        task_id=task_id,
        contractor_id=current_user.id,
        letter=letter,
    )
    return RedirectResponse(
        url=f"/tasks/{task_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/{proposal_id}/accept")
async def accept_proposal(
    proposal_id: int,
    current_user: CurrentUserDep,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    service = ProposalService(session)
    proposal = await service.accept_proposal(
        proposal_id=proposal_id,
        client_id=current_user.id,
    )
    return RedirectResponse(
        url=f"/tasks/{proposal.task_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
