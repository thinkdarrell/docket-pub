"""Correct the resolution number stored on a city's minutes votes, or only say what would change.

A stored minutes vote holds the last number cited before its tally; the vote's
own number is the one on its heading line (`RESOLUTION NO. 1970-25` alone on
its line, between the tally before and the vote's own). This script reads every
first-writer minutes vote of the city (``source = 'minutes_text'``,
``minutes_reader IS NULL``), computes the own number from the stored
``raw_text`` (``docket.services.vote_numbers``), and prints:

    city=<slug> votes read=<n>
    unchanged=<n>
    changed=<n>
    set to NULL=<n> (whole passage read=<n>, a heading after the vote=<n>)
    set from NULL=<n>
    no tally=<n>
    own tally only and no heading in the stored text, left alone=<n> (holding NULL=<n>, holding a number=<n>)
    active resolution_number links of a changed vote=<n> (found again=<n>, not found again=<n>)

then one line per vote that would change (``vote <id>  <old> -> <new>``) and
one per link the number tier would not make again
(``link not found again: vote <id> item <id>``). The vote's own tally is the
first one after the context stored with the vote, so a later vote's tally in
the stored text is not taken for it. "Whole passage read" is a vote whose own text holds a tally
before its own and no heading. "A heading after the vote" is a vote whose own
text cannot show its heading and whose number is on a heading line after its
own tally: the number of a vote after it. "Own tally only and no heading" is
any other vote whose heading may lie before the stored window: the stored
text cannot rule on it, so it is left alone whatever it holds
(``scripts/recover_vote_numbers.py`` reads the minutes themselves for such a
vote). A vote with no tally in its stored text is left alone too.

Without ``--apply`` that is all, and the last line is ``nothing written``.
With ``--apply`` the numbers are written in one statement, a row written only
while it still holds the number that was read, and the last line is
``updated=<n>``. No vote link is changed either way. A second ``--apply``
prints ``updated=0``.

    python scripts/correct_vote_resolution_numbers.py --city birmingham --out vote-numbers.txt
    python scripts/correct_vote_resolution_numbers.py --city birmingham --apply

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). The undo is the saved listing: it holds every
old number beside the new one. Plan `birmingham-items-match-city-documents`, M2.
"""

import argparse
import sys
from pathlib import Path

from docket.services import vote_numbers


def _shown(number: str | None) -> str:
    return "NULL" if number is None else number


def listing(plan: dict) -> list[str]:
    counts = plan["counts"]
    left_alone = counts["window_cannot_tell_null"] + counts["window_cannot_tell_numbered"]
    links = counts["links_still_found"] + counts["links_not_found"]
    lines = [
        f"city={plan['slug']} votes read={counts['votes_read']}",
        f"unchanged={counts['unchanged']}",
        f"changed={counts['changed']}",
        f"set to NULL={counts['set_null_whole_passage'] + counts['set_null_heading_after']} "
        f"(whole passage read={counts['set_null_whole_passage']}, "
        f"a heading after the vote={counts['set_null_heading_after']})",
        f"set from NULL={counts['set_from_null']}",
        f"no tally={counts['no_tally']}",
        f"own tally only and no heading in the stored text, left alone={left_alone} "
        f"(holding NULL={counts['window_cannot_tell_null']}, "
        f"holding a number={counts['window_cannot_tell_numbered']})",
        f"active resolution_number links of a changed vote={links} "
        f"(found again={counts['links_still_found']}, not found again={counts['links_not_found']})",
    ]
    lines += [f"vote {c['id']}  {_shown(c['old'])} -> {_shown(c['new'])}" for c in plan["changes"]]
    lines += [
        f"link not found again: vote {link['vote_id']} item {link['item_id']}"
        for link in plan["links"]["not_found"]
    ]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--city", required=True, help="municipality slug")
    parser.add_argument("--apply", action="store_true",
                        help="write the numbers (default: print what would change and write nothing)")
    parser.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    args = parser.parse_args(argv)

    try:
        plan = vote_numbers.plan_corrections(args.city)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    text = "\n".join(listing(plan))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")

    if args.apply:
        print(f"updated={vote_numbers.apply_corrections(args.city, plan)}")
    else:
        print("nothing written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
