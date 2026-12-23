from typing import Annotated
from fastapi import Depends, HTTPException, status 
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.audit import set_actor
from app.core.security import InvalidToken, decode_access_token, InvalidToken
from app.database.dependencies import get_db
from app.models import User
from app.models.enums import Role, TrainerType
from app.services.users import is_banned


DbSession = Annotated[Session, Depends(get_db)]


_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(db: DbSession, creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> User:
    if creds is None:
        raise _unauthorized("Not signed in")

    try:
        payload = decode_access_token(creds.credentials)
    except InvalidToken:
        raise _unauthorized("Invalid or expired token")

    user = db.get(User, int(payload.sub))

    if user is None:
        raise _unauthorized("Invalid or expired token")

    set_actor(db, user.id)
    return user 


CurrentUser = Annotated[User, Depends(get_current_user)]


def _get_optional_user(
    db: DbSession, creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User | None:
    # An expired token is still a 401, so the client refreshes it.
    return get_current_user(db, creds) if creds else None


OptionalUser = Annotated[User | None, Depends(_get_optional_user)]


def active_roles(user: User) -> set[Role]:
    return {r.role for r in user.user_roles if r.removed_at is None}


def is_manager(user: User) -> bool:
    """The Manager or an Advisor."""
    return bool(active_roles(user) & {Role.MANAGER, Role.ADVISOR})


def is_external_trainer(user: User) -> bool:
    return any(
        r.role == Role.TRAINER and r.trainer_type == TrainerType.EXTERNAL and r.removed_at is None
        for r in user.user_roles
    )


def require_roles(*roles: Role):
    def check(user: CurrentUser) -> User:
        if not active_roles(user) & set(roles):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")
        return user 
    return check


ManagerOrAdvisor = Annotated[User, Depends(require_roles(Role.MANAGER, Role.ADVISOR))]
AdvisorOnly = Annotated[User, Depends(require_roles(Role.ADVISOR))]
StudentOnly = Annotated[User, Depends(require_roles(Role.STUDENT))]


def _not_banned(student: StudentOnly, db: DbSession) -> User:
    if is_banned(db, student.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You are banned")
    return student


StudentNotBanned = Annotated[User, Depends(_not_banned)]
