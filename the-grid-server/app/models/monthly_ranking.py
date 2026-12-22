from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


if TYPE_CHECKING:
    from app.models.ranking_entry import RankingEntry


class MonthlyRanking(Base):
    __tablename__ = "monthly_rankings"

    __table_args__ = (
        UniqueConstraint(
            "year",
            "month",
            name="uq_monthly_rankings_year_month",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    year: Mapped[int] = mapped_column(Integer, nullable=False)

    month: Mapped[int] = mapped_column(Integer, nullable=False)

    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    entries: Mapped[list["RankingEntry"]] = relationship(
        back_populates="monthly_ranking",
    )
