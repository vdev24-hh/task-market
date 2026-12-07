from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import and_, func, not_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.users.models import User, UserRole

from .models import Task, TaskStatus


class TaskService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _paginate(
        self,
        filters: list,
        *,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[list[Task], int]:
        count_stmt = select(func.count()).select_from(Task).where(*filters)
        total = await self.session.scalar(count_stmt) or 0

        stmt = (
            select(Task)
            .where(*filters)
            .order_by(Task.id.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total

    async def list_open_tasks(
        self,
        *,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[list[Task], int]:
        return await self._paginate(
            [Task.status == TaskStatus.OPEN],
            offset=offset,
            limit=limit,
        )

    async def get_task(self, task_id: int, current_user: User | None) -> Task | None:
        stmt = (
            select(Task).where(Task.id == task_id)
            if current_user is not None and current_user.role == UserRole.ADMIN
            else select(Task).where(
                and_(
                    Task.id == task_id,
                    not_(
                        and_(
                            Task.status == TaskStatus.PENDING,
                            Task.client_id
                            != (None if current_user is None else current_user.id),
                        )
                    ),
                )
            )
        ).limit(1)
        return await self.session.scalar(stmt)

    async def create_task(
        self, title: str, description: str, budget: Decimal, client_id: int
    ) -> Task:
        task = Task(
            title=title,
            description=description,
            budget=budget,
            client_id=client_id,
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def finish(
        self, new_status: TaskStatus, task_id: int, current_user_id: int
    ) -> Task:
        if new_status not in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You can only complete or cancel this task",
            )
        task = await self.session.get(Task, task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
        if task.status != TaskStatus.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Task is not in progress",
            )
        if current_user_id not in (task.client_id, task.contractor_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not task client or contractor",
            )
        task.status = new_status
        await self.session.commit()
        return task

    async def list_tasks_by_client(
        self,
        client_id: int,
        *,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[list[Task], int]:
        return await self._paginate(
            [Task.client_id == client_id],
            offset=offset,
            limit=limit,
        )

    async def list_tasks_by_contractor(
        self,
        contractor_id: int,
        *,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[list[Task], int]:
        return await self._paginate(
            [Task.contractor_id == contractor_id],
            offset=offset,
            limit=limit,
        )

    async def list_tasks_for_moderation(
        self,
        *,
        status: TaskStatus | None = None,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[list[Task], int]:
        filters = []
        if status is not None:
            filters.append(Task.status == status)
        return await self._paginate(filters, offset=offset, limit=limit)

    async def change_task_publication_status(
        self,
        task_id: int,
        new_status: TaskStatus,
    ) -> Task:
        if new_status not in (TaskStatus.PENDING, TaskStatus.OPEN):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin can only change status between PENDING and OPEN",
            )

        task = await self.session.get(Task, task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found",
            )

        if task.status not in (TaskStatus.PENDING, TaskStatus.OPEN):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot change status of task that is not in PENDING or OPEN state",
            )

        if task.status == new_status:
            return task

        task.status = new_status
        await self.session.commit()
        await self.session.refresh(task)
        return task
