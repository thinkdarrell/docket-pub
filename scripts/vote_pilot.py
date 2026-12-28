"""The vote-linking pilot's files, read from its local copy. Writes to no database.

The pilot (plan `birmingham-vote-linking-pilot`) works on a copy of three years of
Birmingham's rows on the operator's machine (`scripts/pilot_snapshot.py`). This script
reads the database `DATABASE_URL` names through `docket.services.vote_pilot`, whose every
transaction is declared read-only, and writes files. Take the address from the copy's own
command first, so that nothing falls back to another database:

    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1

    python scripts/vote_pilot.py items --city SLUG --since DATE --until DATE --cache DIR --out-dir DIR

Writes the agenda items of the city's archived meetings of the window that are not headings
(a heading is a row with no leading item marker and no description), one JSON object a
line, to `items-tuning.jsonl` for the meetings whose class is `tuning` and to
`items-held.jsonl` for the `held_out` and `reserve` meetings, in the output directory. No
session of the pilot opens the held file until part two's rules are frozen. Each object
holds `item_id`, `meeting_id`, `clip`, `meeting_date`, `class`, `printed_number` (the number
of the title's leading marker, or `item_number` for a row with no marker), `marker`,
`is_consent`, `section` (the section heading of the agenda the item stands under, read from
the cached agenda text `--cache DIR/<clip>.txt`), `title`, `description` and `position` (the
item's place in its meeting in the order of its printed number, then its id). A second run
writes the same files. It prints, for each year,

    <year>: items=<n> headings left out=<n> with full text=<n> (<x>%) with a section=<n> (<x>%) consent=<n>
    <year>: section <heading>=<n>                     (one line per section heading seen)
    <year>: no section=<n>
    <year>: meetings with no agenda text=<n>

and then

    wrote: <file> items=<n>                           (the two files)

`items` counts the items that are not headings, and the two shares are of that number. An
item has full text when its description holds a character that is not white space. A
meeting with no agenda text is one that holds such an item and has no file in the cache.
Exit 0; 2 for an unknown city, with nothing written.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from docket.services import vote_pilot


def _share(part: int, whole: int) -> str:
    return f"{part / whole * 100:.1f}%" if whole else "0.0%"


def items_listing(years: dict) -> list[str]:
    lines = []
    for year in sorted(years):
        y = years[year]
        lines.append(
            f"{year}: items={y['items']} headings left out={y['headings']} "
            f"with full text={y['full_text']} ({_share(y['full_text'], y['items'])}) "
            f"with a section={y['with_section']} ({_share(y['with_section'], y['items'])}) consent={y['consent']}")
        lines += [f"{year}: section {heading}={y['sections'][heading]}" for heading in sorted(y["sections"])]
        lines.append(f"{year}: no section={y['items'] - y['with_section']}")
        lines.append(f"{year}: meetings with no agenda text={y['meetings_no_text']}")
    return lines


def _items(args) -> int:
    found = vote_pilot.list_items(args.city, args.since, args.until, args.cache)
    print("\n".join(items_listing(found["years"])), end="\n" if found["years"] else "")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, items in (("items-tuning.jsonl", found["tuning"]), ("items-held.jsonl", found["held"])):
        path = args.out_dir / name
        path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items))
        print(f"wrote: {path} items={len(items)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    items = commands.add_parser("items", help="write the items that are not headings, tuning and held apart")
    items.add_argument("--city", required=True)
    items.add_argument("--since", required=True, type=date.fromisoformat)
    items.add_argument("--until", required=True, type=date.fromisoformat)
    items.add_argument("--cache", required=True, type=Path, help="the directory of cached agenda texts, <clip>.txt")
    items.add_argument("--out-dir", required=True, type=Path)
    items.set_defaults(run=_items)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
