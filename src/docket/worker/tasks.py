"""Task functions for the cron worker.

Each public task entry point is wrapped via _safe_run, which handles
Healthchecks pings and exception swallowing. The internal _do_* helpers
contain the actual work and are unit-tested directly.

Tasks intentionally call existing services and keep no business logic
of their own. The worker is a scheduler; ingest, AI, and matching
modules do the work.
"""

from __future__ import annotations

import logging
import os
import traceback
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

import psycopg2 as psycopg

from docket import config
from docket.adapters.youtube import QuotaExceeded, YouTubeClient
from docket.ai.worker import BudgetExceededError, run_once
from docket.analysis.vote_matcher import match_all_unmatched
from docket.db import db, db_cursor
from docket.services import (
    briefing,
    city_calendar,
    committee_documents,
    non_meetings,
    youtube_meetings,
)
from docket.services.ingest import active_slugs, ingest_municipality
from docket.services.maintenance import repair_empty_agendas
from docket.services.member_votes import resolve_unresolved_member_votes
from docket.services.video_ocr import _claim_next_ocr_meeting, _ocr_one_meeting
from docket.worker import health

log = logging.getLogger(__name__)


def _safe_run(task_name: str, fn: Callable[[], object]) -> None:
    """Run a task with Healthchecks pings, catching exceptions.

    `fn` may return anything (or None); the return value is ignored at the
    scheduler boundary. Widening the signature to `Callable[[], object]`
    lets tasks return useful data for tests/logs while still being
    schedulable through this wrapper.

    Does not re-raise. APScheduler's built-in error logging is noisy and
    duplicative — we own error reporting through Healthchecks instead.
    """
    health.ping(task_name, "start")
    try:
        fn()
        health.ping(task_name, "success")
    except Exception:
        tb = traceback.format_exc()
        log.exception("task=%s failed", task_name)
        health.ping(task_name, "fail", body=tb)


# --- internal task implementations -------------------------------------------


def _city_was_ingested(result) -> bool:
    """False when an ingest returned with no meeting and an error.

    ``ingest_municipality`` returns, and does not raise, for a city whose
    site cannot be read. A visit that found no meeting and reported no
    error is a city with nothing posted, and counts as ingested.
    """
    return result.meetings_found > 0 or not result.errors


def _close_ingest(task_name: str, visited: list[str], missed: list[str]) -> None:
    """Fail an ingest task that ingested no city; warn when it missed some.

    Raising makes ``_safe_run`` ping failure. A partial failure pings
    success, because every city shares the task's one check, and the
    warning line names the cities missed (decision ``0173``).
    """
    if len(missed) == len(visited):
        raise RuntimeError(
            f"{task_name}: no city was ingested "
            f"({len(missed)} of {len(visited)} not ingested: {', '.join(missed)})"
        )
    if missed:
        log.warning(
            "%s: %d of %d cities not ingested: %s",
            task_name, len(missed), len(visited), ", ".join(missed),
        )


def _do_ingest_all() -> None:
    """Loop over every active municipality and run the ingest pipeline.

    A failure for one city is logged but does not block the others. Raises
    ``RuntimeError`` when no city was ingested, none being active included.
    """
    slugs = active_slugs()
    if not slugs:
        raise RuntimeError("ingest_all: no city was ingested (no active municipality)")

    missed: list[str] = []
    for slug in slugs:
        try:
            result = ingest_municipality(slug)
        except Exception:
            log.exception("ingest failed for %s", slug)
            missed.append(slug)
            continue
        if not _city_was_ingested(result):
            log.error("ingest read nothing for %s: %s", slug, "; ".join(result.errors))
            missed.append(slug)
    _close_ingest("ingest_all", slugs, missed)


def _do_ingest_afternoon() -> None:
    """Ingest the cities ``AFTERNOON_INGEST_SLUGS`` names a second time in the day.

    A recording a city posts during the day then has its meeting row, and
    the row its recording's address, before the Legion's scheduled
    transcriber run (``transcriber/README.md``, "The scheduled run"), so
    the transcript is public that evening and not the next day. The cities
    come from the setting ``AFTERNOON_INGEST_SLUGS`` in ``docket.config``
    (Birmingham by default; an empty value turns this task off), and a
    named city that is not active is passed over. Every other city keeps
    its one visit a day, from ``ingest_all``.

    A failure for one city is logged but does not block the others. Raises
    ``RuntimeError`` when no configured city was ingested: each one raised,
    read nothing, or is not active.
    Plan `recordings-seen-the-day-posted`, M1.
    """
    slugs = config.AFTERNOON_INGEST_SLUGS
    if not slugs:
        log.info("ingest_afternoon: no cities configured (AFTERNOON_INGEST_SLUGS is empty)")
        return

    active = set(active_slugs())
    missed: list[str] = []
    for slug in slugs:
        if slug not in active:
            log.warning("ingest_afternoon: %s is not an active municipality; skipped", slug)
            missed.append(slug)
            continue
        try:
            result = ingest_municipality(slug)
        except Exception:
            log.exception("ingest failed for %s", slug)
            missed.append(slug)
            continue
        log.info(
            "ingest_afternoon %s: found=%d inserted=%d updated=%d items=%d votes=%d errors=%d",
            slug,
            result.meetings_found,
            result.meetings_inserted,
            result.meetings_updated,
            result.agenda_items_inserted,
            result.votes_inserted,
            len(result.errors),
        )
        if not _city_was_ingested(result):
            log.error("ingest read nothing for %s: %s", slug, "; ".join(result.errors))
            missed.append(slug)
    _close_ingest("ingest_afternoon", list(slugs), missed)


def _do_ai_items() -> None:
    try:
        run_once(stage="items", limit=200, notes="cron_items")
    except BudgetExceededError as e:
        # Hitting the daily cap is expected behavior, not a failure.
        log.info("ai_items skipped: %s", e)


def _do_ai_meetings() -> None:
    try:
        run_once(stage="meetings", limit=50, notes="cron_meetings")
    except BudgetExceededError as e:
        log.info("ai_meetings skipped: %s", e)


def _do_recast_post_meeting_ai() -> dict[str, int]:
    """Re-queue forward-voice AI text for meetings that have happened.

    Items are rewritten in "the council will consider" voice while a
    meeting is upcoming. Once the meeting date is in the past (Chicago
    calendar day) and the meeting left evidence it convened (video or
    minutes), the items go back to ``pending`` so ``ai_items`` rewrites
    them in completed voice, and the meeting's summary version/phase are
    dropped so ``ai_meetings`` rebuilds the summary from the new item
    text once they settle. A summary that is itself still in upcoming
    voice is cleared outright; a completed-voice one stays on the page
    until the replacement lands. Past meetings with no evidence are
    assumed cancelled and left alone.

    Spec: docs/superpowers/specs/2026-05-18-upcoming-meeting-forward-voice-design.md
    """
    with db_cursor() as cur:
        cur.execute("""
            UPDATE agenda_items
               SET processing_status  = 'pending'::processing_status_enum,
                   ai_rewrite_version = NULL,
                   ai_rewrite_voice   = NULL
             WHERE id IN (
                 SELECT ai.id
                   FROM agenda_items ai
                   JOIN meetings m ON m.id = ai.meeting_id
                  WHERE ai.ai_rewrite_voice = 'upcoming'
                    -- Phase C records the voice on cross_stage_conflict
                    -- rows too; those stay in the admin review queue.
                    AND ai.processing_status = 'completed'::processing_status_enum
                    AND m.is_hidden = FALSE
                    AND m.meeting_date < (NOW() AT TIME ZONE 'America/Chicago')::date
                    AND (m.video_url IS NOT NULL OR m.minutes_url IS NOT NULL)
             )
            RETURNING meeting_id
        """)
        meeting_ids = sorted({row["meeting_id"] for row in cur.fetchall()})
        items_reset = cur.rowcount

        cur.execute("""
            UPDATE meetings
               SET ai_prompt_version       = NULL,
                   ai_metadata             = COALESCE(ai_metadata, '{}'::jsonb) - 'phase' - 'confidence',
                   executive_summary       = CASE WHEN executive_summary_voice = 'upcoming'
                                                  THEN NULL ELSE executive_summary END,
                   executive_summary_voice = CASE WHEN executive_summary_voice = 'upcoming'
                                                  THEN NULL ELSE executive_summary_voice END
             WHERE (id = ANY(%s) OR executive_summary_voice = 'upcoming')
               AND is_hidden = FALSE
               AND meeting_date < (NOW() AT TIME ZONE 'America/Chicago')::date
               AND (video_url IS NOT NULL OR minutes_url IS NOT NULL)
        """, (meeting_ids,))
        meetings_reset = cur.rowcount
    log.info("recast_post_meeting_ai items=%d meetings=%d", items_reset, meetings_reset)
    return {"items": items_reset, "meetings": meetings_reset}


def _do_vote_matching() -> None:
    result = match_all_unmatched()
    log.info(
        "vote_matching meetings=%d ts=%d sub=%d consent=%d",
        result.get("meetings", 0),
        result.get("timestamp_matched", 0),
        result.get("substantive_matched", 0),
        result.get("consent_matched", 0),
    )


def _do_resolve_member_votes() -> None:
    """Sweep every member_votes row with a NULL council_member_id.

    The rule is RosterIndex.resolve in services/member_votes.py; the sweep
    never deletes a row, and logs each unresolved name by count.
    """
    r = resolve_unresolved_member_votes()
    log.info(
        "resolve_member_votes resolved=%d unresolved=%d distinct_names=%d",
        r.resolved, r.unresolved, len(r.unresolved_names),
    )


def _do_repair_empty_agendas() -> None:
    repair_empty_agendas()


def _do_process_badges() -> None:
    """Recompute deterministic process badges for items generated in last 36h.

    Runs after the AI pipeline (which sets processing_status='completed' and
    ai_generated_at together). The window is on ai_generated_at because
    agenda_items has no updated_at; calibration.py windows the same way.
    Uses pg_try_advisory_lock so a manual --run-once can't collide with the
    nightly schedule. Manual badges (source='manual') are preserved
    (decision #57). Spec §4.5.
    """
    from docket.ai.badges_process import PROCESS_BADGE_QUERIES

    LOCK_KEY = "docket.process_badges"
    with db_cursor() as cur:
        cur.execute("SELECT pg_try_advisory_lock(hashtext(%s)) AS got_lock", [LOCK_KEY])
        got_lock = cur.fetchone()["got_lock"]
        if not got_lock:
            log.warning("process_badges already running, skipping")
            return

        try:
            cur.execute("""
                CREATE TEMP TABLE recent_items ON COMMIT DROP AS
                SELECT id FROM agenda_items
                 WHERE ai_generated_at > NOW() - INTERVAL '36 hours'
                   AND processing_status = 'completed';
            """)

            cur.execute("""
                DELETE FROM agenda_item_badges
                 WHERE kind = 'process'
                   AND source != 'manual'
                   AND agenda_item_id IN (SELECT id FROM recent_items);
            """)

            for query in PROCESS_BADGE_QUERIES:
                cur.execute(query)
        finally:
            cur.execute("SELECT pg_advisory_unlock(hashtext(%s))", [LOCK_KEY])


# --- public, _safe_run-wrapped entry points ----------------------------------


def task_ingest_all() -> None:
    _safe_run("ingest_all", _do_ingest_all)


def task_ingest_afternoon() -> None:
    _safe_run("ingest_afternoon", _do_ingest_afternoon)


def task_ai_items() -> None:
    _safe_run("ai_items", _do_ai_items)


def task_ai_meetings() -> None:
    _safe_run("ai_meetings", _do_ai_meetings)


def task_vote_matching() -> None:
    _safe_run("vote_matching", _do_vote_matching)


def task_resolve_member_votes() -> None:
    _safe_run("resolve_member_votes", _do_resolve_member_votes)


def task_repair_empty_agendas() -> None:
    _safe_run("repair_empty_agendas", _do_repair_empty_agendas)


def task_process_badges() -> None:
    _safe_run("process_badges", _do_process_badges)


def _do_calibration_report() -> None:
    """Daily calibration: 4 queries summarizing AI scoring drift + cache cleanup.

    Logs a single structured line with counters; admins can re-query
    individual sections from the cache_cleanup-aware admin dashboard later.
    Spec §3.5 + decision #91.
    """
    from docket.ai.cache import cache_cleanup
    from docket.ai.calibration import run_calibration_queries

    with db_cursor() as cur:
        counts = run_calibration_queries(cur)

    n_cache_deleted = cache_cleanup(max_age_days=90)

    log.info(
        "calibration_report: divergence=%d underscoring=%d overscoring=%d "
        "drift_alerts=%d cache_cleanup=%d",
        counts["divergence_count"],
        counts["underscoring_categories"],
        counts["overscoring_categories"],
        counts["drift_alerts"],
        n_cache_deleted,
    )


def task_calibration_report() -> None:
    _safe_run("calibration_report", _do_calibration_report)


def _do_process_batches() -> None:
    """Poll all in-flight Anthropic batches and ingest any newly-ended ones.

    Phase 3 backfill submits items to the Batches API
    (``docket.ai.cli --wave N --stage S``); Anthropic processes them
    async with a 24h SLA. This task drains the queue: it polls every
    `submitted`/`in_progress` row in `ai_batches`, marks `ended`
    ones, then downloads + ingests results into `agenda_items` via
    ``docket.ai.batch_ingest.poll_and_ingest``. Idempotent and safe
    to run as often as desired.
    """
    from docket.ai.batch_ingest import poll_and_ingest

    summary = poll_and_ingest()
    log.info(
        "process_batches polled=%d ingested=%d items_succeeded=%d items_errored=%d",
        summary.batches_polled,
        summary.batches_ingested,
        summary.items_succeeded,
        summary.items_errored,
    )


def task_process_batches() -> None:
    _safe_run("process_batches", _do_process_batches)


def _do_refresh_backfill_ratio_mv() -> None:
    """Refresh ``mv_city_backfill_ratio`` (migration 025).

    The MV caches the v3-completed fraction per city — read by the
    category-landing volume-timeline partial (PR D) to pick the
    backfill-banner copy variant. ~50ms on prod; the UNIQUE INDEX on
    ``city_id`` lets us use CONCURRENTLY so readers don't block.

    Failure mode is local (stale ratio for one day) and self-recovers
    the next run; no Healthchecks ping.
    """
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY mv_city_backfill_ratio")
        conn.commit()


def task_refresh_backfill_ratio_mv() -> None:
    _safe_run("refresh_backfill_ratio_mv", _do_refresh_backfill_ratio_mv)


PRUNE_ANALYTICS_RETENTION = "24 months"
PRUNE_ANALYTICS_BATCH_SIZE = 10_000

# Umami v3 dropped database-level FK constraints (verified absent in
# tests/fixtures/umami_schema_v3.sql — no ON DELETE CASCADE, no FOREIGN KEY).
# Deleting from website_event alone would orphan event_data + session rows
# forever. We prune all three tables explicitly, ordered children → parent.
# All three tables carry their own `created_at`; sessions in Umami's model
# are per-day (hashed session_id rotates daily), so a session is fully
# bounded by the same time window as its events.
_PRUNE_TABLES = ("event_data", "session", "website_event")


def _do_prune_analytics() -> dict[str, object]:
    """Delete Umami events + event_data + session rows older than 24 months.

    Connects to the umami database via $ANALYTICS_DATABASE_URL (a separate
    DSN from the editorial $DATABASE_URL — different role, different db).
    `docket.db.db()` is hardcoded to $DATABASE_URL, so we open a psycopg2
    connection directly here instead of going through the project's
    connection helper.

    Deletes in batches of PRUNE_ANALYTICS_BATCH_SIZE to keep each transaction
    short and bounded WAL growth — protects the shared Railway Postgres from
    the high-volume scenarios that have crashed it before (see Wave 0 incident).

    Idempotent; returns `{"deleted": <total>, "by_table": {table: count}}`.
    """
    dsn = os.environ["ANALYTICS_DATABASE_URL"]
    totals: dict[str, int] = {t: 0 for t in _PRUNE_TABLES}
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        for table in _PRUNE_TABLES:
            while True:
                # ctid-based batched delete: standard PostgreSQL idiom for
                # bounded delete-by-condition without partitioning. Each
                # statement is one transaction; commit between batches to
                # release WAL.
                cur.execute(
                    f"DELETE FROM {table} "
                    f"WHERE ctid IN ("
                    f"  SELECT ctid FROM {table} "
                    f"  WHERE created_at < NOW() - INTERVAL '{PRUNE_ANALYTICS_RETENTION}' "
                    f"  LIMIT %s"
                    f")",
                    (PRUNE_ANALYTICS_BATCH_SIZE,),
                )
                deleted = cur.rowcount
                conn.commit()
                totals[table] += deleted
                if deleted < PRUNE_ANALYTICS_BATCH_SIZE:
                    break
            log.info("prune_analytics table=%s deleted=%d", table, totals[table])
    total = sum(totals.values())
    log.info("prune_analytics total_deleted=%d by_table=%s", total, totals)
    return {"deleted": total, "by_table": totals}


def task_prune_analytics() -> None:
    _safe_run("prune_analytics", _do_prune_analytics)


def _do_video_ocr() -> None:
    """Spec §5: process up to 5 BHM meetings needing OCR per cron tick.

    Each iteration: atomic claim → roster build → OCR scan → persist →
    mark complete. _claim_next_ocr_meeting returns None when no meeting
    is eligible; we exit early in that case.
    """
    processed = 0
    for _ in range(5):
        meeting = _claim_next_ocr_meeting()
        if meeting is None:
            break
        result = _ocr_one_meeting(meeting)
        log.info(
            "video_ocr meeting=%s votes=%s%s",
            result["meeting_id"],
            result.get("votes", 0),
            (" error=" + result["error"]) if "error" in result else "",
        )
        processed += 1
    log.info("video_ocr processed=%d", processed)


def task_video_ocr() -> None:
    _safe_run("video_ocr", _do_video_ocr)


def _do_transcript_pipeline() -> None:
    """Spec 2026-10-05 Section 3: advance up to TRANSCRIPT_PER_TICK transcripts through the LLM stages."""
    from docket.ai.transcripts.pipeline import run_transcript_pipeline

    try:
        s = run_transcript_pipeline(notes="cron_transcripts")
    except BudgetExceededError as e:
        log.info("transcript_pipeline skipped: %s", e)
        return
    log.info("transcript_pipeline processed=%d advanced=%d skipped=%d low_speech=%d held=%d failed=%d transient=%d stop=%s",
             s.processed, s.advanced, s.skipped, s.low_speech, s.held, s.failed, s.transient, s.stopped_reason)


def task_transcript_pipeline() -> None:
    _safe_run("transcript_pipeline", _do_transcript_pipeline)


def _do_briefing_facts() -> None:
    """Rebuild city_briefing_facts for every city flagged ``briefing``.

    A few SQL statements per city (two SELECTs, one upsert); runs after
    vote_matching and process_badges so the split
    votes name today's item links. Spec: plans/completed/birmingham-city-briefing.md.
    """
    n = briefing.recompute_all_flagged()
    log.info("briefing_facts: recomputed %d cities", n)


def task_briefing_facts() -> None:
    _safe_run("briefing_facts", _do_briefing_facts)


def _do_city_calendar() -> None:
    """Fill city_calendar_events from each city whose metadata names a ``calendar_url``.

    Birmingham only at first: the council page, the events search, and the
    sitemap's unstored event pages (33 on the first run, a handful after),
    one second apart; runs before ingest_all so the rows exist when it
    resolves meeting types against them. A city's failure is logged
    and does not block the others.
    Plan: plans/completed/meeting-types-name-the-body.md (M3); the search and
    sitemap readers are plan `committee-clips-named-or-hidden`, M1.
    """
    n = city_calendar.refresh_all()
    log.info("city_calendar: refreshed %d cities", n)


def task_city_calendar() -> None:
    _safe_run("city_calendar", _do_city_calendar)


def _do_youtube_ingest() -> None:
    """Match the council's YouTube recordings of the last 30 days to meeting rows.

    For every active city whose metadata names a ``youtube_channel_id``
    (Birmingham only at first): attach recordings to Granicus rows, create
    ``yt-`` rows for meetings Granicus never had once their video is three days
    old, absorb young ``yt-`` rows into clips that arrived later
    (``youtube_meetings.sync_city``). Without ``YOUTUBE_API_KEY`` it logs and
    returns. An exhausted quota ends that city, not the task; any other failure
    is logged and does not block the other cities. Runs after each ingest
    pass, morning and afternoon.
    Plan: plans/completed/youtube-council-channel.md (M4).
    """
    if not config.YOUTUBE_API_KEY:
        log.warning("youtube_ingest: YOUTUBE_API_KEY is not set; nothing read")
        return
    client = YouTubeClient(config.YOUTUBE_API_KEY)
    with db_cursor() as cur:
        cur.execute(
            "SELECT slug FROM municipalities WHERE active = TRUE "
            "AND metadata ? 'youtube_channel_id' ORDER BY slug"
        )
        slugs = [r["slug"] for r in cur.fetchall()]
    today = datetime.now(ZoneInfo(config.WORKER_TIMEZONE)).date()
    for slug in slugs:
        try:
            report = youtube_meetings.sync_city(slug, client=client, since=None, today=today)
        except QuotaExceeded:
            log.warning("youtube_ingest %s: YouTube quota exceeded; the city's run ended", slug)
            continue
        except Exception:
            log.exception("youtube_ingest failed for %s", slug)
            continue
        log.info("youtube_ingest %s: %s", slug, ", ".join(f"{a}={n}" for a, n in report.counts.items()))


def task_youtube_ingest() -> None:
    _safe_run("youtube_ingest", _do_youtube_ingest)


def _do_non_meetings() -> None:
    """Hide the clips that are not meetings, and log each city's ids hidden and held back.

    For every active city whose metadata carries ``calendar_complete_from``
    (Birmingham only at first): a short or speechless generic-titled clip
    on a day the stored calendar shows no council or committee event is
    hidden with the reason ``not_a_meeting``; one that has a transcript
    with speech is held back and listed on ``/admin/meetings/hidden``
    (``non_meetings.hide_non_meetings``). Runs after each
    ``youtube_ingest`` run, morning and afternoon, has attached any
    recording that names a clip. A city whose sitemap reader has not finished a read without a failed
    page in the last 36 hours is passed over; a city's failure is logged and does not block the others.
    Plan `committee-clips-named-or-hidden`, M4.
    """
    result = non_meetings.hide_non_meetings()
    for slug, (hidden, held) in result.items():
        log.info("non_meetings %s: hidden %s; held back (has a transcript with speech) %s", slug, hidden, held)
    log.info("non_meetings: %d cities read", len(result))


def task_non_meetings() -> None:
    _safe_run("non_meetings", _do_non_meetings)


def _do_committee_documents() -> None:
    """Keep the council committees' agendas and minutes current.

    For every active city whose metadata names ``committee_document_pages``
    (Birmingham only at first): list what each committee page links, fetch
    and read up to 25 documents not yet read, read stored text again where a
    rule has changed, and attach each document to its committee meeting,
    creating the meeting when minutes prove one that has no row
    (``committee_documents.refresh_all``). At most 33 requests, one second
    apart. Runs after the morning ``youtube_ingest`` has created or
    matched the day's recordings, so a new document finds its meeting. A
    city's failure is logged and does not block the others, and then fails
    the task.
    Plan `committee-documents`, M6.
    """
    today = datetime.now(ZoneInfo(config.WORKER_TIMEZONE)).date()
    n = committee_documents.refresh_all(today)
    log.info("committee_documents: refreshed %d cities", n)


def task_committee_documents() -> None:
    _safe_run("committee_documents", _do_committee_documents)


# --- registry — used by scheduler.py and the --run-once flag -----------------

TASKS: dict[str, Callable[[], None]] = {
    "repair_empty_agendas": task_repair_empty_agendas,
    "ingest_all": task_ingest_all,
    "ingest_afternoon": task_ingest_afternoon,
    "video_ocr": task_video_ocr,
    "ai_items": task_ai_items,
    "ai_meetings": task_ai_meetings,
    "recast_post_meeting_ai": lambda: _safe_run("recast_post_meeting_ai", _do_recast_post_meeting_ai),
    "vote_matching": task_vote_matching,
    "resolve_member_votes": task_resolve_member_votes,
    "transcript_pipeline": task_transcript_pipeline,
    "process_badges": task_process_badges,
    "calibration_report": task_calibration_report,
    "process_batches": task_process_batches,
    "refresh_backfill_ratio_mv": task_refresh_backfill_ratio_mv,
    "prune_analytics": task_prune_analytics,
    "briefing_facts": task_briefing_facts,
    "city_calendar": task_city_calendar,
    "youtube_ingest": task_youtube_ingest,
    "non_meetings": task_non_meetings,
    "committee_documents": task_committee_documents,
}
