import logging
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import codeforces, vjudge
from app.models import Contest, ContestStanding, StudentProfile
from app.models.enums import ContestCategory, ContestJudge, EmailItemType
from app.services.announcements import item_recipients


logger = logging.getLogger(__name__)

_SETTLE_TIME = timedelta(minutes=10)  # judging can finish a little after the contest does
_GIVE_UP_AFTER = timedelta(days=1)
_JUDGE = {
    ContestJudge.CODEFORCES: (codeforces.get_standings, StudentProfile.codeforces_handle),
    ContestJudge.VJUDGE: (vjudge.get_standings, StudentProfile.vjudge_handle),
}


def sync_standings(db: Session) -> None:
    """Job: update the standings of every contest that is running, or ended without a final update."""
    now = datetime.now(timezone.utc)
    contests = db.scalars(select(Contest).where(
        Contest.category == ContestCategory.INTERNAL,
        Contest.is_published,
        Contest.start_time <= now,
        Contest.end_time > now - _GIVE_UP_AFTER,
    )).all()
    for contest in contests:
        last_sync = db.scalar(
            select(func.max(ContestStanding.synced_at)).where(ContestStanding.contest_id == contest.id)
        )
        if last_sync and last_sync.replace(tzinfo=last_sync.tzinfo or timezone.utc) > contest.end_time + _SETTLE_TIME:
            continue
        try:
            _sync(db, contest)
        except (codeforces.CodeforcesError, vjudge.VjudgeError, ValueError) as e:
            db.rollback()
            logger.error("Contest %s: standings not updated: %s", contest.id, e)


def _sync(db: Session, contest: Contest) -> None:
    match = re.search(r"/(?:contest|gym)/(\d+)", contest.link or "")
    if match is None:
        raise ValueError("its link has no contest number")
    get_standings, handle_column = _JUDGE[contest.judge]
    student_ids = [user_id for user_id, _ in item_recipients(db, EmailItemType.CONTEST, contest)]
    students = {
        handle.lower(): user_id
        for user_id, handle in db.execute(
            select(StudentProfile.user_id, handle_column)
            .where(StudentProfile.user_id.in_(student_ids), handle_column.is_not(None))
        )
    }

    rows = [row for row in get_standings(int(match[1])) if row["handle"].lower() in students]
    if not rows:  # keep what is there
        return
    places = sorted(row["place"] for row in rows)
    db.execute(delete(ContestStanding).where(ContestStanding.contest_id == contest.id))
    db.add_all(
        ContestStanding(
            contest_id=contest.id,
            student_id=students[row["handle"].lower()],
            rank=places.index(row["place"]) + 1,  # among our Students; a tie shares the rank
            problems_solved=row["solved"],
            penalty=row["penalty"],
            details=row["details"],
        )
        for row in rows
    )
    db.commit()
