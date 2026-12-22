from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import PaymentMethod, PaymentStatus
from app.schemas.common import UserRefOut


class PaymentInitOut(BaseModel):
    gateway_url: str
    transaction_id: str 


class SSLCommerzCallback(BaseModel):
    tran_id: str = Field(min_length=1, max_length=100)
    status: str
    val_id: str | None = None 
    amount: Decimal | None = None 
    currency: str | None = None 
    card_type: str | None = None 
    bank_tran_id: str | None = None 


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    registration_id: int 
    amount: Decimal
    method: PaymentMethod
    status: PaymentStatus
    gateway: str | None
    transaction_id: str | None 
    paid_at: datetime | None
    marked_by: UserRefOut | None = Field(validation_alias="marked_by_user")  
    undone_by: UserRefOut | None = Field(validation_alias="undone_by_user")
    undone_at: datetime | None