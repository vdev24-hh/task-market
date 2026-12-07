from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Enum,
    ForeignKey,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.database import Base
from src.shared.models import IntIdMixin, TimestampMixin

if TYPE_CHECKING:
    from src.tasks.models import Task
    from src.users.models import User


class ProposalStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Proposal(Base, IntIdMixin, TimestampMixin):
    __tablename__ = "proposals"
    __table_args__ = (
        UniqueConstraint(
            "task_id", "contractor_id", name="uq_proposal_task_contractor"
        ),
    )

    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"),
        index=True,
    )
    contractor_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    letter: Mapped[str] = mapped_column(Text)
    status: Mapped[ProposalStatus] = mapped_column(
        Enum(ProposalStatus, native_enum=False),
        default=ProposalStatus.PENDING,
    )

    task: Mapped["Task"] = relationship(back_populates="proposals")
    contractor: Mapped["User"] = relationship(back_populates="proposals")

    def __repr__(self) -> str:
        return f"<Proposal id={self.id} task_id={self.task_id} status={self.status}>"
