from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import FormFieldType


if TYPE_CHECKING:
    from app.models.registration_form import RegistrationForm
    from app.models.registration_answer import RegistrationAnswer


class FormField(Base):
    __tablename__ = "form_fields"

    id: Mapped[int] = mapped_column(primary_key=True)

    form_id: Mapped[int] = mapped_column(
        ForeignKey("registration_forms.id"),
        nullable=False,
    )

    label: Mapped[str] = mapped_column(String, nullable=False)

    field_type: Mapped[FormFieldType] = mapped_column(
        SQLAlchemyEnum(FormFieldType),
        nullable=False,
    )

    options: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)

    is_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    position: Mapped[int] = mapped_column(Integer, nullable=False)

    form: Mapped["RegistrationForm"] = relationship(
        back_populates="fields",
    )

    answers: Mapped[list["RegistrationAnswer"]] = relationship(
        back_populates="field",
    )
