from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import AIRequestType


if TYPE_CHECKING:
    from app.models.user import User


class AIRequest(Base):
    __tablename__ = "ai_requests"

    id: Mapped[int] = mapped_column(primary_key=True)

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    type: Mapped[AIRequestType] = mapped_column(
        SQLAlchemyEnum(AIRequestType),
        nullable=False,
    )

    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    result: Mapped[str] = mapped_column(Text, nullable=False)

    student: Mapped["User"] = relationship(
        back_populates="ai_requests",
        foreign_keys=[student_id],
    )
