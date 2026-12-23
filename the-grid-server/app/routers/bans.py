from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor, StudentOnly
from app.schemas.common import Page
from app.schemas.hall_of_shame import BanCreate, BanFilter, BanOut, BanPublicOut
from app.services import bans as bans_service

router = APIRouter(tags=["hall of shame"])


@router.get("/hall-of-shame", response_model=list[BanPublicOut])
def list_public_bans(db: DbSession):
    """Active bans: only the name and the date."""
    return bans_service.list_public_bans(db)


@router.get("/bans", response_model=Page[BanOut])
def list_bans(filters: Annotated[BanFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    return bans_service.list_bans(db, filters)


@router.get("/bans/{ban_id}", response_model=BanOut)
def get_ban(ban_id: int, user: CurrentUser, db: DbSession):
    return bans_service.get_ban(db, ban_id, user)


@router.get("/me/bans", response_model=list[BanOut])
def list_my_bans(student: StudentOnly, db: DbSession):
    return bans_service.list_my_bans(db, student)


@router.post("/bans", response_model=BanOut, status_code=status.HTTP_201_CREATED)
def create_ban(body: BanCreate, by: ManagerOrAdvisor, db: DbSession):
    return bans_service.create_ban(db, body, by)


@router.post("/bans/{ban_id}/lift", response_model=BanOut)
def lift_ban(ban_id: int, by: ManagerOrAdvisor, db: DbSession):
    return bans_service.lift_ban(db, ban_id, by)
