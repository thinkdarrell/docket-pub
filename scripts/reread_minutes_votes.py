"""Read the stored Birmingham minutes votes again from the city's minutes.

The minutes reader gives one vote for each printed tally. The votes stored
before that rule hold what the reading before it gave: a block that ran past
its own tally and stored two or more votes as one, or the line after an empty
``Nays:`` line stored as the nays (``docket.services.minutes_reread``). Both
subcommands write nothing to the database and ask the city for nothing.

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

    python scripts/reread_minutes_votes.py detect --city birmingham --out detect.txt
    python scripts/reread_minutes_votes.py texts --cache DIR

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). Plan `birmingham-votes-end-at-their-own-tally`,
M2.
"""

import argparse
import sys
from pathlib import Path

from docket.services import minutes_reread as reread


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


def _detect(args) -> int:
    text = "\n".join(detect_listing(reread.detect(args.city)))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")
    return 0


def _texts(args) -> int:
    print("\n".join(texts_listing(reread.compare_texts(args.cache))))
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
    args = parser.parse_args(argv)

    try:
        return _detect(args) if args.command == "detect" else _texts(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
