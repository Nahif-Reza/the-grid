from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import BanStatus


if TYPE_CHECKING:
    from app.models.user import User


class Ban(Base):
    __tablename__ = "bans"

    __table_args__ = (
        CheckConstraint(
            "end_date >= start_date",
            name="ck_bans_end_after_start",
        ),
        # A Student has at most one ACTIVE ban at a time.
        Index(
            "uq_bans_one_active_per_student",
            "student_id",
            unique=True,
            postgresql_where=text("status = 'ACTIVE'"),
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    reason: Mapped[str] = mapped_column(Text, nullable=False)

    evidence: Mapped[str | None] = mapped_column(String, nullable=True)

    start_date: Mapped[date] = mapped_column(Date, nullable=False)

    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    status: Mapped[BanStatus] = mapped_column(
        SQLAlchemyEnum(BanStatus),
        nullable=False,
        default=BanStatus.ACTIVE,
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    lifted_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    lifted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    student: Mapped["User"] = relationship(
        back_populates="bans",
        foreign_keys=[student_id],
    )

    created_by_user: Mapped["User"] = relationship(
        back_populates="bans_created",
        foreign_keys=[created_by],
    )

    lifted_by_user: Mapped["User | None"] = relationship(
        back_populates="bans_lifted",
        foreign_keys=[lifted_by],
    )
