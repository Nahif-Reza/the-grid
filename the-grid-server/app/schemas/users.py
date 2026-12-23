from datetime import datetime 
from pydantic import AliasPath, BaseModel, ConfigDict, Field, field_validator

from app.models.enums import Gender, Role, TrainerType
from app.schemas.roles import ScopeOut
from app.schemas.common import PageParams


class UserPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    name: str 
    profile_picture: str 
    codeforces_handle: str | None = Field(None, validation_alias=AliasPath("student_profile", "codeforces_handle"))


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_id: str 
    codeforces_handle: str | None 
    vjudge_handle: str | None 


class ExternalTrainerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    organization: str | None 
    university_name: str | None 
    codeforces_profile: str | None 


class AdvisorProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    room_number: str | None


class ActiveRoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True) 

    role: Role 
    trainer_type: TrainerType | None 


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    email: str 
    name: str 
    gender: Gender 
    phone_number: str | None 
    profile_picture: str 
    created_at: datetime 
    roles: list[ActiveRoleOut] = Field(validation_alias="user_roles")
    student_profile: StudentProfileOut | None 
    external_trainer_profile: ExternalTrainerProfileOut | None 
    advisor_profile: AdvisorProfileOut | None 

    @field_validator("roles", mode="before") # Runs for roles attribute 
    @classmethod 
    def active_only(cls, user_roles):
        return [r for r in user_roles if r.removed_at is None]


class MeOut(UserOut):
    is_banned: bool = False
    has_announcement_permission: bool = False
    active_scopes: list[ScopeOut] = []


class MeUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(None, min_length=1, max_length=100)
    gender: Gender = None
    profile_picture: str = Field(None, min_length=1)
    phone_number: str | None = Field(None, max_length=20)
    codeforces_handle: str | None = Field(None, min_length=1, max_length=100)
    vjudge_handle: str | None = Field(None, min_length=1, max_length=100)
    organization: str | None = Field(None, max_length=200)
    university_name: str | None = Field(None, max_length=200)
    codeforces_profile: str | None = Field(None, max_length=200)
    room_number: str | None = Field(None, max_length=50)


class UserFilter(PageParams):
    model_config = ConfigDict(str_strip_whitespace=True)

    q: str | None = Field(None, min_length=1, max_length=100)
    role: Role | None = None