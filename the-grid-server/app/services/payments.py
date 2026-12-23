import logging
import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core import sslcommerz
from app.models import Contest, Notification, Payment, Registration, User
from app.models.enums import (
    ContestPaymentMethod, NotificationItemType, NotificationKind, NotificationType, PaymentMethod, PaymentStatus,
    RegistrationPaymentStatus, RegistrationStatus,
)
from app.schemas.payments import PaymentInitOut, SSLCommerzCallback
from app.services.registrations import can_manage_item


logger = logging.getLogger(__name__)


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _forbidden() -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, "You don't have permission to do this")


def _lock_registration(db: Session, registration_id: int) -> Registration:
    # Every change of a payment locks its registration first, so nobody is marked paid twice.
    registration = db.get(Registration, registration_id, with_for_update=True, populate_existing=True)
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Registration not found")
    return registration


def _get_payable_contest(db: Session, registration: Registration, method: ContestPaymentMethod) -> Contest:
    """The contest to pay for. Raises unless the registration can be paid with this method now."""
    if registration.payment_status is None:
        raise _conflict("This registration is free")
    if registration.payment_status == RegistrationPaymentStatus.PAID:
        raise _conflict("This registration is already paid")
    if registration.status != RegistrationStatus.REGISTERED:
        raise _conflict(f"This registration is {registration.status.value.lower()}")
    contest = db.get(Contest, registration.item_id)
    if contest.payment_method not in (method, ContestPaymentMethod.HYBRID):
        raise _conflict(f"This contest doesn't take {method.value.lower()} payments")
    return contest


def _notify_paid(db: Session, registration: Registration, contest: Contest) -> None:
    db.add(Notification(
        recipient_id=registration.student_id,
        kind=NotificationKind.PERSONAL,
        type=NotificationType.PAYMENT_RECEIVED,
        item_type=NotificationItemType.CONTEST,
        item_id=contest.id,
        message=f"Your payment for {contest.title} was received",
    ))


# Online

def start_online_payment(db: Session, registration_id: int, user: User) -> PaymentInitOut:
    if not settings.sslcommerz_store_id or not settings.sslcommerz_store_password:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Online payment isn't set up yet")
    registration = _lock_registration(db, registration_id)
    if registration.student_id != user.id:
        raise _forbidden()
    contest = _get_payable_contest(db, registration, ContestPaymentMethod.ONLINE)
    if contest.end_time <= datetime.now(timezone.utc):
        raise _conflict("This contest is over")

    payment = Payment(
        registration_id=registration.id,
        amount=contest.amount,
        method=PaymentMethod.ONLINE,
        # There is no PENDING status. An abandoned payment counts as failed, so it starts that way.
        status=PaymentStatus.FAILED,
        gateway="SSLCommerz",
        transaction_id=secrets.token_hex(12),  # SSLCommerz allows at most 30 characters
    )
    db.add(payment)
    db.commit()  # before calling SSLCommerz: it saves the payment and releases the lock
    try:
        url = sslcommerz.create_session(payment.transaction_id, payment.amount, contest.title, user)
    except sslcommerz.GatewayError as e:
        logger.error("SSLCommerz session failed for %s: %s", payment.transaction_id, e)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The payment gateway isn't responding. Try again.")
    return PaymentInitOut(gateway_url=url, transaction_id=payment.transaction_id)


def handle_ipn(db: Session, callback: SSLCommerzCallback) -> None:
    """Anyone can call this, so nothing in the callback is trusted: SSLCommerz confirms it by val_id."""
    payment = db.scalar(select(Payment).where(Payment.transaction_id == callback.tran_id))
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown transaction")
    if callback.val_id is None or payment.status != PaymentStatus.FAILED:
        return  # a failed payment has no val_id, and the same IPN can arrive more than once

    try:
        is_valid = sslcommerz.is_valid_payment(callback.val_id, payment.transaction_id, payment.amount)
    except sslcommerz.GatewayError as e:
        logger.error("SSLCommerz validation failed for %s: %s", payment.transaction_id, e)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not validate the payment")
    if not is_valid:
        logger.warning("Rejected an invalid IPN for %s", payment.transaction_id)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The payment is not valid")

    registration = _lock_registration(db, payment.registration_id)
    db.refresh(payment)
    if payment.status != PaymentStatus.FAILED:  # the same IPN was handled while this one was validating
        return
    if (
        registration.payment_status == RegistrationPaymentStatus.PAID
        or registration.status == RegistrationStatus.CANCELLED
    ):
        # The money has arrived, so record it anyway. Refunds are made by hand.
        logger.warning(
            "Payment %s needs a refund: registration %s was already paid or cancelled",
            payment.transaction_id, registration.id,
        )
    payment.status = PaymentStatus.SUCCESS
    payment.paid_at = datetime.now(timezone.utc)
    registration.payment_status = RegistrationPaymentStatus.PAID
    _notify_paid(db, registration, db.get(Contest, registration.item_id))
    db.commit()


# By hand

def mark_offline_payment(db: Session, registration_id: int, by: User) -> Payment:
    registration = _lock_registration(db, registration_id)
    if not can_manage_item(db, by, registration.item_type, registration.item_id):
        raise _forbidden()
    contest = _get_payable_contest(db, registration, ContestPaymentMethod.OFFLINE)
    now = datetime.now(timezone.utc)
    if contest.payment_deadline <= now:
        raise _conflict("The payment deadline has passed. Extend it first.")

    payment = Payment(
        registration_id=registration.id,
        amount=contest.amount,
        method=PaymentMethod.OFFLINE,
        status=PaymentStatus.SUCCESS,
        paid_at=now,
        marked_by=by.id,
    )
    db.add(payment)
    registration.payment_status = RegistrationPaymentStatus.PAID
    _notify_paid(db, registration, contest)
    db.commit()
    db.refresh(payment)
    return payment


def undo_payment(db: Session, payment_id: int, by: User) -> Payment:
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    registration = _lock_registration(db, payment.registration_id)
    db.refresh(payment)
    if not can_manage_item(db, by, registration.item_type, registration.item_id):
        raise _forbidden()
    if payment.status != PaymentStatus.SUCCESS:
        raise _conflict(f"This payment is {payment.status.value.lower()}")

    payment.status = PaymentStatus.UNDONE
    payment.undone_by = by.id
    payment.undone_at = datetime.now(timezone.utc)
    # A Student who paid twice is still paid after one payment is undone.
    if not db.scalar(select(Payment.id).where(
        Payment.registration_id == registration.id,
        Payment.id != payment.id,
        Payment.status == PaymentStatus.SUCCESS,
    )):
        registration.payment_status = RegistrationPaymentStatus.UNPAID
    db.commit()
    db.refresh(payment)
    return payment
