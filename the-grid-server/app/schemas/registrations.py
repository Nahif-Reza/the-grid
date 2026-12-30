from datetime import datetime
from typing import Annotated

from pydantic import AliasPath, BaseModel, ConfigDict, Field, model_validator

from app.models.enums import FormFieldType, RegistrationFormItemType, RegistrationPaymentStatus, RegistrationStatus
from app.schemas.common import PageParams, UserRefOut
from app.schemas.payments import PaymentOut


class FormFieldCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    label: str = Field(min_length=1, max_length=200)
    field_type: FormFieldType
    options: list[Annotated[str, Field(min_length=1, max_length=100)]] | None = None 
    is_required: bool = False 

    @model_validator(mode="after")
    def check_options(self):
        if self.field_type == FormFieldType.SELECTION:
            if not self.options or len(self.options) < 2:
                raise ValueError("A SELECTION field needs at least 2 options")
            if len(set(self.options)) != len(self.options):
                raise ValueError("Options must be unique")
        elif self.options is not None:
            raise ValueError("Only SELECTION fields have options")
        return self


class RegistrationFormCreate(BaseModel):
    fields: list[FormFieldCreate] = Field(default=[], max_length=30)

    @model_validator(mode="after")
    def unique_labels(self):
        labels = [f.label.lower() for f in self.fields]
        if len(set(labels)) != len(labels):
            raise ValueError("Field labels must be unique")
        return self 


class FormFieldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    field_type: FormFieldType
    options: list[str] | None
    is_required: bool
    position: int


class RegistrationFormOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_type: RegistrationFormItemType
    item_id: int
    is_published: bool
    fields: list[FormFieldOut]


class RegistrationAnswerCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    field_id: int
    value: str | None = Field(None, max_length=2000)


class RegistrationCreate(BaseModel):
    answers: list[RegistrationAnswerCreate] = []

    @model_validator(mode="after")
    def one_answer_per_field(self):
        ids = [a.field_id for a in self.answers]
        if len(set(ids)) != len(ids):
            raise ValueError("Each field can be answered only once")
        return self


class RegistrationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    item_type: RegistrationFormItemType
    item_id: int 
    status: RegistrationStatus
    payment_status: RegistrationPaymentStatus | None  # None for free contests and seminars
    registered_at: datetime
    cancelled_at: datetime | None


class RegistrationAnswerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    field_id: int
    label: str = Field(validation_alias=AliasPath("field", "label"))
    field_type: FormFieldType = Field(validation_alias=AliasPath("field", "field_type"))
    value: str | None


class RegistrationAdminOut(RegistrationOut):
    student: UserRefOut
    student_id: str = Field(validation_alias=AliasPath("student", "student_profile", "student_id"))
    answers: list[RegistrationAnswerOut]
    payments: list[PaymentOut]


class RegistrationFilter(PageParams):
    student_id: str | None = Field(None, max_length=20)
    status: RegistrationStatus | None = None
    payment_status: RegistrationPaymentStatus | None = None


class MyRegistrationFilter(PageParams):
    item_type: RegistrationFormItemType | None = None
