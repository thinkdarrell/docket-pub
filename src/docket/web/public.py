"""Public-facing routes — citizen UI.

Thin routes that call into docket.services.query and render templates.
Business logic stays in services, not here.
"""

from __future__ import annotations

import base64
import logging
import re
import threading
import time
from datetime import date, datetime, timezone
from urllib.parse import quote

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from docket.enrichment.topics import all_topics, get_topic_display_name
from docket.models.data_quality import friendly_label
from docket.models.vote import page_link
from docket.services import briefing, coming_up, minutes_viewer, query, video_links
from docket.services import how_it_works as how_it_works_service
from docket.web import ics, source_security

logger = logging.getLogger(__name__)

bp = Blueprint("public", __name__)


# --- Template context helpers -----------------------------------------------
#
# The ``dollar_tier`` filter used to live here as a thin wrapper around
# ``classify_dollar_tier`` returning the colour string. It moved to
# :mod:`docket.web.filters` in E5 (Phase 2 v3 partials) where it now
# returns a :class:`~docket.web.filters.DollarTier` NamedTuple. Backward
# compatibility for v2 templates is preserved via ``DollarTier.__str__``
# returning ``self.color`` — ``class="tier tier-{{ amt | dollar_tier }}"``
# still renders ``tier-green``. See ``filters.py`` for the rationale.


@bp.app_template_filter("topic_name")
def topic_name_filter(slug):
    """Jinja2 filter: {{ item.topic | topic_name }}"""
    if not slug:
        return ""
    return get_topic_display_name(slug) or slug


# --- Routes -----------------------------------------------------------------


@bp.route("/")
def index():
    """Homepage — city picker, this week, upcoming."""
    municipalities = query.list_municipalities()
    recent = query.list_recent_meetings(days=7, limit=10)
    upcoming = query.list_upcoming_meetings(days=14, limit=10)
    stats = query.dashboard_stats()

    return render_template(
        "index.html",
        municipalities=municipalities,
        recent_meetings=recent,
        upcoming_meetings=upcoming,
        stats=stats,
    )


@bp.app_template_global("city_provenance")
def city_provenance(municipality):
    """The page's provenance for the freshness chip, the source panel, and
    the footer (plan birmingham-city-briefing, M5): one owner of the last
    ingest time, the indexed meeting count, and the source website, read
    from ``briefing.city_provenance`` (cached per city for five minutes).
    Accepts the municipality dict the routes pass or any object with an
    ``id``; without one (a partial rendered with a stand-in) it returns
    the empty shape without touching the database."""
    empty = {"last_ingest_at": None, "meeting_count": 0, "source_host": None, "source_url": None,
             "source_hosts": []}
    if not municipality:
        return empty
    if isinstance(municipality, dict):
        mid = municipality.get("id")
    else:
        mid = getattr(municipality, "id", None)
    if mid is None:
        return empty
    return briefing.city_provenance(mid)


@bp.app_template_global("has_coming_up")
def has_coming_up(municipality) -> bool:
    """Whether this city has a "What's coming up" page, so a template draws
    its link only where the page answers. The gate is one metadata key and
    ``docket.services.coming_up.is_coming_up_city`` owns its meaning (plan
    birmingham-coming-up, M7). Accepts the municipality dict the routes pass
    or, as ``city_provenance`` does, any object with a ``metadata``
    attribute; a stand-in without one is not a flagged city."""
    if not isinstance(municipality, dict):
        municipality = {"metadata": getattr(municipality, "metadata", None)}
    return coming_up.is_coming_up_city(municipality)


_overview_cache: dict[str, tuple] = {}
_CACHE_TTL = 300  # 5 minutes
# F5 fix-up (R1 + D4 / Override 2): symmetric thread safety. Module-level
# Lock + double-checked locking shields the cache-miss + render + set
# sequence from the thundering-herd race when multiple workers/threads
# request the same cold key simultaneously. Latent when written (single-worker
# sync gunicorn per Procfile + Dockerfile), and live since both start lines
# ask for four threads (decision 0135). Mirrors the lock we add to
# ``_rss_cached`` below.
_overview_lock = threading.Lock()


@bp.route("/al/<slug>/")
def city_overview(slug):
    """City landing page — full overview with all sections."""
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    now_ts = time.time()
    cached = _overview_cache.get(slug)
    if cached and (now_ts - cached[0]) < _CACHE_TTL:
        return cached[1]

    with _overview_lock:
        # Double-check: another waiter may have populated the cache
        # while we were blocked acquiring the lock.
        cached = _overview_cache.get(slug)
        if cached and (time.time() - cached[0]) < _CACHE_TTL:
            return cached[1]
        return _city_overview_render(slug, municipality, now_ts)


def _city_overview_render(slug, municipality, now_ts):
    """Render and cache the city overview page. Caller holds ``_overview_lock``."""
    mid = municipality["id"]
    # The briefing (plan birmingham-city-briefing, M2): the opener runs only
    # where the municipality's metadata carries "briefing": true; the
    # meetings list and the search field render for every city.
    opener = briefing.opener_facts(municipality) if briefing.is_briefing_city(municipality) else None
    opener_text = briefing.opener_text(opener, municipality) if opener else ""
    briefing_meetings = briefing.list_briefing_meetings(slug)
    # The doors (M3): the money door is a handful of indexed rows checked
    # per request; the disagreement door reads the precomputed
    # ``city_briefing_facts`` rows (worker task ``briefing_facts``) in one
    # query, which is what replaced the switched-off contested-votes
    # section and its cold-load cost. Each renders only when its data exists.
    facts = briefing.get_city_facts(mid)
    money = briefing.money_items(mid)
    disagreed = briefing.disagreement(facts, municipality)
    # The council door and the topics door (M4): the roster carries each
    # member's twelve-month counts from the same precomputed row; the
    # topics door is the city's tracked priorities and busiest topics of
    # the last 90 days, each with one example.
    members = briefing.council_cards(query.list_council_members(slug), facts, municipality)
    topics_door = briefing.topics_door(municipality)
    # The signals list (M5): the process badges with a nonzero count in
    # the last 30 days, in plain words; the four policy badges reach the
    # page through ``topics_door``. The freshness chip, the source panel,
    # and the footer all read ``briefing.city_provenance`` (the Jinja
    # global ``city_provenance`` below), so they cannot disagree.
    signals = briefing.signals(mid)
    freshness = query._freshness_state(briefing.city_provenance(mid)["last_ingest_at"])
    # The transcript door (M6): one excerpt from the newest public
    # transcript, for flagged cities only (the design wrote the section for
    # Birmingham's transcripts); absent without a transcript or a quotable item.
    said = briefing.said_at_the_meeting(mid) if briefing.is_briefing_city(municipality) else None

    rendered = render_template(
        "city.html",
        municipality=municipality,
        opener=opener,
        opener_text=opener_text,
        briefing_meetings=briefing_meetings,
        money=money,
        disagreed=disagreed,
        topics_door=topics_door,
        members=members,
        signals=signals,
        said=said,
        freshness=freshness,
    )
    _overview_cache[slug] = (now_ts, rendered)
    return rendered


@bp.route("/al/<slug>/meetings/")
def city_meetings(slug):
    """Meeting list with filters and pagination."""
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    meeting_type = request.args.get("type")
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 20
    offset = (page - 1) * per_page

    result = query.list_meetings(
        slug,
        meeting_type=meeting_type,
        limit=per_page,
        offset=offset,
    )
    total_pages = (result.total + per_page - 1) // per_page

    kpi_stats = query._kpi_stats_for_municipality(municipality)
    type_counts = query.meeting_type_counts(slug)

    return render_template(
        "meetings.html",
        municipality=municipality,
        meetings=result.meetings,
        type_counts=type_counts,
        total=result.total,
        page=page,
        total_pages=total_pages,
        meeting_type=meeting_type,
        kpi_stats=kpi_stats,
    )


@bp.route("/al/<slug>/meetings/<int:meeting_id>/")
def meeting_detail(slug, meeting_id):
    """Meeting detail — agenda items, votes."""
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    meeting = query.get_meeting(meeting_id)
    if not meeting or meeting.municipality_id != municipality["id"]:
        abort(404)

    # Hidden meetings are 404 for anonymous viewers; admins get the full page
    # with the hide/unhide banner from the template.
    if meeting.is_hidden and not session.get("admin_user"):
        abort(404)

    agenda_items = query.list_agenda_items(meeting_id)
    votes = query.list_votes(meeting_id)
    consent_items = [i for i in agenda_items if i.is_consent]
    regular_items = [i for i in agenda_items if not i.is_consent]
    dollar_count = sum(1 for i in agenda_items if i.dollars_amount)
    total_dollars_value = sum((i.dollars_amount or 0) for i in agenda_items)
    if total_dollars_value >= 1_000_000_000:
        total_dollars_formatted = f"${total_dollars_value / 1_000_000_000:.1f}B"
    elif total_dollars_value >= 1_000_000:
        total_dollars_formatted = f"${total_dollars_value / 1_000_000:.1f}M"
    elif total_dollars_value > 0:
        total_dollars_formatted = f"${int(total_dollars_value):,}"
    else:
        total_dollars_formatted = "$0"

    from docket.services.query import coverage_counts_for_items
    item_ids = [it.id for it in agenda_items]
    coverage_counts = coverage_counts_for_items(item_ids)

    kpi_stats = query._kpi_stats_for_municipality(municipality)

    from docket.services import transcripts as tsvc
    has_transcript = tsvc.get_public_transcript(meeting_id) is not None

    from docket.services import discrepancies as dsvc
    discrepancies = (
        dsvc.list_public_for_meeting(meeting_id)
        if current_app.config.get("MINUTES_VS_VIDEO_UI") else []
    )

    from docket.services import meeting_types as mtsvc
    calendar_event = mtsvc.calendar_event_for(meeting_id) if meeting.calendar_event_id else None
    named_by_elimination = bool(calendar_event) and mtsvc.named_by_elimination(meeting_id)

    recordings = query.videos_for_meeting(meeting_id)
    # Where the Granicus clip is silent, when it was measured; None otherwise.
    clip_sound = video_links.clip_sound_for(meeting_id)

    from docket.services import committee_documents as cdsvc
    committee_record = cdsvc.for_meeting(meeting_id)

    return render_template(
        "meeting_detail.html",
        committee_record=committee_record,
        calendar_event=calendar_event,
        named_by_elimination=named_by_elimination,
        recordings=recordings,
        clip_sound=clip_sound,
        discrepancies=discrepancies,
        has_transcript=has_transcript,
        municipality=municipality,
        meeting=meeting,
        agenda_items=agenda_items,
        consent_items=consent_items,
        regular_items=regular_items,
        votes=votes,
        dollar_count=dollar_count,
        item_count=len(agenda_items),
        total_dollars_formatted=total_dollars_formatted,
        coverage_counts=coverage_counts,
        kpi_stats=kpi_stats,
    )


@bp.route("/al/<slug>/meetings/<int:meeting_id>/transcript/")
def meeting_transcript(slug, meeting_id):
    """Server-rendered machine transcript. HTMX requests get the body partial only."""
    from docket.services import transcripts as tsvc

    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)
    meeting = query.get_meeting(meeting_id)
    if not meeting or meeting.municipality_id != municipality["id"]:
        abort(404)
    if meeting.is_hidden and not session.get("admin_user"):
        abort(404)
    transcript = tsvc.get_public_transcript(meeting_id)
    if transcript is None:
        abort(404)

    turns = tsvc.group_turns(tsvc.list_segments(transcript.id))
    anchors = tsvc.item_anchor_map(turns)
    agenda_items = query.list_agenda_items(meeting_id)
    items_by_id = {it.id: it for it in agenda_items}
    ctx = dict(municipality=municipality, meeting=meeting, transcript=transcript,
               turns=turns, item_anchors=anchors, items_by_id=items_by_id,
               item_video_links=video_links.item_links(meeting_id),
               speakers=tsvc.speaker_index(transcript.id))
    # htmx history restore re-fetches with HX-Request too but needs the full page.
    is_partial = bool(request.headers.get("HX-Request")) and not request.headers.get(
        "HX-History-Restore-Request")
    template = "partials/transcript_body.html" if is_partial else "transcript.html"
    resp = make_response(render_template(template, full_page=not is_partial, **ctx))
    resp.headers["Vary"] = "HX-Request"
    return resp


@bp.route("/al/<slug>/meetings/<int:meeting_id>/minutes/page/<int:page>/")
def minutes_page(slug, meeting_id, page):
    """One page of the meeting's minutes, drawn from the city's own file.

    The address fetched is the one stored on the meeting, after the
    allowlist has passed it; nothing in the request names an address. A
    page the viewer cannot show still shows the link to the city's file.
    Plan `minutes-open-at-the-vote-page`, M3.
    """
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)
    meeting = query.get_meeting(meeting_id)
    if not meeting or meeting.municipality_id != municipality["id"]:
        abort(404)
    if meeting.is_hidden and not session.get("admin_user"):
        abort(404)
    if not meeting.minutes_url or not source_security.is_viewer_url(meeting.minutes_url):
        abort(404)

    ctx = {
        "municipality": municipality,
        "meeting": meeting,
        "page": page,
        "city_url": page_link(meeting.minutes_url, page),
        "view": None,
        "image_b64": None,
        "last_page": None,
    }
    status = 200
    cache_control = "no-store"
    try:
        view = minutes_viewer.page_view(meeting.minutes_url, page)
    except minutes_viewer.NoSuchPage as exc:
        if exc.page_count is None:
            # Below 1 or above the bound: nothing was fetched.
            abort(404)
        # The file is in hand and ends before this page. Still a 404, but
        # one that keeps the reader's way to the city's record.
        ctx["last_page"] = exc.page_count
        ctx["city_url"] = meeting.minutes_url
        status = 404
    except minutes_viewer.Unavailable:
        logger.warning(
            "minutes viewer: unavailable city=%s meeting=%s page=%s",
            municipality["slug"],
            meeting.id,
            page,
        )
    else:
        ctx["view"] = view
        ctx["image_b64"] = base64.b64encode(view.image).decode("ascii")
        if not meeting.is_hidden:
            cache_control = "private, max-age=600"

    resp = make_response(render_template("minutes_page.html", **ctx), status)
    resp.headers["Cache-Control"] = cache_control
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@bp.route("/minutes-vs-video/")
def minutes_vs_video_index():
    """Every approved discrepancy, newest meeting first (spec Section 5). Behind the ship-gate flag."""
    if not current_app.config.get("MINUTES_VS_VIDEO_UI"):
        abort(404)
    from docket.services import discrepancies as dsvc
    offset = max(0, request.args.get("offset", 0, type=int))
    rows = dsvc.list_public_recent(limit=51, offset=offset)
    return render_template("minutes_vs_video.html", rows=rows[:50],
                           next_offset=offset + 50 if len(rows) > 50 else None)


@bp.route("/al/<slug>/items/<int:item_id>/")
def item_detail(slug, item_id):
    """Per-item detail page; 301 to the surviving row for the id of a row a merge retired."""
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    is_admin = bool(session.get("admin_user"))
    item = (
        query.get_agenda_item_for_admin(item_id)
        if is_admin
        else query.get_agenda_item(item_id)
    )
    if not item:
        # A row retired by a merge of rows that are one agenda item
        # (docket.services.item_merge): its address answers 301, for good, to
        # the row that survived, when that row is this city's and can be seen.
        from docket.services import item_merge
        survivor_id = item_merge.get_redirect(item_id)
        survivor = query.get_agenda_item(survivor_id) if survivor_id is not None else None
        survivor_meeting = query.get_meeting(survivor.meeting_id) if survivor else None
        if (
            survivor_meeting
            and survivor_meeting.municipality_id == municipality["id"]
            and not survivor_meeting.is_hidden
        ):
            return redirect(url_for("public.item_detail", slug=slug, item_id=survivor_id), code=301)
        abort(404)

    # Verify the item belongs to this city via its meeting
    meeting = query.get_meeting(item.meeting_id)
    if not meeting or meeting.municipality_id != municipality["id"]:
        abort(404)
    if meeting.is_hidden and not is_admin:
        abort(404)

    from docket.services.query import coverage_for_subject
    coverage = coverage_for_subject('agenda_item', subject_id=item_id)

    related_by_topic = query.list_related_items_by_topic(item_id, limit=3)
    related_by_sponsor = query.list_related_items_by_sponsor(item_id, limit=3)

    vote_data = query.get_vote_for_item(item_id)

    kpi_stats = query._kpi_stats_for_municipality(municipality)

    from docket.services import transcripts as tsvc
    transcript_excerpt = tsvc.excerpt_for_item(item_id)

    from docket.services import discrepancies as dsvc
    item_discrepancies = (
        dsvc.list_public_for_item(item_id)
        if current_app.config.get("MINUTES_VS_VIDEO_UI") else []
    )

    return render_template(
        "item_detail.html",
        municipality=municipality,
        item=item,
        meeting=meeting,
        coverage=coverage,
        related_by_topic=related_by_topic,
        related_by_sponsor=related_by_sponsor,
        vote_data=vote_data,
        kpi_stats=kpi_stats,
        transcript_excerpt=transcript_excerpt,
        item_discrepancies=item_discrepancies,
    )


@bp.route("/al/<slug>/<badge_slug>/")
def category_landing(slug: str, badge_slug: str):
    """Category landing page for a priority badge in a city.

    Renders spec §6.5: header (badge icon + name + city), KPI strip,
    volume timeline (server-rendered SVG via partials/volume_timeline.html),
    filter controls, item list (Smart Brevity Cards), load-more pagination.

    404s on:
      - Unknown city slug
      - Unknown badge slug
      - Badge slug that exists but is not enabled for this city
        (``get_resolved_badge`` returns ``None``)

    Query params:
      - ``and=slug,slug``  — cross-filter slugs, AND-semantic
        (item must carry every cross-filter badge in addition to the
        primary). Empty/missing → no cross filter.
      - ``offset=N``       — pagination offset. Bad input → 0;
        negative input → clamped to 0.

    Note: this route does NOT respect ``SMART_BREVITY_UI`` flag — the
    page is brand-new v3-only. The ``smart_brevity_card`` dispatcher
    routes per-item to a v3 partial when ``ai_rewrite_version == 3``
    and falls back to v2/pending variants for items still in earlier
    pipeline states (same dispatcher used by ``meeting_detail.html``
    in the flag-on branch).
    """
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    badge = query.get_resolved_badge(municipality["id"], badge_slug)
    if not badge:
        abort(404)

    # Cross-filters via /?and=slug,slug — AND semantics enforced by the
    # service helper. Whitespace stripped + empty tokens dropped so the
    # URL-encoded form ``?and=blight,%20housing`` doesn't yield a stray
    # ``" housing"`` slug that silently fails to match. Stray commas and
    # all-whitespace segments are also discarded (S1).
    raw = request.args.get("and", "")
    raw_cross_filters = [s.strip() for s in raw.split(",") if s.strip()]

    # Trailing ``?and=`` cleanup (Opus#2-S4). HTMX serializes the empty
    # "(none)" option as ``and=`` which leaves a dangling query param
    # in the URL bar. Redirect to the canonical no-filter URL so a
    # bookmark / share doesn't carry the empty param. Skipped for HTMX
    # requests (the redirect would force a full-page load and undo the
    # partial swap; the URL-bar cleanup matters for full-page navigation).
    if (
        "and" in request.args
        and not raw_cross_filters
        and request.headers.get("HX-Request") != "true"
    ):
        return redirect(
            url_for(
                "public.category_landing",
                slug=municipality["slug"],
                badge_slug=badge_slug,
            )
        )

    # Slug validation against enabled badges for the city (S5 / spec
    # §6.8 "validates against enabled badges"). Drops slugs that aren't
    # process-or-policy-enabled for the city — typo'd query params or
    # disabled badges no longer leak into the EXISTS predicate (which
    # would silently match nothing). Computed once and reused below for
    # the dropdown's ``available_badges`` so we don't query twice.
    enabled_badges = query.list_enabled_badges(municipality["id"])
    enabled_slugs = {b["slug"] for b in enabled_badges}
    cross_filters = [s for s in raw_cross_filters if s in enabled_slugs]

    # Defensive offset parsing: bad input becomes 0 (never crashes the
    # route); negative input clamped to 0 (a -5 offset would otherwise
    # confuse the SQL planner / leak past data).
    try:
        offset = int(request.args.get("offset", 0))
    except (TypeError, ValueError):
        offset = 0
    offset = max(0, offset)

    # ?month=YYYY-MM bar-click drill-down (PR D). Defensive regex check;
    # bad input silently becomes no filter so a misuse from another
    # caller can't smuggle a free-form string into the SQL params.
    month_filter_raw = request.args.get("month", "")
    if month_filter_raw and not re.fullmatch(
        r"\d{4}-(0[1-9]|1[0-2])", month_filter_raw
    ):
        month_filter_raw = ""
    month_filter = month_filter_raw or None
    active_month_label = None
    if month_filter:
        active_month_label = date.fromisoformat(month_filter + "-01").strftime(
            "%B %Y"
        )
    # Args minus ?month for the clear-month chip/link in templates.
    # Jinja can't do dict comprehensions, so precompute here.
    args_without_month = {
        k: v for k, v in request.args.items() if k != "month"
    }

    # LIMIT 26 sentinel pagination (S3): ask for one more than the page
    # size. If we get all 26 back, slice off the 26th and signal there's
    # a next page; if we get <= 25, there is no next page. This avoids
    # the off-by-one where exactly 25 items in the dataset would surface
    # a "load more" button that loaded an empty page.
    items_plus_one = query.list_items_by_badge(
        municipality["id"],
        badge_slug,
        cross_filter_slugs=cross_filters,
        limit=26,
        offset=offset,
        month_filter=month_filter,
    )
    items = items_plus_one[:25]
    next_offset = (offset + 25) if len(items_plus_one) > 25 else None

    current_year = date.today().year
    # All-time-indexed tally replaces year-scoped KPI strip (PR D).
    # category_kpis is retained for any out-of-scope caller but the
    # category-landing route no longer reads it.
    tally = query.category_tally(
        municipality["id"],
        badge_slug,
        cross_filter_slugs=cross_filters,
    )
    backfill_ratio = query.city_backfill_ratio(municipality["id"])

    # Volume timeline window: 5-year rolling, inclusive of current_year.
    # Mayoral-term overlay dropped in PR D (decision #9) — the band
    # competed with the bars for attention and rarely told a useful
    # citizen-facing story.
    timeline_start = date(current_year - 4, 1, 1)
    timeline_end = date(current_year, 12, 31)
    timeline = query.badge_volume_series(
        municipality["id"],
        badge_slug,
        start_date=timeline_start,
        end_date=timeline_end,
    )
    timeline_year_ticks = query.year_ticks(timeline_start, timeline_end)

    # Batch-resolve cross-filter chip labels (S5) — single round-trip
    # for the whole list rather than one query per chip. Empty input
    # short-circuits in resolve_badges() without hitting the DB.
    cross_filter_badges = (
        query.resolve_badges(municipality["id"], cross_filters)
        if cross_filters
        else {}
    )

    # F4 cross-filter dropdown options (spec §6.8). Every enabled badge
    # for the city minus the one we're currently on — no point in
    # offering "filter by the page you're already viewing." Process
    # badges (always-on) and policy badges (city-opted-in) both surface;
    # ``list_enabled_badges`` enforces the gates so we don't filter here.
    # Pre-computed in the route (route-side pre-compute pattern set by
    # F2) — the template is a single-loop dropdown render, not a Jinja
    # call into a global function. ``enabled_badges`` reused from the
    # validation step above to avoid a second round-trip.
    available_badges = [b for b in enabled_badges if b["slug"] != badge_slug]

    # F4 review fix-up (R2): HTMX cross-filter requests get just the
    # item-list partial back. The ``<select>`` swaps the response into
    # ``#item-list`` (outerHTML), leaving the dropdown DOM (and its
    # post-change ``selected`` option) intact. Saves ~5 DB queries per
    # filter swap (no KPI strip, timeline series, mayoral overlay,
    # year ticks, dropdown re-render) and resolves S9 (post-swap
    # dropdown unsync). Non-HTMX requests fall through to the full
    # page render so deep links / bookmarks render unchanged.
    from docket.services.query import coverage_counts_for_items
    coverage_counts = coverage_counts_for_items([it.id for it in items])

    if request.headers.get("HX-Request") == "true":
        return render_template(
            "partials/_item_list.html",
            municipality=municipality,
            badge=badge,
            items=items,
            next_offset=next_offset,
            cross_filters=cross_filters,
            month_filter=month_filter,
            active_month_label=active_month_label,
            args_without_month=args_without_month,
            # Category-landing cards span many meetings — surface date +
            # item ref per card via the shared meta strip (no-op on
            # meeting-detail surfaces where show_meeting_context is unset).
            show_meeting_context=True,
            coverage_counts=coverage_counts,
        )

    kpi_stats = query._kpi_stats_for_municipality(municipality)

    return render_template(
        "category_landing.html",
        municipality=municipality,
        badge=badge,
        items=items,
        tally=tally,
        backfill_ratio=backfill_ratio,
        timeline=timeline,
        year_ticks=timeline_year_ticks,
        cross_filters=cross_filters,
        cross_filter_badges=cross_filter_badges,
        available_badges=available_badges,
        offset=offset,
        next_offset=next_offset,
        current_year=current_year,
        month_filter=month_filter,
        active_month_label=active_month_label,
        args_without_month=args_without_month,
        show_meeting_context=True,
        coverage_counts=coverage_counts,
        kpi_stats=kpi_stats,
    )


# --- F5: Public data-debt page + RSS feeds ----------------------------------
#
# Path-drift resolution: spec §6.9 example uses
# ``/al/<city>/upcoming-hearings.rss`` (hyphen). The pre-F5 stub at
# ``/al/<city>/hearings.rss`` was renamed to match the spec — the
# longer form is more discoverable and the spec is the source of truth.
#
# Data-debt admin email: ``municipalities`` has no ``admin_email`` column
# yet (decision #77 retired the in-app data_issue_reports queue in favor
# of mailto). Until the column lands the data-debt page falls back to
# ``admin@docket.pub`` — flagged for follow-up. Adding the column is a
# Migration 016 candidate (next available migration slot).
#
# Cache: existing ``_overview_cache`` idiom (``dict[str, tuple[float,
# str]]``) extended for RSS with a 60-min TTL. ``flask-caching`` is NOT
# a dependency of this project, intentionally — the dict pattern is good
# enough at our scale (4 cities × 2 feeds = 8 keys max).

_rss_cache: dict[str, tuple[float, str]] = {}
_RSS_TTL_SECONDS = 3600  # 60 min, per spec §6.9
# F5 fix-up (R1 + Override 2): Lock + double-checked locking.
# See ``_overview_lock`` above for the rationale; this is the same
# shape applied to the RSS cache. Lock is module-level (one per
# cache); cost of acquisition on the cache-hit fast path is zero
# because we check the cache *before* touching the lock.
_rss_lock = threading.Lock()
# RSS HTTP Cache-Control max-age (seconds). Matches the in-memory TTL so
# intermediate caches and feed-reader-side caches absorb load on the same
# clock. F5 fix-up S4.
_RSS_HTTP_MAX_AGE = _RSS_TTL_SECONDS
_RSS_CACHE_CONTROL = f"public, max-age={_RSS_HTTP_MAX_AGE}"


def _rss_cached(cache_key: str, render_fn) -> str:
    """60-minute dict-based RSS cache. Returns rendered XML string.

    Mirrors the ``_overview_cache`` pattern (line 58/73/138). The cache
    is bounded by the number of cities × the number of feeds (8 keys
    max in production), so no eviction policy is required.

    F5 fix-up (R1 / Override 2): thread-safe via ``_rss_lock`` +
    double-checked locking. The fast path (cache hit) does NOT acquire
    the lock — readers only block on cold misses. Once one waiter
    finishes the render, all queued waiters short-circuit on the
    re-checked cache lookup.
    """
    now = time.time()
    cached = _rss_cache.get(cache_key)
    if cached and (now - cached[0]) < _RSS_TTL_SECONDS:
        return cached[1]
    with _rss_lock:
        # Double-check after acquiring the lock — another waiter may
        # have populated the cache while we were blocked.
        cached = _rss_cache.get(cache_key)
        if cached and (time.time() - cached[0]) < _RSS_TTL_SECONDS:
            return cached[1]
        rendered = render_fn()
        _rss_cache[cache_key] = (time.time(), rendered)
        return rendered


def _data_debt_admin_email(municipality: dict) -> str:
    """Pull the city's admin email or fall back to the project mailbox.

    ``municipalities.admin_email`` isn't seeded yet — when it lands
    (decision #77 follow-up), this helper picks it up automatically.
    Until then we honor the same precedence as
    ``engagement_strip.html:77`` — fall through to
    ``current_app.config["ADMIN_EMAIL"]`` (env-var-driven, defaults to
    ``admin@docket.pub`` per :mod:`docket.config`). F5 fix-up R5.
    """
    explicit = municipality.get("admin_email")
    if explicit:
        return explicit
    return current_app.config.get("ADMIN_EMAIL", "admin@docket.pub")


@bp.route("/al/<string:city>/data-debt")
def data_debt(city):
    """Public data-debt page (spec §6.9, decision #84).

    Lists items where the source document failed to yield machine-
    readable text (``data_quality != 'ok'``) or where the v3 pipeline
    gave up (``processing_status = 'failed_permanent'``). Sorted by
    ``data_debt_priority DESC, meeting_date DESC`` so the highest-
    priority items lead and recent items rise within a tier.

    Citizen-facing — the template translates the internal enum values
    into jargon-free copy ("needs OCR", "extraction failed", etc.) and
    surfaces a mailto "Report a problem" link to the city's admin
    email (or ``admin@docket.pub`` as fallback). Decision #77 retired
    the in-app data_issue_reports queue in favor of mailto.

    Pagination: load-more pattern. Default page size 50; LIMIT 51
    sentinel detection signals next page presence.
    """
    municipality = query.get_municipality(city)
    if not municipality:
        abort(404)

    # Defensive offset parsing (matches category_landing pattern).
    try:
        offset = int(request.args.get("offset", 0))
    except (TypeError, ValueError):
        offset = 0
    offset = max(0, offset)

    page_size = 50
    items_plus_one = query.list_data_debt_items(
        municipality["id"],
        limit=page_size + 1,
        offset=offset,
    )
    items = items_plus_one[:page_size]
    next_offset = (offset + page_size) if len(items_plus_one) > page_size else None

    # F5 fix-up (R3 / Override 3): precompute the citizen-friendly label
    # in the route so the template doesn't need to know about the
    # ``data_quality`` / ``processing_status`` enums. ``filters.py`` is
    # for functional transformations (URL encoding, date formatting);
    # UI copy belongs with the enum (see ``docket.models.data_quality``).
    # Both the HTML template and the RSS macro read
    # ``item['friendly_label']`` directly — single source of truth.
    for it in items:
        it["friendly_label"] = friendly_label(it)

    # Group by priority tier for the rendered list. HIGH priority is
    # ``data_debt_priority = 'high'``; everything else (normal/low/NULL)
    # falls into NORMAL.
    high_items = [i for i in items if i.get("data_debt_priority") == "high"]
    normal_items = [i for i in items if i.get("data_debt_priority") != "high"]

    from docket.services import transcripts as tsvc
    transcript_debt = tsvc.list_transcript_debt(municipality["id"])

    return render_template(
        "data_debt.html",
        municipality=municipality,
        transcript_debt=transcript_debt,
        items=items,
        high_items=high_items,
        normal_items=normal_items,
        offset=offset,
        next_offset=next_offset,
        admin_email=_data_debt_admin_email(municipality),
    )


@bp.route("/al/<string:city>/data-debt.rss")
def data_debt_rss(city):
    """RSS 2.0 feed of data-debt items for ``city`` (spec §6.9).

    60-minute cache via ``_rss_cached`` — cheaper than rebuilding the
    feed on every poll from feed readers. F5 fix-up S4 also emits a
    matching ``Cache-Control: public, max-age=3600`` header so
    intermediate caches and feed-reader-side caches share the same
    clock.
    """
    municipality = query.get_municipality(city)
    if not municipality:
        abort(404)

    feed_url = url_for(
        "public.data_debt_rss", city=city, _external=True
    )

    def _render():
        items = query.list_data_debt_items(municipality["id"], limit=50)
        # Precompute citizen-friendly labels — same source of truth as
        # the HTML page (see ``data_debt`` route above).
        for it in items:
            it["friendly_label"] = friendly_label(it)
        return render_template(
            "rss/data_debt.xml.j2",
            items=items,
            municipality=municipality,
            feed_url=feed_url,
        )

    rendered = _rss_cached(f"data-debt:{city}", _render)
    return Response(
        rendered,
        mimetype="application/rss+xml",
        headers={"Cache-Control": _RSS_CACHE_CONTROL},
    )


@bp.route("/al/<string:city>/upcoming-hearings.rss")
def upcoming_hearings_rss(city):
    """Upcoming public hearings RSS feed (spec §6.9).

    Renamed from the pre-F5 ``/al/<city>/hearings.rss`` stub to match
    the spec example (path discoverability).

    60-minute cache via ``_rss_cached``. F5 fix-up S4 adds a matching
    ``Cache-Control`` header.

    A city that has the coming-up page (``coming_up.is_coming_up_city``)
    gets the page's hearing entries here, the hearings a resolution set a
    date for, in place of every upcoming agenda line containing the word
    "hearing"; every other city gets what it always got. The address, the
    cache and the headers are the same on both paths (plan
    birmingham-coming-up, M8b).
    """
    municipality = query.get_municipality(city)
    if not municipality:
        abort(404)

    feed_url = url_for(
        "public.upcoming_hearings_rss", city=city, _external=True
    )

    def _render():
        if coming_up.is_coming_up_city(municipality):
            return render_template(
                "rss/scheduled_hearings.xml.j2",
                entries=coming_up.filter_entries(coming_up.list_entries(municipality), kind="hearing"),
                municipality=municipality,
                feed_url=feed_url,
                page_url=url_for("public.coming_up_page", slug=city, _external=True),
                absolute=_absolute_url,
            )
        items = query.list_upcoming_hearings(municipality["id"])
        return render_template(
            "rss/upcoming_hearings.xml.j2",
            items=items,
            municipality=municipality,
            feed_url=feed_url,
        )

    rendered = _rss_cached(f"upcoming-hearings:{city}", _render)
    return Response(
        rendered,
        mimetype="application/rss+xml",
        headers={"Cache-Control": _RSS_CACHE_CONTROL},
    )


@bp.route("/items/<int:item_id>/badges")
def item_badges_overflow(item_id: int):
    """HTMX overflow listing for an item's badges — stub.

    Surfaced in :file:`partials/_badge_row.html` as the ``hx-get`` target
    for the "+N more" button when an item has more than 3 badges.
    Today no items have badges populated yet (Phase 3 hasn't run); when
    badges first appear, this route will start receiving HTMX requests.

    Returns 501 Not Implemented (rather than 404) so monitoring can tell
    "user clicked overflow before the listing is built" apart from "user
    typo'd a URL". Same convention as ``admin.data_debt`` (E5),
    ``public.item_detail`` (E3), and ``public.upcoming_hearings_rss`` (E3).

    TODO(F-track): build the real overflow-badges endpoint that returns
    an HTML fragment listing the remaining ``item.badges[3:]`` chips with
    the same BadgeChip shape as the inline top-3.
    """
    return (
        "Badge overflow listing is a planned feature — implementation pending.",
        501,
    )


@bp.route("/al/<slug>/council/")
def city_council(slug):
    """Council member cards for a city."""
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    members = query.list_council_members(slug)
    kpi_stats = query._kpi_stats_for_municipality(municipality)

    return render_template(
        "council.html",
        municipality=municipality,
        members=members,
        kpi_stats=kpi_stats,
    )


_member_cache: dict[tuple, tuple] = {}
_member_lock = threading.Lock()


@bp.route("/al/<slug>/council/<int:member_id>/")
def member_detail(slug, member_id):
    """Council member detail — voting history, stats, sponsored items.

    Cross-city tamper guard: 404 when member.municipality_id != municipality.id.
    Cursor pagination on (meeting_date DESC, vote_id DESC).
    """
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    member = query.get_council_member(member_id)
    if not member or member["municipality_id"] != municipality["id"]:
        abort(404)

    cursor = request.args.get("cursor")
    filter_mode = request.args.get("filter", "all")
    if filter_mode not in ("all", "dissent", "sponsored"):
        filter_mode = "all"
    # ``since=YYYY-MM-DD`` (plan birmingham-city-briefing, M4) restricts the
    # voting history to meetings on or after that date under the city page's
    # source-per-meeting rule; the council card links here with the date its
    # count was taken from. A malformed value is ignored.
    since = None
    since_raw = request.args.get("since")
    if since_raw:
        try:
            since = date.fromisoformat(since_raw)
        except ValueError:
            since = None

    # Cache only the no-cursor first-page render (common case). Paginated
    # follow-up requests re-execute the query — cheap enough at member-page
    # traffic and avoids cursor key explosion.
    cache_key = (slug, member_id, filter_mode, since)
    if cursor is None:
        cached = _member_cache.get(cache_key)
        if cached and (time.time() - cached[0]) < _CACHE_TTL:
            return cached[1]

    return _member_detail_render(
        slug, municipality, member, filter_mode, cursor, since
    )


def _member_detail_render(slug, municipality, member, filter_mode, cursor, since=None):
    stats = query.get_member_stats(member["id"])
    sponsorship_count = query.count_sponsored_items_for_member(member["name"])

    if filter_mode == "sponsored":
        history = query.list_sponsored_items_for_member(
            member["name"],
            cursor=cursor,
            limit=20,
            municipality_id=municipality["id"],
        )
    else:
        history = query.list_member_voting_history(
            member["id"],
            cursor=cursor,
            limit=20,
            filter_mode=filter_mode,
            since=since,
        )

    rendered = render_template(
        "member_detail.html",
        municipality=municipality,
        member=member,
        stats=stats,
        sponsorship_count=sponsorship_count,
        history=history,
        filter_mode=filter_mode,
        since=since,
    )

    if cursor is None:
        with _member_lock:
            _member_cache[(slug, member["id"], filter_mode, since)] = (time.time(), rendered)
    return rendered


@bp.route("/al/<slug>/source-health/")
def source_health(slug):
    """Pipeline-stage health for a city's data chain.

    Reachable from the city_lead freshness chip. Surfaces upstream source URL,
    adapter class, last successful parse, and last ingest — derived entirely
    from existing tables (no live probes in v1).
    """
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)

    health = query.source_health_for_city(municipality)
    return render_template(
        "source_health.html",
        municipality=municipality,
        health=health,
    )


@bp.route("/search")
def search():
    """Search results page — scoped to city or cross-city."""
    q = request.args.get("q", "").strip()
    city = request.args.get("city")
    order = request.args.get("order")
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 20
    offset = (page - 1) * per_page
    # The lower list of transcript lines has pages of its own (`tpage`), ten
    # lines each, so that every line is reachable however few results the
    # query has and the list's pages do not move with the results' pages.
    tpage = max(1, request.args.get("tpage", 1, type=int))
    lines_per_page = 10

    # The `speaker:name` token is the transcript search's filter, so it is
    # taken out before the item search sees the text: `speaker:oquinn budget`
    # searches items for "budget", and a `speaker:`-only query has no items.
    from docket.services import transcripts as tsvc
    clean_q, speaker = tsvc.parse_speaker_token(q) if q else ("", None)

    results = []
    has_next = False
    if q:
        results = query.search_agenda_items(
            clean_q,
            municipality_slug=city,
            limit=per_page,
            offset=offset,
        )
        # has_next via row-count heuristic (no separate COUNT query). After
        # the AI backfill ramps result counts up, an explicit COUNT on every
        # search hit would be wasteful — the heuristic costs nothing and
        # only mis-paints "next" on the rare page that lands exactly on
        # per_page boundary (user lands on an empty next page; cheap fix).
        has_next = len(results) == per_page
    elif city and order == "amount":
        # The city page's money door opens here (plan
        # birmingham-city-briefing, M3): the city's items of the last 90
        # days by amount, kept only when the item's own text backs the
        # stored amount, so this page and the door agree on which item is
        # largest. At most 200 rows, paged in Python.
        kept = [
            it for it in query.list_items_by_amount(city)
            if briefing.passes_dollar_check(it.title, it.description, it.headline, it.dollars_amount)
        ]
        results = kept[offset:offset + per_page]
        has_next = len(kept) > offset + per_page
    else:
        order = None

    result_ids = [it['id'] if isinstance(it, dict) else it.id for it in results]

    # The spoken moments nested under each result: the transcript's own lines
    # inside the item's range that match the query. Computed for this page's
    # items only, and only for a typed query (the amount list has none).
    moments_by_item: dict[int, list[dict]] = {}
    if q and result_ids:
        from docket.services.search_query import parse_query
        sq = parse_query(clean_q)
        if sq.units:
            moments_by_item = tsvc.moments_for_items(result_ids, sq, speaker=speaker)

    # The transcript lines left over, listed below the results. Only the
    # lines nested above are left out, in SQL and so ahead of the limit: a
    # line that holds every typed word is nested under its result or is
    # eligible for this list, never neither. The nested lines are those of
    # the results page being shown, which does not change while the list is
    # paged, so the list's pages are cut from one list. One line more than a
    # page is read to learn whether another page follows.
    transcript_hits: list[dict] = []
    lines_has_next = False
    if clean_q or speaker:
        nested = sorted({(m["meeting_id"], m["seq"]) for ms in moments_by_item.values() for m in ms})
        transcript_hits = tsvc.search_transcripts(
            clean_q, municipality_slug=city, speaker=speaker,
            limit=lines_per_page + 1, offset=(tpage - 1) * lines_per_page,
            exclude_segments=nested or None,
        )
        lines_has_next = len(transcript_hits) > lines_per_page
        transcript_hits = transcript_hits[:lines_per_page]

    municipalities = query.list_municipalities()

    from docket.services.query import coverage_counts_for_items
    coverage_counts = coverage_counts_for_items(result_ids)

    municipality = query.get_municipality(city) if city else None
    kpi_stats = (
        query._kpi_stats_for_municipality(municipality)
        if municipality is not None
        else None
    )

    return render_template(
        "search.html",
        query=q,
        results=results,
        moments_by_item=moments_by_item,
        transcript_hits=transcript_hits,
        tpage=tpage,
        lines_has_next=lines_has_next,
        city=city,
        municipalities=municipalities,
        page=page,
        has_next=has_next,
        order=order,
        coverage_counts=coverage_counts,
        municipality=municipality,
        kpi_stats=kpi_stats,
    )


@bp.route("/topics/")
def topics_index():
    """Browse by topic — all topics with counts."""
    city = request.args.get("city")
    topics = query.topic_counts(municipality_slug=city)
    all_topic_defs = all_topics()
    municipalities = query.list_municipalities()

    # P5 — topic_row partial needs flat {slug, label, count} dicts.
    # `topics` is list[dict] with keys {topic, count}; `all_topic_defs` is
    # list[dict] with keys {slug, name}. Iterate over the canonical
    # all_topic_defs order so we don't lose the TOPIC_DEFINITIONS sort.
    # Per-topic colors are deferred until/unless TOPIC_DEFINITIONS grows a `color` field.
    count_by_slug = {tc["topic"]: tc["count"] for tc in topics}
    topic_row_items = [
        {
            "slug": t["slug"],
            "label": t["name"],
            "count": count_by_slug.get(t["slug"], 0),
        }
        for t in all_topic_defs
        if count_by_slug.get(t["slug"], 0) > 0
    ]

    return render_template(
        "topics.html",
        all_topics=all_topic_defs,
        city=city,
        municipalities=municipalities,
        topic_row_items=topic_row_items,
    )


@bp.route("/al/<slug>/how-it-works/")
def how_it_works(slug):
    """How an item moves through this city's council, each rule cited to its source.

    The explainer is checked-in content loaded once by ``create_app`` into
    ``app.config["HOW_IT_WORKS"]`` (``docket.services.how_it_works``). A city
    that does not exist, or has no explainer, is 404.

    ``?journey=<key>`` picks the real item laid onto the path; without it the
    first journey in file-name order is shown, and a key that names no journey
    of this city is 404. The journey's facts are the file's; only its links
    are resolved from the database, here, on each request.

    The picker's links are htmx requests for the same address: to one of those
    the answer is the journey's partial alone (the picker, the title, the path
    and the timeline), which replaces the one on the page.
    """
    municipality = query.get_municipality(slug)
    if not municipality:
        abort(404)
    explainer = current_app.config["HOW_IT_WORKS"].get(slug)
    if explainer is None:
        abort(404)

    key = request.args.get("journey")
    if key is None:
        chosen = explainer.journeys[0] if explainer.journeys else None
    else:
        chosen = next((j for j in explainer.journeys if j.key == key), None)
        if chosen is None:
            abort(404)
    journey = (
        how_it_works_service.resolve_journey(chosen, municipality["id"], slug) if chosen is not None else None
    )
    # A picker link asks for the journey alone and swaps it in place; htmx's
    # history restore sends HX-Request too but needs the whole page.
    is_partial = bool(request.headers.get("HX-Request")) and not request.headers.get(
        "HX-History-Restore-Request")
    template = "partials/how_it_works_journey.html" if is_partial else "how_it_works.html"
    resp = make_response(render_template(
        template,
        municipality=municipality,
        explainer=explainer,
        journey=journey,
    ))
    resp.headers["Vary"] = "HX-Request"
    return resp


def _coming_up_days(entries) -> list[dict]:
    """The entries, already in date order, as one dict per date.

    ``entries`` holds the date's meetings and hearings and ``neighborhood``
    its neighborhood meetings, each in the order the service gave, so the
    page can put a date's neighborhood meetings together under one summary.
    """
    days: list[dict] = []
    for entry in entries:
        if not days or days[-1]["on"] != entry.on:
            days.append({"on": entry.on, "entries": [], "neighborhood": []})
        days[-1]["neighborhood" if entry.kind == "neighborhood" else "entries"].append(entry)
    return days


def _absolute_url(url: str) -> str:
    """A site path as an absolute address; an address that is already absolute, unchanged.

    An entry's links are of two sorts, the city's documents (full addresses)
    and docket.pub's own pages (site paths beginning ``/``). A feed is read
    outside the site, so every link it prints goes through here (plan
    birmingham-coming-up, M8; the upcoming-hearings feed of a flagged city
    uses it as well).
    """
    if url.startswith(("http://", "https://")):
        return url
    return request.url_root.rstrip("/") + url


# The calendar's name for each `?kind=`, after the city's name.
_COMING_UP_KIND_NAMES = {
    "meeting": "meetings",
    "hearing": "public hearings",
    "neighborhood": "neighborhood meetings",
}


def _coming_up_filters(slug: str, kind: str | None) -> list[tuple[str, str, bool]]:
    """The page's filter row: ``(words, address, is the one shown)`` for all kinds and then each kind."""
    page = url_for("public.coming_up_page", slug=slug)
    return [("All", page, kind is None)] + [
        (_COMING_UP_KIND_NAMES[k].capitalize(), f"{page}?kind={k}", kind == k) for k in coming_up.KINDS
    ]


def _coming_up_feeds(slug: str) -> dict:
    """Every address of the calendar feed the page offers, built here and nowhere else.

    ``webcal`` is the feed's address with the scheme calendar programs
    register for subscribing; ``google`` hands that address to Google
    Calendar; ``file`` is the plain address, which a browser downloads.
    ``kinds`` and ``associations`` are ``(words, address)`` pairs of the
    narrowed feeds, each a ``webcal`` address.
    """

    def webcal(**narrowed) -> str:
        return f"webcal://{request.host}{url_for('public.coming_up_ics', slug=slug, **narrowed)}"

    return {
        "webcal": webcal(),
        "google": "https://calendar.google.com/calendar/render?cid=" + quote(webcal(), safe=""),
        "file": url_for("public.coming_up_ics", slug=slug),
        "kinds": [(_COMING_UP_KIND_NAMES[kind], webcal(kind=kind)) for kind in coming_up.KINDS],
        "associations": [(name, webcal(association=feed)) for name, feed in coming_up.association_feeds(slug)],
    }


@bp.route("/al/<slug>/coming-up/")
def coming_up_page(slug):
    """What is ahead in this city in the next 60 days, every entry linked to the city's document.

    Meetings, scheduled public hearings and neighborhood association
    meetings, all from one call of ``coming_up.list_entries``; the calendar
    feed is built from the same call, so the two cannot differ. A city that
    does not exist, or whose metadata does not carry ``"coming_up": true``,
    is 404. The address takes no date: the window always starts today.
    The fixed last segment outranks the ``/al/<slug>/<badge_slug>/``
    catch-all. ``?kind=`` narrows the list to one of ``coming_up.KINDS``, as
    it does the feed; any other value is 404.
    """
    municipality = query.get_municipality(slug)
    if not coming_up.is_coming_up_city(municipality):
        abort(404)
    kind = request.args.get("kind")
    if kind is not None and kind not in coming_up.KINDS:
        abort(404)
    return render_template(
        "coming_up.html",
        municipality=municipality,
        days=_coming_up_days(coming_up.filter_entries(coming_up.list_entries(municipality), kind=kind)),
        kind=kind,
        kind_words=_COMING_UP_KIND_NAMES.get(kind),
        filters=_coming_up_filters(slug, kind),
        window_days=coming_up.WINDOW_DAYS,
        undated=coming_up.undated_associations(slug),
        schedule=coming_up.schedule_source(slug),
        feeds=_coming_up_feeds(slug),
    )


@bp.route("/al/<slug>/coming-up.ics")
def coming_up_ics(slug):
    """The coming-up page's entries as a calendar a program can subscribe to: one event per entry.

    Built from the same ``coming_up.list_entries`` call as the page, with
    the page's 404 rule. ``?kind=`` narrows it to one of ``coming_up.KINDS``
    and ``?association=`` to one association of the city's schedule that
    has dates; any other value of either is 404, so a mistyped address is
    not mistaken for an empty calendar. A narrowed feed with nothing in the
    window is a calendar with no event.
    """
    municipality = query.get_municipality(slug)
    if not coming_up.is_coming_up_city(municipality):
        abort(404)
    kind = request.args.get("kind")
    if kind is not None and kind not in coming_up.KINDS:
        abort(404)
    association = request.args.get("association")
    association_names = {feed: name for name, feed in coming_up.association_feeds(slug)}
    if association is not None and association not in association_names:
        abort(404)

    if association is not None:
        name = f"{association_names[association]} Neighborhood Association"
    elif kind is not None:
        name = f"{municipality['name']} {_COMING_UP_KIND_NAMES[kind]}"
    else:
        name = f"{municipality['name']} coming up"
    entries = coming_up.filter_entries(coming_up.list_entries(municipality), kind=kind, association=association)
    text = ics.render_calendar(
        entries,
        name=name,
        now=datetime.now(timezone.utc),
        absolute=_absolute_url,
        page_url=url_for("public.coming_up_page", slug=slug, _external=True),
    )
    return Response(
        text,
        mimetype="text/calendar",
        headers={
            "Cache-Control": "public, max-age=3600",
            "Content-Disposition": f'inline; filename="{slug}-coming-up.ics"',
        },
    )


@bp.route("/about/")
def about():
    """About docket.pub — project overview."""
    return render_template("about.html")


@bp.route("/about/how-we-read-minutes/")
def about_methodology():
    """How docket.pub reads agendas, minutes, and votes."""
    return render_template("about_methodology.html")


@bp.route("/about/corrections/")
def about_corrections():
    """Corrections policy."""
    return render_template("about_corrections.html")


@bp.route("/councilors/")
def councilors_index():
    """City picker for finding your councilor."""
    municipalities = query.list_municipalities()
    return render_template("councilors.html", municipalities=municipalities)


@bp.route("/topics/<topic>/")
def topic_detail(topic):
    """Agenda items for a specific topic."""
    city = request.args.get("city")
    display_name = get_topic_display_name(topic)
    if not display_name:
        abort(404)

    page = max(1, request.args.get("page", 1, type=int))
    per_page = 20
    offset = (page - 1) * per_page

    items = query.list_agenda_items_by_topic(
        topic,
        municipality_slug=city,
        limit=per_page,
        offset=offset,
    )

    has_next = len(items) == per_page

    from docket.services.query import coverage_counts_for_items
    topic_item_ids = [it['id'] if isinstance(it, dict) else it.id for it in items]
    coverage_counts = coverage_counts_for_items(topic_item_ids)

    municipality = query.get_municipality(city) if city else None
    kpi_stats = (
        query._kpi_stats_for_municipality(municipality)
        if municipality is not None
        else None
    )

    return render_template(
        "topic_detail.html",
        topic=topic,
        topic_name=display_name,
        items=items,
        city=city,
        municipality=municipality,
        page=page,
        has_next=has_next,
        coverage_counts=coverage_counts,
        kpi_stats=kpi_stats,
    )


# --- Editorial coverage ----------------------------------------------------

@bp.route("/coverage/", methods=["GET"])
def coverage_listing():
    """Paginated listing of all published coverage (notes + citations).

    Query params:
      - ``kind=note|citation`` — filter by kind; invalid values ignored
      - ``q=<text>`` — full-text search via websearch_to_tsquery
      - ``page=<int>`` — 1-indexed page; bad/negative input defaults to 1
    """
    from docket.services.query import list_published_coverage
    kind = request.args.get('kind') or None
    if kind not in (None, 'note', 'citation'):
        kind = None
    q = request.args.get('q') or None
    try:
        page = max(1, int(request.args.get('page', 1)))
    except ValueError:
        page = 1
    page_size = 20
    rows, total = list_published_coverage(kind=kind, q=q, page=page, page_size=page_size)
    total_pages = (total + page_size - 1) // page_size
    return render_template(
        "coverage/listing.html",
        entries=rows,
        total=total,
        page=page,
        total_pages=total_pages,
        kind=kind,
        q=q or '',
    )


@bp.route("/coverage.rss", methods=["GET"])
def coverage_rss():
    """RSS 2.0 feed of the last 50 published editorial coverage entries."""
    from docket.services.query import list_published_coverage
    entries, _ = list_published_coverage(page=1, page_size=50)
    xml = render_template("coverage/feed.xml.j2", entries=entries)
    return Response(xml, mimetype='application/rss+xml')


@bp.route("/coverage/<int:coverage_id>", methods=["GET"])
def coverage_permalink(coverage_id: int):
    """Permalink for a published note. 404 for citations or non-published entries.

    Citations link out to the original article; they don't have internal detail
    pages. Notes get a standalone page at /coverage/<id> so they can be linked
    to from external sources.

    Subject hydration is always performed so the subjects footer renders
    the "→ on Item X, Meeting Y" context automatically.
    """
    note = query.get_published_note(coverage_id)
    if note is None:
        abort(404)
    return render_template("coverage/permalink.html", note=note)
