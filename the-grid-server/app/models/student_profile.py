from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user import User

class StudentProfile(Base):
    __tablename__ = "student_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        primary_key=True
    )

    student_id: Mapped[str] = mapped_column(
        String,
        nullable=False,
        unique=True
    )

    codeforces_handle: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        unique=True
    )

    vjudge_handle: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        unique=True
    )

    user: Mapped["User"] = relationship(
        back_populates="student_profile"
    )