from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import SessionMaterialKind


if TYPE_CHECKING:
    from app.models.session import Session
    from app.models.user import User


class SessionMaterial(Base):
    __tablename__ = "session_materials"

    id: Mapped[int] = mapped_column(primary_key=True)

    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id"),
        nullable=False,
    )

    kind: Mapped[SessionMaterialKind] = mapped_column(
        SQLAlchemyEnum(SessionMaterialKind),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String, nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)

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

    session: Mapped["Session"] = relationship(
        back_populates="materials",
    )

    created_by_user: Mapped["User"] = relationship(
        back_populates="session_materials_created",
        foreign_keys=[created_by],
    )