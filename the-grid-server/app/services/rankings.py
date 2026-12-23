from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.models import MonthlyRanking, RankingEntry, User
from app.schemas.common import Page, PageParams
from app.schemas.rankings import MonthlyRankingListItemOut


def list_rankings(db: Session, params: PageParams) -> Page[MonthlyRankingListItemOut]:
    total = db.scalar(select(func.count()).select_from(MonthlyRanking))
    rows = db.scalars(
        select(MonthlyRanking)
        .order_by(MonthlyRanking.year.desc(), MonthlyRanking.month.desc())
        .offset(params.offset)
        .limit(params.size)
    ).all()
    return Page[MonthlyRankingListItemOut](items=rows, total=total, page=params.page, size=params.size)


def _get_one(db: Session, stmt: Select[tuple[MonthlyRanking]]) -> MonthlyRanking:
    ranking = db.scalar(stmt.options(
        selectinload(MonthlyRanking.entries).selectinload(RankingEntry.student).selectinload(User.student_profile)
    ))
    if ranking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ranking not found")
    return ranking


def get_latest_ranking(db: Session) -> MonthlyRanking:
    return _get_one(db, select(MonthlyRanking).order_by(
        MonthlyRanking.year.desc(), MonthlyRanking.month.desc(),
    ).limit(1))


def get_ranking(db: Session, year: int, month: int) -> MonthlyRanking:
    return _get_one(db, select(MonthlyRanking).where(MonthlyRanking.year == year, MonthlyRanking.month == month))
