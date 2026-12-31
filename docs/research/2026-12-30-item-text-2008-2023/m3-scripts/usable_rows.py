"""Plan `birmingham-item-text-2008-2023`, M3: how many read rows the number-only error measurement
of the outline's section 3.3 can use. A count only; the measurement is M5's.

    usable_rows.py --pilot DIR --fixes DIR --old RUN --new RUN

The existing blind readings are the pilot's samples (`DIR/part-two/tuning-sample.tsv`,
`tuning-sample-2.tsv` and `final-sample.tsv`, each with its `-blind.tsv` table beside it) for 2010,
2016 and 2022, and the fixes plan's `rehearsal-sample.tsv` with `rehearsal-sample-blind.tsv` for the
tuning meetings of 2013, 2018 and 2021. `reserve-sample.tsv` is a sample of how votes were read
(role, result, tally) and names no item; it is counted as holding no usable row. The final sample
of the fixes plan is of held meetings and is not opened.

A blind row names a true item in one of two ways: `item` is a printed number (the row asked which
item the vote acted on), or `item` is `yes` and `asks` is a printed number (the row asked whether
the consent agenda's vote adopted that item). A row counts only when the sample row of the same
`n` and vote carries the operator's ruling and the ruling is not `cannot tell`. The item is then
looked for in the dry-run plan saved before that year's apply: the stored rows of the vote's
meeting whose marker carries that number, by the old titles of the plan's changes and the stored
titles of its unmatched rows. The reading is usable when at least one of them was
`matched_number_only`. Twin meetings (clips 453, 454, 952, 953) are left out. A vote read for the
same item in more than one sample is counted once.

Prints counts by year and sample: no title, no quote, no passage. Reads no database.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from docket.analysis import agenda_match

TWINS = {"453", "454", "952", "953"}
PLANS = {
    "2010": ("old", "agenda-plan-2010.jsonl"), "2016": ("old", "agenda-plan-2016-with-the-mend.jsonl"),
    "2022": ("old", "agenda-plan-2022.jsonl"), "2013": ("new", "agenda-plan-2013.jsonl"),
    "2018": ("new", "agenda-plan-2018.jsonl"), "2021": ("new", "agenda-plan-2021.jsonl"),
}


def _rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _plan_rows(path: Path) -> dict[tuple[str, str], list[tuple[int, str]]]:
    """(clip, marker number) -> [(row id, outcome)] of a saved plan's changed and unmatched rows."""
    found: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for line in path.read_text().splitlines()[1:]:
        if not line.strip():
            continue
        meeting = json.loads(line)
        for title, row in [(c["old"]["title"], c) for c in meeting["changes"]] + \
                          [(u["stored_title"], u) for u in meeting["unmatched"]]:
            marker = agenda_match.leading_marker(title)
            if marker is not None:
                found.setdefault((meeting["clip"], str(int(marker.number))), []).append((row["id"], row["outcome"]))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pilot", required=True, type=Path)
    parser.add_argument("--fixes", required=True, type=Path)
    parser.add_argument("--old", required=True, type=Path)
    parser.add_argument("--new", required=True, type=Path)
    args = parser.parse_args()
    runs = {"old": args.old, "new": args.new}
    plans = {year: _plan_rows(runs[run] / "out" / name) for year, (run, name) in PLANS.items()}
    samples = [(name, args.pilot / "part-two" / f"{name}.tsv", args.pilot / "part-two" / f"{name}-blind.tsv")
               for name in ("tuning-sample", "tuning-sample-2", "final-sample")]
    samples.append(("rehearsal-sample", args.fixes / "rehearsal-sample.tsv", args.fixes / "rehearsal-sample-blind.tsv"))

    seen: set[tuple[str, str, str]] = set()
    counts: dict[str, Counter] = {}
    by_sample: dict[str, Counter] = {}
    usable_ids: dict[str, list[str]] = {}
    for name, sample_path, blind_path in samples:
        ruled = {(row["n"], row["vote_id"]): (row.get("operator") or "").strip() for row in _rows(sample_path)}
        for row in _rows(blind_path):
            year = row["meeting_date"][:4]
            count = counts.setdefault(year, Counter())
            count["blind rows"] += 1
            item = (row["item"] or "").strip()
            asks = (row.get("asks") or "").strip()
            if item.isdigit():
                number, kind = str(int(item)), "which item"
            elif item == "yes" and asks.isdigit():
                number, kind = str(int(asks)), "consent"
            else:
                count["names no item (none, no, or empty)"] += 1
                continue
            count["name a true item"] += 1
            ruling = ruled.get((row["n"], row["vote_id"]), "")
            if not ruling or ruling == "cannot tell":
                count["not ruled, or ruled cannot tell"] += 1
                continue
            if row["clip"] in TWINS:
                count["of a twin meeting"] += 1
                continue
            key = (row["vote_id"], row["clip"], number)
            if key in seen:
                count["read before in another sample"] += 1
                continue
            seen.add(key)
            count["ruled, not a twin, counted once"] += 1
            rows = plans[year].get((row["clip"], number), [])
            number_only = [row_id for row_id, outcome in rows if outcome == "matched_number_only"]
            if not rows:
                count["item not among the plan's changed or unmatched rows"] += 1
            elif not number_only:
                count["item is a worded row"] += 1
            else:
                count["USABLE: true item is a number-only row"] += 1
                count[f"usable, {kind}"] += 1
                if len(rows) > len(number_only):
                    count["usable, and a worded row carries the same number"] += 1
                by_sample.setdefault(year, Counter())[name] += 1
                usable_ids.setdefault(year, []).append(f"{row['vote_id']}:{row['clip']}:{number}")

    print("The read rows the number-only measurement can use, by year. Counts only.")
    print(f"reserve-sample.tsv: {len(_rows(args.pilot / 'part-two' / 'reserve-sample.tsv'))} rows, none names an item "
          "(its blind table has no item column); 0 usable")
    order = ["blind rows", "names no item (none, no, or empty)", "name a true item", "not ruled, or ruled cannot tell",
             "of a twin meeting", "read before in another sample", "ruled, not a twin, counted once",
             "item not among the plan's changed or unmatched rows", "item is a worded row",
             "USABLE: true item is a number-only row", "usable, which item", "usable, consent",
             "usable, and a worded row carries the same number"]
    for year in sorted(counts):
        print(f"-- {year}")
        for label in order:
            print(f"{label}: {counts[year][label]}")
        print("usable by sample: " + (", ".join(f"{name}={n}" for name, n in sorted(by_sample.get(year, {}).items())) or "none"))
        ids = sorted(usable_ids.get(year, []))
        distinct = {tuple(reading.split(":")[1:]) for reading in ids}
        by_clip = Counter(reading.split(":")[1] for reading in ids)
        print(f"usable readings name {len(distinct)} different number-only items in {len(by_clip)} meetings")
        print("usable by clip: " + (", ".join(f"{clip}={by_clip[clip]}" for clip in sorted(by_clip, key=int)) or "none"))
        print("usable readings (vote:clip:item number): " + (" ".join(ids) or "none"))
    total = sum(counts[year]["USABLE: true item is a number-only row"] for year in counts)
    print(f"-- all years: usable {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
