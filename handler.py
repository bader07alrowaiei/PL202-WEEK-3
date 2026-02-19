from __future__ import annotations
from typing import Any, Dict, List, Optional
import re


ALLOWED_TYPES = {"USER_SIGNUP", "PAYMENT", "FILE_UPLOAD"}


def _err(*msgs: str) -> Dict[str, Any]:
    return {
        "status": "error",
        "message": "Event rejected",
        "data": None,
        "errors": list(msgs),
    }


def _ok(message: str, data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "status": "ok",
        "message": message,
        "data": data,
        "errors": [],
    }


def _is_email(value: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value))


def handler(event: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if not isinstance(event, dict):
        return _err("Event must be a dictionary")

    if "type" not in event:
        return _err("Missing 'type' field")

    event_type = event["type"]

    if event_type not in ALLOWED_TYPES:
        return _err(f"Unsupported event type: {event_type}")

    if event_type == "USER_SIGNUP":
        return handle_user_signup(event)

    if event_type == "PAYMENT":
        return handle_payment(event)

    if event_type == "FILE_UPLOAD":
        return handle_file_upload(event)

    return _err("Unhandled event type")


def handle_user_signup(event: Dict[str, Any]) -> Dict[str, Any]:
    errors: List[str] = []

    required = ["user_id", "email", "plan"]
    for field in required:
        if field not in event:
            errors.append(f"Missing field: {field}")

    if errors:
        return _err(*errors)

    user_id = event["user_id"]
    email = event["email"]
    plan = event["plan"]

    if not isinstance(user_id, int):
        errors.append("user_id must be an integer")

    if not isinstance(email, str):
        errors.append("email must be a string")
    elif not _is_email(email):
        errors.append("Invalid email format")

    if not isinstance(plan, str):
        errors.append("plan must be a string")
    elif plan.lower() not in {"free", "pro", "edu"}:
        errors.append("plan must be one of: free, pro, edu")

    if errors:
        return _err(*errors)

    email = email.lower()
    plan = plan.lower()

    data = {
        "user_id": user_id,
        "email": email,
        "plan": plan,
        "welcome_email_subject": f"Welcome to the {plan} plan!",
    }

    return _ok("Signup processed", data)


def handle_payment(event: Dict[str, Any]) -> Dict[str, Any]:
    errors: List[str] = []

    required = ["payment_id", "user_id", "amount", "currency"]
    for field in required:
        if field not in event:
            errors.append(f"Missing field: {field}")

    if errors:
        return _err(*errors)

    payment_id = event["payment_id"]
    user_id = event["user_id"]
    amount = event["amount"]
    currency = event["currency"]

    if not isinstance(payment_id, str):
        errors.append("payment_id must be a string")

    if not isinstance(user_id, int):
        errors.append("user_id must be an integer")

    if not isinstance(amount, (int, float)):
        errors.append("amount must be a number")
    elif amount <= 0:
        errors.append("amount must be greater than 0")

    if not isinstance(currency, str):
        errors.append("currency must be a string")
    elif currency.upper() not in {"BHD", "USD", "EUR"}:
        errors.append("currency must be one of: BHD, USD, EUR")

    if errors:
        return _err(*errors)

    amount = round(float(amount), 3)
    currency = currency.upper()

    fee = round(amount * 0.02, 3)
    net_amount = round(amount - fee, 3)

    data = {
        "payment_id": payment_id,
        "user_id": user_id,
        "amount": amount,
        "currency": currency,
        "fee": fee,
        "net_amount": net_amount,
    }

    return _ok("Payment processed", data)


def handle_file_upload(event: Dict[str, Any]) -> Dict[str, Any]:
    errors: List[str] = []

    required = ["file_name", "size_bytes", "bucket", "uploader"]
    for field in required:
        if field not in event:
            errors.append(f"Missing field: {field}")

    if errors:
        return _err(*errors)

    file_name = event["file_name"]
    size_bytes = event["size_bytes"]
    bucket = event["bucket"]
    uploader = event["uploader"]

    if not isinstance(file_name, str):
        errors.append("file_name must be a string")

    if not isinstance(size_bytes, int):
        errors.append("size_bytes must be an integer")
    elif size_bytes < 0:
        errors.append("size_bytes must be >= 0")

    if not isinstance(bucket, str):
        errors.append("bucket must be a string")

    if not isinstance(uploader, str):
        errors.append("uploader must be a string")
    elif not _is_email(uploader):
        errors.append("Invalid uploader email")

    if errors:
        return _err(*errors)

    file_name = file_name.strip()
    bucket = bucket.lower()
    uploader = uploader.lower()

    if size_bytes < 1_000_000:
        storage_class = "STANDARD"
    elif size_bytes < 50_000_000:
        storage_class = "STANDARD_IA"
    else:
        storage_class = "GLACIER"

    data = {
        "file_name": file_name,
        "size_bytes": size_bytes,
        "bucket": bucket,
        "uploader": uploader,
        "storage_class": storage_class,
    }

    return _ok("Upload processed", data)
