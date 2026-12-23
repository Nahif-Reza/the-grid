from fastapi import APIRouter, status

from app.core.dependencies import DbSession, ManagerOrAdvisor
from app.schemas.hall_of_fame import HallOfFameCreate, HallOfFameOut, HallOfFameUpdate
from app.services import hall_of_fame as hall_of_fame_service

router = APIRouter(prefix="/hall-of-fame", tags=["hall of fame"])


@router.get("", response_model=list[HallOfFameOut])
def list_entries(db: DbSession):
    return hall_of_fame_service.list_entries(db)


@router.post("", response_model=HallOfFameOut, status_code=status.HTTP_201_CREATED)
def create_entry(body: HallOfFameCreate, by: ManagerOrAdvisor, db: DbSession):
    return hall_of_fame_service.create_entry(db, body, by)


@router.patch("/{entry_id}", response_model=HallOfFameOut)
def update_entry(entry_id: int, body: HallOfFameUpdate, _: ManagerOrAdvisor, db: DbSession):
    return hall_of_fame_service.update_entry(db, entry_id, body)
