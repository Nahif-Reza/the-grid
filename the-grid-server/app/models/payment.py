from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import PaymentMethod, PaymentStatus


if TYPE_CHECKING:
    from app.models.registration import Registration
    from app.models.user import User


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)

    registration_id: Mapped[int] = mapped_column(
        ForeignKey("registrations.id"),
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    method: Mapped[PaymentMethod] = mapped_column(
        SQLAlchemyEnum(PaymentMethod),
        nullable=False,
    )

    status: Mapped[PaymentStatus] = mapped_column(
        SQLAlchemyEnum(PaymentStatus),
        nullable=False,
    )

    gateway: Mapped[str | None] = mapped_column(String, nullable=True)

    transaction_id: Mapped[str | None] = mapped_column(String, nullable=True)

    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    marked_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    undone_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    undone_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    registration: Mapped["Registration"] = relationship(
        back_populates="payments",
    )

    marked_by_user: Mapped["User | None"] = relationship(
        back_populates="payments_marked",
        foreign_keys=[marked_by],
    )

    undone_by_user: Mapped["User | None"] = relationship(
        back_populates="payments_undone",
        foreign_keys=[undone_by],
    )
