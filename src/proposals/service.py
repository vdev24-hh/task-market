from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.tasks.models import Task, TaskStatus

from .models import Proposal, ProposalStatus


class ProposalService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_proposal(
        self,
        *,
        task_id: int,
        contractor_id: int,
        letter: str,
    ) -> Proposal:
        task = await self.session.scalar(
            select(Task).where(Task.id == task_id).with_for_update()
        )
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Заказ не найден.",
            )

        if task.status != TaskStatus.OPEN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Откликнуться можно только на опубликованный заказ.",
            )

        if task.client_id == contractor_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нельзя оставить отклик на собственный заказ.",
            )

        if task.contractor_id is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="На этот заказ уже выбран исполнитель.",
            )

        existing = await self.session.scalar(
            select(Proposal).where(
                Proposal.task_id == task_id,
                Proposal.contractor_id == contractor_id,
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Вы уже оставили отклик на этот заказ.",
            )

        proposal = Proposal(
            task_id=task_id,
            contractor_id=contractor_id,
            letter=letter,
            status=ProposalStatus.PENDING,
        )
        self.session.add(proposal)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Вы уже оставили отклик на этот заказ.",
            ) from None

        await self.session.refresh(proposal)
        return proposal

    async def list_task_proposals(self, task_id: int) -> list[Proposal]:
        stmt = (
            select(Proposal)
            .where(Proposal.task_id == task_id)
            .options(selectinload(Proposal.contractor))
            .order_by(Proposal.created_at.desc())
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def accept_proposal(self, *, proposal_id: int, client_id: int) -> Proposal:
        task_id = await self.session.scalar(
            select(Proposal.task_id).where(Proposal.id == proposal_id)
        )
        if task_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Отклик не найден.",
            )

        task = await self.session.scalar(
            select(Task).where(Task.id == task_id).with_for_update()
        )
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Заказ не найден.",
            )

        proposal = await self.session.scalar(
            select(Proposal)
            .where(Proposal.id == proposal_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if proposal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Отклик не найден.",
            )

        if task.client_id != client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Только автор заказа может выбрать исполнителя.",
            )
        if task.status != TaskStatus.OPEN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Заказ больше не доступен для выбора исполнителя.",
            )
        if task.contractor_id is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="На этот заказ уже выбран исполнитель.",
            )
        if proposal.status != ProposalStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Этот отклик уже обработан или отозван.",
            )
        if proposal.contractor_id == task.client_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нельзя принять отклик от самого заказчика.",
            )

        proposal.status = ProposalStatus.ACCEPTED
        task.contractor_id = proposal.contractor_id
        task.status = TaskStatus.IN_PROGRESS

        await self.session.execute(
            update(Proposal)
            .where(
                Proposal.task_id == task.id,
                Proposal.id != proposal.id,
                Proposal.status == ProposalStatus.PENDING,
            )
            .values(status=ProposalStatus.REJECTED)
        )

        await self.session.commit()
        return proposal
