from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


if TYPE_CHECKING:
    from app.models.form_field import FormField
    from app.models.registration import Registration


class RegistrationAnswer(Base):
    __tablename__ = "registration_answers"

    registration_id: Mapped[int] = mapped_column(
        ForeignKey("registrations.id"),
        primary_key=True,
    )

    field_id: Mapped[int] = mapped_column(
        ForeignKey("form_fields.id"),
        primary_key=True,
    )

    value: Mapped[str | None] = mapped_column(Text, nullable=True)

    registration: Mapped["Registration"] = relationship(
        back_populates="answers",
    )

    field: Mapped["FormField"] = relationship(
        back_populates="answers",
    )
