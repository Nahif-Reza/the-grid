from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor
from app.schemas.audit import MentionSearchItemOut
from app.schemas.common import Page
from app.schemas.users import MeOut, MeUpdate, UserFilter, UserOut, UserPublicOut
from app.services import users as users_service

router = APIRouter(tags=["users"])


@router.get("/me", response_model=MeOut)
def get_me(user: CurrentUser, db: DbSession):
    return users_service.get_me(db, user)


@router.patch("/me", response_model=MeOut)
def update_me(body: MeUpdate, user: CurrentUser, db: DbSession):
    return users_service.update_me(db, user, body)


@router.get("/users", response_model=Page[UserOut])
def list_users(filters: Annotated[UserFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    return users_service.list_users(db, filters)


@router.get("/users/{user_id}", response_model=UserPublicOut)
def get_user(user_id: int, db: DbSession):
    return users_service.get_user(db, user_id)


@router.get("/mentions/search", response_model=list[MentionSearchItemOut])
def search_mentions(q: Annotated[str, Query(min_length=2, max_length=100)], _: CurrentUser, db: DbSession):
    return users_service.search_mentions(db, q)