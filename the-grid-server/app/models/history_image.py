from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


if TYPE_CHECKING:
    from app.models.history_entry import HistoryEntry


class HistoryImage(Base):
    __tablename__ = "history_images"

    id: Mapped[int] = mapped_column(primary_key=True)

    history_entry_id: Mapped[int] = mapped_column(
        ForeignKey("history_entries.id"),
        nullable=False,
    )

    image: Mapped[str] = mapped_column(String, nullable=False)

    history_entry: Mapped["HistoryEntry"] = relationship(
        back_populates="images",
        foreign_keys=[history_entry_id],
    )
