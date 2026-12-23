from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import exists, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import AnnouncementPermission, Ban, Scope, StudentProfile, User, UserRole
from app.models.enums import BanStatus
from app.schemas.common import Page
from app.schemas.roles import ScopeOut
from app.schemas.users import MeOut, MeUpdate, UserFilter, UserOut


_USER_FIELDS = {"name", "gender", "profile_picture", "phone_number"}

_PROFILE_FIELDS = {
    "student_profile": {"codeforces_handle", "vjudge_handle"},
    "external_trainer_profile": {"organization", "university_name", "codeforces_profile"},
    "advisor_profile": {"room_number"},
}


def is_banned(db: Session, user_id: int) -> bool:
    return db.scalar(select(exists().where(
        Ban.student_id == user_id,
        Ban.status == BanStatus.ACTIVE,
        Ban.end_date >= date.today()
    )))


def get_me(db: Session, user: User) -> MeOut:
    now = datetime.now(timezone.utc)
    scopes = db.scalars(select(Scope).where(
        Scope.user_id == user.id,
        Scope.removed_at.is_(None),
        or_(Scope.expires_at.is_(None), Scope.expires_at > now)
    )).all()
    has_permission = db.scalar(select(exists().where(
        AnnouncementPermission.user_id == user.id,
        AnnouncementPermission.revoked_at.is_(None)
    )))
    return MeOut.model_validate(user).model_copy(update={
        "is_banned": is_banned(db, user.id),
        "has_announcement_permission": has_permission,
        "active_scopes": [ScopeOut.model_validate(s) for s in scopes],
    })


def update_me(db: Session, user: User, body: MeUpdate) -> MeOut:
    changes = body.model_dump(exclude_unset=True)

    for field in changes.keys() & _USER_FIELDS:
        setattr(user, field, changes[field])

    for profile_name, fields in _PROFILE_FIELDS.items():
        profile_changes = changes.keys() & fields
        if not profile_changes:
            continue
        profile = getattr(user, profile_name)
        if profile is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"{', '.join(sorted(profile_changes))}: your account has no {profile_name.replace('_', ' ')}",
            )
        for field in profile_changes:
            setattr(profile, field, changes[field])

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This handle is already used by another account")
    db.refresh(user)
    return get_me(db, user)


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


def list_users(db: Session, filters: UserFilter) -> Page[UserOut]:
    stmt = select(User).outerjoin(StudentProfile)
    if filters.q:
        stmt = stmt.where(or_(
            User.name.icontains(filters.q, autoescape=True),
            User.email.icontains(filters.q, autoescape=True),
            StudentProfile.student_id.startswith(filters.q, autoescape=True),
        ))
    if filters.role:
        stmt = stmt.join(UserRole, UserRole.user_id == User.id).where(
            UserRole.role == filters.role, UserRole.removed_at.is_(None),
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    users = db.scalars(
        stmt.options(
            selectinload(User.user_roles),
            selectinload(User.student_profile),
            selectinload(User.external_trainer_profile),
            selectinload(User.advisor_profile),
        )
        .order_by(User.name, User.id)
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[UserOut](items=users, total=total, page=filters.page, size=filters.size)


def search_mentions(db: Session, q: str) -> list[User]:
    return db.scalars(
        select(User)
        .outerjoin(StudentProfile)
        .options(selectinload(User.student_profile))
        .where(or_(
            User.name.icontains(q, autoescape=True),
            StudentProfile.student_id.startswith(q, autoescape=True),
        ))
        .order_by(User.name)
        .limit(10)
    ).all()