import calendar
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, computed_field, field_validator

from app.models.enums import RankingCategory, RankingSubcategory
from app.schemas.users import UserPublicOut


class RankingEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category: RankingCategory
    subcategory: RankingSubcategory
    position: int 
    student: UserPublicOut  
    score: Decimal


class MonthlyRankingListItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    year: int 
    month: int 
    published_at: datetime 

    @computed_field
    @property
    def name(self) -> str:
        return f"{calendar.month_name[self.month]} {self.year}"


class MonthlyRankingOut(MonthlyRankingListItemOut):
    entries: list[RankingEntryOut]

    @field_validator("entries", mode="before")
    @classmethod
    def in_display_order(cls, entries):
        return sorted(
            entries,
            key=lambda e: (
                list(RankingCategory).index(e.category),
                list(RankingSubcategory).index(e.subcategory),
                e.position,
            ),
        )