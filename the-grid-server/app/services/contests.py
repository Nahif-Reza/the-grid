from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ValidationError
from sqlalchemy import ColumnElement, and_, func, not_, or_, select, true
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import is_external_trainer, is_manager
from app.models import Contest, ContestStanding, Registration, SessionEnrollment, User
from app.models import Session as ClubSession
from app.models.enums import (
    ContestCategory, ContestFeeType, ContestJudge, InternalContestType, MentionSourceType,
    NotificationItemType, RegistrationFormItemType, RegistrationPaymentStatus, ScopeRole, ScopeTargetType,
)
from app.schemas.common import Page
from app.schemas.contests import (
    ContestAdminOut, ContestCreate, ContestFilter, ContestListItemOut, ContestOut, ContestStandingOut,
    ExternalContestUpdate, InternalContestCreate, InternalContestUpdate,
)
from app.schemas.registrations import RegistrationOut
from app.services.mentions import save_mentions
from app.services.registration_helpers import (
    add_form, count_registrations, find_registration, notify_registered, publish_form,
)
from app.services.scopes import has_scope, scoped_ids
from app.services.sessions import MEMBER_STATUSES


_ITEM = RegistrationFormItemType.CONTEST


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _forbidden() -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")


# Who may see and do what

def _visible_to(user: User | None) -> ColumnElement[bool]:
    """The contests this user (None for a Visitor) may see, as a WHERE condition."""
    if user and is_manager(user):
        return true()
    public = or_(
        Contest.category == ContestCategory.EXTERNAL,
        and_(Contest.is_published, Contest.session_id.is_(None)),
    )
    if user is None:
        return public
    if is_external_trainer(user):
        in_my_sessions = Contest.session_id.is_not(None)
    else:
        in_my_sessions = or_(
            Contest.session_id.in_(select(SessionEnrollment.session_id).where(
                SessionEnrollment.student_id == user.id, SessionEnrollment.status.in_(MEMBER_STATUSES),
            )),
            Contest.session_id.in_(scoped_ids(user.id, ScopeTargetType.SESSION, *ScopeRole)),
        )
    return or_(
        public,
        and_(Contest.is_published, in_my_sessions),
        # Staff also see drafts.
        Contest.id.in_(scoped_ids(user.id, ScopeTargetType.CONTEST, ScopeRole.EXECUTIVE)),
        Contest.session_id.in_(scoped_ids(user.id, ScopeTargetType.SESSION, ScopeRole.TRAINER)),
    )


def _can_manage(db: Session, user: User, contest: Contest) -> bool:
    return is_manager(user) or has_scope(db, user.id, ScopeTargetType.CONTEST, contest.id, ScopeRole.EXECUTIVE)


def _trains(db: Session, user: User, session_id: int | None) -> bool:
    return session_id is not None and has_scope(
        db, user.id, ScopeTargetType.SESSION, session_id, ScopeRole.TRAINER,
    )


def get_visible_contest(db: Session, contest_id: int, user: User | None) -> Contest:
    # 404 and not 403, so a draft's existence isn't revealed.
    contest = db.scalar(select(Contest).where(Contest.id == contest_id, _visible_to(user)))
    if contest is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contest not found")
    return contest


def _get_managed(db: Session, contest_id: int, user: User) -> Contest:
    contest = get_visible_contest(db, contest_id, user)
    if not _can_manage(db, user, contest):
        raise _forbidden()
    return contest


# Reading

def _out(db: Session, contest: Contest, user: User | None, schema: type[ContestOut]) -> ContestOut:
    mine = find_registration(db, _ITEM, contest.id, user.id) if user else None
    return schema.model_validate(contest).model_copy(update={
        "registration_count": count_registrations(db, _ITEM, contest.id),
        "my_registration": RegistrationOut.model_validate(mine) if mine else None,
    })


def list_contests(db: Session, filters: ContestFilter, user: User | None) -> Page[ContestListItemOut]:
    # A contest moved to the History page leaves the list.
    stmt = select(Contest).where(_visible_to(user), ~Contest.history_entry.has())
    if filters.category:
        stmt = stmt.where(Contest.category == filters.category)
    if filters.internal_type:
        stmt = stmt.where(Contest.internal_type == filters.internal_type)
    if filters.upcoming is not None:
        # Each contest has only one of the two dates. coalesce turns the missing one into False.
        not_over = or_(
            func.coalesce(Contest.end_time > datetime.now(timezone.utc), False),
            func.coalesce(Contest.contest_date >= date.today(), False),
        )
        stmt = stmt.where(not_over if filters.upcoming else not_(not_over))

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = (func.coalesce(func.date(Contest.start_time), Contest.contest_date), Contest.start_time, Contest.id)
    rows = db.scalars(
        stmt.order_by(*(order if filters.upcoming else (column.desc() for column in order)))
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[ContestListItemOut](items=rows, total=total, page=filters.page, size=filters.size)


def get_contest(db: Session, contest_id: int, user: User | None) -> ContestOut:
    contest = get_visible_contest(db, contest_id, user)
    is_staff = user is not None and (_can_manage(db, user, contest) or _trains(db, user, contest.session_id))
    # Only ContestAdminOut has the password.
    return _out(db, contest, user, ContestAdminOut if is_staff else ContestOut)


def list_standings(db: Session, contest_id: int, user: User | None) -> list[ContestStandingOut]:
    contest = get_visible_contest(db, contest_id, user)
    stmt = select(ContestStanding).where(ContestStanding.contest_id == contest.id)
    if contest.fee_type == ContestFeeType.PAID:
        stmt = stmt.where(ContestStanding.student_id.in_(select(Registration.student_id).where(
            Registration.item_type == _ITEM,
            Registration.item_id == contest.id,
            Registration.payment_status == RegistrationPaymentStatus.PAID,
        )))
    rows = db.scalars(
        stmt.options(selectinload(ContestStanding.student).selectinload(User.student_profile))
        .order_by(ContestStanding.rank, ContestStanding.id)
    )
    handle = "codeforces_handle" if contest.judge == ContestJudge.CODEFORCES else "vjudge_handle"
    return [
        ContestStandingOut.model_validate(row).model_copy(
            update={"handle": getattr(row.student.student_profile, handle, None)}
        )
        for row in rows
    ]


# Writing

def _save_mentions(db: Session, contest: Contest) -> None:
    if contest.is_published is False:  # a draft is hidden, so publishing it does this
        return
    save_mentions(
        db, MentionSourceType.CONTEST, contest.id, contest.description, f"You were mentioned in {contest.title}",
        NotificationItemType.CONTEST, contest.id,
    )


def create_contest(db: Session, body: ContestCreate, by: User) -> ContestOut:
    is_internal = isinstance(body, InternalContestCreate)
    is_own_session = (
        is_internal
        and body.internal_type == InternalContestType.SESSION_SPECIFIC
        and _trains(db, by, body.session_id)
    )
    if not is_manager(by) and not is_own_session:
        raise _forbidden()
    if is_internal and body.session_id is not None and db.get(ClubSession, body.session_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")

    contest = Contest(**body.model_dump(exclude={"registration_form"}) | {
        "category": ContestCategory(body.category),
        "is_published": False if is_internal else None,  # external contests have no draft state
        "created_by": by.id,
    })
    db.add(contest)
    db.flush()  # the form and the mentions need the contest's id
    if is_internal:
        add_form(db, _ITEM, contest.id, body.registration_form)
    _save_mentions(db, contest)
    db.commit()
    db.refresh(contest)
    return _out(db, contest, by, ContestAdminOut)


def _validate(schema: type[BaseModel], data: dict) -> BaseModel:
    """Validate inside the service, with the same 422 response FastAPI gives for a bad body."""
    try:
        return schema.model_validate(data)
    except ValidationError as e:
        raise RequestValidationError([
            {**error, "loc": ("body", *error["loc"])} for error in e.errors(include_url=False)
        ])


def update_contest(
    db: Session, contest_id: int, body: InternalContestUpdate | ExternalContestUpdate, user: User,
) -> ContestOut:
    contest = _get_managed(db, contest_id, user)
    is_internal = contest.category == ContestCategory.INTERNAL
    # FastAPI can't know the category, so check the fields against the right schema here.
    schema = InternalContestUpdate if is_internal else ExternalContestUpdate
    changes = _validate(schema, body.model_dump(exclude_unset=True)).model_dump(exclude_unset=True)
    if changes:
        if is_internal:
            # The new values must still fit with the stored ones, such as end_time after start_time.
            current = {
                field: getattr(contest, field)
                for field in InternalContestCreate.model_fields.keys() - {"category", "registration_form"}
            }
            _validate(InternalContestCreate, current | changes | {"category": "INTERNAL", "registration_form": {}})
        for field, value in changes.items():
            setattr(contest, field, value)
        notify_registered(db, _ITEM, contest.id, f"{contest.title} was updated")
        _save_mentions(db, contest)
        db.commit()
        db.refresh(contest)
    return _out(db, contest, user, ContestAdminOut)


def publish_contest(db: Session, contest_id: int, user: User) -> ContestOut:
    contest = _get_managed(db, contest_id, user)
    if contest.category == ContestCategory.EXTERNAL:
        raise _conflict("External contests are always public")
    if contest.is_published:
        raise _conflict("This contest is already published")
    contest.is_published = True
    publish_form(db, _ITEM, contest.id)
    _save_mentions(db, contest)
    db.commit()
    db.refresh(contest)
    return _out(db, contest, user, ContestAdminOut)


def extend_payment_deadline(db: Session, contest_id: int, deadline: datetime, user: User) -> ContestOut:
    contest = _get_managed(db, contest_id, user)
    if contest.payment_deadline is None:
        raise _conflict("This contest has no offline payment deadline")
    if deadline <= contest.payment_deadline:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "The new deadline must be later than the current one",
        )
    contest.payment_deadline = deadline
    notify_registered(db, _ITEM, contest.id, f"The payment deadline of {contest.title} was extended")
    db.commit()
    db.refresh(contest)
    return _out(db, contest, user, ContestAdminOut)
