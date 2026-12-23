from datetime import datetime, timezone
from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models.enums import Gender, Role, ScopeRole, ScopeTargetType, TrainerInvitationStatus, TrainerType
from app.schemas.common import AwareFutureDatetime, PageParams, UserRefOut


class UserIdRequest(BaseModel):
    user_id: int 


class UserRoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    user: UserRefOut 
    role: Role 
    trainer_type: TrainerType | None 
    assigned_by: UserRefOut | None = Field(validation_alias="assigned_by_user")
    assigned_at: datetime 
    removed_at: datetime | None 


class AdvisorCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    gender: Gender 
    phone_number: str | None = Field(None, max_length=20)
    room_number: str | None = Field(None, max_length=30)


class InternalTrainerInvite(BaseModel):
    user_id: int 
    trainer_type: Literal["INTERNAL"]


class ExternalTrainerInvite(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    trainer_type: Literal["EXTERNAL"]
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    gender: Gender
    organization: str | None = Field(None, max_length=200)
    university_name: str | None = Field(None, max_length=200)
    codeforces_profile: str | None = Field(None, max_length=200)


TrainerInvitationCreate = Annotated[
    InternalTrainerInvite | ExternalTrainerInvite,
    Field(discriminator="trainer_type")
]


class TrainerInvitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invitee: UserRefOut = Field(validation_alias="invitee_user")
    invited_by: UserRefOut = Field(validation_alias="invited_by_user")
    status: TrainerInvitationStatus
    invited_at: datetime
    responded_at: datetime | None
    expires_at: datetime


class TrainerInvitationRespond(BaseModel):
    accept: bool


class ScopeCreate(BaseModel):
    user_id: int
    role: ScopeRole
    target_type: ScopeTargetType
    target_id: int
    expires_at: AwareFutureDatetime | None = None 

    @model_validator(mode="after")
    def check_rules(self):
        if self.role == ScopeRole.TRAINER and self.target_type != ScopeTargetType.SESSION:
            raise ValueError("Trainers can only be scoped to a session")
        return self


class ScopeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user: UserRefOut
    role: ScopeRole
    target_type: ScopeTargetType
    target_id: int
    granted_by: UserRefOut = Field(validation_alias="granted_by_user")
    granted_at: datetime
    expires_at: datetime | None
    removed_at: datetime | None


class AnnouncementPermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user: UserRefOut
    granted_by: UserRefOut = Field(validation_alias="granted_by_user")
    granted_at: datetime
    revoked_at: datetime | None


class UserRoleFilter(PageParams):
    role: Role | None = None
    user_id: int | None = None
    active_only: bool = True


class TrainerInvitationFilter(PageParams):
    status: TrainerInvitationStatus | None = None


class ScopeFilter(PageParams):
    user_id: int | None = None
    target_type: ScopeTargetType | None = None
    target_id: int | None = None
    active_only: bool = True
