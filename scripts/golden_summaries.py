#!/usr/bin/env python
"""The golden set of item summaries: check the file, capture its items from
a database, and compare the stored lines with what the code writes now.

`tests/fixtures/golden_summaries/cases.json` holds the faulty headlines and
"why it matters" lines the research of 2026-12-18 quotes, as cases without
item text, and fifteen control items chosen by rule. The work is in
`docket.services.golden_summaries`; this file is its command line.

    venv/bin/python scripts/golden_summaries.py check
    venv/bin/python scripts/golden_summaries.py capture --city birmingham
    venv/bin/python scripts/golden_summaries.py compare --limit 70 --out report.md

`check` reads the file and prints its size. `capture` reads the database
`DATABASE_URL` names (against production the operator sets it to
`DATABASE_PUBLIC_URL`), fills each case's items and the controls, writes
the file in place and writes nothing to the database; it refuses a file
that already holds items unless `--recapture` is given, because the lines
it records as "old" are whatever is stored on the day it runs. `compare`
calls the Anthropic API (two to three calls an item), so it takes a
`--limit` and refuses to run without one; it opens no database connection,
reads no cached answer, and writes only the report named by `--out`.

Exit status: 0 on success; 1 when `compare` could not make a model call
for at least one item; 2 for a refused invocation or a file out of shape.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

from docket.services import golden_summaries as gs


def _refuse(message: str) -> int:
    print(f"golden summaries: {message}", file=sys.stderr)
    return 2


def _check(args) -> int:
    try:
        cases = gs.load_cases(args.cases)
    except (OSError, ValueError) as e:
        return _refuse(str(e))
    print(gs.summary_line(cases))
    return 0


def _capture(args) -> int:
    try:
        cases = gs.load_cases(args.cases)
        filled = gs.capture(cases, args.city, recapture=args.recapture)
    except (OSError, ValueError) as e:
        return _refuse(str(e))
    for line in gs.capture_lines(filled):
        print(line)
    gs.save_cases(args.cases, filled)
    print(gs.summary_line(filled))
    return 0


def _compare(args) -> int:
    if args.limit is None:
        return _refuse("compare needs --limit N: it calls the Anthropic API, two to "
                       "three calls an item. Nothing was run.")
    if args.limit < 1:
        return _refuse("--limit must be 1 or more. Nothing was run.")
    if not args.out:
        return _refuse("compare needs --out PATH, the report it writes. Nothing was run.")
    try:
        cases = gs.load_cases(args.cases)
        chosen = gs.select_items(cases, limit=args.limit, case_id=args.case)
    except (OSError, ValueError) as e:
        return _refuse(str(e))
    if not chosen:
        which = (f"case {args.case!r} has no captured item" if args.case
                 else "no case has a captured item")
        return _refuse(f"{which}; run capture first "
                       "(scripts/golden_summaries.py capture --city SLUG). Nothing was run.")
    from docket import config
    if not config.ANTHROPIC_API_KEY:
        return _refuse("ANTHROPIC_API_KEY is not set. Nothing was run.")

    results = gs.compare(cases, limit=args.limit, case_id=args.case,
                         as_upcoming=args.as_upcoming)
    pathlib.Path(args.out).write_text(gs.render_report(cases, results), encoding="utf-8")
    counts = gs.tally(results)
    print(gs.format_counts(counts))
    print(f"report written to {args.out}")
    return 1 if counts["call_failed"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check, capture and compare the golden set of item summaries.")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate the file and print its size")
    check.add_argument("--cases", default=str(gs.DEFAULT_CASES))
    check.set_defaults(run=_check)

    capture = sub.add_parser(
        "capture", help="fill the cases' items and the controls from DATABASE_URL, read-only")
    capture.add_argument("--city", required=True, help="municipality slug")
    capture.add_argument("--cases", default=str(gs.DEFAULT_CASES))
    capture.add_argument("--recapture", action="store_true",
                         help="replace the items the file already holds")
    capture.set_defaults(run=_capture)

    compare = sub.add_parser(
        "compare", help="run the captured items through both stages and write old against new")
    compare.add_argument("--limit", type=int, help="the most items to run; required")
    compare.add_argument("--out", metavar="PATH", help="the Markdown report to write; required")
    compare.add_argument("--cases", default=str(gs.DEFAULT_CASES))
    compare.add_argument("--case", metavar="ID", help="run one case's items only")
    compare.add_argument("--as-upcoming", action="store_true",
                         help="give every item today's date, so the forward prompt is used")
    compare.set_defaults(run=_compare)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
