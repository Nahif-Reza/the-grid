from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, FutureDate, computed_field

from app.schemas.common import UserRefOut

SEMESTER_NAMES = {1: "Spring",
                  2: "Summer",
                  3: "Fall"}


class SemesterCreate(BaseModel):
    year: int = Field(ge=2000, le=2200)
    semester_number: int = Field(ge=1, le=3)
    end_date: FutureDate 


class SemesterUpdate(BaseModel):
    end_date: FutureDate 


class SemesterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    year: int 
    semester_number: int 
    end_date: date 
    is_current: bool
    set_by: UserRefOut = Field(validation_alias="set_by_user")
    set_at: datetime 

    @computed_field
    @property
    def name(self) -> str:
        return f"{SEMESTER_NAMES[self.semester_number]} {self.year}"
        