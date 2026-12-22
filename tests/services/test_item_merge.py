"""docket.services.item_merge and scripts/merge_duplicate_items.py: one row for one agenda item.

The clerk sometimes places two or more markers on the video for one agenda
item, and each marker became a stored row. The service finds such rows in a
city's archived council meetings, chooses the one that survives, moves what
hangs off the others onto it, and leaves a record that says where each
retired address now leads (plan `birmingham-items-match-city-documents`, M6).

Every row is stored under a city of this file's own and deleted after. The
service's names are imported inside each test, so the file collects before
the service exists. Runs in the services tier (DATABASE_URL names
docket_test_*).
"""

from __future__ import annotations

from datetime import date

import psycopg2
import pytest
from psycopg2.extras import RealDictCursor

from docket.db import db_cursor

SLUG = "test_item_merge"
OTHER_SLUG = "test_item_merge_other"
SLUGS = (SLUG, OTHER_SLUG)
ADMIN = "test_item_merge_admin"
BATCH = "test_item_merge_batch"

SINCE, UNTIL = date(2024, 1, 1), date(2026, 12, 31)
BODY = "A Resolution authorizing the Mayor to execute an agreement with Acme Paving Company. (Submitted by the Mayor)"
OTHER_BODY = "An Ordinance to amend the Zoning District Map of the City. (Submitted by the City Attorney)"
TITLE = "A Resolution authorizing the Mayor to execute an agreement with Acme Paving Company."


# --- seeding ---------------------------------------------------------------------


def _city(cur, slug: str, active: bool = False) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, %s)
           ON CONFLICT (slug) DO UPDATE SET active = EXCLUDED.active RETURNING id""",
        (slug, slug, active),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, external_id: str, day: date, *, kind: str = "council") -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, %s, 'http://x') RETURNING id""",
        (city_id, external_id, day, kind),
    )
    return cur.fetchone()["id"]


_serial = iter(range(1, 10**6))


def _row(cur, meeting_id: int, title: str, *, description=None, time=60.0, status="completed",
         number="1", headline=None) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, description,
                                     processing_status, video_timestamp_seconds, headline)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, f"chapter-{next(_serial)}", number, title, description, status, time, headline),
    )
    return cur.fetchone()["id"]


def _delete_seeded() -> None:
    with db_cursor() as cur:
        cur.execute(
            """DELETE FROM processing_status_audit WHERE agenda_item_id IN (
                   SELECT ai.id FROM agenda_items ai JOIN meetings mt ON mt.id = ai.meeting_id
                     JOIN municipalities m ON m.id = mt.municipality_id WHERE m.slug = ANY(%s))""",
            (list(SLUGS),),
        )
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = ANY(%s))",
            (list(SLUGS),),
        )
        cur.execute("DELETE FROM municipalities WHERE slug = ANY(%s)", (list(SLUGS),))
        cur.execute("DELETE FROM coverage_entries WHERE author_id IN (SELECT id FROM admin_users WHERE username = %s)",
                    (ADMIN,))
        cur.execute("DELETE FROM admin_users WHERE username = %s", (ADMIN,))
        cur.execute("DELETE FROM ai_batches WHERE anthropic_batch_id LIKE %s", (BATCH + "%",))


@pytest.fixture
def clean():
    _delete_seeded()
    yield
    _delete_seeded()


@pytest.fixture
def city(clean) -> dict:
    """One city with one archived council meeting, clip 1931 of 2025-12-02."""
    with db_cursor() as cur:
        city_id = _city(cur, SLUG)
        return {"city": city_id, "meeting": _meeting(cur, city_id, "1931", date(2025, 12, 2))}


def _find(slug: str = SLUG, since: date = SINCE, until: date = UNTIL) -> dict:
    from docket.services.item_merge import find_groups

    return find_groups(slug, since, until)


def _merge(survivor: int, retired: list[int]) -> dict:
    from docket.services.item_merge import merge_group

    return merge_group(survivor, retired)


def _pair(meeting: int, **second) -> tuple[int, int]:
    """Two rows of ITEM 5 holding one agenda body; the first at 60 s, the second at 900 s unless told."""
    with db_cursor() as cur:
        a = _row(cur, meeting, "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=60)
        second = {"description": BODY, "time": 900, **second}
        title = second.pop("title", "CONSENT ITEM 5.\n" + TITLE)
        return a, _row(cur, meeting, title, **second)


# --- find_groups: which rows are one item -------------------------------------------


def test_a_pair_with_equal_descriptions_is_one_group(city):
    a, b = _pair(city["meeting"])
    found = _find()
    assert found["slug"] == SLUG and found["since"] == SINCE and found["until"] == UNTIL
    assert found["groups"] == [{
        "meeting_id": city["meeting"], "clip": "1931", "date": date(2025, 12, 2), "number": "5",
        "ids": [a, b], "survivor_id": a, "retired_ids": [b], "reason": "the earliest video time",
    }]
    assert found["differing"] == []
    assert found["totals"] == {"groups": 1, "rows_to_retire": 1, "numbers_differing": 0}


def test_three_rows_of_one_item_are_one_group(city):
    a, b = _pair(city["meeting"])
    with db_cursor() as cur:
        c = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=30)
    group = _find()["groups"][0]
    assert group["ids"] == [a, b, c] and group["survivor_id"] == c and group["retired_ids"] == [a, b]
    assert _find()["totals"] == {"groups": 1, "rows_to_retire": 2, "numbers_differing": 0}


def test_a_row_alone_under_its_number_is_no_group(city):
    with db_cursor() as cur:
        _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY)
        _row(cur, city["meeting"], "CONSENT ITEM 6.\n" + TITLE, description=BODY)
    found = _find()
    assert found["groups"] == [] and found["differing"] == []


def test_the_number_is_the_markers_and_not_the_rows(city):
    """`item_number` on a player row is its position in the player's list."""
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, number="12")
        b = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, number="40", time=900)
        _row(cur, city["meeting"], "CONSENT ITEM 7.\n" + TITLE, description=BODY, number="12")
    groups = _find()["groups"]
    assert [(g["number"], g["ids"]) for g in groups] == [("5", [a, b])]


def test_rows_with_no_marker_are_never_grouped(city):
    with db_cursor() as cur:
        _row(cur, city["meeting"], TITLE, description=BODY, number="5")
        _row(cur, city["meeting"], TITLE, description=BODY, number="5")
        _row(cur, city["meeting"], "ROLL CALL")
        _row(cur, city["meeting"], "ROLL CALL")
    found = _find()
    assert found["groups"] == [] and found["differing"] == []


def test_the_same_number_in_two_meetings_is_not_a_group(city):
    with db_cursor() as cur:
        other = _meeting(cur, city["city"], "1932", date(2025, 12, 9))
        _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY)
        _row(cur, other, "CONSENT ITEM 5.\n" + TITLE, description=BODY)
    assert _find()["groups"] == []


def test_a_note_on_the_marker_line_does_not_part_rows_with_one_description(city):
    a, b = _pair(city["meeting"], title="CONSENT ITEM 5. AFTER TABLE\n" + TITLE)
    assert _find()["groups"][0]["ids"] == [a, b]


def test_descriptions_are_compared_whole(city):
    a, b = _pair(city["meeting"], description=BODY + " ")
    found = _find()
    assert found["groups"] == []
    assert found["differing"] == [{
        "meeting_id": city["meeting"], "clip": "1931", "date": date(2025, 12, 2), "number": "5", "ids": [[a], [b]],
    }]
    assert found["totals"] == {"groups": 0, "rows_to_retire": 0, "numbers_differing": 1}


def test_same_number_with_different_text_is_listed_and_not_merged(city):
    a, b = _pair(city["meeting"], description=OTHER_BODY)
    found = _find()
    assert found["groups"] == [] and found["differing"][0]["ids"] == [[a], [b]]


def test_two_rows_that_agree_are_a_group_beside_one_that_differs(city):
    a, b = _pair(city["meeting"])
    with db_cursor() as cur:
        c = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=OTHER_BODY, time=10)
    found = _find()
    assert [(g["ids"], g["survivor_id"]) for g in found["groups"]] == [([a, b], a)]
    assert found["differing"][0]["ids"] == [[a, b], [c]]
    assert found["totals"] == {"groups": 1, "rows_to_retire": 1, "numbers_differing": 1}


def test_a_row_with_a_description_and_one_without_do_not_agree(city):
    a, b = _pair(city["meeting"], description=None)
    found = _find()
    assert found["groups"] == [] and found["differing"][0]["ids"] == [[a], [b]]


@pytest.mark.parametrize("empty", [None, "", "  \n"])
def test_rows_with_no_description_agree_on_the_text_after_the_marker_line(city, empty):
    """Cut titles of one item: the same text, one with the clerk's note on the marker line."""
    cut = TITLE[:60]
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + cut, description=empty)
        b = _row(cur, city["meeting"], "CONSENT ITEM 5.  AFTER TABLE\n" + cut.upper() + " --", description=empty, time=900)
    assert _find()["groups"][0]["ids"] == [a, b]


@pytest.mark.parametrize("empty", [None, "  \n"])
def test_rows_with_no_description_and_different_text_are_not_merged(city, empty):
    """A description of white space is no description, so two of them are not "equal descriptions"."""
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE[:60], description=empty)
        b = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + "An Ordinance to amend the Zoning District Map",
                 description=empty)
    found = _find()
    assert found["groups"] == [] and found["differing"][0]["ids"] == [[a], [b]]


def test_bare_markers_of_one_number_are_one_group(city):
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "(ph)\t\tITEM 2.", time=None)
        b = _row(cur, city["meeting"], "(ph)\t\tITEM 2. ", time=None)
        c = _row(cur, city["meeting"], "ADDENDUM ITEM 76.")
        d = _row(cur, city["meeting"], "ADDENDUM ITEM 76.", time=30)
    groups = _find()["groups"]
    assert [(g["number"], g["ids"], g["survivor_id"]) for g in groups] == [("2", [a, b], a), ("76", [c, d], d)]


def test_text_on_the_marker_line_of_a_one_line_title_is_the_rows_text(city):
    """A one-line title has no line after the marker's, so what follows the marker is compared."""
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "ITEM 5. WITHDRAWN")
        b = _row(cur, city["meeting"], "ITEM 5.")
        c = _row(cur, city["meeting"], "ITEM 5. Withdrawn.", time=900)
    found = _find()
    assert [g["ids"] for g in found["groups"]] == [[a, c]]
    assert found["differing"][0]["ids"] == [[a, c], [b]]


# --- find_groups: which row survives ------------------------------------------------


def test_the_only_withdrawn_row_survives_an_earlier_row(city):
    a, b = _pair(city["meeting"], status="withdrawn")
    group = _find()["groups"][0]
    assert (group["survivor_id"], group["retired_ids"], group["reason"]) == (b, [a], "the only withdrawn row")


def test_a_row_whose_title_says_withdrawn_survives_though_its_status_has_not_caught_up(city):
    a, b = _pair(city["meeting"], title="P(ph) ITEM 5. WITHDRAWN\n" + TITLE, status="data_quality_skipped")
    with db_cursor() as cur:
        cur.execute("UPDATE agenda_items SET title = %s WHERE id = %s", ("P(ph) ITEM 5.\n" + TITLE, a))
    group = _find()["groups"][0]
    assert (group["survivor_id"], group["reason"]) == (b, "the only withdrawn row")


def test_two_withdrawn_rows_fall_to_the_earliest_time(city):
    a, b = _pair(city["meeting"], status="withdrawn")
    with db_cursor() as cur:
        cur.execute("UPDATE agenda_items SET processing_status = 'withdrawn' WHERE id = %s", (a,))
    group = _find()["groups"][0]
    assert (group["survivor_id"], group["reason"]) == (a, "the earliest video time")


def test_the_earliest_time_survives_whatever_the_ids(city):
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=900)
        b = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=None)
        c = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=61.5)
        d = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=61.5)
    group = _find()["groups"][0]
    assert (group["survivor_id"], group["retired_ids"], group["reason"]) == (c, [a, b, d], "the earliest video time")


def test_a_time_of_zero_is_a_time(city):
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=None)
        b = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=0)
    group = _find()["groups"][0]
    assert (group["survivor_id"], group["retired_ids"], group["reason"]) == (b, [a], "the earliest video time")


def test_the_lowest_id_survives_when_no_row_has_a_time(city):
    with db_cursor() as cur:
        a = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=None)
        b = _row(cur, city["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=None)
    group = _find()["groups"][0]
    assert (group["survivor_id"], group["retired_ids"], group["reason"]) == (a, [b], "the lowest id")


# --- find_groups: where it looks ----------------------------------------------------


def test_only_archived_council_meetings_of_the_city_in_the_window_are_read(clean):
    """A committee-typed `event-` row that repeats a council item (debt D137) is two meetings, not one item twice."""
    with db_cursor() as cur:
        city_id = _city(cur, SLUG)
        other_city = _city(cur, OTHER_SLUG)
        meetings = {
            "first day": _meeting(cur, city_id, "1700", SINCE),
            "last day": _meeting(cur, city_id, "2000", UNTIL),
            "day before": _meeting(cur, city_id, "1699", date(2023, 12, 31)),
            "day after": _meeting(cur, city_id, "2001", date(2027, 1, 1)),
            "upcoming": _meeting(cur, city_id, "event-77", date(2026, 6, 2)),
            "committee event": _meeting(cur, city_id, "event-78", date(2026, 6, 2), kind="committee"),
            "committee clip": _meeting(cur, city_id, "1990", date(2026, 6, 3), kind="committee"),
            "youtube": _meeting(cur, city_id, "yt-abc123", date(2026, 6, 4)),
            "other city": _meeting(cur, other_city, "1931", date(2025, 12, 2)),
        }
        for meeting in meetings.values():
            _row(cur, meeting, "CONSENT ITEM 5.\n" + TITLE, description=BODY)
            _row(cur, meeting, "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=900)
    found = _find()
    assert [g["meeting_id"] for g in found["groups"]] == [meetings["last day"], meetings["first day"]]
    assert [g["clip"] for g in found["groups"]] == ["2000", "1700"]
    assert [g["meeting_id"] for g in _find(OTHER_SLUG)["groups"]] == [meetings["other city"]]


def test_groups_are_listed_newest_meeting_first_and_then_by_number(clean):
    with db_cursor() as cur:
        city_id = _city(cur, SLUG)
        old = _meeting(cur, city_id, "1931", date(2025, 12, 2))
        new = _meeting(cur, city_id, "1940", date(2026, 1, 6))
        for meeting, marker in ((old, "ITEM 10."), (new, "ITEM 10."), (new, "ITEM 9."), (old, "ITEM 2.")):
            _row(cur, meeting, f"{marker}\n{TITLE}", description=BODY)
            _row(cur, meeting, f"{marker}\n{TITLE}", description=BODY, time=900)
            _row(cur, meeting, f"{marker}\n{TITLE}", description=OTHER_BODY)
    found = _find()
    want = [(new, "9"), (new, "10"), (old, "2"), (old, "10")]
    assert [(g["meeting_id"], g["number"]) for g in found["groups"]] == want
    assert [(g["meeting_id"], g["number"]) for g in found["differing"]] == want


def test_two_meetings_of_one_day_are_listed_higher_meeting_id_first(clean):
    with db_cursor() as cur:
        city_id = _city(cur, SLUG)
        first = _meeting(cur, city_id, "1931", date(2025, 12, 2))
        second = _meeting(cur, city_id, "1930", date(2025, 12, 2))
        for meeting in (first, second):
            _row(cur, meeting, "ITEM 5.\n" + TITLE, description=BODY)
            _row(cur, meeting, "ITEM 5.\n" + TITLE, description=BODY, time=900)
    assert [g["meeting_id"] for g in _find()["groups"]] == [second, first]


def test_an_unknown_city_is_refused(clean):
    with pytest.raises(ValueError, match="no_such_city"):
        _find("no_such_city")


def test_find_groups_reads_in_a_read_only_transaction(city, monkeypatch):
    from docket.services import item_merge

    seen: list[str] = []

    class Spy(RealDictCursor):
        def execute(self, query, vars=None):
            seen.append(query)
            return super().execute(query, vars)

    monkeypatch.setattr(item_merge, "RealDictCursor", Spy)
    _pair(city["meeting"])
    assert len(_find()["groups"]) == 1
    assert seen[0] == "SET TRANSACTION READ ONLY"


# --- merge_group: what hangs off a retired row ----------------------------------------


def _admin(cur) -> int:
    cur.execute(
        """INSERT INTO admin_users (username, password_hash) VALUES (%s, 'x')
           ON CONFLICT (username) DO UPDATE SET password_hash = 'x' RETURNING id""", (ADMIN,))
    return cur.fetchone()["id"]


def _vote(cur, meeting: int) -> int:
    cur.execute("INSERT INTO votes (meeting_id, result, source) VALUES (%s, 'passed', 'minutes_text') RETURNING id",
                (meeting,))
    return cur.fetchone()["id"]


def _vote_link(cur, vote: int, item: int, *, manual=False, active=True, confidence=0.9, method="item_number") -> int:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method, match_confidence,
                                          is_manual, is_active)
           VALUES (%s, %s, 'explicit', %s, %s, %s, %s) RETURNING id""",
        (vote, item, method, confidence, manual, active))
    return cur.fetchone()["id"]


def _badge(cur, city_id: int, item: int, slug: str, source: str = "manual") -> int:
    cur.execute(
        """INSERT INTO agenda_item_badges (agenda_item_id, city_id, badge_slug, kind, source)
           VALUES (%s, %s, %s, 'process', %s) RETURNING id""", (item, city_id, slug, source))
    return cur.fetchone()["id"]


def _transcript(cur, meeting: int) -> int:
    cur.execute("INSERT INTO transcripts (meeting_id, status) VALUES (%s, 'uploaded') RETURNING id", (meeting,))
    return cur.fetchone()["id"]


def _card(cur, item: int, transcript: int, word: str) -> None:
    cur.execute(
        """INSERT INTO agenda_item_search_cards (agenda_item_id, transcript_id, source_uploaded_at, prompt_version,
                                                 model, discussed, card, search_b)
           VALUES (%s, %s, now(), 1, 'test-model', TRUE, '{}'::jsonb, %s)""", (item, transcript, word))


def _batch(cur, name: str) -> int:
    cur.execute(
        """INSERT INTO ai_batches (anthropic_batch_id, stage, wave, item_count, status)
           VALUES (%s, 'stage1', 'test', 1, 'ended') RETURNING id""", (BATCH + name,))
    return cur.fetchone()["id"]


def _batch_item(cur, batch: int, item: int) -> None:
    cur.execute("INSERT INTO ai_batch_items (batch_id, agenda_item_id, custom_id) VALUES (%s, %s, %s)",
                (batch, item, f"item-{item}"))


def _hearing(cur, city_id: int, subject: str) -> int:
    cur.execute(
        """INSERT INTO public_hearings (municipality_id, hearing_date, kind, subject, subject_key, rule_version)
           VALUES (%s, '2026-01-06', 'other', %s, %s, 1) RETURNING id""", (city_id, subject, subject))
    return cur.fetchone()["id"]


def _hearing_link(cur, item: int, hearing: int) -> None:
    cur.execute("INSERT INTO public_hearing_items (agenda_item_id, hearing_id) VALUES (%s, %s)", (item, hearing))


def _coverage(cur, admin: int, body: str) -> int:
    cur.execute("INSERT INTO coverage_entries (kind, status, body, author_id) VALUES ('note', 'draft', %s, %s) RETURNING id",
                (body, admin))
    return cur.fetchone()["id"]


def _coverage_link(cur, coverage: int, item: int) -> int:
    cur.execute(
        "INSERT INTO coverage_subject_links (coverage_id, subject_type, subject_id) VALUES (%s, 'agenda_item', %s) RETURNING id",
        (coverage, item))
    return cur.fetchone()["id"]


def _event(cur, meeting: int, seq: int, refs: list[int]) -> int:
    cur.execute(
        """INSERT INTO meeting_events (meeting_id, source, seq, event_type, scope, agenda_item_refs, summary, prompt_version)
           VALUES (%s, 'transcript', %s, 'motion', 'item', %s, 'a motion', 200) RETURNING id""", (meeting, seq, refs))
    return cur.fetchone()["id"]


def _column(sql: str, *params) -> list:
    with db_cursor() as cur:
        cur.execute(sql, params)
        return [next(iter(row.values())) for row in cur.fetchall()]


def _one(sql: str, *params):
    with db_cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def _item(item_id: int) -> dict | None:
    row = _one("SELECT to_jsonb(a) - 'search_vector' AS row FROM agenda_items a WHERE id = %s", item_id)
    return row["row"] if row else None


def _redirect(retired: int) -> dict | None:
    row = _one("SELECT * FROM agenda_item_redirects WHERE retired_id = %s", retired)
    return dict(row) if row else None


NOTHING_KEPT_BACK = {
    "vote_agenda_items": [], "agenda_item_badges": [], "ai_batch_items": [], "agenda_item_search_cards": [],
    "public_hearing_items": [], "coverage_subject_links": [],
}


@pytest.fixture
def hung(city) -> dict:
    """A survivor with nothing on it and a retired row with one of each thing that points at an item."""
    s = dict(city)
    meeting = s["meeting"]
    with db_cursor() as cur:
        s["survivor"] = _row(cur, meeting, "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=60, headline="Paving deal")
        s["retired"] = r = _row(cur, meeting, "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=900)
        s["bystander"] = _row(cur, meeting, "CONSENT ITEM 6.\n" + TITLE, description=OTHER_BODY, time=1200)
        s["vote"] = _vote(cur, meeting)
        s["vote_link"] = _vote_link(cur, s["vote"], r)
        s["badge"] = _badge(cur, s["city"], r, "sole_source")
        cur.execute(
            """INSERT INTO agenda_item_badges_audit (agenda_item_id, badge_slug, action, actor_role)
               VALUES (%s, 'sole_source', 'added', 'cron') RETURNING id""", (r,))
        s["badge_audit"] = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO processing_status_audit (agenda_item_id, to_status, action, actor_role)
               VALUES (%s, 'completed', 'released', 'cron') RETURNING id""", (r,))
        s["status_audit"] = cur.fetchone()["id"]
        s["transcript"] = _transcript(cur, meeting)
        cur.execute(
            """INSERT INTO transcript_segments (transcript_id, seq, start_s, end_s, text, agenda_item_id, assignment_method)
               VALUES (%s, 1, 900, 905, 'the clerk reads item five again', %s, 'index_point') RETURNING id""",
            (s["transcript"], r))
        s["segment"] = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO minutes_discrepancies (meeting_id, agenda_item_id, category, severity, title, description, prompt_version)
               VALUES (%s, %s, 'wording', 'minor', 't', 'd', 1) RETURNING id""", (meeting, r))
        s["discrepancy"] = cur.fetchone()["id"]
        s["batch"] = _batch(cur, "-a")
        _batch_item(cur, s["batch"], r)
        _card(cur, r, s["transcript"], "zeppelin")
        s["hearing"] = _hearing(cur, s["city"], "matter 5")
        _hearing_link(cur, r, s["hearing"])
        s["coverage"] = _coverage(cur, _admin(cur), "a note on item five")
        s["coverage_link"] = _coverage_link(cur, s["coverage"], r)
        s["event"] = _event(cur, meeting, 1, [s["bystander"], r])
        s["other_event"] = _event(cur, meeting, 2, [s["bystander"]])
    return s


def test_merge_moves_one_of_each_dependent_to_the_survivor(hung):
    s = hung
    survivor, retired = s["survivor"], s["retired"]
    survivor_before, retired_before, bystander_before = _item(survivor), _item(retired), _item(s["bystander"])

    result = _merge(survivor, [retired])

    assert result["survivor_id"] == survivor and result["retired"] == [retired]
    assert result["moved"] == {
        "vote_agenda_items": 1, "agenda_item_badges": 1, "agenda_item_badges_audit": 1, "processing_status_audit": 1,
        "transcript_segments": 1, "minutes_discrepancies": 1, "ai_batch_items": 1, "agenda_item_search_cards": 1,
        "public_hearing_items": 1, "coverage_subject_links": 1, "meeting_events": 1, "agenda_item_redirects": 0,
    }
    assert result["kept_back"] == dict.fromkeys(NOTHING_KEPT_BACK, 0)

    assert _item(retired) is None
    assert _column("SELECT agenda_item_id FROM vote_agenda_items WHERE id = %s", s["vote_link"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM agenda_item_badges WHERE id = %s", s["badge"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM agenda_item_badges_audit WHERE id = %s", s["badge_audit"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM processing_status_audit WHERE id = %s", s["status_audit"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM transcript_segments WHERE id = %s", s["segment"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM minutes_discrepancies WHERE id = %s", s["discrepancy"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM ai_batch_items WHERE batch_id = %s", s["batch"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM agenda_item_search_cards WHERE transcript_id = %s", s["transcript"]) == [survivor]
    assert _column("SELECT agenda_item_id FROM public_hearing_items WHERE hearing_id = %s", s["hearing"]) == [survivor]
    assert _column("SELECT subject_id FROM coverage_subject_links WHERE id = %s", s["coverage_link"]) == [survivor]
    assert _column("SELECT agenda_item_refs FROM meeting_events WHERE id = %s", s["event"]) == [[s["bystander"], survivor]]
    assert _column("SELECT agenda_item_refs FROM meeting_events WHERE id = %s", s["other_event"]) == [[s["bystander"]]]

    # The survivor's own values and a row of another item are as they were.
    assert _item(survivor) == survivor_before
    assert _item(s["bystander"]) == bystander_before

    redirect = _redirect(retired)
    assert redirect["survivor_id"] == survivor and redirect["created_at"] is not None
    assert redirect["retired_row"] == retired_before
    assert redirect["retired_row"]["external_id"] == retired_before["external_id"] != survivor_before["external_id"]
    assert redirect["retired_row"]["video_timestamp_seconds"] == 900
    assert "search_vector" not in redirect["retired_row"]
    assert redirect["kept_back"] == NOTHING_KEPT_BACK


def test_the_survivors_search_vector_takes_a_moved_card(hung):
    def finds(word: str) -> list:
        return _column(
            "SELECT id FROM agenda_items WHERE id = %s AND search_vector @@ plainto_tsquery('english', %s)",
            hung["survivor"], word)

    assert finds("zeppelin") == []
    _merge(hung["survivor"], [hung["retired"]])
    assert finds("zeppelin") == [hung["survivor"]]


def test_a_row_of_another_item_keeps_what_hangs_off_it(hung):
    s = hung
    with db_cursor() as cur:
        link = _vote_link(cur, s["vote"], s["bystander"])
        badge = _badge(cur, s["city"], s["bystander"], "sole_source")
        _batch_item(cur, s["batch"], s["bystander"])
        coverage_link = _coverage_link(cur, s["coverage"], s["bystander"])
    _merge(s["survivor"], [s["retired"]])
    assert _column("SELECT agenda_item_id FROM vote_agenda_items WHERE id = %s", link) == [s["bystander"]]
    assert _column("SELECT agenda_item_id FROM agenda_item_badges WHERE id = %s", badge) == [s["bystander"]]
    assert sorted(_column("SELECT agenda_item_id FROM ai_batch_items WHERE batch_id = %s", s["batch"])) == sorted(
        [s["bystander"], s["survivor"]])
    assert _column("SELECT subject_id FROM coverage_subject_links WHERE id = %s", coverage_link) == [s["bystander"]]


# --- merge_group: when the survivor already has the like --------------------------------


@pytest.mark.parametrize("survivors, retireds, kept", [
    # manual, active, confidence of each link; which link the survivor holds afterwards
    ((False, True, 0.9), (False, True, 0.9), "survivor"),      # nothing to choose: the survivor's own stays
    ((False, True, 0.9), (True, False, 0.1), "retired"),       # the manual one
    ((True, False, 0.1), (False, True, 0.9), "survivor"),
    ((False, False, 0.9), (False, True, 0.1), "retired"),      # else the active one
    ((False, True, 0.1), (False, False, 0.9), "survivor"),
    ((False, True, 0.5), (False, True, 0.6), "retired"),       # else the higher confidence
    ((False, True, 0.6), (False, True, 0.5), "survivor"),
])
def test_two_links_to_one_vote_leave_one_and_the_other_is_saved(hung, survivors, retireds, kept):
    s = hung
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_manual = %s, is_active = %s, match_confidence = %s WHERE id = %s",
                    (*retireds, s["vote_link"]))
        own = _vote_link(cur, s["vote"], s["survivor"], manual=survivors[0], active=survivors[1],
                         confidence=survivors[2], method="text_similarity")
        other_vote = _vote(cur, s["meeting"])
        free = _vote_link(cur, other_vote, s["retired"])
    winner, loser = (own, s["vote_link"]) if kept == "survivor" else (s["vote_link"], own)

    result = _merge(s["survivor"], [s["retired"]])

    assert _column("SELECT id FROM vote_agenda_items WHERE vote_id = %s", s["vote"]) == [winner]
    assert _column("SELECT agenda_item_id FROM vote_agenda_items WHERE id = %s", winner) == [s["survivor"]]
    # The link to a vote the survivor had no link to is moved whatever else happened.
    assert _column("SELECT agenda_item_id FROM vote_agenda_items WHERE id = %s", free) == [s["survivor"]]
    saved = _redirect(s["retired"])["kept_back"]["vote_agenda_items"]
    assert [row["id"] for row in saved] == [loser]
    assert saved[0]["vote_id"] == s["vote"]
    assert saved[0]["agenda_item_id"] == (s["retired"] if kept == "survivor" else s["survivor"])
    assert saved[0]["match_method"] == ("item_number" if kept == "survivor" else "text_similarity")
    assert result["moved"]["vote_agenda_items"] == (1 if kept == "survivor" else 2)
    assert result["kept_back"]["vote_agenda_items"] == 1


def test_a_badge_the_survivor_has_is_saved_and_one_it_lacks_is_moved(hung):
    s = hung
    with db_cursor() as cur:
        own = _badge(cur, s["city"], s["survivor"], "sole_source", source="llm")
        lacked = _badge(cur, s["city"], s["retired"], "legal_settlement")
    result = _merge(s["survivor"], [s["retired"]])
    assert sorted(_column("SELECT id FROM agenda_item_badges WHERE agenda_item_id = %s", s["survivor"])) == sorted(
        [own, lacked])
    assert _column("SELECT id FROM agenda_item_badges WHERE id = %s", s["badge"]) == []
    saved = _redirect(s["retired"])["kept_back"]["agenda_item_badges"]
    assert [(row["id"], row["badge_slug"], row["source"], row["agenda_item_id"]) for row in saved] == [
        (s["badge"], "sole_source", "manual", s["retired"])]
    assert (result["moved"]["agenda_item_badges"], result["kept_back"]["agenda_item_badges"]) == (1, 1)


def test_a_batch_the_survivor_is_in_is_saved_and_another_is_moved(hung):
    s = hung
    with db_cursor() as cur:
        _batch_item(cur, s["batch"], s["survivor"])
        other = _batch(cur, "-b")
        _batch_item(cur, other, s["retired"])
    result = _merge(s["survivor"], [s["retired"]])
    assert _column("SELECT custom_id FROM ai_batch_items WHERE batch_id = %s", s["batch"]) == [f"item-{s['survivor']}"]
    assert _column("SELECT agenda_item_id FROM ai_batch_items WHERE batch_id = %s", other) == [s["survivor"]]
    saved = _redirect(s["retired"])["kept_back"]["ai_batch_items"]
    assert [(row["batch_id"], row["agenda_item_id"], row["custom_id"]) for row in saved] == [
        (s["batch"], s["retired"], f"item-{s['retired']}")]
    assert (result["moved"]["ai_batch_items"], result["kept_back"]["ai_batch_items"]) == (1, 1)


def test_a_card_is_saved_when_the_survivor_has_its_own(hung):
    s = hung
    with db_cursor() as cur:
        _card(cur, s["survivor"], s["transcript"], "balloon")
    result = _merge(s["survivor"], [s["retired"]])
    assert _column("SELECT search_b FROM agenda_item_search_cards WHERE transcript_id = %s", s["transcript"]) == ["balloon"]
    saved = _redirect(s["retired"])["kept_back"]["agenda_item_search_cards"]
    assert [(row["agenda_item_id"], row["search_b"]) for row in saved] == [(s["retired"], "zeppelin")]
    assert (result["moved"]["agenda_item_search_cards"], result["kept_back"]["agenda_item_search_cards"]) == (0, 1)


def test_a_hearing_link_is_saved_when_the_survivor_has_its_own_and_an_empty_hearing_goes(hung):
    s = hung
    with db_cursor() as cur:
        own = _hearing(cur, s["city"], "the survivor's matter")
        _hearing_link(cur, s["survivor"], own)
    result = _merge(s["survivor"], [s["retired"]])
    assert _column("SELECT hearing_id FROM public_hearing_items WHERE agenda_item_id = %s", s["survivor"]) == [own]
    # The retired row's hearing is left with no item, so it is deleted, and the record holds it whole.
    assert _column("SELECT id FROM public_hearings WHERE id = %s", s["hearing"]) == []
    saved = _redirect(s["retired"])["kept_back"]["public_hearing_items"]
    assert len(saved) == 1
    assert (saved[0]["agenda_item_id"], saved[0]["hearing_id"]) == (s["retired"], s["hearing"])
    assert saved[0]["hearing"]["id"] == s["hearing"] and saved[0]["hearing"]["subject_key"] == "matter 5"
    assert saved[0]["hearing"]["hearing_date"] == "2026-01-06"
    assert (result["moved"]["public_hearing_items"], result["kept_back"]["public_hearing_items"]) == (0, 1)


def test_a_hearing_another_item_still_names_is_kept(hung):
    s = hung
    with db_cursor() as cur:
        own = _hearing(cur, s["city"], "the survivor's matter")
        _hearing_link(cur, s["survivor"], own)
        _hearing_link(cur, s["bystander"], s["hearing"])
        untouched = _hearing(cur, s["city"], "a hearing of an item that is not merged")
    _merge(s["survivor"], [s["retired"]])
    assert _column("SELECT id FROM public_hearings WHERE id = %s", s["hearing"]) == [s["hearing"]]
    saved = _redirect(s["retired"])["kept_back"]["public_hearing_items"]
    assert saved == [{"agenda_item_id": s["retired"], "hearing_id": s["hearing"], "hearing": None}]
    # A hearing with no item that this merge did not empty is not this merge's to delete.
    assert _column("SELECT id FROM public_hearings WHERE id = %s", untouched) == [untouched]


def test_a_coverage_link_the_survivor_has_is_deleted_and_saved(hung):
    s = hung
    with db_cursor() as cur:
        own = _coverage_link(cur, s["coverage"], s["survivor"])
        other = _coverage(cur, _admin(cur), "another note")
        free = _coverage_link(cur, other, s["retired"])
        cur.execute(
            "INSERT INTO coverage_subject_links (coverage_id, subject_type, subject_id) VALUES (%s, 'meeting', %s) RETURNING id",
            (other, s["retired"]))
        not_an_item = cur.fetchone()["id"]
        # The same again where a link of the item's kind would collide: the note the survivor is linked to also
        # names a meeting numbered as the retired row, and the other note names one numbered as the survivor.
        cur.execute(
            """INSERT INTO coverage_subject_links (coverage_id, subject_type, subject_id)
               VALUES (%s, 'meeting', %s), (%s, 'meeting', %s) RETURNING id""",
            (s["coverage"], s["retired"], other, s["survivor"]))
        meetings_named = [row["id"] for row in cur.fetchall()]
    result = _merge(s["survivor"], [s["retired"]])
    assert _column(
        "SELECT id FROM coverage_subject_links WHERE coverage_id = %s AND subject_type = 'agenda_item'", s["coverage"]
    ) == [own]
    assert _column("SELECT subject_id FROM coverage_subject_links WHERE id = %s", free) == [s["survivor"]]
    # A link of another kind that happens to hold the same number names a meeting, not this item.
    assert _column("SELECT subject_id FROM coverage_subject_links WHERE id = %s", not_an_item) == [s["retired"]]
    assert _column("SELECT subject_id FROM coverage_subject_links WHERE id = ANY(%s) ORDER BY id", meetings_named) == [
        s["retired"], s["survivor"]]
    saved = _redirect(s["retired"])["kept_back"]["coverage_subject_links"]
    assert [(row["id"], row["coverage_id"], row["subject_id"]) for row in saved] == [
        (s["coverage_link"], s["coverage"], s["retired"])]
    assert (result["moved"]["coverage_subject_links"], result["kept_back"]["coverage_subject_links"]) == (1, 1)


def test_an_event_that_named_both_rows_names_the_survivor_once(hung):
    s = hung
    with db_cursor() as cur:
        both = _event(cur, s["meeting"], 3, [s["retired"], s["bystander"], s["survivor"]])
        both_other_way = _event(cur, s["meeting"], 4, [s["survivor"], s["retired"]])
    _merge(s["survivor"], [s["retired"]])
    assert _column("SELECT agenda_item_refs FROM meeting_events WHERE id = %s", both) == [[s["bystander"], s["survivor"]]]
    assert _column("SELECT agenda_item_refs FROM meeting_events WHERE id = %s", both_other_way) == [[s["survivor"]]]


# --- merge_group: the transaction, repeats and chains -----------------------------------


def test_the_table_refuses_a_redirect_of_a_row_to_itself(hung):
    with pytest.raises(psycopg2.errors.CheckViolation), db_cursor() as cur:
        cur.execute(
            "INSERT INTO agenda_item_redirects (retired_id, survivor_id, retired_row, kept_back) VALUES (%s, %s, '{}', '{}')",
            (hung["survivor"], hung["survivor"]))


def test_merge_refuses_a_survivor_among_the_retired(hung):
    with pytest.raises(ValueError, match="survivor"):
        _merge(hung["survivor"], [hung["retired"], hung["survivor"]])
    assert _item(hung["retired"]) is not None and _redirect(hung["retired"]) is None


def test_an_id_given_twice_is_retired_once(hung):
    result = _merge(hung["survivor"], [hung["retired"], hung["retired"]])
    assert result["retired"] == [hung["retired"]] and result["moved"]["vote_agenda_items"] == 1


def test_merge_refuses_a_survivor_that_is_no_row(hung):
    with pytest.raises(ValueError, match="no agenda item"):
        _merge(hung["retired"] + 1_000_000, [hung["retired"]])
    assert _item(hung["retired"]) is not None


def test_merge_refuses_rows_of_two_meetings(hung):
    with db_cursor() as cur:
        other = _meeting(cur, hung["city"], "1932", date(2025, 12, 9))
        elsewhere = _row(cur, other, "CONSENT ITEM 5.\n" + TITLE, description=BODY)
    with pytest.raises(ValueError, match="another meeting"):
        _merge(hung["survivor"], [hung["retired"], elsewhere])
    assert _item(hung["retired"]) is not None and _item(elsewhere) is not None


def test_a_fault_part_way_leaves_everything_as_it_was(hung, monkeypatch):
    """One transaction: what was moved before the fault is back where it was."""
    from docket.services import hearings

    def fault(*args, **kwargs):
        raise RuntimeError("the hearing tables are away")

    monkeypatch.setattr(hearings, "move_item_link", fault)
    with pytest.raises(RuntimeError):
        _merge(hung["survivor"], [hung["retired"]])
    assert _item(hung["retired"]) is not None and _redirect(hung["retired"]) is None
    assert _column("SELECT agenda_item_id FROM vote_agenda_items WHERE id = %s", hung["vote_link"]) == [hung["retired"]]
    assert _column("SELECT agenda_item_id FROM transcript_segments WHERE id = %s", hung["segment"]) == [hung["retired"]]


def test_a_second_merge_of_the_same_group_is_a_no_op(hung):
    s = hung
    first = _merge(s["survivor"], [s["retired"]])
    record, survivor_row = _redirect(s["retired"]), _item(s["survivor"])
    second = _merge(s["survivor"], [s["retired"]])
    assert first["retired"] == [s["retired"]] and second["retired"] == []
    assert set(second["moved"].values()) == {0} and set(second["kept_back"].values()) == {0}
    assert _redirect(s["retired"]) == record and _item(s["survivor"]) == survivor_row
    assert _find()["groups"] == []


def test_two_retired_rows_each_get_their_record(hung):
    s = hung
    with db_cursor() as cur:
        third = _row(cur, s["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=1500)
        link = _vote_link(cur, s["vote"], third, confidence=0.95)
    result = _merge(s["survivor"], [s["retired"], third])
    assert result["retired"] == [s["retired"], third]
    assert _item(s["retired"]) is None and _item(third) is None
    # The first retired row's link went to the survivor; the third's, more confident, then took its place.
    assert _column("SELECT id FROM vote_agenda_items WHERE vote_id = %s", s["vote"]) == [link]
    assert _redirect(s["retired"])["kept_back"]["vote_agenda_items"] == []
    assert [row["id"] for row in _redirect(third)["kept_back"]["vote_agenda_items"]] == [s["vote_link"]]
    assert _redirect(third)["survivor_id"] == s["survivor"]


def test_a_chain_leads_to_the_last_survivor(hung):
    """A into B, then B into C: the address of A leads to C."""
    from docket.services.item_merge import get_redirect

    a, b = hung["retired"], hung["survivor"]
    with db_cursor() as cur:
        c = _row(cur, hung["meeting"], "CONSENT ITEM 5.\n" + TITLE, description=BODY, time=10)
    _merge(b, [a])
    result = _merge(c, [b])
    assert result["moved"]["agenda_item_redirects"] == 1
    assert get_redirect(a) == c and get_redirect(b) == c
    assert _redirect(a)["retired_row"]["video_timestamp_seconds"] == 900


def test_get_redirect_is_none_for_a_living_row_and_for_an_id_never_stored(hung):
    from docket.services.item_merge import get_redirect

    assert get_redirect(hung["survivor"]) is None
    _merge(hung["survivor"], [hung["retired"]])
    assert get_redirect(hung["retired"]) == hung["survivor"]
    assert get_redirect(hung["survivor"]) is None
    assert get_redirect(hung["retired"] + 1_000_000) is None


def test_the_groups_found_can_be_merged_and_none_is_found_after(hung):
    found = _find()
    assert [(g["survivor_id"], g["retired_ids"]) for g in found["groups"]] == [(hung["survivor"], [hung["retired"]])]
    for group in found["groups"]:
        _merge(group["survivor_id"], group["retired_ids"])
    assert _find()["totals"] == {"groups": 0, "rows_to_retire": 0, "numbers_differing": 0}


def test_the_sitemap_does_not_list_a_retired_id(hung):
    from docket.services import sitemap

    with db_cursor() as cur:
        cur.execute("UPDATE municipalities SET active = TRUE WHERE id = %s", (hung["city"],))
    try:
        listed = {row["id"] for row in sitemap.list_items(SLUG, 1)}
        assert {hung["survivor"], hung["retired"]} <= listed
        _merge(hung["survivor"], [hung["retired"]])
        listed = {row["id"] for row in sitemap.list_items(SLUG, 1)}
        assert hung["survivor"] in listed and hung["retired"] not in listed
    finally:
        with db_cursor() as cur:
            cur.execute("UPDATE municipalities SET active = FALSE WHERE id = %s", (hung["city"],))


# --- scripts/merge_duplicate_items.py ---------------------------------------------------


def _script_main():
    from scripts.merge_duplicate_items import main

    return main


ARGS = ["--city", SLUG, "--since", "2024-01-01", "--until", "2026-12-31"]


@pytest.fixture
def listed(hung) -> dict:
    """The fixture's pair, a withdrawn pair of ITEM 7 and two rows of ITEM 9 that differ."""
    s = hung
    with db_cursor() as cur:
        s["w1"] = _row(cur, s["meeting"], "ITEM 7.\n" + TITLE, description=BODY, time=100)
        s["w2"] = _row(cur, s["meeting"], "ITEM 7. WITHDRAWN\n" + TITLE, description=BODY, time=200, status="withdrawn")
        s["d1"] = _row(cur, s["meeting"], "ITEM 9.\n" + TITLE, description=BODY, time=300)
        s["d2"] = _row(cur, s["meeting"], "ITEM 9.\n" + TITLE, description=OTHER_BODY, time=400)
    return s


def _listing(s: dict) -> list[str]:
    return [
        f"city={SLUG} window=2024-01-01..2026-12-31",
        f"2025-12-02 clip 1931 item 5: rows {s['survivor']}, {s['retired']}; "
        f"survivor {s['survivor']} (the earliest video time); retires {s['retired']}",
        f"2025-12-02 clip 1931 item 7: rows {s['w1']}, {s['w2']}; "
        f"survivor {s['w2']} (the only withdrawn row); retires {s['w1']}",
        f"2025-12-02 clip 1931 item 9: same number, different text: rows {s['d1']} | {s['d2']}",
        "groups=2 rows to retire=2 numbers with different text=1",
    ]


def test_script_lists_the_groups_and_writes_nothing(listed, capsys, tmp_path):
    out = tmp_path / "merge-plan.txt"
    assert _script_main()([*ARGS, "--out", str(out)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [*_listing(listed), "nothing written"]
    assert out.read_text().splitlines() == _listing(listed)
    assert _item(listed["retired"]) is not None and _item(listed["w1"]) is not None
    assert _column("SELECT count(*) FROM agenda_item_redirects WHERE survivor_id = ANY(%s)",
                   [listed["survivor"], listed["w2"]]) == [0]


@pytest.mark.parametrize("flag", ["--apply", "--yes"])
def test_script_writes_only_with_both_apply_and_yes(listed, capsys, flag):
    assert _script_main()([*ARGS, flag]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [*_listing(listed), "nothing written; --apply --yes writes"]
    assert _item(listed["retired"]) is not None and _item(listed["w1"]) is not None


def test_script_merges_group_by_group_with_apply_and_yes(listed, capsys):
    from docket.services.item_merge import get_redirect

    s = listed
    assert _script_main()([*ARGS, "--apply", "--yes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        *_listing(s),
        f"2025-12-02 clip 1931 item 5: merged {s['retired']} into {s['survivor']}",
        f"2025-12-02 clip 1931 item 7: merged {s['w1']} into {s['w2']}",
        "groups merged=2 rows retired=2 faulted=0",
    ]
    assert get_redirect(s["retired"]) == s["survivor"] and get_redirect(s["w1"]) == s["w2"]
    assert _item(s["d1"]) is not None and _item(s["d2"]) is not None

    # A second run finds the differing rows and no group.
    assert _script_main()([*ARGS, "--apply", "--yes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        f"city={SLUG} window=2024-01-01..2026-12-31",
        f"2025-12-02 clip 1931 item 9: same number, different text: rows {s['d1']} | {s['d2']}",
        "groups=0 rows to retire=0 numbers with different text=1",
        "groups merged=0 rows retired=0 faulted=0",
    ]


def test_script_goes_on_after_a_group_that_faults_and_exits_1(listed, capsys, monkeypatch):
    from docket.services import item_merge
    from docket.services.item_merge import get_redirect

    s = listed
    real = item_merge.merge_group

    def merge(survivor_id, retired_ids):
        if survivor_id == s["survivor"]:
            raise RuntimeError("the first group faults\nwith a second line")
        return real(survivor_id, retired_ids)

    monkeypatch.setattr(item_merge, "merge_group", merge)
    assert _script_main()([*ARGS, "--apply", "--yes"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[len(_listing(s)):] == [
        "2025-12-02 clip 1931 item 5: FAULT, rolled back: the first group faults",
        f"2025-12-02 clip 1931 item 7: merged {s['w1']} into {s['w2']}",
        "groups merged=1 rows retired=1 faulted=1",
    ]
    assert get_redirect(s["retired"]) is None and get_redirect(s["w1"]) == s["w2"]


def test_script_takes_its_window_from_the_command_line(listed, capsys):
    assert _script_main()(["--city", SLUG, "--since", "2025-12-03", "--until", "2026-12-31"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"city={SLUG} window=2025-12-03..2026-12-31",
        "groups=0 rows to retire=0 numbers with different text=0",
        "nothing written",
    ]
    assert _script_main()(["--city", SLUG, "--since", "2024-01-01", "--until", "2025-12-01"]) == 0
    assert capsys.readouterr().out.splitlines()[1] == "groups=0 rows to retire=0 numbers with different text=0"


def test_script_exits_2_for_an_unknown_city(clean, capsys):
    assert _script_main()(["--city", "no_such_city", "--since", "2024-01-01", "--until", "2026-12-31"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "no_such_city" in captured.err
