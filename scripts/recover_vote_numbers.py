"""Recover the number a minutes vote's own heading prints, from the city's minutes themselves.

The correction of stored votes (``scripts/correct_vote_resolution_numbers.py``)
reads the excerpt stored with each vote, which begins 1,500 characters before
the vote; a heading further back is not in it, and such a vote holds NULL. This
script reads the city's minutes for each first-writer minutes vote that holds
no number and whose stored text holds only its own tally and no heading
(``docket.services.vote_number_recovery``). With ``--old-numbers FILE``, a
listing the correction saved, only the votes that listing set to NULL are read,
and each is printed beside the number it held before.

``fetch`` asks the city for the minutes of those votes' meetings (and, with
``--old-numbers``, of the votes its ``link not found again`` lines name), one
request at a time and never less than two seconds apart, and keeps them in
``--cache DIR`` as ``minutes-<clip>.txt``, or ``minutes-<clip>.skip`` holding
why there is none. A meeting cached or skipped is not asked for again
(``--retry-skipped`` asks the skipped ones again), so a run stopped part way is
resumed by running it again. It writes nothing to the database, and prints:

    <date> clip <clip> <cached|fetched|skipped: reason>
    meetings=<n> fetched=<n> cached=<n> skipped=<n>

``dry-run`` reads the cache and the database, writes nothing to either, and
prints:

    city=<slug> candidates=<n>[ not in the old-numbers file=<n>]
    meetings=<n>
    recovered=<n> (same as the old number=<n>, differs from the old number=<n>, no old number=<n>)
    no heading in the passage=<n>
    vote not found in the text=<n>
    minutes not served=<n>
    no minutes link=<n>
    minutes not fetched=<n>
    unlinked votes the number tier would newly link=<n>

then one line per vote in id order, ``vote <id> <date> clip <clip>: <outcome>``:

    vote 41 2025-12-02 clip 1931: recovered 1970-25 (old 970-25) -> would link item 77
    vote 42 2025-12-02 clip 1931: no heading in the passage (old 55-25; its line: <the line that holds it>)
    vote 43 2025-12-02 clip 1931: no heading in the passage (old 56-25; not in the passage)
    vote 44 2025-12-02 clip 1931: vote not found in the text (old 57-25)

(the part in brackets is left out when there is no old number, and
``-> would link item <id>`` is printed only for a recovered vote with no active
link that the matcher's number tier would newly link), and last
``nothing written``. ``--out FILE`` also saves the listing; ``--passages FILE``
saves one JSON object per recovered or no-heading vote with the first and last
800 characters of its passage, for a person to read.

``apply`` prints the same and then writes the recovered numbers in one
statement, a vote written only while it still holds NULL; its last line is
``updated=<n>``. No vote link is written. A second ``apply`` prints
``updated=0``.

    python scripts/recover_vote_numbers.py fetch --city birmingham --cache DIR --old-numbers vote-numbers.txt
    python scripts/recover_vote_numbers.py dry-run --city birmingham --cache DIR --old-numbers vote-numbers.txt
    python scripts/recover_vote_numbers.py apply --city birmingham --cache DIR --old-numbers vote-numbers.txt

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). The undo of ``apply`` is one statement setting
NULL on the ids of the saved dry run's ``recovered`` lines. An unknown city
exits 2. Plan `birmingham-votes-carry-printed-numbers`, M1.
"""

import argparse
import json
import sys
from pathlib import Path

from docket.services import vote_number_recovery as recovery


def _old_part(vote: dict) -> str:
    """What follows the outcome on a vote's line."""
    old = vote["old"]
    if vote["outcome"] == recovery.RECOVERED:
        return f" {vote['number']}" + (f" (old {old})" if old else "")
    if not old:
        return ""
    if vote["outcome"] == recovery.NO_HEADING:
        if vote["old_line"] is None:
            return f" (old {old}; not in the passage)"
        return f" (old {old}; its line: {vote['old_line']})"
    return f" (old {old})"


def listing(plan: dict, *, old_given: bool) -> list[str]:
    counts = plan["counts"]
    first = f"city={plan['slug']} candidates={counts['candidates']}"
    if old_given:
        first += f" not in the old-numbers file={counts['not_in_old_numbers_file']}"
    lines = [
        first,
        f"meetings={counts['meetings']}",
        f"recovered={counts['recovered']} (same as the old number={counts['recovered_same_as_old']}, "
        f"differs from the old number={counts['recovered_differs_from_old']}, "
        f"no old number={counts['recovered_no_old']})",
        f"no heading in the passage={counts['no_heading']}",
        f"vote not found in the text={counts['not_found']}",
        f"minutes not served={counts['not_served']}",
        f"no minutes link={counts['no_minutes_link']}",
        f"minutes not fetched={counts['not_fetched']}",
        f"unlinked votes the number tier would newly link={counts['would_link']}",
    ]
    for vote in plan["votes"]:
        line = f"vote {vote['id']} {vote['meeting_date']} clip {vote['clip']}: {vote['outcome']}{_old_part(vote)}"
        if vote["would_link_item"] is not None:
            line += f" -> would link item {vote['would_link_item']}"
        lines.append(line)
    return lines


def passages(plan: dict) -> list[str]:
    return [
        json.dumps({
            "id": vote["id"],
            "outcome": vote["outcome"],
            "number": vote["number"],
            "old": vote["old"],
            "clip": vote["clip"],
            "meeting_date": str(vote["meeting_date"]),
            "passage_head": vote["passage_head"],
            "passage_tail": vote["passage_tail"],
        })
        for vote in plan["votes"]
        if vote["outcome"] in (recovery.RECOVERED, recovery.NO_HEADING)
    ]


def _fetch(args, old: dict | None) -> int:
    rows = recovery.fetch_minutes(args.city, args.cache, old, delay=args.delay,
                                  retry_skipped=args.retry_skipped)
    for row in rows:
        status = row["status"] if row["status"] != "skipped" else f"skipped: {row['reason']}"
        print(f"{row['meeting_date']} clip {row['clip']} {status}")
    tally = {status: sum(1 for row in rows if row["status"] == status)
             for status in ("fetched", "cached", "skipped")}
    print(f"meetings={len(rows)} fetched={tally['fetched']} cached={tally['cached']} skipped={tally['skipped']}")
    return 0


def _plan(args, old: dict | None) -> int:
    plan = recovery.plan_recovery(args.city, args.cache, old)
    text = "\n".join(listing(plan, old_given=old is not None))
    print(text)
    if args.command == "apply":
        print(f"updated={recovery.apply_recovery(args.city, plan)}")
        return 0
    if args.out is not None:
        args.out.write_text(text + "\n")
    if args.passages is not None:
        args.passages.write_text("".join(row + "\n" for row in passages(plan)))
    print("nothing written")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, help_text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--city", required=True, help="municipality slug")
        sub.add_argument("--cache", required=True, type=Path, metavar="DIR",
                         help="the directory the minutes texts are kept in")
        sub.add_argument("--old-numbers", type=Path, default=None, metavar="FILE",
                         help="a listing scripts/correct_vote_resolution_numbers.py saved; "
                              "only the votes it set to NULL are read")
        return sub

    fetch = command("fetch", "ask the city for the minutes that are not in the cache; writes no row")
    fetch.add_argument("--delay", type=float, default=recovery.MIN_DELAY, metavar="SECONDS",
                       help="seconds between requests (default and least: 2.0)")
    fetch.add_argument("--retry-skipped", action="store_true",
                       help="ask again for the meetings recorded as skipped")
    dry_run = command("dry-run", "print what would be recovered and write nothing")
    dry_run.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    dry_run.add_argument("--passages", type=Path, default=None, metavar="FILE",
                         help="save one JSON object per recovered or no-heading vote, with its passage")
    command("apply", "print the same and write the recovered numbers, only over NULL")
    args = parser.parse_args(argv)

    try:
        old = recovery.read_old_numbers(args.old_numbers) if args.old_numbers is not None else None
        if args.command == "fetch":
            return _fetch(args, old)
        return _plan(args, old)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
