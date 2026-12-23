from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import AwareFutureDatetime, PageParams, UserRefOut
from app.schemas.registrations import RegistrationFormCreate, RegistrationOut


class SeminarCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    cover_photo: str | None = None 
    start_time: AwareFutureDatetime
    room: str = Field(min_length=1, max_length=50)
    speaker: str = Field(min_length=1, max_length=2000)
    registration_form: RegistrationFormCreate


class SeminarUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(None, min_length=1, max_length=200)
    description: str = Field(None, min_length=1)
    start_time: AwareFutureDatetime = None
    room: str = Field(None, min_length=1, max_length=50)
    speaker: str = Field(None, min_length=1, max_length=2000)
    cover_photo: str | None = None


class SeminarListItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    cover_photo: str | None
    start_time: datetime
    room: str


class SeminarOut(SeminarListItemOut):
    description: str
    speaker: str
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    created_at: datetime
    updated_at: datetime
    registration_count: int = 0                     
    my_registration: RegistrationOut | None = None


class SeminarFilter(PageParams):
    upcoming: bool | None = None
