"""Read the stored Birmingham minutes votes again from the city's minutes.

The minutes reader gives one vote for each printed tally. The votes stored
before that rule hold what the reading before it gave: a block that ran past
its own tally and stored two or more votes as one, or the line after an empty
``Nays:`` line stored as the nays (``docket.services.minutes_reread``). No
subcommand here writes to the database, and only ``fetch`` asks the city for
anything.

``detect`` reads every first-writer minutes vote of the city and names those
whose stored counts are not the tally their own stored text prints. It
prints:

    city=<slug> votes read=<n>
    stored tally is not its own text's=<n> (no Nays line of its own=<n>)
    cannot tell, no context in the stored text=<n>
    meetings=<n>

then one line per such vote, in the order of the meetings' dates:

    vote 7580 2013-10-08 clip 688: stored 17-0-0, its own tally reads 0-9-0
    vote 41 2013-10-08 clip 688: stored 35-0-0, its own Ayes line has no Nays line of its own

The counts are ayes, nays and abstentions. The second total is part of the
first: the votes at whose own ``Ayes:`` line the rule reads no vote.
``cannot tell`` counts the votes with no stored text or no stored context, or
whose text does not hold their context; they are not listed. ``meetings`` is
the number of meetings that hold a listed vote. ``--out FILE`` also saves
what is printed. An unknown city exits 2.

``texts`` needs no database. It reads every ``minutes-<clip>.txt`` of
``--cache DIR`` with the reading as it was and with the tally rule, pairs the
votes that stand at the same ``Ayes:`` label, and prints one line for each
text where not every vote is the same, in the order of the clips' numbers,
then five totals lines:

    clip 1152: first reading=41 tally rule=43 same=38 tally differs=1 text only=1 no longer read=0 added=3
    texts=<n> first reading=<n> tally rule=<n>
    same=<n> tally differs=<n> text only=<n> no longer read=<n> added=<n>
    votes of one tally whose empty Nays line was followed by words=<n>
    other block-pattern votes of one tally read differently=<n>
    texts with an added vote and no tally that differs=<n>

``same`` is a vote equal in names, result, number, context and text; ``tally
differs`` one whose names differ; ``text only`` one whose names are equal and
whose text or number is not; ``no longer read`` one at whose label the rule
reads no vote; ``added`` a vote only the rule reads. The third totals line
counts the ``tally differs`` votes of one tally whose ``Nays:`` label stood
alone on its line, so that the line after it was read as the nays. The fourth
is the check line: the other votes of one tally the block pattern read that
are not the same, which the rule promises to be 0. The fifth counts the texts
that hold a vote the old reading never stored and no tally that differs. A
``--cache`` that is no directory exits 2.

``fetch`` asks the city for the minutes of the meetings ``detect`` names, or of
those named with ``--clip N`` (which may be repeated), one request at a time
and never less than two seconds apart, and keeps them in ``--cache DIR`` as
``minutes-<clip>.txt``, or ``minutes-<clip>.skip`` holding why there is none
(the layout of ``scripts/recover_vote_numbers.py``, whose cache it can share).
A meeting cached or skipped is not asked for again (``--retry-skipped`` asks
the skipped ones again), so a run stopped part way is resumed by running it
again. It writes nothing to the database, and prints:

    <date> clip <clip> <cached|fetched|skipped: reason>
    skipped for no PDF with text=<n>; --retry-skipped asks the city for these again
    meetings=<n> fetched=<n> cached=<n> skipped=<n>

The second line is printed only when a meeting was skipped because no PDF
with text came back. A clip the city holds no meeting for exits 2 before
anything is asked.

``dry-run`` reads the cache and the database, for the same meetings, writes
nothing to either, and prints:

    city=<slug> meetings=<n>
    minutes read=<n> not fetched=<n> not read=<n> no minutes link=<n>
    stored votes=<n> unchanged=<n> tally corrected=<n> count corrected=<n> text corrected=<n> new votes=<n>
    left alone=<n> (no Nays line of its own=<n>, already stored as another vote=<n>, not found in the minutes=<n>)
    not stored, outside any stored block=<n>
    meetings not written, a stored vote was not found=<n>
    numbers of tally-corrected votes: kept=<n> changed=<n> set to NULL=<n> set from NULL=<n> withheld by a written ruling=<n>

then for each meeting in date order ``<date> clip <clip>: <state>``, the state
``minutes read``, ``not written, a stored vote was not found``, ``minutes not
fetched``, ``minutes not read`` or ``no minutes link``, and under it, in the
order of the minutes, one line for each vote that is not ``unchanged``:

    vote 7580: tally corrected 17-0-0 passed -> 0-9-0 failed; number 1954-13 -> 1953-13
    vote 4195: tally corrected 47-0-0 passed -> 8-0-0 passed; number 2236-18 -> NULL, withheld by a written ruling
    vote 8573: tally corrected 3063-0-0 passed -> 9-0-0 passed; number 12-33 -> NULL (53 headings in its passage)
    vote 41: tally corrected 36-0-0 passed -> 9-0-0 passed; number 12-33 -> NULL (no heading in its passage)
    new vote after vote 7580: 9-0-0 passed; number 1954-13
    new vote after vote 7580: 9-0-0 passed; number NULL (2 headings in its passage)
    vote 4641: count corrected 7-5-0 passed -> 7-0-0 passed
    vote 4748: count corrected 8-5-0 passed -> 8-0-0 passed; not on the roster: William
    vote 4055: text corrected
    vote 98: left alone, no Nays line of its own
    vote 99: left alone, not found in the minutes
    vote 97: left alone, already stored as vote 96
    not stored, outside any stored block: after vote 99, 9-0-0 passed
    not stored, outside any stored block: before every stored vote, 9-0-0 passed

and last ``nothing written``. (The ids are forms, not readings.) The counts
are ayes, nays and abstentions, stored and then as the minutes print them. A
stored vote is found in the minutes by its words: ``unchanged`` when its text
is a vote's of the minutes and its three counts are that vote's (member rows
are not compared); ``tally corrected`` when the block it was stored from held
more than one ``Ayes:`` label; ``count corrected`` when it is a vote of one
tally whose counts differ; ``text corrected`` when only its stored text
does. A ``tally corrected`` vote's number is the one distinct heading number
of its own passage, NULL when the passage holds none or several, and NULL
for a vote ``--withhold FILE`` names (a Markdown file of written rulings,
``- vote <id> | withhold | <reason>``; a file that does not parse exits 2
before the database is read); no other stored vote's number is looked at.
``new vote`` is a vote of the minutes that lies inside the stored block of a
``tally corrected`` vote and that no stored row holds. A vote of the minutes
no stored row holds anywhere else is listed ``not stored, outside any stored
block`` and never written. A meeting with a stored vote ``not found in the
minutes`` is listed whole and not written. ``not on the roster`` names the
names read that are no member's on the meeting's day: each is counted and
gets no member row. The totals count every meeting read, a meeting not
written included. ``--out FILE`` also saves the listing; ``--passages FILE``
saves one JSON object per line for each vote printed but the ``text
corrected`` and the ``not stored`` ones, for a person to read: the tally as
the minutes print it (``tally_text``), the last 400 characters of the vote's
own passage (``motion``), its heading numbers, the names read, and how many
``Ayes:`` labels the stored block held (``spanned``).

    python scripts/reread_minutes_votes.py detect --city birmingham --out detect.txt
    python scripts/reread_minutes_votes.py texts --cache DIR
    python scripts/reread_minutes_votes.py fetch --city birmingham --cache DIR
    python scripts/reread_minutes_votes.py dry-run --city birmingham --cache DIR --withhold FILE --out dry-run.txt --passages passages.jsonl

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). Never on the worker. Plan
`birmingham-votes-end-at-their-own-tally`, M2 and M3.
"""

import argparse
import json
import sys
from pathlib import Path

from docket.services import minutes_reread as reread
from docket.services.vote_number_recovery import MIN_DELAY, SKIP_NO_TEXT, read_withheld


def _tally(counts) -> str:
    return "-".join(str(n) for n in counts)


def detect_listing(found: dict) -> list[str]:
    counts = found["counts"]
    lines = [
        f"city={found['slug']} votes read={counts['votes_read']}",
        f"stored tally is not its own text's={counts['suspect']} "
        f"(no Nays line of its own={counts['no_nays_of_its_own']})",
        f"cannot tell, no context in the stored text={counts['cannot_tell']}",
        f"meetings={counts['meetings']}",
    ]
    for vote in found["votes"]:
        reads = ("its own Ayes line has no Nays line of its own" if vote["read"] is None
                 else f"its own tally reads {_tally(vote['read'])}")
        lines.append(
            f"vote {vote['id']} {vote['meeting_date']} clip {vote['clip']}: "
            f"stored {_tally(vote['stored'])}, {reads}"
        )
    return lines


def _kinds(row: dict) -> str:
    return (f"same={row['same']} tally differs={row['tally_differs']} text only={row['text_only']} "
            f"no longer read={row['no_longer_read']} added={row['added']}")


def texts_listing(compared: dict) -> list[str]:
    counts = compared["counts"]
    lines = [
        f"clip {row['clip']}: first reading={row['first']} tally rule={row['new']} {_kinds(row)}"
        for row in compared["texts"]
        if row["same"] != row["first"] or row["added"]
    ]
    lines += [
        f"texts={counts['texts']} first reading={counts['first']} tally rule={counts['new']}",
        _kinds(counts),
        f"votes of one tally whose empty Nays line was followed by words={counts['empty_nays']}",
        f"other block-pattern votes of one tally read differently={counts['other_block']}",
        f"texts with an added vote and no tally that differs={counts['added_and_no_tally_differs']}",
    ]
    return lines


def fetch_listing(rows: list[dict]) -> list[str]:
    lines = []
    for row in rows:
        status = row["status"] if row["status"] != "skipped" else f"skipped: {row['reason']}"
        lines.append(f"{row['meeting_date']} clip {row['clip']} {status}")
    tally = {status: sum(1 for row in rows if row["status"] == status)
             for status in ("fetched", "cached", "skipped")}
    no_text = sum(1 for row in rows if row["status"] == "skipped" and row["reason"] == SKIP_NO_TEXT)
    if no_text:
        lines.append(f"skipped for no PDF with text={no_text}; --retry-skipped asks the city for these again")
    lines.append(f"meetings={len(rows)} fetched={tally['fetched']} cached={tally['cached']} skipped={tally['skipped']}")
    return lines


def _counted(counts) -> str:
    return f"{_tally(counts[:3])} {counts[3]}"


def _number_part(vote: dict) -> str:
    """`number <old> -> <new>` for a stored vote, `number <new>` for a new one, with why it is NULL."""
    new = vote["number_new"] or "NULL"
    if vote["number_note"] == reread.WITHHELD:
        new += f", {vote['number_note']}"
    elif vote["number_note"]:
        new += f" ({vote['number_note']})"
    if vote["id"] is None:
        return f"number {new}"
    return f"number {vote['number_old'] or 'NULL'} -> {new}"


def _vote_line(vote: dict) -> str:
    kind = vote["kind"]
    if kind == reread.NOT_STORED:
        where = "before every stored vote" if vote["after_id"] is None else f"after vote {vote['after_id']}"
        return f"{kind}: {where}, {_counted(vote['read'])}"
    if kind == reread.NEW:
        line = f"new vote after vote {vote['after_id']}: {_counted(vote['read'])}; {_number_part(vote)}"
    elif kind == reread.LEFT_ALONE:
        return f"vote {vote['id']}: {kind}, {vote['reason']}"
    elif kind == reread.TEXT_CORRECTED:
        return f"vote {vote['id']}: {kind}"
    else:
        line = f"vote {vote['id']}: {kind} {_counted(vote['stored'])} -> {_counted(vote['read'])}"
        if kind == reread.TALLY_CORRECTED:
            line += f"; {_number_part(vote)}"
    if vote["unresolved"]:
        line += f"; not on the roster: {', '.join(vote['unresolved'])}"
    return line


def reread_listing(plan: dict) -> list[str]:
    counts = plan["counts"]
    lines = [
        f"city={plan['slug']} meetings={counts['meetings']}",
        f"minutes read={counts['minutes_read']} not fetched={counts['not_fetched']} "
        f"not read={counts['not_read']} no minutes link={counts['no_minutes_link']}",
        f"stored votes={counts['stored_votes']} unchanged={counts['unchanged']} "
        f"tally corrected={counts['tally_corrected']} count corrected={counts['count_corrected']} "
        f"text corrected={counts['text_corrected']} new votes={counts['new']}",
        f"left alone={counts['left_alone']} (no Nays line of its own={counts['no_nays_of_its_own']}, "
        f"already stored as another vote={counts['already_stored']}, "
        f"not found in the minutes={counts['not_found']})",
        f"not stored, outside any stored block={counts['not_stored']}",
        f"meetings not written, a stored vote was not found={counts['meetings_not_written']}",
        f"numbers of tally-corrected votes: kept={counts['number_kept']} changed={counts['number_changed']} "
        f"set to NULL={counts['number_set_to_null']} set from NULL={counts['number_set_from_null']} "
        f"withheld by a written ruling={counts['number_withheld']}",
    ]
    for meeting in plan["meetings"]:
        lines.append(f"{meeting['meeting_date']} clip {meeting['clip']}: {meeting['state']}")
        lines += [_vote_line(vote) for vote in meeting["votes"] if vote["kind"] != reread.UNCHANGED]
    return lines


def _four(counts) -> dict | None:
    if counts is None:
        return None
    return dict(zip(("ayes", "nays", "abstentions", "result"), counts))


def reread_passages(plan: dict) -> list[str]:
    """One JSON object for each vote a person reads: corrected in its tally or counts, new, or left alone."""
    kinds = (reread.TALLY_CORRECTED, reread.COUNT_CORRECTED, reread.NEW, reread.LEFT_ALONE)
    return [
        json.dumps({
            "id": vote["id"],
            "after_id": vote["after_id"],
            "clip": vote["clip"],
            "meeting_date": str(vote["meeting_date"]),
            "kind": vote["kind"],
            "reason": vote["reason"],
            "stored": _four(vote["stored"]),
            "read": _four(vote["read"]),
            "ayes": vote["ayes"],
            "nays": vote["nays"],
            "abstentions": vote["abstentions"],
            "tally_text": vote["tally_text"],
            "motion": vote["motion"],
            "headings": vote["headings"],
            "number_old": vote["number_old"],
            "number_new": vote["number_new"],
            "number_note": vote["number_note"],
            "spanned": vote["spanned"],
            "unresolved": vote["unresolved"],
            "absent_unresolved": vote["absent_unresolved"],
        })
        for meeting in plan["meetings"] for vote in meeting["votes"] if vote["kind"] in kinds
    ]


def _detect(args) -> int:
    text = "\n".join(detect_listing(reread.detect(args.city)))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")
    return 0


def _texts(args) -> int:
    print("\n".join(texts_listing(reread.compare_texts(args.cache))))
    return 0


def _fetch(args) -> int:
    rows = reread.fetch(args.city, args.cache, args.clip, delay=args.delay, retry_skipped=args.retry_skipped)
    print("\n".join(fetch_listing(rows)))
    return 0


def _dry_run(args) -> int:
    # The rulings are read first: a file that does not parse stops the run before the database is read.
    withheld = read_withheld(args.withhold) if args.withhold is not None else None
    plan = reread.plan_reread(args.city, args.cache, args.clip, withheld)
    text = "\n".join(reread_listing(plan))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")
    if args.passages is not None:
        args.passages.write_text("".join(row + "\n" for row in reread_passages(plan)))
    print("nothing written")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    detect = commands.add_parser(
        "detect", help="name the stored votes whose tally is not their own stored text's; writes nothing")
    detect.add_argument("--city", required=True, help="municipality slug")
    detect.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    texts = commands.add_parser(
        "texts", help="compare the reading as it was with the tally rule on saved minutes texts; no database")
    texts.add_argument("--cache", required=True, type=Path, metavar="DIR",
                       help="the directory the minutes texts are kept in")

    def reading(name: str, help_text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--city", required=True, help="municipality slug")
        sub.add_argument("--cache", required=True, type=Path, metavar="DIR",
                         help="the directory the minutes texts are kept in")
        sub.add_argument("--clip", action="append", default=None, metavar="N",
                         help="read this meeting; may be repeated (default: the meetings detect names)")
        return sub

    fetch = reading("fetch", "ask the city for the minutes that are not in the cache; writes no row")
    fetch.add_argument("--delay", type=float, default=MIN_DELAY, metavar="SECONDS",
                       help="seconds between requests (default and least: 2.0)")
    fetch.add_argument("--retry-skipped", action="store_true",
                       help="ask again for the meetings recorded as skipped")
    dry_run = reading("dry-run", "print each stored vote against the votes the minutes print; writes nothing")
    dry_run.add_argument("--withhold", type=Path, default=None, metavar="FILE",
                         help="written rulings that hold a vote's number back")
    dry_run.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    dry_run.add_argument("--passages", type=Path, default=None, metavar="FILE",
                         help="save one JSON object per corrected, new or left-alone vote, for a person to read")
    args = parser.parse_args(argv)

    run = {"detect": _detect, "texts": _texts, "fetch": _fetch, "dry-run": _dry_run}[args.command]
    try:
        return run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
