from datetime import date, datetime
from pydantic import AliasPath, BaseModel, ConfigDict, Field, FutureDate, model_validator

from app.models.enums import BanStatus
from app.schemas.common import PageParams, UserRefOut


class BanCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    student_id: int 
    reason: str = Field(min_length=1)
    evidence: str | None = None 
    start_date: date 
    end_date: FutureDate

    @model_validator(mode="after")
    def check_dates(self):
        if self.start_date > date.today():  # a ban takes effect as soon as it is created
            raise ValueError("Start Date can't be in the future")
        if self.end_date <= self.start_date:
            raise ValueError("End Date must be after start date")
        return self 


class BanPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_name: str = Field(validation_alias=AliasPath("student", "name"))
    start_date: date


class BanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student: UserRefOut
    reason: str
    evidence: str | None
    start_date: date
    end_date: date
    status: BanStatus
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    lifted_by: UserRefOut | None = Field(validation_alias="lifted_by_user")
    lifted_at: datetime | None


class BanFilter(PageParams):
    status: BanStatus | None = None
    student_id: int | None = None
