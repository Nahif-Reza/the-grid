from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import (
    RegistrationFormItemType,
    RegistrationPaymentStatus,
    RegistrationStatus,
)


if TYPE_CHECKING:
    from app.models.payment import Payment
    from app.models.registration_answer import RegistrationAnswer
    from app.models.user import User


class Registration(Base):
    __tablename__ = "registrations"

    __table_args__ = (
        UniqueConstraint(
            "item_type",
            "item_id",
            "student_id",
            name="uq_registrations_item_student",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    item_type: Mapped[RegistrationFormItemType] = mapped_column(
        SQLAlchemyEnum(RegistrationFormItemType),
        nullable=False,
    )

    item_id: Mapped[int] = mapped_column(Integer, nullable=False)

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    status: Mapped[RegistrationStatus] = mapped_column(
        SQLAlchemyEnum(RegistrationStatus),
        nullable=False,
        default=RegistrationStatus.REGISTERED,
    )

    payment_status: Mapped[RegistrationPaymentStatus | None] = mapped_column(
        SQLAlchemyEnum(RegistrationPaymentStatus),
        nullable=True,
    )

    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    student: Mapped["User"] = relationship(
        back_populates="registrations",
        foreign_keys=[student_id],
    )

    answers: Mapped[list["RegistrationAnswer"]] = relationship(
        back_populates="registration",
        order_by="RegistrationAnswer.field_id",
    )

    payments: Mapped[list["Payment"]] = relationship(
        back_populates="registration",
    )
