import re

EMAIL_REGEX = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


def is_valid_email(email):
    if not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def is_valid_phone(phone):
    if not isinstance(phone, str):
        return False
    cleaned = phone.strip()
    return cleaned.isdigit() and 1 <= len(cleaned) <= 10


def is_non_numeric_text(value):
    if not isinstance(value, str):
        return False
    cleaned = value.strip()
    if not cleaned:
        return False
    return not cleaned.isdigit()
