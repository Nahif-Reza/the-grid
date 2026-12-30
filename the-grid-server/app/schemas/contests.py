from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ContestCategory, ContestFeeType, ContestJudge, ContestPaymentMethod, InternalContestType
from app.schemas.common import AwareFutureDatetime, HttpUrlStr, Money, PageParams, UserRefOut
from app.schemas.registrations import RegistrationFormCreate, RegistrationOut


class LinkItem(BaseModel):
    label: str = Field(min_length=1, max_length=100)
    url: HttpUrlStr


class InternalContestCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category: Literal["INTERNAL"]
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    cover_photo: str | None = None 
    internal_type: InternalContestType
    session_id: int | None = None 
    judge: ContestJudge
    link: HttpUrlStr
    password: str | None = Field(None, min_length=1, max_length=100)
    start_time: AwareDatetime
    end_time: AwareDatetime
    registration_deadline: AwareDatetime
    fee_type: ContestFeeType
    payment_method: ContestPaymentMethod | None = None 
    amount: Money | None = None 
    offline_payment_date: date | None = None 
    offline_payment_place: str | None = Field(None, min_length=1, max_length=200)
    payment_deadline: AwareDatetime | None = None
    registration_form: RegistrationFormCreate

    @model_validator(mode="after")
    def check_rules(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        if self.registration_deadline > self.start_time:
            raise ValueError("registration_deadline must be on or before start_time")
        if (self.internal_type == InternalContestType.SESSION_SPECIFIC) != (self.session_id is not None):
            raise ValueError("session_id is required for SESSION_SPECIFIC contests and not allowed otherwise")

        offline = (self.offline_payment_date, self.offline_payment_place, self.payment_deadline)
        if self.fee_type == ContestFeeType.FREE:
            if self.payment_method or self.amount or any(offline):
                raise ValueError("A free contest has no payment fields")
        else:
            if not (self.payment_method and self.amount):
                raise ValueError("A paid contest needs payment_method and amount")
            needs_offline = self.payment_method != ContestPaymentMethod.ONLINE
            if needs_offline and not all(offline):
                raise ValueError("OFFLINE and HYBRID contests need offline_payment_date, offline_payment_place and payment_deadline")
            if not needs_offline and any(offline):
                raise ValueError("An ONLINE contest has no offline payment fields")
        return self


class ExternalContestCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category: Literal["EXTERNAL"]
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    cover_photo: str | None = None
    host_university: str = Field(min_length=1, max_length=200)
    contest_date: date
    links: list[LinkItem] = Field(min_length=1)  # at least the organizer's website


ContestCreate = Annotated[
    InternalContestCreate | ExternalContestCreate,
    Field(discriminator="category"),
]


# The two update schemas share a route, so an unknown field is an error: ignoring it would hide
# a field of the other category, or a bad value.
class InternalContestUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(None, min_length=1, max_length=200)
    description: str = Field(None, min_length=1)
    judge: ContestJudge = None
    link: HttpUrlStr = None
    start_time: AwareDatetime = None
    end_time: AwareDatetime = None
    registration_deadline: AwareDatetime = None
    cover_photo: str | None = None
    password: str | None = Field(None, min_length=1, max_length=100)
    amount: Money | None = None
    offline_payment_date: date | None = None
    offline_payment_place: str | None = Field(None, min_length=1, max_length=200)


class PaymentDeadlineExtend(BaseModel):
    payment_deadline: AwareFutureDatetime


class ExternalContestUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(None, min_length=1, max_length=200)
    description: str = Field(None, min_length=1)
    host_university: str = Field(None, min_length=1, max_length=200)
    contest_date: date = None
    links: list[LinkItem] = Field(None, min_length=1)
    cover_photo: str | None = None
    standings_link: HttpUrlStr | None = None
    problemset_link: HttpUrlStr | None = None
    editorial_link: HttpUrlStr | None = None


class ContestListItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: ContestCategory
    title: str
    cover_photo: str | None
    internal_type: InternalContestType | None
    judge: ContestJudge | None
    start_time: datetime | None
    contest_date: date | None
    fee_type: ContestFeeType | None
    host_university: str | None
    is_published: bool | None  # None for external contests


class ContestOut(ContestListItemOut):
    description: str
    session_id: int | None
    link: str | None
    end_time: datetime | None
    registration_deadline: datetime | None
    payment_method: ContestPaymentMethod | None
    amount: Decimal | None
    offline_payment_date: date | None
    offline_payment_place: str | None
    payment_deadline: datetime | None
    links: list[LinkItem] | None
    standings_link: str | None
    problemset_link: str | None
    editorial_link: str | None
    created_by: UserRefOut = Field(validation_alias="created_by_user")
    created_at: datetime
    updated_at: datetime
    registration_count: int = 0
    my_registration: RegistrationOut | None = None  # filled by the endpoint for the signed-in Student


class ContestAdminOut(ContestOut):
    password: str | None


class ContestStandingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rank: int
    student: UserRefOut
    handle: str | None = None  
    problems_solved: int
    penalty: int
    details: list | dict | None 
    synced_at: datetime


class ContestFilter(PageParams):
    category: ContestCategory | None = None
    internal_type: InternalContestType | None = None
    upcoming: bool | None = None
