"""List the votes a city has linked to an agenda heading, hide those links, mark the votes
ruled to have no agenda item, and check that every vote is in one counted state.

A heading is a stored agenda row with no leading marker and no description:
`ROLL CALL`, `OLD AND NEW BUSINESS`, a line of the video player's list that is
not an item of business. The vote matcher links nothing to such a row any
more; the links it made before are still active and still shown. ``list``
prints every active link that is not manual and points at a heading
(``docket.services.heading_links``), for the operator to read before those
links are hidden. It writes nothing to the database: its one transaction is
declared read-only, every statement in it is a SELECT, and it makes no
temporary table, so it also runs in a session that is read-only by default.
``apply`` hides them, and writes only when given ``--yes``. ``no-item`` marks
the votes a written ruling says have no agenda item, and writes only when
given ``--yes``. ``check`` counts every vote of the city in one of four states
and three kinds of fault, and writes nothing.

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
meeting, the shared-facts and title's-words tiers off for a meeting held
before 2024-01-01, so that ``structured_fact`` and ``text_similarity`` count
only votes of 2024 and later), ``consent block`` for a vote the consent matcher would take up,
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

``list --keep FILE`` reads the written rulings first: a Markdown file in
which each list line that begins ``- vote `` is

    - vote <id> item <id> | keep | <reason>

(a line ruled ``deactivate`` is allowed and changes nothing; any other line is
prose). A link ruled ``keep`` reads right although its row is a heading by the
rule, and is not hidden. With the flag the first line ends
`` to hide=<n> to keep=<k>``, the two figures ``apply`` is held to; a vote
that holds a kept link is counted under ``has another active link``, since
the matcher will not take it up; each ``--out`` object also says whether it is
``kept``; and a ruling that names a link the listing does not hold is printed
before the last line as ``ruling for a link not listed: vote <id> item <id>``.

    python scripts/hide_heading_links.py apply --city birmingham --keep kept.md --expect-hide N --expect-keep K --save saved.json
    python scripts/hide_heading_links.py apply --city birmingham --keep kept.md --expect-hide N --expect-keep K --save saved.json --yes

``apply`` makes the listing again inside the transaction that writes, and is
held to the two figures given: N links to hide and K to keep. It prints

    ruling for a link not listed: vote <id> item <id>
    to hide=<n> expected=<N>
    to keep=<k> expected=<K>

(the first line once for each such ruling, and none when there is none) and
then one of:

    nothing written; --yes writes
    hidden=<n> kept as manual=<k> saved=<path>
    refused: the listing is not the one expected; nothing written

Without ``--yes`` it is a dry run in a transaction declared read-only: it
writes no row and no file. With ``--yes`` it first saves to ``--save FILE``,
as JSON, every link row it is about to change, whole and as it stands
(``{"slug", "hidden": [...], "kept_as_manual": [...]}``), and refuses a file
that exists. Then one statement sets ``is_active`` false and
``deactivated_reason`` ``heading`` on the links to hide, and one sets
``is_manual`` true on the links kept; each reaches only a link that is still
active, not manual and on the vote and item it was listed with. When a
statement's row count is not the listed figure (a link changed while the
command ran) it prints ``refused: <n> rows would change where <m> were listed;
rolled back``, nothing is written and the save file is removed. No row is
deleted. When no link is listed it prints ``nothing to do`` in place of the
figures and writes no file, with or without ``--yes``: that is what a second
run prints. It needs the ``deactivated_reason`` column of migration 053 and
refuses a database without it.

    python scripts/hide_heading_links.py no-item --city birmingham --rulings no-item.md
    python scripts/hide_heading_links.py no-item --city birmingham --rulings no-item.md --expect N --save marked.json
    python scripts/hide_heading_links.py no-item --city birmingham --rulings no-item.md --expect N --save marked.json --yes

``no-item`` reads a Markdown file in which each list line that begins
``- vote `` is

    - vote <id> | procedural | <reason>
    - vote <id> | off_agenda | <reason>

(any other line is prose; a vote is ruled on once; the file ``list --propose``
writes is of this form). ``procedural`` is a motion with no agenda item, such
as the minutes or an adjournment; ``off_agenda`` a matter that was never on
the agenda. A marked vote is passed over by the matcher. It prints

    rulings=<n> procedural=<a> off_agenda=<b>
    vote <id>: <state>
    would mark=<n> expected=<N>

(one ``vote`` line for each ruling, in the file's order; `` expected=<N>``
only when ``--expect`` is given) and then one of:

    nothing written; --yes writes
    marked=<n> saved=<path>
    refused: the count is not the one expected; nothing written

A state is one of ``no such vote``; ``not a vote of <slug> without a minutes
reader, left alone``; ``already marked <reason>``; ``already marked <reason>,
ruled <other>; left alone`` (a mark is never written over); ``has an active
link, left alone`` (a vote cannot be both linked and marked); and ``would mark
<reason>``. Without ``--yes`` it is a dry run in a transaction declared
read-only, and the first run, without ``--expect``, is how the figure N is
read. ``--yes`` needs ``--expect N`` and ``--save FILE``. It first saves to
the file, as JSON, every ``votes`` row it is about to mark, whole and as it
stands (``{"slug", "marked": [...]}``), and refuses a file that exists. Then
one statement sets ``no_item_reason``, and no other column, on the votes that
are still the city's, without a minutes reader, unmarked and without an
active link. When its row count is not N (a vote changed while the command
ran) it prints ``refused: <n> rows would change where <m> were to be marked;
rolled back``, nothing is written and the save file is removed. When no vote
would be marked it prints ``nothing to do`` in place of the ``would mark``
line and writes no file, with or without ``--yes``: that is what a second run
prints, under one ``already marked`` line for each vote the first run marked.
It needs the ``no_item_reason`` column of migration 053 and refuses a database
without it.

    python scripts/hide_heading_links.py check --city birmingham [--by-year]

``check`` prints

    city=<slug> votes=<n>
    linked=<n> (<pct>%)
    no item=<n> (procedural=<a>, off_agenda=<b>)
    source missing=<n>
    waiting=<n>
    an active link to a heading=<n>
    an active link and a no-item reason=<n>
    an active link that carries a reason=<n>
    check: ok

Every vote of the city, of any source, is in exactly one of the four states,
by the first that fits: ``linked``, it has at least one active link; ``no
item``, it is marked; ``source missing``, its meeting holds no agenda row;
``waiting``, anything else. They add up to ``votes``. The next three lines are
faults: active links that are not manual and point at a heading (the links
``list`` prints), votes with an active link and a mark, and active links that
still carry the reason they were once hidden for. With any fault above 0 the
last line is ``check: FAILED`` and the exit status is 4. ``--by-year`` adds,
after ``waiting``, one line for each year of a meeting's date,
``<year>: votes=<n> linked=<n> no item=<n> source missing=<n> waiting=<n>``.
It reads in one transaction declared read-only, at one snapshot, and every
statement is a SELECT. On a database that has not had migration 053 it still
runs: ``no item`` and the last two faults read ``not available``, a line
before the last says ``migration 053_vote_link_reasons is not applied: no vote
can be marked and no link can carry a reason``, and the last line and the exit
status go by the links to a heading alone.

Exit status: 0 done (a dry run, ``nothing to do`` and ``check: ok`` included);
1 an unknown city; 2 a rulings file that is missing or does not parse (before
the database is read), a save file that exists, or ``no-item --yes`` without
``--expect`` and ``--save``; 3 a refused write, nothing written; 4 a check
that found a fault.

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``); a session that may not write is asked for with
``PGOPTIONS='-c default_transaction_read_only=on'``, under which ``list``,
``check``, and ``apply`` and ``no-item`` without ``--yes`` run, and
``apply --yes`` and ``no-item --yes`` cannot. An unknown city prints the error
and exits 1. Plan `birmingham-vote-links-stop-the-damage`, M5, M6 and M7.
"""

import argparse
import json
import sys
from pathlib import Path

from docket.services import heading_links
from docket.services.vote_number_recovery import read_rulings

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
            "next_match": link["next_match"],
            # A link the hide leaves: one that is not listed, or one a ruling keeps.
            "another": bool(link["other_active_links"]) or link.get("kept", False),
        })
        vote["heading_sign"] = vote["heading_sign"] or link["heading_sign"]
        if link["proposed"] and vote["proposed"] is None:
            vote["proposed"] = link
    return list(votes.values())


def listing_lines(listing: dict, *, top: int | None = None, split: dict | None = None) -> list[str]:
    links, groups = (listing if split is None else split)["links"], listing["groups"]
    kinds = {kind: sum(1 for link in links if link["kind"] == kind) for kind in heading_links.KINDS}
    lines = [
        f"city={listing['slug']} links to a heading={len(links)} "
        f"(one-to-one={kinds['one-to-one']}, consent={kinds['consent']}, video={kinds['video']}, "
        f"other={kinds['other']}) votes={len({link['vote_id'] for link in links})} headings={len(groups)} "
        f"meetings={len({link['meeting_id'] for link in links})}"
        + ("" if split is None else f" to hide={len(split['hide'])} to keep={len(split['keep'])}")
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


def link_objects(links: list[dict]) -> list[str]:
    return [
        json.dumps({**link, "meeting_date": None if link["meeting_date"] is None else str(link["meeting_date"])})
        for link in links
    ]


def not_listed_lines(pairs: list[tuple[int, int]]) -> list[str]:
    return [f"ruling for a link not listed: vote {vote_id} item {item_id}" for vote_id, item_id in pairs]


def _kept_pairs(path: Path) -> list[tuple[int, int]]:
    """The links a rulings file keeps; a line ruled `deactivate` changes nothing."""
    return [(ruling["vote_id"], ruling["item_id"]) for ruling in read_rulings(path) if ruling["ruling"] == "keep"]


def proposal_lines(listing: dict) -> list[str]:
    lines = [PROPOSAL_NOTE, ""]
    for vote in sorted(_one_to_one_votes(listing["links"]), key=lambda vote: vote["vote_id"]):
        link = vote["proposed"]
        if link is not None:
            lines.append(f"- vote {link['vote_id']} | procedural | heading {link['heading']}; "
                         f"text: \"{link['tail'][-QUOTED_TAIL:]}\"")
    return lines


def _list(args, keep: list[tuple[int, int]] | None) -> int:
    listing = heading_links.list_heading_links(args.city)
    split = None if keep is None else heading_links.split_listing(listing, keep)
    print("\n".join(listing_lines(listing, top=args.top, split=split)))
    if args.out is not None:
        args.out.write_text("".join(row + "\n" for row in link_objects((split or listing)["links"])))
    if args.propose is not None:
        args.propose.write_text("".join(line + "\n" for line in proposal_lines(listing)))
    if split is not None:
        print("\n".join([*not_listed_lines(split["not_listed"]), "nothing written"]))
    else:
        print("nothing written")
    return 0


def _apply(args, keep: list[tuple[int, int]]) -> int:
    try:
        result = heading_links.apply_hide(
            args.city, expect_hide=args.expect_hide, expect_keep=args.expect_keep, keep=keep,
            save_path=args.save, write=args.yes)
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except heading_links.Refused as exc:
        print(str(exc), file=sys.stderr)
        return 3
    lines = not_listed_lines(result["not_listed"])
    outcome = result["outcome"]
    if outcome == heading_links.NOTHING_TO_DO:
        print("\n".join([*lines, "nothing to do"]))
        return 0
    lines += [f"to hide={result['to_hide']} expected={args.expect_hide}",
              f"to keep={result['to_keep']} expected={args.expect_keep}"]
    if outcome == heading_links.NOT_AS_EXPECTED:
        print("\n".join(lines), flush=True)
        print("refused: the listing is not the one expected; nothing written", file=sys.stderr)
        return 3
    if outcome == heading_links.DRY_RUN:
        lines.append("nothing written; --yes writes")
    else:
        lines.append(f"hidden={result['hidden']} kept as manual={result['kept']} saved={result['save_path']}")
    print("\n".join(lines))
    return 0


def _no_item(args, rulings: list[dict]) -> int:
    try:
        result = heading_links.mark_no_item(
            args.city, rulings, write=args.yes, expect=args.expect, save_path=args.save)
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except heading_links.Refused as exc:
        print(str(exc), file=sys.stderr)
        return 3
    counts = result["by_reason"]
    lines = [f"rulings={result['rulings']} procedural={counts['procedural']} off_agenda={counts['off_agenda']}",
             *(f"vote {state['vote_id']}: {state['state']}" for state in result["states"])]
    outcome = result["outcome"]
    if outcome == heading_links.NOTHING_TO_DO:
        print("\n".join([*lines, "nothing to do"]))
        return 0
    lines.append(f"would mark={result['would_mark']}"
                 + ("" if args.expect is None else f" expected={args.expect}"))
    if outcome == heading_links.NOT_AS_EXPECTED:
        print("\n".join(lines), flush=True)
        print("refused: the count is not the one expected; nothing written", file=sys.stderr)
        return 3
    if outcome == heading_links.DRY_RUN:
        lines.append("nothing written; --yes writes")
    else:
        lines.append(f"marked={result['marked']} saved={result['save_path']}")
    print("\n".join(lines))
    return 0


NOT_AVAILABLE = "not available"
CHECK_FAILED = 4


def check_lines(result: dict) -> list[str]:
    def figure(value) -> str:
        return NOT_AVAILABLE if value is None else str(value)

    votes, reasons = result["votes"], result["no_item_by_reason"]
    lines = [
        f"city={result['slug']} votes={votes}",
        f"linked={result['linked']} ({100 * result['linked'] / votes if votes else 0:.1f}%)",
        f"no item={NOT_AVAILABLE}" if reasons is None else
        f"no item={result['no_item']} (procedural={reasons['procedural']}, off_agenda={reasons['off_agenda']})",
        f"source missing={result['source_missing']}",
        f"waiting={result['waiting']}",
    ]
    for year in result["by_year"] or []:
        lines.append(
            f"{'(no date)' if year['year'] is None else year['year']}: votes={year['votes']} "
            f"linked={year['linked']} no item={figure(year['no_item'])} "
            f"source missing={year['source_missing']} waiting={year['waiting']}")
    lines += [
        f"an active link to a heading={result['to_heading']}",
        f"an active link and a no-item reason={figure(result['linked_and_no_item'])}",
        f"an active link that carries a reason={figure(result['active_with_reason'])}",
    ]
    if not result["migrated"]:
        lines.append(f"migration {heading_links.MIGRATION} is not applied: "
                     "no vote can be marked and no link can carry a reason")
    lines.append("check: ok" if result["ok"] else "check: FAILED")
    return lines


def _check(args) -> int:
    result = heading_links.check_vote_links(args.city, by_year=args.by_year)
    print("\n".join(check_lines(result)))
    return 0 if result["ok"] else CHECK_FAILED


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
    listed.add_argument("--keep", type=Path, default=None, metavar="FILE",
                        help="the Markdown file of written rulings; print how many links would be hidden and kept")
    apply = commands.add_parser(
        "apply", help="hide the listed links and lock the kept as manual; a dry run without --yes")
    apply.add_argument("--city", required=True, help="municipality slug")
    apply.add_argument("--keep", required=True, type=Path, metavar="FILE",
                       help="the Markdown file of written rulings, `- vote <id> item <id> | keep | <reason>`")
    apply.add_argument("--expect-hide", required=True, type=int, metavar="N",
                       help="the number of links to hide, as `list --keep` printed it")
    apply.add_argument("--expect-keep", required=True, type=int, metavar="K",
                       help="the number of links to keep, as `list --keep` printed it")
    apply.add_argument("--save", required=True, type=Path, metavar="FILE",
                       help="where the rows are saved before they are written; never written over")
    apply.add_argument("--yes", action="store_true",
                       help="write: two statements, no row deleted; without it nothing is written")
    no_item = commands.add_parser(
        "no-item", help="mark the votes ruled to have no agenda item; a dry run without --yes")
    no_item.add_argument("--city", required=True, help="municipality slug")
    no_item.add_argument("--rulings", required=True, type=Path, metavar="FILE",
                         help="the Markdown file of written rulings, `- vote <id> | procedural | <reason>` "
                              "or `- vote <id> | off_agenda | <reason>`")
    no_item.add_argument("--expect", type=int, default=None, metavar="N",
                         help="the number of votes to mark, as the dry run printed it; --yes needs it")
    no_item.add_argument("--save", type=Path, default=None, metavar="FILE",
                         help="where the rows are saved before they are written; never written over; "
                              "--yes needs it")
    no_item.add_argument("--yes", action="store_true",
                         help="write: one statement, one column; without it nothing is written")
    check = commands.add_parser(
        "check", help="count every vote of the city in one of four states and the faults; writes no row")
    check.add_argument("--city", required=True, help="municipality slug")
    check.add_argument("--by-year", action="store_true", help="add one line per year with the four states")
    args = parser.parse_args(argv)

    # Read before the database is: a file that does not parse stops the run here.
    keep = rulings = None
    try:
        if args.command == "no-item":
            if args.yes and (args.expect is None or args.save is None):
                print("no-item --yes needs --expect N and --save FILE", file=sys.stderr)
                return 2
            rulings = heading_links.read_no_item_rulings(args.rulings)
        elif args.command != "check" and args.keep is not None:
            keep = _kept_pairs(args.keep)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    try:
        if args.command == "apply":
            return _apply(args, keep)
        if args.command == "no-item":
            return _no_item(args, rulings)
        if args.command == "check":
            return _check(args)
        return _list(args, keep)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
