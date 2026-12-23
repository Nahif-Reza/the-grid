from datetime import datetime 
from pydantic import BaseModel, ConfigDict, Field 

from app.models.enums import NotificationItemType, NotificationKind, NotificationReadState, NotificationType
from app.schemas.common import PageParams


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    kind: NotificationKind
    type: NotificationType | None 
    item_type: NotificationItemType | None 
    item_id: int | None 
    message: str 
    read_state: NotificationReadState
    created_at: datetime 


class NotificationMarkReadRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=100)


class UnreadCountOut(BaseModel):
    count: int


class NotificationFilter(PageParams):
    unread_only: bool = False
