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
whose own text holds exactly one tally and no heading line. The own text is
the stored text cut before the tally of the vote that follows, when the
stored text runs that far (`own_text` in
`docket.analysis.vote_resolution_extractor`, by the context stored with the
vote). A saved listing of the correction (`read_old_numbers`) narrows them to
the votes it set to NULL and supplies the number each held before.

`fetch_minutes` asks the city's adapter for the minutes of the candidates'
meetings, one request at a time and never less than `MIN_DELAY` seconds apart,
and keeps each answer in a cache directory, so a run stopped part way is
resumed by running it again. When no PDF with text comes back the meeting is
recorded as skipped and asked for again only on request; the adapter gives
the same answer for a city that serves none and for a request that failed, so
the record says no more than that, and such a vote's outcome is `minutes not
read`. `plan_recovery` reads that cache and the database
and writes nothing. `apply_recovery` writes the recovered numbers in one
statement, only where the vote still holds NULL. No vote link is written.

A stored vote is found in the minutes by its excerpt: the text is parsed as
ingest parses it and the stored `raw_text` is compared, runs of whitespace
collapsed, with the parsed vote at the position the vote's `external_id` names
and otherwise with every parsed vote, where exactly one must have it. A vote
not found stores nothing. Plan `birmingham-votes-carry-printed-numbers`, M1.

The number is read from the vote's own passage in the minutes, from the end of
the tally before to the vote's own tally, and stored only where that passage
holds exactly one distinct heading number (the same number on two heading
lines is one). A passage with more than one is the adoption of several
instruments, or a vote on one printed beside another, and the last heading is
not known to be the vote's: such a vote stores nothing (`more than one heading
in the passage`). A vote with one heading can still be held back by a written
ruling (`read_withheld`, a line `- vote <id> | withhold | <reason>`), for a
motion that is not on the instrument the heading prints; it is listed with
its heading and stores nothing. Same plan, M6.

The correction also left links from a vote to an agenda item that the
matcher's number tier would not make again with the number the vote now holds.
`list_links` gives, for each such link, what a person needs to rule on it: the
vote's passage, the item, how the link stands, and what the worker's next
daily matching would do with the vote were the link hidden. `read_rulings`
reads the written rulings, and `deactivate_links` hides the links ruled wrong
in one statement: a link is never deleted, and a manual link, a link made by
another method and another city's link are left alone. Same plan, M2.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import psycopg2.extras

from docket.adapters import get_adapter
from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_matcher import (
    _classify_vote,
    _try_resolution_match,
    first_tier_match,
    number_tier_paused,
    is_archived_meeting,
)
from docket.analysis.vote_resolution_extractor import (
    _HEADING_RE,
    heading_numbers,
    own_number,
    own_passage,
    own_text,
    tally_count,
)
from docket.db import db
from docket.models.protocol import RawMeeting

MIN_DELAY = 2.0

RECOVERED = "recovered"
SEVERAL_HEADINGS = "more than one heading in the passage"
WITHHELD = "withheld by a written ruling"
NO_HEADING = "no heading in the passage"
NOT_FOUND = "vote not found in the text"
NOT_READ = "minutes not read"
NO_MINUTES_LINK = "no minutes link"
NOT_FETCHED = "minutes not fetched"

# What a skip file holds, one line. The adapter returns None alike for a body
# that is not a PDF with text and for a request that failed, so the second
# says no more than that; a skip file with any other text reads as it does.
SKIP_NO_LINK = "no minutes link"
SKIP_NO_TEXT = "no PDF with text came back (the city served none, or the request failed)"

PASSAGE_END = 800
AFTER_HEADING_LENGTH = 300
MOTION_LENGTH = 400
OLD_LINE_LENGTH = 160
DESCRIPTION_LENGTH = 1000

# What `list_links` says of a vote the consent matcher would take up.
CONSENT_BLOCK = "consent block"
FROM_MINUTES = "minutes"
FROM_WINDOW = "stored window"

NO_SUCH_LINK = "no such link"
MANUAL = "manual, left alone"
OTHER_METHOD = "not a resolution_number link, left alone"
ALREADY_INACTIVE = "already inactive"
WOULD_DEACTIVATE = "would deactivate"

_VOTE_LINE_RE = re.compile(r"^vote (\d+)\s+(\S+) -> (\S+)$")
_LINK_LINE_RE = re.compile(r"^link not found again: vote (\d+) item (\d+)$")
_POSITION_RE = re.compile(r"-vote-(\d+)$")
_RULING_RE = re.compile(r"^- vote (\d+) item (\d+) \| (keep|deactivate) \| (\S.*)$")
_WITHHOLD_RE = re.compile(r"^- vote (\d+) \| withhold \| (\S.*)$")

_COUNT_OF_OUTCOME = {
    RECOVERED: "recovered",
    SEVERAL_HEADINGS: "several_headings",
    WITHHELD: "withheld",
    NO_HEADING: "no_heading",
    NOT_FOUND: "not_found",
    NOT_READ: "not_read",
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
        """SELECT v.id, v.external_id, v.raw_text, v.match_context, v.meeting_id,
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
        # The vote's own text: a stored text that runs on into the next vote's
        # tally is cut before it, so that tally does not pass for the vote's own.
        text = own_text(vote["raw_text"], vote["match_context"])
        if tally_count(text) != 1 or own_number(text) is not None:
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
    minutes link is never asked for. The reason of a skipped meeting is
    `SKIP_NO_LINK` or `SKIP_NO_TEXT`, whatever words an earlier skip file
    holds. The city's adapter makes the request and sleeps after it, never
    less than `MIN_DELAY` seconds. Nothing is written to the database.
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
    return fetch_meeting_texts(slug, city, meetings, cache_dir, delay=delay, retry_skipped=retry_skipped)


def fetch_meeting_texts(slug: str, city: dict, meetings: list[dict], cache_dir: Path, *,
                        delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]:
    """Keep in `cache_dir` the minutes text of each of `meetings`, asking the city only for those it lacks.

    `city` is the municipality's row (`adapter_class`, `adapter_config`) and
    `meetings` are rows with `external_id`, `title`, `meeting_date`,
    `meeting_type`, `agenda_url`, `minutes_url`, `video_url` and
    `source_url`, in the order they are asked for. The rows returned, the
    cache files and the pause between requests are those `fetch_minutes`
    describes; it and the re-read of stored votes
    (`docket.services.minutes_reread`) both call this. No database is
    opened here.
    """
    cache_dir = Path(cache_dir)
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
            recorded = skip_path.read_text().strip()
            row["reason"] = SKIP_NO_LINK if recorded == SKIP_NO_LINK else SKIP_NO_TEXT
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


def read_withheld(path: Path) -> dict[int, str]:
    """Read the written rulings that hold a vote's number back: vote id to reason.

    A ruling is a line `- vote <id> | withhold | <reason>`. Every line that
    begins `- vote ` must be one, and a vote is named once: anything else
    raises `ValueError` naming the line. Other lines are prose and are ignored.
    """
    withheld: dict[int, str] = {}
    seen: dict[int, int] = {}
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.startswith("- vote "):
            continue
        match = _WITHHOLD_RE.match(line)
        if match is None:
            raise ValueError(
                f"{path}: line {number} is not a ruling (`- vote <id> | withhold | <reason>`): " + line
            )
        vote_id = int(match.group(1))
        if vote_id in seen:
            raise ValueError(
                f"{path}: line {number} names vote {vote_id} again, named at line {seen[vote_id]}"
            )
        seen[vote_id] = number
        withheld[vote_id] = match.group(2).rstrip()
    return withheld


def _minutes_passage(text: str, parsed: list, hit) -> str:
    """A parsed vote's own passage in the minutes: from the end of the tally before to its own tally.

    The vote's excerpt is found in the text, at the occurrence that is the
    hit's own when other parsed votes share the excerpt (the k-th occurrence
    for the k-th of them in the parser's order), and the minutes are cut at
    the end of the hit's own text, so that a later tally inside the excerpt
    does not pass for the vote's own.
    """
    at = -1
    for twin in parsed:
        if twin.raw_text != hit.raw_text:
            continue
        at = text.find(hit.raw_text, at + 1)
        if twin is hit:
            break
    cut = at + len(own_text(hit.raw_text, hit.context))
    return own_passage(text[:cut])


def plan_recovery(slug: str, cache_dir: Path, old: dict | None = None,
                  withheld: dict[int, str] | None = None) -> dict:
    """Say, for each candidate vote, the number its own heading prints or why none is stored.

    The result holds `slug`; `votes`, one entry per candidate in id order;
    and `counts`. An entry has `id`, `meeting_date`, `clip`, `outcome`,
    `number`, `old`, `old_line`, `would_link_item`, `passage_head` and
    `passage_tail`, and, for a vote found in the minutes, what a person reads
    to judge its number: `headings`, the distinct heading numbers of its
    passage in order; `heading_line`, the last heading line, stripped;
    `after_heading`, the 300 characters after that line; `motion`, the last
    400 characters of the passage; `passage_length`; and `heading_to_tally`,
    the characters from the start of that line to the end of the passage
    (these six are None for a vote not found, and the three about the line
    are None for a passage with no heading). `number` is set only for the
    outcome `recovered`: a passage with exactly one distinct heading number,
    and a vote `withheld` does not name. A vote `withheld` names that would
    otherwise be recovered has the outcome `withheld by a written ruling`;
    `counts["withheld_not_recovered"]` is how many of its keys name no such
    vote. `would_link_item` is the agenda item the matcher's number tier
    would link a recovered vote to, when the vote has no active link and the
    tier does not already find that item without the number; it foretells
    the daily matching, so it is None, and `counts["would_link"]` does not
    count the vote, where that matching does not ask the number tier
    (`number_tier_paused` in docket.analysis.vote_matcher: a Birmingham
    meeting before 2024-01-01, decision `0178`). Nothing is
    written, to the database or to the cache.
    """
    withheld = withheld or {}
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
        "several_headings": 0,
        "withheld": 0,
        "withheld_not_recovered": 0,
        "no_heading": 0,
        "not_found": 0,
        "not_read": 0,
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
            "headings": None,
            "heading_line": None,
            "after_heading": None,
            "motion": None,
            "passage_length": None,
            "heading_to_tally": None,
        }
        votes.append(entry)
        stored[vote["id"]] = vote
        text_path, skip_path = _text_path(cache_dir, vote["clip"]), _skip_path(cache_dir, vote["clip"])
        if skip_path.exists():
            reason = skip_path.read_text().strip()
            entry["outcome"] = NO_MINUTES_LINK if reason == SKIP_NO_LINK else NOT_READ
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
        passage = _minutes_passage(text, parsed, hit)
        entry["passage_head"], entry["passage_tail"] = _passage_ends(passage)
        entry["motion"] = passage[-MOTION_LENGTH:]
        entry["passage_length"] = len(passage)
        lines = list(_HEADING_RE.finditer(passage))
        if lines:
            entry["heading_line"] = lines[-1].group(0).strip()
            entry["after_heading"] = passage[lines[-1].end():lines[-1].end() + AFTER_HEADING_LENGTH]
            entry["heading_to_tally"] = len(passage) - lines[-1].start()
        # One distinct heading number is the vote's; of several, none is known to be.
        numbers = heading_numbers(passage)
        entry["headings"] = numbers
        if not numbers:
            entry["outcome"] = NO_HEADING
            entry["old_line"] = _old_line(passage, old_number)
        elif len(numbers) > 1:
            entry["outcome"] = SEVERAL_HEADINGS
        elif vote["id"] in withheld:
            entry["outcome"] = WITHHELD
        else:
            entry["outcome"] = RECOVERED
            entry["number"] = numbers[0]

    counts["withheld_not_recovered"] = len(
        set(withheld) - {entry["id"] for entry in votes if entry["outcome"] == WITHHELD})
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
            # A forecast of the daily matching: where it does not ask the number tier, nothing is foretold.
            if number_tier_paused(slug, vote["meeting_date"]):
                continue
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


def _cached_minutes(cache_dir: Path, clip, read: dict) -> tuple[str, list] | None:
    """A meeting's cached minutes text and its parsed votes, or None when the cache holds no text for it.

    A skip file outranks a text left beside it, as in `plan_recovery`.
    """
    if clip not in read:
        text_path = _text_path(cache_dir, clip)
        if _skip_path(cache_dir, clip).exists() or not text_path.exists():
            read[clip] = None
        else:
            text = text_path.read_bytes().decode("utf-8")
            read[clip] = (text, parse_minutes(text).votes)
    return read[clip]


def _link_passage(cache_dir: Path, vote: dict, read: dict) -> tuple[str, str, str]:
    """The head and tail of the passage a person reads for a vote, and where it came from.

    From the cached minutes when the vote is found in them by its excerpt;
    otherwise the vote's own passage in its stored text, or the last 1,600
    characters of the stored text when that passage is empty.
    """
    minutes = _cached_minutes(cache_dir, vote["clip"], read)
    if minutes is not None:
        text, parsed = minutes
        hit = _find_vote(parsed, vote)
        if hit is not None:
            return (*_passage_ends(_minutes_passage(text, parsed, hit)), FROM_MINUTES)
    passage = own_passage(vote["raw_text"])
    if not passage.strip():
        passage = (vote["raw_text"] or "")[-2 * PASSAGE_END:]
    return (*_passage_ends(passage), FROM_WINDOW)


def _next_match(vote: dict, items: list[dict], surnames: set[str], item_id: int,
                other_items: list[int], *, archived: bool, meeting_date: date | None,
                city_slug: str | None):
    """What the worker's next daily matching would do with a vote were its link to `item_id` hidden.

    What `first_tier_match` in `docket.analysis.vote_matcher` answers, the
    one owner of the matcher's tiers and their order: over the rows of the
    meeting that are not headings and, when `archived` (the vote's meeting
    is a clip, `is_archived_meeting` of its `external_id`), without the
    item-number tier; and, when `meeting_date` (the day the vote's meeting
    was held) is before `TEXT_TIERS_FROM` of that module, without the
    shared-facts and title's-words tiers; and, when `number_tier_paused` of
    that module names the meeting by `city_slug` (the slug of its city) and
    `meeting_date`, without the resolution-number tier (decision `0178`: a
    Birmingham meeting before 2024-01-01). Asked on the vote as it is stored, with the number the vote will
    hold once the recovery is applied (the caller sets `resolution_number`
    to it: the recovery is applied before a link is hidden, and the number
    tier is the matcher's first). That matcher takes up only a
    vote with no active link, so a vote with another active link gets None;
    a vote the consent matcher would take up gets `CONSENT_BLOCK`, which is
    not predicted further. Otherwise None, or the item the first tier to
    answer names, with its method and whether it is the link's own item (a
    link chosen again stays hidden: the matcher never sets `is_active`, and
    writes nothing to a pair whose link is hidden).
    """
    if other_items:
        return None
    asked = {key: vote[key] for key in ("id", "resolution_number", "match_context", "raw_text")}
    if _classify_vote(asked) != "substantive":
        return CONSENT_BLOCK
    result = first_tier_match(asked, items, council_surnames=surnames, archived=archived,
                              meeting_date=meeting_date, city_slug=city_slug)
    if not result:
        return None
    chosen = next(item for item in items if item["id"] == result[0])
    return {
        "item_id": chosen["id"],
        "item_number": chosen["item_number"],
        "title": chosen["title"],
        "method": result[2],
        "same_item": chosen["id"] == item_id,
    }


def list_links(slug: str, pairs: list[tuple[int, int]], cache_dir: Path, old: dict,
               withheld: dict[int, str] | None = None) -> list[dict]:
    """Say, for each `(vote_id, item_id)` pair in the order given, what a ruling on the link needs.

    One record per pair: `vote_id`, `item_id`; `vote_found` (false for a vote
    that does not exist or is not the city's, which is not read: every field
    below is then None, false or empty); `meeting_date`, `clip`; `link`, None
    when no row joins the pair, else its `is_active`, `match_method`,
    `is_manual` and `association_type`; `old`, the number the saved listing
    says the vote held, and `old_in_file`, whether the listing names the vote;
    `now`, the number the vote holds; `recovered`, the number `plan_recovery`
    would store for it (none for a vote `withheld` names, which is passed to
    it); `found_again`, whether the number tier, given the
    recovered number or with none the number held, names this item (asked
    of the tier itself in a meeting of any year and any city: it is a
    question about a link that stands, not a forecast, and the pause of
    the tier for Birmingham before 2024 does not reach it);
    `next_match` (see `_next_match`), asked with that same number, the one
    the vote will hold once the recovery is applied; `passage_head`, `passage_tail` and
    `passage_source`, `minutes` or `stored window`; `item`, the item's
    `item_number`, `title` and the first 1,000 characters of its description
    when it is an item of the vote's meeting; `other_items`, the items of the
    vote's other active links; and `other_votes`, the other minutes votes
    with an active link to this item. Nothing is written.
    """
    cache_dir = Path(cache_dir)
    recovered = {
        vote["id"]: vote["number"]
        for vote in plan_recovery(slug, cache_dir, old, withheld)["votes"]
        if vote["outcome"] == RECOVERED
    }
    votes: dict[int, dict] = {}
    items_by_meeting: dict[int, list[dict]] = {}
    links: dict[tuple[int, int], dict] = {}
    active_items: dict[int, list[int]] = {}
    votes_of_item: dict[int, list[int]] = {}
    surnames: dict[int, set[str]] = {}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        if pairs:
            cur.execute(
                """SELECT v.id, v.external_id, v.resolution_number, v.match_context, v.raw_text,
                          v.meeting_id, m.meeting_date, m.external_id AS clip
                     FROM votes v
                     JOIN meetings m ON m.id = v.meeting_id
                    WHERE v.id = ANY(%s) AND m.municipality_id = %s""",
                (sorted({vote_id for vote_id, _ in pairs}), city["id"]),
            )
            votes = {row["id"]: row for row in cur.fetchall()}
        if votes:
            meeting_ids = sorted({vote["meeting_id"] for vote in votes.values()})
            cur.execute(
                """SELECT id, meeting_id, item_number, title, COALESCE(description, '') AS description
                     FROM agenda_items
                    WHERE meeting_id = ANY(%s)
                    ORDER BY id""",
                (meeting_ids,),
            )
            for item in cur.fetchall():
                items_by_meeting.setdefault(item["meeting_id"], []).append(item)
            cur.execute(
                """SELECT vote_id, agenda_item_id, is_active, match_method, is_manual, association_type
                     FROM vote_agenda_items
                    WHERE vote_id = ANY(%s)
                    ORDER BY agenda_item_id""",
                (sorted(votes),),
            )
            for link in cur.fetchall():
                links[(link["vote_id"], link["agenda_item_id"])] = link
                if link["is_active"]:
                    active_items.setdefault(link["vote_id"], []).append(link["agenda_item_id"])
            cur.execute(
                """SELECT vai.agenda_item_id, vai.vote_id
                     FROM vote_agenda_items vai
                     JOIN votes v ON v.id = vai.vote_id
                    WHERE vai.agenda_item_id = ANY(%s)
                      AND vai.is_active
                      AND v.source = 'minutes_text'
                    ORDER BY vai.vote_id""",
                (sorted({item_id for _, item_id in pairs}),),
            )
            for row in cur.fetchall():
                votes_of_item.setdefault(row["agenda_item_id"], []).append(row["vote_id"])
            # The council's surnames on the day of each meeting, by the statement
            # `_match_substantive` reads them with.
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

    read: dict = {}
    records: list[dict] = []
    for vote_id, item_id in pairs:
        old_numbers = old["all_numbers"].get(vote_id)
        record = {
            "vote_id": vote_id,
            "item_id": item_id,
            "vote_found": False,
            "meeting_date": None,
            "clip": None,
            "link": None,
            "old": old_numbers[0] if old_numbers else None,
            "old_in_file": old_numbers is not None,
            "now": None,
            "recovered": None,
            "found_again": False,
            "next_match": None,
            "passage_head": None,
            "passage_tail": None,
            "passage_source": None,
            "item": None,
            "other_items": [],
            "other_votes": [],
        }
        records.append(record)
        vote = votes.get(vote_id)
        if vote is None:
            continue
        items = items_by_meeting.get(vote["meeting_id"], [])
        record["vote_found"] = True
        record["meeting_date"] = vote["meeting_date"]
        record["clip"] = vote["clip"]
        link = links.get((vote_id, item_id))
        if link is not None:
            record["link"] = {
                key: link[key] for key in ("is_active", "match_method", "is_manual", "association_type")
            }
        record["now"] = vote["resolution_number"]
        record["recovered"] = recovered.get(vote_id)
        again = _try_resolution_match(
            {"id": vote_id, "raw_text": vote["raw_text"],
             "resolution_number": record["recovered"] or vote["resolution_number"]},
            items,
        )
        record["found_again"] = again is not None and again[0] == item_id
        record["other_items"] = [other for other in active_items.get(vote_id, []) if other != item_id]
        record["other_votes"] = [other for other in votes_of_item.get(item_id, []) if other != vote_id]
        # With the number the vote will hold once the recovery is applied,
        # which is what `found_again` is asked with; a withheld vote has no
        # recovered number and keeps what it holds.
        record["next_match"] = _next_match(
            {**vote, "resolution_number": record["recovered"] or vote["resolution_number"]},
            items, surnames.get(vote["meeting_id"], set()), item_id, record["other_items"],
            archived=is_archived_meeting(vote["clip"]), meeting_date=vote["meeting_date"],
            city_slug=slug)
        record["passage_head"], record["passage_tail"], record["passage_source"] = _link_passage(
            cache_dir, vote, read)
        for item in items:
            if item["id"] == item_id:
                record["item"] = {
                    "item_number": item["item_number"],
                    "title": item["title"],
                    "description": item["description"][:DESCRIPTION_LENGTH],
                }
    return records


def read_rulings(path: Path) -> list[dict]:
    """Read the written rulings: one `{"vote_id", "item_id", "ruling", "reason"}` per list line.

    A ruling is a line `- vote <id> item <id> | keep | <reason>` or
    `- vote <id> item <id> | deactivate | <reason>`. Every line that begins
    `- vote ` must be one, and a link is ruled on once: anything else raises
    `ValueError` naming the line. Other lines are prose and are ignored.
    """
    rulings: list[dict] = []
    seen: dict[tuple[int, int], int] = {}
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.startswith("- vote "):
            continue
        match = _RULING_RE.match(line)
        if match is None:
            raise ValueError(
                f"{path}: line {number} is not a ruling "
                "(`- vote <id> item <id> | keep | <reason>` or `... | deactivate | <reason>`): " + line
            )
        pair = (int(match.group(1)), int(match.group(2)))
        if pair in seen:
            raise ValueError(
                f"{path}: line {number} rules again on vote {pair[0]} item {pair[1]}, "
                f"ruled on at line {seen[pair]}"
            )
        seen[pair] = number
        rulings.append({"vote_id": pair[0], "item_id": pair[1], "ruling": match.group(3),
                        "reason": match.group(4).rstrip()})
    return rulings


def deactivate_links(slug: str, pairs: list[tuple[int, int]], *, apply: bool = False) -> dict:
    """Say how each `(vote_id, item_id)` link stands and, with `apply`, hide those that may be hidden.

    `states` holds one `{"vote_id", "item_id", "state"}` per pair in the order
    given, the state as it was before any write: `no such link`; `not a
    first-writer minutes vote of <slug>, left alone`; `already inactive`;
    `manual, left alone`; `not a resolution_number link, left alone`; or
    `would deactivate`. With `apply` one statement sets `is_active` false and
    `deactivated_reason` `number_ruling` on the links still active, not
    manual, made by the number method and belonging to a first-writer minutes
    vote of the city, and `deactivated` is its row count; the statement
    carries those conditions itself. No row is deleted and no other column
    but `updated_at` is written. With no pair
    no statement is run.
    """
    not_the_citys = f"not a first-writer minutes vote of {slug}, left alone"
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        _city(cur, slug)
        if not pairs:
            return {"states": [], "deactivated": 0}
        values = ",".join(cur.mogrify("(%s::int, %s::int)", pair).decode() for pair in pairs)
        cur.execute(
            f"""SELECT vai.vote_id, vai.agenda_item_id, vai.is_active, vai.is_manual, vai.match_method,
                       (v.source = 'minutes_text' AND v.minutes_reader IS NULL AND mu.slug = %s) AS the_citys
                  FROM (VALUES {values}) AS x(vote_id, item_id)
                  JOIN vote_agenda_items vai ON vai.vote_id = x.vote_id AND vai.agenda_item_id = x.item_id
                  JOIN votes v ON v.id = vai.vote_id
                  JOIN meetings m ON m.id = v.meeting_id
                  JOIN municipalities mu ON mu.id = m.municipality_id""",
            (slug,),
        )
        found = {(row["vote_id"], row["agenda_item_id"]): row for row in cur.fetchall()}
        states: list[dict] = []
        for vote_id, item_id in pairs:
            link = found.get((vote_id, item_id))
            if link is None:
                state = NO_SUCH_LINK
            elif not link["the_citys"]:
                state = not_the_citys
            elif not link["is_active"]:
                state = ALREADY_INACTIVE
            elif link["is_manual"]:
                state = MANUAL
            elif link["match_method"] != "resolution_number":
                state = OTHER_METHOD
            else:
                state = WOULD_DEACTIVATE
            states.append({"vote_id": vote_id, "item_id": item_id, "state": state})
        if not apply:
            return {"states": states, "deactivated": 0}
        cur.execute(
            f"""UPDATE vote_agenda_items vai
                   SET is_active = FALSE, deactivated_reason = 'number_ruling', updated_at = NOW()
                  FROM (VALUES {values}) AS x(vote_id, item_id)
                 WHERE vai.vote_id = x.vote_id
                   AND vai.agenda_item_id = x.item_id
                   AND vai.is_active
                   AND vai.is_manual = FALSE
                   AND vai.match_method = 'resolution_number'
                   AND vai.vote_id IN (
                         SELECT v.id FROM votes v
                           JOIN meetings m ON m.id = v.meeting_id
                           JOIN municipalities mu ON mu.id = m.municipality_id
                          WHERE mu.slug = %s
                            AND v.source = 'minutes_text'
                            AND v.minutes_reader IS NULL)""",
            (slug,),
        )
        return {"states": states, "deactivated": cur.rowcount}
