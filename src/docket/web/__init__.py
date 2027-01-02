"""Flask application factory."""

from __future__ import annotations

import os
from datetime import timezone as _tz
from pathlib import Path

from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from docket.blog.types import Post
from docket.config import (
    ADMIN_EMAIL,
    BLOG_AUTHORS_YAML,
    BLOG_CONTENT_ROOT,
    BLOG_PREVIEW_TOKEN,
    FLASK_ENV,
    HOW_IT_WORKS_ROOT,
    SECRET_KEY,
)
from docket.services import how_it_works as _how_it_works
from docket.services import query as _query


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    # Railway terminates TLS at its edge proxy and forwards plain HTTP to the
    # container with X-Forwarded-Proto: https. ProxyFix promotes that header
    # into the WSGI environ so request.scheme / request.url_root render as
    # https://. Without this the Atom feed self/entry <id> + <link> tags
    # serialise as http://docket.pub/... (readers chase the redirect but the
    # canonical URLs are wrong).
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    # A static file's address carries a short hash of its bytes (?v=...), so
    # a browser holding last week's stylesheet asks for this week's after a
    # deploy that changed it. Static files are served with a four-hour
    # max-age, and without this a returning reader sees new markup under old
    # styles until that runs out (seen on production on 2026-11-23, twice).
    import hashlib as _hashlib
    import os as _os

    _static_versions: dict[tuple[str, float], str] = {}

    @app.url_defaults
    def _version_static(endpoint, values):
        if endpoint != "static" or "v" in values or not values.get("filename"):
            return
        path = _os.path.join(app.static_folder, values["filename"])
        try:
            key = (path, _os.path.getmtime(path))
        except OSError:
            return  # no such file: the address is left as written
        version = _static_versions.get(key)
        if version is None:
            with open(path, "rb") as fh:
                version = _hashlib.sha1(fh.read()).hexdigest()[:10]
            _static_versions[key] = version
        values["v"] = version

    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["ADMIN_EMAIL"] = ADMIN_EMAIL

    # E6 — SMART_BREVITY_UI feature flag. Defaults to false. Set to "true"
    # in Railway env vars to flip v3 card rendering on. The dispatcher
    # itself (partials/smart_brevity_card.html) only fires when this flag
    # is true AND A8 has exposed the v3 columns on AgendaItem (already
    # done as of commit ab48fa2). Flag-off path is byte-identical to
    # current production v2 rendering.
    #
    # ``.strip().lower()`` is defensive against ``" TRUE\n"`` or similar
    # values from the Railway dashboard. Only the literal string "true"
    # (case-insensitive, whitespace-trimmed) enables v3 — "1", "yes",
    # "True ", etc. all evaluate to false except "True".
    app.config["SMART_BREVITY_UI"] = (
        os.environ.get("SMART_BREVITY_UI", "").strip().lower() == "true"
    )

    # Spec 2026-10-05 ship gate: the public "Minutes vs. Video" block stays off until
    # >= 70% of material candidates are approved; the operator flips this by hand.
    app.config["MINUTES_VS_VIDEO_UI"] = (
        os.environ.get("MINUTES_VS_VIDEO_UI", "").strip().lower() == "true"
    )

    # Production cookie security
    if FLASK_ENV != "development":
        app.config["SESSION_COOKIE_SECURE"] = True
        app.config["SESSION_COOKIE_HTTPONLY"] = True
        app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # Register Jinja filters (order_badges, etc.)
    from . import filters

    filters.register(app)

    # to_utc: normalize a datetime to UTC for RSS pubDate rendering.
    # psycopg returns datetimes in the Postgres server TimeZone; locally that
    # may be America/Chicago, making the hardcoded "+0000" suffix wrong.
    # This filter normalises naive datetimes (assumed UTC) and aware datetimes
    # (astimezone conversion) so the strftime always produces correct UTC output.
    def _to_utc(dt):
        if dt is None:
            return None
        if dt.tzinfo is None:
            return dt.replace(tzinfo=_tz.utc)
        return dt.astimezone(_tz.utc)

    app.jinja_env.filters['to_utc'] = _to_utc

    # Source-anchor URL safety: ``is_url_safe`` resolves the domain
    # allowlist lazily through :func:`source_security.get_allowlist`
    # (TTL-cached, 10-minute refresh from ``municipalities.adapter_config``).
    # Replaces the previous eager build at app-init that required a
    # Railway redeploy whenever a new municipality was added. The admin
    # endpoint ``POST /admin/source-security/refresh`` invalidates the
    # cache for instant onboarding.
    from docket.services import video_links
    from docket.web import source_security

    app.jinja_env.globals["is_source_url_safe"] = source_security.is_url_safe
    # ``is_minutes_viewer_url`` is the stricter question: may the minutes
    # page viewer fetch this address (https, on the allowlist, and of a
    # form every URL reader agrees on).
    app.jinja_env.globals["is_minutes_viewer_url"] = source_security.is_viewer_url
    # ``video_link`` builds a link into a meeting's video (YouTube at a
    # second, or the Granicus chapter). Only the source-anchor partial calls
    # it; every other template is handed a finished ``VideoLink`` by its
    # service.
    app.jinja_env.globals["video_link"] = video_links.link_for
    # ``vote_label`` and ``vote_tone`` own what a page prints for a vote's
    # result and how it colours it: the declaration a minutes reader stored
    # when the row has one, the stored result otherwise. The meeting, item and
    # member templates call them and decide neither.
    from docket.models.vote import not_the_adoption, role_label, vote_label, vote_tone

    app.jinja_env.globals["vote_label"] = vote_label
    app.jinja_env.globals["vote_tone"] = vote_tone
    # ``role_label`` and ``not_the_adoption`` own what a page prints of the part
    # a vote played for its item (``votes.vote_role``, Birmingham's passage
    # reader's): the role line before the result, and the item page's sentence
    # under a prevailing vote that was not the adoption (plan
    # `birmingham-vote-rematch`, M3). A vote with no role prints neither.
    app.jinja_env.globals["role_label"] = role_label
    app.jinja_env.globals["not_the_adoption"] = not_the_adoption
    # ``no_vote_line`` owns what the item page prints for an item with no vote
    # whose own documents say why (``agenda_items.no_vote_reason``): the
    # sentence, and which of the meeting's documents says it, so that the page
    # links that one (plan `birmingham-vote-rematch`, M6).
    from docket.models.no_vote import no_vote_line

    app.jinja_env.globals["no_vote_line"] = no_vote_line

    # ``today`` — re-evaluated per request so templates can flag meetings
    # as upcoming via ``{% if meeting.meeting_date >= today %}``. Used by
    # the meeting / item cards and the Vote Result block's no-vote branch
    # to distinguish "meeting hasn't happened yet" from "couldn't match a
    # vote." Context-processor (not jinja_env.globals) so each request
    # sees the current date — globals are bound at app-init only.
    #
    # Anchored to America/Chicago because every docket.pub city
    # (Birmingham, Mobile, Montgomery, Hoover, Homewood, Vestavia
    # Hills) is in Central Time. A naive `date.today()` would read
    # UTC on Railway, so an actively-running 7pm CT meeting (01:00
    # UTC next day) would slip from "Upcoming" to "couldn't match a
    # vote" exactly at 7pm CT — the worst possible moment.
    # If we add cities outside Central, change to a per-request
    # lookup keyed off the municipality's timezone.
    from datetime import datetime as _datetime
    from zoneinfo import ZoneInfo as _ZoneInfo

    _LOCAL_TZ = _ZoneInfo("America/Chicago")

    @app.context_processor
    def _inject_today():
        return {"today": _datetime.now(_LOCAL_TZ).date()}

    # ``is_upcoming(meeting)`` — Jinja global (not a context processor) so it
    # is bound once at app-init and available in every template.  A global is
    # the right primitive here: the function is stateless and pure (it reads
    # the clock internally when ``now`` is omitted), so there's no need for a
    # per-request injection.
    #
    # The wrapper handles BOTH shapes that templates encounter:
    #   • Meeting / RawMeeting dataclasses  → attribute access
    #   • psycopg dict rows                 → key access (what list_upcoming_meetings returns)
    # Passing ``None`` (empty rail state) returns False without raising.
    from docket.services.meeting_time import is_upcoming as _is_upcoming_impl

    def _is_upcoming_template(meeting) -> bool:
        """Jinja wrapper that accepts either a Meeting/RawMeeting object or a
        dict row (psycopg returns row mappings, models return dataclasses)."""
        if meeting is None:
            return False
        if hasattr(meeting, "meeting_date"):
            md = meeting.meeting_date
            st = getattr(meeting, "start_time", None)
        else:
            md = meeting.get("meeting_date")
            st = meeting.get("start_time")
        return _is_upcoming_impl(md, st)

    app.jinja_env.globals["is_upcoming"] = _is_upcoming_template

    # ``meeting_label(meeting)`` — the display label a reader sees in place of
    # the clip name: the four classification columns and the title go through
    # ``adapters._helpers.label_for`` (plans/completed/meeting-types-name-the-body.md, M5).
    # Accepts a Meeting or a row dict. A value outside MEETING_TYPES (a row
    # without the columns, an older fixture) falls back to the title itself:
    # source or silence, never a label the row does not support.
    from docket.adapters._helpers import MEETING_TYPES, SESSION_KINDS, label_for

    def _meeting_label_template(meeting) -> str:
        if meeting is None:
            return ""
        if isinstance(meeting, dict):
            get = meeting.get
        else:
            def get(key, default=None):
                return getattr(meeting, key, default)
        title = get("title") or ""
        meeting_type = get("meeting_type")
        if meeting_type not in MEETING_TYPES:
            return title
        return label_for(
            meeting_type,
            get("session_kind") or "regular",
            get("body_name"),
            title,
            cancelled=_query.is_cancelled_title(title),
        )

    app.jinja_env.globals["meeting_label"] = _meeting_label_template
    app.jinja_env.globals["MEETING_TYPES"] = MEETING_TYPES
    app.jinja_env.globals["SESSION_KINDS"] = SESSION_KINDS

    # The "How it works" explainers (plan ``how-it-works-explainer``, M2):
    # every city directory under HOW_IT_WORKS_ROOT that holds an
    # ``explainer.yaml`` is read and validated once, here, and kept by slug.
    # Deliberately not wrapped in try/except: an explainer that quotes words
    # its source does not hold must stop the application from starting, with
    # the ``ExplainerError`` naming the file and the key, and must never
    # become an empty page.
    app.config["HOW_IT_WORKS"] = _how_it_works.load_explainers(Path(HOW_IT_WORKS_ROOT))

    # ``has_how_it_works(slug)``: whether that city has an explainer, so the
    # shared footer partial links the page only where it exists.
    def _has_how_it_works(slug) -> bool:
        return slug in app.config["HOW_IT_WORKS"]

    app.jinja_env.globals["has_how_it_works"] = _has_how_it_works

    # Register blueprints
    from docket.web.admin import bp as admin_bp
    from docket.web.admin_badge_review import bp as admin_badge_review_bp
    from docket.web.auth import bp as auth_bp
    from docket.web.blog import bp as blog_bp
    from docket.web.blog import init_blog_state
    from docket.web.public import bp as public_bp

    app.config["BLOG_CONTENT_ROOT"] = BLOG_CONTENT_ROOT
    app.config["BLOG_PREVIEW_TOKEN"] = BLOG_PREVIEW_TOKEN
    # Reads the posts. If the database does not answer (tooling without one,
    # or a database slow to answer within the web process's limits), the
    # process starts with an empty BlogState, logs the error, and a later
    # request to a blog address reads the posts again (docket.web.blog).
    init_blog_state(
        app,
        content_root=Path(BLOG_CONTENT_ROOT),
        authors_yaml=Path(BLOG_AUTHORS_YAML),
    )

    # Single source of truth for a post's canonical URL — used by templates,
    # OG tags, canonical link, Atom feed. Avoids hand-coding /al/<city>/blog
    # vs /blog/<slug> at every callsite. See spec §4 "Canonical URL helper".
    def _post_url(post: "Post") -> str:
        if post.city == "_shared":
            return f"/blog/{post.slug}"
        return f"/al/{post.city}/blog/{post.slug}"

    app.jinja_env.globals["post_url"] = _post_url
    app.register_blueprint(blog_bp)

    app.register_blueprint(public_bp)
    from docket.web.crawlers import bp as crawlers_bp
    app.register_blueprint(crawlers_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(admin_badge_review_bp)
    from docket.web import csrf as _csrf
    from docket.web.admin_transcripts import bp as admin_transcripts_bp
    _csrf.register(app)
    app.register_blueprint(admin_transcripts_bp)

    # Strict-Transport-Security: pin browsers to HTTPS once they've successfully
    # connected. 1 year (31536000s). includeSubDomains is intentionally omitted
    # until www.docket.pub is also Railway-served with its own cert; otherwise
    # browsers would force-upgrade www to HTTPS and fail to connect.
    if FLASK_ENV != "development":
        @app.after_request
        def _add_hsts(response):
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000"
            )
            return response

    # P5 task B4 — custom error templates. Both inherit base.html so the
    # masthead + footer + typography from P1 render even on error pages,
    # which is friendlier than Flask's bare default error responses.
    @app.errorhandler(404)
    def _not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def _server_error(e):
        return render_template("errors/500.html"), 500

    return app
