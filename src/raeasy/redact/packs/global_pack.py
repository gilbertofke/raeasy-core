"""Global recognizer pack. Standard library only.

Covers formats common in the United States, the United Kingdom, Europe and
Australia. Order matters: when two matches tie, the earlier one wins.
"""

from __future__ import annotations

import re
from typing import List

from raeasy.redact.engine import RegexRecognizer

# ---- validators -------------------------------------------------------------


def _luhn_ok(digits: str) -> bool:
    total = 0
    for index, char in enumerate(reversed(digits)):
        number = int(char)
        if index % 2 == 1:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def _card_ok(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    return 13 <= len(digits) <= 19 and _luhn_ok(digits)


def _iban_ok(value: str) -> bool:
    compact = value.replace(" ", "")
    if not 15 <= len(compact) <= 34:
        return False
    moved = compact[4:] + compact[:4]
    number = "".join(str(int(char, 36)) for char in moved)
    return int(number) % 97 == 1


def _ssn_ok(value: str) -> bool:
    digits = value.replace("-", "")
    if len(digits) != 9 or not digits.isdigit():
        return False
    area, group, serial = digits[:3], digits[3:5], digits[5:]
    if area in ("000", "666") or area.startswith("9"):
        return False
    return group != "00" and serial != "0000"


_NI_BAD_PREFIXES = {"BG", "GB", "NK", "KN", "TN", "NT", "ZZ"}


def _ni_ok(value: str) -> bool:
    return value.replace(" ", "")[:2] not in _NI_BAD_PREFIXES


def _phone_ok(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    if not 9 <= len(digits) <= 15:
        return False
    if value.startswith(("+", "00")) or "(" in value:
        return True
    return 10 <= len(digits) <= 11


_NOT_NAMES = {
    "the", "a", "an", "our", "your", "my", "great", "happy", "sorry", "not",
    "just", "here", "there", "so", "very",
    "team", "everyone", "all", "guys", "folks", "head", "vp", "sales", "founder",
    "director", "chief", "finance", "revenue", "customer", "support", "marketing",
    "operations",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
}


def _name_ok(value: str) -> bool:
    return value.split()[0].lower() not in _NOT_NAMES


# ---- patterns ---------------------------------------------------------------

_EMAIL = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

_PHONE = (
    r"(?<![\w$£€])(?:\+|00)?\(?\d{1,4}\)?"
    r"(?:[\s.-]?\(?\d{1,4}\)?){2,5}(?!\d)"
)

_SSN_FORMATTED = r"(?<![\w-])\d{3}-\d{2}-\d{4}(?![\w-])"
_SSN_CUED = (
    r"(?i:\b(?:ssn|social\s+security(?:\s+(?:number|no\.?))?)\s*(?:is|:|#)?\s*)"
    r"(\d{9})(?!\d)"
)

_NI = (
    r"\b[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z]\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b"
)

_CARD = r"(?<![\d$£€])(?:\d[ -]?){12,18}\d(?!\d)"

_IBAN = r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b"

_DOB = (
    r"(?i:\b(?:born(?:\s+on)?|date\s+of\s+birth|d\.?o\.?b\.?)\s*(?:is|was)?\s*[:\-]?\s*)"
    r"(\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}"
    r"|\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9},?\s+\d{4}"
    r"|[A-Za-z]{3,9}\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})"
)

_WORD = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:['’-][^\W\d_]+)*"
_NAME = (
    r"(?i:\b(?:this\s+is|my\s+name\s+is|i\s+am|i['’]m|speaking\s+with|talking\s+to)\s+)"
    r"((?:(?:Dr|Mr|Mrs|Ms|Mx|Prof)\.?\s+)?" + _WORD + r"(?:\s+" + _WORD + r"){0,2})"
)

_NAME_CONTEXT = (
    r"(?i:\b(?:(?:hi|hello|hey|thanks|thank\s+you|dear|cc|ask|loop\s+in|talk\s+to"
    r"|spoke\s+(?:with|to)|send(?:\s+it)?\s+to|my\s+colleague),?\s+"
    r"|our\s+(?:cfo|ceo|cto|coo|cmo)\s*,\s+))"
    r"((?:(?:Dr|Mr|Mrs|Ms|Mx|Prof)\.?\s+)?" + _WORD + r"(?:\s+" + _WORD + r"){0,2})"
)


_DIGIT_WORD = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)"
_SPOKEN_PHONE = (
    r"(?i:\b" + _DIGIT_WORD + r"(?:[\s,-]+" + _DIGIT_WORD + r"){6,16}\b)"
)


def global_pack() -> List[RegexRecognizer]:
    return [
        RegexRecognizer("EMAIL", _EMAIL),
        RegexRecognizer("SSN", _SSN_FORMATTED, validator=_ssn_ok),
        RegexRecognizer("SSN", _SSN_CUED, group=1, validator=_ssn_ok),
        RegexRecognizer("NATIONAL_INSURANCE", _NI, validator=_ni_ok),
        RegexRecognizer("CARD", _CARD, validator=_card_ok),
        RegexRecognizer("IBAN", _IBAN, validator=_iban_ok),
        RegexRecognizer("PHONE", _PHONE, validator=_phone_ok),
        RegexRecognizer("PHONE", _SPOKEN_PHONE),
        RegexRecognizer("DATE_OF_BIRTH", _DOB, group=1),
        RegexRecognizer("PERSON", _NAME, group=1, validator=_name_ok),
        RegexRecognizer("PERSON", _NAME_CONTEXT, group=1, validator=_name_ok),
    ]
