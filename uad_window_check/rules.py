"""Window dates read from Freddie Mac Bulletin 2026-J and Fannie Mae LL-2026-08 (both dated 2026-09-30); all dates inclusive."""
import datetime
import string
from typing import Optional

MANDATE = datetime.date(2026, 11, 2)
EXCEPTION_END = datetime.date(2027, 2, 28)
REDUCED_START = datetime.date(2027, 3, 1)
REDUCED_END = datetime.date(2027, 5, 19)
RESUBMISSION_START = datetime.date(2027, 5, 20)
RESUBMISSION_END = datetime.date(2027, 6, 27)
RETIRED = datetime.date(2027, 6, 28)
SCORES = {"fannie": "999", "freddie": "99"}
WINDOWS = ("before-mandate", "exception-window", "reduced-window", "resubmission-window", "uad-3.6-only")
RELIEF_TEXT = "no appraised-value representation and warranty relief"


def window_of(day: datetime.date) -> str:
    if day < MANDATE:
        return WINDOWS[0]
    if day <= EXCEPTION_END:
        return WINDOWS[1]
    if day <= REDUCED_END:
        return WINDOWS[2]
    if day <= RESUBMISSION_END:
        return WINDOWS[3]
    return WINDOWS[4]


def parse_date(text: str) -> Optional[datetime.date]:
    digits = text[:4] + text[5:7] + text[8:]
    if len(text) != 10 or text[4] != "-" or text[7] != "-" or not all(c in string.digits for c in digits):
        return None
    try:
        day = datetime.date(int(text[:4]), int(text[5:7]), int(text[8:]))
    except ValueError:
        return None
    return day if 2000 <= day.year <= 2090 else None
