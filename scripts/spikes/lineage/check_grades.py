"""Tally the grades of plan `birmingham-matter-linking-measured`, M2.

Reads the grades files under ``docs/research/2026-12-20-item-lineage/grades/``
and checks that every quote a grader wrote is in the source it cites, after
every run of white space is made one space. It opens no database: an
``item:``, ``vote:`` or ``card:`` source is read from the export under
``data/lineage/export/`` (untracked), and a ``file:`` source from the research
directory.

Run from the worktree root:

    venv/bin/python -m scripts.spikes.lineage.check_grades

Prints one line per grades file and exits 0 when every quote was found and
every graded line has a verdict the plan names; otherwise it prints each
fault and exits 1.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

RESEARCH = Path("docs/research/2026-12-20-item-lineage")
GRADES = RESEARCH / "grades"
EXPORT = Path("data/lineage/export")

FILES = ["tier1", "tier2", "tier3", "unlinked", "largest-matter"]
VERDICTS = ["same_matter", "related", "different", "partial", "unreadable"]

csv.field_size_limit(10**9)
_WS_RE = re.compile(r"\s+")


def flat(text: str) -> str:
    return _WS_RE.sub(" ", text).strip()


class Sources:
    def __init__(self) -> None:
        self._tables: dict[str, dict[str, str]] = {}
        self._files: dict[str, str] = {}

    def _table(self, name: str) -> dict[str, str]:
        if name not in self._tables:
            out: dict[str, str] = {}
            if name == "item":
                with (EXPORT / "agenda_items.csv").open(newline="", encoding="utf-8") as fh:
                    for row in csv.DictReader(fh):
                        out[row["id"]] = flat(f"{row['title']} {row['description']}")
            elif name == "vote":
                with (EXPORT / "votes.csv").open(newline="", encoding="utf-8") as fh:
                    for row in csv.DictReader(fh):
                        out[row["id"]] = flat(row["raw_text"])
            elif name == "card":
                with (EXPORT / "search_cards.csv").open(newline="", encoding="utf-8") as fh:
                    for row in csv.DictReader(fh):
                        card = json.loads(row["card"])
                        out[row["agenda_item_id"]] = flat(json.dumps(card, ensure_ascii=False))
            self._tables[name] = out
        return self._tables[name]

    def text(self, source: str) -> str | None:
        kind, _, rest = source.partition(":")
        if kind == "file":
            if rest not in self._files:
                path = RESEARCH / rest
                self._files[rest] = (flat(path.read_text(encoding="utf-8", errors="replace"))
                                     if path.exists() else "")
            return self._files[rest] or None
        if kind in ("item", "vote", "card"):
            return self._table(kind).get(rest)
        return None


def check_file(name: str, sources: Sources) -> tuple[str, list[str]]:
    path = GRADES / f"{name}.jsonl"
    faults: list[str] = []
    if not path.exists():
        return f"grades: {name} missing", [f"{path} does not exist"]
    verdicts: Counter = Counter()
    quotes = found = 0
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if "a" not in row:
            continue  # the note a short file opens with
        verdict = row.get("verdict") or ""
        where = f"{path.name}:{number} ({row['a']}, {row['b']})"
        if verdict not in VERDICTS:
            faults.append(f"{where}: verdict {verdict!r} is not one the plan names")
            continue
        verdicts[verdict] += 1
        for side in ("a", "b"):
            quote, source = row.get(f"quote_{side}") or "", row.get(f"source_{side}") or ""
            if not quote and verdict == "unreadable":
                continue
            quotes += 1
            if not quote or not source:
                faults.append(f"{where}: no quote or no source for {side}")
                continue
            text = sources.text(source)
            if text is None:
                faults.append(f"{where}: source {source!r} not readable")
            elif flat(quote) not in text:
                faults.append(f"{where}: quote for {side} not found in {source}")
            else:
                found += 1
    graded = sum(verdicts.values())
    if name == "unlinked":
        tally = (f"{verdicts['same_matter']} same_matter (missed), {verdicts['related']} related, "
                 f"{verdicts['different']} different, {verdicts['partial']} partial, "
                 f"{verdicts['unreadable']} unreadable")
    else:
        tally = ", ".join(f"{verdicts[v]} {v}" for v in VERDICTS)
    return (f"grades: {name} {graded} graded: {tally}; quotes {found} of {quotes} found",
            faults)


def main() -> int:
    sources = Sources()
    status = 0
    for name in FILES:
        line, faults = check_file(name, sources)
        print(line)
        for fault in faults:
            print(f"  FAULT {fault}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
