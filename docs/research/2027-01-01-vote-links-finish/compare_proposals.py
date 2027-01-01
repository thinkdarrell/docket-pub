"""Run `propose_links` over the development (tuning) meetings whose minutes and items are at hand, one JSON line a vote,
so two runs of the matcher, at the commit before a change and the commit after, can be diffed.

Plan `birmingham-vote-rematch`, M1: the change that makes `propose_links` report its candidates must leave every
proposal as it was, and this script is the recorded comparison. It is kept so the comparison can be run again on the
operator's export. Usage, from the repository root with that checkout's own venv:

    venv/bin/python docs/research/2027-01-01-vote-links-finish/compare_proposals.py run --out FILE
        [--classes TSV] [--fixture-minutes DIR] [--fixture-items DIR] [--cache DIR] [--clip N ...]
    venv/bin/python docs/research/2027-01-01-vote-links-finish/compare_proposals.py diff BEFORE AFTER

`run` takes every clip whose split in the classes file (`meeting-classes.tsv` beside this script) is `development`,
never a held one, and that has both a minutes text and an item list. The minutes come from
`tests/fixtures/minutes/pilot/minutes-<clip>.txt`, else from `<cache>/minutes/minutes-<clip>.txt`. The items come
from `tests/fixtures/items/pilot/items-<clip>.jsonl` (the pilot's item lines, as the unit tests read them), else from
the cached agenda text `<cache>/agendas/<clip>.txt` through `docket.analysis.agenda_parser.parse_agenda`, the parser
`docket.services.agenda_text` gives a meeting with no stored item (`_insert_entry`): each parsed item becomes the
mapping `propose_links` wants, with a counter for `item_id` and `position`, the printed number, `is_consent`, the
title and the body, and no marker. `--clip` restricts the run to the clips named. The script imports `docket` from
the `src/` of the tree it sits in and prints that tree's commit and whether its `src/` is dirty, then one line per
clip taken (its sources and its count of votes) and the count of lines written. A line of the output file is
`{"clip", "minutes", "items", "index", "unit", "kind", "item_ids", "other_rows", "method", "evidence", "reason"}`
and, when the `Proposal` has them, `"candidates"` (a list of `[item_id, printed_number, score, lead]`).

`diff` reads two such files, drops `candidates` from every line, and prints the count of lines that differ and the
first ten of them; exit 0 when none differ, 1 when some do, 2 when the files hold different counts of lines.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

CLASSES = Path(__file__).resolve().parent / "meeting-classes.tsv"
FIXTURE_MINUTES = ROOT / "tests" / "fixtures" / "minutes" / "pilot"
FIXTURE_ITEMS = ROOT / "tests" / "fixtures" / "items" / "pilot"
CACHE = Path("/home/user/docket-pub-runs/vote-links/cache")
DEVELOPMENT = "development"


def development_clips(classes: Path) -> list[str]:
    """The clips whose split is `development`, in numeric order. A held clip is never named."""
    with classes.open(newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return sorted((row["clip"] for row in rows if row["split"] == DEVELOPMENT), key=int)


def items_from_agenda_text(text: str) -> list[dict]:
    """The item mapping `propose_links` wants, from an agenda's text, as the agenda-text service would insert them."""
    from docket.analysis.agenda_parser import parse_agenda

    return [
        {"item_id": n, "printed_number": parsed.item_number, "marker": None, "is_consent": parsed.is_consent,
         "title": parsed.title, "description": parsed.body, "position": n}
        for n, parsed in enumerate(parse_agenda(text), start=1)
    ]


def sources(clip: str, fixture_minutes: Path, fixture_items: Path, cache: Path) -> tuple[tuple[str, str], tuple[str, list[dict]]] | None:
    """The minutes text and the items of a clip, each with the name of its source; None when either is missing."""
    minutes = fixture_minutes / f"minutes-{clip}.txt"
    if minutes.exists():
        text = ("fixture", minutes.read_text(encoding="utf-8"))
    elif (cache / "minutes" / f"minutes-{clip}.txt").exists():
        text = ("cache", (cache / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8"))
    else:
        return None
    lines = fixture_items / f"items-{clip}.jsonl"
    if lines.exists():
        items = ("fixture", [json.loads(line) for line in lines.read_text(encoding="utf-8").splitlines() if line])
    elif (cache / "agendas" / f"{clip}.txt").exists():
        items = ("agenda", items_from_agenda_text((cache / "agendas" / f"{clip}.txt").read_text(encoding="utf-8")))
    else:
        return None
    return text, items


def run(args: argparse.Namespace) -> int:
    from docket.analysis.vote_item_match import propose_links
    from docket.analysis.vote_passage import read_passages

    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "src"], capture_output=True,
                           text=True, check=True).stdout.strip()
    print(f"tree {ROOT} commit {commit} src {'dirty' if dirty else 'clean'}")
    clips = development_clips(Path(args.classes))
    if args.clip:
        asked = set(args.clip)
        missing = asked - set(clips)
        if missing:
            print(f"not development clips, refused: {' '.join(sorted(missing, key=int))}", file=sys.stderr)
            return 2
        clips = [clip for clip in clips if clip in asked]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    taken, written = [], 0
    with out.open("w", encoding="utf-8") as handle:
        for clip in clips:
            found = sources(clip, Path(args.fixture_minutes), Path(args.fixture_items), Path(args.cache))
            if found is None:
                continue
            (minutes_from, text), (items_from, items) = found
            proposals = propose_links(read_passages(text), text, items)
            for proposal in proposals:
                line = {"clip": clip, "minutes": minutes_from, "items": items_from, "index": proposal.index,
                        "unit": proposal.unit, "kind": proposal.kind, "item_ids": list(proposal.item_ids),
                        "other_rows": list(proposal.other_rows), "method": proposal.method,
                        "evidence": proposal.evidence, "reason": proposal.reason}
                if hasattr(proposal, "candidates"):
                    line["candidates"] = [list(candidate) for candidate in proposal.candidates]
                handle.write(json.dumps(line, sort_keys=True) + "\n")
                written += 1
            taken.append(clip)
            print(f"clip {clip} minutes={minutes_from} items={items_from} items_count={len(items)} votes={len(proposals)}")
    print(f"clips {len(taken)}: {' '.join(taken)}")
    print(f"lines {written} -> {out}")
    return 0


def diff(args: argparse.Namespace) -> int:
    def stripped(path: str) -> list[str]:
        lines = []
        for raw in Path(path).read_text(encoding="utf-8").splitlines():
            if not raw:
                continue
            line = json.loads(raw)
            line.pop("candidates", None)
            lines.append(json.dumps(line, sort_keys=True))
        return lines

    before, after = stripped(args.before), stripped(args.after)
    if len(before) != len(after):
        print(f"line counts differ: {len(before)} before, {len(after)} after")
        return 2
    differing = [(n, b, a) for n, (b, a) in enumerate(zip(before, after), start=1) if b != a]
    print(f"lines {len(before)}, candidates dropped; {len(differing)} differ")
    for n, b, a in differing[:10]:
        print(f"line {n}\n  before {b}\n  after  {a}")
    return 1 if differing else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    runner = commands.add_parser("run", help="write one JSON line per vote of the development meetings at hand")
    runner.add_argument("--out", required=True)
    runner.add_argument("--classes", default=str(CLASSES))
    runner.add_argument("--fixture-minutes", default=str(FIXTURE_MINUTES))
    runner.add_argument("--fixture-items", default=str(FIXTURE_ITEMS))
    runner.add_argument("--cache", default=str(CACHE))
    runner.add_argument("--clip", action="append", default=[])
    runner.set_defaults(func=run)
    differ = commands.add_parser("diff", help="count the lines of two runs that differ, candidates dropped")
    differ.add_argument("before")
    differ.add_argument("after")
    differ.set_defaults(func=diff)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
