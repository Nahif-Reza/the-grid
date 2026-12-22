
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, text
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import Role, TrainerType

if TYPE_CHECKING:
    from app.models.user import User


class UserRole(Base):
    __tablename__ = "user_roles"

    __table_args__ = (
        # At most one active Manager at a time.
        Index(
            "uq_user_roles_one_active_manager",
            "role",
            unique=True,
            postgresql_where=text("role = 'MANAGER' AND removed_at IS NULL"),
            sqlite_where=text("role = 'MANAGER' AND removed_at IS NULL"),
        ),
        # A user holds each role at most once at a time.
        Index(
            "uq_user_roles_one_active_per_user",
            "user_id",
            "role",
            unique=True,
            postgresql_where=text("removed_at IS NULL"),
            sqlite_where=text("removed_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    role: Mapped[Role] = mapped_column(
        SQLAlchemyEnum(Role),
        nullable=False,
    )

    trainer_type: Mapped[TrainerType | None] = mapped_column(
        SQLAlchemyEnum(TrainerType),
        nullable=True,
    )

    assigned_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    removed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Python Level Relationships to navigate

    user: Mapped["User"] = relationship(
        back_populates="user_roles",
        foreign_keys=[user_id],
    )

    assigned_by_user: Mapped["User | None"] = relationship(
        back_populates="roles_assigned",
        foreign_keys=[assigned_by],
    )
