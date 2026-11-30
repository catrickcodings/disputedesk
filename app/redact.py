"""PII redaction: hide personal data BEFORE any text is sent to the LLM (data minimisation).

Order matters: emails first (they can contain digits), then cards (long digit runs),
then phones, then sort codes, so a shorter pattern never eats part of a longer one.
"""

import re

# 13-19 digits, optionally separated by single spaces or dashes: "4111 1111 1111 1111",
# "4111-1111-1111-1111", "4111111111111111". (?<![\w.]) / (?![\w.]) stop us matching
# inside ids like T00463 or amounts like 1250.00.
CARD = re.compile(r"(?<![\w.])(?:\d[ -]?){12,18}\d(?![\w.])")

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# UK numbers: 0 + 10 digits ("07700 900003", "020 7946 0000") or +44 + 10 digits
# ("+44 7700 900003"), with optional spaces/dashes between digits.
PHONE = re.compile(r"(?<![\w+])(?:\+44[\s-]?|0)(?:\d[\s-]?){9}\d(?!\w)")

# Sort code: 12-34-56 (dashes required, to avoid matching random 6-digit numbers).
SORT_CODE = re.compile(r"(?<!\d)\d{2}-\d{2}-\d{2}(?!\d)")

PATTERNS = [
    (EMAIL, "[EMAIL]"),
    (CARD, "[CARD]"),
    (PHONE, "[PHONE]"),
    (SORT_CODE, "[SORT_CODE]"),
]


def redact(text: str) -> str:
    """Replace card numbers, emails, UK phone numbers and sort codes with placeholders."""
    for pattern, placeholder in PATTERNS:
        text = pattern.sub(placeholder, text)
    return text
