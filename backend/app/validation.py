"""Check a value before it is used, whatever it came from.

Values arrive from the person's device, from a document reader, and later
from an AI model. None of them is trusted: each value must have the right
type and shape for its question, or it is dropped and the person is asked.
"""

import re
from datetime import date

from .questions import OLDEST_PASS_YEAR, SESSION_YEAR
from .parsing import parse_phone, parse_pin

DEVANAGARI = re.compile(r"[ऀ-ॿ]")

ENGLISH_ONLY_ERROR = {
    "en": "The official form is in English. Please write this in English letters.",
    "hi": "आधिकारिक फ़ॉर्म अंग्रेज़ी में है। कृपया इसे अंग्रेज़ी अक्षरों में लिखें।",
}
INVALID_ERROR = {
    "en": "This answer does not look right. Please answer the question again.",
    "hi": "यह जवाब सही नहीं लग रहा। कृपया सवाल का फिर से जवाब दें।",
}

_CHOICES = {
    "yesno3": {"yes", "no", "not_sure"},
    "yesno": {"yes", "no"},
    "gender": {"female", "male", "other"},
    "category": {"sc", "st", "obc", "ebc", "dnt", "general"},
}


def _int(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def clean_value(qtype: str, value, today: date):
    """Return the value in its standard form, or None if it is not valid."""
    if value is None:
        return None
    if qtype == "amount":
        n = _int(value)
        return n if n is not None and 0 <= n <= 1_000_000_000 else None
    if qtype == "date":
        try:
            d = date.fromisoformat(str(value))
        except ValueError:
            return None
        return d.isoformat() if 1900 <= d.year and d <= today else None
    if qtype in ("name", "text"):
        if not isinstance(value, str):
            return None
        s = " ".join(value.split())
        limit = 60 if qtype == "name" else 200
        if not 1 <= len(s) <= limit:
            return None
        if qtype == "name" and re.search(r"\d", s):
            return None
        return s
    if qtype == "phone":
        return parse_phone(str(value)) if isinstance(value, (str, int)) else None
    if qtype == "pin":
        return parse_pin(str(value)) if isinstance(value, (str, int)) else None
    if qtype in _CHOICES:
        return value if value in _CHOICES[qtype] else None
    if qtype == "year":
        n = _int(value)
        return n if n is not None and 1 <= n <= 5 else None
    if qtype == "pass_year":
        n = _int(value)
        return n if n is not None and OLDEST_PASS_YEAR <= n <= SESSION_YEAR else None
    if qtype == "count":
        n = _int(value)
        return n if n is not None and 0 <= n <= 20 else None
    return None


def needs_english(qtype: str, value) -> bool:
    """Official forms are in English: names and text must be in English letters."""
    return qtype in ("name", "text") and isinstance(value, str) and bool(DEVANAGARI.search(value))
