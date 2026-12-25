"""Recover the number a minutes vote's own heading prints, from the city's minutes themselves.

The correction of stored votes (``scripts/correct_vote_resolution_numbers.py``)
reads the excerpt stored with each vote, which begins 1,500 characters before
the vote; a heading further back is not in it, and such a vote holds NULL. This
script reads the city's minutes for each first-writer minutes vote that holds
no number and whose own text, as stored, holds only its own tally and no
heading (``docket.services.vote_number_recovery``). With ``--old-numbers
FILE``, a listing the correction saved, only the votes that listing set to NULL
are read, and each is printed beside the number it held before. A number is
stored only where the vote's own passage in the minutes holds one heading
number, and not for a vote a written ruling holds back (``--withhold FILE``).

``fetch`` asks the city for the minutes of those votes' meetings (and, with
``--old-numbers``, of the votes its ``link not found again`` lines name), one
request at a time and never less than two seconds apart, and keeps them in
``--cache DIR`` as ``minutes-<clip>.txt``, or ``minutes-<clip>.skip`` holding
why there is none. A meeting cached or skipped is not asked for again
(``--retry-skipped`` asks the skipped ones again), so a run stopped part way is
resumed by running it again. It writes nothing to the database, and prints:

    <date> clip <clip> <cached|fetched|skipped: reason>
    skipped for no PDF with text=<n>; --retry-skipped asks the city for these again
    meetings=<n> fetched=<n> cached=<n> skipped=<n>

The reason of a skipped meeting is ``no minutes link`` or ``no PDF with text
came back (the city served none, or the request failed)``: the two cases of
the second cannot be told apart from the answer, and the downloader's own
error line, when a request failed, is printed to the terminal above it. The
second line is printed only when a meeting was skipped for the second reason.

``dry-run`` reads the cache and the database, writes nothing to either, and
prints:

    city=<slug> candidates=<n>[ not in the old-numbers file=<n>]
    meetings=<n>
    recovered=<n> (same as the old number=<n>, differs from the old number=<n>, no old number=<n>)
    more than one heading in the passage=<n>
    withheld by a written ruling=<n>[ rulings that name a vote not otherwise recovered=<n>]
    no heading in the passage=<n>
    vote not found in the text=<n>
    minutes not read=<n>
    no minutes link=<n>
    minutes not fetched=<n>
    unlinked votes the number tier would newly link=<n>

then one line per vote in id order, ``vote <id> <date> clip <clip>: <outcome>``:

    vote 41 2025-12-02 clip 1931: recovered 1970-25 (old 970-25) -> would link item 77
    vote 42 2025-12-02 clip 1931: no heading in the passage (old 55-25; its line: <the line that holds it>)
    vote 43 2025-12-02 clip 1931: no heading in the passage (old 56-25; not in the passage)
    vote 44 2025-12-02 clip 1931: vote not found in the text (old 57-25)
    vote 45 2025-12-02 clip 1931: more than one heading in the passage (old 10-112; 2 headings, the last 1197-10)
    vote 46 2025-12-02 clip 1931: withheld by a written ruling (old 58-25; its heading 358-08)
    vote 47 2025-12-02 clip 1931: minutes not read (old 59-25)

(``old <old>`` is left out when there is no old number, and the brackets with
it when nothing else stands in them, and ``-> would link item <id>`` is
printed only for a recovered vote with no active link that the matcher's
number tier would newly link), and last ``nothing written``. A vote whose
passage holds more than one distinct heading number stores nothing: the last
of them is printed and is not known to be the vote's. ``--withhold FILE``
names a Markdown file of written rulings, one list line per vote,
``- vote <id> | withhold | <reason>``: a vote it names that would otherwise be
recovered is listed ``withheld by a written ruling`` and stores nothing, and
the second half of the ``withheld`` total, printed only with the flag, counts
the rulings that name no such vote. A file that does not parse exits 2 before
the database is read. ``--out FILE`` also saves the listing; ``--passages
FILE`` saves one JSON object per recovered, withheld, several-headings or
no-heading vote, for a person to read: the first and last 800 characters of
its passage, its heading numbers (``headings``), the last heading line
(``heading_line``), the 300 characters after it (``after_heading``), the last
400 characters of the passage (``motion``), the passage's length and the
distance from that heading line to the tally (``heading_to_tally``).

``apply`` prints the same and then writes the recovered numbers in one
statement, a vote written only while it still holds NULL; its last line is
``updated=<n>``. No vote link is written, and no vote ``--withhold`` names is
written. A second ``apply`` prints ``updated=0``.

``links`` reads the ``link not found again: vote <id> item <id>`` lines of the
saved listing: links the matcher's number tier would not make again with the
number the vote now holds. It writes nothing to the database, and prints:

    links in the old-numbers file=<n>
    still active=<n> inactive=<n> no such link=<n>
    found again with the number held or recovered=<n>
    next match: same item=<n> another item=<n> none=<n> consent block=<n>
    passage from the minutes=<n> from the stored window=<n>

then one numbered line per link in the file's order:

    1. vote 41 item 77 2025-12-02 clip 1931: old 970-25 now NULL recovered 1970-25; active; found again yes; next match none
    2. vote 42 item 78 2025-12-02 clip 1931: old 55-25 now NULL; active; found again no; next match item 79 by item_number
    3. vote 43 item 80 2025-12-02 clip 1931: old 56-25 now 57-25; inactive; found again no; next match item 80 by text_similarity (same item)
    4. vote 44 item 81 2025-12-02 clip 1931: old 58-25 now NULL; active; found again no; next match consent block

``next match`` is what the worker's next daily matching would do with the vote
were the link hidden, with the number the vote will hold once the recovery is
applied (the ``recovered`` number when the line shows one, else the number it
holds now): ``none`` also for a vote that has another active link
(the matcher takes up only a vote with none), and ``(same item)`` means the
matcher would choose this item again, which leaves the link hidden. ``old`` is
``unknown`` when the listing has no line for the vote, and a vote that does
not exist or is not the city's prints ``unknown`` for its date, clip and
number and ``no such link``. ``--out FILE`` (required) takes one JSON object
per link in the same order, with its number ``k``, the vote's passage (from
the cached minutes when the vote is found in them, else from its stored
text), the item's title and description, and the other links around it. With
``--withhold FILE`` a vote the file names has no ``recovered`` number, and its
next match is asked with the number it holds now.

``deactivate`` reads a file of written rulings, Markdown with one list line
per link, ``- vote <id> item <id> | keep | <reason>`` or
``- vote <id> item <id> | deactivate | <reason>``, and prints:

    rulings=<n> keep=<n> deactivate=<n>
    links in the old-numbers file with no ruling=<n>
    rulings for a link the file does not name=<n>
    vote <id> item <id>: <state>
    would deactivate=<n>
    nothing written

The second and third lines are printed only with ``--expect FILE``, a saved
listing whose ``link not found again`` lines the rulings should cover. There
is one ``vote`` line per ``deactivate`` ruling, its state ``would deactivate``,
``already inactive``, ``no such link``, ``manual, left alone``,
``not a resolution_number link, left alone`` or
``not a first-writer minutes vote of <city>, left alone``. With ``--apply``
one statement sets ``is_active`` false on the links that read
``would deactivate`` and the last line is ``deactivated=<n>``; no row is
deleted. A second ``--apply`` prints ``already inactive`` for each and
``deactivated=0``. A rulings file that does not parse exits 2 before the
database is read.

    python scripts/recover_vote_numbers.py fetch --city birmingham --cache DIR --old-numbers vote-numbers.txt
    python scripts/recover_vote_numbers.py dry-run --city birmingham --cache DIR --old-numbers vote-numbers.txt
    python scripts/recover_vote_numbers.py apply --city birmingham --cache DIR --old-numbers vote-numbers.txt
    python scripts/recover_vote_numbers.py links --city birmingham --cache DIR --old-numbers vote-numbers.txt --out links.jsonl
    python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings rulings.md --expect vote-numbers.txt

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). The undo of ``apply`` is one statement setting
NULL on the ids of the saved dry run's ``recovered`` lines; the undo of
``deactivate --apply`` is one statement setting ``is_active`` true on the
pairs it listed as ``would deactivate``, good until the matcher has given such
a vote another link. An unknown city exits 2. Plan
`birmingham-votes-carry-printed-numbers`, M1, M2 and M6.
"""

import argparse
import json
import logging
import sys
from pathlib import Path

from docket.services import vote_number_recovery as recovery


def _old_part(vote: dict) -> str:
    """What follows the outcome on a vote's line."""
    old = vote["old"]
    if vote["outcome"] == recovery.RECOVERED:
        return f" {vote['number']}" + (f" (old {old})" if old else "")
    old_first = f"old {old}; " if old else ""
    if vote["outcome"] == recovery.SEVERAL_HEADINGS:
        return f" ({old_first}{len(vote['headings'])} headings, the last {vote['headings'][-1]})"
    if vote["outcome"] == recovery.WITHHELD:
        return f" ({old_first}its heading {vote['headings'][-1]})"
    if not old:
        return ""
    if vote["outcome"] == recovery.NO_HEADING:
        if vote["old_line"] is None:
            return f" (old {old}; not in the passage)"
        return f" (old {old}; its line: {vote['old_line']})"
    return f" (old {old})"


def listing(plan: dict, *, old_given: bool, withhold_given: bool = False) -> list[str]:
    counts = plan["counts"]
    first = f"city={plan['slug']} candidates={counts['candidates']}"
    if old_given:
        first += f" not in the old-numbers file={counts['not_in_old_numbers_file']}"
    withheld = f"withheld by a written ruling={counts['withheld']}"
    if withhold_given:
        withheld += f" rulings that name a vote not otherwise recovered={counts['withheld_not_recovered']}"
    lines = [
        first,
        f"meetings={counts['meetings']}",
        f"recovered={counts['recovered']} (same as the old number={counts['recovered_same_as_old']}, "
        f"differs from the old number={counts['recovered_differs_from_old']}, "
        f"no old number={counts['recovered_no_old']})",
        f"more than one heading in the passage={counts['several_headings']}",
        withheld,
        f"no heading in the passage={counts['no_heading']}",
        f"vote not found in the text={counts['not_found']}",
        f"minutes not read={counts['not_read']}",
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
            "headings": vote["headings"],
            "heading_line": vote["heading_line"],
            "after_heading": vote["after_heading"],
            "motion": vote["motion"],
            "passage_length": vote["passage_length"],
            "heading_to_tally": vote["heading_to_tally"],
        })
        for vote in plan["votes"]
        if vote["outcome"] in (recovery.RECOVERED, recovery.WITHHELD, recovery.SEVERAL_HEADINGS,
                               recovery.NO_HEADING)
    ]


def _fetch(args, old: dict | None) -> int:
    rows = recovery.fetch_minutes(args.city, args.cache, old, delay=args.delay,
                                  retry_skipped=args.retry_skipped)
    for row in rows:
        status = row["status"] if row["status"] != "skipped" else f"skipped: {row['reason']}"
        print(f"{row['meeting_date']} clip {row['clip']} {status}")
    tally = {status: sum(1 for row in rows if row["status"] == status)
             for status in ("fetched", "cached", "skipped")}
    no_text = sum(1 for row in rows if row["status"] == "skipped" and row["reason"] == recovery.SKIP_NO_TEXT)
    if no_text:
        print(f"skipped for no PDF with text={no_text}; --retry-skipped asks the city for these again")
    print(f"meetings={len(rows)} fetched={tally['fetched']} cached={tally['cached']} skipped={tally['skipped']}")
    return 0


def _plan(args, old: dict | None, withheld: dict | None) -> int:
    plan = recovery.plan_recovery(args.city, args.cache, old, withheld)
    text = "\n".join(listing(plan, old_given=old is not None, withhold_given=withheld is not None))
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


def _shown(value) -> str:
    return "unknown" if value is None else str(value)


def _next_match_part(next_match) -> str:
    if next_match is None:
        return "none"
    if next_match == recovery.CONSENT_BLOCK:
        return recovery.CONSENT_BLOCK
    same = " (same item)" if next_match["same_item"] else ""
    return f"item {next_match['item_id']} by {next_match['method']}{same}"


def _link_state(record: dict) -> str:
    if record["link"] is None:
        return "no such link"
    return "active" if record["link"]["is_active"] else "inactive"


def link_listing(records: list[dict]) -> list[str]:
    states = [_link_state(record) for record in records]
    matches = [record["next_match"] for record in records]
    same = sum(1 for match in matches if isinstance(match, dict) and match["same_item"])
    another = sum(1 for match in matches if isinstance(match, dict) and not match["same_item"])
    lines = [
        f"links in the old-numbers file={len(records)}",
        f"still active={states.count('active')} inactive={states.count('inactive')} "
        f"no such link={states.count('no such link')}",
        f"found again with the number held or recovered={sum(1 for record in records if record['found_again'])}",
        f"next match: same item={same} another item={another} "
        f"none={sum(1 for match in matches if match is None)} "
        f"consent block={sum(1 for match in matches if match == recovery.CONSENT_BLOCK)}",
        "passage from the minutes="
        f"{sum(1 for record in records if record['passage_source'] == recovery.FROM_MINUTES)} "
        "from the stored window="
        f"{sum(1 for record in records if record['passage_source'] == recovery.FROM_WINDOW)}",
    ]
    for k, (record, state) in enumerate(zip(records, states), 1):
        if record["vote_found"]:
            now = record["now"] or "NULL"
            old = (record["old"] or "NULL") if record["old_in_file"] else "unknown"
        else:
            now = old = "unknown"
        recovered = f" recovered {record['recovered']}" if record["recovered"] else ""
        lines.append(
            f"{k}. vote {record['vote_id']} item {record['item_id']} {_shown(record['meeting_date'])} "
            f"clip {_shown(record['clip'])}: old {old} now {now}{recovered}; {state}; "
            f"found again {'yes' if record['found_again'] else 'no'}; "
            f"next match {_next_match_part(record['next_match'])}"
        )
    return lines


def link_objects(records: list[dict]) -> list[str]:
    return [
        json.dumps({"k": k, **record,
                    "meeting_date": None if record["meeting_date"] is None else str(record["meeting_date"])})
        for k, record in enumerate(records, 1)
    ]


def _links(args, old: dict, withheld: dict | None) -> int:
    records = recovery.list_links(args.city, old["links"], args.cache, old, withheld)
    print("\n".join(link_listing(records)))
    args.out.write_text("".join(row + "\n" for row in link_objects(records)))
    return 0


def _deactivate(args) -> int:
    rulings = recovery.read_rulings(args.rulings)
    ruled = {(ruling["vote_id"], ruling["item_id"]) for ruling in rulings}
    to_deactivate = [
        (ruling["vote_id"], ruling["item_id"]) for ruling in rulings if ruling["ruling"] == "deactivate"
    ]
    lines = [f"rulings={len(rulings)} keep={len(rulings) - len(to_deactivate)} deactivate={len(to_deactivate)}"]
    if args.expect is not None:
        listed = set(recovery.read_old_numbers(args.expect)["links"])
        lines.append(f"links in the old-numbers file with no ruling={len(listed - ruled)}")
        lines.append(f"rulings for a link the file does not name={len(ruled - listed)}")
    result = recovery.deactivate_links(args.city, to_deactivate, apply=args.apply)
    for row in result["states"]:
        lines.append(f"vote {row['vote_id']} item {row['item_id']}: {row['state']}")
    would = sum(1 for row in result["states"] if row["state"] == recovery.WOULD_DEACTIVATE)
    lines.append(f"would deactivate={would}")
    lines.append(f"deactivated={result['deactivated']}" if args.apply else "nothing written")
    print("\n".join(lines))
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
                         help="save one JSON object per vote found in the minutes, with its passage, "
                              "its heading and its motion")
    apply = command("apply", "print the same and write the recovered numbers, only over NULL")
    links = commands.add_parser("links", help="list the links the number tier would not make again; writes no row")
    links.add_argument("--city", required=True, help="municipality slug")
    links.add_argument("--cache", required=True, type=Path, metavar="DIR",
                       help="the directory the minutes texts are kept in")
    links.add_argument("--old-numbers", required=True, type=Path, metavar="FILE",
                       help="a listing scripts/correct_vote_resolution_numbers.py saved; "
                            "its `link not found again` lines are the links listed")
    links.add_argument("--out", required=True, type=Path, metavar="FILE",
                       help="one JSON object per link, with the vote's passage and the item")
    for sub in (dry_run, apply, links):
        sub.add_argument("--withhold", type=Path, default=None, metavar="FILE",
                         help="a Markdown file of written rulings, `- vote <id> | withhold | <reason>`; "
                              "a vote it names is given no number")
    deactivate = commands.add_parser(
        "deactivate", help="say how the links ruled `deactivate` stand; with --apply, hide them")
    deactivate.add_argument("--city", required=True, help="municipality slug")
    deactivate.add_argument("--rulings", required=True, type=Path, metavar="FILE",
                            help="the Markdown file of written rulings")
    deactivate.add_argument("--expect", type=Path, default=None, metavar="FILE",
                            help="a saved listing whose `link not found again` lines the rulings should cover")
    deactivate.add_argument("--apply", action="store_true", help="write: one statement, no row deleted")
    args = parser.parse_args(argv)
    # The downloader logs why a request failed; without this the line is not shown.
    logging.basicConfig(level=logging.WARNING)

    try:
        if args.command == "deactivate":
            return _deactivate(args)
        # Read before the database is: a file that does not parse stops the run here.
        withhold = getattr(args, "withhold", None)
        withheld = recovery.read_withheld(withhold) if withhold is not None else None
        old = recovery.read_old_numbers(args.old_numbers) if args.old_numbers is not None else None
        if args.command == "fetch":
            return _fetch(args, old)
        if args.command == "links":
            return _links(args, old, withheld)
        return _plan(args, old, withheld)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
