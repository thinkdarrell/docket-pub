"""Votes linked to an agenda heading: the listing the operator reads before those links are hidden.

A heading is a stored `agenda_items` row with no leading marker and no
description (`is_heading` in `docket.analysis.agenda_match`, the one statement
of the rule): `ROLL CALL`, `OLD AND NEW BUSINESS`, a line of the video player's
list that is not an item of business. The vote matcher links nothing to such a
row any more, but the links it made before that rule are still active, and a
reader who opens the `ROLL CALL` row of a meeting is shown a vote on a liquor
licence. `list_heading_links` lists every active link of a city that is not
manual and points at a heading, and says of each what a person needs to rule
on it. It reads in one transaction that it declares read-only and writes
nothing; `scripts/hide_heading_links.py list` prints what it returns.

Each link has a `kind`: `one-to-one` (association type `explicit`, a vote read
from the minutes), `consent` (`consent_named` or `consent_implicit`), `video`
(`explicit`, a vote read from the video) or `other`. Each has a `heading`, the
key its row is grouped under (`heading_key`): the first line of the title, cut
at its first colon, every run of digits replaced by `#`, white space
collapsed, upper-cased, at most 60 characters, so that
`PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT` and `PLEDGE OF ALLEGIANCE: COUNCILOR
JA` are one group and `ADDENDUM 54.` and `ADDENDUM 61.` are one group
`ADDENDUM #.`.

A one-to-one link's vote is marked as likely to be ruled `procedural` (a
motion with no agenda item: the minutes, an adjournment) on two signs, kept
apart. The heading sign: the key begins with `ROLL CALL`, `ADJOURN`,
`MINUTES`, or `APPROVAL OF` or `ADOPTION OF` the minutes
(`has_heading_sign`). The text sign: the vote's own tail names the minutes, an
adjournment, a recess, a suspension, an executive session or `agenda be`
(`has_text_sign`), the tail being the last `TAIL_LENGTH` characters before the
vote's own tally, lower-cased with white space collapsed (`vote_tail`). A vote
with both is `proposed`; the heading alone is a weak sign, since the words
`roll call` stand in the boilerplate near the first votes of a meeting. A link
of another kind carries neither sign and no tail.

A one-to-one link also carries `next_match`: what the worker's daily matching
would do with the vote the day after the link is hidden, were the vote not
marked. It is what `first_tier_match` in `docket.analysis.vote_matcher`
answers, the one owner of the matcher's tiers and their order, over the rows
of the vote's meeting that are not headings and, for a clip, without the
item-number tier, and, for a meeting held before 2024-01-01 (`TEXT_TIERS_FROM`
of that module, given the meeting's date), without the shared-facts and
title's-words tiers, and, for a meeting before 2024-01-01 of a city the pause
of the number tier names (`number_tier_paused` of that module, given the
city's slug and the meeting's date; Birmingham, decision `0178`), without the
resolution-number tier either, so that a vote of such a clip gets None from
every tier: the item, with the method; or `consent block` for a vote the
consent matcher would take up, which is not predicted further; or None. None
also for a vote that has another active link the hide leaves
(`other_active_links`, the vote's active links that are not themselves
listed), since the matcher takes up only a vote with none, and for a vote
written by a minutes reader, which the matcher never visits. No other tier or
rule is asked, so the field never names a row the matcher would not link.

`apply_hide` hides the listed links, and is the one function here that writes.
It makes the listing's reads again inside its own transaction, so what it
writes is what that transaction read and not what a person read earlier, and
it is held to two counts the operator gives it, the links to hide and the
links to keep: a listing of any other size is refused with nothing written.
A link a written ruling keeps (`- vote <id> item <id> | keep | <reason>`) is
not hidden; it is locked as manual, which no automatic writer changes and the
listing no longer names. Before any row is written the rows about to change
are read whole, locked against any other writer until the transaction ends,
and saved as JSON to a file that is never written over. Then one statement
hides (`is_active` false, `deactivated_reason` `heading`) and one locks the
kept (`is_manual` true), each reaching only a row that still has the id, the
vote and the item the listing gave it and is still active and not manual, and
each held to its row count: a count that is not the listed one rolls the
transaction back and takes the save file away. No row is deleted, no other
column but `updated_at` is written, and no other table is. Without `write`
the transaction is declared read-only and stops before the save file. The
reason column is migration 053's, and a database without it is refused before
anything is read. A second run finds no link listed and has nothing to do.

`mark_no_item` writes the other ruling a person can make: that a vote has no
agenda item at all (`procedural`: the minutes, an adjournment; `off_agenda`: a
matter that was never on the agenda), which the matcher then passes over. The
rulings are lines `- vote <id> | procedural | <reason>` or `- vote <id> |
off_agenda | <reason>` (`read_no_item_rulings`). It says how each ruled vote
stands and marks only a vote of the city that has no minutes reader, no mark
and no active link: a vote cannot be both linked and marked, and a mark is
never written over, whatever the ruling says. It is `apply_hide` again in
every guard: a dry run in a transaction declared read-only unless `write`; the
number to mark held to the count the operator gives; the `votes` rows read
whole under a lock, which also holds off any new link to them, and saved to a
file never written over; one statement that sets `no_item_reason` and no
other column, carrying each condition itself and held to its row count, a
short count rolling back and taking the file away; a database without
migration 053 refused; a second run with nothing to do.

`check_vote_links` puts every vote of a city, of any source, in exactly one of
four states by the first rule that fits: `linked` (at least one active link),
`no item` (marked), `source missing` (its meeting holds no agenda row) and
`waiting`. It counts three faults: an active link that is not manual and
points at a heading (the links the listing names), a vote with both an active
link and a mark, and an active link that still carries a reason for being
hidden. It writes nothing: one transaction declared read-only, at one
snapshot, every statement a SELECT. On a database without migration 053 no
vote can be marked and no link can carry a reason, so the `no item` state and
the last two faults are reported as not available (None) and the rest is
counted as usual.

Plan `birmingham-vote-links-stop-the-damage`, M5, M6 and M7.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import psycopg2.extras

from docket.analysis.agenda_match import is_heading
from docket.analysis.vote_matcher import _classify_vote, first_tier_match, is_archived_meeting
from docket.analysis.vote_resolution_extractor import _TALLY_RE, own_text
from docket.db import db

HEADING = "heading"
KINDS = ("one-to-one", "consent", "video", "other")
ONE_TO_ONE, CONSENT, VIDEO, OTHER = KINDS

# What `next_match` says of a vote the consent matcher would take up.
CONSENT_BLOCK = "consent block"

KEY_LENGTH = 60
TAIL_LENGTH = 600

# The two reasons a vote can be ruled to have no agenda item (`votes.no_item_reason`).
NO_ITEM_REASONS = ("procedural", "off_agenda")

# The migration that adds the reason columns the writes and the check read.
MIGRATION = "053_vote_link_reasons"

# What `apply_hide` and `mark_no_item` say they did.
NOTHING_TO_DO = "nothing to do"
NOT_AS_EXPECTED = "not as expected"
DRY_RUN = "dry run"
WRITTEN = "written"


class Refused(Exception):
    """A write that was refused, with nothing written: the message is the line to print."""

# Every character `str.strip` takes off, which is what "only white space" means to
# `is_heading`. PostgreSQL's `\S` is narrower (a no-break space is not white space to it), so
# the listing's SQL trims by this list and the two readings of "no description" are one.
WHITE_SPACE = "".join(chr(code) for code in range(sys.maxunicode + 1) if chr(code).isspace())

_DIGITS_RE = re.compile(r"[0-9]+")
_HEADING_SIGN_RE = re.compile(r"^(ROLL CALL|ADJOURN|MINUTES|(APPROVAL|ADOPTION) OF (THE )?(PREVIOUS )?MINUTES)")
_TEXT_SIGN_RE = re.compile(r"(minutes|adjourn|recess|suspend|executive session|agenda be)")
_NO_ITEM_RULING_RE = re.compile(r"^- vote (\d+) \| (procedural|off_agenda) \| (\S.*)$")


def heading_key(title: str | None) -> str:
    """The key a heading row is grouped under: the first line of its title, cut at the first
    colon, each run of digits replaced by `#`, white space collapsed, upper-cased, and cut to
    `KEY_LENGTH` characters. The empty string for a row with no title."""
    line = (title or "").split("\n", 1)[0].split(":", 1)[0]
    return " ".join(_DIGITS_RE.sub("#", line).split()).upper()[:KEY_LENGTH].rstrip()


def kind_of(association_type: str, source: str) -> str:
    """The kind of a link, from its association type and its vote's source."""
    if association_type in ("consent_named", "consent_implicit"):
        return CONSENT
    if association_type == "explicit" and source == "minutes_text":
        return ONE_TO_ONE
    if association_type == "explicit" and source == "video_ocr":
        return VIDEO
    return OTHER


def has_heading_sign(key: str) -> bool:
    """Whether a heading key reads as the roll call, the minutes or the adjournment."""
    return _HEADING_SIGN_RE.search(key) is not None


def vote_tail(raw_text: str | None, match_context: str | None) -> str:
    """The last `TAIL_LENGTH` characters before a stored vote's own tally, lower-cased with white
    space collapsed. The own tally is the last tally label (`Ayes:`, in any case) of the vote's
    own text (`own_text`, which ends where the next vote's tally starts); when that text holds
    no label, its last `TAIL_LENGTH` characters."""
    text = own_text(raw_text, match_context)
    labels = list(_TALLY_RE.finditer(text))
    if labels:
        text = text[:labels[-1].start()]
    return " ".join(text[-TAIL_LENGTH:].lower().split())


def has_text_sign(tail: str) -> bool:
    """Whether a vote's tail names a motion that has no agenda item."""
    return _TEXT_SIGN_RE.search(tail) is not None


def _city_id(cur, slug: str) -> int:
    cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"no municipality with slug {slug!r}")
    return row["id"]


def _has_column(cur, table: str, column: str) -> bool:
    """Whether the schema in use holds the column: the reason columns are migration 053's."""
    cur.execute(
        """SELECT 1 FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = %s AND column_name = %s""",
        (table, column),
    )
    return cur.fetchone() is not None


def _next_match(vote: dict, items: list[dict], surnames: set[str]):
    """What the daily matching would do with a vote that has no active link: see the module."""
    if vote["minutes_reader"] is not None:
        return None
    if _classify_vote(vote) != "substantive":
        return CONSENT_BLOCK
    result = first_tier_match(vote, items, council_surnames=surnames, archived=is_archived_meeting(vote["clip"]),
                              meeting_date=vote["meeting_date"], city_slug=vote["city_slug"])
    if not result:
        return None
    chosen = next(item for item in items if item["id"] == result[0])
    return {"item_id": chosen["id"], "item_number": chosen["item_number"], "title": chosen["title"],
            "method": result[2]}


def _headings(cur, city_id: int) -> dict[int, dict]:
    """The heading rows of the city that hold an active link that is not manual, by id."""
    # The rows of the city that hold a link the listing could name and have no description
    # (none, or only the characters of `WHITE_SPACE`); `is_heading` decides which of them
    # are headings.
    cur.execute(
        """SELECT ai.id, ai.title, COALESCE(ai.description, '') AS description
              FROM agenda_items ai
              JOIN meetings m ON m.id = ai.meeting_id
             WHERE m.municipality_id = %s
               AND (ai.description IS NULL OR btrim(ai.description, %s) = '')
               AND EXISTS (SELECT 1 FROM vote_agenda_items vai
                            WHERE vai.agenda_item_id = ai.id AND vai.is_active AND vai.is_manual = FALSE)
             ORDER BY ai.id""",
        (city_id, WHITE_SPACE),
    )
    return {row["id"]: row for row in cur.fetchall() if is_heading(row)}


def _read_listing(cur, slug: str) -> dict:
    """The listing, by SELECTs on the cursor given and nothing else."""
    headings = _headings(cur, _city_id(cur, slug))
    cur.execute(
        """SELECT vai.id AS link_id, vai.vote_id, vai.agenda_item_id AS item_id, vai.association_type,
                  vai.match_method, vai.match_confidence, v.source, v.meeting_id, m.external_id AS clip,
                  m.meeting_date,
                  (SELECT count(*) FROM vote_agenda_items o
                    WHERE o.vote_id = vai.vote_id AND o.is_active
                      AND NOT (o.is_manual = FALSE AND o.agenda_item_id = ANY(%(headings)s))) AS other_active_links
             FROM vote_agenda_items vai
             JOIN votes v ON v.id = vai.vote_id
             JOIN meetings m ON m.id = v.meeting_id
            WHERE vai.agenda_item_id = ANY(%(headings)s) AND vai.is_active AND vai.is_manual = FALSE
            ORDER BY m.meeting_date, m.id, vai.vote_id, vai.id""",
        {"headings": sorted(headings)},
    )
    rows = cur.fetchall()
    one_to_one = [row for row in rows if kind_of(row["association_type"], row["source"]) == ONE_TO_ONE]
    cur.execute(
        """SELECT id, resolution_number, match_context, raw_text, minutes_reader
             FROM votes WHERE id = ANY(%s) ORDER BY id""",
        (sorted({row["vote_id"] for row in one_to_one}),),
    )
    votes = {row["id"]: row for row in cur.fetchall()}
    # The rows and the council of each meeting whose vote the matcher would take up, by the
    # statements `_match_substantive` reads them with.
    meeting_ids = sorted({row["meeting_id"] for row in one_to_one if not row["other_active_links"]})
    items_by_meeting: dict[int, list[dict]] = {}
    cur.execute(
        """SELECT id, meeting_id, item_number, title, COALESCE(description, '') AS description
             FROM agenda_items WHERE meeting_id = ANY(%s) ORDER BY id""",
        (meeting_ids,),
    )
    for item in cur.fetchall():
        items_by_meeting.setdefault(item["meeting_id"], []).append(item)
    surnames: dict[int, set[str]] = {}
    cur.execute(
        """SELECT m.id AS meeting_id, cm.name FROM council_members cm
             JOIN meetings m ON m.municipality_id = cm.municipality_id
            WHERE m.id = ANY(%s)
              AND cm.active = TRUE
              AND (cm.term_start IS NULL OR cm.term_start <= m.meeting_date)
              AND (cm.term_end IS NULL OR cm.term_end >= m.meeting_date)""",
        (meeting_ids,),
    )
    for row in cur.fetchall():
        if row["name"] and row["name"].split():
            surnames.setdefault(row["meeting_id"], set()).add(row["name"].split()[-1])

    links: list[dict] = []
    for row in rows:
        title = headings[row["item_id"]]["title"]
        key = heading_key(title)
        kind = kind_of(row["association_type"], row["source"])
        link = {
            "link_id": row["link_id"],
            "vote_id": row["vote_id"],
            "item_id": row["item_id"],
            "meeting_id": row["meeting_id"],
            "clip": row["clip"],
            "meeting_date": row["meeting_date"],
            "kind": kind,
            "association_type": row["association_type"],
            "match_method": row["match_method"],
            "match_confidence": row["match_confidence"],
            "item_title": title,
            "heading": key,
            "other_active_links": row["other_active_links"],
            "heading_sign": False,
            "text_sign": False,
            "proposed": False,
            "tail": None,
            "next_match": None,
        }
        if kind == ONE_TO_ONE:
            vote = votes[row["vote_id"]]
            link["tail"] = vote_tail(vote["raw_text"], vote["match_context"])
            link["heading_sign"] = has_heading_sign(key)
            link["text_sign"] = has_text_sign(link["tail"])
            link["proposed"] = link["heading_sign"] and link["text_sign"]
            if not row["other_active_links"]:
                link["next_match"] = _next_match(
                    {**vote, "clip": row["clip"], "meeting_date": row["meeting_date"], "city_slug": slug},
                    items_by_meeting.get(row["meeting_id"], []),
                    surnames.get(row["meeting_id"], set()))
        links.append(link)
    return {"slug": slug, "links": links, "groups": _groups(links)}


def _groups(links: list[dict]) -> list[dict]:
    """One group per heading key, most links first and then by the key."""
    by_key: dict[str, list[dict]] = {}
    for link in links:
        by_key.setdefault(link["heading"], []).append(link)
    groups = []
    for key, members in by_key.items():
        methods: dict[str, int] = {}
        for link in members:
            if link["kind"] == ONE_TO_ONE:
                method = link["match_method"] or "none"
                methods[method] = methods.get(method, 0) + 1
        dates = [link["meeting_date"] for link in members if link["meeting_date"] is not None]
        groups.append({
            "heading": key,
            "links": len(members),
            "by_kind": {kind: sum(1 for link in members if link["kind"] == kind) for kind in KINDS},
            "by_method": dict(sorted(methods.items(), key=lambda pair: (-pair[1], pair[0]))),
            "votes": len({link["vote_id"] for link in members}),
            "meetings": len({link["meeting_id"] for link in members}),
            "first": min(dates, default=None),
            "last": max(dates, default=None),
            "heading_sign": has_heading_sign(key),
        })
    return sorted(groups, key=lambda group: (-group["links"], group["heading"]))


def list_heading_links(slug: str, *, read_only: bool = True) -> dict:
    """Every active link of the city that is not manual and points at a heading.

    Returns `{"slug", "links", "groups"}`. `links` holds one record per link,
    ordered by meeting date, meeting, vote and link: `link_id`, `vote_id`,
    `item_id`, `meeting_id`, `clip` (the meeting's `external_id`),
    `meeting_date`, `kind`, `association_type`, `match_method`,
    `match_confidence`, `item_title`, `heading` (the row's key),
    `other_active_links`, `heading_sign`, `text_sign`, `proposed`, `tail` and
    `next_match`; the module docstring says what each of the last six is.
    `groups` holds one record per heading key, most links first and then by
    the key: `heading`, `links`, `by_kind` (a count for each of `KINDS`),
    `by_method` (the methods of its one-to-one links, most first), `votes`,
    `meetings`, `first` and `last` (meeting dates) and `heading_sign`.

    One transaction, every statement a SELECT, no temporary table. With
    `read_only`, the default, its first statement is `SET TRANSACTION READ
    ONLY`, so a statement that writes would be refused by the database; without
    it the same reads are made and the transaction is not declared so, for a
    caller that will write what it listed. Raises ValueError for an unknown
    slug.
    """
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        if read_only:
            cur.execute("SET TRANSACTION READ ONLY")
        return _read_listing(cur, slug)


def split_listing(listing: dict, keep: list[tuple[int, int]]) -> dict:
    """A listing's links split by the written rulings: `{"links", "hide", "keep", "not_listed"}`.

    `keep` is the `(vote_id, item_id)` pairs ruled `keep`. `links` is every
    listed link in the listing's order, each a copy that also says whether it
    is `kept`; `hide` and `keep` are the two halves of it; `not_listed` is the
    pairs ruled on that the listing does not name, in the order given. A kept
    link stays active, so the vote that holds one is not taken up by the
    matcher: each of its links has `next_match` None, and each of its other
    listed links counts the kept one among its `other_active_links`.
    """
    pairs = set(keep)
    kept_of_vote: dict[int, int] = {}
    for link in listing["links"]:
        if (link["vote_id"], link["item_id"]) in pairs:
            kept_of_vote[link["vote_id"]] = kept_of_vote.get(link["vote_id"], 0) + 1
    links = []
    for link in listing["links"]:
        kept = (link["vote_id"], link["item_id"]) in pairs
        link = {**link, "kept": kept}
        others = kept_of_vote.get(link["vote_id"], 0) - (1 if kept else 0)
        if link["vote_id"] in kept_of_vote:
            link["next_match"] = None
            link["other_active_links"] += others
        links.append(link)
    listed = {(link["vote_id"], link["item_id"]) for link in links}
    return {
        "links": links,
        "hide": [link for link in links if not link["kept"]],
        "keep": [link for link in links if link["kept"]],
        "not_listed": [pair for pair in keep if pair not in listed],
    }


_LISTED_SQL = """
  FROM unnest(%s::int[], %s::int[], %s::int[]) AS listed(id, vote_id, item_id)
 WHERE vai.id = listed.id
   AND vai.vote_id = listed.vote_id
   AND vai.agenda_item_id = listed.item_id
   AND vai.is_active
   AND vai.is_manual = FALSE"""

_HIDE_SQL = """UPDATE vote_agenda_items vai
   SET is_active = FALSE, deactivated_reason = 'heading', updated_at = NOW()""" + _LISTED_SQL

_KEEP_SQL = """UPDATE vote_agenda_items vai
   SET is_manual = TRUE, updated_at = NOW()""" + _LISTED_SQL


def _listed(links: list[dict]) -> tuple[list[int], list[int], list[int]]:
    return ([link["link_id"] for link in links], [link["vote_id"] for link in links],
            [link["item_id"] for link in links])


def apply_hide(slug: str, *, expect_hide: int, expect_keep: int, keep: list[tuple[int, int]],
               save_path: Path, write: bool = False) -> dict:
    """Hide the listed links to a heading and lock as manual those a ruling keeps.

    Returns `{"slug", "outcome", "to_hide", "to_keep", "not_listed", "hidden",
    "kept", "save_path"}`. `to_hide` and `to_keep` count the listing this
    transaction read, split by `keep` (the `(vote_id, item_id)` pairs ruled
    `keep`); `not_listed` is the pairs ruled on that it does not name, which
    change nothing. `outcome` is one of four. `nothing to do`: no link is
    listed. `not as expected`: `to_hide` is not `expect_hide` or `to_keep` is
    not `expect_keep`. `dry run`: the counts are the expected ones and `write`
    is false. In those three nothing is written, the save file included, and
    `hidden`, `kept` and `save_path` are 0, 0 and None. `written`: the rows
    were saved to `save_path` and then written, and `hidden` and `kept` are
    the two statements' row counts.

    One transaction, read-only by declaration unless `write`. The save file is
    `{"slug", "hidden", "kept_as_manual"}`, the last two the whole
    `vote_agenda_items` rows as they stood, in id order, read under a row lock
    that holds until the transaction ends. Raises `ValueError` for an unknown
    slug; `FileExistsError`, before any row is written, when `save_path`
    exists; and `Refused`, with nothing written, when the database has no
    `deactivated_reason` column or when a statement's row count is not the
    listed one, in which case the transaction is rolled back and the save
    file removed.
    """
    save_path = Path(save_path)
    result = {"slug": slug, "outcome": NOTHING_TO_DO, "to_hide": 0, "to_keep": 0, "not_listed": [],
              "hidden": 0, "kept": 0, "save_path": None}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        if not write:
            cur.execute("SET TRANSACTION READ ONLY")
        if not _has_column(cur, "vote_agenda_items", "deactivated_reason"):
            raise Refused(
                "refused: this database has no column vote_agenda_items.deactivated_reason "
                f"(migration {MIGRATION} is not applied); nothing written")
        split = split_listing(_read_listing(cur, slug), keep)
        to_hide, to_keep = split["hide"], split["keep"]
        result.update(to_hide=len(to_hide), to_keep=len(to_keep), not_listed=split["not_listed"])
        if not to_hide and not to_keep:
            return result
        if len(to_hide) != expect_hide or len(to_keep) != expect_keep:
            result["outcome"] = NOT_AS_EXPECTED
            return result
        if not write:
            result["outcome"] = DRY_RUN
            return result

        # The rows as they stand, locked: no other writer changes one between this read
        # and the statements below, so the file holds what the statements wrote over.
        cur.execute(
            "SELECT * FROM vote_agenda_items WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
            (sorted(link["link_id"] for link in split["links"]),),
        )
        kept_ids = {link["link_id"] for link in to_keep}
        document: dict = {"slug": slug, "hidden": [], "kept_as_manual": []}
        for row in cur.fetchall():
            document["kept_as_manual" if row["id"] in kept_ids else "hidden"].append(dict(row))
        try:
            handle = open(save_path, "x")
        except FileExistsError:
            raise FileExistsError(
                f"{save_path} exists and is not written over; name a save file that does not exist") from None
        try:
            with handle:
                json.dump(document, handle, default=str, indent=1)
                handle.write("\n")
            for statement, links, key in ((_HIDE_SQL, to_hide, "hidden"), (_KEEP_SQL, to_keep, "kept")):
                if not links:
                    continue
                cur.execute(statement, _listed(links))
                if cur.rowcount != len(links):
                    raise Refused(
                        f"refused: {cur.rowcount} rows would change where {len(links)} were listed; rolled back")
                result[key] = cur.rowcount
        except BaseException:
            # Nothing of this transaction is kept, so the file would describe a write
            # that was not made.
            save_path.unlink()
            raise
        result.update(outcome=WRITTEN, save_path=save_path)
        return result


def read_no_item_rulings(path: Path) -> list[dict]:
    """Read the written no-item rulings: one `{"vote_id", "ruling", "reason"}` per list line.

    A ruling is a line `- vote <id> | procedural | <reason>` or
    `- vote <id> | off_agenda | <reason>`. Every line that begins `- vote `
    must be one, and a vote is ruled on once: anything else raises
    `ValueError` naming the line. Other lines are prose and are ignored.
    """
    rulings: list[dict] = []
    seen: dict[int, int] = {}
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.startswith("- vote "):
            continue
        match = _NO_ITEM_RULING_RE.match(line)
        if match is None:
            raise ValueError(
                f"{path}: line {number} is not a ruling "
                "(`- vote <id> | procedural | <reason>` or `... | off_agenda | <reason>`): " + line
            )
        vote_id = int(match.group(1))
        if vote_id in seen:
            raise ValueError(f"{path}: line {number} rules again on vote {vote_id}, ruled on at line {seen[vote_id]}")
        seen[vote_id] = number
        rulings.append({"vote_id": vote_id, "ruling": match.group(2), "reason": match.group(3).rstrip()})
    return rulings


_RULED_SQL = """SELECT ruled.vote_id, v.id AS found, v.no_item_reason,
       (m.municipality_id = %s AND v.minutes_reader IS NULL) AS the_citys,
       EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id = v.id AND vai.is_active) AS linked
  FROM unnest(%s::int[]) AS ruled(vote_id)
  LEFT JOIN votes v ON v.id = ruled.vote_id
  LEFT JOIN meetings m ON m.id = v.meeting_id"""

_MARK_SQL = """UPDATE votes v
   SET no_item_reason = ruled.reason
  FROM unnest(%s::int[], %s::text[]) AS ruled(vote_id, reason)
 WHERE v.id = ruled.vote_id
   AND v.no_item_reason IS NULL
   AND v.minutes_reader IS NULL
   AND EXISTS (SELECT 1 FROM meetings m WHERE m.id = v.meeting_id AND m.municipality_id = %s)
   AND NOT EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id = v.id AND vai.is_active)"""


def _ruled_state(slug: str, ruling: str, row: dict) -> str:
    """How a ruled vote stands, by the first rule that fits."""
    if row["found"] is None:
        return "no such vote"
    if not row["the_citys"]:
        return f"not a vote of {slug} without a minutes reader, left alone"
    if row["no_item_reason"] == ruling:
        return f"already marked {ruling}"
    if row["no_item_reason"] is not None:
        return f"already marked {row['no_item_reason']}, ruled {ruling}; left alone"
    if row["linked"]:
        return "has an active link, left alone"
    return f"would mark {ruling}"


def mark_no_item(slug: str, rulings: list[dict], *, write: bool = False, expect: int | None = None,
                 save_path: Path | None = None) -> dict:
    """Say how each ruled vote stands and, with `write`, mark those that may be marked.

    Returns `{"slug", "outcome", "rulings", "by_reason", "states",
    "would_mark", "marked", "save_path"}`. `rulings` is their number and
    `by_reason` a count for each of `NO_ITEM_REASONS`. `states` holds one
    `{"vote_id", "ruling", "state"}` per ruling in the order given, the state
    as it was before any write: `no such vote`; `not a vote of <slug> without
    a minutes reader, left alone`; `already marked <reason>` (the reason
    ruled); `already marked <reason>, ruled <other>; left alone` (a mark is
    never written over); `has an active link, left alone`; or `would mark
    <reason>`. `would_mark` counts the last. `outcome` is one of four.
    `nothing to do`: no vote would be marked. `not as expected`: `expect` is
    given and is not `would_mark`. `dry run`: `write` is false. In those three
    nothing is written, the save file included, and `marked` and `save_path`
    are 0 and None. `written`: the rows were saved to `save_path` and then
    marked, and `marked` is the statement's row count.

    One transaction, read-only by declaration unless `write`, which needs
    `expect` and `save_path`. The save file is `{"slug", "marked"}`, the
    second the whole `votes` rows as they stood, in id order, read under a row
    lock that holds until the transaction ends and that no new link to the
    vote can be written past. One statement then sets `no_item_reason`, and
    nothing else, on a vote that is still the city's, without a minutes
    reader, unmarked and without an active link. Raises `ValueError` for an
    unknown slug or a writing run without `expect` or `save_path`;
    `FileExistsError`, before any row is written, when `save_path` exists; and
    `Refused`, with nothing written, when the database has no `no_item_reason`
    column or when the statement's row count is not `would_mark`, in which
    case the transaction is rolled back and the save file removed.
    """
    if write and (expect is None or save_path is None):
        raise ValueError("a writing run needs the number of votes expected and a save file")
    result = {"slug": slug, "outcome": NOTHING_TO_DO, "rulings": len(rulings),
              "by_reason": {reason: sum(1 for ruling in rulings if ruling["ruling"] == reason)
                            for reason in NO_ITEM_REASONS},
              "states": [], "would_mark": 0, "marked": 0, "save_path": None}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        if not write:
            cur.execute("SET TRANSACTION READ ONLY")
        if not _has_column(cur, "votes", "no_item_reason"):
            raise Refused(
                "refused: this database has no column votes.no_item_reason "
                f"(migration {MIGRATION} is not applied); nothing written")
        city_id = _city_id(cur, slug)
        cur.execute(_RULED_SQL, (city_id, [ruling["vote_id"] for ruling in rulings]))
        rows = {row["vote_id"]: row for row in cur.fetchall()}
        to_mark = []
        for ruling in rulings:
            state = _ruled_state(slug, ruling["ruling"], rows[ruling["vote_id"]])
            result["states"].append({"vote_id": ruling["vote_id"], "ruling": ruling["ruling"], "state": state})
            if state.startswith("would mark "):
                to_mark.append(ruling)
        result["would_mark"] = len(to_mark)
        if not to_mark:
            return result
        if expect is not None and len(to_mark) != expect:
            result["outcome"] = NOT_AS_EXPECTED
            return result
        if not write:
            result["outcome"] = DRY_RUN
            return result

        # The rows as they stand, locked: no other writer changes one, or links one,
        # between this read and the statement below.
        save_path = Path(save_path)
        cur.execute("SELECT * FROM votes WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
                    (sorted(ruling["vote_id"] for ruling in to_mark),))
        document = {"slug": slug, "marked": [dict(row) for row in cur.fetchall()]}
        try:
            handle = open(save_path, "x")
        except FileExistsError:
            raise FileExistsError(
                f"{save_path} exists and is not written over; name a save file that does not exist") from None
        try:
            with handle:
                json.dump(document, handle, default=str, indent=1)
                handle.write("\n")
            cur.execute(_MARK_SQL, ([ruling["vote_id"] for ruling in to_mark],
                                    [ruling["ruling"] for ruling in to_mark], city_id))
            if cur.rowcount != len(to_mark):
                raise Refused(
                    f"refused: {cur.rowcount} rows would change where {len(to_mark)} were to be marked; rolled back")
            result["marked"] = cur.rowcount
        except BaseException:
            # Nothing of this transaction is kept, so the file would describe a write
            # that was not made.
            save_path.unlink()
            raise
        result.update(outcome=WRITTEN, save_path=save_path)
        return result


# Every vote of the city in one state, counted by the year of its meeting. `{reason}` is the
# mark's column, or a NULL on a database that has not had migration 053.
_STATES_SQL = """SELECT s.year, s.state, s.reason, count(*) AS n
  FROM (SELECT EXTRACT(YEAR FROM m.meeting_date)::int AS year, {reason} AS reason,
               CASE WHEN EXISTS (SELECT 1 FROM vote_agenda_items vai
                                  WHERE vai.vote_id = v.id AND vai.is_active) THEN 'linked'
                    WHEN {reason} IS NOT NULL THEN 'no_item'
                    WHEN NOT EXISTS (SELECT 1 FROM agenda_items ai
                                      WHERE ai.meeting_id = v.meeting_id) THEN 'source_missing'
                    ELSE 'waiting' END AS state
          FROM votes v
          JOIN meetings m ON m.id = v.meeting_id
         WHERE m.municipality_id = %s) s
 GROUP BY s.year, s.state, s.reason"""

_STATES = ("linked", "no_item", "source_missing", "waiting")


def check_vote_links(slug: str, *, by_year: bool = False) -> dict:
    """Every vote of the city in exactly one state, and the three faults counted.

    Returns `{"slug", "migrated", "votes", "linked", "no_item",
    "no_item_by_reason", "source_missing", "waiting", "to_heading",
    "linked_and_no_item", "active_with_reason", "ok", "by_year"}`. `votes` is
    every vote of the city, of any source, and the four states add up to it:
    `linked`, at least one active link; `no_item`, a `no_item_reason`
    (`no_item_by_reason` counts each of `NO_ITEM_REASONS`); `source_missing`,
    its meeting holds no agenda row; `waiting`, anything else; each vote in
    the first that fits. The faults: `to_heading`, the active links that are
    not manual and point at a heading, which are the links
    `list_heading_links` names; `linked_and_no_item`, the votes with an active
    link and a mark; `active_with_reason`, the active links whose
    `deactivated_reason` is not NULL. `ok` is true when each fault is 0.
    `by_year`, when asked for, is one `{"year", "votes", "linked", "no_item",
    "source_missing", "waiting"}` per year of the meeting's date, in order, a
    meeting with no date last under None; otherwise None.

    `migrated` says whether the database has the two reason columns of
    migration 053. Without them no vote can be marked and no link can carry a
    reason: `no_item`, `no_item_by_reason`, `linked_and_no_item` and
    `active_with_reason` are None (and `no_item` in each year), neither column
    is read, and `ok` is decided by `to_heading` alone.

    One transaction, declared read-only and at one snapshot (`REPEATABLE
    READ`), so the figures agree with each other while other sessions write;
    every statement is a SELECT. Raises `ValueError` for an unknown slug and
    `RuntimeError` if the four states do not add up to the votes.
    """
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        city_id = _city_id(cur, slug)
        migrated = (_has_column(cur, "votes", "no_item_reason")
                    and _has_column(cur, "vote_agenda_items", "deactivated_reason"))
        cur.execute(
            "SELECT count(*) AS n FROM votes v JOIN meetings m ON m.id = v.meeting_id WHERE m.municipality_id = %s",
            (city_id,),
        )
        votes = cur.fetchone()["n"]
        cur.execute(_STATES_SQL.replace("{reason}", "v.no_item_reason" if migrated else "NULL::text"), (city_id,))
        counted = cur.fetchall()
        cur.execute(
            """SELECT count(*) AS n FROM vote_agenda_items vai
                WHERE vai.agenda_item_id = ANY(%s) AND vai.is_active AND vai.is_manual = FALSE""",
            (sorted(_headings(cur, city_id)),),
        )
        to_heading = cur.fetchone()["n"]
        active_with_reason = None
        if migrated:
            cur.execute(
                """SELECT count(*) AS n FROM vote_agenda_items vai
                     JOIN votes v ON v.id = vai.vote_id
                     JOIN meetings m ON m.id = v.meeting_id
                    WHERE m.municipality_id = %s AND vai.is_active AND vai.deactivated_reason IS NOT NULL""",
                (city_id,),
            )
            active_with_reason = cur.fetchone()["n"]

    totals = {state: 0 for state in _STATES}
    by_reason = {reason: 0 for reason in NO_ITEM_REASONS}
    years: dict = {}
    linked_and_no_item = 0
    for row in counted:
        totals[row["state"]] += row["n"]
        year = years.setdefault(row["year"], {"year": row["year"], "votes": 0, **{state: 0 for state in _STATES}})
        year["votes"] += row["n"]
        year[row["state"]] += row["n"]
        if row["state"] == "no_item":
            by_reason[row["reason"]] += row["n"]
        elif row["state"] == "linked" and row["reason"] is not None:
            linked_and_no_item += row["n"]
    if sum(totals.values()) != votes:
        raise RuntimeError(f"the four states hold {sum(totals.values())} votes and {slug} has {votes}")
    result = {
        "slug": slug, "migrated": migrated, "votes": votes, **totals, "no_item_by_reason": by_reason,
        "to_heading": to_heading, "linked_and_no_item": linked_and_no_item,
        "active_with_reason": active_with_reason,
        "by_year": sorted(years.values(), key=lambda year: (year["year"] is None, year["year"])) if by_year else None,
    }
    if not migrated:
        result.update(no_item=None, no_item_by_reason=None, linked_and_no_item=None)
        for year in result["by_year"] or []:
            year["no_item"] = None
    result["ok"] = not (to_heading or result["linked_and_no_item"] or active_with_reason)
    return result
