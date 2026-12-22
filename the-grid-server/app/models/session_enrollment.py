
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Enum as SQLAlchemyEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import SessionEnrollmentStatus


if TYPE_CHECKING:
    from app.models.session import Session
    from app.models.user import User


class SessionEnrollment(Base):
    __tablename__ = "session_enrollments"

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "student_id",
            name="uq_session_enrollments_session_student",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id"),
        nullable=False,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    status: Mapped[SessionEnrollmentStatus] = mapped_column(
        SQLAlchemyEnum(SessionEnrollmentStatus),
        nullable=False,
    )

    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    decided_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships

    session: Mapped["Session"] = relationship(
        back_populates="enrollments",
    )

    student: Mapped["User"] = relationship(
        back_populates="session_enrollments",
        foreign_keys=[student_id],
    )

    decided_by_user: Mapped["User | None"] = relationship(
        back_populates="enrollment_decisions",
        foreign_keys=[decided_by],
    )
