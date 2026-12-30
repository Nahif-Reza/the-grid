from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import add_log
from app.core.dependencies import is_manager
from app.models import Seminar, User
from app.models.enums import AuditAction, MentionSourceType, NotificationItemType, RegistrationFormItemType, ScopeRole, ScopeTargetType
from app.schemas.common import Page
from app.schemas.registrations import RegistrationOut
from app.schemas.seminars import SeminarCreate, SeminarFilter, SeminarListItemOut, SeminarOut, SeminarUpdate
from app.services.mentions import save_mentions
from app.services.registration_helpers import (
    add_form, count_registrations, find_registration, notify_registered, publish_form,
)
from app.services.scopes import has_scope


_ITEM = RegistrationFormItemType.SEMINAR


def get_seminar_row(db: Session, seminar_id: int) -> Seminar:
    seminar = db.get(Seminar, seminar_id)
    if seminar is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Seminar not found")
    return seminar


def _get_managed(db: Session, seminar_id: int, user: User) -> Seminar:
    seminar = get_seminar_row(db, seminar_id)
    if not is_manager(user) and not has_scope(
        db, user.id, ScopeTargetType.SEMINAR, seminar.id, ScopeRole.EXECUTIVE,
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")
    return seminar


def _out(db: Session, seminar: Seminar, user: User | None) -> SeminarOut:
    mine = find_registration(db, _ITEM, seminar.id, user.id) if user else None
    return SeminarOut.model_validate(seminar).model_copy(update={
        "registration_count": count_registrations(db, _ITEM, seminar.id),
        "my_registration": RegistrationOut.model_validate(mine) if mine else None,
    })


def list_seminars(db: Session, filters: SeminarFilter) -> Page[SeminarListItemOut]:
    stmt = select(Seminar)
    if filters.upcoming is not None:
        now = datetime.now(timezone.utc)
        stmt = stmt.where(Seminar.start_time > now if filters.upcoming else Seminar.start_time <= now)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = (Seminar.start_time, Seminar.id)
    rows = db.scalars(
        stmt.order_by(*(order if filters.upcoming else (column.desc() for column in order)))
        .offset(filters.offset).limit(filters.size)
    ).all()
    return Page[SeminarListItemOut](items=rows, total=total, page=filters.page, size=filters.size)


def get_seminar(db: Session, seminar_id: int, user: User | None) -> SeminarOut:
    return _out(db, get_seminar_row(db, seminar_id), user)


def _save_mentions(db: Session, seminar: Seminar) -> None:
    save_mentions(
        db, MentionSourceType.SEMINAR, seminar.id, seminar.description, f"You were mentioned in {seminar.title}",
        NotificationItemType.SEMINAR, seminar.id,
    )


def create_seminar(db: Session, body: SeminarCreate, by: User) -> SeminarOut:
    seminar = Seminar(**body.model_dump(exclude={"registration_form"}), created_by=by.id)
    db.add(seminar)
    db.flush()  # the form needs the seminar's id
    add_form(db, _ITEM, seminar.id, body.registration_form)
    _save_mentions(db, seminar)
    db.commit()
    db.refresh(seminar)
    return _out(db, seminar, by)


def update_seminar(db: Session, seminar_id: int, body: SeminarUpdate, user: User) -> SeminarOut:
    seminar = _get_managed(db, seminar_id, user)
    changes = body.model_dump(exclude_unset=True)
    if changes:
        for field, value in changes.items():
            setattr(seminar, field, value)
        notify_registered(db, _ITEM, seminar.id, f"{seminar.title} was updated")
        _save_mentions(db, seminar)
        db.commit()
        db.refresh(seminar)
    return _out(db, seminar, user)


def publish_seminar(db: Session, seminar_id: int, user: User) -> SeminarOut:
    seminar = _get_managed(db, seminar_id, user)
    # Seminars have no is_published column: only the form is published.
    if not publish_form(db, _ITEM, seminar.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "This seminar is already published")
    add_log(db, AuditAction.UPDATE, seminar, {"is_published": {"old": False, "new": True}})
    db.commit()
    return _out(db, seminar, user)
