import logging
import smtplib

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, defer, selectinload

from app.config import settings
from app.core import mailer
from app.core.dependencies import is_manager
from app.database.connection import SessionLocal
from app.models import (
    Announcement, AnnouncementPermission, Contest, Registration, Seminar, SentEmail, SessionEnrollment, User,
)
from app.models import Session as ClubSession
from app.models.enums import (
    AnnouncementKind, ContestFeeType, EmailItemType, EmailType, MentionSourceType, NotificationItemType,
    RegistrationFormItemType, RegistrationPaymentStatus, RegistrationStatus, ScopeRole, ScopeTargetType,
    SessionEnrollmentStatus,
)
from app.schemas.announcements import AnnouncementCreate, AnnouncementOut, EmailFilter, SentEmailOut
from app.schemas.common import Page, PageParams
from app.services.mentions import plain_mentions, save_mentions
from app.services.scopes import has_scope
from app.services.sessions import MEMBER_STATUSES


logger = logging.getLogger(__name__)

_ITEM_MODEL = {
    EmailItemType.CONTEST: Contest,
    EmailItemType.SEMINAR: Seminar,
    EmailItemType.SESSION: ClubSession,
}


# Who may do what

def _is_item_staff(db: Session, user: User, item_type: EmailItemType, item_id: int) -> bool:
    return is_manager(user) or has_scope(
        db, user.id, ScopeTargetType[item_type.value], item_id, ScopeRole.EXECUTIVE,
    )


def _may_post(db: Session, body: AnnouncementCreate, user: User) -> bool:
    if body.kind == AnnouncementKind.ITEM_EMAIL:
        return _is_item_staff(db, user, body.item_type, body.item_id)
    if is_manager(user):
        return True
    # Only Executives are given this permission, and losing the role revokes it.
    return body.kind == AnnouncementKind.GLOBAL_IN_APP and db.scalar(select(exists().where(
        AnnouncementPermission.user_id == user.id, AnnouncementPermission.revoked_at.is_(None),
    )))


# Emails

def item_recipients(db: Session, item_type: EmailItemType, item) -> list[tuple[int, str]]:
    """The (id, email) of everyone registered for the item and, if it is a paid contest, paid."""
    if item_type == EmailItemType.SESSION:
        student_ids = select(SessionEnrollment.student_id).where(
            SessionEnrollment.session_id == item.id,
            SessionEnrollment.status.in_(MEMBER_STATUSES | {SessionEnrollmentStatus.PENDING}),
        )
    else:
        student_ids = select(Registration.student_id).where(
            Registration.item_type == RegistrationFormItemType[item_type.value],
            Registration.item_id == item.id,
            Registration.status == RegistrationStatus.REGISTERED,
        )
        if item_type == EmailItemType.CONTEST and item.fee_type == ContestFeeType.PAID:
            # The email may hold the contest password.
            student_ids = student_ids.where(Registration.payment_status == RegistrationPaymentStatus.PAID)
    stmt = select(User.id, User.email).where(User.id.in_(student_ids)).order_by(User.id)
    return [tuple(row) for row in db.execute(stmt)]


def _get_recipients(db: Session, body: AnnouncementCreate) -> list[tuple[int, str]]:
    """The (id, email) of everyone this email announcement goes to."""
    if body.kind == AnnouncementKind.GLOBAL_EMAIL:
        return [tuple(row) for row in db.execute(select(User.id, User.email).order_by(User.id))]
    item = db.get(_ITEM_MODEL[body.item_type], body.item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{body.item_type.value.capitalize()} not found")
    return item_recipients(db, body.item_type, item)


def _check_mailer() -> None:
    """Sign in to Gmail once before saving, so a wrong password is reported to the person posting."""
    if not settings.gmail_address or not settings.gmail_app_password:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Email isn't set up yet")
    try:
        with mailer.connect():
            pass
    except (smtplib.SMTPException, OSError) as e:
        logger.error("Gmail sign-in failed: %s", e)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Couldn't connect to Gmail. Nothing was sent.")


def send_emails(db: Session, recipients: list[tuple[int, str]], subject: str, body: str, **log_fields) -> None:
    """Send one email to each (user id, email) and log it. `log_fields` are the other SentEmail columns."""
    sent = 0
    try:
        with mailer.connect() as smtp:
            for user_id, email in recipients:
                try:
                    mailer.send(smtp, email, subject, body)
                except smtplib.SMTPServerDisconnected:
                    raise
                except (smtplib.SMTPException, ValueError) as e:  # only this recipient failed
                    logger.error("%r: email to user %s failed: %s", subject, user_id, e)
                    continue
                sent += 1
                db.add(SentEmail(
                    recipient_id=user_id, recipient_email=email, subject=subject, body=body, **log_fields,
                ))
                db.commit()  # one by one, so the log is right even if the next email fails
    except (smtplib.SMTPException, OSError) as e:
        logger.error("%r: lost the Gmail connection: %s", subject, e)
    logger.info("%r: sent %s of %s emails", subject, sent, len(recipients))


def _send_announcement(announcement_id: int, recipients: list[tuple[int, str]]) -> None:
    """Runs after the response, so it needs its own database session."""
    # shortcut: a server restart loses the emails not sent yet, move to a job queue if that happens in practice
    with SessionLocal() as db:
        announcement = db.get(Announcement, announcement_id)
        send_emails(
            db, recipients, announcement.title, plain_mentions(announcement.description),
            email_type=EmailType.MANUAL,
            announcement_id=announcement.id,
            item_type=announcement.item_type,
            item_id=announcement.item_id,
            sent_by=announcement.created_by,
        )


def list_emails(db: Session, filters: EmailFilter) -> Page[SentEmailOut]:
    stmt = select(SentEmail)
    if filters.item_type:
        stmt = stmt.where(SentEmail.item_type == filters.item_type)
    if filters.item_id:
        stmt = stmt.where(SentEmail.item_id == filters.item_id)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(defer(SentEmail.body), selectinload(SentEmail.sent_by_user))
        .order_by(SentEmail.sent_at.desc(), SentEmail.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[SentEmailOut](items=rows, total=total, page=filters.page, size=filters.size)


def get_email(db: Session, email_id: int) -> SentEmail:
    email = db.get(SentEmail, email_id)
    if email is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Email not found")
    return email


# Announcements

def list_announcements(db: Session, params: PageParams) -> Page[AnnouncementOut]:
    stmt = select(Announcement).where(Announcement.kind == AnnouncementKind.GLOBAL_IN_APP)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(selectinload(Announcement.created_by_user))
        .order_by(Announcement.created_at.desc(), Announcement.id.desc())
        .offset(params.offset)
        .limit(params.size)
    ).all()
    return Page[AnnouncementOut](items=rows, total=total, page=params.page, size=params.size)


def get_announcement(db: Session, announcement_id: int, user: User | None) -> Announcement:
    announcement = db.get(Announcement, announcement_id)
    if announcement is not None:
        if announcement.kind == AnnouncementKind.GLOBAL_IN_APP:
            return announcement
        if user and (
            is_manager(user) if announcement.kind == AnnouncementKind.GLOBAL_EMAIL
            else _is_item_staff(db, user, announcement.item_type, announcement.item_id)
        ):
            return announcement
    # 404 and not 403, so an email announcement's existence isn't revealed.
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Announcement not found")


def create_announcement(
    db: Session, body: AnnouncementCreate, by: User, background_tasks: BackgroundTasks,
) -> Announcement:
    if not _may_post(db, body, by):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")
    is_email = body.kind != AnnouncementKind.GLOBAL_IN_APP
    if is_email:
        recipients = _get_recipients(db, body)
        if not recipients:
            raise HTTPException(status.HTTP_409_CONFLICT, "There is nobody to send this to")
        _check_mailer()

    announcement = Announcement(**body.model_dump(), created_by=by.id)
    db.add(announcement)
    db.flush()  # the mentions need the announcement's id
    save_mentions(
        db, MentionSourceType.ANNOUNCEMENT, announcement.id, announcement.description,
        message=f"{by.name} mentioned you in {announcement.title}",
        # Most people can't open an email announcement, so its notification has no link.
        item_type=None if is_email else NotificationItemType.ANNOUNCEMENT,
        item_id=None if is_email else announcement.id,
    )
    db.commit()
    db.refresh(announcement)
    if is_email:
        background_tasks.add_task(_send_announcement, announcement.id, recipients)
    return announcement
