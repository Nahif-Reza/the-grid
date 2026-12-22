from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user import User

class ExternalTrainerProfile(Base):
    __tablename__ = "external_trainer_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        primary_key=True
    )

    organization: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    university_name: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    codeforces_profile: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    user: Mapped["User"] = relationship(
        back_populates="external_trainer_profile"
    )