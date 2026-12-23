from typing import Annotated, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Form, status
from fastapi.responses import RedirectResponse

from app.config import settings
from app.core.dependencies import CurrentUser, DbSession
from app.schemas.common import MessageOut
from app.schemas.payments import PaymentInitOut, PaymentOut, SSLCommerzCallback
from app.services import payments as payments_service

router = APIRouter(tags=["payments"])


@router.post("/registrations/{registration_id}/pay", response_model=PaymentInitOut)
def start_online_payment(registration_id: int, user: CurrentUser, db: DbSession):
    """Send the browser to `gateway_url`."""
    return payments_service.start_online_payment(db, registration_id, user)


@router.post("/payments/sslcommerz/ipn", response_model=MessageOut)
def sslcommerz_ipn(callback: Annotated[SSLCommerzCallback, Form()], db: DbSession):
    """Called by SSLCommerz's server. The only place an online payment is marked as paid."""
    payments_service.handle_ipn(db, callback)
    return MessageOut(detail="Received")


@router.post("/payments/sslcommerz/{result}", response_class=RedirectResponse, status_code=status.HTTP_303_SEE_OTHER)
def sslcommerz_redirect(
    result: Literal["success", "fail", "cancel"], callback: Annotated[SSLCommerzCallback, Form()],
):
    """SSLCommerz sends the browser here. It only shows the result, because anyone can open this URL."""
    query = urlencode({"transaction_id": callback.tran_id})
    # 303 turns the POST into a GET.
    return RedirectResponse(f"{settings.client_origin}/payments/{result}?{query}", status.HTTP_303_SEE_OTHER)


@router.post(
    "/registrations/{registration_id}/payments/offline",
    response_model=PaymentOut,
    status_code=status.HTTP_201_CREATED,
)
def mark_offline_payment(registration_id: int, by: CurrentUser, db: DbSession):
    return payments_service.mark_offline_payment(db, registration_id, by)


@router.post("/payments/{payment_id}/undo", response_model=PaymentOut)
def undo_payment(payment_id: int, by: CurrentUser, db: DbSession):
    return payments_service.undo_payment(db, payment_id, by)
