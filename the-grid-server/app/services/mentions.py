import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Mention, Notification, User
from app.models.enums import MentionSourceType, NotificationItemType, NotificationKind, NotificationType


# The Markdown editor writes a mention as @[Name](user id), from GET /mentions/search.
_MENTION = re.compile(r"@\[([^\]\n]+)\]\((\d{1,9})\)")


def plain_mentions(text: str) -> str:
    """The text with each mention as just @Name, for emails."""
    return _MENTION.sub(r"@\1", text)


def save_mentions(
    db: Session,
    source_type: MentionSourceType,
    source_id: int,
    text: str,
    message: str,
    item_type: NotificationItemType | None = None,
    item_id: int | None = None,
) -> None:
    """Save and notify the users mentioned in `text`. The caller commits.

    Safe to call again after an edit: someone already mentioned there isn't notified twice.
    `item_type` and `item_id` are what the notification opens.
    """
    user_ids = {int(user_id) for _, user_id in _MENTION.findall(text)}
    if not user_ids:
        return
    new_ids = db.scalars(select(User.id).where(
        User.id.in_(user_ids),
        User.id.not_in(select(Mention.mentioned_user_id).where(
            Mention.source_type == source_type, Mention.source_id == source_id,
        )),
    )).all()
    for user_id in new_ids:
        db.add(Mention(source_type=source_type, source_id=source_id, mentioned_user_id=user_id))
        db.add(Notification(
            recipient_id=user_id,
            kind=NotificationKind.PERSONAL,
            type=NotificationType.MENTION,
            item_type=item_type,
            item_id=item_id,
            message=message,
        ))
