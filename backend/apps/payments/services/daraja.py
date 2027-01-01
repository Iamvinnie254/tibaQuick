import base64
from datetime import datetime
from decimal import Decimal
import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone


class DarajaError(Exception):
    pass


def normalize_phone(value):
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif len(digits) == 9 and digits[0] in "17":
        digits = "254" + digits
    if len(digits) != 12 or not digits.startswith(("2547", "2541")):
        raise ValueError("Enter a valid Kenyan mobile number.")
    return digits


def _base_url():
    if settings.MPESA_ENVIRONMENT not in {"sandbox", "production"}:
        raise DarajaError("M-Pesa environment must be configured as sandbox or production.")
    return "https://sandbox.safaricom.co.ke" if settings.MPESA_ENVIRONMENT == "sandbox" else "https://api.safaricom.co.ke"


def _config():
    values = [settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET, settings.MPESA_SHORTCODE, settings.MPESA_PASSKEY, settings.MPESA_CALLBACK_URL]
    if not all(values):
        raise DarajaError("M-Pesa Daraja credentials and callback URL are not fully configured.")


def access_token():
    _config()
    token = cache.get("daraja_access_token")
    if token:
        return token
    credentials = base64.b64encode(f"{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}".encode()).decode()
    try:
        response = requests.get(f"{_base_url()}/oauth/v1/generate?grant_type=client_credentials", headers={"Authorization": f"Basic {credentials}"}, timeout=settings.MPESA_TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
        token = data["access_token"]
        cache.set("daraja_access_token", token, max(1, int(data.get("expires_in", 3599)) - 60))
        return token
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise DarajaError("Unable to authenticate with M-Pesa Daraja.") from exc


def stk_push(payment):
    _config()
    timestamp = timezone.now().astimezone().strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}".encode()).decode()
    body = {"BusinessShortCode": settings.MPESA_SHORTCODE, "Password": password, "Timestamp": timestamp, "TransactionType": settings.MPESA_TRANSACTION_TYPE,
            "Amount": int(Decimal(payment.amount).quantize(Decimal("1"))), "PartyA": payment.phone_number, "PartyB": settings.MPESA_SHORTCODE, "PhoneNumber": payment.phone_number,
            "CallBackURL": settings.MPESA_CALLBACK_URL, "AccountReference": f"{settings.MPESA_ACCOUNT_REFERENCE_PREFIX}-{payment.order.order_number}"[:12], "TransactionDesc": f"TibaQuick order {payment.order.order_number}"[:20]}
    try:
        response = requests.post(f"{_base_url()}/mpesa/stkpush/v1/processrequest", json=body, headers={"Authorization": f"Bearer {access_token()}"}, timeout=settings.MPESA_TIMEOUT_SECONDS)
        response.raise_for_status()
        return body, response.json()
    except requests.RequestException as exc:
        raise DarajaError("M-Pesa payment request failed; check payment status before retrying.") from exc
