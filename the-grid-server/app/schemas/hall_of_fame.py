from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import HttpUrlStr, UserRefOut


class HallOfFameCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    codeforces_profile: HttpUrlStr
    picture: str = Field(min_length=1)
    description: str = Field(min_length=1)
    user_id: int | None = None 


class HallOfFameUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(None, min_length=1, max_length=100)
    codeforces_profile: HttpUrlStr = None
    picture: str = Field(None, min_length=1)
    description: str = Field(None, min_length=1)
    user_id: int | None = None


class HallOfFameOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    codeforces_profile: str
    picture: str
    description: str
    user_id: int | None  
    added_by: UserRefOut = Field(validation_alias="added_by_user")
    created_at: datetime


