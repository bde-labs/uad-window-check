import contextlib
import io
import os
import unittest
from typing import List, Tuple

from uad_window_check.checks import Result, evaluate
from uad_window_check.cli import main
from uad_window_check.model import COLUMNS, InputError, load_table
from uad_window_check.rules import WINDOWS, parse_date, window_of

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADER = ",".join(COLUMNS)


def csv_bytes(*rows: str, header: str = HEADER) -> bytes:
    return "".join(x + chr(10) for x in (header,) + rows).encode("utf-8")


def line(gse: str, first: str, sub: str, version: str, resub: str, exc: str, rid: str = "R1") -> str:
    return ",".join((rid, gse, first, sub, version, resub, exc))


def judge(*rows: str, header: str = HEADER) -> List[Result]:
    head, body = load_table(csv_bytes(*rows, header=header))
    return evaluate(head, body)


def one(gse: str, first: str, sub: str, version: str, resub: str, exc: str) -> Tuple[str, str]:
    result = judge(line(gse, first, sub, version, resub, exc))[0]
    return result.window, result.verdict


def run(args: List[str]) -> List[object]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return [code, out.getvalue(), err.getvalue()]


def sample(name: str) -> str:
    return os.path.join(ROOT, "samples", name + ".csv")


def bad(data: bytes) -> str:
    try:
        load_table(data)
    except InputError as exc:
        return str(exc)
    return ""


class UadWindowTests(unittest.TestCase):
    def test_clean_file_exits_zero(self) -> None:
        self.assertEqual(one("fannie", "2026-10-15", "2026-10-15", "2.6", "false", "false"), ("before-mandate", "accepted"))
        code, out, err = run([sample("clean")])
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.endswith("rows: 5, accepted: 5, rejected: 0, undetermined: 0, bad-date-order: 0, input-errors: 0" + chr(10)))

    def test_window_boundaries(self) -> None:
        cases = [("2026-11-01", 0), ("2026-11-02", 1), ("2027-02-28", 1), ("2027-03-01", 2), ("2027-05-19", 2), ("2027-05-20", 3), ("2027-06-27", 3), ("2027-06-28", 4)]
        for day, index in cases:
            with self.subTest(day=day):
                date = parse_date(day)
                self.assertIsNotNone(date)
                if date is not None:
                    self.assertEqual(window_of(date), WINDOWS[index])
                self.assertEqual(one("fannie", day, day, "3.6", "false", "false")[0], WINDOWS[index])
        self.assertEqual(one("fannie", "2000-01-01", "2000-01-01", "3.6", "false", "false")[0], WINDOWS[0])
        self.assertEqual(one("fannie", "2090-12-31", "2090-12-31", "3.6", "false", "false")[0], WINDOWS[4])

    def test_rejections(self) -> None:
        self.assertEqual(one("fannie", "2026-11-01", "2026-11-01", "2.6", "false", "false")[1], "accepted")
        self.assertEqual(one("fannie", "2026-11-02", "2026-11-02", "2.6", "false", "false")[1], "rejected")
        self.assertEqual(one("freddie", "2027-02-28", "2027-02-28", "2.6", "false", "false")[1], "rejected")
        self.assertEqual(one("freddie", "2027-02-28", "2027-02-28", "2.6", "false", "true")[1], "accepted")
        self.assertEqual(one("fannie", "2027-05-20", "2027-05-20", "2.6", "false", "true")[1], "rejected")
        self.assertEqual(one("fannie", "2027-06-27", "2027-06-27", "2.6", "false", "true")[1], "rejected")
        self.assertEqual(one("fannie", "2027-06-01", "2027-06-10", "2.6", "true", "true")[1], "accepted")
        self.assertEqual(one("fannie", "2027-06-10", "2027-06-10", "2.6", "true", "false")[1], "rejected")
        self.assertEqual(one("fannie", "2027-06-28", "2027-06-28", "2.6", "false", "true")[1], "rejected")
        self.assertEqual(one("fannie", "2027-06-01", "2027-06-28", "2.6", "true", "true")[1], "rejected")
        for day in ("2026-11-02", "2027-03-01", "2027-05-20", "2027-06-28", "2030-01-01"):
            with self.subTest(day=day):
                self.assertEqual(one("freddie", day, day, "3.6", "false", "false")[1], "accepted")
        code, out, err = run([sample("rejections")])
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(run([sample("windows")])[0], 1)

    def test_mandate_keys_off_first_date(self) -> None:
        self.assertEqual(one("fannie", "2026-10-20", "2026-11-02", "2.6", "true", "false"), ("exception-window", "undetermined"))
        self.assertEqual(one("freddie", "2026-10-20", "2027-06-15", "2.6", "true", "false"), ("resubmission-window", "undetermined"))
        self.assertEqual(one("fannie", "2026-10-20", "2026-11-02", "2.6", "true", "true"), ("exception-window", "accepted"))
        self.assertEqual(one("fannie", "2026-10-20", "2027-06-28", "2.6", "true", "false"), ("uad-3.6-only", "rejected"))
        self.assertEqual(one("fannie", "2026-11-02", "2026-11-02", "2.6", "true", "false")[1], "rejected")
        self.assertEqual(one("fannie", "2026-10-20", "2026-11-02", "2.6", "false", "false")[1], "rejected")
        self.assertEqual(one("fannie", "2026-10-20", "2026-11-02", "3.6", "true", "false")[1], "accepted")
        self.assertEqual(one("fannie", "2026-10-20", "2026-10-31", "2.6", "true", "false")[1], "accepted")
        self.assertEqual(one("fannie", "2026-11-03", "2026-11-02", "2.6", "true", "true")[1], "bad-date-order")
        self.assertEqual(one("fannie", "2026-11-03", "2026-11-02", "3.6", "false", "false")[1], "bad-date-order")
        self.assertEqual(run([sample("first_date")])[0], 1)
        undetermined_only = run([sample("first_date")])[1]
        self.assertIn("undetermined: 2", str(undetermined_only))
        only = csv_bytes(line("fannie", "2026-10-20", "2026-11-02", "2.6", "true", "false"))
        head, body = load_table(only)
        self.assertEqual([r.verdict for r in evaluate(head, body)], ["undetermined"])

    def test_reduced_functionality_score(self) -> None:
        text = "no appraised-value representation and warranty relief"
        fannie = judge(line("fannie", "2027-03-01", "2027-03-01", "2.6", "false", "true"))[0]
        freddie = judge(line("freddie", "2027-05-19", "2027-05-19", "2.6", "false", "true"))[0]
        self.assertEqual((fannie.verdict, fannie.window), ("accepted", "reduced-window"))
        self.assertEqual(fannie.reason, "reduced-functionality: score 999 for fannie, " + text)
        self.assertEqual(freddie.reason, "reduced-functionality: score 99 for freddie, " + text)
        self.assertEqual(judge(line("fannie", "2027-04-01", "2027-04-01", "2.6", "false", "false"))[0].verdict, "rejected")
        self.assertNotIn("reduced-functionality", judge(line("fannie", "2027-04-01", "2027-04-01", "3.6", "false", "false"))[0].reason)
        self.assertNotIn("reduced-functionality", judge(line("fannie", "2027-02-28", "2027-02-28", "2.6", "false", "true"))[0].reason)
        self.assertNotIn("reduced-functionality", judge(line("fannie", "2027-05-20", "2027-05-20", "2.6", "true", "true"))[0].reason)
        self.assertEqual(run([sample("reduced")])[0], 1)

    def test_input_hygiene_rows(self) -> None:
        names = ("gse", "first", "sub", "version", "resub", "exc")
        ok = ("fannie", "2026-12-01", "2026-12-01", "3.6", "false", "false")

        def change(name: str, value: str) -> Tuple[str, ...]:
            return tuple(value if n == name else v for n, v in zip(names, ok))

        cases = [(change("gse", "ginnie"), "bad-gse"), (change("gse", ""), "bad-gse"), (change("first", "2026-13-01"), "bad-date"),
                 (change("sub", "20261201"), "bad-date"), (change("first", "2026-02-29"), "bad-date"), (change("sub", "1999-12-31"), "bad-date"),
                 (change("sub", "2091-01-01"), "bad-date"), (change("version", "3.0"), "bad-uad-version"), (change("resub", "yes"), "bad-flag"),
                 (change("exc", "False"), "bad-flag")]
        for fields, code in cases:
            with self.subTest(code=code, fields=fields):
                result = judge(line(*fields))[0]
                self.assertEqual((result.verdict, result.window), ("input-error", "-"))
                self.assertTrue(result.reason.startswith(code))
        self.assertEqual(judge(line(*ok, rid="bad id!"))[0].row_id, "-")
        self.assertTrue(judge(line(*ok, rid="bad id!"))[0].reason.startswith("bad-row-id"))
        self.assertEqual(judge(line(*ok, rid=""))[0].reason[:10], "bad-row-id")
        self.assertEqual(judge("X1,fannie,2026-12-01")[0].reason, "bad-row: the row has 3 cells but the header has 7")
        self.assertEqual(judge(line(*ok) + ",extra")[0].verdict, "input-error")
        self.assertEqual(len(judge(line("ginnie", "x", "y", "9", "maybe", "maybe"))[0].reason.split("; ")), 6)
        missing = judge("M1,fannie,2026-12-01,2026-12-01,3.6,false", header=",".join(COLUMNS[:6]))[0]
        self.assertEqual((missing.row_id, missing.verdict, missing.reason), ("M1", "input-error", "missing-column: the column exception_approved is missing"))
        extra = judge(line(*ok) + ",x", header=HEADER + ",note")[0]
        self.assertEqual(extra.verdict, "accepted")
        self.assertEqual([r.verdict for r in judge(line(*ok), "bad", line(*ok))], ["accepted", "input-error", "accepted"])
        self.assertEqual(run([sample("bad_rows")])[0], 1)
        self.assertEqual(run([sample("missing_column")])[0], 1)

    def test_file_level_input_errors(self) -> None:
        good = csv_bytes(line("fannie", "2026-12-01", "2026-12-01", "3.6", "false", "false"))
        self.assertEqual(bad(good), "")
        self.assertTrue(bad(b"").startswith("the first line must be a header"))
        self.assertTrue(bad(b"row_id,gse,row_id" + bytes([10]) + b"a,b,c" + bytes([10])).startswith("the first line must be a header"))
        self.assertTrue(bad((HEADER + chr(10)).encode("utf-8")).startswith("the file must have 1 to 1000 data rows"))
        many = csv_bytes(*[line("fannie", "2026-12-01", "2026-12-01", "3.6", "false", "false")] * 1001)
        self.assertTrue(bad(many).startswith("the file must have 1 to 1000 data rows"))
        self.assertTrue(bad(good + bytes([0])).startswith("the file contains a NUL"))
        self.assertTrue(bad(bytes([255]) + good).startswith("the file is not UTF-8"))
        self.assertTrue(bad(b" " * 1000001).startswith("the file is larger"))
        self.assertTrue(bad(good + b'"x' + bytes([10])).startswith("the file is not valid CSV"))

    def test_cli_output_and_exit_codes(self) -> None:
        usage = "error: expected CSV_FILE" + chr(10)
        for args in ([], ["a", "b"], [""], ["--bogus"]):
            with self.subTest(args=args):
                self.assertEqual(run(args), [2, "", usage])
        missing = sample("missing")
        self.assertEqual(run([missing]), [2, "", "error: %s: cannot read file" % missing + chr(10)])
        self.assertEqual(run([sample("bad_header")])[0], 2)
        path = sample("reduced")
        code, out, err = run([path])
        self.assertEqual((code, err), (1, ""))
        lines = out.splitlines()
        self.assertEqual(len(lines), 7)
        self.assertEqual(lines[0], "%s row 1 D01 reduced-window accepted: reduced-functionality: score 999 for fannie, no appraised-value representation and warranty relief" % path)
        self.assertEqual(lines[-1], "rows: 6, accepted: 5, rejected: 1, undetermined: 0, bad-date-order: 0, input-errors: 0")
        for name in os.listdir(os.path.join(ROOT, "samples")):
            result = run([os.path.join(ROOT, "samples", name)])
            self.assertTrue(all(32 <= ord(ch) < 127 or ch == chr(10) for ch in str(result[1]) + str(result[2])))


if __name__ == "__main__":
    unittest.main()
