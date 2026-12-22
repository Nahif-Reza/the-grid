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
from app.models.enums import AnnouncementKind, EmailItemType


if TYPE_CHECKING:
    from app.models.user import User
    from app.models.sent_email import SentEmail


class Announcement(Base):
    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(primary_key=True)

    title: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    cover_photo: Mapped[str | None] = mapped_column(String, nullable=True)

    kind: Mapped[AnnouncementKind] = mapped_column(
        SQLAlchemyEnum(AnnouncementKind),
        nullable=False,
    )

    item_type: Mapped[EmailItemType | None] = mapped_column(
        SQLAlchemyEnum(EmailItemType),
        nullable=True,
    )

    item_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    created_by_user: Mapped["User"] = relationship(
        back_populates="announcements_created",
        foreign_keys=[created_by],
    )

    sent_emails: Mapped[list["SentEmail"]] = relationship(
        back_populates="announcement",
    )
