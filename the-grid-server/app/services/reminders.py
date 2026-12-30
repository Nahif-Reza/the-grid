from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import BANGLADESH
from app.models import Contest, Notification, Registration, Seminar, SentEmail
from app.models.enums import (
    ContestCategory, EmailItemType, EmailType, NotificationItemType, NotificationKind, NotificationType,
    RegistrationFormItemType, RegistrationStatus, SystemEmailKind,
)
from app.services.announcements import item_recipients, send_emails


_REMIND_BEFORE = timedelta(hours=24)
_PASSWORD_BEFORE = timedelta(minutes=10)  


def send_event_reminders(db: Session) -> None:
    """Job: remind registered Students once, a day before a contest or a seminar."""
    now = datetime.now(timezone.utc)
    for model, name in ((Contest, "CONTEST"), (Seminar, "SEMINAR")):
        for item in db.scalars(select(model).where(model.start_time > now, model.start_time <= now + _REMIND_BEFORE)):
            student_ids = db.scalars(select(Registration.student_id).where(
                Registration.item_type == RegistrationFormItemType[name],
                Registration.item_id == item.id,
                Registration.status == RegistrationStatus.REGISTERED,
                Registration.student_id.not_in(select(Notification.recipient_id).where(
                    Notification.type == NotificationType.EVENT_REMINDER,
                    Notification.item_type == NotificationItemType[name],
                    Notification.item_id == item.id,
                )),
            )).all()
            start = item.start_time.astimezone(BANGLADESH)
            db.add_all(
                Notification(
                    recipient_id=student_id,
                    kind=NotificationKind.PERSONAL,
                    type=NotificationType.EVENT_REMINDER,
                    item_type=NotificationItemType[name],
                    item_id=item.id,
                    message=f"{item.title} starts on {start:%d %B at %I:%M %p}",
                )
                for student_id in student_ids
            )
    db.commit()


def send_contest_passwords(db: Session) -> None:
    """Job: email the password to registered (and, if the contest is paid, paid) Students."""
    now = datetime.now(timezone.utc)
    contests = db.scalars(select(Contest).where(
        Contest.category == ContestCategory.INTERNAL,
        Contest.is_published,
        Contest.password.is_not(None),
        Contest.start_time <= now + _PASSWORD_BEFORE,
        Contest.end_time > now,  # so a missed run, or a late payment, still gets one
    )).all()
    for contest in contests:
        already_sent = set(db.scalars(select(SentEmail.recipient_id).where(
            SentEmail.system_email_kind == SystemEmailKind.CONTEST_PASSWORD,
            SentEmail.item_type == EmailItemType.CONTEST,
            SentEmail.item_id == contest.id,
        )))
        recipients = [r for r in item_recipients(db, EmailItemType.CONTEST, contest) if r[0] not in already_sent]
        if not recipients:
            continue
        send_emails(
            db, recipients,
            subject=f"Password for {contest.title}",
            body=(
                f"Dear User,\n\nThe password for {contest.title} is: {contest.password}\n"
                f"Contest link: {contest.link}\n\nRegards,\nThe Grid\n"
            ),
            email_type=EmailType.SYSTEM_GENERATED,
            system_email_kind=SystemEmailKind.CONTEST_PASSWORD,
            item_type=EmailItemType.CONTEST,
            item_id=contest.id,
        )
