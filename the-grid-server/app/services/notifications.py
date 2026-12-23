from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Notification, User
from app.models.enums import NotificationReadState
from app.schemas.common import Page
from app.schemas.notifications import NotificationFilter, NotificationOut


# Every query filters by the recipient, so nobody can read or mark someone else's notifications.

def list_notifications(db: Session, filters: NotificationFilter, user: User) -> Page[NotificationOut]:
    stmt = select(Notification).where(Notification.recipient_id == user.id)
    if filters.unread_only:
        stmt = stmt.where(Notification.read_state == NotificationReadState.UNREAD)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[NotificationOut](items=rows, total=total, page=filters.page, size=filters.size)


def count_unread(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).select_from(Notification).where(
        Notification.recipient_id == user.id, Notification.read_state == NotificationReadState.UNREAD,
    ))


def mark_read(db: Session, user: User, ids: list[int] | None = None) -> None:
    """Mark these notifications as read, or all of them if `ids` is None."""
    stmt = update(Notification).where(
        Notification.recipient_id == user.id, Notification.read_state == NotificationReadState.UNREAD,
    )
    if ids is not None:
        stmt = stmt.where(Notification.id.in_(ids))
    db.execute(stmt.values(read_state=NotificationReadState.READ))
    db.commit()
