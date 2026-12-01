"""Integration tests: ``youtube_meetings.sync_city`` matches the council's YouTube recordings to meeting rows.

A fake client returns fixed ``YouTubeVideo``s (already filled), so the tests
exercise the matching ladder against a real database: attach to the day's
council row, attach to the day's one committee candidate, pair by duration on
a busy day, create a ``yt-`` row after three days, refuse to create while a
candidate clip has no stored duration, absorb a young ``yt-`` row into a
Granicus clip that arrived later, and write nothing on a dry run. The last
section before the dry run is the by-name attach of plan
``committee-clips-named-or-hidden`` (M3): a recording joins, and a young
``yt-`` row is absorbed by, the clip the city's calendar named for its committee.

Every row above the last section is Birmingham's (migration 040 gives it
``youtube_channel_id``); the last section's rows are Mobile's (plan
``mobile-recordings-from-youtube``, M3: a pre-council recording kept apart from
the council meeting, and the bodies a city brings in). All are dated June 2019 so no other test's rows share a day; Granicus-shaped rows carry
the external id prefix ``m4t-`` and every video id starts ``M4T``, which is what
the cleanup deletes by. ``sync_city`` is imported inside each test so the file
collects before the function exists.

Plan: plans/completed/youtube-council-channel.md (M4).
"""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone

import pytest

from docket.adapters.youtube import YouTubeVideo
from docket.config import DATABASE_URL
from docket.db import db_cursor

pytestmark = pytest.mark.skipif(
    "railway.internal" in DATABASE_URL or "railway.app" in DATABASE_URL,
    reason="Integration tests require local DB; will not run against Railway prod",
)

TODAY = date(2019, 6, 30)


def _published(days_ago: int) -> datetime:
    d = TODAY - timedelta(days=days_ago)
    return datetime(d.year, d.month, d.day, 23, 0, tzinfo=timezone.utc)


def _video(vid: str, title: str, duration_s: int, *, days_ago: int = 10, started_at=None) -> YouTubeVideo:
    return YouTubeVideo(
        video_id=f"M4T{vid}",
        title=title,
        published_at=_published(days_ago),
        duration_s=duration_s,
        started_at=started_at,
        broadcast="none",
    )


class FakeClient:
    def __init__(self, videos):
        self.videos = list(videos)
        self.listed_after = []

    def uploads_playlist_id(self, handle):
        return "UUfake"

    def list_uploads(self, playlist_id, *, published_after=None):
        self.listed_after.append(published_after)
        return list(self.videos)

    def fill_details(self, videos):
        return list(videos)


def _cleanup(bhm: int) -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id = %s AND (external_id LIKE 'm4t-%%' "
            "OR external_id LIKE 'yt-M4T%%' OR external_id LIKE 'cdoc-m4t-%%')",
            (bhm,),
        )
        cur.execute("DELETE FROM meeting_videos WHERE video_id LIKE 'M4T%%'")


@pytest.fixture
def bhm(seeded_birmingham):
    _cleanup(seeded_birmingham)
    yield seeded_birmingham
    _cleanup(seeded_birmingham)


def _row(bhm: int, ext: str, d: date, *, title: str = "Regular City Council Meeting",
         meeting_type: str = "council", type_source: str = "title", duration_s: int | None = None,
         items: int = 0, minutes_url: str | None = None, created_days_ago: int | None = None,
         body_name: str | None = None) -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                     session_kind, body_name, type_source, duration_s, minutes_url,
                                     video_url, source_url)
               VALUES (%s, %s, %s, %s, %s, 'regular', %s, %s, %s, %s, %s, %s) RETURNING id""",
            (bhm, ext, title, d, meeting_type, body_name, type_source, duration_s, minutes_url,
             f"https://bhamal.granicus.com/MediaPlayer.php?clip_id={ext}",
             "https://bhamal.granicus.com/ViewPublisher.php?view_id=2"),
        )
        mid = cur.fetchone()["id"]
        for n in range(items):
            cur.execute(
                "INSERT INTO agenda_items (meeting_id, title, is_consent) VALUES (%s, %s, FALSE)",
                (mid, f"Item {n + 1}"),
            )
        return mid


def _meeting(mid: int) -> dict | None:
    with db_cursor() as cur:
        cur.execute(
            "SELECT id, external_id, title, meeting_type, session_kind, body_name, type_source, is_hidden, "
            "video_url, source_url, duration_s, start_time FROM meetings WHERE id = %s",
            (mid,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def _by_ext(bhm: int, ext: str) -> dict | None:
    with db_cursor() as cur:
        cur.execute("SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s", (bhm, ext))
        row = cur.fetchone()
    return _meeting(row["id"]) if row else None


def _videos_of(mid: int) -> list[tuple[str, bool]]:
    with db_cursor() as cur:
        cur.execute(
            "SELECT video_id, is_primary FROM meeting_videos WHERE meeting_id = %s ORDER BY is_primary DESC, video_id",
            (mid,),
        )
        return [(r["video_id"], r["is_primary"]) for r in cur.fetchall()]


def _count_rows(bhm: int) -> tuple[int, int]:
    with db_cursor() as cur:
        cur.execute(
            "SELECT count(*) AS n FROM meetings WHERE municipality_id = %s "
            "AND (external_id LIKE 'm4t-%%' OR external_id LIKE 'yt-M4T%%')",
            (bhm,),
        )
        meetings = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM meeting_videos WHERE video_id LIKE 'M4T%%'")
        return meetings, cur.fetchone()["n"]


def _sync(videos, **kw):
    from docket.services.youtube_meetings import sync_city

    return sync_city("birmingham", client=FakeClient(videos), since=None, today=TODAY, **kw)


def _actions(report) -> list[str]:
    return [a for _d, a, _detail in report.decisions]


# --- attach -------------------------------------------------------------------


def test_committee_video_attaches_to_the_days_one_bodyless_clip_and_names_it(bhm):
    d = date(2019, 6, 3)  # Monday
    clip = _row(bhm, "m4t-1", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)

    report = _sync([_video("bf1", "Budget and Finance Committee Meeting 6.3.19", 1380)])

    assert _actions(report) == ["attach"]
    assert report.counts["attach"] == 1
    assert clip in report.touched_ids
    assert _videos_of(clip) == [("M4Tbf1", True)]
    row = _meeting(clip)
    assert row["body_name"] == "Budget and Finance Committee"
    assert row["meeting_type"] == "committee"
    assert row["type_source"] == "video"


def test_council_video_attaches_to_the_council_row_and_leaves_its_classification(bhm):
    d = date(2019, 6, 4)  # Tuesday
    council = _row(bhm, "m4t-2", d, duration_s=3000, items=12, minutes_url="https://example.com/m.pdf")
    before = _meeting(council)

    report = _sync([_video("cc1", "Birmingham City Council Meeting 6.4.19", 3100)])

    assert _actions(report) == ["attach"]
    assert _videos_of(council) == [("M4Tcc1", True)]
    after = _meeting(council)
    for key in ("meeting_type", "session_kind", "body_name", "type_source"):
        assert after[key] == before[key]


# --- create and defer -----------------------------------------------------------


def test_committee_of_the_whole_on_an_empty_day_creates_a_yt_row(bhm):
    d = date(2019, 6, 19)  # Wednesday, no rows
    started = datetime(2019, 6, 19, 15, 5, tzinfo=timezone.utc)  # 10:05 in Chicago

    report = _sync([_video("cow", "Committee of the Whole Meeting 6.19.19", 11406, days_ago=10, started_at=started)])

    assert _actions(report) == ["create"]
    row = _by_ext(bhm, "yt-M4Tcow")
    assert row is not None
    assert row["meeting_type"] == "committee"
    assert row["body_name"] == "Committee of the Whole"
    assert row["title"] == "Committee of the Whole Meeting"
    assert row["video_url"] == "https://www.youtube.com/watch?v=M4Tcow"
    assert row["source_url"] == "https://www.youtube.com/watch?v=M4Tcow"
    assert row["duration_s"] == 11406
    assert row["start_time"] == time(10, 5)
    assert _videos_of(row["id"]) == [("M4Tcow", True)]
    assert row["id"] in report.touched_ids


def test_a_video_published_yesterday_is_deferred(bhm):
    report = _sync([_video("cow", "Committee of the Whole Meeting 6.19.19", 11406, days_ago=1)])

    assert _actions(report) == ["defer"]
    assert report.counts["defer"] == 1
    assert _by_ext(bhm, "yt-M4Tcow") is None


def test_a_second_run_of_the_same_listing_changes_nothing(bhm):
    d = date(2019, 6, 3)
    _row(bhm, "m4t-1", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    videos = [
        _video("bf1", "Budget and Finance Committee Meeting 6.3.19", 1380),
        _video("cow", "Committee of the Whole Meeting 6.19.19", 11406),
    ]
    first = _sync(videos)
    assert sorted(_actions(first)) == ["attach", "create"]
    counts = _count_rows(bhm)

    second = _sync(videos)

    assert _actions(second) == ["skip_seen", "skip_seen"]
    assert second.counts["attach"] == 0 and second.counts["create"] == 0
    assert _count_rows(bhm) == counts


# --- busy days -------------------------------------------------------------------


def test_two_bodyless_clips_and_one_video_pair_by_duration_and_list_the_day(bhm):
    d = date(2019, 6, 10)  # Monday
    short = _row(bhm, "m4t-3", d, meeting_type="committee", type_source="schedule_rule", duration_s=360)
    long_ = _row(bhm, "m4t-4", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)

    report = _sync([_video("bf2", "Budget and Finance Committee Meeting 6.10.19", 1380)])

    assert _actions(report) == ["attach", "ambiguous"]
    assert "m4t-3" in report.decisions[-1][2]
    assert _videos_of(long_) == [("M4Tbf2", True)]
    assert _videos_of(short) == []
    assert d in report.ambiguous_days
    assert report.counts["ambiguous"] == 1


def test_zero_item_council_clip_beside_a_council_row_with_items_takes_the_committee_video(bhm):
    d = date(2019, 6, 18)  # Tuesday
    council = _row(bhm, "m4t-5", d, duration_s=4000, items=8)
    clip = _row(bhm, "m4t-6", d, duration_s=1300)

    report = _sync([_video("ps1", "Public Safety Committee Meeting 6.18.19", 1250)])

    assert _actions(report) == ["attach"]
    assert _videos_of(clip) == [("M4Tps1", True)]
    assert _videos_of(council) == []
    row = _meeting(clip)
    assert row["meeting_type"] == "committee"
    assert row["body_name"] == "Public Safety Committee"
    assert row["type_source"] == "video"


def test_the_october_13_shape_creates_two_rows_and_leaves_the_short_clip(bhm):
    d = date(2019, 6, 11)  # Tuesday
    council = _row(bhm, "m4t-7", d, duration_s=1800, items=10)
    clip = _row(bhm, "m4t-8", d, duration_s=300)

    report = _sync([
        _video("ps2", "6.11.19 Public Safety Committee meeting", 2220),
        _video("pz2", "Planning and Zoning Committee Meeting 6.11.19", 1320),
    ])

    assert sorted(_actions(report)) == ["ambiguous", "create", "create"]
    assert _by_ext(bhm, "yt-M4Tps2")["body_name"] == "Public Safety Committee"
    assert _by_ext(bhm, "yt-M4Tpz2")["body_name"] == "Planning and Zoning Committee"
    assert _videos_of(clip) == []
    assert _videos_of(council) == []
    assert _meeting(clip)["meeting_type"] == "council"
    assert d in report.ambiguous_days


def test_a_two_part_group_is_compared_by_its_total(bhm):
    d = date(2019, 6, 24)  # Monday
    # The primary alone (2,400 s) is 1,200 s from the clip against a 900 s
    # allowance; the group's total (3,600 s) pairs.
    clip = _row(bhm, "m4t-9", d, meeting_type="committee", type_source="schedule_rule", duration_s=3600)
    other = _row(bhm, "m4t-10", d, meeting_type="committee", type_source="schedule_rule", duration_s=600)

    report = _sync([
        _video("ap1", "Arts and Parks Committee Meeting 6.24.19 Pt. 1", 1200),
        _video("ap2", "Arts and Parks Committee Meeting 6.24.19 Pt. 2", 2400),
    ])

    assert _actions(report) == ["attach", "ambiguous"]
    assert _videos_of(clip) == [("M4Tap2", True), ("M4Tap1", False)]
    assert _videos_of(other) == []


def test_a_candidate_clip_without_a_duration_blocks_the_day(bhm):
    d = date(2019, 6, 17)  # Monday
    clip = _row(bhm, "m4t-11", d, meeting_type="committee", type_source="schedule_rule", duration_s=None)

    report = _sync([_video("cd1", "Community Development Committee Meeting 6.17.19", 1500)])

    assert _actions(report) == ["no_duration"]
    assert report.counts["no_duration"] == 1
    assert _videos_of(clip) == []
    assert _by_ext(bhm, "yt-M4Tcd1") is None


# --- absorption ------------------------------------------------------------------


def _yt_row(bhm: int, vid: str, d: date, duration_s: int, title: str) -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                     session_kind, body_name, type_source, duration_s, video_url, source_url)
               VALUES (%s, %s, %s, %s, 'committee', 'regular', %s, 'title', %s, %s, %s) RETURNING id""",
            (bhm, f"yt-M4T{vid}", title, d, title.replace(" Meeting", ""), duration_s,
             f"https://www.youtube.com/watch?v=M4T{vid}", f"https://www.youtube.com/watch?v=M4T{vid}"),
        )
        mid = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO meeting_videos (meeting_id, provider, video_id, url, title, clean_title, duration_s, is_primary)
               VALUES (%s, 'youtube', %s, %s, %s, %s, %s, TRUE)""",
            (mid, f"M4T{vid}", f"https://www.youtube.com/watch?v=M4T{vid}", f"{title} {d:%m.%d.%y}", title, duration_s),
        )
        return mid


def test_a_young_yt_row_is_absorbed_by_a_clip_that_arrived_later(bhm):
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "tr1", d, 1400, "Transportation Committee Meeting")
    clip = _row(bhm, "m4t-12", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    listing = [_video("tr1", f"Transportation Committee Meeting {d.month}.{d.day}.19", 1400, days_ago=4)]

    report = _sync(listing)

    assert "absorb" in _actions(report)
    assert report.counts["absorb"] == 1
    assert _meeting(yt) is None
    assert _videos_of(clip) == [("M4Ttr1", True)]
    assert _meeting(clip)["body_name"] == "Transportation Committee"
    assert clip in report.touched_ids


def test_a_yt_row_created_beside_an_unpaired_clip_is_not_absorbed_into_it_next_run(bhm):
    # Review record, severe: the first run pairs one recording, creates a
    # yt- row for the other, and leaves the 600 s clip alone; the next run
    # must not merge that row into the clip it already declined.
    d = TODAY - timedelta(days=8)
    paired = _row(bhm, "m4t-15", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    short = _row(bhm, "m4t-16", d, meeting_type="committee", type_source="schedule_rule", duration_s=600)
    listing = [
        _video("bf2", f"Budget and Finance Committee Meeting {d.month}.{d.day}.19", 1400, days_ago=8),
        _video("cw2", f"Committee of the Whole Meeting {d.month}.{d.day}.19", 3000, days_ago=8),
    ]

    first = _sync(listing)
    second = _sync(listing)

    assert sorted(_actions(first)) == ["ambiguous", "attach", "create"]
    assert "absorb" not in _actions(second)
    assert _videos_of(paired) == [("M4Tbf2", True)]
    assert _videos_of(short) == []
    yt = _by_ext(bhm, "yt-M4Tcw2")
    assert yt is not None and _videos_of(yt["id"]) == [("M4Tcw2", True)]


def _hide(mid: int) -> None:
    with db_cursor() as cur:
        cur.execute("UPDATE meetings SET is_hidden = TRUE, hidden_at = now() WHERE id = %s", (mid,))


def test_a_hidden_clip_never_takes_a_recording(bhm):
    # Review record (second panel), important: a row an admin hid is not an
    # attach target; the recording gets its own visible row instead.
    d = date(2019, 6, 20)
    hidden = _row(bhm, "m4t-17", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    _hide(hidden)

    report = _sync([_video("hd1", "Committee of the Whole Meeting 6.20.19", 1400)])

    assert _actions(report) == ["create"]
    assert _videos_of(hidden) == []
    assert _by_ext(bhm, "yt-M4Thd1") is not None


def test_a_hidden_council_row_is_passed_over_for_the_visible_one(bhm):
    d = date(2019, 6, 4)
    hidden = _row(bhm, "m4t-18", d, duration_s=3600, items=20)
    visible = _row(bhm, "m4t-19", d, duration_s=3500, items=5)
    _hide(hidden)

    report = _sync([_video("hc1", "Birmingham City Council Meeting 6.4.19", 3600)])

    assert _actions(report) == ["attach"]
    assert _videos_of(hidden) == []
    assert _videos_of(visible) == [("M4Thc1", True)]


def test_a_hidden_clip_never_absorbs_a_yt_row(bhm):
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "hd2", d, 1400, "Transportation Committee Meeting")
    clip = _row(bhm, "m4t-20", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    _hide(clip)

    report = _sync([])

    assert "absorb" not in _actions(report)
    assert _meeting(yt) is not None and _videos_of(yt) == [("M4Thd2", True)]


def test_a_yt_row_with_a_transcript_is_hidden_instead_of_deleted(bhm):
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "tr2", d, 1400, "Transportation Committee Meeting")
    clip = _row(bhm, "m4t-13", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    with db_cursor() as cur:
        cur.execute("INSERT INTO transcripts (meeting_id, status) VALUES (%s, 'uploaded')", (yt,))

    report = _sync([])

    assert _actions(report) == ["absorb"]
    row = _meeting(yt)
    assert row is not None and row["is_hidden"] is True
    assert _videos_of(yt) == []
    assert _videos_of(clip) == [("M4Ttr2", True)]


def test_an_absorbed_yt_row_that_is_hidden_carries_the_reason(bhm):
    """Plan committee-clips-named-or-hidden, M4: the admin's hidden page says the row was merged."""
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "tr3", d, 1400, "Transportation Committee Meeting")
    _row(bhm, "m4t-41", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    with db_cursor() as cur:
        cur.execute("INSERT INTO transcripts (meeting_id, status) VALUES (%s, 'uploaded')", (yt,))

    report = _sync([])

    assert _actions(report) == ["absorb"]
    with db_cursor() as cur:
        cur.execute("SELECT is_hidden, hidden_at, hidden_reason FROM meetings WHERE id = %s", (yt,))
        row = cur.fetchone()
    assert row["is_hidden"] is True and row["hidden_at"] is not None
    assert row["hidden_reason"] == "absorbed"


# --- by name (plan committee-clips-named-or-hidden, M3) ---------------------------
#
# A Granicus clip the city's calendar already named is not a candidate of the
# rules above (it has a body name), so before this milestone its recording got
# a ``yt-`` row of its own and the meeting was listed twice.


def _named(bhm: int, ext: str, d: date, duration_s: int | None, *, body_name: str = "Arts and Parks", **kw) -> int:
    kw.setdefault("meeting_type", "committee")
    kw.setdefault("type_source", "calendar")
    return _row(bhm, ext, d, duration_s=duration_s, body_name=body_name, **kw)


def _yt_rows(bhm: int) -> list[str]:
    with db_cursor() as cur:
        cur.execute(
            "SELECT external_id FROM meetings WHERE municipality_id = %s AND external_id LIKE 'yt-M4T%%' "
            "ORDER BY external_id",
            (bhm,),
        )
        return [r["external_id"] for r in cur.fetchall()]


def test_a_committee_recording_joins_the_row_the_calendar_named(bhm):
    d = date(2019, 6, 5)
    # 660 s against 2,640 s is no duration pair: the name alone decides.
    clip = _named(bhm, "m4t-30", d, 660)

    report = _sync([_video("an1", "Arts and Parks Committee Meeting 6.5.19", 2640)])

    assert _actions(report) == ["attach"]
    assert report.decisions[0][2].endswith(" by name")
    assert _videos_of(clip) == [("M4Tan1", True)]
    assert _yt_rows(bhm) == []
    assert clip in report.touched_ids
    row = _meeting(clip)
    # The video rung outranks the calendar: the label is now the recording's own name.
    assert row["type_source"] == "video"
    assert row["body_name"] == "Arts and Parks Committee"


def test_among_several_rows_of_that_name_the_recording_joins_the_one_of_its_length(bhm):
    d = date(2019, 6, 6)
    short = _named(bhm, "m4t-31", d, 660)
    long_ = _named(bhm, "m4t-32", d, 2700)

    report = _sync([_video("an2", "Arts and Parks Committee Meeting 6.6.19", 2640)])

    assert _actions(report) == ["attach"]
    assert report.decisions[0][2].endswith(" by name and duration")
    assert _videos_of(long_) == [("M4Tan2", True)]
    assert _videos_of(short) == []
    assert _yt_rows(bhm) == []


def test_several_rows_of_that_name_and_none_of_its_length_leave_the_recording_to_the_old_rules(bhm):
    d = date(2019, 6, 7)
    a = _named(bhm, "m4t-33", d, 660)
    b = _named(bhm, "m4t-34", d, 700)

    report = _sync([_video("an3", "Arts and Parks Committee Meeting 6.7.19", 2640)])

    assert _actions(report) == ["create"]
    assert _videos_of(a) == [] and _videos_of(b) == []
    assert _yt_rows(bhm) == ["yt-M4Tan3"]


def test_a_row_named_for_another_committee_is_not_taken(bhm):
    d = date(2019, 6, 12)
    clip = _named(bhm, "m4t-35", d, 2700, body_name="Public Safety")

    report = _sync([_video("an4", "Arts and Parks Committee Meeting 6.12.19", 2640)])

    assert _actions(report) == ["create"]
    assert _videos_of(clip) == []


def test_only_a_visible_granicus_committee_row_the_calendar_named_and_no_recording_holds(bhm):
    # Each row differs from the first test's in one fact, on a day of its own.
    by_title = _named(bhm, "m4t-36", date(2019, 6, 13), 2700, type_source="title")
    other_type = _named(bhm, "m4t-37", date(2019, 6, 14), 2700, meeting_type="other")
    yt_shaped = _named(bhm, "yt-M4Tempty", date(2019, 6, 21), 2700)
    holding = _named(bhm, "m4t-38", date(2019, 6, 26), 2700)
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meeting_videos (meeting_id, provider, video_id, url, title, clean_title, duration_s, is_primary)
               VALUES (%s, 'youtube', 'M4Theld', 'https://www.youtube.com/watch?v=M4Theld', 'x', 'x', 2700, TRUE)""",
            (holding,),
        )
    hidden = _named(bhm, "m4t-39", date(2019, 6, 27), 2700)
    _hide(hidden)

    report = _sync([
        _video("an5", "Arts and Parks Committee Meeting 6.13.19", 2640),
        _video("an6", "Arts and Parks Committee Meeting 6.14.19", 2640),
        _video("an7", "Arts and Parks Committee Meeting 6.21.19", 2640, days_ago=5),
        _video("an8", "Arts and Parks Committee Meeting 6.26.19", 2640, days_ago=4),
        _video("an9", "Arts and Parks Committee Meeting 6.27.19", 2640, days_ago=3),
    ])

    assert _actions(report) == ["create"] * 5
    assert _videos_of(by_title) == [] and _videos_of(other_type) == [] and _videos_of(yt_shaped) == []
    assert _videos_of(holding) == [("M4Theld", True)]
    assert _videos_of(hidden) == []


def test_a_row_taken_by_name_is_not_taken_twice_in_one_run(bhm):
    d = date(2019, 6, 28)
    clip = _named(bhm, "m4t-40", d, 2700)

    report = _sync([
        _video("an10", "Arts and Parks Committee Meeting 6.28.19", 2640, days_ago=2),
        _video("an11", "Special Called Arts and Parks Committee Meeting 6.28.19", 900, days_ago=2),
    ])

    assert sorted(_actions(report)) == ["attach", "defer"]
    assert len(_videos_of(clip)) == 1


def test_a_dry_run_by_name_writes_nothing_and_reports_the_attach(bhm):
    d = date(2019, 6, 5)
    clip = _named(bhm, "m4t-30", d, 660)

    report = _sync([_video("an1", "Arts and Parks Committee Meeting 6.5.19", 2640)], dry_run=True)

    assert _actions(report) == ["attach"]
    assert _videos_of(clip) == []
    assert _meeting(clip)["type_source"] == "calendar"


def test_a_young_yt_row_is_absorbed_by_a_later_clip_the_calendar_named_for_its_committee(bhm):
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "ab1", d, 2640, "Arts and Parks Committee Meeting")
    # 660 s against 2,640 s is no duration pair, and a named row is no
    # candidate of the old rule: the name alone decides.
    clip = _named(bhm, "m4t-41", d, 660)

    report = _sync([])

    assert _actions(report) == ["absorb"]
    assert report.decisions[0][2].endswith(" by name")
    assert _meeting(yt) is None
    assert _videos_of(clip) == [("M4Tab1", True)]
    assert clip in report.touched_ids


def test_a_named_clip_that_was_already_there_never_absorbs_by_name(bhm):
    d = TODAY - timedelta(days=5)
    clip = _named(bhm, "m4t-42", d, 660)
    yt = _yt_row(bhm, "ab2", d, 2640, "Arts and Parks Committee Meeting")

    report = _sync([])

    assert "absorb" not in _actions(report)
    assert _meeting(yt) is not None
    assert _videos_of(clip) == []


def test_a_later_clip_named_for_another_committee_never_absorbs_by_name(bhm):
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "ab3", d, 2640, "Arts and Parks Committee Meeting")
    clip = _named(bhm, "m4t-43", d, 2700, body_name="Public Safety")

    report = _sync([])

    assert "absorb" not in _actions(report)
    assert _meeting(yt) is not None
    assert _videos_of(clip) == []


def test_among_several_later_clips_of_that_name_the_yt_row_goes_to_the_one_of_its_length(bhm):
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "ab4", d, 2640, "Arts and Parks Committee Meeting")
    short = _named(bhm, "m4t-44", d, 660)
    long_ = _named(bhm, "m4t-45", d, 2700)

    report = _sync([])

    assert _actions(report) == ["absorb"]
    assert report.decisions[0][2].endswith(" by name and duration")
    assert _meeting(yt) is None
    assert _videos_of(long_) == [("M4Tab4", True)]
    assert _videos_of(short) == []


# The three below were added after the commit that holds the by-name tests
# failing (ef5702a), each for a clause the removal check found no test held.


def test_a_named_row_takes_its_recording_although_a_bodyless_clip_has_no_duration(bhm):
    """Added after the failing-first commit: by name comes before the candidate rules, the blocked day among them."""
    d = date(2019, 6, 5)
    clip = _named(bhm, "m4t-46", d, 660)
    unknown = _row(bhm, "m4t-47", d, meeting_type="committee", type_source="schedule_rule", duration_s=None)

    report = _sync([_video("an12", "Arts and Parks Committee Meeting 6.5.19", 2640)])

    assert _actions(report) == ["attach"]
    assert _videos_of(clip) == [("M4Tan12", True)]
    assert _videos_of(unknown) == []


def test_a_clip_taken_by_name_in_this_run_absorbs_nothing_by_name(bhm):
    """Added after the failing-first commit: absorption by name passes over a row this run attached to.

    The dry run is the half that needs the run's own record of what it
    claimed: nothing was written, so the row still reads as holding no recording.
    """
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "ab5", d, 2640, "Arts and Parks Committee Meeting")
    clip = _named(bhm, "m4t-48", d, 660)
    listing = [_video("ab6", f"Special Called Arts and Parks Committee Meeting {d.month}.{d.day}.19", 900, days_ago=4)]

    assert _actions(_sync(listing, dry_run=True)) == ["attach"]
    report = _sync(listing)

    assert _actions(report) == ["attach"]
    assert _videos_of(clip) == [("M4Tab6", True)]
    assert _meeting(yt) is not None and _videos_of(yt) == [("M4Tab5", True)]


def test_a_yt_row_absorbed_by_name_is_not_offered_to_the_candidates_too(bhm):
    """Added after the failing-first commit: one absorption, into the named clip, with a bodyless clip beside it."""
    d = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "ab7", d, 2640, "Arts and Parks Committee Meeting")
    clip = _named(bhm, "m4t-49", d, 660)
    bodyless = _row(bhm, "m4t-50", d, meeting_type="committee", type_source="schedule_rule", duration_s=2600)

    report = _sync([])

    assert _actions(report) == ["absorb"]
    assert _meeting(yt) is None
    assert _videos_of(clip) == [("M4Tab7", True)]
    assert _videos_of(bodyless) == []


# --- a meeting made from a committee's minutes (debt row D136) ---------------------


def test_a_recording_gets_its_own_row_beside_a_meeting_made_from_the_committees_minutes(bhm):
    """What the pass does today with a `cdoc-` row (plan `mobile-recordings-from-youtube`, M1, for debt row `D136`).

    Such a row is not a named row (its ``type_source`` is ``title``, not
    ``calendar``) and not a candidate (it has a body name), so the recording of
    the same committee and day becomes a ``yt-`` row of its own and stays one:
    the committee is listed twice that day. This states the behaviour; it does
    not say it is right.
    """
    d = date(2019, 6, 11)
    cdoc = _row(bhm, "cdoc-m4t-budget-and-finance-2019-06-11", d, title="Budget and Finance Committee Meeting",
                meeting_type="committee", body_name="Budget and Finance Committee", type_source="title")
    with db_cursor() as cur:  # a row made from minutes has no clip
        cur.execute("UPDATE meetings SET video_url = NULL WHERE id = %s", (cdoc,))
    videos = [_video("bf11", "Budget and Finance Committee Meeting 6.11.19", 2000)]

    report = _sync(videos)

    assert _actions(report) == ["create"]
    assert (report.counts["create"], report.counts["attach"]) == (1, 0)
    assert _videos_of(cdoc) == []
    made = _by_ext(bhm, "yt-M4Tbf11")
    assert made is not None and made["id"] != cdoc
    assert _videos_of(made["id"]) == [("M4Tbf11", True)]

    again = _sync(videos)

    assert _actions(again) == ["skip_seen"]
    assert (again.counts["skip_seen"], again.counts["absorb"]) == (1, 0)
    assert _meeting(cdoc) is not None and _videos_of(cdoc) == []
    assert _by_ext(bhm, "yt-M4Tbf11") is not None


# --- dry run ---------------------------------------------------------------------


def test_dry_run_writes_nothing(bhm):
    d = date(2019, 6, 3)
    clip = _row(bhm, "m4t-1", d, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    yt_day = TODAY - timedelta(days=5)
    yt = _yt_row(bhm, "tr3", yt_day, 1400, "Transportation Committee Meeting")
    _row(bhm, "m4t-14", yt_day, meeting_type="committee", type_source="schedule_rule", duration_s=1500)
    before_counts = _count_rows(bhm)
    before_clip = _meeting(clip)

    report = _sync(
        [
            _video("bf1", "Budget and Finance Committee Meeting 6.3.19", 1380),
            _video("cow", "Committee of the Whole Meeting 6.19.19", 11406),
        ],
        dry_run=True,
    )

    assert sorted(_actions(report)) == ["absorb", "attach", "create"]
    assert _count_rows(bhm) == before_counts
    assert _meeting(clip) == before_clip
    assert _videos_of(clip) == []
    assert _meeting(yt) is not None


def test_no_client_returns_an_empty_report(bhm, caplog):
    from docket.services.youtube_meetings import sync_city

    with caplog.at_level("WARNING"):
        report = sync_city("birmingham", client=None, since=None, today=TODAY)
    assert report.decisions == [] and report.touched_ids == []
    assert any("YOUTUBE_API_KEY" in r.getMessage() for r in caplog.records)


# --- a pre-council recording, and the bodies a city brings in ----------------------
# (plan `mobile-recordings-from-youtube`, M3)
#
# These rows are Mobile's: numeric-looking ids under the same ``m4t-`` prefix,
# the title "City Council Meeting", no stored length, three agenda items, as the
# city's CivicClerk portal gives them. The fixture gives Mobile a channel id and
# no other ``youtube_`` key, whatever a migration has given it, and puts the
# city's metadata back afterwards; a test that needs a list sets it with
# ``_mobile_meta``.

COUNCIL_TITLE = "City of Mobile City Council Meeting June 4, 2019"
PRE_TITLE = "Mobile City Pre-Council Meeting, June 4, 2019"
JUNE_4 = date(2019, 6, 4)


def _mobile_meta(**keys) -> None:
    with db_cursor() as cur:
        cur.execute("UPDATE municipalities SET metadata = metadata || %s::jsonb WHERE slug = 'mobile'",
                    (json.dumps(keys),))


@pytest.fixture
def mobile():
    with db_cursor() as cur:
        cur.execute("SELECT id, metadata FROM municipalities WHERE slug = 'mobile'")
        row = cur.fetchone()
    city, before = row["id"], dict(row["metadata"] or {})
    _cleanup(city)
    plain = {k: v for k, v in before.items() if not k.startswith("youtube_")}
    with db_cursor() as cur:
        cur.execute("UPDATE municipalities SET metadata = %s::jsonb WHERE id = %s",
                    (json.dumps({**plain, "youtube_channel_id": "UCfake"}), city))
    yield city
    _cleanup(city)
    with db_cursor() as cur:
        cur.execute("UPDATE municipalities SET metadata = %s::jsonb WHERE id = %s", (json.dumps(before), city))


def _city_row(city: int, ext: str, d: date, *, title: str = "City Council Meeting", session_kind: str = "regular",
              items: int = 3, duration_s: int | None = None, minutes_url: str | None = None) -> int:
    """A row the city's own system listed: no clip address, and no length unless given."""
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                     session_kind, type_source, duration_s, minutes_url, source_url)
               VALUES (%s, %s, %s, %s, 'council', %s, 'title', %s, %s, %s) RETURNING id""",
            (city, ext, title, d, session_kind, duration_s, minutes_url,
             "https://mobileal.portal.civicclerk.com/"),
        )
        mid = cur.fetchone()["id"]
        for n in range(items):
            cur.execute(
                "INSERT INTO agenda_items (meeting_id, title, is_consent) VALUES (%s, %s, FALSE)",
                (mid, f"Item {n + 1}"),
            )
        return mid


def _work_session_row(city: int, ext: str, d: date, **kw) -> int:
    """A work session the city's own system listed. Its minutes link keeps
    ``_committee_candidates`` from taking it for a mistitled committee clip."""
    kw.setdefault("minutes_url", "https://example.com/ws.pdf")
    return _city_row(city, ext, d, title="Pre-Council Work Session", session_kind="work_session", items=0, **kw)


def _yt_council_row(city: int, vid: str, d: date, duration_s: int, title: str, session_kind: str) -> int:
    """A ``yt-`` row of the council's, holding its recording, as an earlier run made it."""
    url = f"https://www.youtube.com/watch?v=M4T{vid}"
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                     session_kind, type_source, duration_s, video_url, source_url)
               VALUES (%s, %s, %s, %s, 'council', %s, 'title', %s, %s, %s) RETURNING id""",
            (city, f"yt-M4T{vid}", title, d, session_kind, duration_s, url, url),
        )
        mid = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO meeting_videos (meeting_id, provider, video_id, url, title, clean_title, duration_s, is_primary)
               VALUES (%s, 'youtube', %s, %s, %s, %s, %s, TRUE)""",
            (mid, f"M4T{vid}", url, f"{title} {d:%B} {d.day}, {d.year}", title, duration_s),
        )
        return mid


def _sync_mobile(videos, **kw):
    from docket.services.youtube_meetings import sync_city

    return sync_city("mobile", client=FakeClient(videos), since=None, today=TODAY, **kw)


def _the_two(*, pre_days_ago: int = 10) -> list[YouTubeVideo]:
    return [_video("mcc", COUNCIL_TITLE, 3742), _video("mpc", PRE_TITLE, 3319, days_ago=pre_days_ago)]


def test_a_pre_council_recording_becomes_a_work_session_row_beside_the_council_meeting(mobile):
    from docket.adapters._helpers import label_for

    council = _city_row(mobile, "m4t-1101", JUNE_4)

    report = _sync_mobile(_the_two())

    assert sorted(_actions(report)) == ["attach", "create"]
    assert _videos_of(council) == [("M4Tmcc", True)]
    after = _meeting(council)
    assert (after["meeting_type"], after["session_kind"], after["body_name"]) == ("council", "regular", None)
    made = _by_ext(mobile, "yt-M4Tmpc")
    assert made is not None
    assert made["title"] == "Mobile City Pre-Council Meeting"
    assert (made["meeting_type"], made["session_kind"], made["body_name"]) == ("council", "work_session", None)
    assert made["duration_s"] == 3319
    assert _videos_of(made["id"]) == [("M4Tmpc", True)]
    assert label_for(made["meeting_type"], made["session_kind"], made["body_name"], made["title"],
                     cancelled=False) == "Council work session"


def test_a_second_pass_over_the_council_and_pre_council_recordings_writes_nothing(mobile):
    _city_row(mobile, "m4t-1101", JUNE_4)
    _sync_mobile(_the_two())
    counts = _count_rows(mobile)

    again = _sync_mobile(_the_two())

    assert _actions(again) == ["skip_seen", "skip_seen"]
    assert _count_rows(mobile) == counts


def test_a_pre_council_recording_published_yesterday_waits_in_a_city_with_no_list(mobile):
    council = _city_row(mobile, "m4t-1101", JUNE_4)

    report = _sync_mobile(_the_two(pre_days_ago=1))

    assert sorted(_actions(report)) == ["attach", "defer"]
    assert _videos_of(council) == [("M4Tmcc", True)]
    assert _yt_rows(mobile) == []


def test_a_city_that_lists_work_sessions_gets_the_pre_council_row_at_once(mobile):
    _mobile_meta(youtube_create_at_once=["work_session"])
    council = _city_row(mobile, "m4t-1101", JUNE_4)

    report = _sync_mobile(_the_two(pre_days_ago=1))

    assert sorted(_actions(report)) == ["attach", "create"]
    assert report.counts["defer"] == 0
    assert _videos_of(council) == [("M4Tmcc", True)]
    made = _by_ext(mobile, "yt-M4Tmpc")
    assert made is not None and made["session_kind"] == "work_session"


def test_a_regular_council_recording_still_waits_in_a_city_that_lists_work_sessions(mobile):
    _mobile_meta(youtube_create_at_once=["work_session"])

    report = _sync_mobile([_video("mc11", "City of Mobile City Council Meeting June 11, 2019", 3742, days_ago=1)])

    assert _actions(report) == ["defer"]
    assert _yt_rows(mobile) == []


def test_the_list_is_of_session_kinds_and_only_a_council_recording_is_hastened(mobile):
    """Written by M3's session: the list holds any ``session_kind``, and a
    committee's recording of a listed kind waits as before."""
    _mobile_meta(youtube_create_at_once=["regular"])

    report = _sync_mobile([
        _video("mc11", "City of Mobile City Council Meeting June 11, 2019", 3742, days_ago=1),
        _video("mf11", "Finance Committee Meeting, June 11, 2019", 2000, days_ago=1),
    ])

    assert sorted(_actions(report)) == ["create", "defer"]
    assert _yt_rows(mobile) == ["yt-M4Tmc11"]


def test_a_council_recording_passes_over_a_pre_council_row_of_its_length(mobile):
    # 3,742 s and 3,319 s differ by 423 s, within a quarter of the longer (935 s):
    # by length alone the recording is the ``yt-`` row's.
    council = _city_row(mobile, "m4t-1101", JUNE_4)
    pre = _yt_council_row(mobile, "mpc", JUNE_4, 3319, "Mobile City Pre-Council Meeting", "work_session")

    report = _sync_mobile([_video("mcc", COUNCIL_TITLE, 3742)])

    assert _actions(report) == ["attach"]
    assert _videos_of(council) == [("M4Tmcc", True)]
    assert _videos_of(pre) == [("M4Tmpc", True)]


def test_a_pre_council_recording_joins_the_work_session_the_city_listed(mobile):
    council = _city_row(mobile, "m4t-1101", JUNE_4)
    ws = _work_session_row(mobile, "m4t-ws", JUNE_4)

    report = _sync_mobile(_the_two())

    assert _actions(report) == ["attach", "attach"]
    assert _videos_of(council) == [("M4Tmcc", True)]
    assert _videos_of(ws) == [("M4Tmpc", True)]
    assert _yt_rows(mobile) == []
    assert _meeting(council)["session_kind"] == "regular"
    assert _meeting(ws)["session_kind"] == "work_session"


def test_a_pre_council_recording_that_meets_two_work_session_rows_is_stored_nowhere(mobile):
    council = _city_row(mobile, "m4t-1101", JUNE_4)
    ws1 = _work_session_row(mobile, "m4t-ws1", JUNE_4)
    ws2 = _work_session_row(mobile, "m4t-ws2", JUNE_4)

    report = _sync_mobile(_the_two())

    assert sorted(_actions(report)) == ["ambiguous", "attach"]
    assert (report.counts["ambiguous"], report.counts["create"]) == (1, 0)
    assert JUNE_4 in report.ambiguous_days
    detail = next(text for _d, action, text in report.decisions if action == "ambiguous")
    assert "M4Tmpc" in detail and "m4t-ws1" in detail and "m4t-ws2" in detail
    assert _videos_of(council) == [("M4Tmcc", True)]
    assert _videos_of(ws1) == [] and _videos_of(ws2) == []
    assert _yt_rows(mobile) == []


def test_a_work_session_row_that_holds_a_recording_is_not_offered_another(mobile):
    """Written by M3's session: a pre-council recording looks only at
    work-session rows that hold no YouTube recording."""
    _city_row(mobile, "m4t-1101", JUNE_4)
    pre = _yt_council_row(mobile, "mpc", JUNE_4, 3319, "Mobile City Pre-Council Meeting", "work_session")

    report = _sync_mobile([_video("mpm", "City of Mobile City Council Pre-Meeting June 4, 2019", 1200)])

    assert _actions(report) == ["create"]
    assert _videos_of(pre) == [("M4Tmpc", True)]
    assert _yt_rows(mobile) == ["yt-M4Tmpc", "yt-M4Tmpm"]


def test_a_work_session_row_taken_in_this_run_is_not_taken_twice(mobile):
    """Written by M3's session: two pre-council recordings of one day, titled
    apart, and one work-session row; the first in the listing's order has it."""
    _city_row(mobile, "m4t-1101", JUNE_4)
    ws = _work_session_row(mobile, "m4t-ws", JUNE_4)

    report = _sync_mobile([
        _video("mpm", "City of Mobile City Council Pre-Meeting June 4, 2019", 1200),
        _video("mpc", PRE_TITLE, 3319),
    ])

    assert sorted(_actions(report)) == ["attach", "create"]
    assert _videos_of(ws) == [("M4Tmpm", True)]
    assert _yt_rows(mobile) == ["yt-M4Tmpc"]


def test_a_pre_council_row_is_not_absorbed_by_a_council_row_that_arrived_later(mobile):
    d = TODAY - timedelta(days=5)
    pre = _yt_council_row(mobile, "mpc", d, 3319, "Mobile City Pre-Council Meeting", "work_session")
    council = _city_row(mobile, "m4t-1102", d, duration_s=3400)

    report = _sync_mobile([])

    assert "absorb" not in _actions(report)
    assert _meeting(pre) is not None and _videos_of(pre) == [("M4Tmpc", True)]
    assert _videos_of(council) == []


def test_a_work_session_row_that_arrived_later_absorbs_no_council_recording(mobile):
    """Written by M3's session, the other half of the rule: a ``yt-`` row of a
    regular council recording is not moved into a work-session row."""
    d = TODAY - timedelta(days=5)
    yt = _yt_council_row(mobile, "mcc", d, 3742, "City of Mobile City Council Meeting", "regular")
    ws = _work_session_row(mobile, "m4t-ws", d, duration_s=3400)

    report = _sync_mobile([])

    assert "absorb" not in _actions(report)
    assert _meeting(yt) is not None and _videos_of(yt) == [("M4Tmcc", True)]
    assert _videos_of(ws) == []


OTHER_BODIES = [
    ("mpl", "City of Mobile Planning Commission Meeting June 6, 2019", 4000),
    ("mfc", "Finance Committee Meeting, June 4, 2019", 2000),
]


def test_a_city_that_lists_its_bodies_leaves_the_others_out_and_says_so(mobile):
    _mobile_meta(youtube_meeting_types=["council"])
    council = _city_row(mobile, "m4t-1101", JUNE_4)

    report = _sync_mobile([_video(*v) for v in OTHER_BODIES] + [_video("mcc", COUNCIL_TITLE, 3742)])

    assert sorted(_actions(report)) == ["attach", "left_out", "left_out"]
    assert (report.counts["left_out"], report.counts["create"]) == (2, 0)
    left = sorted((d, text) for d, action, text in report.decisions if action == "left_out")
    assert [d for d, _ in left] == [JUNE_4, date(2019, 6, 6)]
    assert left[0][1].startswith("M4Tmfc ") and left[0][1].endswith(": committee is not brought in for this city")
    assert left[1][1].startswith("M4Tmpl ") and left[1][1].endswith(": planning is not brought in for this city")
    assert _videos_of(council) == [("M4Tmcc", True)]
    assert _yt_rows(mobile) == []
    assert _count_rows(mobile) == (1, 1)


@pytest.mark.parametrize("listed", [None, []], ids=["no key", "an empty list"])
def test_a_city_with_no_list_of_bodies_brings_in_every_one(mobile, listed):
    if listed is not None:
        _mobile_meta(youtube_meeting_types=listed)

    report = _sync_mobile([_video(*v) for v in OTHER_BODIES])

    assert _actions(report) == ["create", "create"]
    assert _yt_rows(mobile) == ["yt-M4Tmfc", "yt-M4Tmpl"]


def test_left_out_is_the_last_action_a_report_counts():
    from docket.services.youtube_meetings import ACTIONS, SyncReport

    assert ACTIONS[-1] == "left_out"
    assert SyncReport().counts["left_out"] == 0


# The two below were added after the commit that holds the tests above failing
# (dc5723f), each for a clause the removal check found no test held.


def test_a_pre_council_recording_with_no_row_is_blocked_like_any_council_recording(mobile):
    """Added after the failing-first commit: with no work-session row the
    recording goes to ``create_or_defer`` with the day's ``blocked`` value."""
    clip = _row(mobile, "m4t-1103", JUNE_4, meeting_type="committee", type_source="schedule_rule", duration_s=None)

    report = _sync_mobile([_video("mpc", PRE_TITLE, 3319)])

    assert _actions(report) == ["no_duration"]
    assert _videos_of(clip) == []
    assert _yt_rows(mobile) == []


def test_a_work_session_row_a_pre_council_recording_took_is_no_committees_candidate(mobile):
    """Added after the failing-first commit: a work-session row with no agenda
    items and no minutes link, beside a council row with items, is a candidate
    of the committee rules; once the pre-council recording has it, the day's
    one committee recording does not join it too."""
    _city_row(mobile, "m4t-1101", JUNE_4)
    ws = _work_session_row(mobile, "m4t-ws", JUNE_4, minutes_url=None, duration_s=2000)

    report = _sync_mobile([_video("mpc", PRE_TITLE, 3319), _video("mfc", "Finance Committee Meeting, June 4, 2019", 2000)])

    assert sorted(_actions(report)) == ["attach", "create"]
    assert _videos_of(ws) == [("M4Tmpc", True)]
    assert _yt_rows(mobile) == ["yt-M4Tmfc"]
