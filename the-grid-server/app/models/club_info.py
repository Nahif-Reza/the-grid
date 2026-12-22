from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from app.models.user import User


class ClubInfo(Base):
    __tablename__ = "club_info"

    __table_args__ = (
        # One record only.
        CheckConstraint("id = 1", name="ck_club_info_single_row"),
    )

    # Always 1, never from the sequence: one failed insert would push it to 2.
    id: Mapped[int] = mapped_column(primary_key=True, default=1)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    updated_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_by_user: Mapped["User"] = relationship(
        back_populates="club_info_updates",
        foreign_keys=[updated_by],
    )
