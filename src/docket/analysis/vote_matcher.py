"""Match votes to agenda items using timestamps and text heuristics.

Timestamp matching (video OCR votes):
    Ported from al-municipal-meetings vote_matcher.py (by Brennan Holzer).
    A video vote belongs to the item whose cue point (agenda_items
    .video_timestamp_seconds) is the latest at or before the vote's second,
    except that a vote within NEAR_CUE_S seconds of that cue is the close
    of the previous item's roll call, read as the clerk advanced the player,
    and goes to the latest item with a strictly earlier cue second (one
    step; items sharing a cue second are skipped together; ties at a second
    are ordered by item id). A vote before the first cue is skipped.
    Confidence is scored from the gap to the item the vote is attached to.

Text matching (minutes text votes):
    Heuristic matching in tiers: resolution numbers, item number patterns
    in context, shared facts, and keyword overlap. `first_tier_match` owns
    the order of the tiers, and every caller that predicts the matcher
    asks it.

A heading is never a candidate (plan `birmingham-vote-links-stop-the-damage`,
M2). A heading is a row with no leading marker and no description
(`is_heading` in docket.analysis.agenda_match owns the rule; `ROLL CALL` is
the type case). The text tiers, the consent paths and the resolver of the
enumerated consent list see only `candidate_items` of the meeting's rows.
The timestamp rule is computed over every cued row, headings included, and
writes nothing when the row it names is a heading: taking headings out of
the cue points would hand a vote read under a heading to the item before it.

Three more rules (the same plan, M3). The item-number tier is not asked for
an archived meeting (`is_archived_meeting`: an `external_id` of digits only,
a Granicus clip), where a player row's `item_number` is its place in the
video player's list and not the number the agenda prints. A pair whose link
exists and is hidden (`is_active` false) is skipped: `_upsert_link` writes
nothing and returns False, no caller counts it, and the vote is not handed
to a lower tier or a second-best item. A vote ruled to have no agenda item
(`votes.no_item_reason` set) is passed over by every path.

A hidden link says why (the same plan, M4). The one statement here that
hides a link, the re-parse's of a link pulled from the consent agenda, writes
`deactivated_reason` `consent_pulled`; no statement here sets `is_active`
true, and every UPDATE of the re-parse reaches active links only.

The two text tiers are off for a meeting before 2024 (the same plan, M9;
decision `0167`). For a meeting held before `TEXT_TIERS_FROM` the owner of
the tier order asks neither the shared-facts tier nor the title's-words
tier: the resolution-number tier, and the item-number tier where it was
asked before, are all a substantive minutes vote of such a meeting is
matched by. A meeting of that day or later, and a meeting with no stored
date, is matched as before. The consent paths and the timestamp rule do not
read the date.

The resolution-number tier is paused for Birmingham before 2024 (plan
`birmingham-item-text-2008-2023`, M1; decision `0178`). For a meeting of a
city in `NUMBER_TIER_PAUSED_CITIES` held before `NUMBER_TIER_PAUSED_BEFORE`
the owner of the tier order does not ask the resolution-number tier either.
Every Birmingham meeting with minutes is a clip, where the item-number tier
is not asked, so no text tier is asked of such a meeting and the daily run
files none of its substantive minutes votes. A meeting of that day or
later, a meeting with no stored date, and a meeting of any other city is
asked the tier as before. `number_tier_paused` is the one statement of the
condition. The consent paths and the timestamp rule read neither the date
nor the city, and are not paused.
"""

from __future__ import annotations

import logging
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections.abc import Mapping, Sequence
from datetime import date

import psycopg2.extras

from docket.analysis.agenda_match import is_heading
from docket.analysis.minutes_parser import CONSENT_BLOCK_PHRASES
from docket.analysis.vote_resolution_extractor import cited_numbers
from docket.db import db, db_cursor

logger = logging.getLogger(__name__)


NAMED_CALLOUT_FLOOR = 2
NAMED_CALLOUT_CAP = 3
NAMED_CALLOUT_RATIO = 0.6


def _named_callout_threshold(n_significant_words: int) -> int | None:
    """Required word-overlap count for the consent named-callout heuristic.

    Returns None if the title is too short (1 significant word) — skip keyword pass.
    Otherwise: max(NAMED_CALLOUT_FLOOR, min(NAMED_CALLOUT_CAP, ceil(0.6 * N))).
    """
    if n_significant_words < 2:
        return None
    return max(
        NAMED_CALLOUT_FLOOR,
        min(NAMED_CALLOUT_CAP, math.ceil(NAMED_CALLOUT_RATIO * n_significant_words)),
    )


def _extract_snippet(haystack: str, needle: str, window: int = 100) -> str | None:
    """Return ~200 chars of haystack centered on the first occurrence of needle (case-insensitive)."""
    if not needle:
        return None
    idx = haystack.lower().find(needle.lower())
    if idx == -1:
        return None
    start = max(0, idx - window)
    end = min(len(haystack), idx + len(needle) + window)
    return haystack[start:end]


def _classify_vote(vote_row) -> str:
    """Return 'substantive' or 'consent_block' for a vote.

    Reads raw_text first (preferred), falls back to match_context for
    legacy votes ingested before the parser was widened. Accepts dict-like
    or psycopg2 RealDictRow.
    """
    haystack = (vote_row.get("raw_text") or "") + " " + (vote_row.get("match_context") or "")
    haystack = haystack.lower()
    if any(phrase in haystack for phrase in CONSENT_BLOCK_PHRASES):
        return "consent_block"
    return "substantive"


def candidate_items(items: Sequence[Mapping]) -> list:
    """The rows a vote may be linked to: every row that is not a heading, in
    the order given. Each row carries `title` and `description`."""
    return [item for item in items if not is_heading(item)]


_ARCHIVED_ID_RE = re.compile(r"[0-9]+")


def is_archived_meeting(external_id: str | None) -> bool:
    """True for a meeting whose `external_id` is a non-empty string of the
    digits 0 to 9 and nothing else: a Granicus clip. The SQL form of the same
    rule is `external_id ~ '^[0-9]+$'`."""
    return bool(external_id) and _ARCHIVED_ID_RE.fullmatch(external_id) is not None


TEXT_TIERS_FROM = date(2024, 1, 1)
"""The first meeting day whose votes the shared-facts tier and the
title's-words tier are asked about (decision `0167`). The operator's, of
2026-12-28: before it the stored titles are cut short and the two tiers'
links read wrong too often to show; the rematch of every vote, a later
step of the vote-linking effort, is what lifts or replaces the cut. It is a
date and not a test of the items' text, so that restoring the old text does
not by itself turn the two tiers back on."""


NUMBER_TIER_PAUSED_BEFORE = date(2024, 1, 1)
"""The first meeting day whose votes the resolution-number tier is asked
about, for a city in `NUMBER_TIER_PAUSED_CITIES` (decision `0178`). The
agenda PDF's full text, written onto the stored items of 2008 to 2023 by
`scripts/match_agenda_text.py`, brings into those items the resolution
numbers they cite, and this tier links a vote by a number its passage cites:
the method decision `0175` keeps from writing a link without a ruling. So
the tier is paused before the text arrives. It is a date and not a test of
the items' text, as `TEXT_TIERS_FROM` is. The lift: the pause ends, and the
two constants and `number_tier_paused` go, when the rematch of every vote
(step 4 of the vote-linking effort) has run for those years; `D291` in
`docs/DEBT.md` holds the trigger."""

NUMBER_TIER_PAUSED_CITIES = frozenset({"birmingham"})
"""The slugs of the cities the pause of the resolution-number tier is for:
the one city whose old items are given the agenda's text. See
`NUMBER_TIER_PAUSED_BEFORE`."""


def number_tier_paused(city_slug: str | None, meeting_date: date | None) -> bool:
    """Whether the resolution-number tier is not asked about a vote of a
    meeting of the city `city_slug` held on `meeting_date`: the city is in
    `NUMBER_TIER_PAUSED_CITIES` and the day is known and before
    `NUMBER_TIER_PAUSED_BEFORE`. A meeting with no date (None) is not known
    to be before it and is not paused, nor is a meeting whose city is not
    given (None). `first_tier_match` asks it, and so does the one forecast
    that calls the tier directly (`would_link` of `plan_recovery` in
    docket.services.vote_number_recovery)."""
    return (
        city_slug in NUMBER_TIER_PAUSED_CITIES
        and meeting_date is not None
        and meeting_date < NUMBER_TIER_PAUSED_BEFORE
    )


def first_tier_match(
    vote, items, *, council_surnames: set[str], archived: bool, meeting_date: date | None,
    city_slug: str | None,
) -> tuple[int, float, str] | None:
    """The first answering tier's (item id, confidence, method) over
    `candidate_items(items)`, or None: the resolution number, then the item
    number, then the shared facts, then the title's words. The item-number
    tier is not asked when `archived`. The shared-facts and title's-words
    tiers are not asked when `meeting_date`, the day the vote's meeting was
    held, is before `TEXT_TIERS_FROM`; a meeting with no date (None) is not
    known to be before it and is asked every tier. The resolution-number
    tier is not asked when `number_tier_paused(city_slug, meeting_date)`:
    `city_slug` is the slug of the meeting's city, a keyword with no default
    as the date is, and None is a city the pause does not name.

    The one owner of the tier order. `_match_substantive` writes what it
    answers, and the listings that say what the matcher would do
    (`_next_match` in docket.services.vote_number_recovery and in
    docket.services.heading_links) ask it too."""
    items = candidate_items(items)
    answer = (
        (None if number_tier_paused(city_slug, meeting_date) else _try_resolution_match(vote, items))
        or (None if archived else _try_item_number_match(vote, items))
    )
    if answer or (meeting_date is not None and meeting_date < TEXT_TIERS_FROM):
        return answer
    return (
        _try_structured_fact_match(vote, items, council_surnames=council_surnames)
        or _try_keyword_match(vote, items)
    )


NEAR_CUE_S: float = 15.0
"""A video vote at most this many seconds after the latest cue point at or
before it is treated as the close of the previous item's roll call, not
the first act of the cued one; the value is the operator's, from the
transcript sample recorded in plans/.../video-votes-land-on-the-item-voted.md."""


def item_index_for_vote(item_timestamps: Sequence[float], vote_timestamp: float) -> int | None:
    """Index into item_timestamps (sorted ascending, ties by item id) of the
    item a video vote at vote_timestamp belongs to, or None.

    The latest cue at or before the vote; when the vote is within NEAR_CUE_S
    of it and an item with a strictly earlier cue second exists, the latest
    such item instead. None when no cue is at or before the vote."""
    idx = bisect_right(item_timestamps, vote_timestamp) - 1
    if idx < 0:
        return None
    if vote_timestamp - item_timestamps[idx] <= NEAR_CUE_S:
        earlier = bisect_left(item_timestamps, item_timestamps[idx]) - 1
        if earlier >= 0:
            return earlier
    return idx


def compute_confidence(gap_seconds: float, *, needs_review: bool = False) -> float:
    """Confidence score from the gap between a vote's second and the cue point
    of the item it is attached to (the item item_index_for_vote picks):
    1.0 under 120 seconds, 0.8 under 600, 0.5 under 1800, 0.3 beyond,
    halved when the vote needs review.

    Ported from al-municipal-meetings/src/muni/analysis/vote_matcher.py.
    """
    if gap_seconds < 0:
        base = 0.0
    elif gap_seconds < 120:
        base = 1.0
    elif gap_seconds < 600:
        base = 0.8
    elif gap_seconds < 1800:
        base = 0.5
    else:
        base = 0.3
    return base * 0.5 if needs_review else base


def _upsert_link(
    cur,
    *,
    vote_id: int,
    agenda_item_id: int,
    association_type: str,
    match_method: str | None,
    match_confidence: float,
    excerpt_context: str | None,
    provisional: bool,
) -> bool:
    """Insert or update a vote_agenda_items row. True when a row was written;
    False, with nothing written, for a manual or a hidden pair.

    Respects the is_manual shield: app-level pre-check + DB-level WHERE
    on the UPDATE branch. Manual edits never get overwritten. A pair whose
    link exists and is not active was hidden by another writer, and is left
    as that writer left it: not a column is rewritten, and the caller, told
    False, does not count it.
    """
    cur.execute(
        "SELECT is_manual, is_active FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
        (vote_id, agenda_item_id),
    )
    existing = cur.fetchone()
    if existing and (existing["is_manual"] or not existing["is_active"]):
        return False  # human-locked or hidden, leave alone

    cur.execute(
        """INSERT INTO vote_agenda_items
            (vote_id, agenda_item_id, association_type, match_method,
             match_confidence, excerpt_context, provisional)
           VALUES (%s, %s, %s, %s, %s, %s, %s)
           ON CONFLICT (vote_id, agenda_item_id) DO UPDATE
             SET association_type = EXCLUDED.association_type,
                 match_method = EXCLUDED.match_method,
                 match_confidence = EXCLUDED.match_confidence,
                 excerpt_context = EXCLUDED.excerpt_context,
                 updated_at = NOW()
             WHERE vote_agenda_items.is_manual = FALSE""",
        (
            vote_id, agenda_item_id, association_type, match_method,
            match_confidence, excerpt_context, provisional,
        ),
    )
    return True


def match_votes_by_timestamp(meeting_id: int) -> int:
    """Attach each video OCR vote of the meeting that has no active link to
    the item item_index_for_vote picks: the item whose cue point is the
    latest at or before the vote's second, or, when the vote is within
    NEAR_CUE_S seconds of that cue and an item with a strictly earlier cue
    second exists, the latest such item (one step back; items sharing a cue
    second are skipped together; items at one second are ordered by id). A
    vote before the first cue is skipped. Confidence comes from the gap to
    the attached item.

    Every cued row is a cue point, headings included. When the row picked is
    a heading nothing is written for the vote and one INFO line says so.
    A vote with a `no_item_reason` is not read.

    Inserts to vote_agenda_items via _upsert_link.
    Returns the number of links written: a pair whose link is manual or
    hidden is not written and not counted.
    """
    matched = 0
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """SELECT id, video_timestamp_seconds, title,
                          COALESCE(description, '') AS description
                   FROM agenda_items
                   WHERE meeting_id = %s AND video_timestamp_seconds IS NOT NULL
                   ORDER BY video_timestamp_seconds, id""",
                (meeting_id,),
            )
            items = cur.fetchall()
            if not items:
                return 0
            item_timestamps = [r["video_timestamp_seconds"] for r in items]
            item_ids = [r["id"] for r in items]

            cur.execute(
                """SELECT v.id, v.video_timestamp, v.needs_review
                   FROM votes v
                   LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id AND vai.is_active
                   WHERE v.meeting_id = %s AND v.source = 'video_ocr'
                     AND v.video_timestamp IS NOT NULL
                     AND v.no_item_reason IS NULL
                     AND vai.id IS NULL""",
                (meeting_id,),
            )
            votes = cur.fetchall()
            for vote in votes:
                vt = vote["video_timestamp"]
                idx = item_index_for_vote(item_timestamps, vt)
                if idx is None:
                    continue
                if is_heading(items[idx]):
                    logger.info(
                        "vote %s: the cue at or before it is a heading (item %s); no link written",
                        vote["id"], item_ids[idx],
                    )
                    continue
                gap = vt - item_timestamps[idx]
                conf = compute_confidence(gap, needs_review=vote["needs_review"])
                if conf <= 0:
                    continue
                if _upsert_link(
                    cur,
                    vote_id=vote["id"],
                    agenda_item_id=item_ids[idx],
                    association_type="explicit",
                    match_method="timestamp",
                    match_confidence=conf,
                    excerpt_context=None,
                    provisional=False,
                ):
                    matched += 1
        conn.commit()
    return matched


def _match_substantive(meeting_id: int) -> int:
    """Match substantive (1:1) minutes votes by the first tier of
    `first_tier_match` to answer, against the rows of the meeting that are
    not headings and, for an archived meeting, without the item-number tier;
    for a meeting held before `TEXT_TIERS_FROM`, without the shared-facts
    and title's-words tiers; for a meeting `number_tier_paused` names by
    its city's slug and its date, without the resolution-number tier.
    A vote with a `no_item_reason` is not read. Returns the number of links
    written: a pair whose link is manual or hidden is not written, not
    counted, and not handed to a lower tier."""
    matched = 0
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT id, item_number, title, COALESCE(description, '') AS description "
                "FROM agenda_items WHERE meeting_id = %s",
                (meeting_id,),
            )
            items = cur.fetchall()
            if not items:
                return 0

            # The meeting has a row: its items, read above, reference it.
            cur.execute(
                "SELECT m.external_id, m.meeting_date, mu.slug AS city_slug "
                "FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE m.id = %s",
                (meeting_id,),
            )
            meeting = cur.fetchone()
            archived = is_archived_meeting(meeting["external_id"])

            cur.execute(
                """SELECT v.id, v.resolution_number, v.match_context, v.raw_text
                   FROM votes v
                   LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id AND vai.is_active
                   WHERE v.meeting_id = %s AND v.source = 'minutes_text'
                     AND v.minutes_reader IS NULL
                     AND v.no_item_reason IS NULL
                     AND vai.id IS NULL""",
                (meeting_id,),
            )
            votes = cur.fetchall()

            # Build council_surnames for the structured-fact tier.
            # council_members.name is a full name; take the last word as the surname.
            cur.execute(
                """SELECT cm.name FROM council_members cm
                   JOIN meetings m ON m.municipality_id = cm.municipality_id
                   WHERE m.id = %s
                     AND cm.active = TRUE
                     AND (cm.term_start IS NULL OR cm.term_start <= m.meeting_date)
                     AND (cm.term_end IS NULL OR cm.term_end >= m.meeting_date)""",
                (meeting_id,),
            )
            council_surnames = {
                r["name"].split()[-1] for r in cur.fetchall() if r["name"] and r["name"].split()
            }

            for vote in votes:
                if _classify_vote(vote) != "substantive":
                    continue
                result = first_tier_match(
                    vote, items, council_surnames=council_surnames, archived=archived,
                    meeting_date=meeting["meeting_date"], city_slug=meeting["city_slug"],
                )
                if result:
                    item_id, conf, method = result
                    if _upsert_link(
                        cur,
                        vote_id=vote["id"],
                        agenda_item_id=item_id,
                        association_type="explicit",
                        match_method=method,
                        match_confidence=conf,
                        excerpt_context=(vote.get("match_context") or "")[:300] or None,
                        provisional=False,
                    ):
                        matched += 1
        conn.commit()
    return matched


def _match_consent_block(meeting_id: int) -> int:
    """Match consent-block (1:N) votes by named callout + default fill.

    For each consent-block vote in the meeting, link to all is_consent=TRUE
    agenda items: items named in the vote's raw_text get consent_named/1.0;
    remaining is_consent items get consent_implicit/0.8. All start provisional.
    A heading flagged is_consent is not such an item; a meeting whose only
    consent rows are headings gets no link. A vote with a `no_item_reason`
    is not read. Returns the number of links written: a pair whose link is
    manual or hidden is not written and not counted.
    """
    matched = 0
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT id, item_number, title, COALESCE(description, '') AS description "
                "FROM agenda_items WHERE meeting_id = %s AND is_consent = TRUE",
                (meeting_id,),
            )
            consent_items = candidate_items(cur.fetchall())
            if not consent_items:
                return 0

            cur.execute(
                """SELECT v.id, v.raw_text, v.match_context, v.resolution_number
                   FROM votes v
                   LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id AND vai.is_active
                   WHERE v.meeting_id = %s AND v.source = 'minutes_text'
                     AND v.minutes_reader IS NULL
                     AND v.no_item_reason IS NULL
                     AND vai.id IS NULL""",
                (meeting_id,),
            )
            votes = cur.fetchall()

            for vote in votes:
                if _classify_vote(vote) != "consent_block":
                    continue
                vote_text = ((vote.get("raw_text") or "") + " " + (vote.get("match_context") or "")).lower()
                if not vote_text.strip():
                    continue

                # Hoisted: vote_text is constant per vote, so its significant words
                # are computed once instead of once per consent agenda item.
                text_words = _significant_words(vote_text)

                # Named callout pass
                named_ids: set[int] = set()
                for item in consent_items:
                    title = item["title"] or ""
                    item_num = item["item_number"] or ""

                    if item_num:
                        item_num_pattern = rf"\b(?:item|ITEM)\s+(?:no\.?\s*)?{re.escape(item_num)}\b"
                        if re.search(item_num_pattern, vote_text, re.IGNORECASE):
                            named_ids.add(item["id"])
                            if _upsert_link(
                                cur, vote_id=vote["id"], agenda_item_id=item["id"],
                                association_type="consent_named",
                                match_method="consent_block_named",
                                match_confidence=1.0,
                                excerpt_context=_extract_snippet(vote.get("raw_text") or "", item_num),
                                provisional=True,
                            ):
                                matched += 1
                            continue

                    title_words = _significant_words(title)
                    threshold = _named_callout_threshold(len(title_words))
                    if threshold is None:
                        continue
                    overlap_words = title_words & text_words
                    if len(overlap_words) >= threshold:
                        named_ids.add(item["id"])
                        # Deterministic snippet anchor: alphabetically first overlapping word
                        # so excerpt_context is stable across runs (sets are unordered).
                        snippet_word = min(overlap_words) if overlap_words else None
                        if _upsert_link(
                            cur, vote_id=vote["id"], agenda_item_id=item["id"],
                            association_type="consent_named",
                            match_method="consent_block_named",
                            match_confidence=1.0,
                            excerpt_context=_extract_snippet(vote.get("raw_text") or "", snippet_word or ""),
                            provisional=True,
                        ):
                            matched += 1

                # Default fill pass
                for item in consent_items:
                    if item["id"] in named_ids:
                        continue
                    if _upsert_link(
                        cur, vote_id=vote["id"], agenda_item_id=item["id"],
                        association_type="consent_implicit",
                        match_method="consent_block_default",
                        match_confidence=0.8,
                        excerpt_context=None,
                        provisional=True,
                    ):
                        matched += 1
        conn.commit()
    return matched


def _try_resolution_match(vote, items) -> tuple[int, float, str] | None:
    """Match by a resolution/ordinance number in an agenda item's title or description.

    An agenda item never prints the number the clerk gives a resolution after
    the meeting; it prints the number of the resolution it amends. So the tier
    tries the vote's own number and then each number the vote's own passage
    cites, newest first, and returns at the first number that exactly one item
    of the meeting holds. A number two or more items hold is passed over.
    """
    numbers = []
    if vote["resolution_number"]:
        numbers.append(vote["resolution_number"])
    for cited in cited_numbers(vote.get("raw_text")):
        if cited not in numbers:
            numbers.append(cited)
    for number in numbers:
        pattern = re.compile(rf"\b{re.escape(number)}\b")
        holders = [
            item for item in items
            if pattern.search((item["title"] or "") + " " + (item.get("description") or ""))
        ]
        if len(holders) == 1:
            return (holders[0]["id"], 0.9, "resolution_number")
        if len(holders) > 1:
            logger.info(
                "vote %s: number %s is held by %d items of the meeting; passed over",
                vote.get("id"), number, len(holders),
            )
    return None


def _try_item_number_match(vote, items) -> tuple[int, float, str] | None:
    """Match by item number patterns found in vote raw_text."""
    text = vote.get("raw_text") or vote.get("match_context") or ""
    if not text:
        return None

    m = re.search(r'(?:Item|ITEM)\s+(?:No\.?\s*)?(\d+)', text)
    if not m:
        m = re.search(r'#(\d+)', text)
    if not m:
        return None

    target_num = m.group(1)
    for item in items:
        if item["item_number"] == target_num:
            return (item["id"], 0.7, "item_number")

    return None


def _try_structured_fact_match(
    vote, items, *, council_surnames: set[str]
) -> tuple[int, float, str] | None:
    """Match by proper-noun + optional dollar overlap.

    High-precision tier requiring at least one proper-noun anchor.
    Returns (item_id, confidence, method) or None.
    """
    from docket.analysis.structured_facts import (
        extract_dollar_amounts,
        extract_proper_nouns,
    )

    text = vote.get("raw_text") or vote.get("match_context") or ""
    if not text:
        return None

    vote_proper_nouns = extract_proper_nouns(text, council_surnames=council_surnames)
    if not vote_proper_nouns:
        return None
    vote_dollars = extract_dollar_amounts(text)

    best_item_id = None
    best_proper_noun_count = 0
    best_has_dollar = False

    for item in items:
        haystack = (item["title"] or "") + " " + (item.get("description") or "")
        item_proper_nouns = extract_proper_nouns(haystack, council_surnames=council_surnames)
        item_dollars = extract_dollar_amounts(haystack)

        proper_noun_overlap = vote_proper_nouns & item_proper_nouns
        if not proper_noun_overlap:
            continue

        has_dollar = bool(vote_dollars & item_dollars)

        # Prefer more proper-noun overlap; tie-breaker is dollar match.
        if (
            len(proper_noun_overlap) > best_proper_noun_count
            or (len(proper_noun_overlap) == best_proper_noun_count and has_dollar and not best_has_dollar)
        ):
            best_item_id = item["id"]
            best_proper_noun_count = len(proper_noun_overlap)
            best_has_dollar = has_dollar
        elif len(proper_noun_overlap) == best_proper_noun_count and has_dollar == best_has_dollar:
            # Genuine tie — defer.
            return None

    if best_item_id is None:
        return None

    conf = 0.9 if best_has_dollar else 0.8
    return (best_item_id, conf, "structured_fact")


def _try_keyword_match(vote, items) -> tuple[int, float, str] | None:
    """Match by keyword overlap (title-recall), rank-aware.

    Commits only when:
      - best score >= 0.25 (lowered floor; rank gate provides safety), AND
      - best >= 1.5 * second_best  OR  best - second_best >= 0.15

    Single-candidate meetings fall back to the v1 absolute threshold (>= 0.3).
    Overlap is title-recall: len(text_words & title_words) / len(title_words).
    """
    text = vote.get("raw_text") or vote.get("match_context") or ""
    if not text:
        return None

    text_words = _significant_words(text)
    if len(text_words) < 3:
        return None

    scored: list[tuple[float, int]] = []
    for item in items:
        title = item["title"] or ""
        title_words = _significant_words(title)
        if not title_words:
            continue
        overlap = len(text_words & title_words) / len(title_words)
        scored.append((overlap, item["id"]))

    if not scored:
        return None

    scored.sort(reverse=True)

    best_score, best_id = scored[0]

    # Single-candidate fallback: use absolute threshold.
    if len(scored) == 1:
        if best_score >= 0.3:
            return (best_id, round(min(0.5 + best_score * 0.3, 0.75), 2), "text_similarity")
        return None

    second_score = scored[1][0]

    if best_score < 0.25:
        return None

    margin_ratio_ok = best_score >= second_score * 1.5
    margin_abs_ok = (best_score - second_score) >= 0.15
    if not (margin_ratio_ok or margin_abs_ok):
        logger.debug(
            "keyword tier deferred: best=%.3f second=%.3f no margin", best_score, second_score
        )
        return None

    margin = best_score - second_score
    conf = round(min(0.5 + best_score * 0.3 + margin * 0.5, 0.75), 2)
    return (best_id, conf, "text_similarity")


_STOP_WORDS = frozenset(
    "a an the of to in for on and or by at is was be are with that this from"
    " it its no not but as has had have been do does did will shall may can"
    " upon said being hereby"
    # v2: procedural noise from the wider raw_text window
    " councilmember councilmembers motion seconded ordinance resolution mayor"
    " ayes nays council presiding officer chairperson whereupon thereupon"
    " adopted approved granted item agenda".split()
)


def _significant_words(text: str) -> set[str]:
    """Extract significant lowercase words from text (4+ chars, not stop words)."""
    words = set(re.findall(r'[a-z]{4,}', text.lower()))
    return words - _STOP_WORDS


_ENUM_RESOLUTION_RE = re.compile(
    r"(?:RESOLUTION|ORDINANCE)\s+(?:NO\.\s*)?(?P<num>\d[\d-]*)\s+(?P<desc>[^\n\r]{0,200})",
    re.IGNORECASE,
)


def _parse_enumerated_consent_list(minutes_text: str) -> list[tuple[str, str]]:
    """Extract (resolution_number, description) tuples from the consent enumeration.

    Looks for "RESOLUTION 1854-25 A Resolution authorizing..." lines that typically
    appear in Birmingham minutes before the consent-vote roll call.
    """
    return [(m.group("num"), m.group("desc").strip()) for m in _ENUM_RESOLUTION_RE.finditer(minutes_text)]


def _resolve_enumerated_to_agenda_items(
    cur, meeting_id: int, enumerated: list[tuple[str, str]]
) -> set[int]:
    """For each enumerated entry, return matching agenda_item ids (is_consent=TRUE).

    Match by resolution number occurrence in the title/description first;
    otherwise by significant-word overlap with the description (>=3 words).
    A heading flagged is_consent is resolved to by neither.
    """
    cur.execute(
        "SELECT id, item_number, title, COALESCE(description, '') AS description "
        "FROM agenda_items WHERE meeting_id = %s AND is_consent = TRUE",
        (meeting_id,),
    )
    items = candidate_items(cur.fetchall())
    resolved: set[int] = set()
    for res_num, desc in enumerated:
        # Resolution-number match
        for item in items:
            haystack = (item["title"] or "") + " " + item["description"]
            if re.search(rf"\b{re.escape(res_num)}\b", haystack):
                resolved.add(item["id"])
                break
        else:
            # Keyword fallback
            desc_words = _significant_words(desc)
            if len(desc_words) < 3:
                continue
            best_id, best_overlap = None, 0
            for item in items:
                title_words = _significant_words(item["title"] or "")
                overlap = len(desc_words & title_words)
                if overlap >= 3 and overlap > best_overlap:
                    best_overlap = overlap
                    best_id = item["id"]
            if best_id is not None:
                resolved.add(best_id)
    return resolved


def _fetch_vote_for_classify(cur, vote_id: int) -> dict:
    cur.execute("SELECT raw_text, match_context FROM votes WHERE id = %s", (vote_id,))
    return cur.fetchone() or {}


def strict_reparse_meeting(meeting_id: int, *, minutes_text: str | None = None) -> dict:
    """Promote provisional consent links to official; deactivate pulled-from-consent links.

    A consent link is deactivated only when its item is absent from the minutes'
    enumerated list AND the minutes record its own explicit vote in the meeting.

    minutes_text: pass-through for tests. In production, callers fetch the PDF and pass the text.
    Respects is_manual=TRUE on every UPDATE, and every UPDATE reaches active
    links only: a hidden link is not promoted, not made official and not
    counted. The link it hides is given `deactivated_reason` `consent_pulled`.
    The link it adds for an enumerated item is added only to a vote with no
    `no_item_reason`.
    """
    if minutes_text is None:
        from docket.analysis.minutes_parser import (
            download_minutes_pdf, extract_text_from_pdf,
        )
        with db_cursor() as cur:
            cur.execute("SELECT minutes_url FROM meetings WHERE id = %s", (meeting_id,))
            row = cur.fetchone()
        if not row or not row["minutes_url"]:
            logger.warning("strict_reparse: no minutes_url for meeting %s", meeting_id)
            return {"promoted": 0, "deactivated": 0}
        pdf = download_minutes_pdf(row["minutes_url"])
        time.sleep(1.0)  # polite delay — adoption sweeps re-parse many meetings in a row
        if not pdf:
            return {"promoted": 0, "deactivated": 0}
        minutes_text = extract_text_from_pdf(pdf)

    enumerated = _parse_enumerated_consent_list(minutes_text)

    promoted = 0
    deactivated = 0
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            # May be empty (no enumerated list, or nothing in it resolved — resolution
            # numbers absent from agenda titles, too little keyword overlap). That is
            # safe: with nothing resolved, no link gets the enumerated-match upgrade,
            # and deactivation below still requires a separate recorded vote.
            target_item_ids = _resolve_enumerated_to_agenda_items(cur, meeting_id, enumerated)
            if not target_item_ids:
                logger.info(
                    "strict_reparse: %d enumerated entries, none resolved to agenda items "
                    "for meeting %s — promoting links without enumerated confirmation",
                    len(enumerated), meeting_id,
                )

            # Promote: items in enumerated set that are linked -> flip provisional
            cur.execute(
                """UPDATE vote_agenda_items
                   SET provisional = FALSE,
                       match_confidence = 1.0,
                       match_method = 'consent_enumerated',
                       association_type = 'consent_named',
                       updated_at = NOW()
                   FROM votes v
                   WHERE v.id = vote_agenda_items.vote_id
                     AND v.meeting_id = %s
                     AND vote_agenda_items.is_manual = FALSE
                     AND vote_agenda_items.is_active = TRUE
                     AND vote_agenda_items.agenda_item_id = ANY(%s)
                     AND vote_agenda_items.association_type IN ('consent_named', 'consent_implicit')""",
                (meeting_id, list(target_item_ids)),
            )
            promoted = cur.rowcount

            # Deactivate: linked items NOT in the enumerated set that the minutes also
            # record a separate vote on (pulled from consent). The resolver misses many
            # items that did pass in the block — agenda titles rarely share words with
            # the resolution text — so an unmatched item alone is not evidence of a
            # pull. Video-OCR links don't count: OCR ties the consent roll call itself
            # to whichever consent item precedes it on screen.
            cur.execute(
                """UPDATE vote_agenda_items
                   SET is_active = FALSE, deactivated_reason = 'consent_pulled', updated_at = NOW()
                   FROM votes v
                   WHERE v.id = vote_agenda_items.vote_id
                     AND v.meeting_id = %s
                     AND vote_agenda_items.is_manual = FALSE
                     AND vote_agenda_items.is_active = TRUE
                     AND vote_agenda_items.association_type IN ('consent_named', 'consent_implicit')
                     AND NOT (vote_agenda_items.agenda_item_id = ANY(%s))
                     AND EXISTS (
                       SELECT 1 FROM vote_agenda_items sep
                       JOIN votes sv ON sv.id = sep.vote_id
                       WHERE sep.agenda_item_id = vote_agenda_items.agenda_item_id
                         AND sep.vote_id <> vote_agenda_items.vote_id
                         AND sv.meeting_id = v.meeting_id
                         AND sv.source = 'minutes_text'
                         AND sep.association_type = 'explicit'
                         AND sep.is_active = TRUE
                     )""",
                (meeting_id, list(target_item_ids)),
            )
            deactivated = cur.rowcount

            # Remaining unmatched consent links: the minutes are adopted, so they are
            # no longer provisional, but they keep their original method/confidence.
            cur.execute(
                """UPDATE vote_agenda_items
                   SET provisional = FALSE, updated_at = NOW()
                   FROM votes v
                   WHERE v.id = vote_agenda_items.vote_id
                     AND v.meeting_id = %s
                     AND vote_agenda_items.is_manual = FALSE
                     AND vote_agenda_items.is_active = TRUE
                     AND vote_agenda_items.provisional = TRUE
                     AND vote_agenda_items.association_type IN ('consent_named', 'consent_implicit')
                     AND NOT (vote_agenda_items.agenda_item_id = ANY(%s))""",
                (meeting_id, list(target_item_ids)),
            )
            promoted += cur.rowcount

            # Insert any enumerated items that weren't previously linked
            for item_id in target_item_ids:
                cur.execute(
                    """SELECT v.id AS vote_id FROM votes v
                       LEFT JOIN vote_agenda_items vai
                         ON vai.vote_id = v.id AND vai.agenda_item_id = %s
                       WHERE v.meeting_id = %s AND v.source = 'minutes_text'
                         AND v.no_item_reason IS NULL
                         AND vai.id IS NULL""",
                    (item_id, meeting_id),
                )
                for r in cur.fetchall():
                    if _classify_vote(_fetch_vote_for_classify(cur, r["vote_id"])) == "consent_block":
                        _upsert_link(
                            cur, vote_id=r["vote_id"], agenda_item_id=item_id,
                            association_type="consent_named",
                            match_method="consent_enumerated",
                            match_confidence=1.0,
                            excerpt_context=None,
                            provisional=False,
                        )

            # Substantive safety pass — defensive no-op for healthy data.
            # Substantive matches are inserted with provisional=FALSE in the first place,
            # so this UPDATE typically affects 0 rows. It exists as a guardrail in case
            # a future code path ever inserts an explicit link as provisional; this
            # ensures the meeting reaches a consistent post-adoption state.
            cur.execute(
                """UPDATE vote_agenda_items
                   SET provisional = FALSE, updated_at = NOW()
                   FROM votes v
                   WHERE v.id = vote_agenda_items.vote_id
                     AND v.meeting_id = %s
                     AND vote_agenda_items.is_manual = FALSE
                     AND vote_agenda_items.is_active = TRUE
                     AND vote_agenda_items.association_type = 'explicit'
                     AND vote_agenda_items.provisional = TRUE""",
                (meeting_id,),
            )
        conn.commit()

    return {"promoted": promoted, "deactivated": deactivated}


def has_provisional_links(meeting_id: int) -> bool:
    """True if the meeting has any active, non-manual link still marked provisional."""
    with db_cursor() as cur:
        cur.execute(
            """SELECT EXISTS (
                 SELECT 1 FROM vote_agenda_items vai
                 JOIN votes v ON v.id = vai.vote_id
                 WHERE v.meeting_id = %s AND vai.provisional = TRUE
                   AND vai.is_active = TRUE AND vai.is_manual = FALSE
               ) AS pending""",
            (meeting_id,),
        )
        return cur.fetchone()["pending"]


def match_votes_for_meeting(meeting_id: int) -> dict:
    """Run all matching strategies for a meeting."""
    ts_matched = match_votes_by_timestamp(meeting_id)
    sub_matched = _match_substantive(meeting_id)
    consent_matched = _match_consent_block(meeting_id)

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE processing_status SET votes_matched = TRUE WHERE meeting_id = %s",
                (meeting_id,),
            )
            cur.execute(
                "SELECT minutes_adopted_at FROM meetings WHERE id = %s",
                (meeting_id,),
            )
            row = cur.fetchone()
        conn.commit()

    reparse_result = {"promoted": 0, "deactivated": 0}
    if row and row[0] is not None and has_provisional_links(meeting_id):
        # Adoption already recorded — promote provisional links immediately.
        # Skipped when nothing is provisional: the cron revisits every meeting
        # with an unlinked vote daily, and a re-parse re-downloads the minutes PDF.
        try:
            reparse_result = strict_reparse_meeting(meeting_id)
        except Exception as e:
            logger.warning("strict_reparse failed for meeting %s: %s", meeting_id, e)

    return {
        "timestamp_matched": ts_matched,
        "substantive_matched": sub_matched,
        "consent_matched": consent_matched,
        "promoted": reparse_result["promoted"],
        "deactivated": reparse_result["deactivated"],
    }


def match_all_unmatched() -> dict:
    """Run matching on all meetings that have unmatched votes: a vote with no
    active link, no minutes reader and no `no_item_reason`."""
    with db_cursor() as cur:
        cur.execute(
            """SELECT DISTINCT v.meeting_id
               FROM votes v
               LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id AND vai.is_active
               WHERE vai.id IS NULL
                 AND v.minutes_reader IS NULL
                 AND v.no_item_reason IS NULL
               ORDER BY v.meeting_id"""
        )
        meeting_ids = [r["meeting_id"] for r in cur.fetchall()]

    total_ts = 0
    total_sub = 0
    total_consent = 0
    for mid in meeting_ids:
        result = match_votes_for_meeting(mid)
        total_ts += result["timestamp_matched"]
        total_sub += result["substantive_matched"]
        total_consent += result["consent_matched"]

    logger.info(
        "Matched %d by timestamp, %d substantive, %d consent across %d meetings",
        total_ts, total_sub, total_consent, len(meeting_ids),
    )
    return {
        "meetings": len(meeting_ids),
        "timestamp_matched": total_ts,
        "substantive_matched": total_sub,
        "consent_matched": total_consent,
    }
