"""Match a city's stored agenda items to its agenda PDFs: fetch the PDFs, and say what would change.

For most archived Birmingham council meetings the stored agenda item holds
the label on the city's video player, cut at about 255 characters, and not the
text of the agenda PDF the city publishes for the same meeting. This script
has two sub-commands, and neither writes to the database.

``fetch`` downloads the agenda PDF of every archived council meeting of the
window into the cache directory, one request at a time with ``--delay``
seconds (never fewer than 2.0) after every request, and saves each PDF's
text beside it. A file already in the cache is not asked for again; with
``--seed DIR`` a file ``DIR/agenda-<clip>.pdf`` is copied in place of a
download. A meeting with no agenda link, or whose fetch failed, is recorded
as ``<clip>.skip`` and not asked for again without ``--retry-skipped``. It
prints one line per meeting and then

    fetched=<n> seeded=<n> cached=<n> skipped=<n>

``dry-run`` reads the stored rows of the same meetings and the cached texts
(``docket.services.agenda_text``, whose rules are
``docket.analysis.agenda_match``'s) and prints:

    city=<slug> window=<since>..<until> meetings=<n>
    planned=<n> skipped=<n>
    skipped, <reason>=<n>                         (one line per reason)
    rows by outcome: <outcome>=<n> ...
    rows that would change=<n> (<year>=<n>, ...)
    items to insert=<n>
    unmatched=<n> of <n> rows with a marker (<x>%)
    values that would change: is_consent=<n> sponsor=<n> dollars_amount=<n> topic=<n>
    values that would become empty=<n>
    would become empty: item <id> <column>        (one line per value)
    hearings, old title against new: newly read=<n> date newly found=<n> no longer read=<n> date differs=<n> same=<n>
    merge groups=<n> rows a merge would retire=<n>
    changed rows dated 2025-01-01 or later=<n> (<status>=<n>, ...)
    changed rows dated before 2025-01-01=<n> (<status>=<n>, ...)
    description bytes to add=<n>
    skipped: <date> clip <clip> <reason>          (one line per skipped meeting)
    nothing written

Rows by outcome and the unmatched share are counted over every meeting that
was compared with its PDF; the rest over the meetings planned. With
``--out FILE`` the whole plan is saved as JSON lines: the first line holds
the totals, and each line after it one meeting with every old and new value,
every unmatched row with its stored title, the PDF title it was compared
with, and the offset and twenty characters either side of the first place
the two differ.

``dry-run`` exits 0, or 4 after the line ``STOP: unmatched share <x>% is
above 5%`` when more than 5% of the rows that carry an item marker match no
PDF item. Both sub-commands exit 2 for an unknown city.

    python scripts/match_agenda_text.py fetch --city birmingham --since 2024-01-01 --until 2026-12-31 --seed DIR
    python scripts/match_agenda_text.py dry-run --city birmingham --since 2024-01-01 --until 2026-12-31 --out agenda-text-plan.jsonl

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). Plan `birmingham-items-match-city-documents`, M3.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from docket.services import agenda_text

DEFAULT_CACHE = Path("data/archived_agendas/text-backfill")


def _counts(counts: dict) -> str:
    return ", ".join(f"{key}={counts[key]}" for key in sorted(counts, key=str))


def _percent(share: float) -> str:
    return f"{share * 100:.2f}%"


def listing(plan: dict) -> list[str]:
    totals = plan["totals"]
    skipped = totals["meetings_skipped"]
    hearings = totals["hearings"]
    columns = totals["columns_to_change"]
    lines = [
        f"city={plan['slug']} window={plan['since']}..{plan['until']} meetings={totals['meetings']}",
        f"planned={totals['meetings_planned']} skipped={sum(skipped.values())}",
    ]
    lines += [f"skipped, {reason}={skipped[reason]}" for reason in sorted(skipped)]
    lines += [
        "rows by outcome: " + " ".join(f"{k}={v}" for k, v in totals["rows_by_outcome"].items()),
        f"rows that would change={totals['rows_to_change']} ({_counts(totals['rows_to_change_by_year'])})",
        f"items to insert={totals['items_to_insert']}",
        f"unmatched={totals['unmatched_rows']} of {totals['marker_rows']} rows with a marker "
        f"({_percent(totals['unmatched_share'])})",
        "values that would change: " + " ".join(f"{k}={v}" for k, v in columns.items()),
        f"values that would become empty={len(totals['values_to_become_empty'])}",
    ]
    lines += [f"would become empty: item {v['id']} {v['column']}" for v in totals["values_to_become_empty"]]
    lines += [
        "hearings, old title against new: "
        f"newly read={hearings['newly_read']} date newly found={hearings['date_newly_found']} "
        f"no longer read={hearings['no_longer_read']} date differs={hearings['date_differs']} "
        f"same={hearings['same']}",
        f"merge groups={totals['merge_groups']} rows a merge would retire={totals['merge_rows_to_retire']}",
        f"changed rows dated {agenda_text.AI_RERUN_SINCE} or later={totals['ai_rerun_rows']} "
        f"({_counts(totals['ai_rerun_rows_by_status'])})",
        f"changed rows dated before {agenda_text.AI_RERUN_SINCE}={totals['before_ai_rerun_rows']} "
        f"({_counts(totals['before_ai_rerun_rows_by_status'])})",
        f"description bytes to add={totals['description_bytes_to_add']}",
    ]
    lines += [
        f"skipped: {m['date']} clip {m['clip']} {m['reason']}"
        for m in plan["meetings"] if m["status"] == "skipped"
    ]
    return lines


def write_plan(plan: dict, path: Path) -> None:
    """Save a plan as JSON lines: the totals, then one line per meeting."""
    head = {"kind": "totals", "slug": plan["slug"], "since": plan["since"], "until": plan["until"],
            "stop": plan["stop"], "totals": plan["totals"]}
    with path.open("w") as out:
        out.write(json.dumps(head, default=str) + "\n")
        for meeting in plan["meetings"]:
            out.write(json.dumps({"kind": "meeting", **meeting}, default=str) + "\n")


def _fetch(args) -> int:
    meetings = agenda_text.list_window(args.city, args.since, args.until)
    dates = {str(m["external_id"]): m["meeting_date"] for m in meetings}
    results = agenda_text.fetch_agendas(
        meetings, args.cache, seed_dir=args.seed, delay=args.delay, retry_skipped=args.retry_skipped)
    counts = dict.fromkeys(("fetched", "seeded", "cached", "skipped"), 0)
    for result in results:
        counts[result["status"]] += 1
        reason = f" {result['reason']}" if result["reason"] else ""
        print(f"{dates[result['clip']]} clip {result['clip']} {result['status']}{reason}")
    print(" ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


def _dry_run(args) -> int:
    plan = agenda_text.plan_window(args.city, args.since, args.until, args.cache)
    print("\n".join(listing(plan)))
    if args.out is not None:
        write_plan(plan, args.out)
    print("nothing written")
    if plan["stop"]:
        print(f"STOP: unmatched share {_percent(plan['totals']['unmatched_share'])} is above "
              f"{agenda_text.UNMATCHED_STOP_SHARE * 100:.0f}%")
        return 4
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def window(sub):
        sub.add_argument("--city", required=True, help="municipality slug")
        sub.add_argument("--since", required=True, type=date.fromisoformat, metavar="YYYY-MM-DD",
                         help="first meeting date of the window")
        sub.add_argument("--until", required=True, type=date.fromisoformat, metavar="YYYY-MM-DD",
                         help="last meeting date of the window")
        sub.add_argument("--cache", type=Path, default=DEFAULT_CACHE, metavar="DIR",
                         help=f"the cache directory (default {DEFAULT_CACHE})")

    fetch = commands.add_parser("fetch", help="download the window's agenda PDFs into the cache")
    window(fetch)
    fetch.add_argument("--seed", type=Path, default=None, metavar="DIR",
                       help="copy DIR/agenda-<clip>.pdf in place of a download when it is there")
    fetch.add_argument("--delay", type=float, default=agenda_text.MIN_DELAY,
                       help="seconds after every request (default and least 2.0)")
    fetch.add_argument("--retry-skipped", action="store_true",
                       help="ask again for a meeting recorded as skipped")
    fetch.set_defaults(run=_fetch)

    dry_run = commands.add_parser("dry-run", help="print what would change and write nothing")
    window(dry_run)
    dry_run.add_argument("--out", type=Path, default=None, metavar="FILE",
                         help="save the whole plan to this file as JSON lines")
    dry_run.set_defaults(run=_dry_run)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
