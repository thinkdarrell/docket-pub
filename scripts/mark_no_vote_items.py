"""Mark the agenda items whose own documents say why no vote was taken on them: list them, write the value,
and check it (`docket.services.no_vote_items`; the rules are `docket.analysis.no_vote_reason`'s).

An item no vote is linked to may have been withdrawn, deferred or referred to a committee, or be a notice the
council only received. Where the city's agenda or its minutes say so in words, `agenda_items.no_vote_reason`
holds which, and the item's page prints one sentence with a link to that document. An item whose vote was taken
and is not linked, or of which the documents say nothing, gets no value: "no vote found" is never one.

    python scripts/mark_no_vote_items.py list --city birmingham --year Y --cache DIR --agendas DIR [--hold-clips FILE] --out FILE

`list` reads, and writes nothing but FILE. `--cache` holds the minutes texts as `minutes-<clip>.txt`, `--agendas` the
agenda texts as `<clip>.txt` (the cache of `scripts/match_agenda_text.py fetch`), and `--hold-clips` names the
meetings left out, one clip a line. It prints one line for each item the documents give a value,

    item <id> clip <clip> <date> no. <printed number>: <value> (<agenda or minutes>): <that document's words>

and after an item that already has one, ` [already marked]` or ` [marked <value>, left alone]`; then

    city=<slug> year=<Y> meetings=<m> held=<h> without agenda text=<n> without minutes text=<n>
    items=<n> linked=<n> the rematch would link=<n> duplicate rows=<n> asked=<n>
    withdrawn=<n> deferred=<n> referred=<n> communication=<n> presentation=<n> hearing=<n> tabled=<n> held_over=<n> preliminary=<n> nomination=<n> no_action=<n>
    no value=<n> (no_text=<n> no_minutes=<n> consent_vote=<n> roll_call=<n> elsewhere=<n> nowhere=<n>) withheld=<n>
    would mark=<N> already marked=<n> marked otherwise=<n>
    list: FILE
    nothing written

`asked` are the items with no link, and the values and `no value` add up to it. `no value` counts by what the
minutes hold of the item: most often a vote (`consent_vote`, `roll_call`) whose link is missing. `withheld` are those of
them a rule gave a value and a roll call in the minutes that may be the item's took back.

    python scripts/mark_no_vote_items.py apply --city birmingham --year Y --list FILE --expect N --save FILE [--yes]

`apply` writes the value of each item of `list`'s file, `--expect` being its `would mark`. Without `--yes` it is a
dry run. An item that has gained a link or a value since, or whose title or description has changed, is passed
over and counted. The rows are saved to `--save`, a file that does not exist, before the one statement runs. It
prints

    would mark=<n> expected=<N> skipped=<n> (no such item=<n> has a value=<n> has an active link=<n> other words=<n>)

and then `nothing written; --yes writes`, or `marked=<n> saved=<FILE>`; or only `nothing to do`, when no item of the
file is left to mark, which is every second run.

    python scripts/mark_no_vote_items.py check --city birmingham

`check` counts the city's items by value, prints a line for each item that has a value and an active vote link (the
one fault), and ends `check: ok` or `check: FAILED`. Reads only.

Exit 0; 1 for an unknown city; 2 for a file or an argument that is wrong; 3 for a refused write (the count is not
the file's, the row count is not the standing rows', the database has no migration 056); 4 for a failed check.
Plan `birmingham-vote-rematch`, M6.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from docket.services import no_vote_items
from docket.services.agenda_text import read_hold_clips
from docket.services.heading_links import (
    DRY_RUN,
    NOT_AS_EXPECTED,
    NOTHING_TO_DO,
    Refused,
)

CHECK_FAILED = 4


def _figures(counts: dict) -> str:
    return " ".join(f"{name}={n}" for name, n in counts.items())


def listing_lines(listing: dict) -> list[str]:
    """What `list` prints of a listing: a line an item, then the counts."""
    counts = listing["counts"]
    lines = []
    for item in listing["items"]:
        said = "" if item["state"] == no_vote_items.WOULD_MARK else f" [{item['state']}]"
        lines.append(f"item {item['item_id']} clip {item['clip']} {item['meeting_date']} no. {item['printed_number']}: "
                     f"{item['no_vote_reason']} ({item['source']}): {item['words']}{said}")
    lines += [
        (f"city={listing['slug']} year={listing['year']} meetings={counts['meetings']} held={counts['held']} "
         f"without agenda text={counts['no_agenda_text']} without minutes text={counts['no_minutes_text']}"),
        (f"items={counts['items']} linked={counts['linked']} the rematch would link={counts['planned']} "
         f"duplicate rows={counts['duplicates']} asked={counts['asked']}"),
        _figures(counts["by_reason"]),
        f"no value={sum(counts['no_value'].values())} ({_figures(counts['no_value'])}) withheld={counts['withheld']}",
        (f"would mark={counts['would_mark']} already marked={counts['already_marked']} "
         f"marked otherwise={counts['marked_otherwise']}"),
    ]
    if not listing["migrated"]:
        lines.append(f"migration {no_vote_items.MIGRATION} is not applied: a writing run would be refused")
    return lines


def _list(args) -> int:
    for directory in (args.cache, args.agendas):
        if not directory.is_dir():
            print(f"{directory} is not a directory", file=sys.stderr)
            return 2
    try:
        hold = read_hold_clips(args.hold_clips) if args.hold_clips is not None else []
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    listing = no_vote_items.list_no_vote_items(args.city, args.year, minutes_dir=args.cache, agendas_dir=args.agendas,
                                               hold_clips=hold)
    args.out.write_text(json.dumps(listing, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\n".join([*listing_lines(listing), f"list: {args.out}", "nothing written"]))
    return 0


def _apply(args) -> int:
    try:
        listing = json.loads(args.list.read_text(encoding="utf-8"))
        if (listing["slug"], listing["year"]) != (args.city, args.year):
            print(f"{args.list} lists {listing['slug']} {listing['year']}, not {args.city} {args.year}", file=sys.stderr)
            return 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"{args.list} is not a file `list` wrote: {exc!r}", file=sys.stderr)
        return 2
    try:
        result = no_vote_items.apply_no_vote(args.city, listing, expect=args.expect, save_path=args.save, write=args.yes)
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Refused as exc:
        print(str(exc), file=sys.stderr)
        return 3
    if result["outcome"] == NOT_AS_EXPECTED:
        print(f"refused: --expect {args.expect} where the list has would mark={result['listed']}; nothing written",
              file=sys.stderr)
        return 3
    if result["outcome"] == NOTHING_TO_DO:
        print("nothing to do")
        return 0
    print(f"would mark={result['would_mark']} expected={args.expect} skipped={sum(result['skipped'].values())} "
          f"({_figures(result['skipped'])})")
    print("nothing written; --yes writes" if result["outcome"] == DRY_RUN
          else f"marked={result['marked']} saved={result['save_path']}")
    return 0


def _check(args) -> int:
    try:
        result = no_vote_items.check_no_vote(args.city)
    except Refused as exc:
        print(str(exc), file=sys.stderr)
        return 3
    print("\n".join([
        f"city={result['slug']} items={result['items']} with a value={result['marked']}",
        _figures(result["by_reason"]),
        *(f"item {fault['item_id']} clip {fault['clip']} {fault['meeting_date']}: {fault['no_vote_reason']}, "
          "and has an active vote link" for fault in result["linked_and_marked"]),
        f"a value on an item with an active vote link={len(result['linked_and_marked'])}",
        "check: ok" if result["ok"] else "check: FAILED",
    ]))
    return 0 if result["ok"] else CHECK_FAILED


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    listed = commands.add_parser("list", help="print the items whose documents say why no vote was taken; writes no row")
    listed.add_argument("--city", required=True, help="municipality slug")
    listed.add_argument("--year", required=True, type=int, metavar="Y")
    listed.add_argument("--cache", required=True, type=Path, metavar="DIR", help="the minutes texts, minutes-<clip>.txt")
    listed.add_argument("--agendas", required=True, type=Path, metavar="DIR", help="the agenda texts, <clip>.txt")
    listed.add_argument("--hold-clips", type=Path, default=None, metavar="FILE", help="clips to leave out, one per line")
    listed.add_argument("--out", required=True, type=Path, metavar="FILE", help="save the listing as JSON, for apply")
    apply = commands.add_parser("apply", help="write the values of a listing; a dry run without --yes")
    apply.add_argument("--city", required=True, help="municipality slug")
    apply.add_argument("--year", required=True, type=int, metavar="Y")
    apply.add_argument("--list", required=True, type=Path, metavar="FILE", help="the file `list --out` wrote")
    apply.add_argument("--expect", required=True, type=int, metavar="N", help="the listing's `would mark`")
    apply.add_argument("--save", required=True, type=Path, metavar="FILE",
                       help="where the rows are saved before they are written; never written over")
    apply.add_argument("--yes", action="store_true", help="write: one statement, one column")
    check = commands.add_parser("check", help="count the city's items by value, and the faults; writes no row")
    check.add_argument("--city", required=True, help="municipality slug")
    args = parser.parse_args(argv)
    try:
        return {"list": _list, "apply": _apply, "check": _check}[args.command](args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
