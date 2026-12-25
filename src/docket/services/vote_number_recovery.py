"""Recover the number a minutes vote's own heading prints, from the city's minutes themselves.

Each minutes vote may carry the number the clerk prints above the motion
(`RESOLUTION NO. 1970-25`). The correction of stored votes
(`docket.services.vote_numbers`) could only look at the excerpt stored with
each vote, which begins 1,500 characters before the vote. When a resolution is
long its heading lies before the excerpt, and such a vote holds NULL though the
city's minutes may well print its number. This module reads the city's minutes
for those votes, finds each vote in them, and gives the number its own heading
prints, or says why none is stored.

The candidates are the first-writer minutes votes of a city
(`source = 'minutes_text'`, `minutes_reader IS NULL`) that hold no number and
whose stored text holds exactly one tally and no heading line. A saved listing
of the correction (`read_old_numbers`) narrows them to the votes it set to
NULL and supplies the number each held before.

`fetch_minutes` asks the city's adapter for the minutes of the candidates'
meetings, one request at a time and never less than `MIN_DELAY` seconds apart,
and keeps each answer in a cache directory, so a run stopped part way is
resumed by running it again. `plan_recovery` reads that cache and the database
and writes nothing. `apply_recovery` writes the recovered numbers in one
statement, only where the vote still holds NULL. No vote link is written.

A stored vote is found in the minutes by its excerpt: the text is parsed as
ingest parses it and the stored `raw_text` is compared, runs of whitespace
collapsed, with the parsed vote at the position the vote's `external_id` names
and otherwise with every parsed vote, where exactly one must have it. A vote
not found stores nothing. The number is the parser's, which is decision
`0155`'s rule (`docket.analysis.vote_resolution_extractor.own_number`) on the
vote's whole passage. Plan `birmingham-votes-carry-printed-numbers`, M1.
"""

from __future__ import annotations

import re
from pathlib import Path

import psycopg2.extras

from docket.adapters import get_adapter
from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_matcher import _try_resolution_match
from docket.analysis.vote_resolution_extractor import (
    own_number,
    own_passage,
    tally_count,
)
from docket.db import db
from docket.models.protocol import RawMeeting

MIN_DELAY = 2.0

RECOVERED = "recovered"
NO_HEADING = "no heading in the passage"
NOT_FOUND = "vote not found in the text"
NOT_SERVED = "minutes not served"
NO_MINUTES_LINK = "no minutes link"
NOT_FETCHED = "minutes not fetched"

# What a skip file holds, one line.
SKIP_NO_LINK = "no minutes link"
SKIP_NO_TEXT = "no PDF text from the city"

PASSAGE_END = 800
OLD_LINE_LENGTH = 160

_VOTE_LINE_RE = re.compile(r"^vote (\d+)\s+(\S+) -> (\S+)$")
_LINK_LINE_RE = re.compile(r"^link not found again: vote (\d+) item (\d+)$")
_POSITION_RE = re.compile(r"-vote-(\d+)$")

_COUNT_OF_OUTCOME = {
    RECOVERED: "recovered",
    NO_HEADING: "no_heading",
    NOT_FOUND: "not_found",
    NOT_SERVED: "not_served",
    NO_MINUTES_LINK: "no_minutes_link",
    NOT_FETCHED: "not_fetched",
}


def read_old_numbers(path: Path) -> dict:
    """Read a listing `scripts/correct_vote_resolution_numbers.py` saved.

    `numbers` is vote id to old number for the lines whose new number is NULL;
    `all_numbers` is vote id to `(old, new)` for every vote line, None for
    NULL; `links` is the `(vote_id, item_id)` pairs of the lines
    `link not found again: vote <id> item <id>`, in file order. Every other
    line is ignored.
    """
    numbers: dict[int, str] = {}
    all_numbers: dict[int, tuple[str | None, str | None]] = {}
    links: list[tuple[int, int]] = []
    for line in Path(path).read_text().splitlines():
        vote = _VOTE_LINE_RE.match(line)
        if vote:
            vote_id = int(vote.group(1))
            old = None if vote.group(2) == "NULL" else vote.group(2)
            new = None if vote.group(3) == "NULL" else vote.group(3)
            all_numbers[vote_id] = (old, new)
            if new is None:
                numbers[vote_id] = vote.group(2)
            continue
        link = _LINK_LINE_RE.match(line)
        if link:
            links.append((int(link.group(1)), int(link.group(2))))
    return {"numbers": numbers, "all_numbers": all_numbers, "links": links}


def _city(cur, slug: str) -> dict:
    cur.execute("SELECT id, adapter_class, adapter_config FROM municipalities WHERE slug = %s", (slug,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"no municipality with slug {slug!r}")
    return row


def _candidates(cur, city_id: int, old: dict | None) -> tuple[list[dict], int]:
    """The votes the recovery reads, in id order, and how many the old-numbers file left out."""
    cur.execute(
        """SELECT v.id, v.external_id, v.raw_text, v.meeting_id,
                  m.meeting_date, m.external_id AS clip
             FROM votes v
             JOIN meetings m ON m.id = v.meeting_id
            WHERE m.municipality_id = %s
              AND v.source = 'minutes_text'
              AND v.minutes_reader IS NULL
              AND v.resolution_number IS NULL
            ORDER BY v.id""",
        (city_id,),
    )
    candidates: list[dict] = []
    left_out = 0
    for vote in cur.fetchall():
        if tally_count(vote["raw_text"]) != 1 or own_number(vote["raw_text"]) is not None:
            continue
        if old is not None and vote["id"] not in old["numbers"]:
            left_out += 1
            continue
        candidates.append(vote)
    return candidates, left_out


def _text_path(cache_dir: Path, clip) -> Path:
    return Path(cache_dir) / f"minutes-{clip}.txt"


def _skip_path(cache_dir: Path, clip) -> Path:
    return Path(cache_dir) / f"minutes-{clip}.skip"


def fetch_minutes(slug: str, cache_dir: Path, old: dict | None = None, *,
                  delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]:
    """Keep in `cache_dir` the minutes text of each meeting the recovery reads.

    The meetings are those of the candidates and, when `old` is given, those
    of the votes its `links` name; one `{"clip", "meeting_date", "status",
    "reason"}` per meeting in date order, the status `cached`, `fetched` or
    `skipped`. A meeting whose text is cached is not asked for; one recorded
    as skipped is asked for again only with `retry_skipped`; one with no
    minutes link is never asked for. The city's adapter makes the request and
    sleeps after it, never less than `MIN_DELAY` seconds. Nothing is written
    to the database.
    """
    cache_dir = Path(cache_dir)
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        candidates, _ = _candidates(cur, city["id"], old)
        meeting_ids = {vote["meeting_id"] for vote in candidates}
        if old is not None and old["links"]:
            cur.execute(
                """SELECT DISTINCT v.meeting_id
                     FROM votes v
                     JOIN meetings m ON m.id = v.meeting_id
                    WHERE v.id = ANY(%s) AND m.municipality_id = %s""",
                ([vote_id for vote_id, _ in old["links"]], city["id"]),
            )
            meeting_ids.update(row["meeting_id"] for row in cur.fetchall())
        cur.execute(
            """SELECT id, external_id, title, meeting_date, meeting_type,
                      agenda_url, minutes_url, video_url, source_url
                 FROM meetings
                WHERE id = ANY(%s)
                ORDER BY meeting_date, id""",
            (sorted(meeting_ids),),
        )
        meetings = cur.fetchall()

    # The connection is closed before the first request: the requests are
    # seconds apart and the database is not held open across them.
    config = dict(city["adapter_config"] or {})
    config["delay"] = max(float(delay), MIN_DELAY)
    adapter = get_adapter(city["adapter_class"], slug, config)
    if not callable(getattr(adapter, "fetch_minutes_text", None)):
        raise ValueError(
            f"the adapter of {slug!r} ({city['adapter_class']}) has no fetch_minutes_text; "
            "its minutes cannot be read"
        )

    cache_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for meeting in meetings:
        clip = meeting["external_id"]
        text_path, skip_path = _text_path(cache_dir, clip), _skip_path(cache_dir, clip)
        row = {"clip": clip, "meeting_date": meeting["meeting_date"], "status": "skipped", "reason": None}
        rows.append(row)
        if text_path.exists():
            row["status"] = "cached"
            continue
        if skip_path.exists() and not retry_skipped:
            row["reason"] = skip_path.read_text().strip()
            continue
        if not meeting["minutes_url"]:
            skip_path.write_text(SKIP_NO_LINK + "\n")
            row["reason"] = SKIP_NO_LINK
            continue
        text = adapter.fetch_minutes_text(RawMeeting(
            external_id=clip,
            municipality_slug=slug,
            title=meeting["title"],
            meeting_date=meeting["meeting_date"],
            meeting_type=meeting["meeting_type"],
            agenda_url=meeting["agenda_url"],
            minutes_url=meeting["minutes_url"],
            video_url=meeting["video_url"],
            source_url=meeting["source_url"],
        ))
        if text is None:
            skip_path.write_text(SKIP_NO_TEXT + "\n")
            row["reason"] = SKIP_NO_TEXT
            continue
        # Bytes, so the text is kept as the adapter returned it, line ends included.
        text_path.write_bytes(text.encode("utf-8"))
        skip_path.unlink(missing_ok=True)
        row["status"] = "fetched"
    return rows


def _norm(text: str | None) -> str:
    """Every run of whitespace as one space, the ends stripped."""
    return " ".join((text or "").split())


def _find_vote(parsed: list, vote: dict):
    """The parsed vote a stored vote is, or None.

    First the parsed vote at the position the stored `external_id` names
    (`<clip>-vote-<n>`, n from 1 in the parser's order); otherwise the one
    parsed vote with the stored excerpt, and none when two or more have it.
    """
    stored = _norm(vote["raw_text"])
    position = _POSITION_RE.search(vote["external_id"] or "")
    if position:
        n = int(position.group(1))
        if 1 <= n <= len(parsed) and _norm(parsed[n - 1].raw_text) == stored:
            return parsed[n - 1]
    same = [p for p in parsed if _norm(p.raw_text) == stored]
    if len(same) == 1:
        return same[0]
    return None


def _passage_ends(passage: str) -> tuple[str, str]:
    """The passage's first and last 800 characters; a passage under 1,600 whole, with no tail."""
    if len(passage) < 2 * PASSAGE_END:
        return passage, ""
    return passage[:PASSAGE_END], passage[-PASSAGE_END:]


def _old_line(passage: str, old: str | None) -> str | None:
    """The last line of the passage that holds the old number, stripped and cut at 160 characters."""
    if not old:
        return None
    for line in reversed(passage.splitlines()):
        if old in line:
            return line.strip()[:OLD_LINE_LENGTH]
    return None


def plan_recovery(slug: str, cache_dir: Path, old: dict | None = None) -> dict:
    """Say, for each candidate vote, the number its own heading prints or why none is stored.

    The result holds `slug`; `votes`, one `{"id", "meeting_date", "clip",
    "outcome", "number", "old", "old_line", "would_link_item", "passage_head",
    "passage_tail"}` per candidate in id order; and `counts`. `number` is set
    only for the outcome `recovered`. `would_link_item` is the agenda item the
    matcher's number tier would link a recovered vote to, when the vote has no
    active link and the tier does not already find that item without the
    number. Nothing is written, to the database or to the cache.
    """
    cache_dir = Path(cache_dir)
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        candidates, left_out = _candidates(cur, city["id"], old)

    counts = {
        "candidates": len(candidates),
        "not_in_old_numbers_file": left_out,
        "meetings": len({vote["meeting_id"] for vote in candidates}),
        "recovered": 0,
        "recovered_same_as_old": 0,
        "recovered_differs_from_old": 0,
        "recovered_no_old": 0,
        "no_heading": 0,
        "not_found": 0,
        "not_served": 0,
        "no_minutes_link": 0,
        "not_fetched": 0,
        "would_link": 0,
    }
    votes: list[dict] = []
    stored: dict[int, dict] = {}
    minutes: dict[int, tuple[str, list]] = {}

    for vote in candidates:
        old_number = old["numbers"].get(vote["id"]) if old is not None else None
        entry = {
            "id": vote["id"],
            "meeting_date": vote["meeting_date"],
            "clip": vote["clip"],
            "outcome": None,
            "number": None,
            "old": old_number,
            "old_line": None,
            "would_link_item": None,
            "passage_head": None,
            "passage_tail": None,
        }
        votes.append(entry)
        stored[vote["id"]] = vote
        text_path, skip_path = _text_path(cache_dir, vote["clip"]), _skip_path(cache_dir, vote["clip"])
        if skip_path.exists():
            reason = skip_path.read_text().strip()
            entry["outcome"] = NO_MINUTES_LINK if reason == SKIP_NO_LINK else NOT_SERVED
            continue
        if not text_path.exists():
            entry["outcome"] = NOT_FETCHED
            continue
        if vote["meeting_id"] not in minutes:
            text = text_path.read_bytes().decode("utf-8")
            minutes[vote["meeting_id"]] = (text, parse_minutes(text).votes)
        text, parsed = minutes[vote["meeting_id"]]
        hit = _find_vote(parsed, vote)
        if hit is None:
            entry["outcome"] = NOT_FOUND
            continue
        # The passage a person reads: the minutes cut at the end of the hit's
        # excerpt, so that the vote's own tally is the last in the text.
        at = text.find(hit.raw_text)
        passage = own_passage(text[:at + len(hit.raw_text)])
        entry["passage_head"], entry["passage_tail"] = _passage_ends(passage)
        if hit.resolution_number is not None:
            entry["outcome"] = RECOVERED
            entry["number"] = hit.resolution_number
        else:
            entry["outcome"] = NO_HEADING
            entry["old_line"] = _old_line(passage, old_number)

    for entry in votes:
        counts[_COUNT_OF_OUTCOME[entry["outcome"]]] += 1
        if entry["outcome"] == RECOVERED:
            if entry["old"] is None:
                counts["recovered_no_old"] += 1
            elif entry["old"] == entry["number"]:
                counts["recovered_same_as_old"] += 1
            else:
                counts["recovered_differs_from_old"] += 1

    recovered = [entry for entry in votes if entry["outcome"] == RECOVERED]
    if recovered:
        with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT DISTINCT vote_id FROM vote_agenda_items WHERE vote_id = ANY(%s) AND is_active",
                ([entry["id"] for entry in recovered],),
            )
            linked = {row["vote_id"] for row in cur.fetchall()}
            unlinked = [entry for entry in recovered if entry["id"] not in linked]
            items_by_meeting: dict[int, list[dict]] = {}
            if unlinked:
                cur.execute(
                    """SELECT id, meeting_id, item_number, title, COALESCE(description, '') AS description
                         FROM agenda_items
                        WHERE meeting_id = ANY(%s)
                        ORDER BY id""",
                    (sorted({stored[entry["id"]]["meeting_id"] for entry in unlinked}),),
                )
                for item in cur.fetchall():
                    items_by_meeting.setdefault(item["meeting_id"], []).append(item)
        for entry in unlinked:
            vote = stored[entry["id"]]
            items = items_by_meeting.get(vote["meeting_id"], [])
            asked = {"id": vote["id"], "raw_text": vote["raw_text"]}
            with_number = _try_resolution_match({**asked, "resolution_number": entry["number"]}, items)
            if with_number is None:
                continue
            without = _try_resolution_match({**asked, "resolution_number": None}, items)
            if without is None or without[0] != with_number[0]:
                entry["would_link_item"] = with_number[0]
                counts["would_link"] += 1

    return {"slug": slug, "votes": votes, "counts": counts}


def apply_recovery(slug: str, plan: dict) -> int:
    """Write a plan's recovered numbers in one statement and return how many votes changed.

    A vote is written only while it still holds NULL, so a vote another hand
    numbered since is left alone and a second apply of the same plan changes
    nothing; and only when it is a first-writer minutes vote of the city the
    plan was made for. No vote link is written.
    """
    if plan.get("slug") != slug:
        raise ValueError(f"the plan was made for {plan.get('slug')!r}, not {slug!r}")
    recovered = [
        (vote["id"], vote["number"]) for vote in plan["votes"]
        if vote["outcome"] == RECOVERED and vote["number"]
    ]
    if not recovered:
        return 0
    with db() as conn, conn.cursor() as cur:
        values = ",".join(
            cur.mogrify("(%s::int, %s::text)", row).decode() for row in recovered
        )
        cur.execute(
            f"""UPDATE votes v
                   SET resolution_number = x.new
                  FROM (VALUES {values}) AS x(id, new)
                 WHERE v.id = x.id
                   AND v.resolution_number IS NULL
                   AND v.source = 'minutes_text'
                   AND v.minutes_reader IS NULL
                   AND v.meeting_id IN (
                         SELECT m.id FROM meetings m
                           JOIN municipalities mu ON mu.id = m.municipality_id
                          WHERE mu.slug = %s)""",
            (slug,),
        )
        return cur.rowcount
