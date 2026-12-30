from datetime import datetime 
from datetime import time as dt_time 
from pydantic import AliasPath, BaseModel, ConfigDict, Field, model_validator

from app.models.enums import DayOfWeek, SessionEnrollmentStatus, SessionMaterialKind, SessionStatus, SessionType
from app.schemas.common import PageParams, UserRefOut


class SessionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    type: SessionType
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    cover_photo: str | None = None 
    day_of_week: DayOfWeek
    time: dt_time 
    room: str = Field(min_length=1, max_length=50)
    syllabus: str = Field(min_length=1)


class SessionUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    type: SessionType = None
    name: str = Field(None, min_length=1, max_length=200)
    description: str = Field(None, min_length=1)
    day_of_week: DayOfWeek = None
    time: dt_time = None
    room: str = Field(None, min_length=1, max_length=50)
    syllabus: str = Field(None, min_length=1)
    cover_photo: str | None = None


class SessionListItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    name: str 
    type: SessionType
    cover_photo: str | None 
    day_of_week: DayOfWeek
    time: dt_time 
    room: str
    status: SessionStatus
    trainers: list[UserRefOut] = []


class SessionOut(SessionListItemOut):
    semester_id: int
    description: str
    syllabus: str
    closed_at: datetime | None
    closed_by: UserRefOut | None = Field(validation_alias="closed_by_user")
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    created_at: datetime
    updated_at: datetime


class SessionEnrollmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    session_name: str = Field(validation_alias=AliasPath("session", "name"))
    student: UserRefOut
    student_id: str = Field(validation_alias=AliasPath("student", "student_profile", "student_id"))
    status: SessionEnrollmentStatus
    enrolled_at: datetime
    decided_by: UserRefOut | None = Field(validation_alias="decided_by_user")
    decided_at: datetime | None


class EnrollmentDecision(BaseModel):
    approve: bool


class SessionMaterialCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    kind: SessionMaterialKind
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    description: str = Field(min_length=1)
    cover_photo: str | None = None 

    @model_validator(mode="after")
    def link_is_url(self):
        if self.kind == SessionMaterialKind.PROBLEM_LINK and not self.content.startswith(("http://", "https://")):
            raise ValueError("A problem link must start with http:// or https://")
        return self


class SessionMaterialUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(None, min_length=1, max_length=200)
    content: str = Field(None, min_length=1)
    description: str = Field(None, min_length=1)
    cover_photo: str | None = None


class SessionMaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    kind: SessionMaterialKind
    title: str
    content: str
    description: str
    cover_photo: str | None
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    created_at: datetime
    updated_at: datetime


class SessionFilter(PageParams):
    semester_id: int | None = None
    type: SessionType | None = None
    status: SessionStatus | None = None


class EnrollmentFilter(PageParams):
    status: SessionEnrollmentStatus | None = None
