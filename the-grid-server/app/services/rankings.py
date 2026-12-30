import logging
import time
from datetime import date, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.config import BANGLADESH
from app.core import codeforces
from app.models import Ban, MonthlyRanking, RankingEntry, Semester, StudentProfile, User, UserRole
from app.models.enums import BanStatus, Gender, RankingCategory, RankingSubcategory, Role
from app.schemas.common import Page, PageParams
from app.schemas.rankings import MonthlyRankingListItemOut


logger = logging.getLogger(__name__)

_UNRATED = 800  # what a problem without a rating counts as
_PAUSE = 2  # seconds between Codeforces requests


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


# The monthly job

def _solver_score(handle: str, start: float, end: float) -> float:
    """Each problem solved for the first time that month is worth its rating / 100."""
    return sum(p.get("rating", _UNRATED) for p in codeforces.get_first_solves(handle, start, end)) / 100


def _contestant_score(handle: str, start: float, end: float) -> float:
    """The rating gained that month."""
    return sum(codeforces.get_rating_changes(handle, start, end))


_SCORE = {RankingCategory.TOP_SOLVER: _solver_score, RankingCategory.TOP_CONTESTANT: _contestant_score}


def _get_score(category: RankingCategory, handle: str, start: float, end: float) -> float:
    for tries_left in (2, 1, 0):
        time.sleep(_PAUSE)
        try:
            return _SCORE[category](handle, start, end)
        except codeforces.CodeforcesError as e:
            if "not found" in str(e):  # a wrong handle must not block everyone's ranking
                logger.warning("Ranking: Codeforces handle %s doesn't exist", handle)
                return 0
            if not tries_left:
                raise


def _is_fresher(student_id: str, semester: Semester | None) -> bool:
    """Admitted this semester or in one of the previous two. An ID starts with the year and the semester: 261..."""
    if semester is None:
        return False
    admitted = (2000 + int(student_id[:2])) * 3 + int(student_id[2])
    return semester.year * 3 + semester.semester_number - admitted <= 2


def publish_monthly_ranking(db: Session) -> None:
    """Job: publish last month's ranking, if it isn't there yet."""
    end = datetime.now(BANGLADESH).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    start = (end - timedelta(days=1)).replace(day=1)
    if db.scalar(select(MonthlyRanking.id).where(
        MonthlyRanking.year == start.year, MonthlyRanking.month == start.month,
    )):
        return

    semester = db.scalar(select(Semester).where(Semester.is_current))
    students = [
        (user_id, handle, gender == Gender.FEMALE, _is_fresher(student_id, semester))
        for user_id, handle, gender, student_id in db.execute(
            select(User.id, StudentProfile.codeforces_handle, User.gender, StudentProfile.student_id)
            .join(StudentProfile, StudentProfile.user_id == User.id)
            .where(
                StudentProfile.codeforces_handle.is_not(None),
                User.id.in_(select(UserRole.user_id).where(
                    UserRole.role == Role.STUDENT, UserRole.removed_at.is_(None),
                )),
                User.id.not_in(select(Ban.student_id).where(
                    Ban.status == BanStatus.ACTIVE, Ban.end_date >= date.today(),
                )),
            )
            .order_by(User.id)
        )
    ]
    db.commit()  # don't keep a transaction open while Codeforces answers
    if not students:
        return

    ranking = MonthlyRanking(year=start.year, month=start.month)
    for category in RankingCategory:
        scored = [(_get_score(category, s[1], start.timestamp(), end.timestamp()), s) for s in students]
        ranked = sorted((row for row in scored if row[0] > 0), key=lambda row: -row[0])
        rest = ranked[3:]  # whoever makes General appears only there
        groups = {
            RankingSubcategory.GENERAL: ranked[:3],
            RankingSubcategory.FRESHER: [row for row in rest if row[1][3]][:3],
            RankingSubcategory.FEMALE: [row for row in rest if row[1][2] and not row[1][3]][:3],
        }
        ranking.entries += [
            RankingEntry(
                category=category, subcategory=subcategory, position=position, student_id=student[0], score=score,
            )
            for subcategory, rows in groups.items()
            for position, (score, student) in enumerate(rows, 1)
        ]
    db.add(ranking)
    db.commit()
