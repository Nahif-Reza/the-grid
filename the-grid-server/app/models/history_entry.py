from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import HistoryEntryType


if TYPE_CHECKING:
    from app.models.contest import Contest
    from app.models.history_image import HistoryImage
    from app.models.user import User


class HistoryEntry(Base):
    __tablename__ = "history_entries"

    id: Mapped[int] = mapped_column(primary_key=True)

    external_contest_id: Mapped[int | None] = mapped_column(
        ForeignKey("contests.id"),
        unique=True,
        nullable=True,
    )

    entry_type: Mapped[HistoryEntryType] = mapped_column(
        SQLAlchemyEnum(HistoryEntryType),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String, nullable=False)

    year: Mapped[int] = mapped_column(Integer, nullable=False)

    results: Mapped[str | None] = mapped_column(Text, nullable=True)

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

    external_contest: Mapped["Contest | None"] = relationship(
        back_populates="history_entry",
        foreign_keys=[external_contest_id],
    )

    created_by_user: Mapped["User"] = relationship(
        back_populates="history_entries_created",
        foreign_keys=[created_by],
    )

    images: Mapped[list["HistoryImage"]] = relationship(
        back_populates="history_entry",
        order_by="HistoryImage.id",
    )
