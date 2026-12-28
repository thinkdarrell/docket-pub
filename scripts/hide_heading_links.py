"""List the votes a city has linked to an agenda heading. Reads only.

A heading is a stored agenda row with no leading marker and no description:
`ROLL CALL`, `OLD AND NEW BUSINESS`, a line of the video player's list that is
not an item of business. The vote matcher links nothing to such a row any
more; the links it made before are still active and still shown. ``list``
prints every active link that is not manual and points at a heading
(``docket.services.heading_links``), for the operator to read before those
links are hidden. It writes nothing to the database: its one transaction is
declared read-only, every statement in it is a SELECT, and it makes no
temporary table, so it also runs in a session that is read-only by default.

    python scripts/hide_heading_links.py list --city birmingham --out links.jsonl --propose proposed.md

It prints, in this order:

    city=<slug> links to a heading=<n> (one-to-one=<a>, consent=<b>, video=<c>, other=<d>) votes=<v> headings=<h> meetings=<m>
    <links> <heading> | one-to-one=<a> (<method>=<n>, ...) consent=<b> video=<c> | votes=<v> meetings=<m> | <first date>..<last date>
    likely procedural: heading sign=<n> votes, both signs=<n> (proposed), heading sign only=<n>
    after the hide, the daily matching would file: none=<n>, resolution_number=<n>, item_number=<n>, structured_fact=<n>, text_similarity=<n>, consent block=<n>, has another active link=<n>
    nothing written

``headings`` is the number of heading lines that follow, one per group of
headings, most links first. A group is the rows whose titles read alike: the
first line of the title, cut at its first colon, digits written as ``#``, in
capitals (``PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT`` and ``PLEDGE OF
ALLEGIANCE: COUNCILOR JA`` are one group ``PLEDGE OF ALLEGIANCE``); a row with
no title is printed as ``(no title)``. A one-to-one link is from a vote read
from the minutes to one row, and the brackets give the matcher's method for
each; a consent link is one of a consent vote's many; a video link is from a
vote read from the video. `` other=<d>`` follows ``video`` on a line that
holds a link of another kind, and `` | procedural?`` ends a line whose heading
is the roll call, the minutes or the adjournment. ``--top N`` prints the
first N heading lines and then ``and <k> more headings with <n> links between
them; --out has every link``.

``likely procedural`` counts the votes with a one-to-one link to such a
heading (the heading sign), and of those the votes whose own text, in the 600
characters before their tally, names the minutes, an adjournment, a recess, a
suspension, an executive session or ``agenda be`` (both signs: proposed for a
ruling that the vote has no agenda item) and the votes whose text does not.

``after the hide`` counts the votes with a one-to-one link, by what the
worker's next daily matching would do with each once its link is hidden: the
method by which the matcher's tiers would file it under an item of its
meeting (headings left out, the item-number tier off for an archived
meeting), ``consent block`` for a vote the consent matcher would take up,
``none``, or ``has another active link`` for a vote the matcher will not take
up because a link the hide leaves is still active.

``--out FILE`` saves one JSON object per link, in the order of meeting date,
meeting, vote and link: the link, vote, item and meeting ids, the clip and
date, the kind, the association type, method and confidence, the row's title
and its group (``heading``), ``other_active_links``, the two signs,
``proposed``, the vote's ``tail`` and ``next_match`` (None, ``consent block``,
or the item with its number, title and the method). ``--propose FILE`` saves a
Markdown file of one line per proposed vote under a sentence that says what
the lines are:

    - vote <id> | procedural | heading <heading>; text: "<the last 160 characters of the tail>"

Both files are written over if they exist. ``nothing written`` is said of the
database.

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``); a session that may not write is asked for with
``PGOPTIONS='-c default_transaction_read_only=on'``. An unknown city prints
the error and exits 1. Plan `birmingham-vote-links-stop-the-damage`, M5.
"""

import argparse
import json
import sys
from pathlib import Path

from docket.services import heading_links

QUOTED_TAIL = 160
NEXT_METHODS = ("resolution_number", "item_number", "structured_fact", "text_similarity")
ANOTHER_LINK = "has another active link"

PROPOSAL_NOTE = (
    "Proposed rulings, written by `scripts/hide_heading_links.py list` and not by a person: each line "
    "is a vote whose hidden link pointed at a heading for the roll call, the minutes or the adjournment "
    "and whose own text names such a motion. Read each; strike a line or keep it."
)


def _group_line(group: dict) -> str:
    kinds = group["by_kind"]
    methods = ", ".join(f"{method}={n}" for method, n in group["by_method"].items())
    line = (
        f"{group['links']} {group['heading'] or '(no title)'} | one-to-one={kinds['one-to-one']}"
        + (f" ({methods})" if methods else "")
        + f" consent={kinds['consent']} video={kinds['video']}"
        + (f" other={kinds['other']}" if kinds["other"] else "")
        + f" | votes={group['votes']} meetings={group['meetings']} | {group['first']}..{group['last']}"
    )
    return line + (" | procedural?" if group["heading_sign"] else "")


def _one_to_one_votes(links: list[dict]) -> list[dict]:
    """One record per vote that has a one-to-one link: its signs and its next match."""
    votes: dict[int, dict] = {}
    for link in links:
        if link["kind"] != heading_links.ONE_TO_ONE:
            continue
        vote = votes.setdefault(link["vote_id"], {
            "vote_id": link["vote_id"], "heading_sign": False, "proposed": None,
            "next_match": link["next_match"], "another": bool(link["other_active_links"]),
        })
        vote["heading_sign"] = vote["heading_sign"] or link["heading_sign"]
        if link["proposed"] and vote["proposed"] is None:
            vote["proposed"] = link
    return list(votes.values())


def listing_lines(listing: dict, *, top: int | None = None) -> list[str]:
    links, groups = listing["links"], listing["groups"]
    kinds = {kind: sum(1 for link in links if link["kind"] == kind) for kind in heading_links.KINDS}
    lines = [
        f"city={listing['slug']} links to a heading={len(links)} "
        f"(one-to-one={kinds['one-to-one']}, consent={kinds['consent']}, video={kinds['video']}, "
        f"other={kinds['other']}) votes={len({link['vote_id'] for link in links})} headings={len(groups)} "
        f"meetings={len({link['meeting_id'] for link in links})}"
    ]
    shown = groups if top is None else groups[:top]
    lines.extend(_group_line(group) for group in shown)
    if len(shown) < len(groups):
        rest = groups[len(shown):]
        lines.append(f"and {len(rest)} more headings with {sum(group['links'] for group in rest)} "
                     "links between them; --out has every link")
    votes = _one_to_one_votes(links)
    signed = [vote for vote in votes if vote["heading_sign"]]
    proposed = sum(1 for vote in signed if vote["proposed"] is not None)
    lines.append(f"likely procedural: heading sign={len(signed)} votes, both signs={proposed} (proposed), "
                 f"heading sign only={len(signed) - proposed}")
    would = {key: 0 for key in ("none", *NEXT_METHODS, heading_links.CONSENT_BLOCK, ANOTHER_LINK)}
    for vote in votes:
        match = vote["next_match"]
        if vote["another"]:
            would[ANOTHER_LINK] += 1
        elif match is None:
            would["none"] += 1
        elif match == heading_links.CONSENT_BLOCK:
            would[heading_links.CONSENT_BLOCK] += 1
        else:
            would[match["method"]] += 1
    lines.append("after the hide, the daily matching would file: "
                 + ", ".join(f"{key}={n}" for key, n in would.items()))
    return lines


def link_objects(listing: dict) -> list[str]:
    return [
        json.dumps({**link, "meeting_date": None if link["meeting_date"] is None else str(link["meeting_date"])})
        for link in listing["links"]
    ]


def proposal_lines(listing: dict) -> list[str]:
    lines = [PROPOSAL_NOTE, ""]
    for vote in sorted(_one_to_one_votes(listing["links"]), key=lambda vote: vote["vote_id"]):
        link = vote["proposed"]
        if link is not None:
            lines.append(f"- vote {link['vote_id']} | procedural | heading {link['heading']}; "
                         f"text: \"{link['tail'][-QUOTED_TAIL:]}\"")
    return lines


def _list(args) -> int:
    listing = heading_links.list_heading_links(args.city)
    print("\n".join(listing_lines(listing, top=args.top)))
    if args.out is not None:
        args.out.write_text("".join(row + "\n" for row in link_objects(listing)))
    if args.propose is not None:
        args.propose.write_text("".join(line + "\n" for line in proposal_lines(listing)))
    print("nothing written")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    listed = commands.add_parser("list", help="print every active link to a heading; writes no row")
    listed.add_argument("--city", required=True, help="municipality slug")
    listed.add_argument("--out", type=Path, default=None, metavar="FILE", help="save one JSON object per link")
    listed.add_argument("--propose", type=Path, default=None, metavar="FILE",
                        help="save the proposed `procedural` rulings, one Markdown list line per vote")
    listed.add_argument("--top", type=int, default=None, metavar="N",
                        help="print the first N heading lines and count the rest")
    args = parser.parse_args(argv)

    try:
        return _list(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
