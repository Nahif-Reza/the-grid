from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, text, Enum as SQAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import ScopeRole, ScopeTargetType


if TYPE_CHECKING:
    from app.models.user import User 


class Scope(Base):
    __tablename__ = "scopes"

    __table_args__ = (
        # The same scope is active at most once. An expired scope still has
        # removed_at empty, so before granting a scope again the service must
        # set removed_at on the user's expired rows for that target.
        Index(
            "uq_scopes_one_active",
            "user_id",
            "role",
            "target_type",
            "target_id",
            unique=True,
            postgresql_where=text("removed_at IS NULL"),
            sqlite_where=text("removed_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True 
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    role: Mapped[ScopeRole] = mapped_column(
        SQAlchemyEnum(ScopeRole),
        nullable=False
    )

    target_type: Mapped[ScopeTargetType] = mapped_column(
        SQAlchemyEnum(ScopeTargetType),
        nullable=False
    )

    target_id: Mapped[int] = mapped_column(
        nullable=False
    )

    granted_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    removed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


    user: Mapped["User"] = relationship(
        back_populates="scopes",
        foreign_keys=[user_id]
    )

    granted_by_user: Mapped["User"] = relationship(
        back_populates="scopes_granted",
        foreign_keys=[granted_by]
    )