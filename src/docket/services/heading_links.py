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
item-number tier: the item, with the method; or `consent block` for a vote the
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

Plan `birmingham-vote-links-stop-the-damage`, M5 and M6.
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

# What `apply_hide` says it did.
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


def _next_match(vote: dict, items: list[dict], surnames: set[str]):
    """What the daily matching would do with a vote that has no active link: see the module."""
    if vote["minutes_reader"] is not None:
        return None
    if _classify_vote(vote) != "substantive":
        return CONSENT_BLOCK
    result = first_tier_match(vote, items, council_surnames=surnames, archived=is_archived_meeting(vote["clip"]))
    if not result:
        return None
    chosen = next(item for item in items if item["id"] == result[0])
    return {"item_id": chosen["id"], "item_number": chosen["item_number"], "title": chosen["title"],
            "method": result[2]}


def _read_listing(cur, slug: str) -> dict:
    """The listing, by SELECTs on the cursor given and nothing else."""
    city_id = _city_id(cur, slug)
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
    headings = {row["id"]: row for row in cur.fetchall() if is_heading(row)}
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
                    {**vote, "clip": row["clip"]}, items_by_meeting.get(row["meeting_id"], []),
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
        cur.execute(
            """SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = 'vote_agenda_items'
                  AND column_name = 'deactivated_reason'"""
        )
        if cur.fetchone() is None:
            raise Refused(
                "refused: this database has no column vote_agenda_items.deactivated_reason "
                "(migration 053_vote_link_reasons is not applied); nothing written")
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
