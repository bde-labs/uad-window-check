import string
from typing import Dict, List, NamedTuple

from .model import COLUMNS
from .rules import MANDATE, RELIEF_TEXT, SCORES, WINDOWS, parse_date, window_of

ID_CHARS = string.ascii_letters + string.digits + "_-"


class Result(NamedTuple):
    number: int
    row_id: str
    window: str
    verdict: str
    reason: str


def valid_id(text: str) -> bool:
    return 1 <= len(text) <= 20 and all(c in ID_CHARS for c in text)


def shown_id(header: List[str], cells: List[str]) -> str:
    index = header.index("row_id") if "row_id" in header else len(cells)
    return cells[index] if index < len(cells) and valid_id(cells[index]) else "-"


def problems_of(header: List[str], cells: List[str]) -> List[str]:
    out = ["missing-column: the column %s is missing" % c for c in COLUMNS if c not in header]
    if out:
        return out
    if len(cells) != len(header):
        return ["bad-row: the row has %d cells but the header has %d" % (len(cells), len(header))]
    row = dict(zip(header, cells))
    if not valid_id(row["row_id"]):
        out.append("bad-row-id: row_id must be 1 to 20 letters, digits, - or _")
    if row["gse"] not in SCORES:
        out.append("bad-gse: gse must be fannie or freddie")
    for name in ("first_ucdp_date", "submission_date"):
        if parse_date(row[name]) is None:
            out.append("bad-date: %s must be a real YYYY-MM-DD date in 2000 to 2090" % name)
    if row["uad_version"] not in ("2.6", "3.6"):
        out.append("bad-uad-version: uad_version must be 2.6 or 3.6")
    for name in ("is_resubmission", "exception_approved"):
        if row[name] not in ("true", "false"):
            out.append("bad-flag: %s must be true or false" % name)
    return out


def judge(row: Dict[str, str]) -> Result:
    first, sub = parse_date(row["first_ucdp_date"]), parse_date(row["submission_date"])
    if first is None or sub is None:
        raise ValueError("dates are validated before judge is called")
    window = window_of(sub)
    resub, exc = row["is_resubmission"] == "true", row["exception_approved"] == "true"
    verdict, reason = "accepted", "UAD 3.6 is accepted in every window"
    if first > sub:
        verdict, reason = "bad-date-order", "first_ucdp_date is after submission_date"
    elif row["uad_version"] == "2.6":
        if window == WINDOWS[0]:
            reason = "UAD 2.6 is accepted before 2026-11-02"
        elif window == WINDOWS[4]:
            verdict, reason = "rejected", "UAD 2.6 is not accepted from 2027-06-28"
        elif resub and not exc and first < MANDATE:
            verdict, reason = "undetermined", "the notices do not say how a UAD 2.6 resubmission is treated when the first submission was before 2026-11-02 and no exception was approved"
        elif window == WINDOWS[3] and not resub:
            verdict, reason = "rejected", "a new UAD 2.6 submission is not accepted from 2027-05-20"
        elif not exc:
            verdict, reason = "rejected", "UAD 2.6 needs an approved policy exception from 2026-11-02"
        elif window == WINDOWS[2]:
            reason = "reduced-functionality: score %s for %s, %s" % (SCORES[row["gse"]], row["gse"], RELIEF_TEXT)
        else:
            reason = "UAD 2.6 is accepted under the approved policy exception"
    return Result(0, row["row_id"], window, verdict, reason)


def evaluate(header: List[str], body: List[List[str]]) -> List[Result]:
    out: List[Result] = []
    for number, cells in enumerate(body, 1):
        problems = problems_of(header, cells)
        if problems:
            out.append(Result(number, shown_id(header, cells), "-", "input-error", "; ".join(problems)))
        else:
            r = judge(dict(zip(header, cells)))
            out.append(r._replace(number=number))
    return out
