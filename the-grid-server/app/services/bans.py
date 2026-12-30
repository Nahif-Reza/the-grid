from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import active_roles, is_manager
from app.models import Ban, Contest, Notification, Registration, Seminar, SessionEnrollment, User
from app.models.enums import (
    BanStatus, MentionSourceType, NotificationKind, NotificationType, RegistrationFormItemType, RegistrationStatus, Role,
    SessionEnrollmentStatus, SessionType,
)
from app.schemas.common import Page
from app.schemas.hall_of_shame import BanCreate, BanFilter, BanOut
from app.services.mentions import save_mentions
from app.services.users import get_user


_WITH_USERS = (selectinload(Ban.student), selectinload(Ban.created_by_user), selectinload(Ban.lifted_by_user))


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


# Helpers. The caller commits.

def _notify(db: Session, student_id: int, type_: NotificationType, message: str) -> None:
    db.add(Notification(recipient_id=student_id, kind=NotificationKind.PERSONAL, type=type_, message=message))


def _pause_participation(db: Session, student_id: int) -> None:
    now = datetime.now(timezone.utc)
    # Registrations for past events are history, so they stay as they are.
    db.execute(
        update(Registration)
        .where(
            Registration.student_id == student_id,
            Registration.status == RegistrationStatus.REGISTERED,
            or_(
                and_(
                    Registration.item_type == RegistrationFormItemType.CONTEST,
                    Registration.item_id.in_(select(Contest.id).where(Contest.end_time > now)),
                ),
                and_(
                    Registration.item_type == RegistrationFormItemType.SEMINAR,
                    Registration.item_id.in_(select(Seminar.id).where(Seminar.start_time > now)),
                ),
            ),
        )
        .values(status=RegistrationStatus.PAUSED)
    )
    # REJECTED isn't paused: _resume_participation relies on that.
    db.execute(
        update(SessionEnrollment)
        .where(
            SessionEnrollment.student_id == student_id,
            SessionEnrollment.status != SessionEnrollmentStatus.REJECTED,
        )
        .values(status=SessionEnrollmentStatus.PAUSED)
    )


def _resume_participation(db: Session, student_id: int) -> None:
    db.execute(
        update(Registration)
        .where(Registration.student_id == student_id, Registration.status == RegistrationStatus.PAUSED)
        .values(status=RegistrationStatus.REGISTERED)
    )
    enrollments = db.scalars(
        select(SessionEnrollment)
        .where(
            SessionEnrollment.student_id == student_id,
            SessionEnrollment.status == SessionEnrollmentStatus.PAUSED,
        )
        .options(selectinload(SessionEnrollment.session))
    )
    for enrollment in enrollments:
        # The status before the pause isn't stored, but it follows from the other columns.
        if enrollment.decided_at is not None:
            enrollment.status = SessionEnrollmentStatus.APPROVED
        elif enrollment.session.type == SessionType.BEGINNER:
            enrollment.status = SessionEnrollmentStatus.CONFIRMED
        else:
            enrollment.status = SessionEnrollmentStatus.PENDING


def _end_expired_ban(db: Session, student_id: int) -> None:
    ban = db.scalar(
        select(Ban)
        .where(Ban.student_id == student_id, Ban.status == BanStatus.ACTIVE, Ban.end_date < date.today())
        .with_for_update()
    )
    if ban:
        ban.status = BanStatus.ENDED
        _resume_participation(db, student_id)
        _notify(db, student_id, NotificationType.UNBAN, "Your ban is over")
        db.flush()  # before the new ban is inserted: the unique index allows one ACTIVE ban


def end_expired_bans(db: Session) -> None:
    """Job."""
    student_ids = db.scalars(select(Ban.student_id).where(
        Ban.status == BanStatus.ACTIVE, Ban.end_date < date.today(),
    )).all()
    for student_id in student_ids:
        _end_expired_ban(db, student_id)
        db.commit()


# Endpoints

def list_public_bans(db: Session) -> list[Ban]:
    return db.scalars(
        select(Ban)
        .where(Ban.status == BanStatus.ACTIVE, Ban.end_date >= date.today())
        .options(selectinload(Ban.student))
        .order_by(Ban.start_date.desc(), Ban.id.desc())
    ).all()


def list_bans(db: Session, filters: BanFilter) -> Page[BanOut]:
    stmt = select(Ban)
    if filters.status:
        stmt = stmt.where(Ban.status == filters.status)
    if filters.student_id:
        stmt = stmt.where(Ban.student_id == filters.student_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(*_WITH_USERS)
        .order_by(Ban.start_date.desc(), Ban.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[BanOut](items=rows, total=total, page=filters.page, size=filters.size)


def list_my_bans(db: Session, student: User) -> list[Ban]:
    return db.scalars(
        select(Ban)
        .where(Ban.student_id == student.id)
        .options(*_WITH_USERS)
        .order_by(Ban.start_date.desc(), Ban.id.desc())
    ).all()


def get_ban(db: Session, ban_id: int, user: User) -> Ban:
    ban = db.get(Ban, ban_id)
    if ban is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ban not found")
    if ban.student_id != user.id and not is_manager(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")
    return ban


def create_ban(db: Session, body: BanCreate, by: User) -> Ban:
    student = get_user(db, body.student_id)
    if Role.STUDENT not in active_roles(student):
        raise _conflict("Only Students can be banned")
    _end_expired_ban(db, student.id)

    ban = Ban(**body.model_dump(), status=BanStatus.ACTIVE, created_by=by.id)
    db.add(ban)
    try:
        db.flush()
    except IntegrityError:  # the one-active-ban index
        db.rollback()
        raise _conflict("This Student is already banned")
    _pause_participation(db, student.id)
    _notify(db, student.id, NotificationType.BAN, f"You are banned until {ban.end_date:%d %B %Y}")
    # Ban details are private, so the message doesn't say whose ban it is.
    save_mentions(db, MentionSourceType.BAN, ban.id, ban.reason, "You were mentioned in a ban report")
    db.commit()
    db.refresh(ban)
    return ban


def lift_ban(db: Session, ban_id: int, by: User) -> Ban:
    ban = db.get(Ban, ban_id, with_for_update=True)
    if ban is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ban not found")
    if ban.status != BanStatus.ACTIVE:
        raise _conflict("This ban is already over")
    ban.status = BanStatus.LIFTED_EARLY
    ban.lifted_by = by.id
    ban.lifted_at = datetime.now(timezone.utc)
    _resume_participation(db, ban.student_id)
    _notify(db, ban.student_id, NotificationType.UNBAN, "Your ban was lifted")
    db.commit()
    db.refresh(ban)
    return ban
