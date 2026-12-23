from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.core.dependencies import DbSession
from app.schemas.common import Page, PageParams
from app.schemas.rankings import MonthlyRankingListItemOut, MonthlyRankingOut
from app.services import rankings as rankings_service

router = APIRouter(prefix="/rankings", tags=["rankings"])


@router.get("", response_model=Page[MonthlyRankingListItemOut])
def list_rankings(params: Annotated[PageParams, Query()], db: DbSession):
    return rankings_service.list_rankings(db, params)


@router.get("/latest", response_model=MonthlyRankingOut)
def get_latest_ranking(db: DbSession):
    return rankings_service.get_latest_ranking(db)


@router.get("/{year}/{month}", response_model=MonthlyRankingOut)
def get_ranking(
    year: Annotated[int, Path(ge=2000, le=2200)], month: Annotated[int, Path(ge=1, le=12)], db: DbSession,
):
    return rankings_service.get_ranking(db, year, month)
