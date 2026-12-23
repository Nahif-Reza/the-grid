from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import FormField, Notification, Registration, RegistrationForm
from app.models.enums import NotificationItemType, NotificationKind, RegistrationFormItemType, RegistrationStatus
from app.schemas.registrations import RegistrationFormCreate


# Shared by contests, seminars and registrations. The caller commits.

def build_fields(body: RegistrationFormCreate) -> list[FormField]:
    return [FormField(**field.model_dump(), position=i) for i, field in enumerate(body.fields)]


def add_form(db: Session, item_type: RegistrationFormItemType, item_id: int, body: RegistrationFormCreate) -> None:
    db.add(RegistrationForm(item_type=item_type, item_id=item_id, fields=build_fields(body)))


def publish_form(db: Session, item_type: RegistrationFormItemType, item_id: int) -> bool:
    """False if the form was already published."""
    result = db.execute(
        update(RegistrationForm)
        .where(
            RegistrationForm.item_type == item_type,
            RegistrationForm.item_id == item_id,
            RegistrationForm.is_published.is_(False),
        )
        .values(is_published=True)
    )
    return result.rowcount > 0


def count_registrations(db: Session, item_type: RegistrationFormItemType, item_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Registration).where(
        Registration.item_type == item_type,
        Registration.item_id == item_id,
        Registration.status == RegistrationStatus.REGISTERED,
    ))


def find_registration(
    db: Session, item_type: RegistrationFormItemType, item_id: int, student_id: int,
) -> Registration | None:
    return db.scalar(select(Registration).where(
        Registration.item_type == item_type,
        Registration.item_id == item_id,
        Registration.student_id == student_id,
    ))


def notify_registered(db: Session, item_type: RegistrationFormItemType, item_id: int, message: str) -> None:
    student_ids = db.scalars(select(Registration.student_id).where(
        Registration.item_type == item_type,
        Registration.item_id == item_id,
        Registration.status == RegistrationStatus.REGISTERED,
    ))
    db.add_all(
        Notification(
            recipient_id=student_id,
            kind=NotificationKind.ITEM_CHANGE,
            item_type=NotificationItemType[item_type.value],
            item_id=item_id,
            message=message,
        )
        for student_id in student_ids
    )
