from datetime import datetime
from pydantic import BaseModel, ConfigDict

from app.models.enums import AIRequestType


class AIRequestCreate(BaseModel):
    type: AIRequestType  


class AIRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: AIRequestType
    requested_at: datetime
    result: str  


class AIQuotaOut(BaseModel):
    used_today: int
    limit: int
    resets_at: datetime