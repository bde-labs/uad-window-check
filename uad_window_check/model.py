import csv
import io
from typing import List, Tuple

MAX_BYTES = 1000000
MAX_ROWS = 1000
COLUMNS = ("row_id", "gse", "first_ucdp_date", "submission_date", "uad_version", "is_resubmission", "exception_approved")


class InputError(Exception):
    pass


def load_table(data: bytes) -> Tuple[List[str], List[List[str]]]:
    """Return the header and the data rows as lists of cells."""
    if len(data) > MAX_BYTES:
        raise InputError("the file is larger than 1,000,000 bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise InputError("the file is not UTF-8")
    if chr(0) in text:
        raise InputError("the file contains a NUL character")
    try:
        table = [row for row in csv.reader(io.StringIO(text, newline=""), strict=True)]
    except csv.Error:
        raise InputError("the file is not valid CSV")
    if not table or len(set(table[0])) != len(table[0]):
        raise InputError("the first line must be a header with no repeated column name")
    if not 1 <= len(table) - 1 <= MAX_ROWS:
        raise InputError("the file must have 1 to 1000 data rows")
    return table[0], table[1:]
