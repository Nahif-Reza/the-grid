from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Query, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor, OptionalUser
from app.schemas.announcements import (
    AnnouncementCreate, AnnouncementOut, EmailFilter, SentEmailDetailOut, SentEmailOut,
)
from app.schemas.common import Page, PageParams
from app.services import announcements as announcements_service

router = APIRouter(tags=["announcements"])


@router.get("/announcements", response_model=Page[AnnouncementOut])
def list_announcements(params: Annotated[PageParams, Query()], db: DbSession):
    return announcements_service.list_announcements(db, params)


@router.get("/announcements/{announcement_id}", response_model=AnnouncementOut)
def get_announcement(announcement_id: int, user: OptionalUser, db: DbSession):
    return announcements_service.get_announcement(db, announcement_id, user)


@router.post("/announcements", response_model=AnnouncementOut, status_code=status.HTTP_201_CREATED)
def create_announcement(
    body: AnnouncementCreate, by: CurrentUser, db: DbSession, background_tasks: BackgroundTasks,
):
    """Emails are sent after the response. `GET /emails` shows the ones that went out."""
    return announcements_service.create_announcement(db, body, by, background_tasks)


@router.get("/emails", response_model=Page[SentEmailOut])
def list_emails(filters: Annotated[EmailFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    return announcements_service.list_emails(db, filters)


@router.get("/emails/{email_id}", response_model=SentEmailDetailOut)
def get_email(email_id: int, _: ManagerOrAdvisor, db: DbSession):
    return announcements_service.get_email(db, email_id)
