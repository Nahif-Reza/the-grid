from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import HistoryEntryType, Role
from app.schemas.common import UserRefOut
from app.schemas.users import UserPublicOut


ImageUrl = Annotated[str, Field(min_length=1)] 

class HistoryEntryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    entry_type: HistoryEntryType  
    title: str = Field(min_length=1, max_length=200)
    year: int = Field(ge=1990, le=2200)
    results: str | None = None  
    description: str = Field(min_length=1)
    cover_photo: str | None = None
    external_contest_id: int | None = None  
    images: list[ImageUrl] = Field(default=[], max_length=50)


class HistoryEntryUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    entry_type: HistoryEntryType = None
    title: str = Field(None, min_length=1, max_length=200)
    year: int = Field(None, ge=1990, le=2200)
    description: str = Field(None, min_length=1)
    images: list[ImageUrl] = Field(None, max_length=50)  
    results: str | None = None
    cover_photo: str | None = None


class HistoryImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image: str


class HistoryEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entry_type: HistoryEntryType
    title: str
    year: int
    results: str | None
    description: str
    cover_photo: str | None
    external_contest_id: int | None
    images: list[HistoryImageOut]
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    created_at: datetime
    updated_at: datetime


class ClubInfoUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    description: str = Field(min_length=1)  


class ClubInfoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    description: str
    updated_by: UserRefOut = Field(validation_alias="updated_by_user")
    updated_at: datetime


class CommitteeMemberOut(BaseModel):
    user: UserPublicOut
    role: Role
    email: str
    phone_number: str | None
    room_number: str | None = None  


class HistoryPageOut(BaseModel):
    club_info: ClubInfoOut | None  
    committee: list[CommitteeMemberOut]
    entries: list[HistoryEntryOut]


class UploadOut(BaseModel):
    url: str        