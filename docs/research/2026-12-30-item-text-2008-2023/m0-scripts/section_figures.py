"""What `item_sections` of the agenda parser yields on the cached agendas of a copy's years.

Plan `birmingham-item-text-2008-2023`, M0. Read-only: one READ ONLY
transaction that SELECTs the copy's clip meetings; everything else is the
parser over `<cache>/<clip>.txt`. Prints counts and, for the years named by
`--show-lines`, the capital lines met; for every other year counts only.

    DATABASE_URL=<a copy> venv/bin/python <this file> --cache DIR [--show-lines YEAR ...]

Per year: the items `parse_agenda` finds (one per number per meeting, as
`item_sections` keys them), how many get a section and which, how many get
none, and two checks on whether the label is the heading the item stands
under:

  under an unlisted line: the items whose nearest line of capitals before
      their marker (after the previous marker) is not one of the parser's
      section or closing headings, so a heading the parser does not know may
      stand between the label it gives and the item;
  consent by marker: the items whose marker says CONSENT, by the label given.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import psycopg2

from docket.analysis import agenda_parser
from docket.analysis.agenda_parser import item_sections, parse_agenda

_CAPITALS = re.compile(r"[A-Z][A-Z ,&'/\-]{9,}")
_KNOWN = agenda_parser._SECTION_HEADINGS | agenda_parser._CLOSING_HEADINGS


def _unlisted_before(text: str) -> dict[str, str]:
    """item number -> the nearest unlisted line of capitals between the previous marker and its own."""
    found: dict[str, str] = {}
    end = 0
    for marker in agenda_parser._ITEM_MARKER_RE.finditer(text):
        between = agenda_parser._PAGE_HEADER_RE.sub("", text[end:marker.start()])
        end = marker.end()
        for line in reversed(between.split("\n")):
            stripped = line.strip(" \t")
            if not stripped:
                continue
            if _CAPITALS.fullmatch(stripped) and len(stripped.split()) >= 2:
                if stripped not in _KNOWN:
                    found.setdefault(marker.group("num"), stripped)
                break
            # the nearest non-blank line is not a line of capitals: the item follows a body
            break
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--show-lines", action="append", default=[], type=int, metavar="YEAR")
    args = parser.parse_args()

    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    with conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SELECT current_database()")
        name = cur.fetchone()[0]
        cur.execute(
            """SELECT extract(year FROM m.meeting_date)::int, m.external_id
                 FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id
                WHERE mu.slug = 'birmingham' AND m.meeting_type = 'council' AND m.external_id ~ '^[0-9]+$'
                ORDER BY 1, m.external_id::int""")
        clips = cur.fetchall()
    conn.close()

    by_year: dict[int, list[str]] = defaultdict(list)
    for year, clip in clips:
        by_year[year].append(clip)

    print(f"database {name}; cache {args.cache}")
    total = Counter()
    for year in sorted(by_year):
        tally = Counter()
        labels = Counter()
        consent_labels = Counter()
        lines = Counter()
        for clip in by_year[year]:
            tally["clip meetings"] += 1
            path = args.cache / f"{clip}.txt"
            if not path.exists():
                continue
            tally["with a cached text"] += 1
            text = path.read_text()
            parsed = parse_agenda(text)
            if not parsed:
                continue
            tally["with an item"] += 1
            sections = item_sections(text)
            consent = {}
            for item in parsed:
                consent.setdefault(item.item_number, item.is_consent)
            unlisted = _unlisted_before(text)
            for number, section in sections.items():
                tally["items"] += 1
                labels[section or "(none)"] += 1
                if section:
                    tally["with a section"] += 1
                if consent.get(number):
                    consent_labels[section or "(none)"] += 1
                if number in unlisted:
                    tally["under an unlisted line"] += 1
                    lines[unlisted[number]] += 1
            if sections and not any(sections.values()):
                tally["meetings where no item gets a section"] += 1
        items = tally["items"]
        share = tally["with a section"] / items if items else 0.0
        print(f"\nyear {year}: clip meetings {tally['clip meetings']}, with a cached text {tally['with a cached text']}, "
              f"with an item {tally['with an item']}; items {items}; with a section {tally['with a section']} "
              f"({share:.2%}); with none {items - tally['with a section']}; "
              f"meetings where no item gets a section {tally['meetings where no item gets a section']}; "
              f"items under an unlisted line of capitals {tally['under an unlisted line']} "
              f"({(tally['under an unlisted line'] / items if items else 0.0):.2%}), {len(lines)} distinct lines")
        print(f"  the 95% test (at least 95% of items get a section label): {'met' if share >= 0.95 else 'not met'}")
        for label, n in sorted(labels.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"  label {label}: {n} items, {consent_labels.get(label, 0)} of them CONSENT by marker")
        if year in args.show_lines:
            for line, n in sorted(lines.items(), key=lambda kv: (-kv[1], kv[0]))[:25]:
                print(f"  unlisted line ({n}): {line}")
        total["items"] += items
        total["with a section"] += tally["with a section"]
        total["under an unlisted line"] += tally["under an unlisted line"]
    if total["items"]:
        share = total["with a section"] / total["items"]
        print(f"\nall years of this copy: items {total['items']}; with a section {total['with a section']} ({share:.2%}); "
              f"under an unlisted line of capitals {total['under an unlisted line']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
