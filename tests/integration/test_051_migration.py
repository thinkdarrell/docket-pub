"""Verify migration 051: Mobile's YouTube channel, the bodies it brings in, the kinds created at once, and whose channel it is.

Pattern: tests/integration/test_049_migration.py. Plan `mobile-recordings-from-youtube`, M4.
The migration module and the runner's list are read inside the test functions, so the file
collects before the migration exists.

The up merges four keys into Mobile's metadata and the down removes them; no other key of
Mobile's and no key of another city's is touched by either.
"""
import importlib
import json

import pytest
from docket.config import DATABASE_URL
from docket.db import db, db_cursor
from docket.migrations import runner

pytestmark = pytest.mark.skipif(
    any(h in DATABASE_URL for h in ("railway.internal", "railway.app", "rlwy.net")),
    reason="Migration test must not run against Railway prod.",
)

MODULE = "docket.migrations.051_mobile_youtube_channel"
VERSION = 51

# What the up gives Mobile. The channel id is the one the city's livestream page links.
KEYS = {
    "youtube_channel_id": "UCdLrEwf3ewSNmCNm21fVfNg",
    "youtube_meeting_types": ["council"],
    "youtube_create_at_once": ["work_session"],
    "youtube_channel_owner": "city",
}
BIRMINGHAM_CHANNEL = "UCxKV8MgjDbqw9PMGTsF_NUw"


def _metadata(slug: str) -> dict:
    with db_cursor() as cur:
        cur.execute("SELECT metadata FROM municipalities WHERE slug = %s", (slug,))
        return dict(cur.fetchone()["metadata"] or {})


def _set_metadata(slug: str, metadata: dict) -> None:
    with db_cursor() as cur:
        cur.execute("UPDATE municipalities SET metadata = %s::jsonb WHERE slug = %s", (json.dumps(metadata), slug))


@pytest.fixture
def applied_051():
    """Every migration applied before the test and again after it."""
    with db() as conn:
        runner.apply_migrations(conn)
    yield
    with db() as conn:
        runner.apply_migrations(conn)


def test_051_mobile_has_its_channel_and_birmingham_keeps_its_own(applied_051):
    versions = [int(m.rsplit(".", 1)[-1].split("_")[0]) for m in runner.MIGRATIONS]
    assert MODULE in runner.MIGRATIONS and versions == sorted(versions)
    with db() as conn:
        assert VERSION in runner.applied_versions(conn)

    mobile = _metadata("mobile")
    assert {key: mobile.get(key) for key in KEYS} == KEYS
    # The keys Mobile had are still there.
    assert mobile["county"] == "Mobile County" and mobile["council_type"] == "Mayor-council"

    birmingham = _metadata("birmingham")
    assert birmingham["youtube_channel_id"] == BIRMINGHAM_CHANNEL
    # Birmingham has no list and no owner: it brings in every body, waits three days, and its
    # channel is the council's.
    for key in ("youtube_meeting_types", "youtube_create_at_once", "youtube_channel_owner"):
        assert key not in birmingham, key
    # No other city gained a channel.
    with db_cursor() as cur:
        cur.execute("SELECT slug FROM municipalities WHERE metadata ? 'youtube_channel_id' ORDER BY slug")
        assert [r["slug"] for r in cur.fetchall()] == ["birmingham", "mobile"]


def test_051_the_up_run_twice_leaves_one_value_of_each(applied_051):
    before_mobile, before_birmingham = _metadata("mobile"), _metadata("birmingham")
    # A value already stored under one of the keys is replaced, not kept beside the new one.
    _set_metadata("mobile", {**before_mobile, "youtube_meeting_types": ["council", "committee"]})
    try:
        with db_cursor() as cur:
            cur.execute(importlib.import_module(MODULE).SQL_UP)
        assert _metadata("mobile") == before_mobile
        with db_cursor() as cur:
            cur.execute(importlib.import_module(MODULE).SQL_UP)
        assert _metadata("mobile") == before_mobile
        assert _metadata("birmingham") == before_birmingham
    finally:
        _set_metadata("mobile", before_mobile)


def test_051_down_removes_the_four_keys_and_leaves_the_rest(applied_051):
    assert MODULE in runner.MIGRATIONS
    before_mobile, before_birmingham = _metadata("mobile"), _metadata("birmingham")
    rest = {key: value for key, value in before_mobile.items() if key not in KEYS}
    assert rest, "Mobile's metadata holds keys of its own"
    try:
        with db() as conn:
            runner.rollback_migration(conn, VERSION)
        with db() as conn:
            assert VERSION not in runner.applied_versions(conn)
        assert _metadata("mobile") == rest
        assert _metadata("birmingham") == before_birmingham
        # The down is harmless to repeat.
        with db_cursor() as cur:
            cur.execute(importlib.import_module(MODULE).SQL_DOWN)
        assert _metadata("mobile") == rest

        with db() as conn:
            runner.apply_migrations(conn)
        assert _metadata("mobile") == before_mobile
        assert _metadata("birmingham") == before_birmingham
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
        _set_metadata("mobile", before_mobile)
