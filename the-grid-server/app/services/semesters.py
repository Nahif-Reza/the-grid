from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import Semester, User
from app.models import Session as ClubSession
from app.models.enums import SessionStatus
from app.schemas.common import Page, PageParams
from app.schemas.semesters import SemesterCreate, SemesterOut, SemesterUpdate


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _close_current(db: Session) -> None:
    """Unset the current semester and close every active session. The caller commits."""
    db.execute(update(Semester).where(Semester.is_current).values(is_current=False))
    # closed_by stays empty: that marks an automatic close, which set_current_semester can undo.
    db.execute(
        update(ClubSession)
        .where(ClubSession.status == SessionStatus.ACTIVE)
        .values(status=SessionStatus.CLOSED, closed_at=datetime.now(timezone.utc))
    )


def _reopen_sessions(db: Session, semester: Semester) -> None:
    """Reopen what was closed automatically. Force-ended sessions (closed_by is set) stay closed."""
    db.execute(
        update(ClubSession)
        .where(
            ClubSession.semester_id == semester.id,
            ClubSession.status == SessionStatus.CLOSED,
            ClubSession.closed_by.is_(None),
        )
        .values(status=SessionStatus.ACTIVE, closed_at=None)
    )


def close_ended_sessions(db: Session) -> None:
    """Job: close the sessions of a semester on its end date."""
    db.execute(
        update(ClubSession)
        .where(
            ClubSession.status == SessionStatus.ACTIVE,
            ClubSession.semester_id.in_(select(Semester.id).where(Semester.end_date <= date.today())),
        )
        .values(status=SessionStatus.CLOSED, closed_at=datetime.now(timezone.utc))
    )
    db.commit()


def _commit_current(db: Session, semester: Semester) -> Semester:
    try:
        db.commit()
    except IntegrityError:  # someone else set a semester at the same moment
        db.rollback()
        raise _conflict("The semester was just changed by someone else. Reload and try again.")
    db.refresh(semester)
    return semester


def list_semesters(db: Session, params: PageParams) -> Page[SemesterOut]:
    total = db.scalar(select(func.count()).select_from(Semester))
    rows = db.scalars(
        select(Semester)
        .options(selectinload(Semester.set_by_user))
        .order_by(Semester.year.desc(), Semester.semester_number.desc())
        .offset(params.offset)
        .limit(params.size)
    ).all()
    return Page[SemesterOut](items=rows, total=total, page=params.page, size=params.size)


def get_current_semester(db: Session) -> Semester:
    semester = db.scalar(select(Semester).where(Semester.is_current))
    if semester is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No current semester is set")
    return semester


def create_semester(db: Session, body: SemesterCreate, by: User) -> Semester:
    if db.scalar(select(Semester.id).where(
        Semester.year == body.year, Semester.semester_number == body.semester_number,
    )):
        raise _conflict("This semester already exists")

    # Close the old one first: the unique index allows only one current semester.
    _close_current(db)
    semester = Semester(**body.model_dump(), is_current=True, set_by=by.id)
    db.add(semester)
    return _commit_current(db, semester)


def set_current_semester(db: Session, semester_id: int, by: User) -> Semester:
    """Go back to an existing semester, for when the wrong one was set."""
    semester = db.get(Semester, semester_id)
    if semester is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Semester not found")
    if semester.is_current:
        raise _conflict("This is already the current semester")

    _close_current(db)
    semester.is_current = True
    semester.set_by = by.id
    semester.set_at = datetime.now(timezone.utc)
    if semester.end_date > date.today():
        _reopen_sessions(db, semester)
    return _commit_current(db, semester)


def update_semester(db: Session, semester_id: int, body: SemesterUpdate) -> Semester:
    semester = db.get(Semester, semester_id)
    if semester is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Semester not found")
    semester.end_date = body.end_date
    if semester.is_current and semester.end_date > date.today():
        _reopen_sessions(db, semester)  # they closed on the old end date
    db.commit()
    db.refresh(semester)
    return semester
