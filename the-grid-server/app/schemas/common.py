from pydantic import BaseModel, ConfigDict, Field, AfterValidator, HttpUrl, PlainSerializer, AfterValidator, AwareDatetime
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated 


def _in_future(value: datetime) -> datetime:
    if value <= datetime.now(timezone.utc):
        raise ValueError("must be in the future")
    return value

HttpUrlStr = Annotated[HttpUrl, AfterValidator(str), PlainSerializer(str, return_type=str)]

Money = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]

AwareFutureDatetime = Annotated[AwareDatetime, AfterValidator(_in_future)]

class Page[T](BaseModel):
    items: list[T]
    total: int 
    page: int 
    size: int 


class PageParams(BaseModel):
    # Read this and every filter built on it with Annotated[X, Query()], not Depends():
    # with Depends(), an error from a model_validator becomes a 500 instead of a 422.
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size 


class UserRefOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int 
    name: str 
    profile_picture: str 


class MessageOut(BaseModel):
    detail: str 


