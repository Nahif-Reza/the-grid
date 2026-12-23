from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.core.dependencies import active_roles
from app.models import AdvisorProfile, AnnouncementPermission, Scope, User, UserRole
from app.models.enums import Role, ScopeRole
from app.schemas.common import Page
from app.schemas.roles import AdvisorCreate, UserRoleFilter, UserRoleOut
from app.services.users import get_user

# Removing these roles also ends the scopes that came with them.
_SCOPE_ROLE = {Role.EXECUTIVE: ScopeRole.EXECUTIVE, Role.TRAINER: ScopeRole.TRAINER}
# Only an Advisor may remove these; the Manager may remove Trainers.
_ADVISOR_ONLY_REMOVAL = {Role.MANAGER, Role.EXECUTIVE, Role.ADVISOR}


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _active_role(db: Session, user_id: int, role: Role) -> UserRole | None:
    return db.scalar(select(UserRole).where(
        UserRole.user_id == user_id, UserRole.role == role, UserRole.removed_at.is_(None),
    ))


def _grant(db: Session, user: User, role: Role, by: User | None) -> UserRole:
    if _active_role(db, user.id, role):
        raise _conflict(f"{user.name} already has the {role.value.lower()} role")
    row = UserRole(user_id=user.id, role=role, assigned_by=by.id if by else None)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:  # someone else changed the same roles at the same moment
        db.rollback()
        raise _conflict("The roles were just changed by someone else. Reload and try again.")
    db.refresh(row)
    return row


def _require_student(db: Session, user: User, role_name: str) -> None:
    if not _active_role(db, user.id, Role.STUDENT):
        raise _conflict(f"Only a Student can be {role_name}")


def list_user_roles(db: Session, filters: UserRoleFilter) -> Page[UserRoleOut]:
    stmt = select(UserRole)
    if filters.role:
        stmt = stmt.where(UserRole.role == filters.role)
    if filters.user_id:
        stmt = stmt.where(UserRole.user_id == filters.user_id)
    if filters.active_only:
        stmt = stmt.where(UserRole.removed_at.is_(None))

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(selectinload(UserRole.user), selectinload(UserRole.assigned_by_user))
        .order_by(UserRole.assigned_at.desc(), UserRole.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[UserRoleOut](items=rows, total=total, page=filters.page, size=filters.size)


def appoint_manager(db: Session, user_id: int, by: User) -> UserRole:
    user = get_user(db, user_id)
    _require_student(db, user, "the Manager")
    if _active_role(db, user.id, Role.EXECUTIVE):
        raise _conflict("A Manager can't also be an Executive. Remove their Executive role first.")
    if db.scalar(select(UserRole.id).where(UserRole.role == Role.MANAGER, UserRole.removed_at.is_(None))):
        raise _conflict("There is already a Manager. Remove them first.")
    return _grant(db, user, Role.MANAGER, by)


def add_executive(db: Session, user_id: int, by: User) -> UserRole:
    user = get_user(db, user_id)
    _require_student(db, user, "an Executive")
    if _active_role(db, user.id, Role.MANAGER):
        raise _conflict("The Manager can't also be an Executive")
    return _grant(db, user, Role.EXECUTIVE, by)


def add_advisor(db: Session, user_id: int, by: User) -> UserRole:
    user = get_user(db, user_id)
    if user.advisor_profile is None:
        user.advisor_profile = AdvisorProfile()
    return _grant(db, user, Role.ADVISOR, by)


def create_advisor(db: Session, body: AdvisorCreate, by: User | None) -> UserRole:
    """A new account for someone who has never signed in. `by` is None only for the seeded first Advisor."""
    email = body.email.lower()
    if db.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise _conflict("An account with this email already exists. Add it as an Advisor by its user id instead.")
    user = User(
        email=email,
        name=body.name,
        gender=body.gender,
        phone_number=body.phone_number,
        profile_picture=settings.default_profile_picture,
        advisor_profile=AdvisorProfile(room_number=body.room_number),
    )
    db.add(user)
    db.flush()
    return _grant(db, user, Role.ADVISOR, by)


def remove_role(db: Session, role_id: int, by: User) -> UserRole:
    row = db.get(UserRole, role_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Role not found")
    if row.removed_at is not None:
        raise _conflict("This role was already removed")
    if row.role == Role.STUDENT:
        raise _conflict("The Student role can't be removed")
    if row.role in _ADVISOR_ONLY_REMOVAL and Role.ADVISOR not in active_roles(by):
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Only an Advisor can remove the {row.role.value.lower()} role")

    if row.role == Role.ADVISOR:
        # Lock every active Advisor row, so two Advisors removing each other can't leave none.
        advisors = db.scalars(
            select(UserRole.id).where(UserRole.role == Role.ADVISOR, UserRole.removed_at.is_(None)).with_for_update()
        ).all()
        if len(advisors) <= 1:
            raise _conflict("There must always be at least one Advisor")

    now = datetime.now(timezone.utc)
    row.removed_at = now
    if row.role in _SCOPE_ROLE:
        db.execute(
            update(Scope)
            .where(Scope.user_id == row.user_id, Scope.role == _SCOPE_ROLE[row.role], Scope.removed_at.is_(None))
            .values(removed_at=now)
        )
    if row.role == Role.EXECUTIVE:
        db.execute(
            update(AnnouncementPermission)
            .where(AnnouncementPermission.user_id == row.user_id, AnnouncementPermission.revoked_at.is_(None))
            .values(revoked_at=now)
        )
    db.commit()
    db.refresh(row)
    return row


def leave_advisor(db: Session, user: User) -> None:
    remove_role(db, _active_role(db, user.id, Role.ADVISOR).id, user)
