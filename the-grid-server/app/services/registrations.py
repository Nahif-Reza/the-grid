from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.audit import add_log
from app.core.dependencies import is_manager
from app.models import (
    Contest, FormField, Notification, Payment, Registration, RegistrationAnswer, RegistrationForm, Seminar,
    SessionEnrollment, StudentProfile, User,
)
from app.models.enums import (
    AuditAction, ContestCategory, ContestFeeType, ContestJudge, FormFieldType, NotificationItemType, NotificationKind,
    NotificationType, RegistrationFormItemType, RegistrationPaymentStatus, RegistrationStatus, ScopeRole,
    ScopeTargetType,
)
from app.schemas.common import Page
from app.schemas.registrations import (
    MyRegistrationFilter, RegistrationAdminOut, RegistrationAnswerCreate, RegistrationCreate, RegistrationFilter,
    RegistrationFormCreate, RegistrationOut,
)
from app.services.contests import get_visible_contest
from app.services.registration_helpers import build_fields, find_registration
from app.services.scopes import has_scope
from app.services.seminars import get_seminar_row
from app.services.sessions import MEMBER_STATUSES


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _forbidden() -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")


def _get_item(db: Session, item_type: RegistrationFormItemType, item_id: int, user: User | None) -> Contest | Seminar:
    if item_type == RegistrationFormItemType.SEMINAR:
        return get_seminar_row(db, item_id)
    contest = get_visible_contest(db, item_id, user)
    if contest.category == ContestCategory.EXTERNAL:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "External contests have no registration")
    return contest


def can_manage_item(db: Session, user: User, item_type: RegistrationFormItemType, item_id: int) -> bool:
    return is_manager(user) or has_scope(
        db, user.id, ScopeTargetType[item_type.value], item_id, ScopeRole.EXECUTIVE,
    )


# Forms

def _get_form(
    db: Session, item_type: RegistrationFormItemType, item_id: int, lock: bool = False,
) -> RegistrationForm:
    stmt = select(RegistrationForm).where(
        RegistrationForm.item_type == item_type, RegistrationForm.item_id == item_id,
    )
    return db.scalars(stmt.with_for_update() if lock else stmt).one()  # every item is created with a form


def get_form(db: Session, item_type: RegistrationFormItemType, item_id: int, user: User | None) -> RegistrationForm:
    _get_item(db, item_type, item_id, user)
    return _get_form(db, item_type, item_id)


def replace_form(
    db: Session, item_type: RegistrationFormItemType, item_id: int, body: RegistrationFormCreate, user: User,
) -> RegistrationForm:
    item = _get_item(db, item_type, item_id, user)
    trains_its_session = (
        isinstance(item, Contest)
        and item.session_id is not None
        and has_scope(db, user.id, ScopeTargetType.SESSION, item.session_id, ScopeRole.TRAINER)
    )
    if not trains_its_session and not can_manage_item(db, user, item_type, item_id):
        raise _forbidden()

    # Lock the form, so it can't be published while its fields are being replaced.
    form = _get_form(db, item_type, item_id, lock=True)
    if form.is_published:
        raise _conflict("The form can't be edited after publishing")
    # Nobody can register before publishing, so these fields have no answers.
    db.execute(delete(FormField).where(FormField.form_id == form.id))
    form_fields = build_fields(body)
    for field in form_fields:
        field.form_id = form.id
    db.add_all(form_fields)
    add_log(db, AuditAction.UPDATE, form, {"fields": body.model_dump()["fields"]})
    db.commit()
    db.refresh(form)
    return form


# Registering

def _check_open(db: Session, item: Contest | Seminar, student: User) -> None:
    """Raise unless this Student may register for this item now."""
    now = datetime.now(timezone.utc)
    if isinstance(item, Seminar):
        if item.start_time <= now:
            raise _conflict("Registration is closed: the seminar has started")
        return

    if item.registration_deadline <= now:
        raise _conflict("The registration deadline has passed")
    if item.session_id is not None and not db.scalar(select(SessionEnrollment.id).where(
        SessionEnrollment.session_id == item.session_id,
        SessionEnrollment.student_id == student.id,
        SessionEnrollment.status.in_(MEMBER_STATUSES),
    )):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only this session's Students can register")
    profile = student.student_profile
    handle = profile.codeforces_handle if item.judge == ContestJudge.CODEFORCES else profile.vjudge_handle
    if not handle:
        raise _conflict(f"Add your {item.judge.value.capitalize()} handle to your profile first")


def _check_answers(fields: list[FormField], answers: list[RegistrationAnswerCreate]) -> dict[int, str]:
    """Check the answers against the form. Returns the ones that aren't blank, by field id."""
    values = {a.field_id: a.value for a in answers if a.value}
    errors = []
    if {a.field_id for a in answers} - {f.id for f in fields}:
        errors.append("An answer belongs to a field that isn't in this form")
    for field in fields:
        value = values.get(field.id)
        if value is None:
            if field.is_required:
                errors.append(f"{field.label}: required")
        elif field.field_type == FormFieldType.SELECTION and value not in field.options:
            errors.append(f"{field.label}: not one of the options")
        elif field.field_type == FormFieldType.CHECKBOX:
            if value not in ("true", "false"):
                errors.append(f'{field.label}: must be "true" or "false"')
            elif field.is_required and value == "false":  # such as "I agree to the rules"
                errors.append(f"{field.label}: must be ticked")
    if errors:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "; ".join(errors))
    return values


def register(
    db: Session, item_type: RegistrationFormItemType, item_id: int, body: RegistrationCreate, student: User,
) -> Registration:
    item = _get_item(db, item_type, item_id, student)
    form = _get_form(db, item_type, item_id)
    if not form.is_published:
        raise _conflict("Registration isn't open yet")
    _check_open(db, item, student)
    values = _check_answers(form.fields, body.answers)

    registration = find_registration(db, item_type, item_id, student.id)
    if registration:
        db.refresh(registration, with_for_update=True)
        if registration.status != RegistrationStatus.CANCELLED:
            raise _conflict("You are already registered")
        # One row per Student and item, so registering again reuses the cancelled row.
        db.execute(delete(RegistrationAnswer).where(RegistrationAnswer.registration_id == registration.id))
    else:
        registration = Registration(item_type=item_type, item_id=item_id, student_id=student.id)
        db.add(registration)

    is_paid = isinstance(item, Contest) and item.fee_type == ContestFeeType.PAID
    registration.status = RegistrationStatus.REGISTERED
    registration.payment_status = RegistrationPaymentStatus.UNPAID if is_paid else None
    registration.registered_at = datetime.now(timezone.utc)
    registration.cancelled_at = None
    try:
        db.flush()  # the answers need the registration's id
    except IntegrityError:  # the same Student registered at the same moment
        db.rollback()
        raise _conflict("You are already registered")
    db.add_all(
        RegistrationAnswer(registration_id=registration.id, field_id=field_id, value=value)
        for field_id, value in values.items()
    )
    if not is_paid:
        db.add(Notification(
            recipient_id=student.id,
            kind=NotificationKind.PERSONAL,
            type=NotificationType.REGISTRATION_CONFIRMED,
            item_type=NotificationItemType[item_type.value],
            item_id=item_id,
            message=f"You are registered for {item.title}",
        ))
    db.commit()
    db.refresh(registration)
    return registration


def cancel(db: Session, registration_id: int, user: User) -> Registration:
    # Lock it, so a payment can't arrive while it is being cancelled.
    registration = db.get(Registration, registration_id, with_for_update=True)
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Registration not found")
    if registration.student_id != user.id:
        raise _forbidden()
    if registration.status != RegistrationStatus.REGISTERED:
        raise _conflict(f"This registration is {registration.status.value.lower()}")
    if registration.payment_status == RegistrationPaymentStatus.PAID:
        raise _conflict("A paid registration can't be cancelled")
    model = Contest if registration.item_type == RegistrationFormItemType.CONTEST else Seminar
    if db.get(model, registration.item_id).start_time <= datetime.now(timezone.utc):
        raise _conflict("It has already started")

    registration.status = RegistrationStatus.CANCELLED
    registration.cancelled_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(registration)
    return registration


# Lists

def list_registrations(
    db: Session, item_type: RegistrationFormItemType, item_id: int, filters: RegistrationFilter, user: User,
) -> Page[RegistrationAdminOut]:
    _get_item(db, item_type, item_id, user)
    if not can_manage_item(db, user, item_type, item_id):
        raise _forbidden()
    stmt = (
        select(Registration)
        .join(StudentProfile, StudentProfile.user_id == Registration.student_id)
        .where(Registration.item_type == item_type, Registration.item_id == item_id)
    )
    if filters.student_id:
        stmt = stmt.where(StudentProfile.student_id.startswith(filters.student_id, autoescape=True))
    if filters.status:
        stmt = stmt.where(Registration.status == filters.status)
    if filters.payment_status:
        stmt = stmt.where(Registration.payment_status == filters.payment_status)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(
            selectinload(Registration.student).selectinload(User.student_profile),
            selectinload(Registration.answers).selectinload(RegistrationAnswer.field),
            selectinload(Registration.payments).options(
                selectinload(Payment.marked_by_user), selectinload(Payment.undone_by_user),
            ),
        )
        .order_by(Registration.registered_at, Registration.id)
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[RegistrationAdminOut](items=rows, total=total, page=filters.page, size=filters.size)


def list_my_registrations(db: Session, filters: MyRegistrationFilter, student: User) -> Page[RegistrationOut]:
    stmt = select(Registration).where(Registration.student_id == student.id)
    if filters.item_type:
        stmt = stmt.where(Registration.item_type == filters.item_type)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(Registration.registered_at.desc(), Registration.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[RegistrationOut](items=rows, total=total, page=filters.page, size=filters.size)
