from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import RankingCategory, RankingSubcategory


if TYPE_CHECKING:
    from app.models.monthly_ranking import MonthlyRanking
    from app.models.user import User


class RankingEntry(Base):
    __tablename__ = "ranking_entries"

    __table_args__ = (
        CheckConstraint(
            "position BETWEEN 1 AND 3",
            name="ck_ranking_entries_position_top3",
        ),
        UniqueConstraint(
            "monthly_ranking_id",
            "category",
            "subcategory",
            "position",
            name="uq_ranking_entries_slot",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    monthly_ranking_id: Mapped[int] = mapped_column(
        ForeignKey("monthly_rankings.id"),
        nullable=False,
    )

    category: Mapped[RankingCategory] = mapped_column(
        SQLAlchemyEnum(RankingCategory),
        nullable=False,
    )

    subcategory: Mapped[RankingSubcategory] = mapped_column(
        SQLAlchemyEnum(RankingSubcategory),
        nullable=False,
    )

    position: Mapped[int] = mapped_column(Integer, nullable=False)

    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    score: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    monthly_ranking: Mapped["MonthlyRanking"] = relationship(
        back_populates="entries",
    )

    student: Mapped["User"] = relationship(
        back_populates="ranking_entries",
        foreign_keys=[student_id],
    )
