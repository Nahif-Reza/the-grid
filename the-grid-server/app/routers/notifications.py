from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DbSession
from app.schemas.common import MessageOut, Page
from app.schemas.notifications import (
    NotificationFilter, NotificationMarkReadRequest, NotificationOut, UnreadCountOut,
)
from app.services import notifications as notifications_service

router = APIRouter(prefix="/me/notifications", tags=["notifications"])


@router.get("", response_model=Page[NotificationOut])
def list_notifications(filters: Annotated[NotificationFilter, Query()], user: CurrentUser, db: DbSession):
    return notifications_service.list_notifications(db, filters, user)


@router.get("/unread-count", response_model=UnreadCountOut)
def count_unread(user: CurrentUser, db: DbSession):
    return UnreadCountOut(count=notifications_service.count_unread(db, user))


@router.post("/read", response_model=MessageOut)
def mark_read(body: NotificationMarkReadRequest, user: CurrentUser, db: DbSession):
    """Ids that don't exist, or belong to someone else, are skipped."""
    notifications_service.mark_read(db, user, body.ids)
    return MessageOut(detail="Marked as read")


@router.post("/read-all", response_model=MessageOut)
def mark_all_read(user: CurrentUser, db: DbSession):
    notifications_service.mark_read(db, user)
    return MessageOut(detail="Marked all as read")
