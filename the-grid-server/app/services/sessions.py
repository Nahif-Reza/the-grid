from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import is_external_trainer, is_manager
from app.models import Notification, Scope, Semester, SessionEnrollment, SessionMaterial, User
from app.models import Session as ClubSession
from app.models.enums import (
    MentionSourceType, NotificationItemType, NotificationKind, NotificationType, ScopeRole, ScopeTargetType,
    SessionEnrollmentStatus, SessionMaterialKind, SessionStatus, SessionType,
)
from app.schemas.common import Page, UserRefOut
from app.schemas.sessions import (
    EnrollmentFilter, SessionCreate, SessionEnrollmentOut, SessionFilter, SessionListItemOut, SessionMaterialCreate,
    SessionMaterialUpdate, SessionOut, SessionUpdate,
)
from app.services.mentions import save_mentions
from app.services.scopes import has_scope


MEMBER_STATUSES = {SessionEnrollmentStatus.CONFIRMED, SessionEnrollmentStatus.APPROVED}


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _forbidden() -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")


# Who may do what

def _is_staff(db: Session, user: User, session_id: int, *scope_roles: ScopeRole) -> bool:
    """The Manager, an Advisor, or someone scoped to this session with one of `scope_roles`."""
    return is_manager(user) or has_scope(db, user.id, ScopeTargetType.SESSION, session_id, *scope_roles)


def _can_view_details(db: Session, user: User, session_id: int) -> bool:
    return is_external_trainer(user) or _is_staff(db, user, session_id, ScopeRole.EXECUTIVE, ScopeRole.TRAINER)


# Sessions

def _get_session(db: Session, session_id: int) -> ClubSession:
    session = db.get(ClubSession, session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    return session


def _trainers(db: Session, session_ids: list[int]) -> dict[int, list[UserRefOut]]:
    """Trainers aren't a column: they are the active TRAINER scopes on each session."""
    trainers = {session_id: [] for session_id in session_ids}
    rows = db.execute(
        select(Scope.target_id, User)
        .join(User, User.id == Scope.user_id)
        .where(
            Scope.role == ScopeRole.TRAINER,
            Scope.target_type == ScopeTargetType.SESSION,
            Scope.target_id.in_(session_ids),
            Scope.removed_at.is_(None),
            or_(Scope.expires_at.is_(None), Scope.expires_at > datetime.now(timezone.utc)),
        )
        .order_by(User.name)
    )
    for session_id, user in rows:
        trainers[session_id].append(UserRefOut.model_validate(user))
    return trainers


def _session_out(db: Session, session: ClubSession) -> SessionOut:
    trainers = _trainers(db, [session.id])[session.id]
    return SessionOut.model_validate(session).model_copy(update={"trainers": trainers})


def _notify_enrolled(db: Session, session: ClubSession, message: str) -> None:
    """The caller commits."""
    student_ids = db.scalars(select(SessionEnrollment.student_id).where(
        SessionEnrollment.session_id == session.id,
        SessionEnrollment.status.in_(MEMBER_STATUSES | {SessionEnrollmentStatus.PENDING}),
    ))
    db.add_all(
        Notification(
            recipient_id=student_id,
            kind=NotificationKind.ITEM_CHANGE,
            item_type=NotificationItemType.SESSION,
            item_id=session.id,
            message=message,
        )
        for student_id in student_ids
    )


def _save_mentions(db: Session, session: ClubSession) -> None:
    save_mentions(
        db, MentionSourceType.SESSION, session.id, session.description, f"You were mentioned in {session.name}",
        NotificationItemType.SESSION, session.id,
    )


def list_sessions(db: Session, filters: SessionFilter) -> Page[SessionListItemOut]:
    semester_id = filters.semester_id or select(Semester.id).where(Semester.is_current).scalar_subquery()
    stmt = select(ClubSession).where(ClubSession.semester_id == semester_id)
    if filters.type:
        stmt = stmt.where(ClubSession.type == filters.type)
    if filters.status:
        stmt = stmt.where(ClubSession.status == filters.status)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(ClubSession.name, ClubSession.id).offset(filters.offset).limit(filters.size)
    ).all()
    trainers = _trainers(db, [s.id for s in rows])
    items = [SessionListItemOut.model_validate(s).model_copy(update={"trainers": trainers[s.id]}) for s in rows]
    return Page[SessionListItemOut](items=items, total=total, page=filters.page, size=filters.size)


def get_session(db: Session, session_id: int) -> SessionOut:
    return _session_out(db, _get_session(db, session_id))


def create_session(db: Session, body: SessionCreate, by: User) -> SessionOut:
    # Lock the semester, so it can't be closed while a session is being added to it.
    semester = db.scalar(select(Semester).where(Semester.is_current).with_for_update())
    if semester is None:
        raise _conflict("Set the current semester first")
    session = ClubSession(**body.model_dump(), semester_id=semester.id, created_by=by.id)
    db.add(session)
    db.flush()  # the mentions need the session's id
    _save_mentions(db, session)
    db.commit()
    db.refresh(session)
    return _session_out(db, session)


def update_session(db: Session, session_id: int, body: SessionUpdate, user: User) -> SessionOut:
    session = _get_session(db, session_id)
    if not _is_staff(db, user, session.id, ScopeRole.EXECUTIVE, ScopeRole.TRAINER):
        raise _forbidden()
    changes = body.model_dump(exclude_unset=True)
    if changes:
        for field, value in changes.items():
            setattr(session, field, value)
        _notify_enrolled(db, session, f"{session.name} was updated")
        _save_mentions(db, session)
        db.commit()
        db.refresh(session)
    return _session_out(db, session)


def close_session(db: Session, session_id: int, by: User) -> SessionOut:
    session = _get_session(db, session_id)
    if session.status == SessionStatus.CLOSED:
        raise _conflict("This session is already closed")
    session.status = SessionStatus.CLOSED
    session.closed_at = datetime.now(timezone.utc)
    session.closed_by = by.id  # marks a force-end, so going back to this semester won't reopen it
    _notify_enrolled(db, session, f"{session.name} was closed")
    db.commit()
    db.refresh(session)
    return _session_out(db, session)


# Enrollments

def enroll(db: Session, session_id: int, student: User) -> SessionEnrollment:
    session = _get_session(db, session_id)
    if session.status == SessionStatus.CLOSED:
        raise _conflict("This session is closed")
    is_beginner = session.type == SessionType.BEGINNER
    enrollment = SessionEnrollment(
        session_id=session.id,
        student_id=student.id,
        status=SessionEnrollmentStatus.CONFIRMED if is_beginner else SessionEnrollmentStatus.PENDING,
    )
    db.add(enrollment)
    try:
        db.commit()
    except IntegrityError:  # one enrollment per Student and session
        db.rollback()
        raise _conflict("You are already enrolled in this session")
    db.refresh(enrollment)
    return enrollment


def list_enrollments(
    db: Session, session_id: int, filters: EnrollmentFilter, user: User,
) -> Page[SessionEnrollmentOut]:
    session = _get_session(db, session_id)
    if not _can_view_details(db, user, session.id):
        raise _forbidden()
    stmt = select(SessionEnrollment).where(SessionEnrollment.session_id == session.id)
    if filters.status:
        stmt = stmt.where(SessionEnrollment.status == filters.status)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(
            selectinload(SessionEnrollment.student).selectinload(User.student_profile),
            selectinload(SessionEnrollment.decided_by_user),
            selectinload(SessionEnrollment.session),
        )
        .order_by(SessionEnrollment.enrolled_at, SessionEnrollment.id)
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[SessionEnrollmentOut](items=rows, total=total, page=filters.page, size=filters.size)


def list_my_enrollments(db: Session, student: User) -> list[SessionEnrollment]:
    return db.scalars(
        select(SessionEnrollment)
        .where(SessionEnrollment.student_id == student.id)
        .options(selectinload(SessionEnrollment.decided_by_user), selectinload(SessionEnrollment.session))
        .order_by(SessionEnrollment.enrolled_at.desc(), SessionEnrollment.id.desc())
    ).all()


def decide_enrollment(db: Session, enrollment_id: int, approve: bool, user: User) -> SessionEnrollment:
    # Lock it, so a ban that pauses it at the same moment isn't overwritten.
    enrollment = db.get(SessionEnrollment, enrollment_id, with_for_update=True)
    if enrollment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enrollment not found")
    if not _is_staff(db, user, enrollment.session_id, ScopeRole.EXECUTIVE):
        raise _forbidden()
    if enrollment.status == SessionEnrollmentStatus.CONFIRMED:
        raise _conflict("Beginner enrollments don't need a decision")
    if enrollment.status == SessionEnrollmentStatus.PAUSED:
        raise _conflict("This Student is banned")
    # A decision can be changed later: a rejected Student can't enroll again to fix a mistake.
    new_status = SessionEnrollmentStatus.APPROVED if approve else SessionEnrollmentStatus.REJECTED
    if enrollment.status == new_status:
        raise _conflict(f"This enrollment is already {new_status.value.lower()}")

    enrollment.status = new_status
    enrollment.decided_by = user.id
    enrollment.decided_at = datetime.now(timezone.utc)
    db.add(Notification(
        recipient_id=enrollment.student_id,
        kind=NotificationKind.PERSONAL,
        type=NotificationType.ENROLLMENT_APPROVED if approve else NotificationType.ENROLLMENT_REJECTED,
        item_type=NotificationItemType.SESSION,
        item_id=enrollment.session_id,
        message=f"Your enrollment in {enrollment.session.name} was {new_status.value.lower()}",
    ))
    db.commit()
    db.refresh(enrollment)
    return enrollment


# Materials

def list_materials(db: Session, session_id: int, user: User) -> list[SessionMaterial]:
    session = _get_session(db, session_id)
    is_member = db.scalar(select(SessionEnrollment.id).where(
        SessionEnrollment.session_id == session.id,
        SessionEnrollment.student_id == user.id,
        SessionEnrollment.status.in_(MEMBER_STATUSES),
    ))
    if not is_member and not _can_view_details(db, user, session.id):
        raise _forbidden()
    return db.scalars(
        select(SessionMaterial)
        .where(SessionMaterial.session_id == session.id)
        .options(selectinload(SessionMaterial.created_by_user))
        .order_by(SessionMaterial.created_at.desc(), SessionMaterial.id.desc())
    ).all()


def _save_material_mentions(db: Session, material: SessionMaterial) -> None:
    save_mentions(
        db, MentionSourceType.SESSION_MATERIAL, material.id, material.description,
        f"You were mentioned in {material.title}", NotificationItemType.SESSION, material.session_id,
    )


def create_material(db: Session, session_id: int, body: SessionMaterialCreate, user: User) -> SessionMaterial:
    session = _get_session(db, session_id)
    if not _is_staff(db, user, session.id, ScopeRole.EXECUTIVE, ScopeRole.TRAINER):
        raise _forbidden()
    material = SessionMaterial(**body.model_dump(), session_id=session.id, created_by=user.id)
    db.add(material)
    db.flush()
    _save_material_mentions(db, material)
    db.commit()
    db.refresh(material)
    return material


def _get_editable_material(db: Session, material_id: int, user: User) -> SessionMaterial:
    material = db.get(SessionMaterial, material_id)
    if material is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Material not found")
    # An uploader who is no longer scoped to the session loses access to it.
    is_uploader = material.created_by == user.id and _is_staff(
        db, user, material.session_id, ScopeRole.EXECUTIVE, ScopeRole.TRAINER,
    )
    if not is_uploader and not is_manager(user):
        raise _forbidden()
    return material


def update_material(db: Session, material_id: int, body: SessionMaterialUpdate, user: User) -> SessionMaterial:
    material = _get_editable_material(db, material_id, user)
    changes = body.model_dump(exclude_unset=True)
    # The schema can't see the kind, so its URL rule is checked again here.
    if (
        material.kind == SessionMaterialKind.PROBLEM_LINK
        and "content" in changes
        and not changes["content"].startswith(("http://", "https://"))
    ):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "A problem link must start with http:// or https://",
        )
    for field, value in changes.items():
        setattr(material, field, value)
    _save_material_mentions(db, material)
    db.commit()
    db.refresh(material)
    return material


def delete_material(db: Session, material_id: int, user: User) -> None:
    db.delete(_get_editable_material(db, material_id, user))
    db.commit()
