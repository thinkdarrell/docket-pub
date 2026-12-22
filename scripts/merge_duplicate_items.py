"""Merge a city's stored rows that are one agenda item, or only say which would be merged.

The clerk sometimes places two or more markers on the video for one agenda
item, and each became a stored row. This script reads the city's archived
council meetings in the window (``docket.services.item_merge.find_groups``)
and prints:

    city=<slug> window=<since>..<until>
    <date> clip <clip> item <n>: rows <id>, <id>; survivor <id> (<why>); retires <id>, <id>
    <date> clip <clip> item <n>: same number, different text: rows <id>, <id> | <id>
    groups=<n> rows to retire=<n> numbers with different text=<n>

A group line is two or more rows of one meeting whose titles begin with a
marker of the same number and whose text agrees; the survivor is the only
withdrawn row, else the row with the earliest video time, else the lowest id.
A ``same number, different text`` line lists rows of one number that do not
all agree, one set of agreeing rows between each ``|``; such sets are never
merged with each other.

Without both ``--apply`` and ``--yes`` that is all, and the last line is
``nothing written`` (or ``nothing written; --apply --yes writes`` when one of
the two was given). With both, each group is merged in a transaction of its
own, printing

    <date> clip <clip> item <n>: merged <id>, <id> into <id>

or ``<date> clip <clip> item <n>: FAULT, rolled back: <error>`` for a group
that failed, and then ``groups merged=<n> rows retired=<n> faulted=<n>``. The
exit status is 0, 1 when a group faulted, or 2 for an unknown city. A second
run finds no group it merged before.

    python scripts/merge_duplicate_items.py --city birmingham --since 2024-01-01 --until 2026-12-31 --out merge-plan.txt
    python scripts/merge_duplicate_items.py --city birmingham --since 2024-01-01 --until 2026-12-31 --apply --yes

A merge is not undone by a command: each retired row and every dependent that
could not be moved are kept whole in ``agenda_item_redirects``, and the retired
address ``/al/<slug>/items/<id>/`` answers 301 to the survivor. Run it only
after migration 052 is applied and the web service that redirects is deployed.
Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). Plan `birmingham-items-match-city-documents`, M6.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from docket.services import item_merge


def _ids(ids: list[int]) -> str:
    return ", ".join(str(item_id) for item_id in ids)


def _where(entry: dict) -> str:
    return f"{entry['date'].isoformat()} clip {entry['clip']} item {entry['number']}"


def listing(found: dict) -> list[str]:
    totals = found["totals"]
    lines = [f"city={found['slug']} window={found['since'].isoformat()}..{found['until'].isoformat()}"]
    lines += [
        f"{_where(group)}: rows {_ids(group['ids'])}; survivor {group['survivor_id']} ({group['reason']}); "
        f"retires {_ids(group['retired_ids'])}"
        for group in found["groups"]
    ]
    lines += [
        f"{_where(entry)}: same number, different text: rows {' | '.join(_ids(ids) for ids in entry['ids'])}"
        for entry in found["differing"]
    ]
    lines.append(
        f"groups={totals['groups']} rows to retire={totals['rows_to_retire']} "
        f"numbers with different text={totals['numbers_differing']}"
    )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--city", required=True, help="municipality slug")
    parser.add_argument("--since", required=True, type=date.fromisoformat, help="first meeting date, YYYY-MM-DD")
    parser.add_argument("--until", required=True, type=date.fromisoformat, help="last meeting date, YYYY-MM-DD")
    parser.add_argument("--apply", action="store_true", help="merge the groups; needs --yes as well")
    parser.add_argument("--yes", action="store_true", help="write; without it and --apply, print the groups and write nothing")
    parser.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    args = parser.parse_args(argv)

    try:
        found = item_merge.find_groups(args.city, args.since, args.until)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    text = "\n".join(listing(found))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")

    if not (args.apply and args.yes):
        print("nothing written; --apply --yes writes" if args.apply or args.yes else "nothing written")
        return 0

    merged = retired = faulted = 0
    for group in found["groups"]:
        try:
            result = item_merge.merge_group(group["survivor_id"], group["retired_ids"])
        except Exception as exc:  # one group's fault must not stop the groups after it
            faulted += 1
            print(f"{_where(group)}: FAULT, rolled back: {(str(exc).splitlines() or [type(exc).__name__])[0]}")
            continue
        merged += 1
        retired += len(result["retired"])
        print(f"{_where(group)}: merged {_ids(result['retired'])} into {result['survivor_id']}")
    print(f"groups merged={merged} rows retired={retired} faulted={faulted}")
    return 1 if faulted else 0


if __name__ == "__main__":
    sys.exit(main())
