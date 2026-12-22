from datetime import datetime

from pydantic import AliasPath, AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.models.enums import AuditAction
from app.schemas.common import PageParams, UserRefOut


class MentionSearchItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    profile_picture: str
    student_id: str | None = Field(None, validation_alias=AliasPath("student_profile", "student_id"))


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor: UserRefOut
    action: AuditAction
    entity_type: str
    entity_id: int
    details: dict | list | None
    created_at: datetime


class AuditLogFilter(PageParams):
    actor_id: int | None = None
    entity_type: str | None = Field(None, max_length=50)
    entity_id: int | None = None
    action: AuditAction | None = None
    since: AwareDatetime | None = None
    until: AwareDatetime | None = None

    @model_validator(mode="after")
    def check_range(self):
        if self.since and self.until and self.since >= self.until:
            raise ValueError("since must be before until")
        return self