"""Plan `birmingham-item-text-2008-2023`, M6: each year's expected figures with the three meetings held.

    held_figures.py --out DIR --hold FILE

`DIR` holds the plans the directing session saved from its read-only production dry runs of
2026-12-31 (`agenda-plan-<year>.jsonl`, 2008 to 2023) and what each run printed
(`agenda-dry-run-<year>.txt`). `FILE` is the hold file of the runbook (one clip a line, `#` a
comment), read by the command's own reader. This script opens no database and asks nothing of the
network. It prints counts, years and clip ids: no title and no agenda text.

For each year it computes the figures twice from the plan's meeting lines, by M5's own function
(`figures` of `m5-scripts/scorecard.py`): once as saved, and once with each held meeting made what
`plan_window(..., hold_clips=...)` makes of it, a meeting skipped as `held by ruling` before its
agenda is read, with no row compared, counted, flagged or planned. The first is what M5's runs
printed (the script says so per year, by looking for the lines in the saved print); the second is
arithmetic on those runs, and no run has printed it.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, "src")
from docket.services import agenda_text  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("scorecard", HERE.parent / "m5-scripts" / "scorecard.py")
scorecard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scorecard)

STOP = agenda_text.UNMATCHED_STOP_SHARE


def hold(meetings: list[dict], clips: set[str]) -> list[dict]:
    """The meeting lines as a plan made with `hold_clips` would hold them."""
    out = []
    for m in meetings:
        if m["clip"] not in clips:
            out.append(m)
            continue
        h = copy.deepcopy(m)
        h.update({"status": "skipped", "reason": agenda_text.HELD_BY_RULING, "rows_by_outcome": {}, "changes": [],
                  "unmatched": [], "inserts": [], "merge_groups": [], "agenda_flags": [], "marker_rows": 0,
                  "rows_by_code": dict.fromkeys(scorecard.CODES, 0), "unmatched_share": 0.0,
                  "unexplained_share": 0.0, "shifted_rows": [], "version_mismatch": False, "withheld": [],
                  "parity": None})
        out.append(h)
    return out


def summary(year: int, meetings: list[dict]) -> dict:
    f = scorecard.figures(meetings)
    planned = [m for m in meetings if m["status"] == "planned"]
    f["to_write"] = sum(1 for m in planned if m["changes"] or m["inserts"])
    f["stop"] = f["unmatched"] > STOP * f["marker_rows"]
    f["allowed"] = f["stop"] and f["unexplained"] <= STOP * f["marker_rows"]
    f["hold_year"] = f["withheld"] > agenda_text.WITHHELD_HOLD_SHARE * f["marker_rows"]
    f["held"] = [m["clip"] for m in meetings if m["reason"] == agenda_text.HELD_BY_RULING]
    return f


def row(year: int, f: dict) -> str:
    pct = scorecard.pct
    return (f"{year} meetings={f['meetings']} planned={f['planned']} skipped={sum(f['skipped'].values())} "
            f"held={len(f['held'])} meetings to write={f['to_write']} rows that would change={f['rows_to_change']} "
            f"items to insert={f['inserts']} unmatched={f['unmatched']} of {f['marker_rows']} "
            f"({pct(f['unmatched'], f['marker_rows'])}) unexplained={f['unexplained']} "
            f"({pct(f['unexplained'], f['marker_rows'])}) codes="
            + "/".join(str(f["codes"][c]) for c in scorecard.CODES)
            + f" flips={f['flips']} number-only rows to change={f['number_only_changes']} "
            f"merge groups={f['merge_groups']} withheld={f['withheld']} "
            f"dry-run exit={4 if f['stop'] or f['hold_year'] else 0} "
            f"apply={'refused without --allow-explained, allowed with it' if f['allowed'] else 'refused' if f['stop'] or f['hold_year'] else 'not stopped'}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--hold", required=True, type=Path)
    args = parser.parse_args()
    clips = set(agenda_text.read_hold_clips(args.hold))
    print(f"hold file: clips named={len(clips)}: {', '.join(sorted(clips, key=int))}")
    print()
    print("A. As saved (M5's runs of 2026-12-31), from the plan's meeting lines; `agrees` = every line the")
    print("   command would print for these figures stands in the saved print, and its exit status too.")
    saved, with_hold = {}, {}
    for year in reversed(scorecard.YEARS):
        totals, meetings = scorecard.load(args.out, year)
        f = saved[year] = summary(year, meetings)
        printed = scorecard.printed(args.out, year)
        expected = scorecard.expected_lines(year, f, totals)
        missing = [line for line in expected if line not in printed]
        exit_line = f"exit={4 if f['stop'] or f['hold_year'] else 0}"
        agrees = not missing and printed[-1].strip() == exit_line
        print(row(year, f) + f" agrees={'yes' if agrees else 'NO'} ({len(expected) - len(missing)} of {len(expected)} lines)")
        with_hold[year] = summary(year, hold(meetings, clips))
    print()
    print("B. With the hold file (computed; no run has printed these). Only the years that hold a named clip differ.")
    for year in reversed(scorecard.YEARS):
        f = with_hold[year]
        same = row(year, f) == row(year, saved[year])
        print(row(year, f) + (" [as saved]" if same else f" [DIFFERS: held clips {', '.join(f['held'])}]"))
    print()
    print("C. The lines the command would print with the hold file, for each year that differs (computed).")
    for year in reversed(scorecard.YEARS):
        if row(year, with_hold[year]) == row(year, saved[year]):
            continue
        totals, _ = scorecard.load(args.out, year)
        print(f"-- {year}")
        for line in scorecard.expected_lines(year, with_hold[year], totals):
            print("   " + line)
        f = with_hold[year]
        for flag in scorecard.FLAGS:
            if f["flags"][flag]:
                print(f"   agenda-file flag {flag}: " + ", ".join(f"clip {c}" for c in f["flags"][flag]))
        print(f"   --hold-clips: clips named={len(clips)} meetings held by ruling={len(f['held'])}")
    print()
    print("D. Does the hold move any year across a line?")
    moved = [y for y in scorecard.YEARS
             if (saved[y]["stop"], saved[y]["allowed"], saved[y]["hold_year"])
             != (with_hold[y]["stop"], with_hold[y]["allowed"], with_hold[y]["hold_year"])]
    print(f"years whose stop, allowed or guard-hold outcome differs with the hold file: {moved if moved else 'none'}")
    over = [y for y in scorecard.YEARS if with_hold[y]["stop"]]
    print(f"years over the 5% raw line with the hold file: {over}")
    print(f"of them, unexplained share at or under 5% (an apply with --allow-explained writes): "
          f"{[y for y in over if with_hold[y]['allowed']]}")
    for name, group in (("as saved", saved), ("with the hold file", with_hold)):
        print(f"all years, {name}: meetings={sum(f['meetings'] for f in group.values())} "
              f"planned={sum(f['planned'] for f in group.values())} "
              f"meetings to write={sum(f['to_write'] for f in group.values())} "
              f"rows that would change={sum(f['rows_to_change'] for f in group.values())} "
              f"items to insert={sum(f['inserts'] for f in group.values())} "
              f"flips={sum(f['flips'] for f in group.values())}")
    print()
    print("E. Pages for the two pauses (production ids from the saved plans; ids, dates and clips only).")
    for year, outcome, words in ((2023, "matched_text", "matched by its words"),
                                 (2011, "matched_number_only", "a bare number, matched by number alone"),
                                 (2011, "matched_text", "matched by its words")):
        _, meetings = scorecard.load(args.out, year)
        for m in hold(meetings, clips):  # the plan's order: newest first
            ids = [c["id"] for c in m["changes"] if c["outcome"] == outcome]
            if m["status"] == "planned" and len(ids) >= 3:
                print(f"{year} {m['date']} clip {m['clip']} meeting {m['meeting_id']} rows to change={len(m['changes'])}; "
                      f"three rows {words}: items {', '.join(str(i) for i in ids[:3])}")
                break
    sizes = []
    for year in reversed(scorecard.YEARS):
        line = next(l for l in scorecard.printed(args.out, year) if l.startswith("description bytes to add="))
        sizes.append((year, int(line.split("=")[1])))
    print("description bytes to add, per year as M5's runs printed it: "
          + ", ".join(f"{y}={n}" for y, n in sizes) + f"; all={sum(n for _, n in sizes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
