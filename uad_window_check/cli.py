import sys
from typing import List

from .checks import evaluate
from .model import MAX_BYTES, InputError, load_table

USAGE = "error: expected CSV_FILE"
VERDICTS = ("accepted", "rejected", "undetermined", "bad-date-order", "input-error")


def read(path: str) -> bytes:
    try:
        with open(path, "rb") as fh:
            data: bytes = fh.read(MAX_BYTES + 1)
    except OSError:
        raise InputError("cannot read file")
    return data


def main(argv: List[str]) -> int:
    if len(argv) != 1 or argv[0] == "" or argv[0].startswith("--"):
        sys.stderr.write(USAGE + chr(10))
        return 2
    path = argv[0]
    try:
        header, body = load_table(read(path))
    except InputError as exc:
        sys.stderr.write("error: %s: %s" % (path, exc) + chr(10))
        return 2
    results = evaluate(header, body)
    lines = ["%s row %d %s %s %s: %s" % (path, r.number, r.row_id, r.window, r.verdict, r.reason) for r in results]
    count = {v: sum(1 for r in results if r.verdict == v) for v in VERDICTS}
    lines.append("rows: %d, accepted: %d, rejected: %d, undetermined: %d, bad-date-order: %d, input-errors: %d" % (
        len(results), count["accepted"], count["rejected"], count["undetermined"], count["bad-date-order"], count["input-error"]))
    sys.stdout.write("".join(x + chr(10) for x in lines))
    return 1 if count["rejected"] + count["bad-date-order"] + count["input-error"] > 0 else 0


def main_cli() -> int:
    """Console-script entry point: run main() on the process arguments."""
    return main(sys.argv[1:])
