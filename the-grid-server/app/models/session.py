
from datetime import datetime, timezone
from datetime import time as dt_time
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    Text,
    Time,
    Enum as SQLAlchemyEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import SessionType, SessionStatus, DayOfWeek


if TYPE_CHECKING:
    from app.models.semester import Semester
    from app.models.user import User
    from app.models.session_enrollment import SessionEnrollment
    from app.models.session_material import SessionMaterial
    from app.models.contest import Contest


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)

    semester_id: Mapped[int] = mapped_column(
        ForeignKey("semesters.id"),
        nullable=False,
    )

    type: Mapped[SessionType] = mapped_column(
        SQLAlchemyEnum(SessionType),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    cover_photo: Mapped[str | None] = mapped_column(String, nullable=True)

    day_of_week: Mapped[DayOfWeek] = mapped_column(
        SQLAlchemyEnum(DayOfWeek),
        nullable=False,
    )

    time: Mapped[dt_time] =mapped_column(Time, nullable=False)

    room: Mapped[str] = mapped_column(String, nullable=False)

    syllabus: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[SessionStatus] = mapped_column(
        SQLAlchemyEnum(SessionStatus),
        nullable=False,
        default=SessionStatus.ACTIVE,
    )

    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    closed_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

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

    # Relationships

    semester: Mapped["Semester"] = relationship(
        back_populates="sessions",
    )

    created_by_user: Mapped["User"] = relationship(
        back_populates="sessions_created",
        foreign_keys=[created_by],
    )

    closed_by_user: Mapped["User | None"] = relationship(
        back_populates="sessions_closed",
        foreign_keys=[closed_by],
    )

    enrollments: Mapped[list["SessionEnrollment"]] = relationship(
        back_populates="session",
    )

    materials: Mapped[list["SessionMaterial"]] = relationship(
        back_populates="session",
    )

    contests: Mapped[list["Contest"]] = relationship(
        back_populates="session",
    )