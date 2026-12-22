from datetime import date, datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import (
    ContestCategory,
    ContestFeeType,
    ContestJudge,
    ContestPaymentMethod,
    InternalContestType,
)


if TYPE_CHECKING:
    from app.models.contest_standing import ContestStanding
    from app.models.history_entry import HistoryEntry
    from app.models.session import Session
    from app.models.user import User


class Contest(Base):
    __tablename__ = "contests"

    id: Mapped[int] = mapped_column(primary_key=True)

    category: Mapped[ContestCategory] = mapped_column(
        SQLAlchemyEnum(ContestCategory),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    cover_photo: Mapped[str | None] = mapped_column(String, nullable=True)

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    internal_type: Mapped[InternalContestType | None] = mapped_column(
        SQLAlchemyEnum(InternalContestType),
        nullable=True,
    )

    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("sessions.id"),
        nullable=True,
    )

    judge: Mapped[ContestJudge | None] = mapped_column(
        SQLAlchemyEnum(ContestJudge),
        nullable=True,
    )

    link: Mapped[str | None] = mapped_column(String, nullable=True)

    password: Mapped[str | None] = mapped_column(String, nullable=True)

    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    registration_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fee_type: Mapped[ContestFeeType | None] = mapped_column(
        SQLAlchemyEnum(ContestFeeType),
        nullable=True,
    )

    payment_method: Mapped[ContestPaymentMethod | None] = mapped_column(
        SQLAlchemyEnum(ContestPaymentMethod),
        nullable=True,
    )

    amount: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )

    offline_payment_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    offline_payment_place: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    payment_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    is_published: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    host_university: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    contest_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    links: Mapped[list | dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    standings_link: Mapped[str | None] = mapped_column(String, nullable=True)

    problemset_link: Mapped[str | None] = mapped_column(String, nullable=True)

    editorial_link: Mapped[str | None] = mapped_column(String, nullable=True)

    created_by_user: Mapped["User"] = relationship(
        back_populates="contests_created",
        foreign_keys=[created_by],
    )

    session: Mapped["Session | None"] = relationship(
        back_populates="contests",
        foreign_keys=[session_id],
    )

    standings: Mapped[list["ContestStanding"]] = relationship(
        back_populates="contest",
    )

    history_entry: Mapped["HistoryEntry | None"] = relationship(
        back_populates="external_contest",
        foreign_keys="HistoryEntry.external_contest_id",
    )