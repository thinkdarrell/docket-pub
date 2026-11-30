"""The site shows a meeting's YouTube recordings and every source host (M5).

The meeting page reads ``query.videos_for_meeting`` (the row's
``meeting_videos``, primary first) as ``recordings``: a row whose
``video_url`` is not on YouTube gains a "Watch on YouTube" rail link, a row
with more than one recording lists the others as "Part N" links, and a row
named by the ladder's ``video`` rung says "The council's YouTube recording
names it." with a link to the recording. ``briefing.city_provenance`` gains
``source_hosts``, every distinct host of the city's non-hidden rows of the
last 180 days, most rows first, which the footer and the sources paragraph
print joined by " and ".

Pattern: ``client`` from ``tests/web/conftest.py``; rows seeded directly
with an ``external_id`` prefix and deleted after (``meeting_videos`` rows go
with them by cascade). Runs in the web tier against the throwaway database.

Plan: plans/completed/youtube-council-channel.md (M5).

The last section's rows are Mobile's (plan `mobile-recordings-from-youtube`,
M4): the channel is named by its owner, ``youtube_channel_owner`` in the
city's metadata, "city" for Mobile and "council" for a city without the key.
"""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest

from docket.db import db
from tests.support import briefing_seed

PREFIX = "ytrec-"
CLIP = "Regular City Council Meeting"
GRANICUS_SOURCE = "https://bhamal.granicus.com/ViewPublisher.php?view_id=2"
GRANICUS_PLAYER = "https://bhamal.granicus.com/MediaPlayer.php?view_id=2&clip_id=2018"


def _watch(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def _city_id(cur, slug: str) -> int:
    cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
    row = cur.fetchone()
    assert row is not None, f"city must be seeded: {slug}"
    return row[0]


def _meeting(cur, city_id: int, ext: str, title: str, meeting_date: date, *, meeting_type: str = "council",
             body_name: str | None = None, type_source: str = "title", video_url: str | None = None,
             source_url: str | None = None, session_kind: str = "regular") -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                 session_kind, body_name, type_source, video_url, source_url)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
        (city_id, PREFIX + ext, title, meeting_date, meeting_type, session_kind, body_name, type_source,
         video_url, source_url),
    )
    return cur.fetchone()[0]


def _video(cur, meeting_id: int, video_id: str, title: str, clean: str, duration_s: int, *,
           primary: bool) -> None:
    cur.execute(
        """INSERT INTO meeting_videos (meeting_id, provider, video_id, url, title, clean_title,
                                       duration_s, is_primary)
           VALUES (%s, 'youtube', %s, %s, %s, %s, %s, %s)""",
        (meeting_id, PREFIX + video_id, _watch(PREFIX + video_id), title, clean, duration_s, primary),
    )


def _cleanup(cur) -> None:
    cur.execute("DELETE FROM meetings WHERE external_id LIKE %s", (PREFIX + "%",))


@pytest.fixture
def rows():
    """Four Birmingham rows of the last month, two hosts among them."""
    today = date.today()
    with db() as conn, conn.cursor() as cur:
        _cleanup(cur)
        bhm = _city_id(cur, "birmingham")
        attached = _meeting(cur, bhm, "2018", CLIP, today - timedelta(days=12), meeting_type="committee",
                            body_name="Budget and Finance Committee", type_source="video",
                            video_url=GRANICUS_PLAYER, source_url=GRANICUS_SOURCE)
        _video(cur, attached, "gjv", "Budget and Finance Committee Meeting 9.28.26",
               "Budget and Finance Committee Meeting", 1380, primary=True)
        parts = _meeting(cur, bhm, "2019", "Public Safety Committee Meeting", today - timedelta(days=11),
                         meeting_type="committee", body_name="Public Safety Committee",
                         video_url=GRANICUS_PLAYER, source_url=GRANICUS_SOURCE)
        _video(cur, parts, "pt2", "Public Safety Committee Meeting 2.10.26 Pt. 2",
               "Public Safety Committee Meeting", 1800, primary=True)
        _video(cur, parts, "pt1", "Public Safety Committee Meeting 2.10.26 Pt. 1",
               "Public Safety Committee Meeting", 300, primary=False)
        yt = _meeting(cur, bhm, "yt-cotw", "Committee of the Whole Meeting", today - timedelta(days=10),
                      meeting_type="committee", body_name="Committee of the Whole",
                      video_url=_watch(PREFIX + "cotw"), source_url=_watch(PREFIX + "cotw"))
        _video(cur, yt, "cotw", "Committee of the Whole Meeting 9.30.26", "Committee of the Whole Meeting",
               11400, primary=True)
        plain = _meeting(cur, bhm, "2020", CLIP, today - timedelta(days=9),
                         video_url=GRANICUS_PLAYER, source_url=GRANICUS_SOURCE)
        conn.commit()
    briefing_seed.clear_caches()
    try:
        yield {"attached": attached, "parts": parts, "yt": yt, "plain": plain}
    finally:
        with db() as conn, conn.cursor() as cur:
            _cleanup(cur)
            conn.commit()
        briefing_seed.clear_caches()


def _get(client, path: str) -> str:
    resp = client.get(path)
    assert resp.status_code == 200, (path, resp.status_code)
    return resp.get_data(as_text=True)


def _sources(html: str) -> str:
    """The meeting page's source-links section."""
    start = html.index('<section class="mtg-sources">')
    return html[start:html.index("</section>", start)]


def test_videos_for_meeting_lists_primary_first(rows):
    from docket.services import query

    videos = query.videos_for_meeting(rows["parts"])
    assert [v["video_id"] for v in videos] == [PREFIX + "pt2", PREFIX + "pt1"]
    assert videos[0]["is_primary"] is True
    assert videos[0]["provider"] == "youtube"
    assert videos[0]["url"] == _watch(PREFIX + "pt2")
    assert videos[0]["duration_s"] == 1800
    assert [v["part"] for v in videos] == [2, 1]
    assert query.videos_for_meeting(rows["plain"]) == []


def test_granicus_row_with_a_youtube_recording_shows_both_links(client, rows):
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['attached']}/"))
    assert "Granicus player" in rail
    assert ">Watch on YouTube</div>" in rail
    assert "council channel" in rail
    assert f'href="{_watch(PREFIX + "gjv")}"' in rail


def test_yt_row_shows_one_watch_link(client, rows):
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['yt']}/"))
    assert "Watch on YouTube" not in rail
    assert rail.count(">Watch video</div>") == 1
    assert "YouTube (council channel)" in rail


def test_row_without_recordings_is_unchanged(client, rows):
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['plain']}/"))
    assert "Watch on YouTube" not in rail
    assert "Part " not in rail


def test_other_recordings_are_listed_as_parts(client, rows):
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['parts']}/"))
    assert f'href="{_watch(PREFIX + "pt1")}"' in rail
    assert ">Part 1</a>" in rail
    assert ">Part 2</a>" not in rail


def test_video_rung_row_names_the_recording_as_its_source(client, rows):
    html = _get(client, f"/al/birmingham/meetings/{rows['attached']}/")
    assert "The council's YouTube recording names it." in html
    provenance = html[html.index('class="t-meta meeting-provenance"'):]
    provenance = provenance[:provenance.index("</p>")]
    assert f'href="{_watch(PREFIX + "gjv")}"' in provenance


def test_city_provenance_lists_every_recent_host_most_rows_first(rows):
    from docket.services import briefing

    prov = briefing.city_provenance(rows_city_id())
    hosts = [h["host"] for h in prov["source_hosts"]]
    assert hosts[:2] == ["bhamal.granicus.com", "www.youtube.com"]
    assert prov["source_host"] == "bhamal.granicus.com"
    youtube = prov["source_hosts"][1]
    assert youtube["source_url"] == _watch(PREFIX + "cotw")
    assert youtube["rows"] >= 1


def test_footer_and_sources_name_both_hosts(client, rows):
    html = _get(client, f"/al/birmingham/meetings/{rows['plain']}/")
    assert "Source</span><div>bhamal.granicus.com and www.youtube.com · public domain</div>" in html
    assert ('The records on this page come from <a class="page-sources-host" '
            f'href="{GRANICUS_SOURCE}" rel="external noopener">bhamal.granicus.com</a> and '
            f'<a class="page-sources-host" href="{_watch(PREFIX + "cotw")}" '
            'rel="external noopener">www.youtube.com</a>.') in html


def test_source_health_lists_both_hosts(client, rows):
    html = _get(client, "/al/birmingham/source-health/")
    assert f'href="{GRANICUS_SOURCE}"' in html
    assert ">bhamal.granicus.com</a>" in html
    assert ">www.youtube.com</a>" in html


def rows_city_id() -> int:
    with db() as conn, conn.cursor() as cur:
        return _city_id(cur, "birmingham")


def test_yt_row_provenance_names_the_youtube_channel_not_the_archive(client, rows):
    # Review record, severe: a YouTube-only row's title comes from the
    # council's channel; the page must not say the city's archive listed it.
    html = _get(client, f"/al/birmingham/meetings/{rows['yt']}/")
    provenance = html[html.index('class="t-meta meeting-provenance"'):]
    provenance = provenance[:provenance.index("</p>")]
    assert "The city's archive" not in provenance
    assert "The council's YouTube channel titles this recording “Committee of the Whole Meeting”." in provenance


def test_archived_row_with_a_manifest_title_names_no_title_source(client):
    # Review record (second panel), important: a 2023 Boutwell row's title
    # came from the operator's manifest, not the channel or the archive, so
    # the page names neither as its source.
    with db() as conn, conn.cursor() as cur:
        bhm = _city_id(cur, "birmingham")
        mid = _meeting(cur, bhm, "yt-boutwell", CLIP, date(2023, 3, 7),
                       video_url=_watch("zSAn_DKfBJY"), source_url=_watch("zSAn_DKfBJY"))
        conn.commit()
    try:
        html = _get(client, f"/al/birmingham/meetings/{mid}/")
        assert "meeting-provenance" not in html
    finally:
        with db() as conn, conn.cursor() as cur:
            _cleanup(cur)
            conn.commit()


# A clip's sound on the meeting page (plan `silent-granicus-says-so`, M4).

def _sound(ext: str, duration_s: float, silent_s: float, spans: str) -> None:
    """A sound row for the fixture meeting whose external id is PREFIX + ext."""
    with db() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO granicus_clip_sound (meeting_id, granicus_clip_id, method_version, duration_s,
                                                silent_s, silent_spans, measured_at)
               SELECT id, external_id, 1, %s, %s, %s::jsonb, '2026-11-18 02:30:00+00'
                 FROM meetings WHERE external_id = %s""",
            (duration_s, silent_s, spans, PREFIX + ext),
        )
        assert cur.rowcount == 1
        conn.commit()


def test_a_silent_clip_with_a_youtube_recording_puts_youtube_first_and_says_no_sound(client, rows):
    _sound("2018", 2516.0, 2516.0, "[[0, 2516]]")
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['attached']}/"))
    assert '<div class="t-meta">Granicus player · no sound</div>' in rail
    assert rail.index(">Watch on YouTube</div>") < rail.index(">Watch video</div>")
    assert rail.count(">Watch on YouTube</div>") == 1 and rail.count(">Watch video</div>") == 1
    # The date is Chicago's: the row was measured at 02:30 UTC on the 18th.
    granicus = rail[rail.index(f'href="{GRANICUS_PLAYER.replace("&", "&amp;")}"'):]
    granicus = granicus[:granicus.index("</a>")]
    assert 'title="Measured by docket.pub on 2026-11-17"' in granicus
    assert ">Watch video</div>" in granicus
    youtube = rail[rail.index(f'href="{_watch(PREFIX + "gjv")}"'):]
    assert "Measured by" not in youtube[:youtube.index("</a>")]


def test_a_partly_silent_clip_says_how_many_minutes_have_no_sound(client, rows):
    _sound("2018", 6019.0, 2719.0, "[[0, 60], [120, 180], [240, 720], [780, 2040], [5160, 6019]]")
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['attached']}/"))
    assert '<div class="t-meta">Granicus player · no sound for 45 of 100 minutes</div>' in rail
    assert rail.index(">Watch on YouTube</div>") < rail.index(">Watch video</div>")


def test_a_clip_silent_for_five_minutes_leaves_the_links_as_they_were(client, rows):
    unmeasured = _sources(_get(client, f"/al/birmingham/meetings/{rows['attached']}/"))
    _sound("2018", 6019.0, 300.0, "[[0, 300]]")
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['attached']}/"))
    assert "no sound" not in rail
    assert "Measured by" not in rail
    assert rail.index(">Watch video</div>") < rail.index(">Watch on YouTube</div>")
    assert rail == unmeasured, "a row with no note changes nothing in the section"

    # Nor does a row on a meeting whose own video is not a Granicus player
    # page: the note is about the Granicus clip, and this page links to none.
    own_video = _sources(_get(client, f"/al/birmingham/meetings/{rows['yt']}/"))
    _sound("yt-cotw", 2516.0, 2516.0, "[[0, 2516]]")
    assert _sources(_get(client, f"/al/birmingham/meetings/{rows['yt']}/")) == own_video
    assert "Measured by" not in own_video and "no sound" not in own_video


def test_a_silent_clip_without_a_youtube_recording_says_no_sound_and_prints_no_youtube_link(client, rows):
    _sound("2020", 2516.0, 2516.0, "[[0, 2516]]")
    rail = _sources(_get(client, f"/al/birmingham/meetings/{rows['plain']}/"))
    assert '<div class="t-meta">Granicus player · no sound</div>' in rail
    assert 'title="Measured by docket.pub on 2026-11-17"' in rail
    assert "Watch on YouTube" not in rail
    assert rail.count(">Watch video</div>") == 1


# The channel is named by its owner (plan `mobile-recordings-from-youtube`, M4).
# Mobile's recordings are on the city's channel, not the council's. The rows
# are shaped like Mobile's: a CivicClerk council row with no video of its own
# and a recording the YouTube pass attached, the pre-council row the pass
# created, and a council row a recording's title named.

CIVICCLERK_SOURCE = "https://mobileal.portal.civicclerk.com/event/1095/overview"


@pytest.fixture
def mobile_rows():
    """Three Mobile rows of the last month; the city's metadata says the channel is the city's.

    The fixture sets ``youtube_channel_owner`` itself and puts the city's
    metadata back, so the page's wording is tested apart from the migration
    that gives Mobile the key.
    """
    today = date.today()
    with db() as conn, conn.cursor() as cur:
        _cleanup(cur)
        mobile = _city_id(cur, "mobile")
        cur.execute("SELECT metadata FROM municipalities WHERE id = %s", (mobile,))
        before = dict(cur.fetchone()[0] or {})
        cur.execute("UPDATE municipalities SET metadata = %s::jsonb WHERE id = %s",
                    (json.dumps({**before, "youtube_channel_owner": "city"}), mobile))
        council = _meeting(cur, mobile, "m-1095", "City Council Meeting", today - timedelta(days=12),
                           source_url=CIVICCLERK_SOURCE)
        _video(cur, council, "mcc", "City of Mobile City Council Meeting November 24, 2026",
               "City of Mobile City Council Meeting", 3742, primary=True)
        pre = _meeting(cur, mobile, "yt-mpc", "Mobile City Pre-Council Meeting", today - timedelta(days=12),
                       session_kind="work_session", video_url=_watch(PREFIX + "mpc"),
                       source_url=_watch(PREFIX + "mpc"))
        _video(cur, pre, "mpc", "Mobile City Pre-Council Meeting, November 24, 2026",
               "Mobile City Pre-Council Meeting", 3319, primary=True)
        named = _meeting(cur, mobile, "m-1096", "City Council Meeting", today - timedelta(days=5),
                         session_kind="special", type_source="video", source_url=CIVICCLERK_SOURCE)
        _video(cur, named, "msp", "Mobile City Council Special Meeting November 17, 2026",
               "Mobile City Council Special Meeting", 487, primary=True)
        conn.commit()
    briefing_seed.clear_caches()
    try:
        yield {"council": council, "pre": pre, "named": named, "city_id": mobile, "metadata": before}
    finally:
        with db() as conn, conn.cursor() as cur:
            _cleanup(cur)
            cur.execute("UPDATE municipalities SET metadata = %s::jsonb WHERE id = %s",
                        (json.dumps(before), mobile))
            conn.commit()
        briefing_seed.clear_caches()


def _provenance(html: str) -> str:
    """The meeting page's provenance paragraph."""
    paragraph = html[html.index('class="t-meta meeting-provenance"'):]
    return paragraph[:paragraph.index("</p>")]


def test_a_mobile_council_row_with_a_recording_says_watch_on_youtube_city_channel(client, mobile_rows):
    html = _get(client, f"/al/mobile/meetings/{mobile_rows['council']}/")
    rail = _sources(html)
    assert rail.count(">Watch on YouTube</div>") == 1
    assert '<div class="rail-link-label">Watch on YouTube</div><div class="t-meta">city channel</div>' in rail
    assert f'href="{_watch(PREFIX + "mcc")}"' in rail
    # The row has no video of its own, so there is no second link.
    assert ">Watch video</div>" not in rail
    assert "council channel" not in html


def test_a_mobile_pre_council_row_is_a_work_session_the_citys_channel_titles(client, mobile_rows):
    html = _get(client, f"/al/mobile/meetings/{mobile_rows['pre']}/")
    assert '<h1 class="hero-title t-display">Council work session</h1>' in html
    assert ("The city's YouTube channel titles this recording “Mobile City Pre-Council Meeting”."
            in _provenance(html))
    rail = _sources(html)
    # The row's own video and its source are both the recording: each link names the channel.
    assert rail.count("YouTube (city channel)") == 2
    assert rail.count(">Watch video</div>") == 1 and "Watch on YouTube" not in rail
    assert "council channel" not in html
    assert "The council's YouTube" not in html


def test_a_mobile_row_a_recording_named_says_the_citys_recording_names_it(client, mobile_rows):
    """The session's own case: the plan lists the string and no test of it."""
    html = _get(client, f"/al/mobile/meetings/{mobile_rows['named']}/")
    assert '<h1 class="hero-title t-display">Special called council meeting</h1>' in html
    provenance = _provenance(html)
    assert " The city's YouTube recording names it." in provenance
    assert f'href="{_watch(PREFIX + "msp")}"' in provenance
    assert "The council's YouTube" not in html and "council channel" not in html


@pytest.mark.parametrize("owner", [None, "council", "mayor", "City", ["city"]])
def test_an_owner_that_is_not_city_reads_as_the_council(client, mobile_rows, owner):
    """The session's own case: one owner is known, ``city``; a city without the key, or with any
    other value under it, has its channel named the council's, as every page did before the key."""
    metadata = {k: v for k, v in mobile_rows["metadata"].items() if k != "youtube_channel_owner"}
    if owner is not None:
        metadata["youtube_channel_owner"] = owner
    with db() as conn, conn.cursor() as cur:
        cur.execute("UPDATE municipalities SET metadata = %s::jsonb WHERE id = %s",
                    (json.dumps(metadata), mobile_rows["city_id"]))
        conn.commit()

    rail = _sources(_get(client, f"/al/mobile/meetings/{mobile_rows['council']}/"))
    assert '<div class="rail-link-label">Watch on YouTube</div><div class="t-meta">council channel</div>' in rail
    html = _get(client, f"/al/mobile/meetings/{mobile_rows['pre']}/")
    assert ("The council's YouTube channel titles this recording “Mobile City Pre-Council Meeting”."
            in _provenance(html))
    assert _sources(html).count("YouTube (council channel)") == 2
    assert " The council's YouTube recording names it." in _provenance(
        _get(client, f"/al/mobile/meetings/{mobile_rows['named']}/"))
    assert "city channel" not in html and "The city's YouTube" not in html
