from typing import Annotated
from fastapi import Depends, HTTPException, status 
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import Inval, decode_access_token, InvalidToken
from app.database.dependencies import get_db
from app.models import User
from app.models.enums import Role 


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

    return user 


CurrentUser = Annotated[User, Depends(get_current_user)]


def active_roles(user: User) -> set[Role]:
    return {r.role for r in user.user_roles if r.removed is None}


def require_roles(*roles: Role):
    def check(user: CurrentUser) -> User:
        if not active_roles(user) & set(roles):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")
        return user 
    return check