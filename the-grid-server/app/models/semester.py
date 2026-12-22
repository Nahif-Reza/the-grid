
from datetime import datetime, timezone, date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Integer,
    Date,
    DateTime,
    Boolean,
    ForeignKey,
    Index,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


if TYPE_CHECKING:
    from app.models.user import User
    from app.models.session import Session


class Semester(Base):
    __tablename__ = "semesters"

    __table_args__ = (
        UniqueConstraint(
            "year",
            "semester_number",
            name="uq_semesters_year_number",
        ),
        # Only one semester is current at a time.
        Index(
            "uq_semesters_one_current",
            "is_current",
            unique=True,
            postgresql_where=text("is_current"),
            sqlite_where=text("is_current"),
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    semester_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    set_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    set_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    set_by_user: Mapped["User"] = relationship(
        back_populates="semesters_set",
        foreign_keys=[set_by]
    )

    sessions: Mapped[list["Session"]] = relationship(
        back_populates="semester",
    )