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
from app.models.enums import (
    EmailItemType,
    EmailType,
    SystemEmailKind,
)


if TYPE_CHECKING:
    from app.models.announcement import Announcement
    from app.models.user import User


class SentEmail(Base):
    __tablename__ = "sent_emails"

    id: Mapped[int] = mapped_column(primary_key=True)

    email_type: Mapped[EmailType] = mapped_column(
        SQLAlchemyEnum(EmailType),
        nullable=False,
    )

    system_email_kind: Mapped[SystemEmailKind | None] = mapped_column(
        SQLAlchemyEnum(SystemEmailKind),
        nullable=True,
    )

    announcement_id: Mapped[int | None] = mapped_column(
        ForeignKey("announcements.id"),
        nullable=True,
    )

    item_type: Mapped[EmailItemType | None] = mapped_column(
        SQLAlchemyEnum(EmailItemType),
        nullable=True,
    )

    item_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    recipient_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    recipient_email: Mapped[str] = mapped_column(String, nullable=False)

    sent_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    subject: Mapped[str] = mapped_column(String, nullable=False)

    body: Mapped[str] = mapped_column(Text, nullable=False)

    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    announcement: Mapped["Announcement | None"] = relationship(
        back_populates="sent_emails",
    )

    recipient: Mapped["User"] = relationship(
        back_populates="received_emails",
        foreign_keys=[recipient_id],
    )

    sent_by_user: Mapped["User | None"] = relationship(
        back_populates="sent_emails",
        foreign_keys=[sent_by],
    )
