from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import HallOfFameEntry, User
from app.models.enums import MentionSourceType
from app.schemas.hall_of_fame import HallOfFameCreate, HallOfFameUpdate
from app.services.mentions import save_mentions
from app.services.users import get_user


def list_entries(db: Session) -> list[HallOfFameEntry]:
    return db.scalars(
        select(HallOfFameEntry)
        .options(selectinload(HallOfFameEntry.added_by_user))
        .order_by(HallOfFameEntry.created_at.desc(), HallOfFameEntry.id.desc())
    ).all()


def _save_mentions(db: Session, entry: HallOfFameEntry) -> None:
    save_mentions(
        db, MentionSourceType.HALL_OF_FAME_ENTRY, entry.id, entry.description,
        f"You were mentioned in {entry.name}'s Hall of Fame entry",
    )


def create_entry(db: Session, body: HallOfFameCreate, by: User) -> HallOfFameEntry:
    if body.user_id is not None:
        get_user(db, body.user_id)  # 404 if there is no such user
    entry = HallOfFameEntry(**body.model_dump(), added_by=by.id)
    db.add(entry)
    db.flush()  # the mentions need the entry's id
    _save_mentions(db, entry)
    db.commit()
    db.refresh(entry)
    return entry


def update_entry(db: Session, entry_id: int, body: HallOfFameUpdate) -> HallOfFameEntry:
    entry = db.get(HallOfFameEntry, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hall of Fame entry not found")
    if body.user_id is not None:
        get_user(db, body.user_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    _save_mentions(db, entry)
    db.commit()
    db.refresh(entry)
    return entry
