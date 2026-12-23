from fastapi import APIRouter, UploadFile, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor
from app.schemas.history import (
    ClubInfoOut, ClubInfoUpdate, HistoryEntryCreate, HistoryEntryOut, HistoryEntryUpdate, HistoryPageOut, UploadOut,
)
from app.services import history as history_service

router = APIRouter(tags=["history"])


@router.get("/history", response_model=HistoryPageOut)
def get_history_page(db: DbSession):
    return history_service.get_history_page(db)


@router.post("/history-entries", response_model=HistoryEntryOut, status_code=status.HTTP_201_CREATED)
def create_entry(body: HistoryEntryCreate, by: ManagerOrAdvisor, db: DbSession):
    """With `external_contest_id`, this moves a finished external contest here."""
    return history_service.create_entry(db, body, by)


@router.patch("/history-entries/{entry_id}", response_model=HistoryEntryOut)
def update_entry(entry_id: int, body: HistoryEntryUpdate, _: ManagerOrAdvisor, db: DbSession):
    return history_service.update_entry(db, entry_id, body)


@router.put("/club-info", response_model=ClubInfoOut)
def update_club_info(body: ClubInfoUpdate, by: ManagerOrAdvisor, db: DbSession):
    return history_service.update_club_info(db, body, by)


@router.post("/uploads", response_model=UploadOut, status_code=status.HTTP_201_CREATED)
def upload(file: UploadFile, _: CurrentUser):
    """Images and PDFs. Put the returned `url` in `cover_photo`, `picture`, `evidence` and so on."""
    return UploadOut(url=history_service.save_upload(file))
