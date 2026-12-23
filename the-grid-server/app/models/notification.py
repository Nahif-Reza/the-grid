from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Index,
    Integer,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import (
    NotificationItemType,
    NotificationKind,
    NotificationReadState,
    NotificationType,
)


if TYPE_CHECKING:
    from app.models.user import User


class Notification(Base):
    __tablename__ = "notifications"

    __table_args__ = (
        # The unread count runs on almost every page load.
        Index("ix_notifications_recipient_read_state", "recipient_id", "read_state"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    recipient_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    kind: Mapped[NotificationKind] = mapped_column(
        SQLAlchemyEnum(NotificationKind),
        nullable=False,
    )

    type: Mapped[NotificationType | None] = mapped_column(
        SQLAlchemyEnum(NotificationType),
        nullable=True,
    )

    item_type: Mapped[NotificationItemType | None] = mapped_column(
        SQLAlchemyEnum(NotificationItemType),
        nullable=True,
    )

    item_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    message: Mapped[str] = mapped_column(Text, nullable=False)

    read_state: Mapped[NotificationReadState] = mapped_column(
        SQLAlchemyEnum(NotificationReadState),
        nullable=False,
        default=NotificationReadState.UNREAD,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    recipient: Mapped["User"] = relationship(
        back_populates="notifications",
        foreign_keys=[recipient_id],
    )
