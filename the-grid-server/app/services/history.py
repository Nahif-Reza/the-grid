from datetime import date

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.core import storage
from app.core.audit import add_log
from app.models import ClubInfo, Contest, HistoryEntry, HistoryImage, User, UserRole
from app.models.enums import AuditAction, ContestCategory, MentionSourceType, Role
from app.schemas.history import (
    ClubInfoOut, ClubInfoUpdate, CommitteeMemberOut, HistoryEntryCreate, HistoryEntryOut, HistoryEntryUpdate,
    HistoryPageOut,
)
from app.schemas.users import UserPublicOut
from app.services.mentions import save_mentions


_COMMITTEE = [Role.ADVISOR, Role.MANAGER, Role.EXECUTIVE]  # in display order


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _list_committee(db: Session) -> list[CommitteeMemberOut]:
    rows = db.scalars(
        select(UserRole)
        .join(User, User.id == UserRole.user_id)
        .where(UserRole.role.in_(_COMMITTEE), UserRole.removed_at.is_(None))
        .options(
            selectinload(UserRole.user).options(
                selectinload(User.student_profile), selectinload(User.advisor_profile),
            ),
        )
        .order_by(User.name)
    ).all()
    return [
        CommitteeMemberOut(
            user=UserPublicOut.model_validate(row.user),
            role=row.role,
            email=row.user.email,
            phone_number=row.user.phone_number,
            room_number=row.user.advisor_profile.room_number
            if row.role == Role.ADVISOR and row.user.advisor_profile else None,
        )
        for row in sorted(rows, key=lambda r: _COMMITTEE.index(r.role))  # keeps the name order within a role
    ]


def get_history_page(db: Session) -> HistoryPageOut:
    club_info = db.get(ClubInfo, 1)
    entries = db.scalars(
        select(HistoryEntry)
        .options(selectinload(HistoryEntry.images), selectinload(HistoryEntry.created_by_user))
        .order_by(HistoryEntry.year.desc(), HistoryEntry.id.desc())
    ).all()
    return HistoryPageOut(
        club_info=ClubInfoOut.model_validate(club_info) if club_info else None,
        committee=_list_committee(db),
        entries=[HistoryEntryOut.model_validate(entry) for entry in entries],
    )


def _save_mentions(db: Session, entry: HistoryEntry) -> None:
    save_mentions(
        db, MentionSourceType.HISTORY_ENTRY, entry.id, entry.description, f"You were mentioned in {entry.title}",
    )


def create_entry(db: Session, body: HistoryEntryCreate, by: User) -> HistoryEntry:
    if body.external_contest_id is not None:
        contest = db.get(Contest, body.external_contest_id)
        if contest is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Contest not found")
        if contest.category != ContestCategory.EXTERNAL:
            raise _conflict("Only external contests can be moved to the History page")
        if contest.contest_date >= date.today():
            raise _conflict("This contest isn't over yet")

    entry = HistoryEntry(
        **body.model_dump(exclude={"images"}),
        images=[HistoryImage(image=image) for image in body.images],
        created_by=by.id,
    )
    db.add(entry)
    try:
        db.flush()
    except IntegrityError:  # one entry per contest
        db.rollback()
        raise _conflict("This contest was already moved to the History page")
    _save_mentions(db, entry)
    db.commit()
    db.refresh(entry)
    return entry


def update_entry(db: Session, entry_id: int, body: HistoryEntryUpdate) -> HistoryEntry:
    entry = db.get(HistoryEntry, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "History entry not found")
    changes = body.model_dump(exclude_unset=True)
    images = changes.pop("images", None)
    if images is not None:  # [] removes them all
        db.execute(delete(HistoryImage).where(HistoryImage.history_entry_id == entry.id))
        db.add_all(HistoryImage(history_entry_id=entry.id, image=image) for image in images)
        add_log(db, AuditAction.UPDATE, entry, {"images": images})
    for field, value in changes.items():
        setattr(entry, field, value)
    _save_mentions(db, entry)
    db.commit()
    db.refresh(entry)
    return entry


def update_club_info(db: Session, body: ClubInfoUpdate, by: User) -> ClubInfo:
    club_info = db.get(ClubInfo, 1)
    if club_info is None:
        club_info = ClubInfo(id=1)
        db.add(club_info)
    club_info.description = body.description
    club_info.updated_by = by.id
    save_mentions(db, MentionSourceType.CLUB_INFO, 1, body.description, "You were mentioned in the club details")
    db.commit()
    db.refresh(club_info)
    return club_info


def save_upload(file: UploadFile) -> str:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    content = file.file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, f"The file is larger than {settings.max_upload_mb} MB",
        )
    url = storage.save(content)
    if url is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPG, PNG, GIF, WebP and PDF files can be uploaded",
        )
    return url
