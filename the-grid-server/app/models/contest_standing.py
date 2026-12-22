from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


if TYPE_CHECKING:
    from app.models.contest import Contest
    from app.models.user import User


class ContestStanding(Base):
    __tablename__ = "contest_standings"

    __table_args__ = (
        UniqueConstraint(
            "contest_id",
            "student_id",
            name="uq_contest_standings_contest_student",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    contest_id: Mapped[int] = mapped_column(
        ForeignKey("contests.id"),
        nullable=False,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    rank: Mapped[int] = mapped_column(Integer, nullable=False)

    problems_solved: Mapped[int] = mapped_column(Integer, nullable=False)

    penalty: Mapped[int] = mapped_column(Integer, nullable=False)

    details: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)

    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    contest: Mapped["Contest"] = relationship(
        back_populates="standings",
    )

    student: Mapped["User"] = relationship(
        back_populates="contest_standings",
        foreign_keys=[student_id],
    )
