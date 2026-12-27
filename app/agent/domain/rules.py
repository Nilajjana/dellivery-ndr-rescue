"""Pure domain logic: constants, PII hashing, and date/slot rules."""
from datetime import datetime, timedelta, timezone
import hashlib

IST = timezone(timedelta(hours=5, minutes=30))

SUPPORTED_REASONS = {
    "CUSTOMER_NOT_REACHABLE",
    "FUTURE_DELIVERY_REQUESTED",
    "CUSTOMER_REFUSED",
    "COD_NOT_READY,",
}


def hash_phone(phone: str) -> str:
    return hashlib.sha256(phone.encode()).hexdigest()


def is_sunday(date) -> bool:
    return date.weekday() == 6


def compute_slot_date(day_offset: int):
    """Return (slot_date, is_sunday) for a given day offset from now (IST)."""
    day = datetime.now(IST).date() + timedelta(days=day_offset)
    return day, is_sunday(day)
