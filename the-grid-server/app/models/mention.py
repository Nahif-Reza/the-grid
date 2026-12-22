from typing import TYPE_CHECKING

from sqlalchemy import (
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Integer,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import MentionSourceType


if TYPE_CHECKING:
    from app.models.user import User


class Mention(Base):
    __tablename__ = "mentions"

    source_type: Mapped[MentionSourceType] = mapped_column(
        SQLAlchemyEnum(MentionSourceType),
        primary_key=True,
    )

    source_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    mentioned_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        primary_key=True,
    )

    mentioned_user: Mapped["User"] = relationship(
        back_populates="mentions",
        foreign_keys=[mentioned_user_id],
    )
