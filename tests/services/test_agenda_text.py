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
import re
from datetime import date
from pathlib import Path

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
        # Added by plan `birmingham-item-text-2008-2023`, M2: why it did not match, and the item compared.
        "code": "addendum",
        "pdf_body": None,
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


def test_rows_whose_stored_text_was_misdecoded_are_matched_and_the_plan_keeps_the_stored_title(clean, tmp_path):
    """Stored titles of 2014 to 2018 hold `â€œ` for `“` (UTF-8 read as Windows-1252): plan
    `birmingham-vote-linking-pilot`, M3. They are compared mended, and the old value the guard
    reads is the title as it is stored."""
    from docket.services.agenda_text import plan_window

    def printed(n):
        return (f"“TO FURTHER AMEND THE GENERAL FUND BUDGET” number {n} for the fiscal year ending June 30, 2016, "
                "by appropriating $40,000.00 to the Department of Public Works – Horticulture, pursuant to "
                "§ 11-44C-21 of the Code of Alabama, said funds being the city’s own")

    def stored(n):
        # Byte 0x9D, the last of a closing quotation mark, is undefined in Windows-1252 and comes
        # through as the control character of that number.
        return "".join(bytes([b]).decode("cp1252") if b != 0x9D else "\x9d" for b in printed(n).encode("utf-8"))

    assert "â€œ" in stored(1) and "Â§" in stored(1) and "â€“" in stored(1)
    with db_cursor() as cur:
        meeting = _meeting(cur, _city(cur, EDGE_SLUG), "1800", date(2025, 3, 4))
        ids = [_player(cur, meeting, f"CONSENT ITEM {n}.", stored(n)) for n in range(1, 5)]
        other = _player(cur, meeting, "CONSENT ITEM 5.", stored(1).replace("GENERAL", "CAPITAL"))
    (tmp_path / "1800.txt").write_text(_agenda([(str(n), "CONSENT ", printed(n), MAYOR) for n in range(1, 6)]))

    plan = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)
    (found,) = plan["meetings"]
    assert found["rows_by_outcome"] == {"matched_text": 4, "text_differs": 1}
    assert [u["id"] for u in found["unmatched"]] == [other]
    assert (plan["totals"]["unmatched_rows"], plan["totals"]["marker_rows"]) == (1, 5)
    assert plan["stop"] is True  # one in five: the stop rule counts as it did
    changes = {c["id"]: c for c in found["changes"]}
    assert sorted(changes) == ids
    assert changes[ids[0]]["old"]["title"] == f"CONSENT ITEM 1.\n{stored(1)}"[:255]
    assert changes[ids[0]]["new"]["title"] == f"CONSENT ITEM 1.\n{printed(1)}"
    assert changes[ids[0]]["new"]["description"] == printed(1) + MAYOR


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


def _lines_before_m2(capsys) -> list[str]:
    """The lines `dry-run` and `apply` printed before the agenda-file check and the explained
    share existed: everything up to the line that opens what plan `birmingham-item-text-2008-2023`,
    M2, added after them. The tests of that milestone, at the end of this file, pin that the lines
    cut off here come last and that nothing before them changed."""
    lines = capsys.readouterr().out.splitlines()
    opening = [n for n, line in enumerate(lines) if line.startswith("unexplained=")]
    return lines[:opening[0]] if opening else lines


def test_dry_run_prints_the_totals_and_writes_nothing(seeded, capsys):
    before = _checksum()
    assert _script_main()(["dry-run", *_window_args(seeded)]) == 0
    assert _checksum() == before
    lines = _lines_before_m2(capsys)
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
    lines = _lines_before_m2(capsys)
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
    lines = _lines_before_m2(capsys)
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


# --- apply_window (plan `birmingham-items-match-city-documents`, M4) ---------------
#
# The write: the planned text goes onto the rows that exist, one statement per
# meeting, and the rows the write changed can be queued for the item pipeline.
# The seeded city has three planned meetings: clip 1993 (2026, one row to
# change and one item to insert), clip 1931 (2025, 25 rows to change) and clip
# 1700 (2024, two rows to change).

MB = 1024 * 1024
_WRITTEN = ("title", "description", "is_consent", "sponsor", "dollars_amount", "topic")


def _city_rows(slug: str = SLUG) -> dict:
    """Every stored row of the city, by id: what the apply writes, and everything else it must not touch."""
    with db_cursor() as cur:
        cur.execute(
            """SELECT a.id, a.title, a.description, a.is_consent, a.sponsor, a.dollars_amount, a.topic,
                      a.search_vector::text AS search_vector,
                      to_jsonb(a) - 'title' - 'description' - 'is_consent' - 'sponsor' - 'dollars_amount'
                                  - 'topic' - 'search_vector' AS rest
                 FROM agenda_items a
                 JOIN meetings m ON m.id = a.meeting_id
                 JOIN municipalities mu ON mu.id = m.municipality_id
                WHERE mu.slug = %s""",
            (slug,),
        )
        return {row["id"]: dict(row) for row in cur.fetchall()}


def _lines(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def _apply(plan: dict, path, said: list | None = None) -> dict:
    from docket.services.agenda_text import apply_window

    return apply_window(plan, path, report=(said if said is not None else []).append)


def _set(ids, **columns) -> None:
    assignments = ", ".join(f"{column} = %s" for column in columns)
    with db_cursor() as cur:
        cur.execute(f"UPDATE agenda_items SET {assignments} WHERE id = ANY(%s)", (*columns.values(), list(ids)))


def _status(ids) -> dict:
    with db_cursor() as cur:
        cur.execute(
            "SELECT id, processing_status::text AS status, ai_rewrite_version, ai_extraction_version "
            "FROM agenda_items WHERE id = ANY(%s)", (list(ids),))
        return {row["id"]: (row["status"], row["ai_rewrite_version"], row["ai_extraction_version"])
                for row in cur.fetchall()}


@pytest.fixture
def written_by_ai(seeded):
    """The seeded city with the AI's lines on every row, at the current prompt versions."""
    from docket.ai.extraction import EXTRACTION_PROMPT_VERSION
    from docket.ai.rewrite import ITEM_REWRITE_PROMPT_VERSION

    with db_cursor() as cur:
        cur.execute(
            """UPDATE agenda_items a
                  SET headline = 'Headline of ' || a.id, summary = 'Summary of ' || a.id,
                      why_it_matters = 'Why ' || a.id, ai_generated_at = NOW(),
                      ai_extraction_version = %s, ai_rewrite_version = %s
                 FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id
                WHERE m.id = a.meeting_id AND mu.slug = %s""",
            (EXTRACTION_PROMPT_VERSION, ITEM_REWRITE_PROMPT_VERSION, SLUG),
        )
    seeded["versions"] = (EXTRACTION_PROMPT_VERSION, ITEM_REWRITE_PROMPT_VERSION)
    return seeded


def test_apply_writes_the_planned_text_onto_the_rows_and_touches_nothing_else(written_by_ai, tmp_path):
    s = written_by_ai
    before = _city_rows()
    plan = _plan(s)
    changes = {c["id"]: c for m in plan["meetings"] for c in m["changes"]}
    assert len(changes) == 28

    result = _apply(plan, tmp_path / "applied.jsonl")

    assert (result["refused"], result["updated"], result["inserted"], result["guard_refused"]) == (None, 28, 1, 0)
    assert result["faulted"] == [] and result["stopped_for_size"] is False and result["meetings_left"] == []
    after = _city_rows()
    assert len(after) == len(before) + 1
    for item_id, row in before.items():
        # id, external_id, item_number, the video time, the status and every AI column are as they were.
        assert after[item_id]["rest"] == row["rest"]
        if item_id in changes:
            assert {c: after[item_id][c] for c in _WRITTEN} == changes[item_id]["new"]
        else:
            assert after[item_id] == row
    assert after[s["a3"]]["title"] == f"CONSENT ITEM 3.\n{_title(3)}"
    assert after[s["a3"]]["description"] == _title(3) + MAYOR
    assert after[s["a3"]]["rest"]["headline"] == f"Headline of {s['a3']}"
    assert after[s["a3"]]["rest"]["processing_status"] == "completed"
    assert after[s["a3"]]["rest"]["video_timestamp_seconds"] == 60
    assert after[s["a4"]]["is_consent"] is True
    assert after[s["a3"]]["sponsor"] == "the Mayor" and float(after[s["a3"]]["dollars_amount"]) == 125000.0
    assert after[s["a22_withdrawn"]]["rest"]["processing_status"] == "withdrawn"
    # A value the PDF's text does not give is written empty, as the dry run listed it.
    assert after[s["a23"]]["sponsor"] is None and after[s["a23"]]["dollars_amount"] is None


def test_apply_leaves_what_hangs_off_a_changed_row(written_by_ai, tmp_path):
    s = written_by_ai
    item = s["a3"]
    with db_cursor() as cur:
        cur.execute("SELECT municipality_id FROM meetings WHERE id = %s", (s["a"],))
        city = cur.fetchone()["municipality_id"]
        cur.execute("INSERT INTO votes (meeting_id, result, source) VALUES (%s, 'passed', 'minutes_text') RETURNING id",
                    (s["a"],))
        vote = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method, match_confidence)
               VALUES (%s, %s, 'explicit', 'item_number', 0.9)""", (vote, item))
        cur.execute("INSERT INTO transcripts (meeting_id, status) VALUES (%s, 'uploaded') RETURNING id", (s["a"],))
        transcript = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO transcript_segments (transcript_id, seq, start_s, end_s, text, agenda_item_id, assignment_method)
               VALUES (%s, 1, 60, 65, 'the clerk reads item three', %s, 'index_point')""", (transcript, item))
        cur.execute(
            """INSERT INTO public_hearings (municipality_id, hearing_date, kind, subject, subject_key, rule_version)
               VALUES (%s, '2026-01-06', 'other', 'matter 3', 'matter 3', 1) RETURNING id""", (city,))
        hearing = cur.fetchone()["id"]
        cur.execute("INSERT INTO public_hearing_items (agenda_item_id, hearing_id) VALUES (%s, %s)", (item, hearing))

    def hanging() -> tuple:
        with db_cursor() as cur:
            cur.execute("SELECT vote_id, is_active, match_method FROM vote_agenda_items WHERE agenda_item_id = %s", (item,))
            links = [tuple(r.values()) for r in cur.fetchall()]
            cur.execute("SELECT transcript_id, seq, text FROM transcript_segments WHERE agenda_item_id = %s", (item,))
            segments = [tuple(r.values()) for r in cur.fetchall()]
            cur.execute("SELECT hearing_id FROM public_hearing_items WHERE agenda_item_id = %s", (item,))
            return links, segments, [tuple(r.values()) for r in cur.fetchall()]

    before = hanging()
    assert before == ([(vote, True, "item_number")], [(transcript, 1, "the clerk reads item three")], [(hearing,)])
    assert _apply(_plan(s), tmp_path / "applied.jsonl")["updated"] == 28
    assert _city_rows()[item]["description"] == _title(3) + MAYOR
    assert hanging() == before


def test_search_finds_a_word_only_the_new_description_holds(written_by_ai, tmp_path):
    """The row trigger fires on the bulk statement, so the search index follows with no step of its own."""
    s = written_by_ai

    def found(word: str) -> set:
        with db_cursor() as cur:
            cur.execute(
                "SELECT id FROM agenda_items WHERE id = ANY(%s) AND search_vector @@ plainto_tsquery('english', %s)",
                ([s["a3"], s["a21_bare"], s["roll_call"]], word))
            return {row["id"] for row in cur.fetchall()}

    # "Director" is in the attribution, which only the description holds.
    assert "director" not in f"CONSENT ITEM 3.\n{_title(3)}".lower()
    assert found("Director") == set()
    _apply(_plan(s), tmp_path / "applied.jsonl")
    assert found("Director") == {s["a3"], s["a21_bare"]}


def test_apply_goes_newest_first_and_records_each_meeting(written_by_ai, tmp_path):
    s = written_by_ai
    path, said = tmp_path / "applied.jsonl", []
    plan = _plan(s)
    plan["meetings"].reverse()  # the order is the apply's, not the plan's
    result = _apply(plan, path, said)
    lines = _lines(path)
    assert [line["clip"] for line in lines] == ["1993", "1931", "1700"]
    assert result["meetings"] == lines
    b, a, c = lines
    assert b["slug"] == SLUG and b["meeting_id"] == s["b"] and b["date"] == "2026-06-02"
    assert b["updated"] == [s["b51"]] and b["refused"] == [] and len(b["inserted"]) == 1
    assert a["date"] == "2025-12-02" and len(a["updated"]) == 25 and a["updated"] == sorted(a["updated"])
    assert s["a3"] in a["updated"] and s["roll_call"] not in a["updated"] and s["a76"] not in a["updated"]
    assert a["inserted"] == [] and c["updated"] == sorted([s["c1"], s["c2"]])
    # A skipped meeting has no line.
    assert set(line["meeting_id"] for line in lines) == {s["a"], s["b"], s["c"]}
    assert said[0] == f"database size before={result['bytes_before']} bytes"
    assert said[1:4] == [
        "2026-06-02 clip 1993 updated=1 inserted=1 left alone by the guard=0",
        "2025-12-02 clip 1931 updated=25 inserted=0 left alone by the guard=0",
        "2024-03-05 clip 1700 updated=2 inserted=0 left alone by the guard=0",
    ]
    assert said[4] == "meetings applied=3 faulted=0 rows updated=28 items inserted=1 rows left alone by the guard=0"
    assert said[5] == f"database size before={result['bytes_before']} after={result['bytes_after']} bytes"
    assert len(said) == 6 and result["bytes_before"] > 0 and result["bytes_after"] > 0


def test_guard_leaves_a_row_another_hand_changed_and_counts_it(written_by_ai, tmp_path):
    s = written_by_ai
    plan = _plan(s)
    _set([s["a3"]], title="CONSENT ITEM 3.\nRetitled by an admin since the plan was read")
    _set([s["a4"]], description="Described by an admin since the plan was read")
    path, said = tmp_path / "applied.jsonl", []

    result = _apply(plan, path, said)

    rows = _city_rows()
    assert rows[s["a3"]]["title"] == "CONSENT ITEM 3.\nRetitled by an admin since the plan was read"
    assert rows[s["a3"]]["description"] is None
    assert rows[s["a4"]]["description"] == "Described by an admin since the plan was read"
    assert rows[s["a4"]]["title"] == f"CONSENT ITEM 4.\n{_title(4)}"[:255] and rows[s["a4"]]["is_consent"] is False
    assert rows[s["a5"]]["description"] == _title(5) + MAYOR
    assert (result["updated"], result["guard_refused"]) == (26, 2)
    a = next(line for line in _lines(path) if line["clip"] == "1931")
    assert a["refused"] == sorted([s["a3"], s["a4"]]) and len(a["updated"]) == 23
    assert "2025-12-02 clip 1931 updated=23 inserted=0 left alone by the guard=2" in said


def test_guard_reads_a_missing_description_as_a_value(written_by_ai, tmp_path):
    """A row planned with a description that has since lost it is left alone, and so is the reverse."""
    s = written_by_ai
    plan = _plan(s)
    _set([s["b51"]], description=None)
    result = _apply(plan, tmp_path / "applied.jsonl")
    assert _city_rows()[s["b51"]]["description"] is None
    assert (result["updated"], result["guard_refused"]) == (27, 1)


def test_second_apply_updates_no_row(written_by_ai, tmp_path):
    s = written_by_ai
    path = tmp_path / "applied.jsonl"
    plan = _plan(s)
    assert _apply(plan, path)["updated"] == 28
    after_first = _city_rows()

    # The same plan again: every row now holds the new text, so the guard leaves all of them.
    again = _apply(plan, path)
    assert (again["updated"], again["inserted"], again["guard_refused"]) == (0, 0, 28)
    assert _city_rows() == after_first

    # The plan read again from the database, as the script reads it: nothing is left to change.
    fresh = _plan(s)
    assert fresh["totals"]["rows_to_change"] == 0 and fresh["totals"]["items_to_insert"] == 0
    third = _apply(fresh, path)
    assert (third["updated"], third["inserted"], third["guard_refused"], third["meetings"]) == (0, 0, 0, [])
    assert _city_rows() == after_first
    assert len(_lines(path)) == 6


def test_swallowed_item_is_inserted_once_as_ingest_would_store_it(written_by_ai, tmp_path):
    s = written_by_ai
    path = tmp_path / "applied.jsonl"
    plan = _plan(s)
    # Enrichment gives this item no score; the plan's are written whatever they are.
    _by_clip(plan)["1993"]["inserts"][0].update(significance_score=0.75, consent_placement_score=0.25)
    first = _apply(plan, path)
    assert first["inserted"] == 1
    _apply(plan, path)
    expected = enrich_agenda_item(_title(52), _title(52) + MAYOR, True)
    with db_cursor() as cur:
        cur.execute(
            """SELECT id, meeting_id, external_id, item_number, title, description, is_consent, sponsor,
                      dollars_amount, topic, significance_score, consent_placement_score,
                      video_timestamp_seconds, processing_status::text AS status, headline
                 FROM agenda_items WHERE external_id = 'agenda-1993-52'""")
        rows = cur.fetchall()
    assert len(rows) == 1
    row = rows[0]
    assert _lines(path)[0]["inserted"] == [row["id"]]
    assert (row["meeting_id"], row["item_number"], row["title"]) == (s["b"], "52", _title(52))
    assert (row["description"], row["is_consent"], row["sponsor"]) == (_title(52) + MAYOR, True, "the Mayor")
    assert row["dollars_amount"] == expected["dollars_amount"] and row["topic"] == expected["topic"]
    assert (row["significance_score"], row["consent_placement_score"]) == (0.75, 0.25)
    # No video time, and new: the item pipeline takes it as it takes any new item.
    assert (row["video_timestamp_seconds"], row["status"], row["headline"]) == (None, "pending", None)


def test_fault_in_one_meeting_rolls_it_back_and_the_others_are_applied(written_by_ai, tmp_path):
    s = written_by_ai
    plan = _plan(s)
    # The update of clip 1993 succeeds and its insert then fails: a title may not be empty of a value.
    _by_clip(plan)["1993"]["inserts"][0]["title"] = None
    before = _city_rows()
    path, said = tmp_path / "applied.jsonl", []

    result = _apply(plan, path, said)

    rows = _city_rows()
    assert rows[s["b51"]] == before[s["b51"]] and len(rows) == len(before)
    assert rows[s["a3"]]["description"] == _title(3) + MAYOR and rows[s["c1"]]["description"] == _title(1) + MAYOR
    assert [line["clip"] for line in _lines(path)] == ["1931", "1700"]
    assert (result["updated"], result["inserted"]) == (27, 0)
    assert [(f["meeting_id"], f["clip"], f["date"]) for f in result["faulted"]] == [(s["b"], "1993", "2026-06-02")]
    assert "null value" in result["faulted"][0]["error"]
    assert said[1].startswith("2026-06-02 clip 1993 FAULT, rolled back: ")
    assert "meetings applied=2 faulted=1 rows updated=27 items inserted=0 rows left alone by the guard=0" in said


def test_apply_writes_only_to_rows_of_the_meeting_it_names(written_by_ai, tmp_path):
    s = written_by_ai
    plan = _plan(s)
    meetings = _by_clip(plan)
    moved = meetings["1700"]["changes"].pop(0)
    meetings["1993"]["changes"].append(moved)
    before = _city_rows()
    path = tmp_path / "applied.jsonl"
    result = _apply(plan, path)
    assert _city_rows()[moved["id"]] == before[moved["id"]]
    assert result["guard_refused"] == 1 and _lines(path)[0]["refused"] == [moved["id"]]


def test_apply_leaves_a_skipped_meeting_alone(written_by_ai, tmp_path):
    s = written_by_ai
    ids = _edge(s["cache"], 4, 2, slug=SLUG)
    plan = _plan(s)
    skipped = _by_clip(plan)["1800"]
    assert skipped["status"] == "skipped"
    # Changes that a hand put on a skipped meeting are not written either.
    skipped["changes"] = [{"id": ids[2], "outcome": "matched_text", "processing_status": "completed",
                           "old": {"title": f"ITEM 3.\n{_title(3)}"[:255], "description": None},
                           "new": dict.fromkeys(_WRITTEN, None) | {"title": "x", "is_consent": False}}]
    plan["stop"] = False
    before = _city_rows()
    path = tmp_path / "applied.jsonl"
    _apply(plan, path)
    after = _city_rows()
    assert all(after[i] == before[i] for i in ids)
    assert "1800" not in [line["clip"] for line in _lines(path)]


def test_apply_refuses_a_plan_that_says_stop(written_by_ai, tmp_path):
    s = written_by_ai
    _edge(s["cache"], 4, 2, slug=SLUG)
    plan = _plan(s)
    assert plan["stop"] is True
    before = _checksum()
    path, said = tmp_path / "applied.jsonl", []
    result = _apply(plan, path, said)
    assert _checksum() == before and not path.exists()
    assert (result["refused"], result["updated"], result["inserted"], result["meetings"]) == ("stop", 0, 0, [])
    assert said == [f"database size before={result['bytes_before']} bytes",
                    "REFUSED: unmatched share 9.38% is above 5%; nothing written"]


@pytest.mark.parametrize("size, refused", [(800 * MB + 1, "size"), (800 * MB, None)])
def test_apply_refuses_to_start_above_800_mb(written_by_ai, tmp_path, monkeypatch, size, refused):
    from docket.services import agenda_text

    assert agenda_text.MAX_DATABASE_BYTES_TO_START == 800 * MB
    monkeypatch.setattr(agenda_text, "_database_bytes", lambda: size)
    before = _checksum()
    path, said = tmp_path / "applied.jsonl", []
    result = _apply(_plan(written_by_ai), path, said)
    assert result["refused"] == refused and result["bytes_before"] == size
    if refused:
        assert _checksum() == before and not path.exists() and result["updated"] == 0
        assert said == [f"database size before={size} bytes",
                        f"REFUSED: database size {size} bytes is above {800 * MB} bytes; nothing written"]
    else:
        assert result["updated"] == 28


def test_apply_stops_between_two_meetings_when_the_database_passes_800_mb(written_by_ai, tmp_path, monkeypatch):
    from docket.services import agenda_text

    s = written_by_ai
    sizes = iter([700 * MB, 799 * MB, 800 * MB + 1])  # the start, before clip 1993, before clip 1931
    reads = []
    monkeypatch.setattr(agenda_text, "_database_bytes", lambda: reads.append(1) or next(sizes))
    before = _city_rows()
    path, said = tmp_path / "applied.jsonl", []

    result = _apply(_plan(s), path, said)

    rows = _city_rows()
    assert rows[s["b51"]]["description"] == _title(51) + MAYOR
    assert rows[s["a3"]] == before[s["a3"]] and rows[s["c1"]] == before[s["c1"]]
    assert [line["clip"] for line in _lines(path)] == ["1993"]
    assert result["stopped_for_size"] is True and result["meetings_left"] == ["1931", "1700"]
    assert (result["refused"], result["updated"], result["bytes_after"]) == (None, 1, 800 * MB + 1)
    assert len(reads) == 3
    assert f"STOPPED: database size {800 * MB + 1} bytes is above {800 * MB} bytes; meetings left=2: clip 1931, clip 1700" in said
    assert said[-1] == f"database size before={700 * MB} after={800 * MB + 1} bytes"


def test_apply_reads_the_size_at_the_start_before_each_meeting_and_at_the_end(written_by_ai, tmp_path, monkeypatch):
    from docket.services import agenda_text

    sizes = iter([10, 20, 30, 40, 50])
    monkeypatch.setattr(agenda_text, "_database_bytes", lambda: next(sizes))
    said: list = []
    result = _apply(_plan(written_by_ai), tmp_path / "applied.jsonl", said)
    assert (result["bytes_before"], result["bytes_after"], result["updated"]) == (10, 50, 28)
    assert said[0] == "database size before=10 bytes" and said[-1] == "database size before=10 after=50 bytes"
    assert next(sizes, None) is None


def test_apply_is_one_statement_for_a_meeting_of_any_size(clean, tmp_path, monkeypatch):
    from docket.services import agenda_text
    from docket.services.agenda_text import plan_window

    ids = _edge(tmp_path, 130, 0)
    real, calls = agenda_text.psycopg2.extras.execute_values, []

    def spy(cur, sql, argslist, **more):
        calls.append((sql, len(argslist), more.get("page_size")))
        return real(cur, sql, argslist, **more)

    monkeypatch.setattr(agenda_text.psycopg2.extras, "execute_values", spy)
    result = _apply(plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path), tmp_path / "applied.jsonl")
    assert result["updated"] == 130 and len(calls) == 1
    sql, rows, page_size = calls[0]
    assert sql.lstrip().startswith("UPDATE agenda_items") and rows == 130 and page_size >= 130
    assert _lines(tmp_path / "applied.jsonl")[0]["updated"] == ids


# --- requeue ----------------------------------------------------------------------


@pytest.fixture
def applied(written_by_ai, tmp_path):
    """The seeded city after the apply; `applied` and `queued` are the two record files."""
    s = written_by_ai
    s["applied"], s["queued"] = tmp_path / "applied.jsonl", tmp_path / "queued.jsonl"
    result = _apply(_plan(s), s["applied"])
    assert result["updated"] == 28
    lines = {line["clip"]: line for line in _lines(s["applied"])}
    s["a_updated"], s["b_updated"], s["c_updated"] = (lines[c]["updated"] for c in ("1931", "1993", "1700"))
    s["b_inserted"] = lines["1993"]["inserted"][0]
    # The inserted row is new and `pending`; here the item pipeline has already taken it.
    _set([s["b_inserted"]], processing_status="completed")
    return s


def _requeue(s: dict, day: date, since: date = date(2025, 1, 1)) -> dict:
    from docket.services.agenda_text import requeue

    return requeue(s["applied"], s["queued"], since, day)


def _claimed(ids, versions) -> set:
    """The ids among `ids` that the worker's claim statement returns."""
    from docket.ai.worker import claim_items_v3_sql
    from docket.db import db

    with db() as conn, conn.cursor() as cur:
        cur.execute(claim_items_v3_sql(), (*versions, 100_000))
        got = {row[0] for row in cur.fetchall()}
        conn.rollback()
    return got & set(ids)


def test_requeue_sets_both_columns_on_the_changed_rows_of_one_meeting(applied):
    s = applied
    _set([s["a6"]], processing_status="cross_stage_conflict")
    _set([s["a7"]], processing_status="procedural_skipped")
    _set([s["a8"]], processing_status="failed_permanent")
    left = {s["a6"], s["a7"], s["a8"], s["a22_withdrawn"]}
    extraction, rewrite = s["versions"]
    everything = list(_city_rows())
    before = _status(everything)

    result = _requeue(s, date(2025, 12, 2))

    expected = sorted(set(s["a_updated"]) - left)
    assert len(expected) == 21 and s["a21_bare"] in expected and s["a5_bare"] in expected
    assert result["queued"] == 21
    assert result["meetings"] == [{"meeting_id": s["a"], "date": "2025-12-02", "ids": expected}]
    after = _status(everything)
    for item_id in everything:
        if item_id in expected:
            # Both columns, and the extraction version stays: the claim needs only one of the two.
            assert after[item_id] == ("pending", None, extraction)
        else:
            assert after[item_id] == before[item_id]
    assert after[s["a22_withdrawn"]] == ("withdrawn", rewrite, extraction)
    assert after[s["a6"]][0] == "cross_stage_conflict"
    # Rows of the meeting the apply did not change, and rows of other meetings, are not queued.
    assert after[s["roll_call"]][0] == "completed" and after[s["a76"]][0] == "completed"
    assert after[s["b51"]][0] == "completed" and after[s["c1"]][0] == "completed"
    # The text, and the AI's lines until the run rewrites them, are untouched.
    assert _city_rows()[s["a3"]]["rest"]["headline"] == f"Headline of {s['a3']}"

    line, = _lines(s["queued"])
    assert (line["meeting_id"], line["date"], line["ids"]) == (s["a"], "2025-12-02", expected)
    from datetime import datetime
    assert datetime.fromisoformat(line["time"]).tzinfo is not None


def test_the_claim_statement_takes_the_queued_rows(applied):
    s = applied
    everything = list(_city_rows())
    assert _claimed(everything, s["versions"]) == set()
    queued = _requeue(s, date(2025, 12, 2))["meetings"][0]["ids"]
    assert len(queued) == 24
    assert _claimed(everything, s["versions"]) == set(queued)
    assert s["a22_withdrawn"] not in queued


def test_requeue_a_second_time_queues_nothing_more(applied):
    s = applied
    assert _requeue(s, date(2025, 12, 2))["queued"] == 24
    assert _requeue(s, date(2025, 12, 2))["queued"] == 0
    first, second = _lines(s["queued"])
    assert len(first["ids"]) == 24 and second["ids"] == [] and second["meeting_id"] == s["a"]


def test_requeue_refuses_a_date_before_since_and_a_date_that_was_not_applied(applied):
    s = applied
    before = _checksum()
    with pytest.raises(ValueError, match="2024-03-05 is before 2025-01-01"):
        _requeue(s, date(2024, 3, 5))
    with pytest.raises(ValueError, match="no applied meeting is dated 2025-07-01"):
        _requeue(s, date(2025, 7, 1))
    # The boundary: a meeting dated the day of `since` is queued, the day before is refused.
    with pytest.raises(ValueError, match="2025-12-02 is before 2025-12-03"):
        _requeue(s, date(2025, 12, 2), since=date(2025, 12, 3))
    assert _checksum() == before and not s["queued"].exists()
    assert _requeue(s, date(2025, 12, 2), since=date(2025, 12, 2))["queued"] == 24


def test_requeue_queues_only_rows_of_the_meeting_the_record_names(applied):
    """A line whose ids a hand edited cannot reach a row of another meeting."""
    s = applied
    lines = _lines(s["applied"])
    for line in lines:
        if line["clip"] == "1931":
            line["updated"] = [s["a3"], s["b51"], s["roll_call"]]
    s["applied"].write_text("".join(json.dumps(line) + "\n" for line in lines))
    result = _requeue(s, date(2025, 12, 2))
    # roll_call is of the meeting and `completed`, so the statement takes it; b51 is another meeting's.
    assert result["meetings"][0]["ids"] == sorted([s["a3"], s["roll_call"]])
    assert _status([s["b51"]])[s["b51"]][0] == "completed"


def test_requeue_reads_every_line_of_a_meeting_applied_in_two_runs(applied):
    s = applied
    lines = _lines(s["applied"])
    a = next(line for line in lines if line["clip"] == "1931")
    half = len(a["updated"]) // 2
    second = dict(a, updated=a["updated"][half:])
    a["updated"] = a["updated"][:half]
    s["applied"].write_text("".join(json.dumps(line) + "\n" for line in [*lines, second]))
    assert _requeue(s, date(2025, 12, 2))["queued"] == 24


def _listing(s: dict, **more) -> dict:
    from docket.services.agenda_text import requeue_listing

    return requeue_listing(s["applied"], s["queued"], **more)


def test_listing_counts_live_rows_newest_first(applied):
    s = applied
    with db_cursor() as cur:  # the merge retired a row after the apply
        cur.execute("DELETE FROM agenda_items WHERE id = %s", (s["a9"],))
    _set([s["a6"]], processing_status="cross_stage_conflict")
    before = _checksum()

    listing = _listing(s)

    assert _checksum() == before
    assert listing["since"] == date(2025, 1, 1)
    b, a = listing["meetings"]  # clip 1700 is before `since`
    assert b == {"meeting_id": s["b"], "clip": "1993", "date": "2026-06-02", "would_queue": 1, "left_alone": {},
                 "queued": None, "still_pending": 0, "rerun": False}
    assert a == {"meeting_id": s["a"], "clip": "1931", "date": "2025-12-02", "would_queue": 22,
                 "left_alone": {"cross_stage_conflict": 1, "withdrawn": 1},
                 "queued": None, "still_pending": 0, "rerun": False}
    assert listing["totals"] == {"meetings": 2, "meetings_rerun": 0, "meetings_not_rerun": 2,
                                 "rows_would_queue": 23, "rows_left_alone": 2, "rows_still_pending": 0}


def test_listing_calls_a_meeting_rerun_only_when_none_of_its_queued_rows_is_pending(applied):
    s = applied
    queued = _requeue(s, date(2025, 12, 2))["meetings"][0]["ids"]
    a = _listing(s)["meetings"][1]
    assert (a["would_queue"], a["left_alone"], a["queued"], a["still_pending"], a["rerun"]) == (
        0, {"pending": 24, "withdrawn": 1}, 24, 24, False)
    assert _listing(s)["totals"]["rows_still_pending"] == 24

    # The run: one row is left, then that one ends `withdrawn`, which counts as run.
    _set(queued[1:], processing_status="completed")
    a = _listing(s)["meetings"][1]
    assert (a["would_queue"], a["queued"], a["still_pending"], a["rerun"]) == (23, 24, 1, False)
    _set(queued[:1], processing_status="withdrawn")
    listing = _listing(s)
    a = listing["meetings"][1]
    assert (a["would_queue"], a["left_alone"], a["queued"], a["still_pending"], a["rerun"]) == (
        23, {"withdrawn": 2}, 24, 0, True)
    # A meeting not in the queued record is not re-run, whatever its rows hold.
    assert listing["meetings"][0]["rerun"] is False
    # Rows a re-run meeting's statement would take again are not in the total of what is left to queue.
    assert listing["totals"] == {"meetings": 2, "meetings_rerun": 1, "meetings_not_rerun": 1,
                                 "rows_would_queue": 1, "rows_left_alone": 2, "rows_still_pending": 0}


def test_listing_does_not_count_a_queued_row_that_was_deleted(applied):
    s = applied
    queued = _requeue(s, date(2025, 12, 2))["meetings"][0]["ids"]
    with db_cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = ANY(%s)", (queued[:3],))
    _set(queued[3:], processing_status="completed")
    a = _listing(s)["meetings"][1]
    assert (a["would_queue"], a["queued"], a["still_pending"], a["rerun"]) == (21, 21, 0, True)


def test_listing_reads_every_line_the_queued_record_holds_for_a_meeting(applied):
    s = applied
    _set([s["a6"]], processing_status="cross_stage_conflict")
    assert _requeue(s, date(2025, 12, 2))["queued"] == 23
    _set([s["a6"]], processing_status="completed")  # the admin resolved it; it is queued by a second line
    assert _requeue(s, date(2025, 12, 2))["meetings"][0]["ids"] == [s["a6"]]
    a = _listing(s)["meetings"][1]
    assert (a["queued"], a["still_pending"], a["rerun"]) == (24, 24, False)


def test_listing_counts_the_rows_before_since_apart(applied):
    s = applied
    _set([s["c2"]], processing_status="withdrawn")
    listing = _listing(s)
    assert listing["before_since"] == {"meetings": 1, "rows": 2, "rows_by_status": {"completed": 1, "withdrawn": 1}}
    moved = _listing(s, since=date(2026, 1, 1))
    assert [m["clip"] for m in moved["meetings"]] == ["1993"]
    assert moved["before_since"]["meetings"] == 2 and moved["before_since"]["rows"] == 27
    # The day of `since` itself is inside.
    assert [m["clip"] for m in _listing(s, since=date(2025, 12, 2))["meetings"]] == ["1993", "1931"]
    assert [m["clip"] for m in _listing(s, since=date(2025, 12, 3))["meetings"]] == ["1993"]


def test_listing_without_a_queued_record_reads_none(applied):
    from docket.services.agenda_text import requeue_listing

    listing = requeue_listing(applied["applied"], None)
    assert [m["queued"] for m in listing["meetings"]] == [None, None]
    assert listing["totals"]["meetings_rerun"] == 0


@pytest.fixture
def statements(monkeypatch):
    """Every statement the service issues, one list per connection it opens."""
    from contextlib import contextmanager

    import psycopg2.extensions

    from docket.services import agenda_text

    real, opened = agenda_text.db, []

    @contextmanager
    def recording():
        made: list[str] = []
        opened.append(made)

        class Recording(psycopg2.extensions.cursor):
            def execute(self, query, vars=None):
                made.append(" ".join((query if isinstance(query, str) else query.decode()).split()))
                return super().execute(query, vars)

        with real() as conn:
            conn.cursor_factory = Recording
            yield conn

    monkeypatch.setattr(agenda_text, "db", recording)
    return opened


def test_listing_reads_in_a_read_only_transaction(applied, statements):
    _listing(applied)
    made, = statements
    assert made[0] == "SET TRANSACTION READ ONLY"
    assert len(made) == 2 and made[1].startswith("SELECT")


# --- requeue_and_run --------------------------------------------------------------


@pytest.fixture
def item_run(monkeypatch):
    """`run_once` of the AI worker, patched: each call is recorded and handled by `item_run["does"]`."""
    from docket.ai import worker

    state: dict = {"calls": []}

    def completes(limit):
        with db_cursor() as cur:
            cur.execute(
                """UPDATE agenda_items SET processing_status = 'completed', ai_rewrite_version = 1
                    WHERE id IN (SELECT ai.id FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id
                                  WHERE ai.processing_status = 'pending'
                                  ORDER BY m.meeting_date DESC, ai.id LIMIT %s)""", (limit,))

    state["does"] = completes
    state["completes"] = completes

    def run_once(**kwargs):
        state["calls"].append(kwargs)
        state["does"](kwargs["limit"])

    monkeypatch.setattr(worker, "run_once", run_once)
    monkeypatch.setattr(worker, "_today_spend", lambda conn: 1.25)
    return state


def _run(s: dict, max_meetings: int, said: list | None = None, **more) -> dict:
    from docket.services.agenda_text import requeue_and_run

    return requeue_and_run(s["applied"], s["queued"], date(2025, 1, 1), max_meetings,
                           report=(said if said is not None else []).append, **more)


def test_run_queues_one_meeting_and_runs_it_before_the_next(applied, item_run):
    s = applied
    said: list = []
    result = _run(s, 1, said)
    # The newest meeting only: clip 1993 has one changed row.
    assert result["refused_pending"] is None and result["stopped"] is None
    assert result["meetings"] == [{"meeting_id": s["b"], "clip": "1993", "date": "2026-06-02",
                                   "queued": 1, "still_pending": 0}]
    assert item_run["calls"] == [{"stage": "items", "limit": 1, "notes": "agenda_text_requeue"}]
    assert [line["meeting_id"] for line in _lines(s["queued"])] == [s["b"]]
    assert set(v[0] for v in _status(s["a_updated"]).values()) == {"completed", "data_quality_skipped", "withdrawn"}
    assert said == ["rows already pending in the city=0",
                    "2026-06-02 clip 1993 queued=1 to run=1",
                    "2026-06-02 clip 1993 run; still pending=0; spent today=$1.2500"]

    del item_run["calls"][:]
    result = _run(s, 5)
    # Clip 1993 is re-run and is not queued again; clip 1931 is next; clip 1700 is before `since`.
    assert [(m["clip"], m["queued"], m["still_pending"]) for m in result["meetings"]] == [("1931", 24, 0)]
    assert item_run["calls"] == [{"stage": "items", "limit": 24, "notes": "agenda_text_requeue"}]
    assert [line["meeting_id"] for line in _lines(s["queued"])] == [s["b"], s["a"]]
    assert _status([s["c1"]])[s["c1"]] == ("completed", s["versions"][1], s["versions"][0])
    assert _run(s, 5)["meetings"] == [] and len(item_run["calls"]) == 1


def test_run_takes_at_most_the_meetings_asked_for(applied, item_run):
    result = _run(applied, 2)
    assert [m["clip"] for m in result["meetings"]] == ["1993", "1931"]
    assert [call["limit"] for call in item_run["calls"]] == [1, 24]


def test_run_calls_the_item_path_more_than_once_above_the_batch_size(applied, item_run, monkeypatch):
    from docket.services import agenda_text

    monkeypatch.setattr(agenda_text, "AI_MAX_BATCH_SIZE", 10)
    result = _run(applied, 2)
    assert [call["limit"] for call in item_run["calls"]] == [1, 10, 10, 4]
    assert result["stopped"] is None


def test_run_stops_at_the_first_meeting_whose_run_raises_and_queues_nothing_after(applied, item_run):
    s = applied

    def raises(limit):
        raise RuntimeError("Today's AI spend $10.02 >= budget $10.00")

    item_run["does"] = raises
    said: list = []
    result = _run(s, 5, said)
    assert result["stopped"] == "the run of clip 1993 raised: Today's AI spend $10.02 >= budget $10.00"
    assert [(m["clip"], m["queued"], m["still_pending"]) for m in result["meetings"]] == [("1993", 1, 1)]
    assert len(item_run["calls"]) == 1
    assert _status(s["b_updated"])[s["b51"]][0] == "pending"
    assert "pending" not in {v[0] for v in _status(s["a_updated"]).values()}
    assert [line["meeting_id"] for line in _lines(s["queued"])] == [s["b"]]
    assert said[-1] == "STOPPED: the run of clip 1993 raised: Today's AI spend $10.02 >= budget $10.00"

    # The next day: the row this command left pending is its own, so it is not refused, and it resumes there.
    item_run["does"] = item_run["completes"]
    del item_run["calls"][:]
    said = []
    result = _run(s, 1, said)
    assert said[0] == "rows already pending in the city=0"
    assert result["meetings"] == [{"meeting_id": s["b"], "clip": "1993", "date": "2026-06-02",
                                   "queued": 0, "still_pending": 0}]
    assert item_run["calls"] == [{"stage": "items", "limit": 1, "notes": "agenda_text_requeue"}]


def test_run_again_after_a_part_run_meeting_runs_only_its_rows_still_pending(applied, item_run):
    """Was debt row D243: the rows a stopped run already finished are not queued and paid for again."""
    s = applied
    calls = []

    def part(limit):  # clip 1993's one row, then 10 of clip 1931's 24
        calls.append(limit)
        item_run["completes"](min(limit, 10))

    item_run["does"] = part
    result = _run(s, 5)
    assert result["stopped"] == f"the run of clip {result['meetings'][-1]['clip']} left 14 rows pending"
    finished = {i for i, v in _status(s["a_updated"]).items() if v[0] == "completed"}
    assert len(finished) == 10
    lines = _lines(s["queued"])

    item_run["does"] = item_run["completes"]
    del item_run["calls"][:]
    said: list = []
    result = _run(s, 5, said)
    assert [(m["queued"], m["still_pending"]) for m in result["meetings"]] == [(0, 0)]
    assert [call["limit"] for call in item_run["calls"]] == [14]
    assert said[1].endswith("queued=0 to run=14")
    assert _lines(s["queued"]) == lines
    assert "pending" not in {v[0] for v in _status(s["a_updated"]).values()}


def test_run_stops_at_a_meeting_whose_run_leaves_a_row_pending(applied, item_run):
    s = applied
    item_run["does"] = lambda limit: None
    result = _run(s, 5)
    assert result["stopped"] == "the run of clip 1993 left 1 row pending"
    assert [m["clip"] for m in result["meetings"]] == ["1993"]
    assert "pending" not in {v[0] for v in _status(s["a_updated"]).values()}


def test_run_refuses_when_another_row_of_the_city_is_pending(applied, item_run):
    s = applied
    _set([s["roll_call"], s["c1"]], processing_status="pending")
    before = _checksum()
    said: list = []
    result = _run(s, 5, said)
    assert result["refused_pending"] == 2 and result["meetings"] == [] and result["stopped"] is None
    assert _checksum() == before and not s["queued"].exists() and item_run["calls"] == []
    assert said == ["rows already pending in the city=2",
                    "REFUSED: 2 rows of the city are already pending; the item run would take them too "
                    "(--allow-other-pending runs anyway)"]

    # A pending row of another city is not counted.
    _set([s["roll_call"], s["c1"]], processing_status="completed")
    with db_cursor() as cur:
        cur.execute(
            """UPDATE agenda_items a SET processing_status = 'pending' FROM meetings m, municipalities mu
                WHERE m.id = a.meeting_id AND mu.id = m.municipality_id AND mu.slug = %s""", (OTHER_SLUG,))
    item_run["does"] = lambda limit: None
    assert _run(s, 1)["refused_pending"] is None


def test_a_refused_run_reads_in_a_read_only_transaction(applied, item_run, statements):
    _set([applied["roll_call"]], processing_status="pending")
    assert _run(applied, 5)["refused_pending"] == 1
    made, = statements
    assert made[0] == "SET TRANSACTION READ ONLY" and len(made) == 2 and made[1].startswith("SELECT")


def test_run_takes_only_meetings_dated_since_or_later(applied, item_run):
    from docket.services.agenda_text import requeue_and_run

    s = applied
    result = requeue_and_run(s["applied"], s["queued"], date(2026, 1, 1), 5, report=lambda line: None)
    assert [m["clip"] for m in result["meetings"]] == ["1993"]
    del item_run["calls"][:]
    # With an earlier date the 2024 meeting is taken too: the date is the caller's.
    result = requeue_and_run(s["applied"], s["queued"], date(2024, 1, 1), 5, report=lambda line: None)
    assert [m["clip"] for m in result["meetings"]] == ["1931", "1700"]
    assert [call["limit"] for call in item_run["calls"]] == [24, 2]


def test_run_refuses_a_record_of_two_cities(applied, item_run):
    s = applied
    lines = _lines(s["applied"])
    lines[0]["slug"] = OTHER_SLUG
    s["applied"].write_text("".join(json.dumps(line) + "\n" for line in lines))
    before = _checksum()
    with pytest.raises(ValueError, match="more than one city"):
        _run(s, 5)
    assert _checksum() == before and item_run["calls"] == []


def test_run_goes_on_past_other_pending_rows_when_told(applied, item_run):
    s = applied
    _set([s["roll_call"]], processing_status="pending")
    said: list = []
    result = _run(s, 1, said, allow_other_pending=True)
    assert said[0] == "rows already pending in the city=1"
    assert result["refused_pending"] is None and [m["clip"] for m in result["meetings"]] == ["1993"]
    # The patched run took the newest pending row, clip 1993's, and the other row is as it was.
    assert result["stopped"] is None and _status([s["roll_call"]])[s["roll_call"]][0] == "pending"


# --- scripts/match_agenda_text.py: apply and requeue --------------------------------


def _apply_args(s: dict, path) -> list[str]:
    return ["apply", *_window_args(s), "--applied", str(path)]


@pytest.mark.parametrize("command, flag", [("apply", "--yes"), ("apply", "--applied"), ("requeue", "--yes"),
                                           ("requeue", "--max-meetings"), ("requeue", "--before-since"),
                                           ("requeue", "--allow-other-pending")])
def test_script_help_names_the_flag(capsys, command, flag):
    with pytest.raises(SystemExit) as exit_:
        _script_main()([command, "--help"])
    assert exit_.value.code == 0
    assert flag in capsys.readouterr().out


def test_script_apply_without_yes_prints_the_totals_and_writes_nothing(written_by_ai, tmp_path, capsys):
    s = written_by_ai
    before = _checksum()
    path = tmp_path / "applied.jsonl"
    assert _script_main()(_apply_args(s, path)) == 0
    assert _checksum() == before and not path.exists()
    lines = _lines_before_m2(capsys)
    assert lines[0] == f"city={SLUG} window=2024-01-01..2026-12-31 meetings=9"
    assert "rows that would change=28 (2024=2, 2025=25, 2026=1)" in lines and "items to insert=1" in lines
    assert lines[-1] == "nothing written; --yes writes"


def test_script_apply_with_yes_writes_and_prints_each_meeting(written_by_ai, tmp_path, capsys):
    s = written_by_ai
    path = tmp_path / "applied.jsonl"
    assert _script_main()([*_apply_args(s, path), "--yes"]) == 0
    lines = _lines_before_m2(capsys)
    # The dry run's totals first, then the apply's own lines.
    assert lines[0] == f"city={SLUG} window=2024-01-01..2026-12-31 meetings=9"
    assert "rows that would change=28 (2024=2, 2025=25, 2026=1)" in lines
    assert "2025-12-02 clip 1931 updated=25 inserted=0 left alone by the guard=0" in lines
    assert "meetings applied=3 faulted=0 rows updated=28 items inserted=1 rows left alone by the guard=0" in lines
    assert lines[-1].startswith("database size before=")
    assert "nothing written" not in "\n".join(lines)
    assert [line["clip"] for line in _lines(path)] == ["1993", "1931", "1700"]
    assert _city_rows()[s["a3"]]["description"] == _title(3) + MAYOR

    # Again: the plan is read from the database as it now stands, and nothing is left to write.
    assert _script_main()([*_apply_args(s, path), "--yes"]) == 0
    lines = _lines_before_m2(capsys)
    assert "rows that would change=0 ()" in lines
    assert "meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0" in lines


def test_script_apply_exits_4_when_the_plan_says_stop(written_by_ai, tmp_path, capsys):
    s = written_by_ai
    _edge(s["cache"], 4, 2, slug=SLUG)
    before = _checksum()
    path = tmp_path / "applied.jsonl"
    for yes in ([], ["--yes"]):
        assert _script_main()([*_apply_args(s, path), *yes]) == 4
        lines = _lines_before_m2(capsys)
        assert lines[-1] == "STOP: unmatched share 9.38% is above 5%"
        assert _checksum() == before and not path.exists()


def test_script_apply_exits_1_when_a_meeting_faulted(written_by_ai, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    s = written_by_ai
    plan = _plan(s)
    _by_clip(plan)["1993"]["inserts"][0]["title"] = None
    monkeypatch.setattr(agenda_text, "plan_window", lambda *args: plan)
    assert _script_main()([*_apply_args(s, tmp_path / "applied.jsonl"), "--yes"]) == 1
    assert "meetings applied=2 faulted=1" in capsys.readouterr().out


@pytest.mark.parametrize("sizes", [[800 * MB + 1], [1, 1, 800 * MB + 1]])
def test_script_apply_exits_1_when_the_database_is_too_large(written_by_ai, tmp_path, capsys, monkeypatch, sizes):
    from docket.services import agenda_text

    left = iter(sizes)
    monkeypatch.setattr(agenda_text, "_database_bytes", lambda: next(left))
    assert _script_main()([*_apply_args(written_by_ai, tmp_path / "applied.jsonl"), "--yes"]) == 1


def test_script_apply_exits_2_for_an_unknown_city(clean, tmp_path, capsys):
    args = ["apply", *_window_args(slug="no_such_city"), "--applied", str(tmp_path / "a.jsonl"), "--yes"]
    assert _script_main()(args) == 2
    assert "no_such_city" in capsys.readouterr().err


def _requeue_args(s: dict, *more: str) -> list[str]:
    return ["requeue", "--applied", str(s["applied"]), "--queued", str(s["queued"]), *more]


def test_script_requeue_list_prints_each_meeting_and_the_totals(applied, capsys):
    s = applied
    _requeue(s, date(2025, 12, 2))
    before = _checksum()
    assert _script_main()(_requeue_args(s, "--list")) == 0
    assert _checksum() == before
    assert capsys.readouterr().out.splitlines() == [
        "2026-06-02 clip 1993 would queue=1 left alone=0 queued=- still pending=0 not re-run",
        "2025-12-02 clip 1931 would queue=0 left alone=25 (pending=24, withdrawn=1) queued=24 still pending=24 not re-run",
        "meetings=2 re-run=0 not re-run=2",
        "rows to queue in meetings not re-run=1 left alone=25 still pending=24",
    ]
    _set(s["a_updated"], processing_status="completed")
    assert _script_main()(_requeue_args(s, "--list")) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "2025-12-02 clip 1931 would queue=25 left alone=0 queued=24 still pending=0 re-run"
    assert lines[2:] == ["meetings=2 re-run=1 not re-run=1", "rows to queue in meetings not re-run=1 left alone=0 still pending=0"]


def test_script_requeue_list_before_since_prints_the_count(applied, capsys):
    s = applied
    assert _script_main()(_requeue_args(s, "--list", "--before-since")) == 0
    assert capsys.readouterr().out.splitlines()[-1] == (
        "changed rows in 1 meetings dated before 2025-01-01=2 (completed=2); never queued")
    assert _script_main()(_requeue_args(s, "--list", "--before-since", "--since", "2026-01-01")) == 0
    assert capsys.readouterr().out.splitlines()[-1].startswith("changed rows in 2 meetings dated before 2026-01-01=27 (")


def test_script_requeue_of_one_meeting_writes_only_with_yes(applied, capsys):
    s = applied
    before = _checksum()
    assert _script_main()(_requeue_args(s, "--meeting-date", "2025-12-02")) == 0
    assert _checksum() == before and not s["queued"].exists()
    assert capsys.readouterr().out.splitlines() == [
        "2025-12-02 clip 1931 would queue=24", "nothing written; --yes writes"]

    assert _script_main()(_requeue_args(s, "--meeting-date", "2025-12-02", "--yes")) == 0
    assert capsys.readouterr().out.splitlines() == ["2025-12-02 meeting %d queued=24" % s["a"], "queued=24"]
    assert len(_lines(s["queued"])[0]["ids"]) == 24


def test_script_requeue_refuses_a_date_before_since(applied, capsys):
    s = applied
    for yes in ([], ["--yes"]):
        assert _script_main()(_requeue_args(s, "--meeting-date", "2024-03-05", *yes)) == 2
        assert "2024-03-05 is before 2025-01-01" in capsys.readouterr().err
    assert _script_main()(_requeue_args(s, "--meeting-date", "2025-07-01")) == 2
    assert _status([s["c1"]])[s["c1"]][0] == "completed"


def test_script_requeue_run_writes_only_with_yes(applied, item_run, capsys):
    s = applied
    before = _checksum()
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "1")) == 0
    assert _checksum() == before and not s["queued"].exists() and item_run["calls"] == []
    assert capsys.readouterr().out.splitlines() == [
        "2026-06-02 clip 1993 would queue=1", "nothing written; --yes writes"]

    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "2", "--yes")) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "rows already pending in the city=0"
    assert "2025-12-02 clip 1931 queued=24 to run=24" in lines
    assert lines[-1] == "meetings run=2"
    assert [call["limit"] for call in item_run["calls"]] == [1, 24]

    # Both are re-run now, so there is nothing a further run would queue.
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "5")) == 0
    assert capsys.readouterr().out.splitlines() == ["nothing written; --yes writes"]


def test_script_requeue_passes_since_and_max_meetings_on(applied, item_run, capsys):
    s = applied
    # Of the two meetings to run, --max-meetings 1 takes the newer.
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "1", "--yes")) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "meetings run=1"
    assert [call["limit"] for call in item_run["calls"]] == [1]
    del item_run["calls"][:]
    # A later --since leaves the 2025 meeting out of the run.
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "5", "--since", "2026-01-01", "--yes")) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "meetings run=0"
    assert item_run["calls"] == []
    # An earlier one lets a 2024 meeting be queued by its date.
    assert _script_main()(_requeue_args(s, "--meeting-date", "2024-03-05", "--since", "2024-01-01", "--yes")) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "queued=2"


def test_script_requeue_run_exits_1_when_it_stops_or_is_refused(applied, item_run, capsys):
    s = applied
    item_run["does"] = lambda limit: None
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "3", "--yes")) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "STOPPED: the run of clip 1993 left 1 row pending"
    _set([s["roll_call"]], processing_status="pending")
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "3", "--yes")) == 1
    assert capsys.readouterr().out.splitlines()[-1].startswith("REFUSED: 1 row of the city is already pending")
    assert _script_main()(_requeue_args(s, "--run", "--max-meetings", "3", "--yes", "--allow-other-pending")) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "STOPPED: the run of clip 1993 left 1 row pending"


def test_script_requeue_needs_a_queued_file_to_write_and_one_mode(applied, capsys):
    s = applied
    base = ["requeue", "--applied", str(s["applied"])]
    for args in ([*base, "--meeting-date", "2025-12-02", "--yes"], [*base, "--run", "--max-meetings", "1", "--yes"],
                 [*base], [*base, "--list", "--run"], [*base, "--run", "--queued", str(s["queued"])]):
        with pytest.raises(SystemExit) as exit_:
            _script_main()(args)
        assert exit_.value.code == 2
    assert _status([s["a3"]])[s["a3"]][0] == "completed"
    # --list needs no queued file.
    assert _script_main()([*base, "--list"]) == 0
    assert "queued=-" in capsys.readouterr().out


# --- a meeting with no stored item (plan `birmingham-vote-linking-fixes`, M1) -----
#
# `--insert-empty` gives such a meeting every item its agenda prints. It is off
# unless asked for, and without it the plan, the printed lines and the saved
# plan file are what they were before the argument existed.

# The keys a plan's totals and a meeting's entry held before `insert_empty` existed.
_TOTALS_KEYS = [
    "meetings", "meetings_planned", "meetings_skipped", "rows_by_outcome", "rows_to_change",
    "rows_to_change_by_year", "items_to_insert", "columns_to_change", "values_to_become_empty", "hearings",
    "merge_groups", "merge_rows_to_retire", "ai_rerun_rows", "ai_rerun_rows_by_status", "before_ai_rerun_rows",
    "before_ai_rerun_rows_by_status", "description_bytes_to_add", "marker_rows", "unmatched_rows", "unmatched_share",
]
_ENTRY_KEYS = ["meeting_id", "clip", "date", "status", "reason", "rows_by_outcome", "changes", "unmatched",
               "inserts", "merge_groups"]
# The keys plan `birmingham-item-text-2008-2023`, M2, added after them, whatever arguments are given.
_M2_TOTALS_KEYS = ["rows_by_code", "unexplained_rows", "unexplained_share", "by_year", "agenda_flags"]
_M2_ENTRY_KEYS = ["agenda_flags", "marker_rows", "rows_by_code", "unmatched_share", "unexplained_share"]
_M2_UNMATCHED_KEYS = ["code", "pdf_body"]


@pytest.fixture
def empty(clean, tmp_path):
    """A council meeting with no stored item whose agenda prints three, one of them consent;
    four more with none (no marker in the agenda, a number printed twice, no fetch made, a
    failed fetch); and one that has player rows."""
    cache = tmp_path / "cache"
    cache.mkdir()
    s: dict = {"cache": cache}
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        s["none"] = _meeting(cur, city, "1710", date(2024, 4, 2))
        (cache / "1710.txt").write_text(_agenda([
            ("1", "", _title(1), MAYOR), ("2", "CONSENT ", _title(2), MAYOR), ("3", "", _title(3), MAYOR)]))
        s["no_marker"] = _meeting(cur, city, "1711", date(2024, 4, 9))
        (cache / "1711.txt").write_text("REGULAR MEETING OF THE COUNCIL\nMINUTES NOT READY\n")
        stored = s["stored"] = _meeting(cur, city, "1712", date(2024, 4, 16))
        (cache / "1712.txt").write_text(_agenda([("1", "", _title(1), MAYOR), ("2", "CONSENT ", _title(2), MAYOR)]))
        s["s1"] = _player(cur, stored, "ITEM 1.", _title(1))
        s["s2"] = _player(cur, stored, "CONSENT ITEM 2.", _title(2), consent=True)
        s["twice"] = _meeting(cur, city, "1713", date(2024, 4, 23))
        (cache / "1713.txt").write_text(_agenda([("1", "", _title(1), MAYOR), ("1", "", _title(2), MAYOR)]))
        s["not_fetched"] = _meeting(cur, city, "1714", date(2024, 4, 30))
        s["fetch_failed"] = _meeting(cur, city, "1715", date(2024, 5, 7))
        (cache / "1715.skip").write_text("fetch failed: 404 Client Error\n")
    return s


def _plan_empty(s: dict, **more) -> dict:
    from docket.services.agenda_text import plan_window

    return plan_window(SLUG, SINCE, UNTIL, s["cache"], **more)


def _meeting_rows(meeting_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute(
            """SELECT external_id, item_number, title, description, is_consent, sponsor,
                      video_timestamp_seconds, processing_status::text AS status
                 FROM agenda_items WHERE meeting_id = %s ORDER BY id""", (meeting_id,))
        return [dict(row) for row in cur.fetchall()]


def test_plan_without_insert_empty_skips_a_meeting_with_no_stored_item(empty):
    plan = _plan_empty(empty)
    entry = _by_clip(plan)["1710"]
    assert (entry["status"], entry["reason"], entry["inserts"], entry["changes"]) == (
        "skipped", "no stored items", [], [])
    # Every meeting with no stored item whose agenda is cached is skipped for that, before its agenda is parsed.
    assert {m["clip"]: m["reason"] for m in plan["meetings"]} == {
        "1710": "no stored items", "1711": "no stored items", "1712": None, "1713": "no stored items",
        "1714": "not fetched", "1715": "fetch failed"}
    assert plan["totals"]["meetings_skipped"] == {"no stored items": 3, "not fetched": 1, "fetch failed": 1}
    assert (plan["totals"]["meetings_planned"], plan["totals"]["items_to_insert"]) == (1, 0)
    # The plan is the one the code gave before the argument existed: no key of the argument's anywhere.
    assert list(plan["totals"]) == _TOTALS_KEYS + _M2_TOTALS_KEYS
    assert all(list(m) == _ENTRY_KEYS + _M2_ENTRY_KEYS for m in plan["meetings"])
    # And the argument given as False is the argument not given.
    assert _plan_empty(empty, insert_empty=False) == plan


def test_plan_with_insert_empty_gives_a_meeting_with_no_stored_item_every_item_its_agenda_prints(empty):
    plan = _plan_empty(empty, insert_empty=True)
    entry = _by_clip(plan)["1710"]
    assert (entry["status"], entry["reason"], entry["whole_agenda"]) == ("planned", None, True)
    assert entry["changes"] == [] and entry["unmatched"] == [] and entry["merge_groups"] == []
    assert entry["rows_by_outcome"] == {}
    assert [(i["external_id"], i["item_number"], i["is_consent"]) for i in entry["inserts"]] == [
        ("agenda-1710-1", "1", False), ("agenda-1710-2", "2", True), ("agenda-1710-3", "3", False)]
    # Each insert is the row ingest would store for the parsed item.
    for n, insert in zip((1, 2, 3), entry["inserts"]):
        expected = enrich_agenda_item(_title(n), _title(n) + MAYOR, n == 2)
        assert insert["title"] == (expected["clean_title"] or _title(n))
        assert insert["description"] == _title(n) + MAYOR
        assert (insert["dollars_amount"], insert["topic"]) == (expected["dollars_amount"], expected["topic"])
    totals = plan["totals"]
    assert (totals["meetings"], totals["meetings_planned"], totals["meetings_given_items"]) == (6, 2, 1)
    assert totals["items_to_insert"] == 3
    # No stored row was compared, so the unmatched share has nothing new in it.
    assert (totals["marker_rows"], totals["unmatched_rows"], plan["stop"]) == (2, 0, False)
    assert totals["meetings_skipped"] == {
        "no marker found in the text": 1, "number twice in PDF": 1, "not fetched": 1, "fetch failed": 1}


def test_apply_of_a_whole_agenda_inserts_its_items_and_a_second_plan_has_nothing_left(empty, tmp_path):
    s = empty
    path = tmp_path / "applied.jsonl"
    plan = _plan_empty(s, insert_empty=True)
    said: list[str] = []
    first = _apply(plan, path, said)
    # Three for the meeting with none; the meeting of player rows had its two rows' text written.
    assert (first["inserted"], first["updated"]) == (3, 2)
    assert "2024-04-02 clip 1710 updated=0 inserted=3 left alone by the guard=0" in said
    rows = _meeting_rows(s["none"])
    assert [(r["external_id"], r["item_number"], r["is_consent"]) for r in rows] == [
        ("agenda-1710-1", "1", False), ("agenda-1710-2", "2", True), ("agenda-1710-3", "3", False)]
    assert [r["description"] for r in rows] == [_title(n) + MAYOR for n in (1, 2, 3)]
    # As any item the apply inserts: no video time, and new to the item pipeline.
    assert {(r["video_timestamp_seconds"], r["status"]) for r in rows} == {(None, "pending")}
    line = next(line for line in _lines(path) if line["clip"] == "1710")
    assert len(line["inserted"]) == 3 and line["updated"] == []
    # The meetings that were skipped were given nothing.
    for key in ("no_marker", "twice", "not_fetched", "fetch_failed"):
        assert _meeting_rows(s[key]) == []

    # Read again: the meeting now has rows, and they hold what the agenda prints.
    again = _plan_empty(s, insert_empty=True)
    entry = _by_clip(again)["1710"]
    assert (entry["status"], entry["inserts"], entry["changes"]) == ("planned", [], [])
    assert "whole_agenda" not in entry
    assert entry["rows_by_outcome"] == {"pdf_row": 3}
    assert (again["totals"]["meetings_given_items"], again["totals"]["items_to_insert"],
            again["totals"]["rows_to_change"]) == (0, 0, 0)
    second = _apply(again, path)
    assert (second["inserted"], second["updated"], second["meetings"]) == (0, 0, [])
    assert _meeting_rows(s["none"]) == rows

    # The first plan again, as it was read before the write: the insert meets the rows and adds none.
    third = _apply(plan, path)
    assert third["inserted"] == 0 and _meeting_rows(s["none"]) == rows


def test_a_meeting_with_no_stored_item_and_no_marker_in_its_agenda_is_still_skipped(empty):
    plan = _plan_empty(empty, insert_empty=True)
    entry = _by_clip(plan)["1711"]
    assert (entry["status"], entry["reason"], entry["inserts"]) == ("skipped", "no marker found in the text", [])
    assert "whole_agenda" not in entry


def test_a_meeting_that_has_stored_rows_is_planned_the_same_with_and_without_insert_empty(empty):
    with_, without = _plan_empty(empty, insert_empty=True), _plan_empty(empty)
    assert _by_clip(with_)["1712"] == _by_clip(without)["1712"]
    assert _by_clip(with_)["1712"]["status"] == "planned" and len(_by_clip(with_)["1712"]["changes"]) == 2
    assert list(_by_clip(with_)["1712"]) == _ENTRY_KEYS + _M2_ENTRY_KEYS


def test_every_meeting_of_the_seeded_city_but_the_one_with_no_stored_item_is_planned_the_same(seeded):
    from docket.services.agenda_text import plan_window

    with_ = plan_window(SLUG, SINCE, UNTIL, seeded["cache"], insert_empty=True)
    without = _plan(seeded)
    assert [m["clip"] for m in with_["meetings"]] == [m["clip"] for m in without["meetings"]]
    for clip, entry in _by_clip(with_).items():
        if clip != "1654":
            assert entry == _by_clip(without)[clip], clip
    assert (_by_clip(without)["1654"]["status"], _by_clip(with_)["1654"]["status"]) == ("skipped", "planned")
    # The totals differ by that meeting alone: one more planned, its one item, and the new count.
    changed = {k for k in without["totals"] if with_["totals"][k] != without["totals"][k]}
    assert changed == {"meetings_planned", "meetings_skipped", "items_to_insert"}
    assert with_["totals"]["meetings_given_items"] == 1 and with_["totals"]["items_to_insert"] == 2


def test_with_insert_empty_an_agenda_that_prints_a_number_twice_is_skipped_as_any_other(empty):
    entry = _by_clip(_plan_empty(empty, insert_empty=True))["1713"]
    assert (entry["status"], entry["reason"], entry["inserts"]) == ("skipped", "number twice in PDF", [])


def test_with_insert_empty_a_meeting_whose_agenda_is_not_cached_keeps_its_reason(empty):
    by_clip = _by_clip(_plan_empty(empty, insert_empty=True))
    assert (by_clip["1714"]["reason"], by_clip["1715"]["reason"]) == ("not fetched", "fetch failed")
    assert by_clip["1714"]["inserts"] == [] and by_clip["1715"]["inserts"] == []


def test_plan_with_insert_empty_writes_nothing(empty):
    before = _checksum()
    _plan_empty(empty, insert_empty=True)
    assert _checksum() == before


@pytest.mark.parametrize("command", ["dry-run", "apply"])
def test_script_help_names_insert_empty(capsys, command):
    with pytest.raises(SystemExit) as exit_:
        _script_main()([command, "--help"])
    assert exit_.value.code == 0
    assert "--insert-empty" in capsys.readouterr().out


def test_script_dry_run_with_insert_empty_prints_each_meeting_given_items(empty, tmp_path, capsys):
    before = _checksum()
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_window_args(empty), "--insert-empty", "--out", str(out)]) == 0
    assert _checksum() == before
    lines = _lines_before_m2(capsys)
    assert "planned=2 skipped=4" in lines and "items to insert=3" in lines
    at = lines.index("meetings with no stored item given the agenda's items=1 items=3")
    assert lines[at + 1] == "  clip 1710 2024-04-02 items=3 consent=1"
    assert lines[at + 2] == "nothing written" and lines[-1] == "nothing written"
    assert "skipped, no stored items=3" not in lines
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    assert saved[0]["totals"]["meetings_given_items"] == 1
    given = next(line for line in saved[1:] if line["clip"] == "1710")
    assert given["whole_agenda"] is True and len(given["inserts"]) == 3


def test_script_dry_run_with_insert_empty_and_no_such_meeting_prints_zero(seeded, capsys):
    with db_cursor() as cur:
        cur.execute("DELETE FROM meetings WHERE id = %s", (seeded["no_items"],))
    assert _script_main()(["dry-run", *_window_args(seeded), "--insert-empty"]) == 0
    lines = _lines_before_m2(capsys)
    assert lines[-2:] == ["meetings with no stored item given the agenda's items=0 items=0", "nothing written"]


def test_script_without_insert_empty_does_what_it_did(empty, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    calls: list[tuple] = []
    real = agenda_text.plan_window

    def recording(*args, **kwargs):
        calls.append((len(args), kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(agenda_text, "plan_window", recording)
    s = empty
    out, path = tmp_path / "plan.jsonl", tmp_path / "applied.jsonl"
    assert _script_main()(["dry-run", *_window_args(s), "--out", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "skipped, no stored items=3" in printed.splitlines()
    assert "skipped: 2024-04-02 clip 1710 no stored items" in printed.splitlines()
    assert "items to insert=0" in printed.splitlines()
    assert "meetings with no stored item" not in printed
    # The saved plan holds the keys it held, and no other.
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    assert list(saved[0]["totals"]) == _TOTALS_KEYS + _M2_TOTALS_KEYS
    assert all(list(line) == ["kind", *_ENTRY_KEYS, *_M2_ENTRY_KEYS] for line in saved[1:])

    assert _script_main()([*_apply_args(s, path), "--yes"]) == 0
    printed = capsys.readouterr().out
    assert "meetings with no stored item" not in printed
    assert "meetings applied=1 faulted=0 rows updated=2 items inserted=0 rows left alone by the guard=0" in printed
    assert _meeting_rows(s["none"]) == [] and [line["clip"] for line in _lines(path)] == ["1712"]
    # The service is called as it was called before the argument existed: four values and no name.
    assert calls == [(4, {}), (4, {})]


def test_script_passes_insert_empty_on_only_when_given(empty, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    calls: list[tuple] = []
    real = agenda_text.plan_window

    def recording(*args, **kwargs):
        calls.append((len(args), kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(agenda_text, "plan_window", recording)
    assert _script_main()(["dry-run", *_window_args(empty), "--insert-empty"]) == 0
    assert _script_main()([*_apply_args(empty, tmp_path / "applied.jsonl"), "--insert-empty"]) == 0
    assert calls == [(4, {"insert_empty": True}), (4, {"insert_empty": True})]


def test_script_apply_with_insert_empty_writes_only_with_yes_and_a_second_apply_inserts_nothing(empty, tmp_path, capsys):
    s = empty
    path = tmp_path / "applied.jsonl"
    before = _checksum()
    assert _script_main()([*_apply_args(s, path), "--insert-empty"]) == 0
    assert _checksum() == before and not path.exists()
    lines = _lines_before_m2(capsys)
    assert lines[-3:] == ["meetings with no stored item given the agenda's items=1 items=3",
                          "  clip 1710 2024-04-02 items=3 consent=1", "nothing written; --yes writes"]

    assert _script_main()([*_apply_args(s, path), "--insert-empty", "--yes"]) == 0
    lines = _lines_before_m2(capsys)
    assert "meetings with no stored item given the agenda's items=1 items=3" in lines
    assert "2024-04-02 clip 1710 updated=0 inserted=3 left alone by the guard=0" in lines
    assert "meetings applied=2 faulted=0 rows updated=2 items inserted=3 rows left alone by the guard=0" in lines
    assert len(_meeting_rows(s["none"])) == 3
    after = _checksum()

    assert _script_main()([*_apply_args(s, tmp_path / "applied-2.jsonl"), "--insert-empty", "--yes"]) == 0
    lines = _lines_before_m2(capsys)
    assert "meetings with no stored item given the agenda's items=0 items=0" in lines
    assert "meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0" in lines
    assert _checksum() == after and not (tmp_path / "applied-2.jsonl").exists()


def test_script_requeue_example_names_the_queued_file():
    import scripts.match_agenda_text as script

    examples = [line.strip() for line in script.__doc__.splitlines()
                if line.strip().startswith("python scripts/match_agenda_text.py requeue")]
    assert len(examples) == 2 and all("--queued agenda-text-queued.jsonl" in line for line in examples)


# --- the agenda-file check and the explained share (plan `birmingham-item-text-2008-2023`, M2) ---
#
# `plan_window` asks of each cached agenda text whether it is an agenda, gives
# every unmatched row one of four codes, and counts the share of rows with a
# marker that is unmatched (the raw share, as before) and the share that is
# unmatched and unexplained. Without a new argument no meeting is skipped that
# was not skipped before and no row is planned differently: the plan gains keys
# and the two sub-commands print more lines after the ones they printed.

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "agenda_text"
# What the seeded city's saved plan and dry run were at the commit before the milestone's code,
# ids replaced by the fixture's names. Written by the old code; see `_saved_plan_before_m2`.
PLAN_BEFORE_M2 = FIXTURES / "seeded-2024-2026-plan-before-m2.jsonl"
DRY_RUN_BEFORE_M2 = FIXTURES / "seeded-2024-2026-dry-run-before-m2.txt"
_SEEDED_MEETINGS = ("a", "b", "c", "no_agenda", "fetch_failed", "not_fetched", "no_marker", "no_items", "number_twice")

NOTE = "WITHDRAWN"
ANOTHER = "An Ordinance of another matter altogether, which is number %d"
ON_THE_FLOOR = "A Resolution the council added on the floor"


def _item_names(s: dict) -> dict:
    return {value: name for name, value in s.items() if name != "cache" and name not in _SEEDED_MEETINGS}


def _saved_plan_before_m2(path, s: dict) -> str:
    """A saved plan of the seeded city less the keys M2 added, its ids replaced by the fixture's names."""
    names = _item_names(s)
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    for key in _M2_TOTALS_KEYS:
        lines[0]["totals"].pop(key, None)
    for value in lines[0]["totals"]["values_to_become_empty"]:
        value["id"] = names[value["id"]]
    for line in lines[1:]:
        for key in _M2_ENTRY_KEYS:
            line.pop(key, None)
        line["meeting_id"] = f"meeting of clip {line['clip']}"
        for row in line["changes"] + line["unmatched"]:
            row["id"] = names[row["id"]]
        for row in line["unmatched"]:
            for key in _M2_UNMATCHED_KEYS:
                row.pop(key, None)
        line["merge_groups"] = [[names[i] for i in group] for group in line["merge_groups"]]
    return "".join(json.dumps(line) + "\n" for line in lines)


def _dry_run_before_m2(lines: list[str], s: dict) -> str:
    names = _item_names(s)
    return "".join(re.sub(r"item (\d+) ", lambda found: f"item {names[int(found.group(1))]} ", line) + "\n"
                   for line in lines)


def test_a_window_of_2024_to_2026_is_planned_as_it_was_before_the_checks(seeded, tmp_path, capsys):
    """2024 to 2026 are applied on production: the plan of such a window may gain keys and nothing else."""
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_window_args(seeded), "--out", str(out)]) == 0
    assert _saved_plan_before_m2(out, seeded) == PLAN_BEFORE_M2.read_text()
    # No meeting is skipped for a new reason, and the plan itself says the same of every row.
    plan = _plan(seeded)
    assert {m["clip"]: (m["status"], m["reason"]) for m in plan["meetings"]} == {
        "1931": ("planned", None), "1993": ("planned", None), "1700": ("planned", None),
        "1650": ("skipped", "no agenda"), "1651": ("skipped", "fetch failed"), "1652": ("skipped", "not fetched"),
        "1653": ("skipped", "no marker found in the text"), "1654": ("skipped", "no stored items"),
        "1655": ("skipped", "number twice in PDF")}
    assert plan["stop"] is False


def test_the_saved_plan_differs_from_what_it_was_only_by_the_added_keys(seeded, tmp_path, capsys):
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_window_args(seeded), "--out", str(out)]) == 0
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    before = [json.loads(line) for line in PLAN_BEFORE_M2.read_text().splitlines()]
    assert list(saved[0]) == list(before[0]) == ["kind", "slug", "since", "until", "stop", "totals"]
    assert list(saved[0]["totals"]) == list(before[0]["totals"]) + _M2_TOTALS_KEYS
    for now, then in zip(saved[1:], before[1:], strict=True):
        assert list(now) == list(then) + _M2_ENTRY_KEYS
        for row, row_then in zip(now["unmatched"], then["unmatched"], strict=True):
            assert list(row) == list(row_then) + _M2_UNMATCHED_KEYS
        for row, row_then in zip(now["changes"], then["changes"], strict=True):
            assert list(row) == list(row_then) and list(row["new"]) == list(row_then["new"])


def test_the_lines_printed_before_the_checks_are_printed_first_and_unchanged(seeded, tmp_path, capsys):
    assert _script_main()(["dry-run", *_window_args(seeded)]) == 0
    printed = capsys.readouterr().out.splitlines()
    before = DRY_RUN_BEFORE_M2.read_text().splitlines()
    assert _dry_run_before_m2(printed[:len(before)], seeded) == DRY_RUN_BEFORE_M2.read_text()
    # What follows them is new, and opens with the window's unexplained share.
    assert printed[len(before)] == "unexplained=0 of 28 rows with a marker (0.00%)"
    assert len(printed) > len(before) + 1

    # `apply` without --yes: the same lines, its own last line in place of the dry run's, then the new ones.
    assert _script_main()(_apply_args(seeded, tmp_path / "applied.jsonl")) == 0
    applied = capsys.readouterr().out.splitlines()
    assert applied[:len(before)] == printed[:len(before) - 1] + ["nothing written; --yes writes"]
    assert applied[len(before):] == printed[len(before):]


def test_apply_with_yes_prints_the_new_lines_after_its_own(seeded, tmp_path, capsys):
    assert _script_main()(["dry-run", *_window_args(seeded)]) == 0
    printed = capsys.readouterr().out.splitlines()
    new = printed[printed.index("nothing written") + 1:]
    assert _script_main()([*_apply_args(seeded, tmp_path / "applied.jsonl"), "--yes"]) == 0
    applied = capsys.readouterr().out.splitlines()
    last_of_its_own = max(n for n, line in enumerate(applied) if line.startswith("database size before="))
    assert applied[last_of_its_own + 1:] == new
    assert "meetings applied=3 faulted=0 rows updated=28 items inserted=1 rows left alone by the guard=0" \
        in applied[:last_of_its_own]
    assert not any(line.startswith("unexplained=") for line in applied[:last_of_its_own])


def _dated(text: str, day_line: str) -> str:
    """An agenda whose header prints a date."""
    return text.replace("MINUTES NOT READY", f"{day_line}\nMINUTES NOT READY", 1)


def _coded_meeting(cur, city: int, cache, clip: str, day: date, rows: int, *, notes=(), differs=(), gaps=(),
                   bare_addenda=(), on_the_floor: int = 0) -> dict:
    """A meeting of player rows 1 to `rows` against a PDF that prints the same numbers less `gaps`.

    `notes` hold a clerk's note in place of the text, `differs` another item's text, `bare_addenda`
    are bare markers that say ADDENDUM, and `on_the_floor` more rows follow numbered above the PDF's
    highest. The ids are returned by number.
    """
    meeting = _meeting(cur, city, clip, day)
    ids = {"meeting": meeting}
    for n in range(1, rows + 1):
        if n in notes:
            ids[n] = _player(cur, meeting, f"ITEM {n}.", NOTE)
        elif n in differs:
            ids[n] = _player(cur, meeting, f"ITEM {n}.", ANOTHER % n)
        elif n in bare_addenda:
            ids[n] = _row(cur, meeting, f"ADDENDUM ITEM {n}.")
        else:
            ids[n] = _player(cur, meeting, f"ITEM {n}.", _title(n))
    for n in range(rows + 1, rows + 1 + on_the_floor):
        ids[n] = _player(cur, meeting, f"ITEM {n}.", ON_THE_FLOOR)
    (cache / f"{clip}.txt").write_text(
        _agenda([(str(n), "", _title(n), MAYOR) for n in range(1, rows + 1) if n not in gaps]))
    return ids


@pytest.fixture
def coded(clean, tmp_path):
    """Two meetings of 2025 and one of 2024 whose unmatched rows are of every code.

    X (clip 1810, 2025): 21 rows with a marker; item 15 is not printed (gap), 17 holds a clerk's
    note, 18 another item's text (differs), 19 is a bare addendum marker, 21 was added on the floor
    (addendum): 5 unmatched, 2 of them unexplained. Y (clip 1811, 2025): 10 rows, all matched.
    Z (clip 1750, 2024): 10 rows, one clerk's note.
    """
    cache, minutes = tmp_path / "cache", tmp_path / "minutes"
    cache.mkdir()
    minutes.mkdir()
    s: dict = {"cache": cache, "minutes": minutes}
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        s["x"] = _coded_meeting(cur, city, cache, "1810", date(2025, 3, 4), 20, notes={17}, differs={18}, gaps={15},
                                bare_addenda={19}, on_the_floor=1)
        s["y"] = _coded_meeting(cur, city, cache, "1811", date(2025, 3, 11), 10)
        s["z"] = _coded_meeting(cur, city, cache, "1750", date(2024, 6, 4), 10, notes={4})
    return s


def _plan_coded(s: dict, **more) -> dict:
    from docket.services.agenda_text import plan_window

    return plan_window(SLUG, SINCE, UNTIL, s["cache"], **more)


def test_plan_gives_each_unmatched_row_its_code(coded):
    plan = _plan_coded(coded)
    x = _by_clip(plan)["1810"]
    ids = coded["x"]
    assert {(u["id"], u["outcome"], u["code"]) for u in x["unmatched"]} == {
        (ids[15], "not_in_pdf", "gap"), (ids[17], "text_differs", "clerk_note"), (ids[18], "text_differs", "differs"),
        (ids[19], "addendum_bare", "addendum"), (ids[21], "not_in_pdf", "addendum")}
    by_id = {u["id"]: u for u in x["unmatched"]}
    # The PDF item a worded row was compared with, whole: the title and what follows it.
    assert by_id[ids[17]]["pdf_title"] == _title(17) and by_id[ids[17]]["pdf_body"] == _title(17) + MAYOR
    assert by_id[ids[15]]["pdf_title"] is None and by_id[ids[15]]["pdf_body"] is None
    # A row with a code is planned no change: it keeps what it holds.
    assert not {c["id"] for c in x["changes"]} & set(by_id)
    assert len(x["changes"]) == 16


def test_plan_counts_the_codes_and_both_shares_per_meeting_per_year_and_over_the_window(coded):
    plan = _plan_coded(coded)
    meetings = _by_clip(plan)
    x, y, z = meetings["1810"], meetings["1811"], meetings["1750"]
    assert x["rows_by_code"] == {"addendum": 2, "clerk_note": 1, "gap": 1, "differs": 1}
    assert (x["marker_rows"], x["unmatched_share"], x["unexplained_share"]) == (
        21, pytest.approx(5 / 21), pytest.approx(2 / 21))
    assert y["rows_by_code"] == {"addendum": 0, "clerk_note": 0, "gap": 0, "differs": 0}
    assert (y["marker_rows"], y["unmatched_share"], y["unexplained_share"]) == (10, 0.0, 0.0)
    assert z["rows_by_code"] == {"addendum": 0, "clerk_note": 1, "gap": 0, "differs": 0}
    assert (z["marker_rows"], z["unmatched_share"], z["unexplained_share"]) == (10, pytest.approx(0.1), 0.0)

    totals = plan["totals"]
    assert totals["rows_by_code"] == {"addendum": 2, "clerk_note": 2, "gap": 1, "differs": 1}
    assert (totals["unmatched_rows"], totals["unexplained_rows"], totals["marker_rows"]) == (6, 2, 41)
    assert totals["unmatched_share"] == pytest.approx(6 / 41)
    assert totals["unexplained_share"] == pytest.approx(2 / 41)
    assert list(totals["by_year"]) == [2024, 2025]
    assert totals["by_year"][2025] == {
        "marker_rows": 31, "unmatched_rows": 5, "unmatched_share": pytest.approx(5 / 31), "unexplained_rows": 2,
        "unexplained_share": pytest.approx(2 / 31),
        "rows_by_code": {"addendum": 2, "clerk_note": 1, "gap": 1, "differs": 1}, "consent_flips": 0}
    assert totals["by_year"][2024] == {
        "marker_rows": 10, "unmatched_rows": 1, "unmatched_share": pytest.approx(0.1), "unexplained_rows": 0,
        "unexplained_share": 0.0,
        "rows_by_code": {"addendum": 0, "clerk_note": 1, "gap": 0, "differs": 0}, "consent_flips": 0}
    # The stop line is the raw share's, as before.
    assert plan["stop"] is True and plan["explained_allowed"] is False


def test_the_shares_count_a_meeting_skipped_for_its_share_and_the_flips_only_planned_meetings(coded):
    with db_cursor() as cur:
        # W: 4 rows, 2 of them another item's text: skipped above 25%. V: one row stored as consent the PDF does not mark.
        w = _coded_meeting(cur, _city(cur, SLUG), coded["cache"], "1812", date(2025, 4, 1), 4, differs={1, 2})
        cur.execute("UPDATE agenda_items SET is_consent = TRUE WHERE id = ANY(%s)", ([w[3], coded["y"][2]],))
    plan = _plan_coded(coded)
    entry = _by_clip(plan)["1812"]
    assert (entry["status"], entry["reason"]) == ("skipped", "unmatched share above 25%")
    assert entry["rows_by_code"]["differs"] == 2 and entry["unexplained_share"] == pytest.approx(0.5)
    year = plan["totals"]["by_year"][2025]
    assert (year["marker_rows"], year["unmatched_rows"], year["unexplained_rows"]) == (35, 7, 4)
    assert plan["totals"]["rows_by_code"]["differs"] == 3
    # The flip in the skipped meeting is not planned and not counted; the one in a planned meeting is.
    assert year["consent_flips"] == 1 and plan["totals"]["columns_to_change"]["is_consent"] == 1


def test_a_meeting_not_compared_holds_the_new_keys_empty(seeded):
    plan = _plan(seeded)
    for clip in ("1650", "1651", "1652", "1653", "1654", "1655"):
        entry = _by_clip(plan)[clip]
        assert entry["rows_by_code"] == {"addendum": 0, "clerk_note": 0, "gap": 0, "differs": 0}, clip
        assert (entry["marker_rows"], entry["unmatched_share"], entry["unexplained_share"]) == (0, 0.0, 0.0), clip
    assert _by_clip(plan)["1931"]["rows_by_code"] == {"addendum": 1, "clerk_note": 0, "gap": 0, "differs": 0}
    assert plan["totals"]["unexplained_rows"] == 0 and plan["totals"]["unexplained_share"] == 0.0


def test_plan_lists_each_agenda_files_flags_and_skips_for_none_of_the_three(coded):
    s = coded
    (s["cache"] / "1811.txt").write_text(_dated((s["cache"] / "1811.txt").read_text(), "March 20, 2025"))
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        little = _meeting(cur, city, "1813", date(2025, 5, 6))
        _player(cur, little, "ITEM 1.", _title(1))
        (s["cache"] / "1813.txt").write_text("REGULAR MEETING OF THE COUNCIL\nMINUTES NOT READY\n")
        reads = _coded_meeting(cur, city, s["cache"], "1814", date(2025, 5, 13), 3)
        (s["cache"] / "1814.txt").write_text(
            (s["cache"] / "1814.txt").read_text() + "Ayes: Abbott, Hoyt\nNays: None\n")
        s["not_fetched"] = _meeting(cur, city, "1815", date(2025, 5, 20))
    plan = _plan_coded(s)
    meetings = _by_clip(plan)
    assert {clip: m["agenda_flags"] for clip, m in meetings.items()} == {
        "1810": [], "1811": ["date_differs"], "1750": [], "1813": ["little_text"], "1814": ["reads_as_minutes"],
        "1815": []}
    assert plan["totals"]["agenda_flags"] == {
        "same_as_minutes": [], "reads_as_minutes": ["1814"], "little_text": ["1813"], "date_differs": ["1811"]}
    # Report-only: each is planned or skipped as it was before the check existed.
    assert (meetings["1811"]["status"], len(meetings["1811"]["changes"])) == ("planned", 10)
    assert (meetings["1814"]["status"], len(meetings["1814"]["changes"])) == ("planned", 3)
    assert meetings["1813"]["reason"] == "no marker found in the text"
    assert set(reads) == {"meeting", 1, 2, 3}


@pytest.mark.parametrize("flag, clip", [("date_differs", "1811"), ("reads_as_minutes", "1814"), ("little_text", "1813")])
def test_a_flag_is_a_skip_only_when_the_plan_is_told_so(coded, flag, clip):
    s = coded
    (s["cache"] / "1811.txt").write_text(_dated((s["cache"] / "1811.txt").read_text(), "March 20, 2025"))
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        _player(cur, _meeting(cur, city, "1813", date(2025, 5, 6)), "ITEM 1.", _title(1))
        (s["cache"] / "1813.txt").write_text("REGULAR MEETING OF THE COUNCIL\nMINUTES NOT READY\n")
        _coded_meeting(cur, city, s["cache"], "1814", date(2025, 5, 13), 3)
        (s["cache"] / "1814.txt").write_text(
            (s["cache"] / "1814.txt").read_text() + "Ayes: Abbott, Hoyt\nNays: None\n")
    without = _plan_coded(s)
    told = _plan_coded(s, skip_agenda_flags=(flag,))
    entry = _by_clip(told)[clip]
    assert (entry["status"], entry["reason"]) == ("skipped", f"agenda file flagged: {flag}")
    assert entry["changes"] == [] and entry["unmatched"] == [] and entry["marker_rows"] == 0
    assert entry["agenda_flags"] == [flag]
    assert told["totals"]["meetings_skipped"][f"agenda file flagged: {flag}"] == 1
    # Every other meeting is planned as it was, the two that carry another flag among them.
    for other, was in _by_clip(without).items():
        if other != clip:
            assert _by_clip(told)[other] == was, other
    # Its rows leave the shares.
    gone = _by_clip(without)[clip]["marker_rows"]
    assert told["totals"]["marker_rows"] == without["totals"]["marker_rows"] - gone
    # No flag given is the argument not given.
    assert _plan_coded(s, skip_agenda_flags=()) == without


def test_a_flag_the_check_does_not_name_or_that_always_skips_is_refused(coded):
    for flag in ("same_as_minutes", "bad_pdf"):
        with pytest.raises(ValueError, match="skip_agenda_flags"):
            _plan_coded(coded, skip_agenda_flags=(flag,))


def test_a_meeting_whose_agenda_file_is_its_minutes_is_skipped_when_the_minutes_cache_is_given(coded):
    s = coded
    (s["minutes"] / "minutes-1811.txt").write_text((s["cache"] / "1811.txt").read_text())
    (s["minutes"] / "minutes-1750.txt").write_text("The Council met, and upon the roll being called\n")
    without = _plan_coded(s)
    assert (_by_clip(without)["1811"]["status"], len(_by_clip(without)["1811"]["changes"])) == ("planned", 10)
    assert without["totals"]["agenda_flags"]["same_as_minutes"] == []

    given = _plan_coded(s, minutes_cache_dir=s["minutes"])
    entry = _by_clip(given)["1811"]
    assert (entry["status"], entry["reason"]) == ("skipped", "agenda file is the minutes")
    assert entry["changes"] == [] and entry["inserts"] == [] and entry["agenda_flags"] == ["same_as_minutes"]
    assert given["totals"]["agenda_flags"]["same_as_minutes"] == ["1811"]
    assert given["totals"]["meetings_skipped"] == {"agenda file is the minutes": 1}
    assert given["totals"]["marker_rows"] == without["totals"]["marker_rows"] - 10
    # A meeting whose minutes are another text, and one whose minutes are not cached, are planned as before.
    assert _by_clip(given)["1750"] == _by_clip(without)["1750"]
    assert _by_clip(given)["1810"] == _by_clip(without)["1810"]
    # None is the argument not given.
    assert _plan_coded(s, minutes_cache_dir=None) == without


def test_the_minutes_file_is_skipped_before_its_stored_items_are_asked_for(empty):
    s = empty
    minutes = s["cache"].parent / "minutes"
    minutes.mkdir()
    (minutes / "minutes-1710.txt").write_text((s["cache"] / "1710.txt").read_text())
    for more in ({}, {"insert_empty": True}):
        entry = _by_clip(_plan_empty(s, minutes_cache_dir=minutes, **more))["1710"]
        assert (entry["status"], entry["reason"], entry["inserts"]) == ("skipped", "agenda file is the minutes", [])


@pytest.mark.parametrize("flagged, text", [
    ("date_differs", lambda text: _dated(text, "April 16, 2024")),
    ("reads_as_minutes", lambda text: text + "Ayes: Abbott, Hoyt\nNays: None\n"),
])
def test_under_insert_empty_any_flag_blocks_the_insert(empty, flagged, text):
    s = empty
    (s["cache"] / "1710.txt").write_text(text((s["cache"] / "1710.txt").read_text()))
    (s["cache"] / "1712.txt").write_text(text((s["cache"] / "1712.txt").read_text()))
    plan = _plan_empty(s, insert_empty=True)
    entry = _by_clip(plan)["1710"]
    assert (entry["status"], entry["reason"]) == ("skipped", f"agenda file flagged: {flagged}")
    assert entry["inserts"] == [] and "whole_agenda" not in entry
    assert (plan["totals"]["items_to_insert"], plan["totals"]["meetings_given_items"]) == (0, 0)
    # A flagged meeting that has stored rows is not an insert: it is planned as it is without the argument.
    assert _by_clip(plan)["1712"]["status"] == "planned" and len(_by_clip(plan)["1712"]["changes"]) == 2
    # Without the argument the meeting is skipped for what it was skipped for.
    assert _by_clip(_plan_empty(s))["1710"]["reason"] == "no stored items"


def test_under_insert_empty_an_agenda_with_no_flag_is_still_given_its_items(empty):
    plan = _plan_empty(empty, insert_empty=True)
    assert _by_clip(plan)["1710"]["agenda_flags"] == [] and len(_by_clip(plan)["1710"]["inserts"]) == 3


# rows, clerk's notes, rows of another item's text; whether a ruling may allow the window.
_OVER_THE_LINE = [
    (40, {1, 2, 3}, set(), True),        # 7.5% raw, nothing unexplained
    (40, {1}, {2, 3}, True),             # 7.5% raw, 5.0% unexplained: at the line is allowed
    (40, set(), {1, 2, 3}, False),       # 7.5% unexplained
    (39, {1}, {2, 3}, False),            # 2 of 39 is 5.13%
]


@pytest.mark.parametrize("rows, notes, differs, allowed", _OVER_THE_LINE)
def test_a_window_over_the_stop_line_is_applied_only_by_ruling_and_only_when_what_is_unexplained_is_under_it(
        clean, tmp_path, rows, notes, differs, allowed):
    from docket.services.agenda_text import apply_window, plan_window

    with db_cursor() as cur:
        ids = _coded_meeting(cur, _city(cur, EDGE_SLUG), tmp_path, "1800", date(2025, 3, 4), rows,
                             notes=notes, differs=differs)
    before = _city_rows(EDGE_SLUG)

    plain = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)
    assert plain["stop"] is True and plain["explained_allowed"] is False
    said: list[str] = []
    result = apply_window(plain, tmp_path / "applied.jsonl", report=said.append)
    assert (result["refused"], result["updated"]) == ("stop", 0)
    assert said[1] == "REFUSED: unmatched share %.2f%% is above 5%%; nothing written" % (300 / rows)
    assert _city_rows(EDGE_SLUG) == before and not (tmp_path / "applied.jsonl").exists()

    ruled = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path, allow_explained=True)
    # The ruling changes what may be written and nothing the plan says of a row.
    assert ruled["stop"] is True and ruled["explained_allowed"] is allowed
    assert ruled["meetings"] == plain["meetings"] and ruled["totals"] == plain["totals"]
    said = []
    result = apply_window(ruled, tmp_path / "applied.jsonl", report=said.append)
    after = _city_rows(EDGE_SLUG)
    if not allowed:
        assert (result["refused"], result["updated"]) == ("stop", 0)
        assert after == before and not (tmp_path / "applied.jsonl").exists()
        return
    assert (result["refused"], result["updated"], result["guard_refused"]) == (None, rows - 3, 0)
    assert said[1] == ("ALLOWED: unmatched share 7.50%% is above 5%%; unexplained share %.2f%% is not"
                       % (100 * len(differs) / rows))
    # Every row with a code keeps all six columns as stored; every other row holds the PDF's text.
    for n in notes | differs:
        assert after[ids[n]] == before[ids[n]]
    assert all(after[ids[n]]["description"] == _title(n) + MAYOR for n in range(4, rows + 1))


def test_a_window_under_the_stop_line_needs_no_ruling_and_is_given_none(coded, tmp_path):
    from docket.services.agenda_text import apply_window, plan_window

    plan = plan_window(SLUG, date(2025, 3, 11), date(2025, 3, 11), coded["cache"], allow_explained=True)
    assert (plan["stop"], plan["explained_allowed"]) == (False, False)
    said: list[str] = []
    assert apply_window(plan, tmp_path / "applied.jsonl", report=said.append)["updated"] == 10
    assert not any(line.startswith("ALLOWED") for line in said)


def test_apply_reads_a_plan_made_before_the_ruling_existed_as_not_allowed(clean, tmp_path):
    from docket.services.agenda_text import apply_window, plan_window

    with db_cursor() as cur:
        _coded_meeting(cur, _city(cur, EDGE_SLUG), tmp_path, "1800", date(2025, 3, 4), 40, notes={1, 2, 3})
    plan = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path, allow_explained=True)
    del plan["explained_allowed"]
    assert apply_window(plan, tmp_path / "applied.jsonl", report=lambda line: None)["refused"] == "stop"


# --- the script's new arguments and lines ---


def _coded_args(s: dict, *more: str) -> list[str]:
    return [*_window_args(s), *more]


@pytest.mark.parametrize("command", ["dry-run", "apply"])
@pytest.mark.parametrize("flag", ["--minutes-cache", "--skip-agenda-flag", "--allow-explained", "--lists"])
def test_script_help_names_the_checks_arguments(capsys, command, flag):
    with pytest.raises(SystemExit) as exit_:
        _script_main()([command, "--help"])
    assert exit_.value.code == 0
    assert flag in capsys.readouterr().out


def test_script_prints_the_shares_the_codes_the_meetings_and_the_flags_after_its_old_lines(coded, capsys):
    s = coded
    (s["cache"] / "1811.txt").write_text(_dated((s["cache"] / "1811.txt").read_text(), "March 20, 2025"))
    assert _script_main()(["dry-run", *_coded_args(s)]) == 4
    lines = capsys.readouterr().out.splitlines()
    at = lines.index("STOP: unmatched share 14.63% is above 5%")
    assert lines[at - 1] == "nothing written"
    assert lines[at + 1:] == [
        "unexplained=2 of 41 rows with a marker (4.88%)",
        "year 2024: unmatched=1 of 10 rows with a marker (10.00%) unexplained=0 (0.00%)",
        "year 2024: rows by code: addendum=0 clerk_note=1 gap=0 differs=0",
        "year 2024: is_consent flips=0",
        "year 2025: unmatched=5 of 31 rows with a marker (16.13%) unexplained=2 (6.45%)",
        "year 2025: rows by code: addendum=2 clerk_note=1 gap=1 differs=1",
        "year 2025: is_consent flips=0",
        "meeting 2025-03-04 clip 1810 planned: unmatched=5 of 21 (23.81%) unexplained=2 (9.52%)",
        "meeting 2024-06-04 clip 1750 planned: unmatched=1 of 10 (10.00%) unexplained=0 (0.00%)",
        "agenda-file flags: same_as_minutes=0 reads_as_minutes=0 little_text=0 date_differs=1",
        "agenda-file flag date_differs: clip 1811",
    ]


def test_script_passes_the_checks_arguments_on_only_when_given(coded, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    calls: list[tuple] = []
    real = agenda_text.plan_window

    def recording(*args, **kwargs):
        calls.append((len(args), kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(agenda_text, "plan_window", recording)
    s = coded
    path = tmp_path / "applied.jsonl"
    # Without one of them the service is called as it always was: four values and no name.
    assert _script_main()(["dry-run", *_coded_args(s)]) == 4
    assert _script_main()(["apply", *_coded_args(s), "--applied", str(path)]) == 4
    assert calls == [(4, {}), (4, {})]
    calls.clear()
    assert _script_main()(["dry-run", *_coded_args(s), "--minutes-cache", str(s["minutes"])]) == 4
    assert _script_main()(["dry-run", *_coded_args(s), "--skip-agenda-flag", "date_differs",
                           "--skip-agenda-flag", "little_text"]) == 4
    assert _script_main()(["apply", *_coded_args(s), "--applied", str(path), "--allow-explained"]) == 0
    # --lists is the script's own: the service's plan is not told of it.
    assert _script_main()(["dry-run", *_coded_args(s), "--lists", str(tmp_path / "lists")]) == 4
    assert calls == [
        (4, {"minutes_cache_dir": s["minutes"]}),
        (4, {"skip_agenda_flags": ("date_differs", "little_text")}),
        (4, {"allow_explained": True}),
        (4, {}),
    ]
    capsys.readouterr()


def test_script_refuses_a_flag_that_is_not_one_of_the_three(coded, capsys):
    for flag in ("same_as_minutes", "bad_pdf"):
        with pytest.raises(SystemExit) as exit_:
            _script_main()(["dry-run", *_coded_args(coded), "--skip-agenda-flag", flag])
        assert exit_.value.code == 2
    capsys.readouterr()


def test_script_apply_of_a_window_over_the_line_writes_only_with_allow_explained_and_yes(coded, tmp_path, capsys):
    s = coded
    path = tmp_path / "applied.jsonl"
    before = _checksum()
    stop = "STOP: unmatched share 14.63% is above 5%"
    # Without the ruling: refused, with or without --yes, as before.
    for yes in ([], ["--yes"]):
        assert _script_main()(["apply", *_coded_args(s), "--applied", str(path), *yes]) == 4
        lines = capsys.readouterr().out.splitlines()
        assert lines[lines.index(stop) - 1] == "nothing written" and "unexplained=2 of 41 rows with a marker (4.88%)" in lines
        assert _checksum() == before and not path.exists()
    # With it and without --yes: nothing written, and the line that says the ruling would be used.
    assert _script_main()(["apply", *_coded_args(s), "--applied", str(path), "--allow-explained"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert stop not in lines and "nothing written; --yes writes" in lines
    assert lines[-1] == "--allow-explained: unmatched share 14.63% is above 5%; unexplained share 4.88% is not"
    assert _checksum() == before and not path.exists()
    # With both: written.
    assert _script_main()(["apply", *_coded_args(s), "--applied", str(path), "--allow-explained", "--yes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "ALLOWED: unmatched share 14.63% is above 5%; unexplained share 4.88% is not" in lines
    assert "meetings applied=3 faulted=0 rows updated=35 items inserted=0 rows left alone by the guard=0" in lines
    assert sorted(line["clip"] for line in _lines(path)) == ["1750", "1810", "1811"]
    rows = _city_rows()
    assert rows[s["x"][17]]["title"] == f"ITEM 17.\n{NOTE}" and rows[s["x"][17]]["description"] is None
    assert rows[s["x"][21]]["description"] is None and rows[s["x"][1]]["description"] == _title(1) + MAYOR


def test_script_apply_with_allow_explained_is_still_refused_when_the_unexplained_share_is_over_the_line(
        coded, tmp_path, capsys):
    s = coded
    path = tmp_path / "applied.jsonl"
    before = _checksum()
    # 2025 alone: 2 of 31 rows unexplained, 6.45%.
    args = ["apply", "--city", SLUG, "--since", "2025-01-01", "--until", "2025-12-31", "--cache", str(s["cache"]),
            "--applied", str(path), "--allow-explained"]
    for yes in ([], ["--yes"]):
        assert _script_main()([*args, *yes]) == 4
        lines = capsys.readouterr().out.splitlines()
        assert "STOP: unmatched share 16.13% is above 5%" in lines
        assert lines[-1] == "--allow-explained: refused, unexplained share 6.45% is above 5%"
        assert _checksum() == before and not path.exists()


def test_dry_run_with_allow_explained_still_stops_and_says_what_an_apply_would_do(coded, capsys):
    assert _script_main()(["dry-run", *_coded_args(coded), "--allow-explained"]) == 4
    lines = capsys.readouterr().out.splitlines()
    assert "STOP: unmatched share 14.63% is above 5%" in lines
    assert lines[-1] == "--allow-explained: unmatched share 14.63% is above 5%; unexplained share 4.88% is not"
    # A window under the line has nothing to rule on: neither sub-command prints the line.
    under = ["--city", SLUG, "--since", "2025-03-11", "--until", "2025-03-11", "--cache", str(coded["cache"]),
             "--allow-explained"]
    assert _script_main()(["dry-run", *under]) == 0
    assert _script_main()(["apply", *under, "--applied", str(coded["cache"] / "applied.jsonl")]) == 0
    assert not [line for line in capsys.readouterr().out.splitlines() if line.startswith("--allow-explained")]


def _tsv(path) -> list[list[str]]:
    return [line.split("\t") for line in path.read_text().splitlines()]


def test_lists_writes_four_files_for_each_year_of_the_window(coded, tmp_path, capsys):
    s = coded
    x, y = s["x"], s["y"]
    with db_cursor() as cur:
        # One row the PDF does not mark consent is stored as consent, under a CONSENT marker.
        cur.execute("UPDATE agenda_items SET is_consent = TRUE, title = replace(title, 'ITEM 2.', 'CONSENT ITEM 2.') "
                    "WHERE id = %s", (y[2],))
    (s["cache"] / "1811.txt").write_text(_dated((s["cache"] / "1811.txt").read_text(), "March 20, 2025"))
    lists = tmp_path / "lists"
    before = _checksum()
    assert _script_main()(["dry-run", *_coded_args(s), "--lists", str(lists)]) == 4
    assert _checksum() == before
    assert sorted(p.name for p in lists.iterdir()) == sorted(
        f"{name}-{year}.tsv" for year in (2024, 2025, 2026)
        for name in ("consent-flips", "explained", "explained-sample", "agenda-flags"))
    printed = capsys.readouterr().out.splitlines()
    assert printed[-1] == f"lists written to {lists}: 12 files"

    assert _tsv(lists / "consent-flips-2025.tsv") == [
        ["clip", "date", "id", "stored", "new", "marker"],
        ["1811", "2025-03-11", str(y[2]), "true", "false", "CONSENT ITEM 2."]]
    assert _tsv(lists / "consent-flips-2024.tsv") == [["clip", "date", "id", "stored", "new", "marker"]]

    explained = _tsv(lists / "explained-2025.tsv")
    assert explained[0] == ["clip", "date", "status", "id", "outcome", "code", "stored_title", "pdf_title"]
    assert [row[:6] for row in explained[1:]] == [
        ["1810", "2025-03-04", "planned", str(x[15]), "not_in_pdf", "gap"],
        ["1810", "2025-03-04", "planned", str(x[17]), "text_differs", "clerk_note"],
        ["1810", "2025-03-04", "planned", str(x[18]), "text_differs", "differs"],
        ["1810", "2025-03-04", "planned", str(x[19]), "addendum_bare", "addendum"],
        ["1810", "2025-03-04", "planned", str(x[21]), "not_in_pdf", "addendum"]]
    # A line break or a tab inside a title is written as two characters, so a row is one line.
    assert explained[2][6:] == [f"ITEM 17.\\n{NOTE}", _title(17)]
    assert explained[1][6:] == [f"ITEM 15.\\n{_title(15)}"[:256], ""]

    sample = _tsv(lists / "explained-sample-2025.tsv")
    assert sample[0] == ["code", "clip", "id", "stored_title", "pdf_text"]
    assert sorted(row[:3] for row in sample[1:]) == sorted([
        ["addendum", "1810", str(x[19])], ["addendum", "1810", str(x[21])], ["clerk_note", "1810", str(x[17])]])
    by_id = {row[2]: row for row in sample[1:]}
    assert by_id[str(x[17])][3:] == [f"ITEM 17.\\n{NOTE}", _title(17) + MAYOR]
    assert by_id[str(x[21])][3:] == [f"ITEM 21.\\n{ON_THE_FLOOR}", ""]

    assert _tsv(lists / "agenda-flags-2025.tsv") == [
        ["clip", "date", "flag", "status", "reason"], ["1811", "2025-03-11", "date_differs", "planned", ""]]
    assert _tsv(lists / "agenda-flags-2026.tsv") == [["clip", "date", "flag", "status", "reason"]]

    # A second run writes the same bytes; `apply` writes them too, and nothing to the database without --yes.
    first = {p.name: p.read_bytes() for p in lists.iterdir()}
    assert _script_main()(["apply", *_coded_args(s), "--applied", str(tmp_path / "a.jsonl"), "--lists", str(lists)]) == 4
    assert {p.name: p.read_bytes() for p in lists.iterdir()} == first and _checksum() == before
    capsys.readouterr()


def test_the_sample_of_an_explained_code_is_its_first_20_rows_by_the_hash_of_year_code_and_id(clean, tmp_path):
    import hashlib

    from docket.services.agenda_text import plan_window, window_lists

    with db_cursor() as cur:
        city = _city(cur, EDGE_SLUG)
        a = _coded_meeting(cur, city, tmp_path, "1800", date(2025, 3, 4), 120, notes=set(range(1, 16)), on_the_floor=14)
        b = _coded_meeting(cur, city, tmp_path, "1801", date(2025, 3, 11), 120, notes=set(range(1, 16)), on_the_floor=14)
    plan = plan_window(EDGE_SLUG, SINCE, UNTIL, tmp_path)
    lists = window_lists(plan)
    assert len(lists["explained-2025.tsv"]) == 1 + 58
    sample = lists["explained-sample-2025.tsv"][1:]
    assert [row[0] for row in sample] == ["addendum"] * 20 + ["clerk_note"] * 20

    def first_20(code: str, ids: list[int]) -> list[str]:
        return [str(i) for i in sorted(ids, key=lambda i: hashlib.md5(f"2025:{code}:{i}".encode()).hexdigest())[:20]]

    notes = [m[n] for m in (a, b) for n in range(1, 16)]
    floor = [m[n] for m in (a, b) for n in range(121, 135)]
    assert [row[2] for row in sample[:20]] == first_20("addendum", floor)
    assert [row[2] for row in sample[20:]] == first_20("clerk_note", notes)
    # Neither is the first twenty by id.
    assert [row[2] for row in sample[20:]] != [str(i) for i in sorted(notes)[:20]]


# --- the number-only guard (plan `birmingham-item-text-2008-2023`, M3) ---------------------
#
# A bare marker has no word, so nothing on the row confirms its number. In a window that ends
# before 2024-01-01 the plan reads each meeting's worded rows: one that differs from the PDF item
# of its number and whose words are another item's is shifted, and a meeting with two or more
# shifted rows is `version_mismatch`. Its number-only matches are not written; its text matches
# are. One shifted row is reported and nothing is withheld. A year of which the guard withholds
# more than 5% of the rows with a marker is held: `apply` writes nothing without `--allow-withheld`.
# A window that ends in 2024 or later is planned, saved and printed as it was.

PLAN_BEFORE_M3 = FIXTURES / "seeded-2024-2026-plan-before-m3.jsonl"
DRY_RUN_BEFORE_M3 = FIXTURES / "seeded-2024-2026-dry-run-before-m3.txt"
# The keys the guard adds, in a window that ends before 2024 and in no other.
_M3_TOTALS_KEYS = ["guard"]
_M3_ENTRY_KEYS = ["shifted_rows", "version_mismatch", "withheld", "parity"]
_M3_YEAR_KEYS = ["version_mismatch_meetings", "one_shifted_meetings", "withheld_rows", "withheld_share"]
_M3_PLAN_KEYS = ["hold", "withheld_allowed"]
_PLAN_KEYS = ["slug", "since", "until", "meetings", "totals", "stop", "explained_allowed"]
SINCE_2012, UNTIL_2012 = date(2012, 1, 1), date(2012, 12, 31)


def _saved_plan_named(path, s: dict) -> str:
    """A saved plan of the seeded city, whole, its ids replaced by the fixture's names."""
    names = _item_names(s)
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    for value in lines[0]["totals"]["values_to_become_empty"]:
        value["id"] = names[value["id"]]
    for line in lines[1:]:
        line["meeting_id"] = f"meeting of clip {line['clip']}"
        for row in line["changes"] + line["unmatched"]:
            row["id"] = names[row["id"]]
        line["merge_groups"] = [[names[i] for i in group] for group in line["merge_groups"]]
    return "".join(json.dumps(line) + "\n" for line in lines)


def _guard_meeting(cur, city: int, cache, clip: str, day: date, rows: int, *, shifted=(), bare=(), notes=(),
                   twice=(), stored_again=None) -> dict:
    """A meeting of player rows 1 to `rows` against a PDF that prints the same numbers.

    A `shifted` row holds the words the PDF prints under the next number, a `bare` row is a marker
    and nothing else, a `notes` row holds a clerk's note, and each number of `twice` gets a second
    row, a bare marker (its id under `(n, "again")`). `stored_again` maps a shifted number to how
    many more rows hold the same marker and the same words, one chapter stored more than once (their
    ids under `(n, "copy", k)`, k from 1). The ids are returned by number.
    """
    meeting = _meeting(cur, city, clip, day)
    ids: dict = {"meeting": meeting}
    for n in range(1, rows + 1):
        if n in shifted:
            ids[n] = _player(cur, meeting, f"ITEM {n}.", _title(n + 1))
        elif n in bare:
            ids[n] = _row(cur, meeting, f"ITEM {n}.")
        elif n in notes:
            ids[n] = _player(cur, meeting, f"ITEM {n}.", NOTE)
        else:
            ids[n] = _player(cur, meeting, f"ITEM {n}.", _title(n))
    for n in twice:
        ids[(n, "again")] = _row(cur, meeting, f"ITEM {n}.")
    for n, copies in (stored_again or {}).items():
        for k in range(1, copies + 1):
            ids[(n, "copy", k)] = _player(cur, meeting, f"ITEM {n}.", _title(n + 1))
    (cache / f"{clip}.txt").write_text(_agenda([(str(n), "", _title(n), MAYOR) for n in range(1, rows + 1)]))
    return ids


def _guarded(tmp_path, *, day: date = date(2012, 3, 6), shifted=(2, 3), others: int = 60, slug: str = SLUG,
             other_day: date | None = None, **more) -> dict:
    """G (clip 600): 12 rows, `shifted` of them shifted, 7 to 9 bare markers. H (clip 601): `others` rows, all matched."""
    cache = tmp_path / "cache"
    cache.mkdir(exist_ok=True)
    s: dict = {"cache": cache}
    with db_cursor() as cur:
        city = _city(cur, slug)
        s["g"] = _guard_meeting(cur, city, cache, "600", day, 12, shifted=set(shifted), bare={7, 8, 9}, **more)
        if others:
            s["h"] = _guard_meeting(cur, city, cache, "601", other_day or day.replace(day=13), others)
    return s


@pytest.fixture
def guarded(clean, tmp_path):
    return _guarded(tmp_path)


def _plan_2012(s: dict, **more) -> dict:
    from docket.services.agenda_text import plan_window

    return plan_window(SLUG, SINCE_2012, UNTIL_2012, s["cache"], **more)


def test_a_meeting_before_2024_with_two_shifted_rows_is_version_mismatch_and_its_number_only_rows_are_withheld(guarded):
    ids = guarded["g"]
    plan = _plan_2012(guarded)
    g = _by_clip(plan)["600"]
    assert (g["status"], g["reason"]) == ("planned", None)
    assert g["version_mismatch"] is True
    assert g["shifted_rows"] == [
        {"id": ids[2], "stored_number": 2, "pdf_number": 3, "offset": 1, "fits": [3]},
        {"id": ids[3], "stored_number": 3, "pdf_number": 4, "offset": 1, "fits": [4]}]
    # Its three number-only rows are listed as withheld and planned no change; its text matches are changes.
    assert g["withheld"] == [ids[7], ids[8], ids[9]]
    assert g["rows_by_outcome"]["matched_number_only"] == 3
    assert sorted(c["id"] for c in g["changes"]) == sorted(ids[n] for n in (1, 4, 5, 6, 10, 11, 12))
    assert {c["outcome"] for c in g["changes"]} == {"matched_text"}
    # The shifted rows are unmatched rows as they were: they keep what they hold.
    assert sorted(u["id"] for u in g["unmatched"]) == [ids[2], ids[3]]
    # The other meeting has no shifted row and is planned whole.
    h = _by_clip(plan)["601"]
    assert (h["version_mismatch"], h["shifted_rows"], h["withheld"], len(h["changes"])) == (False, [], [], 60)
    assert plan["totals"]["rows_to_change"] == 67
    assert (plan["stop"], plan["hold"], plan["withheld_allowed"]) == (False, False, False)


def test_apply_leaves_the_withheld_rows_of_a_version_mismatch_meeting_as_stored(guarded, tmp_path):
    ids = guarded["g"]
    before = _city_rows()
    said: list[str] = []
    result = _apply(_plan_2012(guarded), tmp_path / "applied.jsonl", said)
    assert (result["refused"], result["updated"], result["guard_refused"]) == (None, 67, 0)
    after = _city_rows()
    for n in (7, 8, 9, 2, 3):
        assert after[ids[n]] == before[ids[n]], n
    assert after[ids[7]]["title"] == "ITEM 7." and after[ids[7]]["description"] is None
    for n in (1, 4, 5, 6, 10, 11, 12):
        assert after[ids[n]]["description"] == _title(n) + MAYOR, n
    line = next(line for line in _lines(tmp_path / "applied.jsonl") if line["clip"] == "600")
    assert line["updated"] == sorted(ids[n] for n in (1, 4, 5, 6, 10, 11, 12)) and line["refused"] == []
    # A second plan still withholds them: nothing the apply wrote changed the meeting's worded rows.
    again = _by_clip(_plan_2012(guarded))["600"]
    assert again["withheld"] == [ids[7], ids[8], ids[9]] and again["changes"] == []


def test_one_shifted_row_is_reported_and_the_meeting_is_planned_whole(clean, tmp_path):
    s = _guarded(tmp_path, shifted=(2,))
    ids = s["g"]
    plan = _plan_2012(s)
    g = _by_clip(plan)["600"]
    assert g["version_mismatch"] is False and g["withheld"] == []
    assert g["shifted_rows"] == [{"id": ids[2], "stored_number": 2, "pdf_number": 3, "offset": 1, "fits": [3]}]
    assert sorted(c["id"] for c in g["changes"]) == sorted(ids[n] for n in range(1, 13) if n != 2)
    assert sorted(c["id"] for c in g["changes"] if c["outcome"] == "matched_number_only") == [ids[7], ids[8], ids[9]]
    guard = plan["totals"]["guard"]
    assert (guard["version_mismatch_meetings"], guard["one_shifted_meetings"], guard["withheld_rows"]) == ([], ["600"], 0)


# Plan `birmingham-item-text-2008-2023`, M3b: a meeting is `version_mismatch` when its shifted rows
# carry two or more different stored numbers. One chapter stored twice, both rows shifted the same
# way (clip 488 of 2010), is one shifted number: nothing is withheld, and the meeting is listed in
# a line of its own. The keys and the counts that say "one shifted row" still mean one row.


@pytest.mark.parametrize("copies", [1, 2])
def test_one_number_shifted_on_two_rows_or_three_is_not_version_mismatch_and_nothing_is_withheld(
        clean, tmp_path, copies):
    s = _guarded(tmp_path, shifted=(2,), stored_again={2: copies})
    ids = s["g"]
    plan = _plan_2012(s)
    g = _by_clip(plan)["600"]
    assert (g["status"], g["reason"]) == ("planned", None)
    shifted = [{"id": ids[2], "stored_number": 2, "pdf_number": 3, "offset": 1, "fits": [3]}] + [
        {"id": ids[(2, "copy", k)], "stored_number": 2, "pdf_number": 3, "offset": 1, "fits": [3]}
        for k in range(1, copies + 1)]
    assert sorted(g["shifted_rows"], key=lambda row: row["id"]) == shifted
    assert g["version_mismatch"] is False and g["withheld"] == []
    # The meeting is planned whole: the three bare markers are changes, by their number alone.
    assert sorted(c["id"] for c in g["changes"]) == sorted(ids[n] for n in range(1, 13) if n != 2)
    assert sorted(c["id"] for c in g["changes"] if c["outcome"] == "matched_number_only") == [ids[7], ids[8], ids[9]]
    # It is no version mismatch, and it is not a meeting with one shifted row either.
    guard = plan["totals"]["guard"]
    assert guard == {"version_mismatch_meetings": [], "one_shifted_meetings": [], "withheld_rows": 0,
                     "withheld_share": 0.0, "hold_years": []}
    year = plan["totals"]["by_year"][2012]
    assert list(year)[-4:] == _M3_YEAR_KEYS
    assert (year["version_mismatch_meetings"], year["one_shifted_meetings"], year["withheld_rows"]) == (0, 0, 0)
    assert list(g) == _ENTRY_KEYS + _M2_ENTRY_KEYS + _M3_ENTRY_KEYS
    assert (plan["stop"], plan["hold"]) == (False, False)


def test_apply_writes_the_number_only_rows_of_a_meeting_with_one_number_shifted_on_two_rows(clean, tmp_path):
    s = _guarded(tmp_path, shifted=(2,), stored_again={2: 1})
    ids = s["g"]
    before = _city_rows()
    result = _apply(_plan_2012(s), tmp_path / "applied.jsonl", [])
    assert (result["refused"], result["updated"]) == (None, 71)
    after = _city_rows()
    for n in (7, 8, 9):
        assert after[ids[n]]["description"] == _title(n) + MAYOR, n
    for key in (2, (2, "copy", 1)):
        assert after[ids[key]] == before[ids[key]], key


def test_two_different_numbers_shifted_one_of_them_on_two_rows_are_still_version_mismatch(clean, tmp_path):
    s = _guarded(tmp_path, stored_again={2: 1})
    ids = s["g"]
    plan = _plan_2012(s)
    g = _by_clip(plan)["600"]
    assert g["version_mismatch"] is True
    assert sorted((row["id"], row["stored_number"]) for row in g["shifted_rows"]) == sorted(
        [(ids[2], 2), (ids[(2, "copy", 1)], 2), (ids[3], 3)])
    assert g["withheld"] == [ids[7], ids[8], ids[9]]
    assert plan["totals"]["guard"]["version_mismatch_meetings"] == ["600"]


def test_script_prints_one_shifted_number_for_a_meeting_whose_shifted_rows_carry_one_number(clean, tmp_path, capsys):
    # 7 of 167 rows with a marker are unmatched, under the stop line.
    s = _guarded(tmp_path, shifted=(2,), stored_again={2: 1}, others=120)
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        _guard_meeting(cur, city, s["cache"], "605", date(2012, 5, 1), 12, shifted={5})
        _guard_meeting(cur, city, s["cache"], "606", date(2012, 6, 5), 20, shifted={4, 5}, bare={7, 8, 9},
                       stored_again={4: 2})
    assert _script_main()(["dry-run", *_args_2012(s)]) == 0
    lines = capsys.readouterr().out.splitlines()
    at = lines.index("agenda-file flags: same_as_minutes=0 reads_as_minutes=0 little_text=0 date_differs=0")
    assert lines[at + 1:] == [
        "number-only guard: version_mismatch meetings=1 number-only rows withheld=3 of 167 rows with a marker (1.80%) "
        "meetings with one shifted row=1",
        "guard year 2012: version_mismatch meetings=1 number-only rows withheld=3 of 167 rows with a marker (1.80%) "
        "meetings with one shifted row=1",
        "version_mismatch 2012-06-05 clip 606 planned: shifted rows=4 number-only rows withheld=3: "
        "item 4 reads as item 5 (+1), item 5 reads as item 6 (+1), item 4 reads as item 5 (+1), "
        "item 4 reads as item 5 (+1)",
        "one shifted row 2012-05-01 clip 605 planned: item 5 reads as item 6 (+1); nothing withheld",
        "one shifted number 2012-03-06 clip 600 planned: shifted rows=2: item 2 reads as item 3 (+1), "
        "item 2 reads as item 3 (+1); nothing withheld",
    ]


def test_clerks_notes_do_not_make_a_version_mismatch(clean, tmp_path):
    s = _guarded(tmp_path, shifted=(), notes={2, 3})
    g = _by_clip(_plan_2012(s))["600"]
    assert (g["version_mismatch"], g["shifted_rows"], g["withheld"]) == (False, [], [])
    assert len(g["changes"]) == 10 and len(g["unmatched"]) == 2


def test_the_same_meeting_dated_2024_in_a_window_that_ends_in_2024_is_planned_as_it_was(clean, tmp_path):
    from docket.services.agenda_text import plan_window

    s = _guarded(tmp_path, day=date(2024, 3, 5))
    ids = s["g"]
    plan = plan_window(SLUG, date(2024, 1, 1), date(2024, 12, 31), s["cache"])
    assert list(plan) == _PLAN_KEYS
    assert list(plan["totals"]) == _TOTALS_KEYS + _M2_TOTALS_KEYS
    g = _by_clip(plan)["600"]
    assert list(g) == _ENTRY_KEYS + _M2_ENTRY_KEYS
    # Its number-only rows are planned, as they were before the guard existed.
    assert sorted(c["id"] for c in g["changes"]) == sorted(ids[n] for n in range(1, 13) if n not in (2, 3))
    assert sorted(c["id"] for c in g["changes"] if c["outcome"] == "matched_number_only") == [ids[7], ids[8], ids[9]]
    assert list(plan["totals"]["by_year"][2024]) == [
        "marker_rows", "unmatched_rows", "unmatched_share", "unexplained_rows", "unexplained_share", "rows_by_code",
        "consent_flips"]
    # Told to allow what the guard withholds, it has nothing to allow and says nothing more.
    assert plan_window(SLUG, date(2024, 1, 1), date(2024, 12, 31), s["cache"], allow_withheld=True) == plan


@pytest.mark.parametrize("until, is_guarded", [(date(2023, 12, 31), True), (date(2024, 1, 1), False)])
def test_the_guard_is_of_the_window_and_a_window_that_ends_on_2024_01_01_has_none(guarded, until, is_guarded):
    from docket.services.agenda_text import plan_window

    # The meetings are of 2012 either way: it is the window's last day that is asked.
    ids = guarded["g"]
    plan = plan_window(SLUG, SINCE_2012, until, guarded["cache"])
    g = _by_clip(plan)["600"]
    assert ("guard" in plan["totals"], "version_mismatch" in g, "hold" in plan) == (is_guarded,) * 3
    planned = {c["id"] for c in g["changes"]}
    assert ({ids[7], ids[8], ids[9]} <= planned) is (not is_guarded)
    assert len(g["changes"]) == (7 if is_guarded else 10)


def test_the_saved_plan_and_the_printed_lines_of_a_2024_window_are_byte_for_byte_what_they_were(
        seeded, tmp_path, capsys):
    """2024 to 2026 are applied on production. The two files were written by the code at the commit
    before the guard's, over the same seeded rows."""
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_window_args(seeded), "--out", str(out)]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert _saved_plan_named(out, seeded) == PLAN_BEFORE_M3.read_text()
    assert _dry_run_before_m2(printed, seeded) == DRY_RUN_BEFORE_M3.read_text()
    # With the guard's own flag: the same bytes and the same lines.
    assert _script_main()(["dry-run", *_window_args(seeded), "--out", str(out), "--allow-withheld"]) == 0
    assert _saved_plan_named(out, seeded) == PLAN_BEFORE_M3.read_text()
    assert _dry_run_before_m2(capsys.readouterr().out.splitlines(), seeded) == DRY_RUN_BEFORE_M3.read_text()
    # And `apply` without --yes prints the dry run's lines but the one that says nothing was written.
    assert _script_main()(_apply_args(seeded, tmp_path / "applied.jsonl")) == 0
    applied = capsys.readouterr().out.splitlines()
    at = printed.index("nothing written")
    assert applied == printed[:at] + ["nothing written; --yes writes"] + printed[at + 1:]


def test_the_guard_counts_what_it_withholds_per_meeting_per_year_and_over_the_window(guarded):
    with db_cursor() as cur:
        _meeting(cur, _city(cur, SLUG), "602", date(2012, 3, 20))  # not fetched: never compared
    plan = _plan_2012(guarded)
    assert list(plan) == _PLAN_KEYS + _M3_PLAN_KEYS
    totals = plan["totals"]
    assert list(totals) == _TOTALS_KEYS + _M2_TOTALS_KEYS + _M3_TOTALS_KEYS
    assert totals["guard"] == {
        "version_mismatch_meetings": ["600"], "one_shifted_meetings": [], "withheld_rows": 3,
        "withheld_share": pytest.approx(3 / 72), "hold_years": []}
    assert list(totals["by_year"][2012])[-4:] == _M3_YEAR_KEYS
    year = totals["by_year"][2012]
    assert (year["version_mismatch_meetings"], year["one_shifted_meetings"], year["withheld_rows"],
            year["withheld_share"]) == (1, 0, 3, pytest.approx(3 / 72))
    meetings = _by_clip(plan)
    for clip in ("600", "601", "602"):
        assert list(meetings[clip]) == _ENTRY_KEYS + _M2_ENTRY_KEYS + _M3_ENTRY_KEYS, clip
    # The report-only signals: the two numberings side by side.
    assert meetings["600"]["parity"] == {
        "stored_numbers": 12, "pdf_numbers": 12, "stored_not_in_pdf": [], "pdf_not_stored": []}
    # A meeting that was not compared holds the keys empty.
    assert [meetings["602"][key] for key in _M3_ENTRY_KEYS] == [[], False, [], None]


def test_the_parity_of_a_meeting_names_the_numbers_each_side_lacks(clean, tmp_path):
    s = _guarded(tmp_path, others=0)
    cache = s["cache"]
    with db_cursor() as cur:
        # The PDF prints 1 to 10 less 4; the player holds 1 to 8.
        meeting = _meeting(cur, _city(cur, SLUG), "603", date(2012, 4, 3))
        for n in range(1, 9):
            _player(cur, meeting, f"ITEM {n}.", _title(n))
    (cache / "603.txt").write_text(_agenda([(str(n), "", _title(n), MAYOR) for n in range(1, 11) if n != 4]))
    entry = _by_clip(_plan_2012(s))["603"]
    assert entry["parity"] == {"stored_numbers": 8, "pdf_numbers": 9, "stored_not_in_pdf": [4], "pdf_not_stored": [9, 10]}
    # They are for reading: the meeting is planned, and its one gap is what it was.
    assert entry["status"] == "planned" and entry["rows_by_code"]["gap"] == 1 and entry["version_mismatch"] is False


def test_a_version_mismatch_meeting_skipped_for_its_share_is_listed_and_withholds_nothing(clean, tmp_path):
    s = _guarded(tmp_path)
    with db_cursor() as cur:
        # 6 rows, two of them shifted: a third unmatched, so the meeting is skipped whole as it always was.
        w = _guard_meeting(cur, _city(cur, SLUG), s["cache"], "604", date(2012, 4, 10), 6, shifted={2, 3}, bare={5})
    plan = _plan_2012(s)
    entry = _by_clip(plan)["604"]
    assert (entry["status"], entry["reason"]) == ("skipped", "unmatched share above 25%")
    assert entry["version_mismatch"] is True and [row["id"] for row in entry["shifted_rows"]] == [w[2], w[3]]
    assert entry["withheld"] == [] and entry["changes"] == []
    guard = plan["totals"]["guard"]
    # In the plan's order of meetings, newest first.
    assert guard["version_mismatch_meetings"] == ["604", "600"] and guard["withheld_rows"] == 3
    assert plan["totals"]["by_year"][2012]["version_mismatch_meetings"] == 2


def test_a_withheld_row_is_in_no_merge_group(clean, tmp_path):
    # Item 6 has a worded row and a bare marker: one PDF item matched by two rows.
    one = _guarded(tmp_path, shifted=(2,), twice=(6,))
    g = _by_clip(_plan_2012(one))["600"]
    assert g["merge_groups"] == [[one["g"][6], one["g"][(6, "again")]]]
    _delete_cities()
    two = _guarded(tmp_path, shifted=(2, 3), twice=(6,))
    g = _by_clip(_plan_2012(two))["600"]
    assert g["merge_groups"] == [] and two["g"][(6, "again")] in g["withheld"]


@pytest.mark.parametrize("others, hold", [(48, False), (47, True)])
def test_a_year_of_which_the_guard_withholds_more_than_five_percent_is_held(clean, tmp_path, others, hold):
    # 3 rows withheld of 60 is 5.00%, at the line; of 59 it is 5.08%.
    s = _guarded(tmp_path, others=others)
    plan = _plan_2012(s)
    assert plan["hold"] is hold and plan["withheld_allowed"] is False
    assert plan["totals"]["guard"]["hold_years"] == ([2012] if hold else [])
    assert plan["totals"]["guard"]["withheld_share"] == pytest.approx(3 / (12 + others))
    assert plan["stop"] is False


def test_the_hold_is_of_a_year_not_of_the_window(clean, tmp_path):
    from docket.services.agenda_text import plan_window

    # 2012 holds meeting G alone (3 of 12 withheld); 2013 holds 60 rows. Over the window, 3 of 72.
    s = _guarded(tmp_path, other_day=date(2013, 3, 5))
    plan = plan_window(SLUG, SINCE_2012, date(2013, 12, 31), s["cache"])
    guard = plan["totals"]["guard"]
    assert guard["withheld_share"] == pytest.approx(3 / 72) and guard["hold_years"] == [2012]
    assert plan["hold"] is True
    assert plan["totals"]["by_year"][2012]["withheld_share"] == pytest.approx(0.25)
    assert plan["totals"]["by_year"][2013]["withheld_share"] == 0.0


def test_apply_writes_nothing_of_a_held_window_unless_the_plan_was_told_to_allow_it(clean, tmp_path):
    from docket.services.agenda_text import apply_window

    s = _guarded(tmp_path, others=40)
    ids = s["g"]
    before = _city_rows()
    path = tmp_path / "applied.jsonl"

    plain = _plan_2012(s)
    assert (plain["stop"], plain["hold"], plain["withheld_allowed"]) == (False, True, False)
    said: list[str] = []
    result = apply_window(plain, path, report=said.append)
    assert (result["refused"], result["updated"]) == ("hold", 0)
    assert said[1] == ("REFUSED: the guard withholds more than 5% of the rows with a marker of 2012; "
                       "nothing written")
    assert _city_rows() == before and not path.exists()

    ruled = _plan_2012(s, allow_withheld=True)
    # The ruling changes what may be written and nothing the plan says of a row.
    assert (ruled["hold"], ruled["withheld_allowed"]) == (True, True)
    assert ruled["meetings"] == plain["meetings"] and ruled["totals"] == plain["totals"]
    # A plan that does not say it was allowed is not: the key's absence is no ruling.
    unsaid = {key: value for key, value in ruled.items() if key != "withheld_allowed"}
    assert apply_window(unsaid, path, report=lambda line: None)["refused"] == "hold"
    said = []
    result = apply_window(ruled, path, report=said.append)
    assert (result["refused"], result["updated"]) == (None, 47)
    assert said[1] == "ALLOWED: the guard withholds more than 5% of the rows with a marker of 2012"
    after = _city_rows()
    # The quarantined rows keep their stored text even so.
    for n in (7, 8, 9):
        assert after[ids[n]] == before[ids[n]]
    assert after[ids[1]]["description"] == _title(1) + MAYOR


def test_a_window_the_guard_does_not_hold_needs_no_ruling_and_is_given_none(guarded, tmp_path):
    plan = _plan_2012(guarded, allow_withheld=True)
    assert (plan["hold"], plan["withheld_allowed"]) == (False, False)
    said: list[str] = []
    assert _apply(plan, tmp_path / "applied.jsonl", said)["updated"] == 67
    assert not any(line.startswith("ALLOWED") for line in said)


# --- the guard's flag and lines ---


def _args_2012(s: dict, *more: str) -> list[str]:
    return ["--city", SLUG, "--since", "2012-01-01", "--until", "2012-12-31", "--cache", str(s["cache"]), *more]


@pytest.mark.parametrize("command", ["dry-run", "apply"])
def test_script_help_names_allow_withheld(capsys, command):
    with pytest.raises(SystemExit) as exit_:
        _script_main()([command, "--help"])
    assert exit_.value.code == 0
    assert "--allow-withheld" in capsys.readouterr().out


def test_script_prints_the_guards_lines_after_every_other(clean, tmp_path, capsys):
    s = _guarded(tmp_path)
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        _guard_meeting(cur, city, s["cache"], "605", date(2012, 5, 1), 12, shifted={5})
        # The PDF prints 1 to 10 less 4; the player holds 1 to 8.
        meeting = _meeting(cur, city, "603", date(2012, 4, 3))
        for n in range(1, 9):
            _player(cur, meeting, f"ITEM {n}.", _title(n))
    (s["cache"] / "603.txt").write_text(_agenda([(str(n), "", _title(n), MAYOR) for n in range(1, 11) if n != 4]))
    assert _script_main()(["dry-run", *_args_2012(s), "--lists", str(tmp_path / "lists")]) == 0
    lines = capsys.readouterr().out.splitlines()
    at = lines.index(f"lists written to {tmp_path / 'lists'}: 4 files")
    assert lines[at - 1] == "agenda-file flags: same_as_minutes=0 reads_as_minutes=0 little_text=0 date_differs=0"
    assert lines[at + 1:] == [
        "number-only guard: version_mismatch meetings=1 number-only rows withheld=3 of 92 rows with a marker (3.26%) "
        "meetings with one shifted row=1",
        "guard year 2012: version_mismatch meetings=1 number-only rows withheld=3 of 92 rows with a marker (3.26%) "
        "meetings with one shifted row=1",
        "version_mismatch 2012-03-06 clip 600 planned: shifted rows=2 number-only rows withheld=3: "
        "item 2 reads as item 3 (+1), item 3 reads as item 4 (+1)",
        "one shifted row 2012-05-01 clip 605 planned: item 5 reads as item 6 (+1); nothing withheld",
        "parity 2012-04-03 clip 603: stored numbers=8 PDF numbers=9 stored numbers the PDF lacks at or below its "
        "highest=1 (4) PDF numbers no stored row carries=2 (9, 10)",
    ]
    # The lines printed before the guard's are the ones a window with no guard prints: none of them is the guard's.
    assert not [line for line in lines[:at + 1]
                if line.startswith(("number-only guard", "guard year", "version_mismatch", "one shifted", "parity", "HOLD"))]


def test_script_dry_run_of_a_held_window_exits_4_after_the_hold_line(clean, tmp_path, capsys):
    s = _guarded(tmp_path, others=40)
    before = _checksum()
    hold = "HOLD: the guard withholds 5.77% of 2012's rows with a marker, above 5%"
    assert _script_main()(["dry-run", *_args_2012(s)]) == 4
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == hold and "nothing written" in lines
    assert not [line for line in lines if line.startswith("STOP")]
    # Told of the ruling, the dry run still holds and says what an apply would do.
    assert _script_main()(["dry-run", *_args_2012(s), "--allow-withheld"]) == 4
    lines = capsys.readouterr().out.splitlines()
    assert lines[-2:] == [hold, "--allow-withheld: an apply writes this window though the guard holds 2012"]
    assert _checksum() == before
    # A window the guard does not hold has nothing to rule on: neither sub-command prints the line.
    _delete_cities()
    s = _guarded(tmp_path)
    assert _script_main()(["dry-run", *_args_2012(s), "--allow-withheld"]) == 0
    assert _script_main()(["apply", *_args_2012(s), "--allow-withheld", "--applied", str(tmp_path / "a.jsonl")]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert not [line for line in printed if line.startswith(("--allow-withheld", "HOLD"))]


def test_script_apply_of_a_held_window_writes_only_with_allow_withheld_and_yes(clean, tmp_path, capsys):
    s = _guarded(tmp_path, others=40)
    path = tmp_path / "applied.jsonl"
    before = _checksum()
    hold = "HOLD: the guard withholds 5.77% of 2012's rows with a marker, above 5%"
    # Without the ruling: nothing written, with or without --yes.
    for yes in ([], ["--yes"]):
        assert _script_main()(["apply", *_args_2012(s), "--applied", str(path), *yes]) == 4
        lines = capsys.readouterr().out.splitlines()
        assert lines[-1] == hold and "nothing written" in lines and "nothing written; --yes writes" not in lines
        # The window is under the stop line: the hold alone refuses it, and no STOP line is printed.
        assert not [line for line in lines if line.startswith("STOP")]
        assert _checksum() == before and not path.exists()
    # With it and without --yes: nothing written, and the line that says the ruling would be used.
    assert _script_main()(["apply", *_args_2012(s), "--applied", str(path), "--allow-withheld"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "nothing written; --yes writes" in lines
    assert lines[-2:] == [hold, "--allow-withheld: an apply writes this window though the guard holds 2012"]
    assert _checksum() == before and not path.exists()
    # With both: written, the withheld rows left as stored.
    assert _script_main()(["apply", *_args_2012(s), "--applied", str(path), "--allow-withheld", "--yes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "ALLOWED: the guard withholds more than 5% of the rows with a marker of 2012" in lines
    assert "meetings applied=2 faulted=0 rows updated=47 items inserted=0 rows left alone by the guard=0" in lines
    rows = _city_rows()
    assert rows[s["g"][7]]["title"] == "ITEM 7." and rows[s["g"][7]]["description"] is None


def test_script_passes_allow_withheld_on_only_when_given(guarded, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    calls: list[tuple] = []
    real = agenda_text.plan_window

    def recording(*args, **kwargs):
        calls.append((len(args), kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(agenda_text, "plan_window", recording)
    path = tmp_path / "applied.jsonl"
    assert _script_main()(["dry-run", *_args_2012(guarded)]) == 0
    assert _script_main()(["apply", *_args_2012(guarded), "--applied", str(path)]) == 0
    assert _script_main()(["dry-run", *_args_2012(guarded), "--allow-withheld"]) == 0
    assert _script_main()(["apply", *_args_2012(guarded), "--applied", str(path), "--allow-withheld"]) == 0
    assert calls == [(4, {}), (4, {}), (4, {"allow_withheld": True}), (4, {"allow_withheld": True})]
    capsys.readouterr()


def test_the_saved_plan_of_a_window_before_2024_holds_the_guards_keys_and_its_first_line_keeps_its_six(
        guarded, tmp_path, capsys):
    out = tmp_path / "plan.jsonl"
    assert _script_main()(["dry-run", *_args_2012(guarded), "--out", str(out)]) == 0
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    assert list(saved[0]) == ["kind", "slug", "since", "until", "stop", "totals"]
    assert saved[0]["totals"]["guard"]["version_mismatch_meetings"] == ["600"]
    g = next(line for line in saved[1:] if line["clip"] == "600")
    assert list(g) == ["kind", *_ENTRY_KEYS, *_M2_ENTRY_KEYS, *_M3_ENTRY_KEYS]
    assert g["withheld"] == [guarded["g"][n] for n in (7, 8, 9)]
    capsys.readouterr()


# --- the record, undo and check (plan `birmingham-item-text-2008-2023`, M4) ----------
#
# `apply --record FILE` writes a `pending` line before each meeting's transaction and a
# `committed` line after it; `undo --record FILE` puts back every row that still holds what the
# apply wrote; `check` prints per year what holds agenda text and what was left. The window is
# 2012: P (clip 610, March 6) holds six rows, among them values that are empty, NULL, and that
# hold a tab, a line break and signs outside ASCII; Q (clip 611, March 13) twenty; R (clip 612,
# April 3) ten. The apply goes newest first: R, Q, P.

ODD_SPONSOR = "Señor Ñandú\tand\nanother – “hand”"
ODD_TOPIC = "streets – “old”\n\ttopic"


def _year_2012(tmp_path) -> dict:
    cache, minutes = tmp_path / "cache", tmp_path / "minutes"
    cache.mkdir(exist_ok=True)
    minutes.mkdir(exist_ok=True)
    s: dict = {"cache": cache, "minutes": minutes, "applied": tmp_path / "applied-2012.jsonl",
               "record": tmp_path / "record-2012.jsonl"}
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        p = _meeting(cur, city, "610", date(2012, 3, 6))
        s["p"] = {
            "meeting": p,
            # An empty description, and three values with a tab, a line break and signs outside ASCII.
            1: _player(cur, p, "ITEM 1.", _title(1), description="", sponsor=ODD_SPONSOR, dollars="1234567.89",
                       topic=ODD_TOPIC),
            # Stored as not on the consent agenda; the PDF says it is. Every other value NULL.
            2: _player(cur, p, "CONSENT ITEM 2.", _title(2), consent=False),
            # A bare marker with tabs in it: matched by its number alone.
            3: _row(cur, p, "(ph)\t\tITEM 3."),
            # The PDF item gives no sponsor and no dollar figure: both stored values become NULL.
            4: _player(cur, p, "ITEM 4.", SHORT, sponsor="the Clerk", dollars=999),
            # A clerk's note: unmatched, and never written.
            5: _player(cur, p, "ITEM 5.", NOTE),
            6: _player(cur, p, "ITEM 6.", _title(6)),
        }
        (cache / "610.txt").write_text(_agenda([
            ("1", "", _title(1), MAYOR), ("2", "CONSENT ", _title(2), MAYOR), ("3", "", _title(3), MAYOR),
            ("4", "", SHORT, ""), ("5", "", _title(5), MAYOR), ("6", "", _title(6), MAYOR)]))
        s["q"] = _guard_meeting(cur, city, cache, "611", date(2012, 3, 13), 20)
        s["r"] = _guard_meeting(cur, city, cache, "612", date(2012, 4, 3), 10, bare={2})
    s["changed"] = sorted([s["p"][n] for n in (1, 2, 3, 4, 6)] + [s["q"][n] for n in range(1, 21)]
                          + [s["r"][n] for n in range(1, 11)])
    return s


@pytest.fixture
def year_2012(clean, tmp_path):
    return _year_2012(tmp_path)


def _recorded(s: dict, plan: dict | None = None, said: list | None = None) -> dict:
    from docket.services.agenda_text import apply_window

    return apply_window(plan if plan is not None else _plan_2012(s), s["applied"],
                        report=(said if said is not None else []).append, record_path=s["record"])


def _undo(s: dict, said: list | None = None, **more) -> dict:
    from docket.services.agenda_text import undo_record

    return undo_record(s["record"], report=(said if said is not None else []).append, **more)


def _check_2012(s: dict, **more) -> dict:
    from docket.services.agenda_text import check_window

    return check_window(SLUG, SINCE_2012, UNTIL_2012, s["cache"], **more)


def _kinds(path) -> list[tuple]:
    return [(line["kind"], line["clip"]) for line in _lines(path)]


def _dollars_text(ids) -> dict:
    with db_cursor() as cur:
        cur.execute("SELECT id, dollars_amount::text AS d FROM agenda_items WHERE id = ANY(%s)", (list(ids),))
        return {row["id"]: row["d"] for row in cur.fetchall()}


class _Killed(BaseException):
    """The process dying at one moment: nothing in the service catches it."""


def test_apply_with_a_record_writes_a_pending_line_before_each_meeting_and_a_committed_line_after_it(year_2012):
    s = year_2012
    plan = _plan_2012(s)
    assert plan["totals"]["rows_to_change"] == 35 and plan["stop"] is False
    said: list[str] = []
    result = _recorded(s, plan, said)
    assert (result["refused"], result["updated"], result["inserted"], result["guard_refused"]) == (None, 35, 0, 0)

    lines = _lines(s["record"])
    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612"), ("pending", "611"), ("committed", "611"),
                                   ("pending", "610"), ("committed", "610")]
    # One run id for the whole run, on every line.
    assert {line["run"] for line in lines} == {result["run"]} and result["run"]
    pending, committed = lines[4], lines[5]
    assert list(pending) == ["kind", "run", "slug", "meeting_id", "clip", "date", "time", "rows", "inserts"]
    assert list(committed) == ["kind", "run", "slug", "meeting_id", "clip", "date", "time", "updated", "left_alone",
                               "inserted"]
    assert (pending["slug"], pending["meeting_id"], pending["date"]) == (SLUG, s["p"]["meeting"], "2012-03-06")
    assert (committed["slug"], committed["meeting_id"], committed["date"]) == (SLUG, s["p"]["meeting"], "2012-03-06")
    # For each row the plan changes: the six columns before and after, and nothing else.
    planned = {c["id"]: c for c in _by_clip(plan)["610"]["changes"]}
    assert [row["id"] for row in pending["rows"]] == [c["id"] for c in _by_clip(plan)["610"]["changes"]]
    for row in pending["rows"]:
        assert list(row) == ["id", "before", "after"]
        assert list(row["before"]) == list(_WRITTEN) and list(row["after"]) == list(_WRITTEN)
        for column in ("title", "description", "is_consent", "sponsor", "topic"):
            assert row["before"][column] == planned[row["id"]]["old"][column]
            assert row["after"][column] == planned[row["id"]]["new"][column]
    assert pending["inserts"] == []
    assert committed["updated"] == sorted(s["p"][n] for n in (1, 2, 3, 4, 6))
    assert committed["left_alone"] == [] and committed["inserted"] == []
    # The clerk's note is in no line: the apply never planned it.
    assert s["p"][5] not in {row["id"] for line in lines if line["kind"] == "pending" for row in line["rows"]}

    # The apply says which record and which run, and every line it said before the record existed.
    assert said[1] == f"record={s['record']} run={result['run']}"
    assert said[2:5] == ["2012-04-03 clip 612 updated=10 inserted=0 left alone by the guard=0",
                         "2012-03-13 clip 611 updated=20 inserted=0 left alone by the guard=0",
                         "2012-03-06 clip 610 updated=5 inserted=0 left alone by the guard=0"]
    assert said[5] == "meetings applied=3 faulted=0 rows updated=35 items inserted=0 rows left alone by the guard=0"
    assert len(said) == 7

    # A second run has its own id.
    for row_id in s["changed"][:1]:
        _set([row_id], description=None, title="ITEM 1.\nput back by hand")
    again = _recorded(s)
    assert again["run"] != result["run"]


def test_the_applied_file_keeps_its_format_beside_a_record(year_2012):
    s = year_2012
    result = _recorded(s)
    lines = _lines(s["applied"])
    assert [line["clip"] for line in lines] == ["612", "611", "610"]
    for line in lines:
        assert list(line) == ["slug", "meeting_id", "clip", "date", "updated", "inserted", "refused"]
    assert result["meetings"] == lines
    committed = [line for line in _lines(s["record"]) if line["kind"] == "committed"]
    # Written from the same step: what the record says was updated is what the applied file says.
    assert [(c["meeting_id"], c["updated"], c["left_alone"], c["inserted"]) for c in committed] == [
        (a["meeting_id"], a["updated"], a["refused"], a["inserted"]) for a in lines]


def test_each_record_line_is_on_disk_and_synced_before_the_next_step(year_2012, monkeypatch):
    import os

    from docket.services import agenda_text

    s = year_2012
    seen: list[tuple] = []
    synced: list[int] = []
    real_fsync, real_apply, real_append = os.fsync, agenda_text._apply_meeting, agenda_text._append

    def fsync(fd):
        # What another reader sees of the record at the moment of each sync: the line is flushed before it.
        synced.append(len(s["record"].read_bytes().splitlines()))
        return real_fsync(fd)

    def apply_meeting(meeting, *args, **kwargs):
        # When the transaction starts, the meeting's pending line is whole on disk and has been synced.
        seen.append(("transaction", meeting["clip"], _kinds(s["record"])[-1], len(synced)))
        return real_apply(meeting, *args, **kwargs)

    def append(path, line):
        # When the applied line is written, the committed line is whole on disk and has been synced.
        seen.append(("applied", line["clip"], _kinds(s["record"])[-1], len(synced)))
        return real_append(path, line)

    monkeypatch.setattr(agenda_text.os, "fsync", fsync)
    monkeypatch.setattr(agenda_text, "_apply_meeting", apply_meeting)
    monkeypatch.setattr(agenda_text, "_append", append)
    _recorded(s)
    at_start = seen[0][3]
    assert [(what, clip, last) for what, clip, last, _ in seen] == [
        ("transaction", "612", ("pending", "612")), ("applied", "612", ("committed", "612")),
        ("transaction", "611", ("pending", "611")), ("applied", "611", ("committed", "611")),
        ("transaction", "610", ("pending", "610")), ("applied", "610", ("committed", "610"))]
    # One sync more by each step: every line is synced on its own, before what follows it. Before the
    # first line the file and its directory were synced, so a record made by this run survives a crash.
    assert [count - at_start for _, _, _, count in seen] == [0, 1, 2, 3, 4, 5] and at_start == 3
    # At each sync the line being synced had already been written through to the file.
    assert synced == [0, 0, 1, 2, 3, 4, 5, 6]


def test_the_record_keeps_empty_null_tab_line_break_and_non_ascii_values_and_the_number_exactly(year_2012):
    s = year_2012
    p = s["p"]
    before = _city_rows()
    before_dollars = _dollars_text(s["changed"])
    assert before[p[1]]["description"] == "" and before[p[1]]["sponsor"] == ODD_SPONSOR
    assert before[p[1]]["topic"] == ODD_TOPIC and before_dollars[p[1]] == "1234567.89"
    assert before[p[2]]["description"] is None and before[p[2]]["sponsor"] is None and before_dollars[p[2]] is None
    assert before[p[3]]["title"] == "(ph)\t\tITEM 3."
    plan = _plan_2012(s)
    # A planned figure of three decimal places: the column keeps two, and the record holds what the row will.
    next(c for c in _by_clip(plan)["610"]["changes"] if c["id"] == p[6])["new"]["dollars_amount"] = 10.005
    _recorded(s, plan)
    after = _city_rows()
    after_dollars = _dollars_text(s["changed"])

    # The file is ASCII: every sign outside it is written escaped, so no encoding can alter it.
    raw = s["record"].read_bytes()
    assert raw.isascii() and raw.endswith(b"\n")
    rows = {row["id"]: row for line in _lines(s["record"]) if line["kind"] == "pending" for row in line["rows"]}
    assert sorted(rows) == s["changed"]
    for row_id, row in rows.items():
        for column in ("title", "description", "is_consent", "sponsor", "topic"):
            assert row["before"][column] == before[row_id][column], (row_id, column)
            assert row["after"][column] == after[row_id][column], (row_id, column)
        # The number is kept as text, as the column gives it.
        assert row["before"]["dollars_amount"] == before_dollars[row_id]
        assert row["after"]["dollars_amount"] == after_dollars[row_id]
    assert rows[p[1]]["before"] == {"title": before[p[1]]["title"], "description": "", "is_consent": False,
                                    "sponsor": ODD_SPONSOR, "dollars_amount": "1234567.89", "topic": ODD_TOPIC}
    assert rows[p[2]]["before"]["description"] is None and rows[p[2]]["before"]["dollars_amount"] is None
    assert rows[p[3]]["after"]["title"] == f"(ph)\t\tITEM 3.\n{_title(3)}"
    assert rows[p[4]]["before"]["dollars_amount"] == "999.00" and rows[p[4]]["after"]["dollars_amount"] is None
    assert rows[p[4]]["after"]["sponsor"] is None and "–" in rows[p[4]]["after"]["title"]
    assert rows[p[6]]["after"]["dollars_amount"] == "10.01" and after_dollars[p[6]] == "10.01"

    # And the undo puts every value back as it was, the number in the same digits.
    undone = _undo(s, write=True)
    assert undone["restored"] == 35 and undone["changed"] == 0
    assert _city_rows() == before
    assert _dollars_text(s["changed"]) == before_dollars


def test_the_figure_of_a_record_is_compared_as_a_number_and_an_empty_text_is_not_a_missing_one():
    from decimal import Decimal

    from docket.services.agenda_text import _same_six

    held = {"title": "t", "description": "", "is_consent": False, "sponsor": None, "dollars_amount": Decimal("10.00"),
            "topic": "x"}
    recorded = {**held, "dollars_amount": "10.00"}
    assert _same_six(held, recorded)
    assert _same_six(held, {**recorded, "dollars_amount": "10"}) and _same_six(held, {**recorded, "dollars_amount": "10.0"})
    assert not _same_six(held, {**recorded, "dollars_amount": "10.01"})
    assert not _same_six(held, {**recorded, "dollars_amount": None})
    assert not _same_six({**held, "dollars_amount": None}, recorded)
    assert not _same_six(held, {**recorded, "description": None})
    assert not _same_six({**held, "description": None}, recorded)
    assert not _same_six(held, {**recorded, "sponsor": ""})
    for column, other in (("title", "T"), ("description", " "), ("is_consent", True), ("sponsor", "s"), ("topic", "y")):
        assert not _same_six(held, {**recorded, column: other}), column


def test_an_undo_statement_that_does_not_reach_every_row_rolls_the_meeting_back(year_2012, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    _recorded(s)
    applied = _city_rows()
    real = agenda_text.psycopg2.extras.execute_values

    def one_short(cur, sql, values, **more):
        returned = real(cur, sql, values, **more)
        return returned[1:] if len(values) == 20 else returned

    monkeypatch.setattr(agenda_text.psycopg2.extras, "execute_values", one_short)
    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert [f["clip"] for f in undone["faulted"]] == ["611"] and undone["restored"] == 15
    assert (f"2012-03-13 clip 611 meeting {s['q']['meeting']} FAULT, rolled back: the undo of meeting "
            f"{s['q']['meeting']} reached 19 of 20 rows") in said
    rows = _city_rows()
    assert all(rows[s["q"][n]] == applied[s["q"][n]] for n in range(1, 21))


def test_the_drill_apply_apply_again_undo_and_undo_again(year_2012):
    s = year_2012
    before = _city_rows()

    first = _recorded(s)
    assert (first["updated"], first["guard_refused"], len(first["faulted"])) == (35, 0, 0)
    applied = _city_rows()
    assert applied != before

    # Apply again, as the script does, from a plan read anew: 0 rows, and no line more in the record.
    again = _recorded(s)
    assert (again["updated"], again["inserted"], again["meetings"]) == (0, 0, [])
    assert _city_rows() == applied and len(_lines(s["record"])) == 6

    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert (undone["restored"], undone["already_before"], undone["changed"], undone["missing"]) == (35, 0, 0, 0)
    assert undone["faulted"] == [] and undone["left"] == []
    # All six columns of every row equal the snapshot taken before, and so does every other column.
    after = _city_rows()
    assert after == before
    for row_id in s["changed"]:
        assert {c: after[row_id][c] for c in _WRITTEN} == {c: before[row_id][c] for c in _WRITTEN}
    assert said[0] == f"undo record={s['record']} lines=6 pending=3 committed=3 unreadable=0"
    assert said[1:4] == [
        f"2012-03-06 clip 610 meeting {s['p']['meeting']}: restored=5 already as before=0 changed since and left=0 "
        "missing=0 never written by the apply=0 inserted and not undone=0",
        f"2012-03-13 clip 611 meeting {s['q']['meeting']}: restored=20 already as before=0 changed since and left=0 "
        "missing=0 never written by the apply=0 inserted and not undone=0",
        f"2012-04-03 clip 612 meeting {s['r']['meeting']}: restored=10 already as before=0 changed since and left=0 "
        "missing=0 never written by the apply=0 inserted and not undone=0"]
    assert said[4] == ("meetings=3 rows restored=35 already as before=0 changed since and left=0 missing=0 "
                       "never written by the apply=0 inserted and not undone=0 faulted=0")
    assert said[5] == f"database size before={undone['bytes_before']} after={undone['bytes_after']} bytes"
    assert len(said) == 6

    # Undo again: 0 rows.
    twice = _undo(s, write=True)
    assert (twice["restored"], twice["already_before"], twice["changed"], twice["missing"]) == (0, 35, 0, 0)
    assert _city_rows() == before
    # The record is the apply's: an undo adds no line to it.
    assert len(_lines(s["record"])) == 6


def test_the_search_column_after_an_undo_is_what_it_was_before_the_apply(year_2012):
    s = year_2012
    before = {row_id: row["search_vector"] for row_id, row in _city_rows().items()}
    _recorded(s)
    applied = {row_id: row["search_vector"] for row_id, row in _city_rows().items()}
    assert all(applied[row_id] != before[row_id] for row_id in s["changed"])
    _undo(s, write=True)
    assert {row_id: row["search_vector"] for row_id, row in _city_rows().items()} == before


def test_undo_is_a_dry_run_unless_told_to_write_and_reads_in_a_read_only_transaction(year_2012, statements):
    s = year_2012
    _recorded(s)
    applied = _checksum()
    del statements[:]
    said: list[str] = []
    result = _undo(s, said)
    assert _checksum() == applied
    assert (result["write"], result["restored"], result["already_before"]) == (False, 35, 0)
    assert said[1].startswith(f"2012-03-06 clip 610 meeting {s['p']['meeting']}: would restore=5 already as before=0 ")
    assert said[4].startswith("meetings=3 rows to restore=35 already as before=0 ")
    assert said[-1] == "nothing written; --yes writes" and len(said) == 6
    # One connection a meeting, each declared read-only before anything else, and only SELECTs after.
    assert len(statements) == 3
    for made in statements:
        assert made[0] == "SET TRANSACTION READ ONLY"
        assert all(statement.startswith("SELECT") for statement in made[1:]) and len(made) > 1
        assert not any("FOR UPDATE" in statement for statement in made)


def test_undo_writes_one_transaction_a_meeting(year_2012, statements):
    s = year_2012
    _recorded(s)
    del statements[:]
    _undo(s, write=True)
    writing = [made for made in statements if any(statement.startswith("UPDATE") for statement in made)]
    assert len(writing) == 3
    for made in writing:
        # The rows are locked as they are read, so what was compared is what is written over.
        assert "FOR UPDATE" in made[0] and made[0].startswith("SELECT")
        assert sum(1 for statement in made if statement.startswith("UPDATE")) == 1


def test_an_apply_interrupted_after_the_commit_and_before_the_committed_line_is_undone_from_its_pending_line(
        year_2012, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    before = _city_rows()
    real = agenda_text._record_line

    def dying(path, line):
        if line["kind"] == "committed" and line["clip"] == "611":
            raise _Killed()
        return real(path, line)

    monkeypatch.setattr(agenda_text, "_record_line", dying)
    with pytest.raises(_Killed):
        _recorded(s)
    monkeypatch.setattr(agenda_text, "_record_line", real)

    # R is whole; Q was committed and has only its pending line; P was never reached.
    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612"), ("pending", "611")]
    assert [line["clip"] for line in _lines(s["applied"])] == ["612"]
    rows = _city_rows()
    assert all(rows[s["q"][n]]["description"] == _title(n) + MAYOR for n in range(1, 21))
    assert rows[s["p"][1]] == before[s["p"][1]]

    # The dry run says so, and writes nothing.
    said: list[str] = []
    dry = _undo(s, said)
    assert dry["restored"] == 30 and _city_rows() == rows
    pending = _lines(s["record"])[2]
    assert (f"2012-03-13 clip 611 meeting {s['q']['meeting']}: run {pending['run']} has a pending line and no "
            "committed line; resolved by reading its rows") in said

    # Equal to "after" means the commit happened: the meeting is put back.
    undone = _undo(s, write=True)
    assert (undone["restored"], undone["already_before"], undone["changed"]) == (30, 0, 0)
    assert [m["pending_only"] for m in undone["meetings"]] == [[pending["run"]], []]
    assert _city_rows() == before


def test_an_apply_interrupted_before_the_commit_leaves_a_pending_line_and_undo_changes_nothing(
        year_2012, monkeypatch):
    from contextlib import contextmanager

    from docket.services import agenda_text

    s = year_2012
    before = _city_rows()
    real_db, real_apply = agenda_text.db, agenda_text._apply_meeting

    @contextmanager
    def dying():
        with real_db() as conn:
            yield conn
            raise _Killed()  # the statement has run; the commit has not

    def apply_meeting(meeting, *args, **kwargs):
        if meeting["clip"] == "611":
            monkeypatch.setattr(agenda_text, "db", dying)
        return real_apply(meeting, *args, **kwargs)

    monkeypatch.setattr(agenda_text, "_apply_meeting", apply_meeting)
    with pytest.raises(_Killed):
        _recorded(s)
    monkeypatch.setattr(agenda_text, "db", real_db)
    monkeypatch.setattr(agenda_text, "_apply_meeting", real_apply)

    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612"), ("pending", "611")]
    rows = _city_rows()
    # Q's rows are as they were: equal to "before".
    assert all(rows[s["q"][n]] == before[s["q"][n]] for n in range(1, 21))

    undone = _undo(s, write=True, meeting_id=s["q"]["meeting"])
    assert (undone["restored"], undone["already_before"], undone["changed"], undone["missing"]) == (0, 20, 0, 0)
    assert _city_rows() == rows

    # The run made again writes Q and P; the record then holds two pending lines for Q and one committed.
    again = _recorded(s)
    assert again["updated"] == 25
    assert _kinds(s["record"])[3:] == [("pending", "611"), ("committed", "611"), ("pending", "610"),
                                       ("committed", "610")]
    whole = _undo(s, write=True)
    assert (whole["restored"], whole["changed"]) == (35, 0)
    assert _city_rows() == before


def test_a_meeting_that_faulted_and_rolled_back_leaves_a_pending_line_and_nothing_to_undo(year_2012):
    s = year_2012
    before = _city_rows()
    plan = _plan_2012(s)
    # A title may not be empty of a value: Q's statement fails and the meeting is rolled back.
    _by_clip(plan)["611"]["changes"][3]["new"]["title"] = None
    said: list[str] = []
    result = _recorded(s, plan, said)
    assert (result["updated"], [f["clip"] for f in result["faulted"]]) == (15, ["611"])
    assert any(line.startswith("2012-03-13 clip 611 FAULT, rolled back: ") for line in said)
    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612"), ("pending", "611"), ("pending", "610"),
                                   ("committed", "610")]
    assert [line["clip"] for line in _lines(s["applied"])] == ["612", "610"]
    rows = _city_rows()
    assert all(rows[s["q"][n]] == before[s["q"][n]] for n in range(1, 21))

    one = _undo(s, write=True, meeting_id=s["q"]["meeting"])
    assert (one["restored"], one["already_before"], one["changed"]) == (0, 20, 0)
    assert _city_rows() == rows
    undone = _undo(s, write=True)
    assert (undone["restored"], undone["already_before"], undone["changed"]) == (15, 20, 0)
    assert _city_rows() == before


@pytest.mark.parametrize("column, value", [
    ("title", "ITEM 6.\nRetitled by an admin after the apply"), ("description", None), ("is_consent", True),
    ("sponsor", "another hand"), ("dollars_amount", "125000.01"), ("topic", "a topic set by hand")])
def test_undo_leaves_and_lists_a_row_another_hand_changed_after_the_apply(year_2012, column, value):
    s = year_2012
    before = _city_rows()
    _recorded(s)
    row_id = s["p"][6]
    applied = _city_rows()[row_id]
    assert applied[column] != value
    _set([row_id], **{column: value})
    changed = _city_rows()[row_id]

    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert (undone["restored"], undone["changed"], undone["missing"]) == (34, 1, 0)
    assert undone["left"] == [{"id": row_id, "meeting_id": s["p"]["meeting"], "clip": "610", "why": "changed"}]
    assert f"left: item {row_id} of clip 610 changed since the apply" in said
    after = _city_rows()
    # The row is as the other hand left it, every column of it; every other row is back.
    assert after[row_id] == changed
    assert {i: r for i, r in after.items() if i != row_id} == {i: r for i, r in before.items() if i != row_id}


def test_undo_lists_a_row_that_is_gone(year_2012):
    s = year_2012
    _recorded(s)
    with db_cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = %s", (s["p"][6],))
    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert (undone["restored"], undone["changed"], undone["missing"]) == (34, 0, 1)
    assert f"left: item {s['p'][6]} of clip 610 is missing" in said


def test_undo_never_touches_a_row_the_applys_guard_left_alone(year_2012):
    s = year_2012
    p = s["p"]
    plan = _plan_2012(s)
    planned = next(c for c in _by_clip(plan)["610"]["changes"] if c["id"] == p[6])
    # Another hand retitles the row between the plan and the write: the apply's guard leaves it.
    _set([p[6]], title="ITEM 6.\nRetitled by an admin since the plan was read")
    before = _city_rows()
    result = _recorded(s, plan)
    assert (result["updated"], result["guard_refused"]) == (34, 1)
    committed = next(line for line in _lines(s["record"]) if line["kind"] == "committed" and line["clip"] == "610")
    assert committed["left_alone"] == [p[6]] and p[6] not in committed["updated"]
    # check reads only the rows the committed lines list as updated: the row the guard left is not one.
    found = _check_2012(s, record_path=s["record"])["record"]
    assert (found["whole"], found["by_year"][2012]["committed_rows"]) == (True, 34)

    # Even when the row then comes to hold exactly what the apply would have written, it was not the
    # apply that wrote it: it is not in the committed line's updated ids and is never undone.
    _set([p[6]], **planned["new"])
    held = _city_rows()[p[6]]
    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert (undone["restored"], undone["never_written"], undone["changed"]) == (34, 1, 0)
    after = _city_rows()
    assert after[p[6]] == held
    assert {i: r for i, r in after.items() if i != p[6]} == {i: r for i, r in before.items() if i != p[6]}
    assert any(line.startswith("2012-03-06 clip 610 ") and "never written by the apply=1" in line for line in said)


def test_with_a_record_the_guard_reads_all_six_columns_and_without_one_it_reads_what_it_did(year_2012, tmp_path):
    """The record's "before" must be what the row held when it was written over: with a record a row
    whose sponsor, figure, topic or consent mark changed since the plan was read is left alone."""
    s = year_2012
    p = s["p"]
    plan = _plan_2012(s)
    _set([p[1]], sponsor="set by enrichment since the plan was read")
    _set([p[2]], is_consent=True)
    _set([p[4]], dollars_amount="1000.00")
    _set([p[6]], topic="set since the plan was read")
    held = _city_rows()
    result = _recorded(s, plan)
    assert (result["updated"], result["guard_refused"]) == (31, 4)
    committed = next(line for line in _lines(s["record"]) if line["kind"] == "committed" and line["clip"] == "610")
    assert committed["left_alone"] == sorted(p[n] for n in (1, 2, 4, 6)) and committed["updated"] == [p[3]]
    rows = _city_rows()
    assert all(rows[p[n]] == held[p[n]] for n in (1, 2, 4, 6))
    # The applied file names them as refused, as it names any row the guard leaves.
    assert next(line for line in _lines(s["applied"]) if line["clip"] == "610")["refused"] == committed["left_alone"]

    # Without a record the guard is the one it was: title and description, and the four rows are written.
    again = _apply(plan, tmp_path / "applied-no-record.jsonl")
    assert (again["updated"], again["guard_refused"]) == (4, 31)
    assert _city_rows()[p[1]]["sponsor"] == "the Mayor"


def test_undo_interrupted_part_way_and_run_again_restores_the_rest(year_2012, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    before = _city_rows()
    _recorded(s)
    applied = _city_rows()
    real = agenda_text._restore_rows
    calls: list[int] = []

    def dying(cur, meeting_id, values):
        calls.append(meeting_id)
        if len(calls) == 2:
            # The second meeting's statement has run and its transaction is not yet committed.
            real(cur, meeting_id, values)
            raise _Killed()
        return real(cur, meeting_id, values)

    monkeypatch.setattr(agenda_text, "_restore_rows", dying)
    with pytest.raises(_Killed):
        _undo(s, write=True)
    monkeypatch.setattr(agenda_text, "_restore_rows", real)
    # The undo goes back through the record: P first, then Q, which was cut short and rolled back.
    assert calls == [s["p"]["meeting"], s["q"]["meeting"]]
    rows = _city_rows()
    assert all(rows[s["p"][n]] == before[s["p"][n]] for n in range(1, 7))
    assert all(rows[s["q"][n]] == applied[s["q"][n]] for n in range(1, 21))
    assert all(rows[s["r"][n]] == applied[s["r"][n]] for n in range(1, 11))

    again = _undo(s, write=True)
    assert (again["restored"], again["already_before"], again["changed"]) == (30, 5, 0)
    assert _city_rows() == before


def test_undo_says_when_a_committed_line_has_no_pending_line_and_leaves_its_rows(year_2012):
    s = year_2012
    _recorded(s)
    applied = _city_rows()
    # The pending line of clip 611 is gone from the file: nothing says what its rows held.
    kept = [line for line in s["record"].read_text().splitlines()
            if not ('"kind": "pending"' in line and '"clip": "611"' in line)]
    assert len(kept) == 5
    s["record"].write_text("".join(line + "\n" for line in kept))
    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert said[0] == (f"undo record={s['record']} lines=5 pending=2 committed=3 unreadable=0 "
                       "committed with no pending line=1")
    assert undone["record"]["committed_without_pending"] == 1 and undone["restored"] == 15
    rows = _city_rows()
    assert all(rows[s["q"][n]] == applied[s["q"][n]] for n in range(1, 21))


def test_undo_of_one_meeting_touches_only_that_meeting(year_2012):
    s = year_2012
    before = _city_rows()
    _recorded(s)
    applied = _city_rows()
    said: list[str] = []
    undone = _undo(s, said, write=True, meeting_id=s["q"]["meeting"])
    assert (undone["restored"], [m["meeting_id"] for m in undone["meetings"]]) == (20, [s["q"]["meeting"]])
    rows = _city_rows()
    assert all(rows[s["q"][n]] == before[s["q"][n]] for n in range(1, 21))
    assert {i: r for i, r in rows.items() if i not in set(s["q"].values())} == {
        i: r for i, r in applied.items() if i not in set(s["q"].values())}
    assert len(said) == 4 and said[2].startswith("meetings=1 rows restored=20 ")
    # A meeting the record does not name is refused, and so is a record that does not exist.
    with pytest.raises(ValueError, match="names no meeting 999999999"):
        _undo(s, write=True, meeting_id=999999999)
    from docket.services.agenda_text import undo_record

    with pytest.raises(ValueError, match="no-such-record.jsonl"):
        undo_record(s["record"].parent / "no-such-record.jsonl", report=[].append)
    assert _city_rows() == rows


def test_undo_reads_a_record_that_already_holds_an_earlier_run(year_2012):
    s = year_2012
    p = s["p"]
    before = _city_rows()
    plan = _plan_2012(s)
    stored_title = before[p[6]]["title"]
    _set([p[6]], title="ITEM 6.\nRetitled by an admin since the plan was read")
    first = _recorded(s, plan)
    assert (first["updated"], first["guard_refused"]) == (34, 1)
    # The admin puts the title back; a second run, into the same record, writes that one row.
    _set([p[6]], title=stored_title)
    second = _recorded(s)
    assert (second["updated"], second["run"] != first["run"]) == (1, True)
    assert _kinds(s["record"])[6:] == [("pending", "610"), ("committed", "610")]
    assert [line["clip"] for line in _lines(s["applied"])] == ["612", "611", "610", "610"]

    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert (undone["restored"], undone["never_written"], undone["changed"]) == (35, 0, 0)
    assert said[0] == f"undo record={s['record']} lines=8 pending=4 committed=4 unreadable=0"
    assert _city_rows() == before


def test_undo_takes_the_newest_line_first_when_two_runs_wrote_one_row(year_2012):
    s = year_2012
    p = s["p"]
    before = _city_rows()
    _recorded(s)
    first = _city_rows()[p[6]]
    # A second run writes the same row again, over what the first wrote.
    plan = _plan_2012(s)
    assert plan["totals"]["rows_to_change"] == 0
    old = {column: first[column] for column in _WRITTEN}
    _by_clip(plan)["610"]["changes"].append({
        "id": p[6], "outcome": "matched_text", "processing_status": "completed", "old": old,
        "new": {**old, "title": old["title"] + " (second run)", "topic": "second"}})
    assert _recorded(s, plan)["updated"] == 1
    assert _city_rows()[p[6]]["topic"] == "second"
    # check judges the row by the last line that wrote it: the record is whole.
    found = _check_2012(s, record_path=s["record"])["record"]
    assert (found["whole"], found["by_year"][2012]["committed_rows"], found["by_year"][2012]["hold_after"]) == (
        True, 35, 35)

    undone = _undo(s, write=True)
    # The row is one row restored, through both lines, to what it held before the first.
    assert (undone["restored"], undone["changed"], undone["already_before"]) == (35, 0, 0)
    assert _city_rows() == before


def test_an_undo_then_a_second_apply_into_the_same_record_is_undone_once(year_2012):
    s = year_2012
    before = _city_rows()
    _recorded(s)
    applied = _city_rows()
    assert _undo(s, write=True)["restored"] == 35
    assert _recorded(s)["updated"] == 35
    assert _city_rows() == applied and len(_lines(s["record"])) == 12

    dry = _undo(s)
    # The dry run counts each row once, as the write does.
    assert (dry["restored"], dry["already_before"], dry["changed"]) == (35, 0, 0)
    undone = _undo(s, write=True)
    assert (undone["restored"], undone["already_before"], undone["changed"]) == (35, 0, 0)
    assert _city_rows() == before


def test_undo_does_not_delete_a_row_the_apply_inserted_and_lists_it(written_by_ai, tmp_path):
    s = written_by_ai
    s["applied"], s["record"] = tmp_path / "applied.jsonl", tmp_path / "record.jsonl"
    before = _city_rows()
    from docket.services.agenda_text import apply_window, undo_record

    result = apply_window(_plan(s), s["applied"], report=[].append, record_path=s["record"])
    assert (result["updated"], result["inserted"]) == (28, 1)
    lines = _lines(s["record"])
    pending = next(line for line in lines if line["kind"] == "pending" and line["clip"] == "1993")
    committed = next(line for line in lines if line["kind"] == "committed" and line["clip"] == "1993")
    assert pending["inserts"] == ["agenda-1993-52"] and len(committed["inserted"]) == 1
    inserted = committed["inserted"][0]

    said: list[str] = []
    undone = undo_record(s["record"], write=True, report=said.append)
    assert (undone["restored"], undone["inserted_not_undone"], undone["changed"]) == (28, 1, 0)
    assert f"not undone: item {inserted} of clip 1993 was inserted by the apply" in said
    assert any(line.startswith("2026-06-02 clip 1993 ") and line.endswith("inserted and not undone=1")
               for line in said)
    after = _city_rows()
    # The inserted row stands as inserted; every row that was there is back.
    assert set(after) == set(before) | {inserted}
    assert {i: r for i, r in after.items() if i != inserted} == before
    assert after[inserted]["description"] == _title(52) + MAYOR


def test_undo_does_not_delete_the_items_given_to_a_meeting_that_had_none(empty, tmp_path):
    s = empty
    applied, record = tmp_path / "applied.jsonl", tmp_path / "record.jsonl"
    before = _city_rows()
    from docket.services.agenda_text import apply_window, undo_record

    result = apply_window(_plan_empty(s, insert_empty=True), applied, report=[].append, record_path=record)
    assert (result["inserted"], result["updated"]) == (3, 2)
    pending = next(line for line in _lines(record) if line["kind"] == "pending" and line["clip"] == "1710")
    assert pending["rows"] == [] and pending["inserts"] == ["agenda-1710-1", "agenda-1710-2", "agenda-1710-3"]
    said: list[str] = []
    undone = undo_record(record, write=True, report=said.append)
    assert (undone["restored"], undone["inserted_not_undone"]) == (2, 3)
    assert len(_meeting_rows(s["none"])) == 3
    assert sum(1 for line in said if line.startswith("not undone: item ")) == 3
    after = _city_rows()
    assert {i: r for i, r in after.items() if i in before} == before


def test_undo_lists_the_items_an_interrupted_apply_may_have_inserted(empty, tmp_path, monkeypatch):
    from docket.services import agenda_text

    s = empty
    applied, record = tmp_path / "applied.jsonl", tmp_path / "record.jsonl"
    real = agenda_text._record_line

    def dying(path, line):
        if line["kind"] == "committed" and line["clip"] == "1710":
            raise _Killed()
        return real(path, line)

    monkeypatch.setattr(agenda_text, "_record_line", dying)
    with pytest.raises(_Killed):
        agenda_text.apply_window(_plan_empty(s, insert_empty=True), applied, report=[].append, record_path=record)
    monkeypatch.setattr(agenda_text, "_record_line", real)
    assert len(_meeting_rows(s["none"])) == 3
    said: list[str] = []
    undone = agenda_text.undo_record(record, write=True, report=said.append)
    assert undone["inserted_not_undone"] == 3 and len(_meeting_rows(s["none"])) == 3
    run = _lines(record)[-1]["run"]
    assert sum(1 for line in said if line.startswith("not undone: item ")
               and line.endswith(f"of clip 1710 may have been inserted by an interrupted apply (run {run})")) == 3


def test_a_failing_append_to_the_applied_file_no_longer_loses_the_meeting(year_2012, tmp_path):
    """`D246` part (a): the text is written, the applied file cannot be, and the record names the meeting."""
    s = year_2012
    before = _city_rows()
    s["applied"] = tmp_path / "no-such-directory" / "applied.jsonl"
    said: list[str] = []
    result = _recorded(s, said=said)
    # R was written and is in the record, whole; the run stops there, with the other two unwritten.
    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612")]
    assert (result["updated"], result["meetings"], result["meetings_left"]) == (10, [], ["611", "610"])
    assert result["stopped_for_file"] == "applied"
    stopped = next(line for line in said if line.startswith("STOPPED: "))
    assert stopped.startswith(f"STOPPED: the --applied file {s['applied']} could not be written (")
    assert stopped.endswith("); 2012-04-03 clip 612 is written and the record names it; meetings left=2: "
                            "clip 611, clip 610")
    assert "2012-04-03 clip 612 updated=10 inserted=0 left alone by the guard=0" in said
    assert "meetings applied=1 faulted=0 rows updated=10 items inserted=0 rows left alone by the guard=0" in said
    rows = _city_rows()
    assert all(rows[s["r"][n]]["description"] is not None for n in range(1, 11))
    # The committed line holds everything the applied line would have held.
    committed = _lines(s["record"])[1]
    assert (committed["slug"], committed["clip"], committed["date"], len(committed["updated"])) == (
        SLUG, "612", "2012-04-03", 10)
    assert _undo(s, write=True)["restored"] == 10
    assert _city_rows() == before


def test_without_a_record_a_failing_append_to_the_applied_file_raises_as_it_did(year_2012, tmp_path):
    s = year_2012
    with pytest.raises(FileNotFoundError):
        _apply(_plan_2012(s), tmp_path / "no-such-directory" / "applied.jsonl")


def test_a_record_that_cannot_be_written_refuses_the_apply_before_any_row_is_written(year_2012, tmp_path):
    s = year_2012
    before = _checksum()
    s["record"] = tmp_path / "no-such-directory" / "record.jsonl"
    said: list[str] = []
    result = _recorded(s, said=said)
    assert (result["refused"], result["updated"], result["meetings"]) == ("record", 0, [])
    assert said[-1].startswith(f"REFUSED: the record {s['record']} cannot be written: ")
    assert said[-1].endswith("; nothing written") and len(said) == 2
    assert _checksum() == before and not s["applied"].exists()


@pytest.mark.parametrize("kind, written, state", [
    ("pending", 10, "is not written"),
    ("committed", 30, "is written and its committed line is not in the record; undo reads its pending line")])
def test_a_record_line_that_cannot_be_written_stops_the_run(year_2012, monkeypatch, kind, written, state):
    from docket.services import agenda_text

    s = year_2012
    before = _city_rows()
    real = agenda_text._record_line

    def full(path, line):
        if line["kind"] == kind and line["clip"] == "611":
            raise OSError(28, "No space left on device")
        return real(path, line)

    monkeypatch.setattr(agenda_text, "_record_line", full)
    said: list[str] = []
    result = _recorded(s, said=said)
    monkeypatch.setattr(agenda_text, "_record_line", real)
    assert (result["updated"], result["stopped_for_file"]) == (written, "record")
    stopped = next(line for line in said if line.startswith("STOPPED: "))
    assert stopped.startswith(f"STOPPED: the record {s['record']} could not be written (")
    assert f"); 2012-03-13 clip 611 {state}; meetings left=" in stopped
    assert stopped.endswith("meetings left=2: clip 611, clip 610" if kind == "pending" else "meetings left=1: clip 610")
    # P is never written, and Q's line is not in the applied file either way.
    rows = _city_rows()
    assert rows[s["p"][1]] == before[s["p"][1]]
    assert [line["clip"] for line in _lines(s["applied"])] == ["612"]
    assert result["meetings_left"] == (["611", "610"] if kind == "pending" else ["610"])
    assert _undo(s, write=True)["restored"] == written
    assert _city_rows() == before


def test_a_torn_last_line_of_the_record_is_kept_apart_and_not_read(year_2012):
    s = year_2012
    before = _city_rows()
    # A run that died while it wrote a line: the file ends in half a line.
    s["record"].write_text('{"kind": "pending", "run": "an earlier run", "slug": "' + SLUG + '", "meeting_i')
    _recorded(s)
    text = s["record"].read_text().splitlines()
    assert len(text) == 7 and text[0].endswith('"meeting_i') and text[1].startswith('{"kind": "pending"')
    said: list[str] = []
    undone = _undo(s, said, write=True)
    assert said[0] == f"undo record={s['record']} lines=7 pending=3 committed=3 unreadable=1"
    assert undone["restored"] == 35 and undone["record"]["unreadable"] == 1
    assert _city_rows() == before


def test_apply_without_a_record_returns_and_says_what_it_did(year_2012):
    s = year_2012
    said: list[str] = []
    result = _apply(_plan_2012(s), s["applied"], said)
    assert list(result) == ["refused", "bytes_before", "bytes_after", "meetings", "updated", "inserted",
                            "guard_refused", "faulted", "stopped_for_size", "meetings_left"]
    assert said == [
        f"database size before={result['bytes_before']} bytes",
        "2012-04-03 clip 612 updated=10 inserted=0 left alone by the guard=0",
        "2012-03-13 clip 611 updated=20 inserted=0 left alone by the guard=0",
        "2012-03-06 clip 610 updated=5 inserted=0 left alone by the guard=0",
        "meetings applied=3 faulted=0 rows updated=35 items inserted=0 rows left alone by the guard=0",
        f"database size before={result['bytes_before']} after={result['bytes_after']} bytes"]
    assert not s["record"].exists()


# --- held by ruling ------------------------------------------------------------------


def test_a_meeting_the_ruling_holds_is_skipped_as_held_by_ruling(year_2012):
    s = year_2012
    plain = _plan_2012(s)
    plan = _plan_2012(s, hold_clips=("612", "999"))
    r = _by_clip(plan)["612"]
    assert (r["status"], r["reason"], r["changes"], r["unmatched"], r["marker_rows"]) == (
        "skipped", "held by ruling", [], [], 0)
    assert plan["totals"]["meetings_skipped"] == {"held by ruling": 1}
    # It is left out of the plan whole: no row of it is counted, in the shares either.
    assert (plan["totals"]["rows_to_change"], plan["totals"]["marker_rows"]) == (25, 26)
    assert (plain["totals"]["rows_to_change"], plain["totals"]["marker_rows"]) == (35, 36)
    assert (plan["totals"]["unmatched_rows"], plan["stop"]) == (1, False)
    # The other meetings are planned as they were.
    for clip in ("610", "611"):
        assert _by_clip(plan)[clip] == _by_clip(plain)[clip]
    # With no clip named the plan is what it was.
    assert _plan_2012(s, hold_clips=()) == plain
    result = _recorded(s, plan)
    assert result["updated"] == 25 and _city_rows()[s["r"][1]]["description"] is None


def test_the_file_of_held_clips_is_one_clip_a_line(tmp_path):
    from docket.services.agenda_text import read_hold_clips

    path = tmp_path / "hold.txt"
    path.write_text("# held by the ruling of 2027-01-04\n611\n\n  488  \n611\n")
    assert read_hold_clips(path) == ["611", "488"]
    path.write_text("611\nclip 488\n")
    with pytest.raises(ValueError, match="line 2"):
        read_hold_clips(path)
    with pytest.raises(ValueError, match="no-such-file"):
        read_hold_clips(tmp_path / "no-such-file")


# --- check ---------------------------------------------------------------------------


_NOTHING_LEFT = {"addendum": 0, "clerk_note": 1, "gap": 0, "differs": 0}


def test_check_counts_per_year_what_holds_agenda_text_and_what_was_left_before_and_after_an_apply(year_2012):
    s = year_2012
    before = _check_2012(s)
    assert (before["slug"], before["since"], before["until"], before["meetings"]) == (
        SLUG, SINCE_2012, UNTIL_2012, 3)
    assert before["record"] is None and list(before["by_year"]) == [2012]
    assert before["by_year"][2012] == {
        "meetings": 3, "marker_rows": 36, "holding": 0, "to_change": 35, "withheld": 0,
        "rows_by_code": _NOTHING_LEFT, "no_text_to_write": 0, "in_skipped_meetings": 0, "skipped": {},
        "other_rows_to_change": 0, "items_to_insert": 0}
    _recorded(s)
    after = _check_2012(s)
    assert after["by_year"][2012] == {**before["by_year"][2012], "holding": 35, "to_change": 0}
    # Every row with a marker is in one count and one only.
    year = after["by_year"][2012]
    assert year["marker_rows"] == (year["holding"] + year["to_change"] + year["withheld"]
                                   + sum(year["rows_by_code"].values()) + year["no_text_to_write"]
                                   + year["in_skipped_meetings"])


def test_check_counts_the_rows_of_skipped_meetings_and_of_the_guard_apart(clean, tmp_path):
    s = _guarded(tmp_path)
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        meeting = _meeting(cur, city, "620", date(2011, 5, 3))
        for n in range(1, 5):
            _player(cur, meeting, f"ITEM {n}.", _title(n))
        _row(cur, meeting, "ROLL CALL")
    from docket.services.agenda_text import check_window

    found = check_window(SLUG, date(2011, 1, 1), UNTIL_2012, s["cache"], hold_clips=("601",))
    assert list(found["by_year"]) == [2011, 2012]
    assert found["by_year"][2011] == {
        "meetings": 1, "marker_rows": 4, "holding": 0, "to_change": 0, "withheld": 0,
        "rows_by_code": {"addendum": 0, "clerk_note": 0, "gap": 0, "differs": 0}, "no_text_to_write": 0,
        "in_skipped_meetings": 4, "skipped": {"not fetched": {"meetings": 1, "marker_rows": 4}},
        "other_rows_to_change": 0, "items_to_insert": 0}
    year = found["by_year"][2012]
    # G: 12 rows, two shifted (differs), three bare markers withheld, seven to change. H is held.
    assert (year["meetings"], year["marker_rows"], year["to_change"], year["withheld"]) == (2, 72, 7, 3)
    assert year["rows_by_code"] == {"addendum": 0, "clerk_note": 0, "gap": 0, "differs": 2}
    assert year["in_skipped_meetings"] == 60
    assert year["skipped"] == {"held by ruling": {"meetings": 1, "marker_rows": 60}}


def test_check_counts_a_row_matched_to_an_item_that_has_no_text_apart(year_2012):
    s = year_2012
    # The PDF prints item 2 of clip 612 with no text: its bare marker is matched and nothing is written on it.
    (s["cache"] / "612.txt").write_text(_agenda(
        [(str(n), "", "" if n == 2 else _title(n), "" if n == 2 else MAYOR) for n in range(1, 11)]))
    plan = _plan_2012(s)
    assert _by_clip(plan)["612"]["rows_by_outcome"].get("matched_number_only") == 1
    assert s["r"][2] not in {c["id"] for c in _by_clip(plan)["612"]["changes"]}
    _recorded(s, plan)
    year = _check_2012(s)["by_year"][2012]
    assert (year["marker_rows"], year["holding"], year["to_change"], year["no_text_to_write"]) == (36, 34, 0, 1)


def test_script_check_plans_the_window_with_the_minutes_cache_and_the_flags_the_apply_had(year_2012, capsys):
    s = year_2012
    # The agenda file of clip 612 is its minutes; the agenda of clip 611 prints another day.
    (s["minutes"] / "minutes-612.txt").write_text((s["cache"] / "612.txt").read_text())
    (s["cache"] / "611.txt").write_text(_dated((s["cache"] / "611.txt").read_text(), "January 5, 1999"))
    assert _script_main()(["check", *_args_2012(s)]) == 0
    assert capsys.readouterr().out.splitlines()[1] == _CHECK_BEFORE
    assert _script_main()(["check", *_args_2012(s), "--minutes-cache", str(s["minutes"]),
                           "--skip-agenda-flag", "date_differs"]) == 0
    assert capsys.readouterr().out.splitlines()[1:4] == [
        "year 2012: meetings=3 rows with a marker=36 holding agenda text=0 (0.00%) still to change=5 "
        "withheld by the guard=0 left by code: addendum=0 clerk_note=1 gap=0 differs=0 "
        "matched with no text to write=0 in skipped meetings=30",
        "year 2012: skipped, agenda file flagged: date_differs: meetings=1 rows with a marker=20",
        "year 2012: skipped, agenda file is the minutes: meetings=1 rows with a marker=10"]


def test_check_with_a_record_says_whether_every_committed_row_still_holds_what_the_apply_wrote(year_2012):
    s = year_2012
    _recorded(s)
    whole = _check_2012(s, record_path=s["record"])["record"]
    assert whole == {
        "lines": 6, "pending": 3, "committed": 3, "unreadable": 0, "outside_window": 0,
        "by_year": {2012: {"committed_rows": 35, "hold_after": 35, "hold_before": 0, "hold_neither": 0,
                           "missing": 0}},
        "not_after": [], "pending_only": [], "whole": True}

    # One row changed by another hand, one put back to what it held, one deleted.
    p, q = s["p"], s["q"]
    _set([p[6]], topic="set by another hand after the apply")
    pending = next(line for line in _lines(s["record"]) if line["kind"] == "pending" and line["clip"] == "611")
    row = next(row for row in pending["rows"] if row["id"] == q[1])
    _set([q[1]], **row["before"])
    with db_cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = %s", (q[2],))
    found = _check_2012(s, record_path=s["record"])["record"]
    assert found["by_year"] == {2012: {"committed_rows": 35, "hold_after": 32, "hold_before": 1, "hold_neither": 1,
                                       "missing": 1}}
    assert found["whole"] is False
    assert sorted((r["id"], r["clip"], r["date"], r["holds"]) for r in found["not_after"]) == sorted([
        (p[6], "610", "2012-03-06", "neither"), (q[1], "611", "2012-03-13", "before"),
        (q[2], "611", "2012-03-13", "missing")])


def test_check_reports_a_pending_line_with_no_committed_line(year_2012, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    real = agenda_text._record_line

    def dying(path, line):
        if line["kind"] == "committed" and line["clip"] == "611":
            raise _Killed()
        return real(path, line)

    monkeypatch.setattr(agenda_text, "_record_line", dying)
    with pytest.raises(_Killed):
        _recorded(s)
    monkeypatch.setattr(agenda_text, "_record_line", real)
    found = _check_2012(s, record_path=s["record"])["record"]
    run = _lines(s["record"])[0]["run"]
    assert found["pending_only"] == [{"meeting_id": s["q"]["meeting"], "clip": "611", "date": "2012-03-13",
                                      "run": run, "rows": 20, "hold_after": 20, "hold_before": 0,
                                      "hold_neither": 0, "missing": 0, "named_later": 0}]
    # Rows were written that no committed line names: the record is not whole.
    assert found["whole"] is False and found["by_year"][2012]["committed_rows"] == 10
    # Once the undo has put them back the pending line stands, and its rows hold what they held.
    _undo(s, write=True, meeting_id=s["q"]["meeting"])
    after = _check_2012(s, record_path=s["record"])["record"]
    assert (after["pending_only"][0]["hold_after"], after["pending_only"][0]["hold_before"]) == (0, 20)
    assert after["whole"] is True


def test_check_leaves_out_record_lines_of_another_window_or_city(year_2012):
    s = year_2012
    _recorded(s)
    from docket.services.agenda_text import check_window

    found = check_window(SLUG, date(2012, 4, 1), UNTIL_2012, s["cache"], record_path=s["record"])["record"]
    assert (found["lines"], found["outside_window"]) == (6, 4)
    assert found["by_year"] == {2012: {"committed_rows": 10, "hold_after": 10, "hold_before": 0, "hold_neither": 0,
                                       "missing": 0}}
    # Lines of another city are left out too: here clip 612's two lines, rewritten as another city's.
    text = s["record"].read_text().splitlines()
    assert all('"clip": "612"' in line for line in text[:2])
    s["record"].write_text("".join(line.replace(f'"slug": "{SLUG}"', f'"slug": "{OTHER_SLUG}"') + "\n"
                                   for line in text[:2]) + "".join(line + "\n" for line in text[2:]))
    found = check_window(SLUG, SINCE_2012, UNTIL_2012, s["cache"], record_path=s["record"])["record"]
    assert (found["lines"], found["outside_window"], found["by_year"][2012]["committed_rows"]) == (6, 2, 25)


def test_check_reads_in_read_only_transactions_and_writes_nothing(year_2012, statements, monkeypatch):
    from psycopg2.extras import RealDictCursor

    from docket.services import agenda_text

    s = year_2012
    _recorded(s)
    made: list[str] = []

    class RecordingDict(RealDictCursor):
        def execute(self, query, vars=None):
            made.append(" ".join((query if isinstance(query, str) else query.decode()).split()))
            return super().execute(query, vars)

    monkeypatch.setattr(agenda_text.psycopg2.extras, "RealDictCursor", RecordingDict)
    before = _checksum()
    del statements[:]
    del made[:]
    _check_2012(s, record_path=s["record"])
    made = list(made)
    assert _checksum() == before
    # Every connection check opens is declared read-only before anything else and only SELECTs after.
    opened = [o for o in statements if o]
    assert opened and all(o[0] == "SET TRANSACTION READ ONLY" for o in opened)
    assert all(statement.startswith("SELECT") for o in opened for statement in o[1:])
    assert made[0] == "SET TRANSACTION READ ONLY" and all(m.startswith(("SELECT", "SET TRANSACTION READ ONLY"))
                                                           for m in made)
    with pytest.raises(ValueError, match="no_such_city"):
        agenda_text.check_window("no_such_city", SINCE_2012, UNTIL_2012, s["cache"])


# --- the command line: --record, --hold-clips, undo and check -------------------------


def _recorded_args(s: dict, *more: str) -> list[str]:
    return ["apply", *_args_2012(s), "--applied", str(s["applied"]), "--record", str(s["record"]), *more]


@pytest.mark.parametrize("command, flags", [
    ("apply", ["--record", "--hold-clips"]), ("dry-run", ["--hold-clips"]),
    ("undo", ["--record", "--meeting-id", "--yes"]),
    ("check", ["--city", "--since", "--until", "--cache", "--record", "--minutes-cache", "--skip-agenda-flag",
               "--hold-clips"])])
def test_script_help_names_the_arguments_of_the_record_undo_and_check(capsys, command, flags):
    with pytest.raises(SystemExit) as exit_:
        _script_main()([command, "--help"])
    assert exit_.value.code == 0
    printed = capsys.readouterr().out
    assert all(flag in printed for flag in flags)
    if command == "dry-run":
        assert "--record" not in printed


def test_script_apply_with_a_record_writes_only_with_yes(year_2012, capsys):
    s = year_2012
    before = _checksum()
    assert _script_main()(_recorded_args(s)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "nothing written; --yes writes" in lines
    assert _checksum() == before and not s["record"].exists() and not s["applied"].exists()
    assert _script_main()(_recorded_args(s, "--yes")) == 0
    lines = capsys.readouterr().out.splitlines()
    run = _lines(s["record"])[0]["run"]
    assert f"record={s['record']} run={run}" in lines
    assert "meetings applied=3 faulted=0 rows updated=35 items inserted=0 rows left alone by the guard=0" in lines
    assert len(_lines(s["record"])) == 6 and len(_lines(s["applied"])) == 3


def test_script_passes_the_record_on_only_when_given(year_2012, capsys, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    calls: list[tuple] = []
    real = agenda_text.apply_window

    def recording(*args, **kwargs):
        calls.append((len(args), sorted(kwargs)))
        return real(*args, **kwargs)

    monkeypatch.setattr(agenda_text, "apply_window", recording)
    assert _script_main()(["apply", *_args_2012(s), "--applied", str(s["applied"]), "--yes"]) == 0
    assert not s["record"].exists()
    _delete_cities()
    _year_2012(s["cache"].parent)
    assert _script_main()(_recorded_args(s, "--yes")) == 0
    # Without --record the service is called exactly as it was before the record existed.
    assert calls == [(2, ["report"]), (2, ["record_path", "report"])]
    capsys.readouterr()


def test_script_apply_exits_1_when_a_file_stops_the_run(year_2012, tmp_path, capsys):
    s = year_2012
    s["applied"] = tmp_path / "no-such-directory" / "applied.jsonl"
    assert _script_main()(_recorded_args(s, "--yes")) == 1
    assert any(line.startswith("STOPPED: the --applied file ") for line in capsys.readouterr().out.splitlines())
    s["record"] = tmp_path / "no-such-directory" / "record.jsonl"
    assert _script_main()(_recorded_args(s, "--yes")) == 1
    assert any(line.startswith("REFUSED: the record ") for line in capsys.readouterr().out.splitlines())


def test_a_record_that_is_the_applied_file_is_refused_before_anything_is_written(year_2012, capsys):
    s = year_2012
    before = _checksum()
    with pytest.raises(ValueError, match="one file"):
        _recorded({**s, "record": s["applied"]})
    args = ["apply", *_args_2012(s), "--applied", str(s["applied"]), "--record", str(s["applied"]), "--yes"]
    assert _script_main()(args) == 2
    assert "one file" in capsys.readouterr().err
    assert _checksum() == before and not s["applied"].exists()


def test_script_undo_writes_only_with_yes_and_prints_what_it_did(year_2012, capsys):
    s = year_2012
    before = _city_rows()
    assert _script_main()(_recorded_args(s, "--yes")) == 0
    applied = _checksum()
    capsys.readouterr()

    assert _script_main()(["undo", "--record", str(s["record"])]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert _checksum() == applied
    assert lines[0] == f"undo record={s['record']} lines=6 pending=3 committed=3 unreadable=0"
    assert lines[-2].startswith("meetings=3 rows to restore=35 ") and lines[-1] == "nothing written; --yes writes"

    assert _script_main()(["undo", "--record", str(s["record"]), "--meeting-id", str(s["q"]["meeting"]), "--yes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith(f"2012-03-13 clip 611 meeting {s['q']['meeting']}: restored=20 ")
    assert lines[2].startswith("meetings=1 rows restored=20 ") and lines[3].startswith("database size before=")
    assert len(lines) == 4

    assert _script_main()(["undo", "--record", str(s["record"]), "--yes"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[-2].startswith("meetings=3 rows restored=15 already as before=20 ")
    assert _city_rows() == before

    # A record that does not exist, and a meeting it does not name: exit 2, nothing written.
    assert _script_main()(["undo", "--record", str(s["record"]) + ".none", "--yes"]) == 2
    assert _script_main()(["undo", "--record", str(s["record"]), "--meeting-id", "999999999", "--yes"]) == 2
    assert "999999999" in capsys.readouterr().err


def test_script_undo_exits_1_when_a_meeting_faulted(year_2012, capsys, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    assert _script_main()(_recorded_args(s, "--yes")) == 0
    real = agenda_text._restore_rows

    def failing(cur, meeting_id, values):
        if meeting_id == s["q"]["meeting"]:
            raise RuntimeError("the statement failed")
        return real(cur, meeting_id, values)

    monkeypatch.setattr(agenda_text, "_restore_rows", failing)
    capsys.readouterr()
    assert _script_main()(["undo", "--record", str(s["record"]), "--yes"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert f"2012-03-13 clip 611 meeting {s['q']['meeting']} FAULT, rolled back: the statement failed" in lines
    assert any(line.startswith("meetings=3 rows restored=15 ") and line.endswith(" faulted=1") for line in lines)
    assert _city_rows()[s["q"][1]]["description"] == _title(1) + MAYOR


_CHECK_BEFORE = ("year 2012: meetings=3 rows with a marker=36 holding agenda text=0 (0.00%) still to change=35 "
                 "withheld by the guard=0 left by code: addendum=0 clerk_note=1 gap=0 differs=0 "
                 "matched with no text to write=0 in skipped meetings=0")
_CHECK_AFTER = ("year 2012: meetings=3 rows with a marker=36 holding agenda text=35 (97.22%) still to change=0 "
                "withheld by the guard=0 left by code: addendum=0 clerk_note=1 gap=0 differs=0 "
                "matched with no text to write=0 in skipped meetings=0")
_CHECK_OTHER = "year 2012: rows without a marker still to change=0 items to insert=0"


def test_script_check_prints_the_per_year_figures_before_an_apply_and_after(year_2012, capsys):
    s = year_2012
    before = _checksum()
    assert _script_main()(["check", *_args_2012(s)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"check city={SLUG} window=2012-01-01..2012-12-31 meetings=3", _CHECK_BEFORE, _CHECK_OTHER]
    assert _checksum() == before
    assert _script_main()(_recorded_args(s, "--yes")) == 0
    capsys.readouterr()
    applied = _checksum()
    assert _script_main()(["check", *_args_2012(s), "--record", str(s["record"])]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"check city={SLUG} window=2012-01-01..2012-12-31 meetings=3", _CHECK_AFTER, _CHECK_OTHER,
        f"record={s['record']} lines=6 pending=3 committed=3 unreadable=0 outside the window=0",
        "record year 2012: committed rows=35 hold what the apply wrote=35 hold what they held before=0 "
        "hold neither=0 missing=0",
        "record: every committed row holds what the apply wrote"]
    assert _checksum() == applied
    assert _script_main()(["check", *_window_args(slug="no_such_city")]) == 2
    assert "no_such_city" in capsys.readouterr().err


def test_script_check_reports_a_row_that_no_longer_holds_what_the_apply_wrote_and_exits_1(year_2012, capsys):
    s = year_2012
    assert _script_main()(_recorded_args(s, "--yes")) == 0
    _set([s["p"][6]], topic="set by another hand after the apply")
    with db_cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = %s", (s["q"][2],))
    capsys.readouterr()
    assert _script_main()(["check", *_args_2012(s), "--record", str(s["record"])]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[4:] == [
        "record year 2012: committed rows=35 hold what the apply wrote=33 hold what they held before=0 "
        "hold neither=1 missing=1",
        f"record: item {s['p'][6]} of clip 610 2012-03-06 holds neither what the apply wrote nor what it held before",
        f"record: item {s['q'][2]} of clip 611 2012-03-13 is missing",
        "record: 2 committed rows do not hold what the apply wrote; 0 pending lines have rows no committed line "
        "names"]

    # After an undo the rows that were put back are counted, not listed, and the exit status still says so.
    assert _script_main()(["undo", "--record", str(s["record"]), "--yes"]) == 0
    capsys.readouterr()
    assert _script_main()(["check", *_args_2012(s), "--record", str(s["record"])]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[4] == ("record year 2012: committed rows=35 hold what the apply wrote=0 "
                        "hold what they held before=33 hold neither=1 missing=1")
    assert lines[-1] == ("record: 35 committed rows do not hold what the apply wrote; 0 pending lines have rows no "
                         "committed line names")
    assert len(lines) == 8


def test_script_check_prints_a_pending_line_with_no_committed_line(year_2012, capsys, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    real = agenda_text._record_line

    def dying(path, line):
        if line["kind"] == "committed" and line["clip"] == "611":
            raise _Killed()
        return real(path, line)

    monkeypatch.setattr(agenda_text, "_record_line", dying)
    with pytest.raises(_Killed):
        _script_main()(_recorded_args(s, "--yes"))
    monkeypatch.setattr(agenda_text, "_record_line", real)
    capsys.readouterr()
    run = _lines(s["record"])[0]["run"]
    assert _script_main()(["check", *_args_2012(s), "--record", str(s["record"])]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[5:] == [
        f"record: pending with no committed line: 2012-03-13 clip 611 run {run} rows=20 "
        "hold what the apply would write=20 hold what they held before=0 hold neither=0 missing=0 "
        "named by a later committed line=0",
        "record: 0 committed rows do not hold what the apply wrote; 1 pending lines have rows no committed line "
        "names"]
    # The undo's dry run names the same line.
    assert _script_main()(["undo", "--record", str(s["record"])]) == 0
    assert (f"2012-03-13 clip 611 meeting {s['q']['meeting']}: run {run} has a pending line and no committed line; "
            "resolved by reading its rows") in capsys.readouterr().out.splitlines()


def test_script_requeue_list_reads_an_applied_file_written_beside_a_record_as_before(written_by_ai, tmp_path, capsys):
    """The steps and the four lines of `test_script_requeue_list_prints_each_meeting_and_the_totals`,
    on an applied file that was written beside a record."""
    from docket.services.agenda_text import apply_window

    s = written_by_ai
    s["applied"], s["queued"] = tmp_path / "applied.jsonl", tmp_path / "queued.jsonl"
    result = apply_window(_plan(s), s["applied"], report=[].append, record_path=tmp_path / "record.jsonl")
    assert result["updated"] == 28
    # The applied file is what it was: one line a meeting, the seven keys, as `json.dumps` writes them.
    raw = s["applied"].read_text().splitlines()
    assert len(raw) == 3 and raw == [json.dumps(line) for line in result["meetings"]]
    for line in result["meetings"]:
        assert list(line) == ["slug", "meeting_id", "clip", "date", "updated", "inserted", "refused"]
    lines = {line["clip"]: line for line in _lines(s["applied"])}
    _set([lines["1993"]["inserted"][0]], processing_status="completed")
    _requeue(s, date(2025, 12, 2))
    before = _checksum()
    assert _script_main()(_requeue_args(s, "--list")) == 0
    assert _checksum() == before
    assert capsys.readouterr().out.splitlines() == [
        "2026-06-02 clip 1993 would queue=1 left alone=0 queued=- still pending=0 not re-run",
        "2025-12-02 clip 1931 would queue=0 left alone=25 (pending=24, withdrawn=1) queued=24 still pending=24 not re-run",
        "meetings=2 re-run=0 not re-run=2",
        "rows to queue in meetings not re-run=1 left alone=25 still pending=24",
    ]


def _hold_file(tmp_path, *clips: str):
    path = tmp_path / "hold-clips.txt"
    path.write_text("".join(f"{clip}\n" for clip in clips))
    return path


def test_script_hold_clips_skips_the_meetings_named_and_says_how_many(year_2012, tmp_path, capsys):
    s = year_2012
    hold = _hold_file(tmp_path, "612", "999")
    assert _script_main()(["dry-run", *_args_2012(s), "--hold-clips", str(hold)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "planned=2 skipped=1" in lines and "skipped, held by ruling=1" in lines
    assert "skipped: 2012-04-03 clip 612 held by ruling" in lines
    assert "rows that would change=25 (2012=25)" in lines
    assert lines[-1] == "--hold-clips: clips named=2 meetings held by ruling=1"
    assert _script_main()([*_recorded_args(s, "--yes"), "--hold-clips", str(hold)]) == 0
    assert _city_rows()[s["r"][1]]["description"] is None
    assert [clip for kind, clip in _kinds(s["record"]) if kind == "committed"] == ["611", "610"]
    capsys.readouterr()
    assert _script_main()(["check", *_args_2012(s), "--hold-clips", str(hold), "--record", str(s["record"])]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == ("year 2012: meetings=3 rows with a marker=36 holding agenda text=25 (69.44%) "
                        "still to change=0 withheld by the guard=0 left by code: addendum=0 clerk_note=1 gap=0 "
                        "differs=0 matched with no text to write=0 in skipped meetings=10")
    assert lines[2] == "year 2012: skipped, held by ruling: meetings=1 rows with a marker=10"
    # A file that does not read as clips: exit 2, before anything is planned.
    hold.write_text("612\nnot a clip\n")
    assert _script_main()(["dry-run", *_args_2012(s), "--hold-clips", str(hold)]) == 2
    assert "line 2" in capsys.readouterr().err


def test_script_passes_hold_clips_on_only_when_given(year_2012, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    calls: list[tuple] = []
    real = agenda_text.plan_window

    def recording(*args, **kwargs):
        calls.append((len(args), kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(agenda_text, "plan_window", recording)
    hold = _hold_file(tmp_path, "612")
    assert _script_main()(["dry-run", *_args_2012(s)]) == 0
    assert _script_main()(["apply", *_args_2012(s), "--applied", str(s["applied"])]) == 0
    assert _script_main()(["dry-run", *_args_2012(s), "--hold-clips", str(hold)]) == 0
    assert _script_main()(["apply", *_args_2012(s), "--applied", str(s["applied"]), "--hold-clips", str(hold)]) == 0
    assert calls == [(4, {}), (4, {}), (4, {"hold_clips": ("612",)}), (4, {"hold_clips": ("612",)})]
    lines = capsys.readouterr().out.splitlines()
    # Without the argument its line is not printed.
    assert sum(1 for line in lines if line.startswith("--hold-clips")) == 2


# --- the runbook's lines for one year ------------------------------------------------
#
# The lines `docs/runbooks/birmingham-item-text-2008-2023.md` will print for one year, with its
# flags, run in order on a seeded year: once as a first run, once resumed after a stop part way.
# M6 writes the runbook from these.


def _runbook_lines(s: dict, tmp_path) -> dict:
    window = ["--city", SLUG, "--since", "2012-01-01", "--until", "2012-12-31", "--cache", str(s["cache"]),
              "--minutes-cache", str(s["minutes"])]
    files = ["--applied", str(s["applied"]), "--record", str(s["record"])]
    return {
        "dry-run": ["dry-run", *window, "--lists", str(tmp_path / "lists"), "--out", str(tmp_path / "plan-2012.jsonl")],
        "apply, dry": ["apply", *window, *files],
        "apply": ["apply", *window, *files, "--yes"],
        "check": ["check", *window, "--record", str(s["record"])],
        "undo, dry": ["undo", "--record", str(s["record"])],
        "undo": ["undo", "--record", str(s["record"]), "--yes"],
    }


def _run_line(args: list[str], capsys) -> tuple[int, list[str]]:
    status = _script_main()(args)
    return status, capsys.readouterr().out.splitlines()


def test_the_runbooks_lines_for_one_year_on_a_first_run(year_2012, tmp_path, capsys):
    s = year_2012
    line = _runbook_lines(s, tmp_path)
    stored = _city_rows()
    before = _checksum()

    status, out = _run_line(line["dry-run"], capsys)
    assert status == 0 and _checksum() == before
    assert out[0] == f"city={SLUG} window=2012-01-01..2012-12-31 meetings=3"
    assert "planned=3 skipped=0" in out and "rows that would change=35 (2012=35)" in out
    assert "items to insert=0" in out and "unmatched=1 of 36 rows with a marker (2.78%)" in out
    assert "nothing written" in out and not [o for o in out if o.startswith(("STOP", "HOLD"))]
    assert ("number-only guard: version_mismatch meetings=0 number-only rows withheld=0 of 36 rows with a marker "
            "(0.00%) meetings with one shifted row=0") in out
    assert (tmp_path / "plan-2012.jsonl").exists() and len(list((tmp_path / "lists").iterdir())) == 4

    status, out = _run_line(line["apply, dry"], capsys)
    assert status == 0 and _checksum() == before
    assert "rows that would change=35 (2012=35)" in out and "nothing written; --yes writes" in out
    assert not s["record"].exists() and not s["applied"].exists()

    status, out = _run_line(line["apply"], capsys)
    assert status == 0
    run = _lines(s["record"])[0]["run"]
    at = out.index(f"record={s['record']} run={run}")
    assert out[at + 1:at + 5] == [
        "2012-04-03 clip 612 updated=10 inserted=0 left alone by the guard=0",
        "2012-03-13 clip 611 updated=20 inserted=0 left alone by the guard=0",
        "2012-03-06 clip 610 updated=5 inserted=0 left alone by the guard=0",
        "meetings applied=3 faulted=0 rows updated=35 items inserted=0 rows left alone by the guard=0"]
    assert not [o for o in out if o.startswith(("STOPPED", "REFUSED")) or " FAULT" in o]
    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612"), ("pending", "611"), ("committed", "611"),
                                   ("pending", "610"), ("committed", "610")]
    assert [a["clip"] for a in _lines(s["applied"])] == ["612", "611", "610"]

    status, out = _run_line(line["check"], capsys)
    assert status == 0
    assert out == [
        f"check city={SLUG} window=2012-01-01..2012-12-31 meetings=3", _CHECK_AFTER, _CHECK_OTHER,
        f"record={s['record']} lines=6 pending=3 committed=3 unreadable=0 outside the window=0",
        "record year 2012: committed rows=35 hold what the apply wrote=35 hold what they held before=0 "
        "hold neither=0 missing=0",
        "record: every committed row holds what the apply wrote"]

    # The year's undo, should the operator need it: a dry run, the write, and check again.
    applied = _checksum()
    status, out = _run_line(line["undo, dry"], capsys)
    assert status == 0 and _checksum() == applied
    assert out[-2].startswith("meetings=3 rows to restore=35 already as before=0 changed since and left=0 ")
    assert out[-1] == "nothing written; --yes writes"
    status, out = _run_line(line["undo"], capsys)
    assert status == 0 and _city_rows() == stored
    assert out[-2].startswith("meetings=3 rows restored=35 already as before=0 changed since and left=0 ")
    status, out = _run_line(line["check"], capsys)
    assert status == 1
    assert out[1] == _CHECK_BEFORE
    assert out[4:] == [
        "record year 2012: committed rows=35 hold what the apply wrote=0 hold what they held before=35 "
        "hold neither=0 missing=0",
        "record: 35 committed rows do not hold what the apply wrote; 0 pending lines have rows no committed line "
        "names"]


def test_the_runbooks_lines_for_one_year_resumed_after_a_stop_part_way(year_2012, tmp_path, capsys, monkeypatch):
    from docket.services import agenda_text

    s = year_2012
    line = _runbook_lines(s, tmp_path)
    assert _run_line(line["dry-run"], capsys)[0] == 0
    assert _run_line(line["apply, dry"], capsys)[0] == 0

    # The apply is stopped after its first meeting: the process dies before the second is begun.
    real = agenda_text._apply_meeting

    def dying(meeting, *args, **kwargs):
        if meeting["clip"] == "611":
            raise _Killed()
        return real(meeting, *args, **kwargs)

    monkeypatch.setattr(agenda_text, "_apply_meeting", dying)
    with pytest.raises(_Killed):
        _script_main()(line["apply"])
    monkeypatch.setattr(agenda_text, "_apply_meeting", real)
    capsys.readouterr()
    assert _kinds(s["record"]) == [("pending", "612"), ("committed", "612"), ("pending", "611")]

    # check says where the year stands: ten rows hold the text, twenty-five are still to change.
    status, out = _run_line(line["check"], capsys)
    assert status == 0
    assert out[1] == ("year 2012: meetings=3 rows with a marker=36 holding agenda text=10 (27.78%) "
                      "still to change=25 withheld by the guard=0 left by code: addendum=0 clerk_note=1 gap=0 "
                      "differs=0 matched with no text to write=0 in skipped meetings=0")
    assert out[3:] == [
        f"record={s['record']} lines=3 pending=2 committed=1 unreadable=0 outside the window=0",
        "record year 2012: committed rows=10 hold what the apply wrote=10 hold what they held before=0 "
        "hold neither=0 missing=0",
        f"record: pending with no committed line: 2012-03-13 clip 611 run {_lines(s['record'])[0]['run']} rows=20 "
        "hold what the apply would write=0 hold what they held before=20 hold neither=0 missing=0 "
        "named by a later committed line=0",
        "record: every committed row holds what the apply wrote"]

    # The same line again writes the rest and nothing twice.
    status, out = _run_line(line["apply"], capsys)
    assert status == 0
    assert "rows that would change=25 (2012=25)" in out
    assert "meetings applied=2 faulted=0 rows updated=25 items inserted=0 rows left alone by the guard=0" in out
    at = out.index(f"record={s['record']} run={_lines(s['record'])[-1]['run']}")
    # Only the two meetings that were left are written.
    assert out[at + 1:at + 3] == ["2012-03-13 clip 611 updated=20 inserted=0 left alone by the guard=0",
                                  "2012-03-06 clip 610 updated=5 inserted=0 left alone by the guard=0"]
    committed = [clip for kind, clip in _kinds(s["record"]) if kind == "committed"]
    # The record holds one committed line a meeting.
    assert sorted(committed) == ["610", "611", "612"] and len(_lines(s["record"])) == 7
    assert [a["clip"] for a in _lines(s["applied"])] == ["612", "611", "610"]
    assert len({line_["run"] for line_ in _lines(s["record"])}) == 2

    # And check is whole.
    status, out = _run_line(line["check"], capsys)
    assert status == 0
    assert out[1] == _CHECK_AFTER
    assert out[3:5] == [
        f"record={s['record']} lines=7 pending=4 committed=3 unreadable=0 outside the window=0",
        "record year 2012: committed rows=35 hold what the apply wrote=35 hold what they held before=0 "
        "hold neither=0 missing=0"]
    assert out[-1] == "record: every committed row holds what the apply wrote"
    # The pending line of the run that was stopped stands, and a later committed line names its rows.
    assert out[5] == (f"record: pending with no committed line: 2012-03-13 clip 611 run {_lines(s['record'])[0]['run']} "
                      "rows=20 hold what the apply would write=20 hold what they held before=0 hold neither=0 "
                      "missing=0 named by a later committed line=20")
    assert len(out) == 7
