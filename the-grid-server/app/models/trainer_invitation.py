
from typing import TYPE_CHECKING
from datetime import datetime, timezone, timedelta

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import TrainerInvitationStatus

if TYPE_CHECKING:
    from app.models.user import User


EXPIRY_DAYS = 7


class TrainerInvitation(Base):
    __tablename__ = "trainer_invitations"

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    invitee_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    invited_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    status: Mapped[TrainerInvitationStatus] = mapped_column(
        SQLAlchemyEnum(TrainerInvitationStatus),
        nullable=False,
    )

    invited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
        + timedelta(days=EXPIRY_DAYS),
        nullable=False,
    )

    # Relationships

    invitee_user: Mapped["User"] = relationship(
        back_populates="received_trainer_invitations",
        foreign_keys=[invitee_user_id],
    )

    invited_by_user: Mapped["User"] = relationship(
        back_populates="sent_trainer_invitations",
        foreign_keys=[invited_by],
    )
