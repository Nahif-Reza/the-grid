from decimal import Decimal

import requests

from app.config import settings
from app.models import User


_BASE_URL = f"https://{'sandbox' if settings.sslcommerz_sandbox else 'securepay'}.sslcommerz.com"
_TIMEOUT = 15  # seconds


class GatewayError(Exception):
    """The message is logged, so never put a request error's text in it: that has the store password."""


def _json(response: requests.Response) -> dict:
    response.raise_for_status()
    return response.json()


def create_session(transaction_id: str, amount: Decimal, product_name: str, customer: User) -> str:
    """Start a payment. Returns the SSLCommerz page to send the browser to."""
    callback_url = f"{settings.server_url}/payments/sslcommerz"
    try:
        data = _json(requests.post(f"{_BASE_URL}/gwprocess/v4/api.php", timeout=_TIMEOUT, data={
            "store_id": settings.sslcommerz_store_id,
            "store_passwd": settings.sslcommerz_store_password,
            "tran_id": transaction_id,
            "total_amount": str(amount),
            "currency": "BDT",
            "success_url": f"{callback_url}/success",
            "fail_url": f"{callback_url}/fail",
            "cancel_url": f"{callback_url}/cancel",
            "ipn_url": f"{callback_url}/ipn",
            # SSLCommerz requires every field below, including the ones we don't collect.
            "cus_name": customer.name,
            "cus_email": customer.email,
            "cus_phone": customer.phone_number or "N/A",
            "cus_add1": "N/A",
            "cus_city": "N/A",
            "cus_country": "Bangladesh",
            "shipping_method": "NO",
            "num_of_item": 1,
            "product_name": product_name,
            "product_category": "Contest fee",
            "product_profile": "non-physical-goods",
        }))
    except (requests.RequestException, ValueError) as e:
        raise GatewayError(type(e).__name__) from e
    if data.get("status") != "SUCCESS" or not data.get("GatewayPageURL"):
        raise GatewayError(data.get("failedreason") or "SSLCommerz refused the payment session")
    return data["GatewayPageURL"]


def is_valid_payment(val_id: str, transaction_id: str, amount: Decimal) -> bool:
    """Ask SSLCommerz itself whether this transaction was paid in full."""
    try:
        data = _json(requests.get(f"{_BASE_URL}/validator/api/validationserverAPI.php", timeout=_TIMEOUT, params={
            "val_id": val_id,
            "store_id": settings.sslcommerz_store_id,
            "store_passwd": settings.sslcommerz_store_password,
            "format": "json",
        }))
        return (
            data.get("status") in ("VALID", "VALIDATED")  # VALIDATED: already checked once before
            and data.get("tran_id") == transaction_id
            and Decimal(data["amount"]) == amount
        )
    except (requests.RequestException, ValueError, KeyError, ArithmeticError) as e:
        raise GatewayError(type(e).__name__) from e
