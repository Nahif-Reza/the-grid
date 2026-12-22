from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum as SQLAlchemyEnum, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import RegistrationFormItemType


if TYPE_CHECKING:
    from app.models.form_field import FormField


class RegistrationForm(Base):
    __tablename__ = "registration_forms"

    __table_args__ = (
        UniqueConstraint(
            "item_type",
            "item_id",
            name="uq_registration_forms_item",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    item_type: Mapped[RegistrationFormItemType] = mapped_column(
        SQLAlchemyEnum(RegistrationFormItemType),
        nullable=False,
    )

    item_id: Mapped[int] = mapped_column(Integer, nullable=False)

    is_published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    fields: Mapped[list["FormField"]] = relationship(
        back_populates="form",
        order_by="FormField.position",
    )
