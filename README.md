# uad-window-check

Know which appraisal submissions the GSEs will reject during the UAD 3.6 changeover, before you send them.

[![Checks](https://github.com/bde-labs/uad-window-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/uad-window-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/uad-window-check uad-window-check FILE

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/uad-window-check
uad-window-check FILE

# Or clone the repository and run the module on the bundled synthetic samples
git clone https://github.com/bde-labs/uad-window-check.git && cd uad-window-check
python3 -B -m uad_window_check samples/clean.csv
bash check
```

Output of `python3 -B -m uad_window_check samples/rejections.csv` (exit code 1):

```text
samples/rejections.csv row 1 J01 exception-window rejected: UAD 2.6 needs an approved policy exception from 2026-11-02
samples/rejections.csv row 2 J02 exception-window rejected: UAD 2.6 needs an approved policy exception from 2026-11-02
samples/rejections.csv row 3 J03 resubmission-window rejected: a new UAD 2.6 submission is not accepted from 2027-05-20
samples/rejections.csv row 4 J04 resubmission-window rejected: a new UAD 2.6 submission is not accepted from 2027-05-20
samples/rejections.csv row 5 J05 uad-3.6-only rejected: UAD 2.6 is not accepted from 2027-06-28
samples/rejections.csv row 6 J06 uad-3.6-only rejected: UAD 2.6 is not accepted from 2027-06-28
samples/rejections.csv row 7 J07 resubmission-window rejected: UAD 2.6 needs an approved policy exception from 2026-11-02
samples/rejections.csv row 8 J08 resubmission-window accepted: UAD 3.6 is accepted in every window
rows: 8, accepted: 1, rejected: 7, undetermined: 0, bad-date-order: 0, input-errors: 0
```

**An engineering checker on made-up rows, not legal or compliance advice.**

This is an engineering checker for **made-up** appraisal submission rows. It places each row in a stage of the Fannie Mae and Freddie Mac UAD 3.6 changeover and says whether the stated rules would accept it. The table is a reading of Freddie Mac Bulletin 2026-J and Fannie Mae Lender Letter LL-2026-08, both dated 2026-09-30; it may change and it is not legal or compliance advice. No notice text is copied. Python 3 standard library only, no network, no files written. Use invented rows only: no real loan, borrower, property or lender data.

## Use

    python3 -B -m uad_window_check CSV_FILE
    bash check

The CSV header must contain `row_id,gse,first_ucdp_date,submission_date,uad_version,is_resubmission,exception_approved` (extra columns are ignored; see `samples/`). `row_id` is 1 to 20 letters, digits, - or _; `gse` is fannie or freddie; dates are `YYYY-MM-DD` in 2000 to 2090; `uad_version` is 2.6 or 3.6; the last two are true or false. `first_ucdp_date` is the date of the report's first UCDP submission and equals `submission_date` for an initial submission (that equality is not checked). The file is UTF-8, at most 1,000,000 bytes, with 1 to 1000 data rows and a header without a repeated name; anything else exits 2.

Output is one line per row, `<file> row <N> <row_id> <window> <verdict>: <reason>`, then a totals line `rows: N, accepted: A, rejected: R, undetermined: U, bad-date-order: B, input-errors: E`. Exit 0 when nothing is rejected, bad-date-order or an input error (undetermined rows do not change the exit code), 1 otherwise, 2 for a bad file or usage.

## Windows (by `submission_date`, inclusive)

- before-mandate: before 2026-11-02. UAD 2.6 and 3.6 are accepted.
- exception-window: 2026-11-02 to 2027-02-28. UAD 3.6 is accepted; UAD 2.6 only with `exception_approved` true.
- reduced-window: 2027-03-01 to 2027-05-19. As above, and an accepted UAD 2.6 row is flagged `reduced-functionality` with score 999 for fannie or 99 for freddie and the text "no appraised-value representation and warranty relief".
- resubmission-window: 2027-05-20 to 2027-06-27. A UAD 2.6 row is accepted only if `is_resubmission` and `exception_approved` are both true; a new UAD 2.6 submission is rejected.
- uad-3.6-only: 2027-06-28 onward. Any UAD 2.6 row is rejected.

## Verdicts

- accepted, rejected: as above. UAD 3.6 is accepted in every window.
- undetermined: a UAD 2.6 resubmission with no approved exception whose `first_ucdp_date` is before 2026-11-02 and whose `submission_date` is in the exception, reduced or resubmission window. The notices do not say how it is treated; it is reported and does not change the exit code. With the exception approved the row follows the table; on or after 2027-06-28 it is rejected.
- bad-date-order: `first_ucdp_date` is after `submission_date` (exit 1).
- input-error: one line per row listing every problem, each starting with a code: missing-column, bad-row, bad-row-id, bad-gse, bad-date, bad-uad-version or bad-flag (exit 1). Input text is never echoed.

## Open facts and the choices made here

How the GSEs treat a UAD 2.6 resubmission whose first submission was before the mandate and that has no exception was not located. Exception approvals are separate per lender and GSE; the CSV has one flag per row and does not model which GSE approved which lender. Freddie Mac's exception request page says the exception period runs between November 3, 2026 and May 19, 2027, while Bulletin 2026-J and LL-2026-08 say November 2; this tool follows the two notices. Out of scope: the UAD 3.6 XML, appraisal content or value, UCDP submission or any network call, loan eligibility and any date after 2027-06-28.

## Contributing

Bug reports, new rule ideas and pull requests are welcome. Open an issue at https://github.com/bde-labs/uad-window-check/issues or start a conversation at https://github.com/bde-labs/uad-window-check/discussions. Please use invented data only in issues, samples and tests. Run `bash check` before you open a pull request.
