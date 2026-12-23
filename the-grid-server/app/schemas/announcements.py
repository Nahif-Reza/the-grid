from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import AnnouncementKind, EmailItemType, EmailType, SystemEmailKind
from app.schemas.common import PageParams, UserRefOut


class AnnouncementCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    kind: AnnouncementKind
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    cover_photo: str | None = None 
    item_type: EmailItemType | None = None 
    item_id: int | None = None 

    @model_validator(mode="after")
    def item_only_for_item_email(self):
        has_item = self.item_type is not None and self.item_id is not None
        if self.kind == AnnouncementKind.ITEM_EMAIL and not has_item:
            raise ValueError("An ITEM_EMAIL announcement needs item_type and item_id")
        if self.kind != AnnouncementKind.ITEM_EMAIL and (self.item_type is not None or self.item_id is not None):
            raise ValueError("Only ITEM_EMAIL announcements point at an item")
        return self


class AnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: AnnouncementKind
    title: str
    description: str
    cover_photo: str | None
    item_type: EmailItemType | None
    item_id: int | None
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    created_at: datetime


class SentEmailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email_type: EmailType  
    system_email_kind: SystemEmailKind | None  
    announcement_id: int | None
    item_type: EmailItemType | None
    item_id: int | None
    recipient_email: str
    sent_by: UserRefOut | None = Field(validation_alias="sent_by_user")  
    subject: str
    sent_at: datetime


class SentEmailDetailOut(SentEmailOut):
    body: str


class EmailFilter(PageParams):
    item_type: EmailItemType | None = None
    item_id: int | None = None
