"""docket.services.agenda_text and scripts/match_agenda_text.py: the fetch and the dry run.

The service lists a city's archived council meetings, brings their agenda
PDFs into a cache directory, and says what writing the PDFs' text onto the
stored rows would change (plan `birmingham-items-match-city-documents`, M3).
Nothing here makes a real request: `requests.get`, `time.sleep` and the PDF
reader are patched, and the cache files of the dry-run tests are written by
the tests. Every row is stored under a city of this file's own and deleted
after. The service's names are imported inside each test, so the file
collects before the service exists. Runs in the services tier (DATABASE_URL
names docket_test_*).
"""

from __future__ import annotations

import json
from datetime import date

import pytest
import requests

from docket.db import db_cursor
from docket.services.enrichment import enrich_agenda_item

SLUG = "test_agenda_text"
OTHER_SLUG = "test_agenda_text_other"
EDGE_SLUG = "test_agenda_text_edge"
SLUGS = (SLUG, OTHER_SLUG, EDGE_SLUG)

SINCE, UNTIL = date(2024, 1, 1), date(2026, 12, 31)
MAYOR = " (Submitted by the Mayor) (Recommended by the Director of Finance)**"
SHORT = "A Resolution commending the marching band of Ensley High School – the city’s own"


def _title(n) -> str:
    """An agenda title longer than the 255 characters the player keeps."""
    return (
        f"A Resolution authorizing the Mayor to execute agreement number {n} with Acme Paving Company, "
        "Birmingham, Alabama, in an amount not to exceed $125,000.00, for the resurfacing of streets "
        "in the Ensley neighborhood, said funds to come from the Capital Fund, and setting a public "
        f"hearing on January 6, 2026, to hear all interested parties on matter {n}"
    )


def _agenda(items) -> str:
    """Agenda text in pdfplumber's shape; items are (number, prefix, title, attribution)."""
    lines = ["REGULAR MEETING OF THE COUNCIL", "MINUTES NOT READY"]
    for number, prefix, title, attribution in items:
        lines += [f"{prefix}ITEM {number}.", title + attribution]
    lines += ["OLD AND NEW BUSINESS", "PRESENTATIONS", "REQUEST FROM THE PUBLIC", "ADJOURNMENT"]
    return "\n".join(lines) + "\n"


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE)
           ON CONFLICT (slug) DO UPDATE SET active = FALSE RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, external_id: str, day: date, *, kind: str = "council",
             agenda_url: str | None = "http://city.example/agenda.pdf") -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url, agenda_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, %s, 'http://x', %s) RETURNING id""",
        (city_id, external_id, day, kind, agenda_url),
    )
    return cur.fetchone()["id"]


_serial = iter(range(1, 10**6))


def _row(cur, meeting_id: int, title: str, *, number="1", description=None, consent=False,
         status="completed", sponsor=None, dollars=None, topic=None) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, description, is_consent,
                                     sponsor, dollars_amount, topic, processing_status, video_timestamp_seconds)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 60) RETURNING id""",
        (meeting_id, f"chapter-{next(_serial)}", number, title, description, consent,
         sponsor, dollars, topic, status),
    )
    return cur.fetchone()["id"]


def _player(cur, meeting_id: int, marker: str, title: str, **more) -> int:
    """A row as the video player gave it: marker, line break, text, cut at 255."""
    return _row(cur, meeting_id, f"{marker}\n{title}"[:255], **more)


def _as_ingest_stores(cur, meeting_id: int, number: str, title: str, attribution: str, consent: bool, *,
                      tail: str = "") -> int:
    """A PDF row holding what ingest stores for the parsed item, plus a tail on its description."""
    body = title + attribution
    enriched = enrich_agenda_item(title, body, consent)
    return _row(cur, meeting_id, enriched["clean_title"] or title, number=number, description=body + tail,
                consent=consent, sponsor=enriched["sponsor"] or "the Mayor", dollars=enriched["dollars_amount"],
                topic=enriched["topic"])


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = ANY(%s))",
            (list(SLUGS),),
        )
        cur.execute("DELETE FROM municipalities WHERE slug = ANY(%s)", (list(SLUGS),))


@pytest.fixture
def clean():
    _delete_cities()
    yield
    _delete_cities()


@pytest.fixture
def seeded(clean, tmp_path):
    """A city with three meetings the dry run plans and six it skips, and their cache."""
    cache = tmp_path / "cache"
    cache.mkdir()
    s: dict = {"cache": cache}
    with db_cursor() as cur:
        city = _city(cur, SLUG)

        # A, 2025: player rows. The PDF prints items 1 to 24.
        a = s["a"] = _meeting(cur, city, "1931", date(2025, 12, 2))
        pdf = [("1", "", _title(1), MAYOR), ("2", "P ", _title(2), MAYOR)]
        pdf += [(str(n), "CONSENT ", _title(n), MAYOR) for n in range(3, 23)]
        pdf += [("23", "CONSENT ", SHORT, ""), ("24", "CONSENT ", _title(24), MAYOR)]
        (cache / "1931.txt").write_text(_agenda(pdf))
        s["roll_call"] = _row(cur, a, "ROLL CALL")
        s["a1"] = _player(cur, a, "ITEM 1.", _title(1))
        s["a2"] = _player(cur, a, "P ITEM 2.", _title(2))
        s["a3"] = _player(cur, a, "CONSENT ITEM 3.", _title(3), consent=True)
        # Stored as not on the consent agenda; the PDF says it is.
        s["a4"] = _player(cur, a, "CONSENT ITEM 4.", _title(4), consent=False)
        s["a5"] = _player(cur, a, "CONSENT ITEM 5.", _title(5), consent=True)
        for n in range(6, 21):
            s[f"a{n}"] = _player(cur, a, f"CONSENT ITEM {n}.", _title(n), consent=True)
        s["a21_bare"] = _row(cur, a, "(ph)\t\tITEM 21.", consent=True, status="data_quality_skipped")
        s["a22_withdrawn"] = _player(cur, a, "CONSENT ITEM 22. WITHDRAWN", _title(22), consent=True, status="withdrawn")
        # Item 5 again, twice: the clerk placed three markers for one item.
        s["a5_again"] = _player(cur, a, "CONSENT ITEM 5.", _title(5), consent=True)
        s["a5_bare"] = _row(cur, a, "CONSENT ITEM 5.", consent=True, status="data_quality_skipped")
        # The PDF item has no dollar figure and no sponsor: both stored values would be lost.
        s["a23"] = _player(cur, a, "CONSENT ITEM 23.", SHORT, consent=True, sponsor="the Clerk", dollars=999)
        # Added on the floor: the PDF has no item 76.
        s["a76"] = _player(cur, a, "ADDENDUM ITEM 76.", "A Resolution the council added on the floor")

        # B, 2026: PDF rows. Item 51 holds a heading on its description; item 52 was swallowed.
        b = s["b"] = _meeting(cur, city, "1993", date(2026, 6, 2))
        (cache / "1993.txt").write_text(_agenda([
            ("51", "CONSENT ", _title(51), MAYOR), ("52", "CONSENT ", _title(52), MAYOR), ("53", "", _title(53), MAYOR)]))
        s["b51"] = _as_ingest_stores(cur, b, "51", _title(51), MAYOR, True, tail=" CONSIDERATION OF CONSENT AGENDA")
        s["b53"] = _as_ingest_stores(cur, b, "53", _title(53), MAYOR, False)
        s["b_minutes"] = _row(cur, b, "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: May 5, 2026", number=None)

        # C, 2024: player rows.
        c = s["c"] = _meeting(cur, city, "1700", date(2024, 3, 5))
        (cache / "1700.txt").write_text(_agenda([("1", "", _title(1), MAYOR), ("2", "", _title(2), MAYOR)]))
        s["c1"] = _player(cur, c, "ITEM 1.", _title(1))
        s["c2"] = _player(cur, c, "ITEM 2.", _title(2))

        # Skipped, each for its own reason.
        s["no_agenda"] = _meeting(cur, city, "1650", date(2024, 2, 6), agenda_url=None)
        (cache / "1650.skip").write_text("no agenda\n")
        s["fetch_failed"] = _meeting(cur, city, "1651", date(2024, 2, 13))
        (cache / "1651.skip").write_text("fetch failed: 404 Client Error\n")
        s["not_fetched"] = _meeting(cur, city, "1652", date(2024, 2, 20))
        no_marker = s["no_marker"] = _meeting(cur, city, "1653", date(2024, 2, 27))
        (cache / "1653.txt").write_text("REGULAR MEETING OF THE COUNCIL\nMINUTES NOT READY\n")
        _player(cur, no_marker, "ITEM 1.", _title(1))
        s["no_items"] = _meeting(cur, city, "1654", date(2024, 3, 12))
        (cache / "1654.txt").write_text(_agenda([("1", "", _title(1), MAYOR)]))
        twice = s["number_twice"] = _meeting(cur, city, "1655", date(2024, 3, 19))
        (cache / "1655.txt").write_text(_agenda([("1", "", _title(1), MAYOR), ("1", "", _title(2), MAYOR)]))
        _player(cur, twice, "ITEM 1.", _title(1))

        # Not this window's: a committee, an upcoming row, a meeting before the window, another city.
        for external_id, day, kind in (("1660", date(2024, 4, 2), "committee"),
                                       ("event-900", date(2026, 12, 15), "council"),
                                       ("1600", date(2023, 12, 19), "council")):
            _player(cur, _meeting(cur, city, external_id, day, kind=kind), "ITEM 1.", _title(1))
            (cache / f"{external_id}.txt").write_text(_agenda([("1", "", _title(1), MAYOR)]))
        _player(cur, _meeting(cur, _city(cur, OTHER_SLUG), "1931", date(2025, 12, 2)), "ITEM 1.", _title(1))
    return s


def _plan(s: dict) -> dict:
    from docket.services.agenda_text import plan_window

    return plan_window(SLUG, SINCE, UNTIL, s["cache"])


def _by_clip(plan: dict) -> dict:
    return {m["clip"]: m for m in plan["meetings"]}


def _checksum() -> str:
    with db_cursor() as cur:
        cur.execute("SELECT md5(COALESCE(string_agg(a::text, '|' ORDER BY a.id), '')) AS h FROM agenda_items a")
        return cur.fetchone()["h"]


# --- list_window ---------------------------------------------------------------


def test_window_is_the_citys_archived_council_meetings_newest_first(seeded):
    from docket.services.agenda_text import list_window

    listed = list_window(SLUG, SINCE, UNTIL)
    assert [m["external_id"] for m in listed] == ["1993", "1931", "1655", "1654", "1700", "1653", "1652", "1651", "1650"]
    assert listed[0] == {"id": seeded["b"], "external_id": "1993", "meeting_date": date(2026, 6, 2),
                         "agenda_url": "http://city.example/agenda.pdf"}
    assert listed[-1]["agenda_url"] is None


def test_window_bounds_are_both_inside(seeded):
    from docket.services.agenda_text import list_window

    assert [m["external_id"] for m in list_window(SLUG, date(2024, 3, 5), date(2024, 3, 12))] == ["1654", "1700"]
    assert [m["external_id"] for m in list_window(SLUG, date(2023, 12, 19), date(2023, 12, 19))] == ["1600"]


def test_window_of_an_unknown_city_is_refused(clean):
    from docket.services.agenda_text import list_window

    with pytest.raises(ValueError, match="no_such_city"):
        list_window("no_such_city", SINCE, UNTIL)


# --- plan_window ----------------------------------------------------------------


def test_plan_names_each_meeting_and_why_it_is_skipped(seeded):
    plan = _plan(seeded)
    assert (plan["slug"], plan["since"], plan["until"]) == (SLUG, SINCE, UNTIL)
    assert {m["clip"]: (m["status"], m["reason"]) for m in plan["meetings"]} == {
        "1993": ("planned", None),
        "1931": ("planned", None),
        "1700": ("planned", None),
        "1650": ("skipped", "no agenda"),
        "1651": ("skipped", "fetch failed"),
        "1652": ("skipped", "not fetched"),
        "1653": ("skipped", "no marker found in the text"),
        "1654": ("skipped", "no stored items"),
        "1655": ("skipped", "number twice in PDF"),
    }
    assert [m["clip"] for m in plan["meetings"]][:2] == ["1993", "1931"]
    for meeting in plan["meetings"]:
        if meeting["status"] == "skipped":
            assert meeting["changes"] == [] and meeting["inserts"] == [] and meeting["unmatched"] == []
    totals = plan["totals"]
    assert (totals["meetings"], totals["meetings_planned"]) == (9, 3)
    assert totals["meetings_skipped"] == {
        "no agenda": 1, "fetch failed": 1, "not fetched": 1, "no marker found in the text": 1,
        "no stored items": 1, "number twice in PDF": 1,
    }


def test_plan_counts_rows_by_outcome(seeded):
    plan = _plan(seeded)
    assert plan["totals"]["rows_by_outcome"] == {
        "pdf_row": 2, "not_an_item": 2, "not_in_pdf": 1, "addendum_bare": 0,
        "matched_number_only": 2, "matched_text": 25, "text_differs": 0, "tail_differs": 0,
    }
    assert _by_clip(plan)["1931"]["rows_by_outcome"] == {
        "not_an_item": 1, "matched_text": 23, "matched_number_only": 2, "not_in_pdf": 1}
    assert _by_clip(plan)["1993"]["rows_by_outcome"] == {"pdf_row": 2, "not_an_item": 1}


def test_plan_lists_old_and_new_values_of_each_row_that_would_change(seeded):
    plan = _plan(seeded)
    a = {c["id"]: c for c in _by_clip(plan)["1931"]["changes"]}
    assert seeded["roll_call"] not in a and seeded["a76"] not in a
    assert len(a) == 25

    cut = a[seeded["a3"]]
    assert cut["outcome"] == "matched_text" and cut["processing_status"] == "completed"
    assert cut["old"] == {"title": f"CONSENT ITEM 3.\n{_title(3)}"[:255], "description": None, "is_consent": True,
                          "sponsor": None, "dollars_amount": None, "topic": None}
    expected = enrich_agenda_item(_title(3), _title(3) + MAYOR, True)
    assert cut["new"] == {"title": f"CONSENT ITEM 3.\n{_title(3)}", "description": _title(3) + MAYOR,
                          "is_consent": True, "sponsor": "the Mayor", "dollars_amount": expected["dollars_amount"],
                          "topic": expected["topic"]}
    assert float(cut["new"]["dollars_amount"]) == 125000.0

    bare = a[seeded["a21_bare"]]
    assert (bare["outcome"], bare["processing_status"]) == ("matched_number_only", "data_quality_skipped")
    assert bare["new"]["title"] == f"(ph)\t\tITEM 21.\n{_title(21)}"
    assert a[seeded["a22_withdrawn"]]["new"]["title"] == f"CONSENT ITEM 22. WITHDRAWN\n{_title(22)}"
    assert a[seeded["a4"]]["old"]["is_consent"] is False and a[seeded["a4"]]["new"]["is_consent"] is True


def test_plan_changes_a_pdf_row_only_where_it_differs(seeded):
    b = _by_clip(_plan(seeded))["1993"]
    assert [c["id"] for c in b["changes"]] == [seeded["b51"]]
    change = b["changes"][0]
    assert change["outcome"] == "pdf_row"
    assert change["old"]["description"] == _title(51) + MAYOR + " CONSIDERATION OF CONSENT AGENDA"
    assert change["new"]["description"] == _title(51) + MAYOR
    assert {k: v for k, v in change["old"].items() if k != "description"} == {
        k: v for k, v in change["new"].items() if k != "description"}


def test_plan_lists_a_swallowed_item_for_insertion(seeded):
    plan = _plan(seeded)
    expected = enrich_agenda_item(_title(52), _title(52) + MAYOR, True)
    assert _by_clip(plan)["1993"]["inserts"] == [{
        "external_id": "agenda-1993-52",
        "item_number": "52",
        "title": _title(52),
        "description": _title(52) + MAYOR,
        "is_consent": True,
        "sponsor": "the Mayor",
        "dollars_amount": expected["dollars_amount"],
        "topic": expected["topic"],
        "significance_score": expected["significance_score"],
        "consent_placement_score": expected["consent_placement_score"],
    }]
    # Item 24 of the player meeting has no row either, and is not listed: its rows are player rows.
    assert _by_clip(plan)["1931"]["inserts"] == []
    assert plan["totals"]["items_to_insert"] == 1


def test_plan_lists_each_unmatched_row_with_the_text_it_was_compared_with(seeded):
    plan = _plan(seeded)
    assert _by_clip(plan)["1931"]["unmatched"] == [{
        "id": seeded["a76"],
        "outcome": "not_in_pdf",
        "stored_title": "ADDENDUM ITEM 76.\nA Resolution the council added on the floor",
        "pdf_title": None,
        "differs_at": None,
        "stored_near": None,
        "pdf_near": None,
    }]
    totals = plan["totals"]
    assert (totals["unmatched_rows"], totals["marker_rows"]) == (1, 28)
    assert totals["unmatched_share"] == pytest.approx(1 / 28)
    assert plan["stop"] is False


def test_plan_totals_of_what_would_change(seeded):
    totals = _plan(seeded)["totals"]
    assert totals["rows_to_change"] == 28
    assert totals["rows_to_change_by_year"] == {2024: 2, 2025: 25, 2026: 1}
    assert (totals["ai_rerun_rows"], totals["before_ai_rerun_rows"]) == (26, 2)
    assert totals["ai_rerun_rows_by_status"] == {"completed": 23, "data_quality_skipped": 2, "withdrawn": 1}
    assert totals["before_ai_rerun_rows_by_status"] == {"completed": 2}
    assert (totals["merge_groups"], totals["merge_rows_to_retire"]) == (1, 2)
    # 26 player rows gain a sponsor and a23 loses one; 26 gain a dollar figure and a23 loses one.
    assert totals["columns_to_change"]["is_consent"] == 1
    assert totals["columns_to_change"]["sponsor"] == 27
    assert totals["columns_to_change"]["dollars_amount"] == 27
    assert totals["values_to_become_empty"] == [
        {"id": seeded["a23"], "column": "sponsor"}, {"id": seeded["a23"], "column": "dollars_amount"}]
    long_rows = [1, 2, 3, 4, 5, 5, 5, *range(6, 23)]
    added = sum(len((_title(n) + MAYOR).encode()) for n in long_rows) + len(SHORT.encode())
    added += sum(len((_title(n) + MAYOR).encode()) for n in (1, 2)) - len(" CONSIDERATION OF CONSENT AGENDA")
    assert totals["description_bytes_to_add"] == added


def test_plan_counts_topic_changes_by_what_ingest_would_store(seeded):
    plan = _plan(seeded)
    changes = [c for m in plan["meetings"] for c in m["changes"]]
    assert plan["totals"]["columns_to_change"]["topic"] == sum(
        1 for c in changes if c["old"]["topic"] != c["new"]["topic"])


def test_plan_lists_the_rows_one_pdf_item_was_matched_to(seeded):
    plan = _plan(seeded)
    assert _by_clip(plan)["1931"]["merge_groups"] == [[seeded["a5"], seeded["a5_again"], seeded["a5_bare"]]]
    assert _by_clip(plan)["1700"]["merge_groups"] == []


def test_plan_reads_the_hearing_of_old_title_against_new(seeded):
    # The words "setting a public hearing" lie past the cut of every long title: 26 rows
    # are newly read. a23's title sets no hearing and b51's title does not change.
    assert _plan(seeded)["totals"]["hearings"] == {
        "newly_read": 26, "date_newly_found": 0, "no_longer_read": 0, "date_differs": 0, "same": 2}


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("ITEM 1.\nA Resolution on paving", "ITEM 1.\nA Resolution setting a public hearing on January 6, 2026", "newly_read"),
        ("ITEM 1.\nA Resolution setting a public hearing", "ITEM 1.\nA Resolution setting a public hearing on January 6, 2026", "date_newly_found"),
        ("ITEM 1.\nA Resolution setting a public hearing on January 6, 2026", "ITEM 1.\nA Resolution on paving", "no_longer_read"),
        ("ITEM 1.\nA Resolution setting a public hearing on January 6, 2026", "ITEM 1.\nA Resolution setting a public hearing on January 13, 2026", "date_differs"),
        ("ITEM 1.\nA Resolution setting a public hearing on January 6, 2026", "ITEM 1.\nA Resolution setting a public hearing on January 6, 2026, at 9:30", "same"),
        ("ITEM 1.\nA Resolution setting a public hearing", "ITEM 1.\nA Resolution setting a public hearing to be scheduled", "same"),
        ("ITEM 1.\nA Resolution on paving", "ITEM 1.\nA Resolution on paving streets", "same"),
    ],
)
def test_hearing_reading_of_two_titles(old, new, expected):
    from docket.services.agenda_text import _hearing_change

    assert _hearing_change(old, new) == expected


def test_plan_does_not_change_a_row_that_already_holds_the_text(seeded):
    """Rows as the apply of a later milestone leaves them are matched again and not changed."""
    plan = _plan(seeded)
    with db_cursor() as cur:
        for meeting in plan["meetings"]:
            for change in meeting["changes"]:
                new = change["new"]
                cur.execute(
                    """UPDATE agenda_items SET title = %s, description = %s, is_consent = %s, sponsor = %s,
                                               dollars_amount = %s, topic = %s WHERE id = %s""",
                    (new["title"], new["description"], new["is_consent"], new["sponsor"],
                     new["dollars_amount"], new["topic"], change["id"]),
                )
    again = _plan(seeded)
    assert [c for m in again["meetings"] for c in m["changes"]] == []
    assert again["totals"]["rows_to_change"] == 0
    # A bare marker now holds text, so it is matched on text; nothing else moves, and the
    # share is over every row with a marker, so it does not move once rows hold a description.
    assert again["totals"]["rows_by_outcome"] == {
        **plan["totals"]["rows_by_outcome"], "matched_number_only": 0, "matched_text": 27}
    assert again["totals"]["merge_groups"] == 1
    assert (again["totals"]["unmatched_rows"], again["totals"]["marker_rows"]) == (1, 28)
    assert again["stop"] is False


def _edge(cache, rows: int, unmatched: int, *, clip: str = "1800", day: date = date(2025, 3, 4), slug: str = EDGE_SLUG):
    """One more meeting: `rows` player rows, `unmatched` of them holding another item's text."""
    with db_cursor() as cur:
        meeting = _meeting(cur, _city(cur, slug), clip, day)
        ids = []
        for n in range(1, rows + 1):
            text = "An Ordinance of another matter altogether, number %d" % n if n <= unmatched else _title(n)
            ids.append(_player(cur, meeting, f"ITEM {n}.", text))
    (cache / f"{clip}.txt").write_text(_agenda([(str(n), "", _title(n), MAYOR) for n in range(1, rows + 1)]))
    return ids


def test_meeting_above_a_quarter_unmatched_is_skipped_and_its_rows_listed(seeded):
    ids = _edge(seeded["cache"], 4, 2, slug=SLUG)
    plan = _plan(seeded)
    meeting = _by_clip(plan)["1800"]
    assert (meeting["status"], meeting["reason"]) == ("skipped", "unmatched share above 25%")
    assert meeting["changes"] == [] and meeting["inserts"] == [] and meeting["merge_groups"] == []
    assert [(u["id"], u["outcome"]) for u in meeting["unmatched"]] == [(ids[0], "text_differs"), (ids[1], "text_differs")]
    first = meeting["unmatched"][0]
    assert first["pdf_title"] == _title(1)
    assert first["differs_at"] == len("ITEM 1.\nA")
    assert first["stored_near"] == "ITEM 1.\nAn Ordinance of anoth"
    assert first["pdf_near"] == "A Resolution authorizi"
    totals = plan["totals"]
    assert totals["meetings_skipped"]["unmatched share above 25%"] == 1
    assert totals["meetings_planned"] == 3
    # Its rows are counted by outcome and in the share; nothing of it is counted as a change.
    assert totals["rows_by_outcome"]["text_differs"] == 2 and totals["rows_by_outcome"]["matched_text"] == 27
    assert (totals["unmatched_rows"], totals["marker_rows"]) == (3, 32)
    assert totals["rows_to_change"] == 28
    assert plan["stop"] is True


def test_meeting_at_exactly_a_quarter_unmatched_is_planned(clean, tmp_path):
    from docket.services.agenda_text import plan_window

    _edge(tmp_path, 4, 1)
    plan = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)
    assert plan["meetings"][0]["status"] == "planned"
    assert len(plan["meetings"][0]["changes"]) == 3
    assert plan["stop"] is True


@pytest.mark.parametrize("rows, stop", [(20, False), (19, True)])
def test_stop_is_above_five_percent_unmatched(clean, tmp_path, rows, stop):
    from docket.services.agenda_text import plan_window

    _edge(tmp_path, rows, 1)
    plan = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)
    assert plan["totals"]["unmatched_share"] == pytest.approx(1 / rows)
    assert plan["stop"] is stop
    # Stopped or not, the plan is whole: the operator reads what would have changed.
    assert plan["meetings"][0]["status"] == "planned"


@pytest.mark.parametrize("day, counted", [(date(2025, 1, 1), "ai_rerun_rows"), (date(2024, 12, 31), "before_ai_rerun_rows")])
def test_rows_of_2025_and_later_are_the_ai_reruns_count(clean, tmp_path, day, counted):
    from docket.services.agenda_text import plan_window

    _edge(tmp_path, 4, 0, day=day)
    totals = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)["totals"]
    assert {k: totals[k] for k in ("ai_rerun_rows", "before_ai_rerun_rows")} == {
        "ai_rerun_rows": 0, "before_ai_rerun_rows": 0, counted: 4}
    assert totals[f"{counted}_by_status"] == {"completed": 4}


def test_an_unmatched_row_is_in_no_merge_group(clean, tmp_path):
    from docket.services.agenda_text import plan_window

    ids = _edge(tmp_path, 8, 0)
    with db_cursor() as cur:
        cur.execute("SELECT meeting_id FROM agenda_items WHERE id = %s", (ids[0],))
        meeting = cur.fetchone()["meeting_id"]
        _row(cur, meeting, "ADDENDUM ITEM 2.")
        again = _player(cur, meeting, "ITEM 3.", _title(3))
    plan = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)
    assert plan["meetings"][0]["status"] == "planned"
    assert plan["meetings"][0]["merge_groups"] == [[ids[2], again]]


def test_the_values_are_the_enrichments(seeded, monkeypatch):
    """The cleaned title and the enriched sponsor are used, and the parsed ones only when those are empty."""
    from docket.services import agenda_text

    def enriching(title, description, is_consent):
        return {"clean_title": "CLEAN " + title, "sponsor": "Councilor Smith", "dollars_amount": 5, "topic": "t",
                "significance_score": 1.0, "consent_placement_score": 2.0}

    monkeypatch.setattr(agenda_text, "enrich_agenda_item", enriching)
    plan = _plan(seeded)
    change = next(c for c in _by_clip(plan)["1931"]["changes"] if c["id"] == seeded["a3"])
    assert change["new"]["title"] == "CONSENT ITEM 3.\nCLEAN " + _title(3)
    assert (change["new"]["sponsor"], change["new"]["dollars_amount"], change["new"]["topic"]) == ("Councilor Smith", 5, "t")
    insert = _by_clip(plan)["1993"]["inserts"][0]
    assert (insert["title"], insert["sponsor"]) == ("CLEAN " + _title(52), "Councilor Smith")
    assert (insert["dollars_amount"], insert["topic"]) == (5, "t")
    assert (insert["significance_score"], insert["consent_placement_score"]) == (1.0, 2.0)

    def empty(title, description, is_consent):
        return {**enriching(title, description, is_consent), "clean_title": "", "sponsor": None}

    monkeypatch.setattr(agenda_text, "enrich_agenda_item", empty)
    insert = _by_clip(_plan(seeded))["1993"]["inserts"][0]
    assert (insert["title"], insert["sponsor"]) == (_title(52), "the Mayor")


def test_tail_that_differs_is_listed_with_the_place(clean, tmp_path):
    from docket.services.agenda_text import plan_window

    with db_cursor() as cur:
        meeting = _meeting(cur, _city(cur, EDGE_SLUG), "1800", date(2025, 3, 4))
        amended = _player(cur, meeting, "ITEM 1.", _title(1).replace("$125,000.00", "$150,000.00"))
        for n in range(2, 6):
            _player(cur, meeting, f"ITEM {n}.", _title(n))
        _row(cur, meeting, "ADDENDUM ITEM 2.")
    (tmp_path / "1800.txt").write_text(_agenda([(str(n), "", _title(n), MAYOR) for n in range(1, 6)]))
    unmatched = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)["meetings"][0]["unmatched"]
    assert [u["outcome"] for u in unmatched] == ["tail_differs", "addendum_bare"]
    stored = unmatched[0]["stored_title"]
    assert unmatched[0]["id"] == amended
    assert stored[unmatched[0]["differs_at"] - 2: unmatched[0]["differs_at"] + 1] == "$15"
    assert "$150,000.00" in unmatched[0]["stored_near"] and "$125,000.00" in unmatched[0]["pdf_near"]
    assert unmatched[1]["pdf_title"] == _title(2) and unmatched[1]["differs_at"] is None


def test_plan_of_an_unknown_city_is_refused(clean, tmp_path):
    from docket.services.agenda_text import plan_window

    with pytest.raises(ValueError, match="no_such_city"):
        plan_window("no_such_city", SINCE, UNTIL, tmp_path)


@pytest.mark.parametrize("call", ["plan_window", "list_window"])
def test_reads_are_made_in_a_read_only_transaction(seeded, monkeypatch, call):
    from psycopg2.extras import RealDictCursor

    from docket.services import agenda_text

    made: list[str] = []

    class RecordingDict(RealDictCursor):
        def execute(self, query, vars=None):
            made.append(query if isinstance(query, str) else query.decode())
            return super().execute(query, vars)

    monkeypatch.setattr(agenda_text.psycopg2.extras, "RealDictCursor", RecordingDict)
    if call == "plan_window":
        agenda_text.plan_window(SLUG, SINCE, UNTIL, seeded["cache"])
    else:
        agenda_text.list_window(SLUG, SINCE, UNTIL)
    statements = [" ".join(s.split()) for s in made]
    assert statements[0] == "SET TRANSACTION READ ONLY"
    assert all(s.startswith("SELECT") for s in statements[1:]) and len(statements) > 1


def test_plan_writes_nothing(seeded):
    before = _checksum()
    _plan(seeded)
    assert _checksum() == before


# --- fetch_agendas --------------------------------------------------------------

PDF = b"%PDF-1.7 the bytes of an agenda"


class _Response:
    def __init__(self, content=PDF, status=200):
        self.content = content
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Client Error")


@pytest.fixture
def web(monkeypatch):
    """Patch the request, the pause and the PDF reader; record them in the order made."""
    from docket.services import agenda_text

    calls: list = []
    answers: dict = {}

    def get(url, **kwargs):
        calls.append(("get", url))
        answer = answers.get(url, _Response())
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(agenda_text.requests, "get", get)
    monkeypatch.setattr(agenda_text.time, "sleep", lambda seconds: calls.append(("sleep", seconds)))
    monkeypatch.setattr(agenda_text, "extract_text_from_pdf", lambda content: "text of " + content.decode())
    return calls, answers


def _m(clip: str, url: str | None = "default") -> dict:
    return {"id": int(clip), "external_id": clip, "meeting_date": date(2025, 1, 7),
            "agenda_url": f"http://city.example/{clip}.pdf" if url == "default" else url}


def test_fetch_saves_the_pdf_and_its_text_and_pauses_after_each_request(web, tmp_path):
    from docket.services.agenda_text import fetch_agendas

    calls, _ = web
    cache = tmp_path / "made" / "by-the-fetch"
    results = fetch_agendas([_m("1931"), _m("1932")], cache)
    assert results == [{"clip": "1931", "status": "fetched", "reason": None},
                       {"clip": "1932", "status": "fetched", "reason": None}]
    assert calls == [("get", "http://city.example/1931.pdf"), ("sleep", 2.0),
                     ("get", "http://city.example/1932.pdf"), ("sleep", 2.0)]
    assert (cache / "1931.pdf").read_bytes() == PDF
    assert (cache / "1931.txt").read_text() == "text of " + PDF.decode()


@pytest.mark.parametrize("asked, slept", [(0.0, 2.0), (1.9, 2.0), (2.0, 2.0), (5.5, 5.5)])
def test_fetch_never_pauses_less_than_two_seconds(web, tmp_path, asked, slept):
    from docket.services.agenda_text import fetch_agendas

    calls, _ = web
    fetch_agendas([_m("1931")], tmp_path, delay=asked)
    assert calls[-1] == ("sleep", slept)


def test_fetch_does_not_ask_for_a_file_it_has(web, tmp_path):
    from docket.services.agenda_text import fetch_agendas

    calls, _ = web
    fetch_agendas([_m("1931")], tmp_path)
    del calls[:]
    assert fetch_agendas([_m("1931")], tmp_path) == [{"clip": "1931", "status": "cached", "reason": None}]
    assert calls == []


def test_fetch_records_a_meeting_with_no_agenda_and_makes_no_request(web, tmp_path):
    from docket.services.agenda_text import fetch_agendas

    calls, _ = web
    assert fetch_agendas([_m("1650", None)], tmp_path) == [{"clip": "1650", "status": "skipped", "reason": "no agenda"}]
    assert calls == []
    assert (tmp_path / "1650.skip").read_text() == "no agenda\n"
    assert not (tmp_path / "1650.txt").exists()


@pytest.mark.parametrize(
    "answer, reason",
    [
        (_Response(status=404), "fetch failed: 404 Client Error"),
        (requests.ConnectionError("no answer"), "fetch failed: no answer"),
        (_Response(content=b"<html>Not here</html>"), "fetch failed: the body is not a PDF"),
    ],
)
def test_fetch_records_a_failure_and_still_pauses(web, tmp_path, answer, reason):
    from docket.services.agenda_text import fetch_agendas

    calls, answers = web
    answers["http://city.example/1972.pdf"] = answer
    results = fetch_agendas([_m("1972"), _m("1931")], tmp_path)
    assert results == [{"clip": "1972", "status": "skipped", "reason": reason},
                       {"clip": "1931", "status": "fetched", "reason": None}]
    assert calls[:2] == [("get", "http://city.example/1972.pdf"), ("sleep", 2.0)]
    assert (tmp_path / "1972.skip").read_text() == reason + "\n"
    assert not (tmp_path / "1972.txt").exists() and not (tmp_path / "1972.pdf").exists()


def test_fetch_records_a_pdf_whose_text_cannot_be_read(web, tmp_path, monkeypatch):
    from docket.services import agenda_text

    def broken(content):
        raise RuntimeError("damaged")

    monkeypatch.setattr(agenda_text, "extract_text_from_pdf", broken)
    results = agenda_text.fetch_agendas([_m("1931")], tmp_path)
    assert results == [{"clip": "1931", "status": "skipped",
                        "reason": "fetch failed: the PDF's text could not be read: damaged"}]
    assert not (tmp_path / "1931.txt").exists()


def test_fetch_does_not_retry_a_skip_unless_told(web, tmp_path):
    from docket.services.agenda_text import fetch_agendas

    calls, answers = web
    answers["http://city.example/1972.pdf"] = _Response(status=404)
    fetch_agendas([_m("1972")], tmp_path)
    del calls[:]
    answers.clear()
    assert fetch_agendas([_m("1972")], tmp_path) == [
        {"clip": "1972", "status": "skipped", "reason": "fetch failed: 404 Client Error"}]
    assert calls == []
    assert fetch_agendas([_m("1972")], tmp_path, retry_skipped=True) == [
        {"clip": "1972", "status": "fetched", "reason": None}]
    assert calls == [("get", "http://city.example/1972.pdf"), ("sleep", 2.0)]
    assert not (tmp_path / "1972.skip").exists() and (tmp_path / "1972.txt").exists()


def test_fetch_copies_a_seed_file_in_place_of_a_download(web, tmp_path):
    from docket.services.agenda_text import fetch_agendas

    calls, _ = web
    seed, cache = tmp_path / "seed", tmp_path / "cache"
    seed.mkdir()
    (seed / "agenda-1931.pdf").write_bytes(b"%PDF-1.4 seeded")
    # A seed file that is not a PDF (the spike saved an empty one for clip 1972) is not used.
    (seed / "agenda-1972.pdf").write_bytes(b"")
    results = fetch_agendas([_m("1931"), _m("1972"), _m("1650", None)], cache, seed_dir=seed)
    assert [(r["clip"], r["status"]) for r in results] == [("1931", "seeded"), ("1972", "fetched"), ("1650", "skipped")]
    assert calls == [("get", "http://city.example/1972.pdf"), ("sleep", 2.0)]
    assert (cache / "1931.pdf").read_bytes() == b"%PDF-1.4 seeded"
    assert (cache / "1931.txt").read_text() == "text of %PDF-1.4 seeded"
    assert (cache / "1972.pdf").read_bytes() == PDF


def test_fetch_seeds_a_meeting_that_has_no_agenda_link(web, tmp_path):
    from docket.services.agenda_text import fetch_agendas

    seed = tmp_path / "seed"
    seed.mkdir()
    (seed / "agenda-1650.pdf").write_bytes(PDF)
    assert fetch_agendas([_m("1650", None)], tmp_path / "cache", seed_dir=seed)[0]["status"] == "seeded"


# --- scripts/match_agenda_text.py ------------------------------------------------


def _script_main():
    from scripts.match_agenda_text import main

    return main


def _window_args(s: dict | None = None, slug: str = SLUG) -> list[str]:
    args = ["--city", slug, "--since", "2024-01-01", "--until", "2026-12-31"]
    return args + (["--cache", str(s["cache"])] if s else [])


def test_dry_run_prints_the_totals_and_writes_nothing(seeded, capsys):
    before = _checksum()
    assert _script_main()(["dry-run", *_window_args(seeded)]) == 0
    assert _checksum() == before
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"city={SLUG} window=2024-01-01..2026-12-31 meetings=9"
    assert lines[1] == "planned=3 skipped=6"
    assert "skipped, no agenda=1" in lines and "skipped, number twice in PDF=1" in lines
    assert ("rows by outcome: pdf_row=2 not_an_item=2 not_in_pdf=1 addendum_bare=0 matched_number_only=2 "
            "matched_text=25 text_differs=0 tail_differs=0") in lines
    assert "rows that would change=28 (2024=2, 2025=25, 2026=1)" in lines
    assert "items to insert=1" in lines
    assert "unmatched=1 of 28 rows with a marker (3.57%)" in lines
    assert any(line.startswith("values that would change: is_consent=1 sponsor=27 dollars_amount=27 topic=") for line in lines)
    assert "values that would become empty=2" in lines
    assert f"would become empty: item {seeded['a23']} sponsor" in lines
    assert f"would become empty: item {seeded['a23']} dollars_amount" in lines
    assert ("hearings, old title against new: newly read=26 date newly found=0 no longer read=0 "
            "date differs=0 same=2") in lines
    assert "merge groups=1 rows a merge would retire=2" in lines
    assert "changed rows dated 2025-01-01 or later=26 (completed=23, data_quality_skipped=2, withdrawn=1)" in lines
    assert "changed rows dated before 2025-01-01=2 (completed=2)" in lines
    assert any(line.startswith("description bytes to add=") for line in lines)
    assert "skipped: 2024-02-13 clip 1651 fetch failed" in lines
    assert lines[-1] == "nothing written"
    assert not any(line.startswith("STOP") for line in lines)


def test_dry_run_saves_the_whole_plan_as_json_lines(seeded, tmp_path, capsys):
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_window_args(seeded), "--out", str(out)]) == 0
    lines = [json.loads(line) for line in out.read_text().splitlines()]
    assert lines[0]["kind"] == "totals" and lines[0]["stop"] is False
    assert lines[0]["totals"]["rows_to_change"] == 28
    assert (lines[0]["slug"], lines[0]["since"], lines[0]["until"]) == (SLUG, "2024-01-01", "2026-12-31")
    meetings = {line["clip"]: line for line in lines[1:]}
    assert len(lines) == 10 and all(line["kind"] == "meeting" for line in lines[1:])
    change = next(c for c in meetings["1931"]["changes"] if c["id"] == seeded["a3"])
    assert change["old"]["title"] == f"CONSENT ITEM 3.\n{_title(3)}"[:255]
    assert change["new"]["description"] == _title(3) + MAYOR
    assert meetings["1931"]["unmatched"][0]["stored_title"].startswith("ADDENDUM ITEM 76.")
    assert meetings["1993"]["inserts"][0]["external_id"] == "agenda-1993-52"
    assert meetings["1650"]["reason"] == "no agenda" and meetings["1931"]["date"] == "2025-12-02"


def test_dry_run_above_the_threshold_exits_4_with_the_stop_line(seeded, tmp_path, capsys):
    _edge(seeded["cache"], 4, 2, slug=SLUG)
    before = _checksum()
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_window_args(seeded), "--out", str(out)]) == 4
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == "STOP: unmatched share 9.38% is above 5%"
    assert lines[-2] == "nothing written"
    assert "skipped: 2025-03-04 clip 1800 unmatched share above 25%" in lines
    # The plan is still saved, so the operator can read every unmatched row.
    assert json.loads(out.read_text().splitlines()[0])["stop"] is True
    assert _checksum() == before


def test_dry_run_of_a_window_with_no_meeting_prints_zero(clean, tmp_path, capsys):
    with db_cursor() as cur:
        _city(cur, EDGE_SLUG)
    assert _script_main()(["dry-run", *_window_args(slug=EDGE_SLUG), "--cache", str(tmp_path / "none")]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"city={EDGE_SLUG} window=2024-01-01..2026-12-31 meetings=0"
    assert "unmatched=0 of 0 rows with a marker (0.00%)" in lines
    assert lines[-1] == "nothing written"
    assert not (tmp_path / "none").exists()


@pytest.mark.parametrize("command", ["dry-run", "fetch"])
def test_script_exits_2_for_an_unknown_city(clean, tmp_path, capsys, command):
    assert _script_main()([command, *_window_args(slug="no_such_city"), "--cache", str(tmp_path)]) == 2
    assert "no_such_city" in capsys.readouterr().err


def test_script_fetch_prints_one_line_per_meeting_and_the_total(seeded, web, tmp_path, capsys):
    calls, answers = web
    cache, seed = tmp_path / "fetched", tmp_path / "seed"
    seed.mkdir()
    (seed / "agenda-1993.pdf").write_bytes(PDF)
    answers["http://city.example/agenda.pdf"] = _Response()
    cache.mkdir()
    (cache / "1931.txt").write_text("already here")
    before = _checksum()
    args = ["fetch", *_window_args(), "--cache", str(cache), "--seed", str(seed), "--delay", "3"]
    assert _script_main()(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ["2026-06-02 clip 1993 seeded", "2025-12-02 clip 1931 cached"]
    assert "2024-02-06 clip 1650 skipped no agenda" in lines
    assert "2024-03-05 clip 1700 fetched" in lines
    assert lines[-1] == "fetched=6 seeded=1 cached=1 skipped=1"
    assert len(lines) == 10
    assert [c for c in calls if c[0] == "sleep"] == [("sleep", 3.0)] * 6
    assert _checksum() == before


def test_script_fetch_retries_skips_only_when_told(seeded, web, tmp_path, capsys):
    calls, answers = web
    cache = tmp_path / "fetched"
    answers["http://city.example/agenda.pdf"] = _Response(status=404)
    args = ["fetch", *_window_args(), "--cache", str(cache)]
    assert _script_main()(args) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "fetched=0 seeded=0 cached=0 skipped=9"
    answers.clear()
    del calls[:]
    assert _script_main()(args) == 0
    assert calls == []
    assert _script_main()([*args, "--retry-skipped"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "fetched=8 seeded=0 cached=0 skipped=1"
    assert [c for c in calls if c[0] == "sleep"] == [("sleep", 2.0)] * 8
