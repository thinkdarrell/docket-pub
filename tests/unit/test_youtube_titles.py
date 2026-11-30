"""Tests for the pure half of docket.services.youtube_meetings: titles and grouping.

The titles are the council channel's own, from the streams listing captured on
2026-10-24 (the inventory in the plan's Artifacts and Notes section). The
inventory is the contract: a new title shape is a new case here.

The symbols under test are imported inside each test, so the file collects
and reads as failing, not as a collection error, before the module exists.

Plan: plans/completed/youtube-council-channel.md (M1).
"""

import collections
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

TODAY = date(2026, 10, 24)

# The two channel listings saved on 2026-11-30 (plan `mobile-recordings-from-youtube`):
# a line is ``<video id>|<seconds or NA>|<title>``. Every count over them is
# taken as of the day they were saved.
LISTINGS = Path(__file__).resolve().parents[1] / "fixtures" / "youtube_channels"
LISTING_DAY = date(2026, 11, 30)


def _video(video_id, title, duration_s, *, broadcast="none"):
    from docket.adapters.youtube import YouTubeVideo

    return YouTubeVideo(
        video_id=video_id,
        title=title,
        published_at=datetime(2026, 10, 14, 1, 0, tzinfo=timezone.utc),
        duration_s=duration_s,
        started_at=None,
        broadcast=broadcast,
    )


class TestParseTitle:
    @pytest.mark.parametrize(
        "title, meeting_date, clean, part",
        [
            ("Committee of the Whole Meeting 9.30.26", date(2026, 9, 30), "Committee of the Whole Meeting", None),
            ("Committee of the Whole Meeting 2.18.26", date(2026, 2, 18), "Committee of the Whole Meeting", None),
            ("10.13.26 Public Safety Committee meeting", date(2026, 10, 13), "Public Safety Committee meeting", None),
            ("Community Development Committee Meeting 8.03.26", date(2026, 8, 3), "Community Development Committee Meeting", None),
            ("Community Development Committee Meeting 10.5.26", date(2026, 10, 5), "Community Development Committee Meeting", None),
            ("Arts and Parks Committee Meeting 8.17.26 Pt. 1", date(2026, 8, 17), "Arts and Parks Committee Meeting", 1),
            ("Arts and Parks Committee Meeting 8.17.26 Pt. 2", date(2026, 8, 17), "Arts and Parks Committee Meeting", 2),
            ("Birmingham City Council Meeting Part 2 12.23.24", date(2024, 12, 23), "Birmingham City Council Meeting", 2),
            ("Planning and Zoning Committee Meeting 4.14.26 Pt. 1", date(2026, 4, 14), "Planning and Zoning Committee Meeting", 1),
            ("Special Called Community Development Committee Meeting 9.8.26 Pt. 1", date(2026, 9, 8), "Special Called Community Development Committee Meeting", 1),
            ("Budget & Finance Committee Meeting 6.22.26", date(2026, 6, 22), "Budget & Finance Committee Meeting", None),
            ("Budget and Finance Committee Meeting 9.28.26", date(2026, 9, 28), "Budget and Finance Committee Meeting", None),
            ("Birmingham City Council Meeting 10.13.26", date(2026, 10, 13), "Birmingham City Council Meeting", None),
            ("Birmingham City Council Meeting 10.20.26", date(2026, 10, 20), "Birmingham City Council Meeting", None),
            ("Administration and Governmental Affairs Meeting 1.9.24", date(2024, 1, 9), "Administration and Governmental Affairs Meeting", None),
            ("Committee of the Whole Meeting 9/30/2026", date(2026, 9, 30), "Committee of the Whole Meeting", None),
        ],
    )
    def test_meeting_titles(self, title, meeting_date, clean, part):
        from docket.services.youtube_meetings import ParsedTitle, parse_title

        assert parse_title(title, today=TODAY) == ParsedTitle(meeting_date, clean, part)

    def test_slash_and_ampersand_survive_and_classify_as_committee(self):
        from docket.adapters._helpers import classify_title
        from docket.services.youtube_meetings import parse_title

        parsed = parse_title(
            "Committee of the Whole/Administration & Governmental Affairs Committee Meeting 3.12.26",
            today=TODAY,
        )
        assert parsed.meeting_date == date(2026, 3, 12)
        assert parsed.clean_title == "Committee of the Whole/Administration & Governmental Affairs Committee Meeting"
        assert classify_title(parsed.clean_title).meeting_type == "committee"

    @pytest.mark.parametrize(
        "title",
        [
            "Council Highlights: September 29 Edition",
            "SYSTEM TEST",
            "Test Stream",
            "Birmingham City Council Week Ahead Tease: 11/7 - 11/11",
            "D7 WENONAH PARADE  2025",
            "Your City Budget, Simplified",
            # a date but no meeting word
            "Juneteenth Parade 6.19.26",
            # a meeting word and a date but a rejected word
            "Council Meeting Recap 10.13.26",
            "Council Highlights 10.13.26 Edition",
            "Council Meeting Test 10.13.26",
        ],
    )
    def test_non_meetings_are_rejected(self, title):
        from docket.services.youtube_meetings import parse_title

        assert parse_title(title, today=TODAY) is None

    @pytest.mark.parametrize(
        "title",
        [
            "Council Meeting 12.31.07",  # before 2008
            "Council Meeting 10.26.26",  # after tomorrow
            "Council Meeting 13.40.26",  # no such date
        ],
    )
    def test_out_of_range_or_impossible_dates_are_rejected(self, title):
        from docket.services.youtube_meetings import parse_title

        assert parse_title(title, today=TODAY) is None

    def test_tomorrow_is_accepted(self):
        from docket.services.youtube_meetings import parse_title

        assert parse_title("Council Meeting 10.25.26", today=TODAY).meeting_date == date(2026, 10, 25)


class TestBodyKey:
    def test_ampersand_and_and_share_a_key(self):
        from docket.services.youtube_meetings import body_key, parse_title

        a = parse_title("Budget & Finance Committee Meeting 6.22.26", today=TODAY).clean_title
        b = parse_title("Budget and Finance Committee Meeting 6.8.26", today=TODAY).clean_title
        assert body_key(a) == body_key(b)
        assert body_key(a) == "budgetandfinancecommitteemeeting"

    def test_special_called_and_joint_are_ignored(self):
        from docket.services.youtube_meetings import body_key

        assert body_key("Special Called Community Development Committee Meeting") == body_key(
            "Community Development Committee Meeting"
        )
        assert body_key("Joint Public Safety Committee Meeting") == body_key("Public Safety Committee Meeting")

    def test_case_and_punctuation_are_ignored(self):
        from docket.services.youtube_meetings import body_key

        assert body_key("Public Safety Committee meeting") == body_key("Public Safety Committee Meeting")


class TestCleanTitle:
    def test_removes_date_and_part(self):
        from docket.services.youtube_meetings import clean_title

        assert clean_title("Public Safety Committee Meeting 2.10.26 Pt. 2") == "Public Safety Committee Meeting"
        assert clean_title("Council Meeting - 10.13.26") == "Council Meeting"


class TestGroupVideos:
    def test_test_streams_fold_into_the_one_real_council_recording(self):
        from docket.services.youtube_meetings import group_videos

        title = "Birmingham City Council Meeting 10.13.26"
        videos = [_video(f"short{i}", title, d) for i, d in enumerate([0, 30, 60, 120, 90, 299])]
        videos.append(_video("ara-4Ve6XCU", title, 1800))
        groups = group_videos(videos)
        assert len(groups) == 1
        cand = groups[0]
        assert cand.meeting_date == date(2026, 10, 13)
        assert cand.clean_title == "Birmingham City Council Meeting"
        assert cand.primary.video_id == "ara-4Ve6XCU"
        assert cand.others == []
        assert cand.classification.meeting_type == "council"

    def test_parts_fold_with_the_longest_as_primary(self):
        from docket.services.youtube_meetings import group_videos

        groups = group_videos(
            [
                _video("clN1E49-fyg", "Public Safety Committee Meeting 2.10.26 Pt. 1", 300),
                _video("2Gni3U6ODyM", "Public Safety Committee Meeting 2.10.26 Pt. 2", 1800),
            ]
        )
        assert len(groups) == 1
        cand = groups[0]
        assert cand.primary.video_id == "2Gni3U6ODyM"
        assert [v.video_id for v in cand.others] == ["clN1E49-fyg"]
        assert cand.total_duration_s == 2100
        assert cand.classification.meeting_type == "committee"
        assert cand.classification.body_name == "Public Safety Committee"

    def test_two_bodies_on_one_day_stay_apart(self):
        from docket.services.youtube_meetings import group_videos

        groups = group_videos(
            [
                _video("rJ6PPd2MDTE", "10.13.26 Public Safety Committee meeting", 2220),
                _video("pRNunlGGr5A", "Planning and Zoning Committee Meeting 10.13.26", 1320),
                _video("ara-4Ve6XCU", "Birmingham City Council Meeting 10.13.26", 1800),
            ]
        )
        assert sorted(c.primary.video_id for c in groups) == ["ara-4Ve6XCU", "pRNunlGGr5A", "rJ6PPd2MDTE"]

    def test_ampersand_variant_groups_with_and(self):
        from docket.services.youtube_meetings import group_videos

        groups = group_videos(
            [
                _video("a", "Budget & Finance Committee Meeting 6.22.26", 2280),
                _video("b", "Budget and Finance Committee Meeting 6.22.26", 600),
            ]
        )
        assert len(groups) == 1
        assert groups[0].primary.video_id == "a"

    def test_live_upcoming_unknown_duration_and_non_meetings_are_dropped(self):
        from docket.services.youtube_meetings import group_videos

        groups = group_videos(
            [
                _video("live", "Committee of the Whole Meeting 10.21.26", 4000, broadcast="live"),
                _video("up", "Public Safety Committee Meeting 10.27.26", 0, broadcast="upcoming"),
                _video("nodur", "Arts and Parks Committee Meeting 9.21.26", None),
                _video("hl", "Council Highlights: September 29 Edition", 600),
            ]
        )
        assert groups == []

    def test_committee_of_the_whole_is_named(self):
        from docket.services.youtube_meetings import group_videos

        (cand,) = group_videos([_video("6Cocqqq95Ew", "Committee of the Whole Meeting 9.30.26", 11406)])
        assert cand.classification.meeting_type == "committee"
        assert cand.classification.body_name == "Committee of the Whole"
        assert cand.total_duration_s == 11406

    def test_meeting_titled_uploads_it_cannot_read_are_reported_not_silently_dropped(self):
        # Review record, minor: a meeting-worded recording with no readable
        # date, or with no known duration, is handed back with its reason.
        from docket.services.youtube_meetings import group_videos

        dropped = []
        groups = group_videos(
            [
                _video("hyph", "Committee of the Whole Meeting 9-30-26", 11400),
                _video("nodate", "Public Safety Committee Meeting", 3600),
                _video("nodur", "Budget and Finance Committee Meeting 9.28.26", None),
                _video("promo", "City Council Highlights 9.30.26", 600),
                _video("short", "Birmingham City Council Meeting 10.13.26", 30),
                _video("live", "Birmingham City Council Meeting 10.13.26", None, broadcast="live"),
            ],
            today=TODAY,
            dropped=dropped,
        )
        assert groups == []
        assert [(v.video_id, reason) for v, reason in dropped] == [
            ("hyph", "no readable date"),
            ("nodate", "no readable date"),
            ("nodur", "no known duration"),
        ]

    def test_a_special_called_stream_is_its_own_group_beside_the_regular_one(self):
        # Review record (second panel), important: a same-day special-called
        # council stream must not fold into the regular meeting as a part.
        from docket.services.youtube_meetings import group_videos

        groups = group_videos(
            [
                _video("reg", "Birmingham City Council Meeting 9.29.26", 7200),
                _video("spc", "Special Called Birmingham City Council Meeting 9.29.26", 900),
            ],
            today=TODAY,
        )
        assert sorted((g.primary.video_id, [v.video_id for v in g.others], g.classification.session_kind)
                      for g in groups) == [("reg", [], "regular"), ("spc", [], "special")]

    def test_numbered_parts_still_fold_across_a_special_called_prefix(self):
        from docket.services.youtube_meetings import group_videos

        (cand,) = group_videos(
            [
                _video("p1", "Special Called Community Development Committee Meeting 9.8.26 Pt. 1", 1200),
                _video("p2", "Community Development Committee Meeting 9.8.26 Pt. 2", 2400),
            ],
            today=TODAY,
        )
        assert cand.primary.video_id == "p2"
        assert [v.video_id for v in cand.others] == ["p1"]


# --- plan `mobile-recordings-from-youtube`, M2: the date written out or spaced ---


def _listing(name):
    """The saved listing as ``YouTubeVideo`` values, in the listing's order."""
    from docket.adapters.youtube import YouTubeVideo

    videos = []
    for line in (LISTINGS / name).read_text(encoding="utf-8").splitlines():
        video_id, seconds, title = line.split("|", 2)
        videos.append(
            YouTubeVideo(
                video_id=video_id,
                title=title,
                published_at=datetime(2026, 11, 1, 1, 0, tzinfo=timezone.utc),
                duration_s=None if seconds == "NA" else int(float(seconds)),
                started_at=None,
                broadcast="none",
            )
        )
    return videos


def _shapes(videos):
    """How many titles ``parse_title`` reads, by the pattern that found the date."""
    from docket.services import youtube_meetings as ym

    names = {ym._DATE_TOKEN: "dotted", ym._WORD_DATE: "spelled", ym._SPACED_DATE: "spaced"}
    shapes = collections.Counter()
    for video in videos:
        if ym.parse_title(video.title, today=LISTING_DAY) is not None:
            shapes[names[ym._find_date(video.title)[0].re]] += 1
    return dict(shapes)


def _classes(groups):
    return dict(
        collections.Counter(f"{g.classification.meeting_type}/{g.classification.session_kind}" for g in groups)
    )


def _no_readable_date(dropped):
    return sum(1 for _, reason in dropped if reason == "no readable date")


class TestSavedListings:
    def test_mobile_titles_read(self):
        videos = _listing("mobile_2026-11-30.txt")
        assert len(videos) == 1724
        assert _shapes(videos) == {"spelled": 1392, "dotted": 4}

    def test_mobile_groups(self):
        from docket.services.youtube_meetings import group_videos

        dropped = []
        groups = group_videos(_listing("mobile_2026-11-30.txt"), today=LISTING_DAY, dropped=dropped)
        assert len(groups) == 1345
        assert _classes(groups) == {
            "council/regular": 559,
            "council/work_session": 323,
            "council/special": 5,
            "planning/regular": 210,
            "board/regular": 142,
            "committee/regular": 98,
            "other/regular": 8,
        }
        assert _no_readable_date(dropped) == 13

    def test_mobile_titles_that_become_work_sessions(self):
        from docket.adapters._helpers import classify_title
        from docket.services.youtube_meetings import parse_title

        kinds = collections.Counter()
        for video in _listing("mobile_2026-11-30.txt"):
            parsed = parse_title(video.title, today=LISTING_DAY)
            if parsed is not None:
                kinds[classify_title(parsed.clean_title).session_kind] += 1
        assert kinds["work_session"] == 334

    def test_birmingham_titles_read(self):
        videos = _listing("birmingham_2026-11-30.txt")
        assert len(videos) == 2057
        assert _shapes(videos) == {"dotted": 981, "spelled": 59, "spaced": 10}

    def test_birmingham_groups(self):
        from docket.services.youtube_meetings import group_videos

        dropped = []
        groups = group_videos(_listing("birmingham_2026-11-30.txt"), today=LISTING_DAY, dropped=dropped)
        assert len(groups) == 944
        assert _classes(groups) == {
            "council/regular": 396,
            "council/special": 3,
            "council/budget_hearing": 2,
            "committee/regular": 472,
            "committee/special": 58,
            "other/regular": 13,
        }
        assert _no_readable_date(dropped) == 19

    def test_a_birmingham_title_with_a_dotted_date_keeps_it(self):
        # Every title today's reader takes keeps its date and its cleaned
        # title: where the dotted pattern holds a real date, that pattern's
        # first such match is the one returned.
        from docket.services import youtube_meetings as ym

        kept = 0
        for video in _listing("birmingham_2026-11-30.txt"):
            first = None
            for m in ym._DATE_TOKEN.finditer(video.title):
                year = int(m.group(3))
                try:
                    first = (m.span(), date(2000 + year if year < 100 else year, int(m.group(1)), int(m.group(2))))
                except ValueError:
                    continue
                break
            if first is None:
                continue
            found = ym._find_date(video.title)
            assert found is not None, video.title
            assert (found[0].span(), found[1]) == first, video.title
            assert found[0].re is ym._DATE_TOKEN, video.title
            kept += 1
        assert kept >= 981


# Title, date, cleaned title, part, and the cleaned title's classification.
# Every Mobile and Birmingham line but the last Mobile one is a line of the
# saved listings; the last was written to show a dotted number that is no
# date standing before a date written out.
_READ_EXAMPLES = [
    ("City of Mobile City Council Meeting November 24, 2026", date(2026, 11, 24), "City of Mobile City Council Meeting", None, ("council", "regular", None)),
    ("Mobile City Pre-Council Meeting, November 24, 2026", date(2026, 11, 24), "Mobile City Pre-Council Meeting", None, ("council", "work_session", None)),
    ("City of Mobile Planning Commission Meeting Nov 19 , 2026", date(2026, 11, 19), "City of Mobile Planning Commission Meeting", None, ("planning", "regular", "City of Mobile Planning Commission")),
    ("City of Mobile City Council Meeting Oct 27, 2026", date(2026, 10, 27), "City of Mobile City Council Meeting", None, ("council", "regular", None)),
    ("Mobile Pre-City Council Meeting December 16, 2025", date(2025, 12, 16), "Mobile Pre-City Council Meeting", None, ("council", "work_session", None)),
    ("City of Mobile City Council Pre Meeting Feb 22, 2022", date(2022, 2, 22), "City of Mobile City Council Pre Meeting", None, ("council", "work_session", None)),
    ("City of Mobile, AL City Council Meeting  - Tuesday, April 14, 2020", date(2020, 4, 14), "City of Mobile, AL City Council Meeting", None, ("council", "regular", None)),
    ("Mobile City Pre-Council Meeting, January, 23, 2024", date(2024, 1, 23), "Mobile City Pre-Council Meeting", None, ("council", "work_session", None)),
    ("City Council Pre-Council meeting May 3. 2022", date(2022, 5, 3), "City Council Pre-Council meeting", None, ("council", "work_session", None)),
    ("City of Mobile City Council Pre-Meeting Dec15, 2020", date(2020, 12, 15), "City of Mobile City Council Pre-Meeting", None, ("council", "work_session", None)),
    ("City of Mobile, AL City Council Meeting Dec 30, 2025 Live Stream", date(2025, 12, 30), "City of Mobile, AL City Council Meeting Live Stream", None, ("council", "regular", None)),
    ("The Mobile City Council Pre- Conference Meeting, November 8, 2022", date(2022, 11, 8), "The Mobile City Council Pre- Conference Meeting", None, ("council", "work_session", None)),
    ("Mobile City Council meeting 1/5/2021", date(2021, 1, 5), "Mobile City Council meeting", None, ("council", "regular", None)),
    ("City of Mobile City Council Meeting Part 2 March 8, 2022", date(2022, 3, 8), "City of Mobile City Council Meeting", 2, ("council", "regular", None)),
    ("Finance Committee Meeting, November 17, 2026", date(2026, 11, 17), "Finance Committee Meeting", None, ("committee", "regular", "Finance Committee")),
    ("City Council Meeting Pre-Council Meeting April 27, 2022", date(2022, 4, 27), "City Council Meeting Pre-Council Meeting", None, ("council", "regular", None)),
    ("Resolution 13.45.22 City Council Meeting November 24, 2026", date(2026, 11, 24), "Resolution 13.45.22 City Council Meeting", None, ("council", "regular", None)),
    ("Birmingham City Council Meeting 11.24.26", date(2026, 11, 24), "Birmingham City Council Meeting", None, ("council", "regular", None)),
    ("January 7th, 2020 City Council Meeting", date(2020, 1, 7), "City Council Meeting", None, ("council", "regular", None)),
    ("July 28th 2020 City Council Meeting", date(2020, 7, 28), "City Council Meeting", None, ("council", "regular", None)),
    ("City Council Meeting August 27th, 2019", date(2019, 8, 27), "City Council Meeting", None, ("council", "regular", None)),
    ("Committee of the Whole, January 19, 2022", date(2022, 1, 19), "Committee of the Whole", None, ("committee", "regular", "Committee of the Whole")),
    ("Birmingham City Council Meeting 1 14 25", date(2025, 1, 14), "Birmingham City Council Meeting", None, ("council", "regular", None)),
    ("3 17 20 Council Meeting Part 1", date(2020, 3, 17), "Council Meeting", 1, ("council", "regular", None)),
    ("Birmingham City Council Meeting: 09 01 20", date(2020, 9, 1), "Birmingham City Council Meeting", None, ("council", "regular", None)),
    ("Budget and Finance Committee 01 13 25", date(2025, 1, 13), "Budget and Finance Committee", None, ("committee", "regular", "Budget and Finance Committee")),
]

_UNREAD_EXAMPLES = [
    "Gulf Coast Aerospace and Defense Summit 2027",
    "Mobile City Council Public Safety Committee Meeting",
    "City of Mobile Finance Committee Meeting 8-31-21",  # hyphens stay unread
    "City Council Meeting Highlights 2 5 19",  # a reject word
    "D4 Patton Park Cleanup 04 12 25",  # no meeting word
    "12 14 18Week Ahead Preview",  # no meeting word
    "Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W.",
    "Regular City Council Meeting- Night Meeting 5:00 Pre- Council",
]


class TestDateShapes:
    @pytest.mark.parametrize("title, meeting_date, clean, part, classification", _READ_EXAMPLES)
    def test_an_example_is_read(self, title, meeting_date, clean, part, classification):
        from docket.adapters._helpers import Classification, classify_title
        from docket.services.youtube_meetings import ParsedTitle, clean_title, parse_title, part_number

        assert parse_title(title, today=LISTING_DAY) == ParsedTitle(meeting_date, clean, part)
        assert clean_title(title) == clean
        assert part_number(title) == part
        assert classify_title(clean) == Classification(*classification)

    @pytest.mark.parametrize("title", _UNREAD_EXAMPLES)
    def test_an_example_is_not_read(self, title):
        from docket.services.youtube_meetings import parse_title

        assert parse_title(title, today=LISTING_DAY) is None

    def test_an_impossible_date_is_passed_over_for_a_later_one(self):
        from docket.services.youtube_meetings import parse_title

        # within one pattern, and from one pattern to the next
        assert parse_title("Council Meeting 13.40.26 moved to 11.24.26", today=LISTING_DAY).meeting_date == date(2026, 11, 24)
        assert parse_title("Council Meeting February 30, 2026 held November 24, 2026", today=LISTING_DAY).meeting_date == date(2026, 11, 24)
        assert parse_title("Council Meeting 13 40 26 held 11 24 26", today=LISTING_DAY).meeting_date == date(2026, 11, 24)
        assert parse_title("Council Meeting February 30, 2026 held 11 24 26", today=LISTING_DAY).meeting_date == date(2026, 11, 24)
        # and a title whose every date is impossible has none
        assert parse_title("Council Meeting 13.40.26 February 30, 2026 13 40 26", today=LISTING_DAY) is None

    def test_the_patterns_are_tried_dotted_then_written_out_then_spaced(self):
        from docket.services.youtube_meetings import parse_title

        # the pattern's place in the order decides, not the token's place in the title
        assert parse_title("November 3, 2026 Council Meeting 11.24.26", today=LISTING_DAY).meeting_date == date(2026, 11, 24)
        assert parse_title("11 3 26 Council Meeting November 24, 2026", today=LISTING_DAY).meeting_date == date(2026, 11, 24)
        # and within a pattern the leftmost real date
        assert parse_title("Council Meeting November 24, 2026 continued from November 17, 2026", today=LISTING_DAY).meeting_date == date(2026, 11, 24)

    def test_a_weekday_goes_only_with_a_date_written_out(self):
        from docket.services.youtube_meetings import clean_title

        assert clean_title("City Council Meeting - Tuesday, April 14, 2020") == "City Council Meeting"
        assert clean_title("City Council Meeting Tuesday April 14, 2020") == "City Council Meeting"
        assert clean_title("City Council Meeting Tuesday 4.14.20") == "City Council Meeting Tuesday"
        assert clean_title("Tuesday Morning City Council Meeting April 14, 2020") == "Tuesday Morning City Council Meeting"

    def test_a_spaced_date_is_not_cut_from_a_longer_number(self):
        from docket.services.youtube_meetings import parse_title

        assert parse_title("Council Meeting 1.1 14 25", today=LISTING_DAY) is None
        assert parse_title("Council Meeting 1 14 251", today=LISTING_DAY) is None
        assert parse_title("Council Meeting 1 14 2025", today=LISTING_DAY).meeting_date == date(2025, 1, 14)
