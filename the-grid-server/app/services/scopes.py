from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import Select, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import active_roles
from app.models import AnnouncementPermission, Contest, Scope, Seminar, User
from app.models import Session as ClubSession
from app.models.enums import Role, ScopeRole, ScopeTargetType
from app.schemas.common import Page
from app.schemas.roles import ScopeCreate, ScopeFilter, ScopeOut
from app.services.users import get_user


# target_id has no foreign key, so the service must check that the item exists.
_TARGET_MODEL = {
    ScopeTargetType.SESSION: ClubSession,
    ScopeTargetType.CONTEST: Contest,
    ScopeTargetType.SEMINAR: Seminar,
}
_REQUIRED_ROLE = {ScopeRole.EXECUTIVE: Role.EXECUTIVE, ScopeRole.TRAINER: Role.TRAINER}


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def scoped_ids(user_id: int, target_type: ScopeTargetType, *roles: ScopeRole) -> Select[tuple[int]]:
    """A subquery with the ids of the items the user is scoped to now, with one of `roles`."""
    return select(Scope.target_id).where(
        Scope.user_id == user_id,
        Scope.role.in_(roles),
        Scope.target_type == target_type,
        Scope.removed_at.is_(None),
        or_(Scope.expires_at.is_(None), Scope.expires_at > datetime.now(timezone.utc)),
    )


def has_scope(
    db: Session, user_id: int, target_type: ScopeTargetType, target_id: int, *roles: ScopeRole,
) -> bool:
    """True if the user is scoped to this item now, with one of `roles`."""
    return db.scalar(select(scoped_ids(user_id, target_type, *roles).where(Scope.target_id == target_id).exists()))


def create_scope(db: Session, body: ScopeCreate, by: User) -> Scope:
    user = get_user(db, body.user_id)
    if _REQUIRED_ROLE[body.role] not in active_roles(user):
        raise _conflict(f"{user.name} doesn't have the {body.role.value.lower()} role")
    if db.get(_TARGET_MODEL[body.target_type], body.target_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{body.target_type.value.capitalize()} not found")

    # An expired scope still counts as active in the unique index until removed_at is set.
    now = datetime.now(timezone.utc)
    db.execute(
        update(Scope)
        .where(
            Scope.user_id == user.id,
            Scope.role == body.role,
            Scope.target_type == body.target_type,
            Scope.target_id == body.target_id,
            Scope.removed_at.is_(None),
            Scope.expires_at <= now,
        )
        .values(removed_at=now)
    )

    scope = Scope(**body.model_dump(), granted_by=by.id)
    db.add(scope)
    try:
        db.commit()
    except IntegrityError:  # the one-active-scope index
        db.rollback()
        raise _conflict("This user is already scoped to this item")
    db.refresh(scope)
    return scope


def remove_expired_scopes(db: Session) -> None:
    """Job."""
    now = datetime.now(timezone.utc)
    db.execute(update(Scope).where(Scope.removed_at.is_(None), Scope.expires_at <= now).values(removed_at=now))
    db.commit()


def list_scopes(db: Session, filters: ScopeFilter) -> Page[ScopeOut]:
    stmt = select(Scope)
    if filters.user_id:
        stmt = stmt.where(Scope.user_id == filters.user_id)
    if filters.target_type:
        stmt = stmt.where(Scope.target_type == filters.target_type)
    if filters.target_id:
        stmt = stmt.where(Scope.target_id == filters.target_id)
    if filters.active_only:
        stmt = stmt.where(
            Scope.removed_at.is_(None),
            or_(Scope.expires_at.is_(None), Scope.expires_at > datetime.now(timezone.utc)),
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(selectinload(Scope.user), selectinload(Scope.granted_by_user))
        .order_by(Scope.granted_at.desc(), Scope.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[ScopeOut](items=rows, total=total, page=filters.page, size=filters.size)


def remove_scope(db: Session, scope_id: int) -> Scope:
    scope = db.get(Scope, scope_id)
    if scope is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scope not found")
    if scope.removed_at is not None:
        raise _conflict("This scope was already removed")
    scope.removed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(scope)
    return scope


def grant_announcement_permission(db: Session, user_id: int, by: User) -> AnnouncementPermission:
    user = get_user(db, user_id)
    if Role.EXECUTIVE not in active_roles(user):
        raise _conflict("Only an Executive can be given the announcement permission")
    permission = AnnouncementPermission(user_id=user.id, granted_by=by.id)
    db.add(permission)
    try:
        db.commit()
    except IntegrityError:  # the one-active-permission index
        db.rollback()
        raise _conflict("This user already has the announcement permission")
    db.refresh(permission)
    return permission


def list_announcement_permissions(db: Session) -> list[AnnouncementPermission]:
    """Active permissions only."""
    return db.scalars(
        select(AnnouncementPermission)
        .where(AnnouncementPermission.revoked_at.is_(None))
        .options(selectinload(AnnouncementPermission.user), selectinload(AnnouncementPermission.granted_by_user))
        .order_by(AnnouncementPermission.granted_at.desc(), AnnouncementPermission.id.desc())
    ).all()


def revoke_announcement_permission(db: Session, permission_id: int) -> AnnouncementPermission:
    permission = db.get(AnnouncementPermission, permission_id)
    if permission is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Announcement permission not found")
    if permission.revoked_at is not None:
        raise _conflict("This permission was already revoked")
    permission.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(permission)
    return permission
