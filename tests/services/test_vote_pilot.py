"""docket.services.vote_pilot and scripts/vote_pilot.py: the pilot's item file.

`items` writes a city's agenda items that are not headings, each with its full text and the
section heading of the agenda it stands under, to one file for the tuning meetings and one
for the held meetings (plan `birmingham-vote-linking-pilot`, M3). A meeting's class is the
arithmetic of its clip id: clip 478 is `tuning`, 952 `held_out`, 953 `reserve`. Every row is
stored under a city of this file's own and deleted after; the cache files are written by the
tests. The service's names are imported inside each test, so the file collects before the
service exists. Runs in the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from docket.db import db_cursor

SLUG = "test_vote_pilot"
OTHER_SLUG = "test_vote_pilot_other"
SLUGS = (SLUG, OTHER_SLUG)
SINCE, UNTIL = date(2010, 1, 1), date(2016, 12, 31)

FINAL_PASSAGE = "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE"
INTRODUCTION = "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS"
MAYOR = " (Submitted by the Mayor)"


def _text(n) -> str:
    return f"A Resolution authorizing the Mayor to execute agreement number {n} with Acme Paving Company"


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE)
           ON CONFLICT (slug) DO UPDATE SET active = FALSE RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, external_id: str, day: date, kind: str = "council") -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, %s, 'http://x') RETURNING id""",
        (city_id, external_id, day, kind),
    )
    return cur.fetchone()["id"]


_serial = iter(range(1, 10**6))


def _row(cur, meeting_id: int, title: str, *, number=None, description=None, consent=False) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, description, is_consent,
                                     video_timestamp_seconds)
           VALUES (%s, %s, %s, %s, %s, %s, 60) RETURNING id""",
        (meeting_id, f"chapter-{next(_serial)}", number, title, description, consent),
    )
    return cur.fetchone()["id"]


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = ANY(%s))",
            (list(SLUGS),),
        )
        cur.execute("DELETE FROM municipalities WHERE slug = ANY(%s)", (list(SLUGS),))


@pytest.fixture
def seeded(tmp_path):
    """A tuning meeting, a held-out one and a reserve one, each with a heading, a player row
    that holds its agenda text and a PDF row; and rows that are not this window's."""
    _delete_cities()
    cache = tmp_path / "agendas"
    cache.mkdir()
    s: dict = {"cache": cache, "out": tmp_path / "out"}
    with db_cursor() as cur:
        city = _city(cur, SLUG)

        # Tuning, 2010. The agenda prints item 1 under final passage and items 2 and 3 under introduction.
        t = s["t"] = _meeting(cur, city, "478", date(2010, 8, 24))
        (cache / "478.txt").write_text(
            f"REGULAR MEETING OF THE COUNCIL\nCONSIDERATION OF CONSENT AGENDA\n{FINAL_PASSAGE}\nITEM 1.\n{_text(1)}{MAYOR}\n"
            f"{INTRODUCTION}\nCONSENT ITEM 2.\n{_text(2)}{MAYOR}\nITEM 3.\n{_text(3)}{MAYOR}\nADJOURNMENT\n")
        s["t_heading"] = _row(cur, t, "ROLL CALL", number="1")
        # Stored before the rows of items 1 and 2, with a higher printed number: its place is by its number.
        s["t3_cut"] = _row(cur, t, f"ITEM 3.\n{_text(3)}"[:40], number="2")
        # A player row the agenda's text was written onto; its item_number is its place in the player's list.
        s["t2"] = _row(cur, t, f"CONSENT ITEM 2.\n{_text(2)}", number="9", description=_text(2) + MAYOR, consent=True)
        # A PDF row: no marker, the printed number in item_number.
        s["t1"] = _row(cur, t, _text(1), number="1", description=_text(1) + MAYOR)
        # Item 2 again on a second row, as the clerk placed two markers for one item.
        s["t2_again"] = _row(cur, t, f"CONSENT ITEM 2.\n{_text(2)}", number="12", description=_text(2) + MAYOR, consent=True)
        # Added on the floor: the agenda prints no item 10. Its description is white space, which is no text.
        s["t10"] = _row(cur, t, "ADDENDUM ITEM 10.", number="13", description="\n ")
        # A row with a description and neither a marker nor a number: an item, and it has no printed number.
        s["t_none"] = _row(cur, t, "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS", number=None, description="August 3, 2010")
        s["t_heading_2"] = _row(cur, t, "CONSIDERATION OF CONSENT AGENDA", number=None, description="  \n")

        # Held out, 2016.
        h = s["h"] = _meeting(cur, city, "952", date(2016, 4, 12))
        (cache / "952.txt").write_text(
            f"{INTRODUCTION}\nP ITEM 1.\n{_text(11)}{MAYOR}\nITEM 2.\n{_text(12)}{MAYOR}\n")
        s["h_heading"] = _row(cur, h, "ROLL CALL", number="1")
        s["h1"] = _row(cur, h, f"P ITEM 1.\n{_text(11)}", number="2", description=_text(11) + MAYOR)
        s["h2"] = _row(cur, h, _text(12), number="2", description=_text(12) + MAYOR)

        # Reserve, 2016, of another type, and its agenda was never fetched.
        r = s["r"] = _meeting(cur, city, "953", date(2016, 4, 19), kind="other")
        s["r_heading"] = _row(cur, r, "INVOCATION", number="1")
        s["r1"] = _row(cur, r, f"ITEM 1.\n{_text(21)}", number="2", description=_text(21), consent=True)

        # A second tuning meeting of 2016 whose agenda was not fetched either, and one with a heading alone.
        u = s["u"] = _meeting(cur, city, "985", date(2016, 6, 28))
        s["u1"] = _row(cur, u, f"ITEM 1.\n{_text(31)}", number="1")
        _row(cur, _meeting(cur, city, "482", date(2016, 9, 20)), "ROLL CALL", number="1")

        # Not this window's: an upcoming row, a meeting after the window and one before it, another city.
        _row(cur, _meeting(cur, city, "437", date(2009, 12, 29)), f"ITEM 1.\n{_text(40)}", description=_text(40))
        _row(cur, _meeting(cur, city, "event-77", date(2016, 5, 3)), f"ITEM 1.\n{_text(41)}", description=_text(41))
        _row(cur, _meeting(cur, city, "1602", date(2022, 9, 13)), f"ITEM 1.\n{_text(42)}", description=_text(42))
        _row(cur, _meeting(cur, _city(cur, OTHER_SLUG), "478", date(2010, 8, 24)), f"ITEM 1.\n{_text(43)}",
             description=_text(43))
    yield s
    _delete_cities()


def _items(s: dict) -> dict:
    from docket.services.vote_pilot import list_items

    return list_items(SLUG, SINCE, UNTIL, s["cache"])


def test_the_classes_of_the_seeded_clips():
    from docket.services.pilot_snapshot import meeting_class

    assert [meeting_class(c) for c in ("478", "952", "953", "985")] == ["tuning", "held_out", "reserve", "tuning"]


def test_tuning_items_and_held_items_are_listed_apart_and_no_heading_is_in_either(seeded):
    s = seeded
    found = _items(s)
    assert [i["item_id"] for i in found["tuning"]] == [
        s["t1"], s["t2"], s["t2_again"], s["t3_cut"], s["t10"], s["t_none"], s["u1"]]
    assert [i["item_id"] for i in found["held"]] == [s["h1"], s["h2"], s["r1"]]
    assert {i["class"] for i in found["tuning"]} == {"tuning"}
    assert [i["class"] for i in found["held"]] == ["held_out", "held_out", "reserve"]
    listed = {i["item_id"] for i in found["tuning"] + found["held"]}
    assert not listed & {s["t_heading"], s["t_heading_2"], s["h_heading"], s["r_heading"]}


def test_each_item_holds_its_text_its_printed_number_its_section_and_its_place(seeded):
    s = seeded
    by_id = {i["item_id"]: i for i in _items(s)["tuning"] + _items(s)["held"]}
    assert by_id[s["t2"]] == {
        "item_id": s["t2"], "meeting_id": s["t"], "clip": "478", "meeting_date": "2010-08-24", "class": "tuning",
        "printed_number": "2", "marker": "CONSENT ITEM 2.", "is_consent": True, "section": INTRODUCTION,
        "title": f"CONSENT ITEM 2.\n{_text(2)}", "description": _text(2) + MAYOR, "position": 2,
    }
    # A PDF row has no marker; its printed number is its item_number.
    assert by_id[s["t1"]] == {
        "item_id": s["t1"], "meeting_id": s["t"], "clip": "478", "meeting_date": "2010-08-24", "class": "tuning",
        "printed_number": "1", "marker": None, "is_consent": False, "section": FINAL_PASSAGE,
        "title": _text(1), "description": _text(1) + MAYOR, "position": 1,
    }
    # A player row's number is its marker's, not its item_number (its place in the player's list).
    assert [(by_id[s[k]]["printed_number"], by_id[s[k]]["section"], by_id[s[k]]["position"])
            for k in ("t2_again", "t3_cut", "t10")] == [("2", INTRODUCTION, 3), ("3", INTRODUCTION, 4), ("10", None, 5)]
    assert by_id[s["t3_cut"]]["description"] is None and by_id[s["t10"]]["marker"] == "ADDENDUM ITEM 10."
    # A row with no number at all comes after the numbered ones.
    assert [by_id[s["t_none"]][k] for k in ("printed_number", "marker", "section", "position")] == [None, None, None, 6]
    assert [(by_id[s[k]]["printed_number"], by_id[s[k]]["section"], by_id[s[k]]["position"])
            for k in ("h1", "h2")] == [("1", INTRODUCTION, 1), ("2", INTRODUCTION, 2)]
    # No agenda text in the cache: no section.
    assert (by_id[s["r1"]]["section"], by_id[s["r1"]]["clip"], by_id[s["r1"]]["position"]) == (None, "953", 1)
    assert by_id[s["u1"]]["section"] is None


def test_the_years_figures(seeded):
    years = _items(seeded)["years"]
    assert sorted(years) == [2010, 2016]
    assert years[2010] == {
        "items": 6, "headings": 2, "full_text": 4, "with_section": 4, "consent": 2,
        "sections": {FINAL_PASSAGE: 1, INTRODUCTION: 3}, "meetings_no_text": 0,
    }
    # Clips 953 and 985 hold an item and no agenda text; clip 482 holds a heading alone and is not counted.
    assert years[2016] == {
        "items": 4, "headings": 3, "full_text": 3, "with_section": 2, "consent": 1,
        "sections": {INTRODUCTION: 2}, "meetings_no_text": 2,
    }


def test_items_are_read_in_a_read_only_transaction(seeded, monkeypatch):
    from psycopg2.extras import RealDictCursor

    from docket.services import vote_pilot

    made: list[str] = []

    class Recording(RealDictCursor):
        def execute(self, query, vars=None):
            made.append(query if isinstance(query, str) else query.decode())
            return super().execute(query, vars)

    monkeypatch.setattr(vote_pilot.psycopg2.extras, "RealDictCursor", Recording)
    _items(seeded)
    statements = [" ".join(statement.split()) for statement in made]
    assert statements[0] == "SET TRANSACTION READ ONLY"
    assert all(statement.startswith("SELECT") for statement in statements[1:]) and len(statements) > 1


def test_an_unknown_city_is_a_value_error(seeded):
    from docket.services.vote_pilot import list_items

    with pytest.raises(ValueError, match="no municipality with slug 'no_such_city'"):
        list_items("no_such_city", SINCE, UNTIL, seeded["cache"])


def test_items_inserted_from_the_agenda_alone_are_listed_by_their_agenda_numbers_and_none_is_a_heading(tmp_path):
    """Plan `birmingham-vote-linking-fixes`, M1: a meeting with no stored item, given its
    agenda's items by `plan_window(..., insert_empty=True)` and `apply_window`."""
    from docket.services.agenda_text import apply_window, plan_window
    from docket.services.vote_pilot import list_items

    _delete_cities()
    cache = tmp_path / "agendas"
    cache.mkdir()
    try:
        with db_cursor() as cur:
            meeting = _meeting(cur, _city(cur, SLUG), "985", date(2016, 6, 28))
        (cache / "985.txt").write_text(
            f"REGULAR MEETING OF THE COUNCIL\n{FINAL_PASSAGE}\nITEM 1.\n{_text(1)}{MAYOR}\n"
            f"{INTRODUCTION}\nCONSENT ITEM 2.\n{_text(2)}{MAYOR}\nITEM 3.\n{_text(3)}{MAYOR}\nADJOURNMENT\n")
        assert list_items(SLUG, SINCE, UNTIL, cache) == {"tuning": [], "held": [], "years": {}}

        plan = plan_window(SLUG, SINCE, UNTIL, cache, insert_empty=True)
        applied = apply_window(plan, tmp_path / "applied.jsonl", report=lambda line: None)
        assert applied["inserted"] == 3

        found = list_items(SLUG, SINCE, UNTIL, cache)
        assert found["held"] == []
        items = found["tuning"]
        assert [(i["printed_number"], i["marker"], i["is_consent"], i["position"]) for i in items] == [
            ("1", None, False, 1), ("2", None, True, 2), ("3", None, False, 3)]
        assert [i["description"] for i in items] == [_text(n) + MAYOR for n in (1, 2, 3)]
        assert [i["section"] for i in items] == [FINAL_PASSAGE, INTRODUCTION, INTRODUCTION]
        assert {(i["meeting_id"], i["clip"], i["class"]) for i in items} == {(meeting, "985", "tuning")}
        assert found["years"] == {2016: {
            "items": 3, "headings": 0, "full_text": 3, "with_section": 3, "consent": 1,
            "sections": {FINAL_PASSAGE: 1, INTRODUCTION: 2}, "meetings_no_text": 0}}
    finally:
        _delete_cities()


def _script(*argv) -> int:
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "scripts" / "vote_pilot.py"
    spec = importlib.util.spec_from_file_location("vote_pilot_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main([str(a) for a in argv])


def test_script_items_writes_the_two_files_and_prints_each_years_line(seeded, capsys):
    s = seeded
    assert _script("items", "--city", SLUG, "--since", "2010-01-01", "--until", "2016-12-31",
                   "--cache", s["cache"], "--out-dir", s["out"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "2010: items=6 headings left out=2 with full text=4 (66.7%) with a section=4 (66.7%) consent=2",
        f"2010: section {FINAL_PASSAGE}=1",
        f"2010: section {INTRODUCTION}=3",
        "2010: no section=2",
        "2010: meetings with no agenda text=0",
        "2016: items=4 headings left out=3 with full text=3 (75.0%) with a section=2 (50.0%) consent=1",
        f"2016: section {INTRODUCTION}=2",
        "2016: no section=2",
        "2016: meetings with no agenda text=2",
        f"wrote: {s['out'] / 'items-tuning.jsonl'} items=7",
        f"wrote: {s['out'] / 'items-held.jsonl'} items=3",
    ]
    tuning = [json.loads(line) for line in (s["out"] / "items-tuning.jsonl").read_text().splitlines()]
    held = [json.loads(line) for line in (s["out"] / "items-held.jsonl").read_text().splitlines()]
    assert tuning == _items(s)["tuning"] and held == _items(s)["held"]
    assert list(tuning[0]) == ["item_id", "meeting_id", "clip", "meeting_date", "class", "printed_number", "marker",
                               "is_consent", "section", "title", "description", "position"]
    assert {i["class"] for i in tuning} == {"tuning"} and {i["class"] for i in held} == {"held_out", "reserve"}
    # No line of either file is a heading.
    assert all(i["marker"] is not None or (i["description"] or "").strip() for i in tuning + held)


def test_script_items_twice_writes_the_same_files(seeded, capsys):
    s = seeded
    args = ("items", "--city", SLUG, "--since", "2010-01-01", "--until", "2016-12-31", "--cache", s["cache"],
            "--out-dir", s["out"])
    assert _script(*args) == 0
    first = [(s["out"] / name).read_bytes() for name in ("items-tuning.jsonl", "items-held.jsonl")]
    assert _script(*args) == 0
    assert [(s["out"] / name).read_bytes() for name in ("items-tuning.jsonl", "items-held.jsonl")] == first


def test_script_items_of_a_window_with_no_item_writes_two_empty_files(seeded, capsys):
    s = seeded
    assert _script("items", "--city", SLUG, "--since", "2000-01-01", "--until", "2000-12-31",
                   "--cache", s["cache"], "--out-dir", s["out"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"wrote: {s['out'] / 'items-tuning.jsonl'} items=0", f"wrote: {s['out'] / 'items-held.jsonl'} items=0"]
    assert (s["out"] / "items-tuning.jsonl").read_text() == "" and (s["out"] / "items-held.jsonl").read_text() == ""


def test_script_items_exits_2_for_an_unknown_city(seeded, capsys):
    s = seeded
    assert _script("items", "--city", "no_such_city", "--since", "2010-01-01", "--until", "2016-12-31",
                   "--cache", s["cache"], "--out-dir", s["out"]) == 2
    assert "no municipality with slug 'no_such_city'" in capsys.readouterr().err
    assert not s["out"].exists()


# --- `read`: the totals of the passage reader over cached minutes texts (M4) ---------------
#
# No database: the texts are files, `minutes-<clip>.txt`. The three whole minutes are the
# fixtures of tests/unit/test_vote_passage.py, which holds their readings vote by vote.

PILOT_MINUTES = Path(__file__).resolve().parents[1] / "fixtures" / "minutes" / "pilot"

THE_THREE = {
    "texts": 3, "votes": 29,
    "declared": 29, "declared_result": 29, "differs_from_count": 0,
    "opens_document": 23, "with_number": 19, "motion": 28, "caption": 20,
    "earlier_unit": 6, "no_unit": 0,
    "two_introductions": 0, "heading_differs": 1,
    "roles": {"adoption": 20, "unanimous_consent": 5, "amend": 0, "substitute": 0, "defer": 1,
              "reconsider": 0, "consent_block": 3, "procedural": 0, "unknown": 0},
    "units": 23, "units_with_more_votes": 6,
    "consent_failed_against_count": 0, "unread_tallies": 1,
    "passage_chars": {"under_600": 5, "600_to_1499": 8, "1500_to_4999": 11, "5000_and_over": 5, "median": 2054},
}

MEDIAN_OF_TWO = 1726      # clips 985 and 1602, 22 passages: the middle lengths are 1,726 and 2,054

_ANNOUNCED = "The vote was then announced by the City Clerk, whereupon the Presiding Officer\ndeclared "
_DOCUMENT = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
             "BE IT RESOLVED that the Mayor be authorized to sign.\n")
_CONSENT = ("The resolution was read by the City Clerk, whereupon Councilmember Abbott made a motion that\n"
            "unanimous consent be granted to adopt said resolution, and upon the roll being called, ")
_SAID = "Whereupon Councilmember Abbott made a motion that said resolution be adopted, and upon the roll being called, "

# A resolution laid on the table, then one document and three tallies: unanimous consent
# refused on one nay of five votes, the resolution then put all the same with nothing
# declared, and a motion to recess declared not adopted though three of five voted for it.
BUILT_MINUTES = (
    "REGULAR MEETING\n"
    + "The following resolution was introduced by Councilmember Tyson:\nRESOLUTION NO. 99-16\n"
    + "BE IT RESOLVED that the fee be waived.\nThe resolution was laid on the table.\n"
    + _DOCUMENT + _CONSENT
    + "the vote was as follows:\nAyes: Abbott, Austin, Hoyt, Parker\nNays: Tyson\n"
    + _ANNOUNCED + "the motion to give unanimous consent NOT granted.\n"
    + _SAID + "the vote was as follows:\nAyes: Abbott, Austin, Hoyt\nNays: Parker, Tyson\n"
    + "Councilmember Tyson made a motion to go into recess, and upon the roll being called, "
    + "the vote was as follows:\nAyes: Abbott, Austin, Hoyt\nNays: Parker, Tyson\n"
    + _ANNOUNCED + "the motion to go into recess NOT adopted.\n"
)

# A text no clerk wrote, for the arithmetic alone: unanimous consent declared granted where
# the nays outnumber the ayes. Its declared result differs from its count, and it is no
# unanimous-consent motion declared failed.
GRANTED_AGAINST_ITS_COUNT = (
    "REGULAR MEETING\n" + _DOCUMENT + _CONSENT
    + "the vote was as follows:\nAyes: Abbott\nNays: Parker, Tyson\n"
    + _ANNOUNCED + "the motion to give unanimous consent granted.\n"
)

BUILT = {
    "texts": 1, "votes": 3,
    "declared": 2, "declared_result": 2, "differs_from_count": 2,
    "opens_document": 1, "with_number": 1, "motion": 3, "caption": 1,
    "earlier_unit": 1, "no_unit": 1,
    "two_introductions": 1, "heading_differs": 0,
    # The vote with nothing declared is an adoption by its motion, `that said resolution be adopted`
    # (plan `birmingham-vote-linking-pilot-rematch`, M2).
    "roles": {"adoption": 1, "unanimous_consent": 1, "amend": 0, "substitute": 0, "defer": 0,
              "reconsider": 0, "consent_block": 0, "procedural": 1, "unknown": 0},
    "units": 1, "units_with_more_votes": 1,
    "consent_failed_against_count": 1, "unread_tallies": 0,
    "passage_chars": {"under_600": 3, "600_to_1499": 0, "1500_to_4999": 0, "5000_and_over": 0, "median": 136},
}


@pytest.fixture
def minutes_cache(tmp_path):
    cache = tmp_path / "minutes"
    cache.mkdir()
    for clip in ("478", "985", "1602"):
        (cache / f"minutes-{clip}.txt").write_bytes((PILOT_MINUTES / f"minutes-{clip}.txt").read_bytes())
    # What is no minutes text of a clip is not read.
    (cache / "notes.txt").write_text(BUILT_MINUTES)
    (cache / "minutes-985.pdf").write_text(BUILT_MINUTES)
    (cache / "minutes-draft.txt").write_text(BUILT_MINUTES)
    return cache


def test_read_texts_counts_the_readings_of_every_cached_minutes_text(minutes_cache):
    from docket.services.vote_pilot import read_texts

    assert read_texts(minutes_cache) == THE_THREE


def test_read_texts_reads_the_clips_named_and_no_other(minutes_cache):
    from docket.services.vote_pilot import read_texts

    one = read_texts(minutes_cache, ["478"])
    assert (one["texts"], one["votes"], one["with_number"], one["heading_differs"]) == (1, 7, 4, 1)
    assert one["roles"]["consent_block"] == 1 and one["unread_tallies"] == 0
    two = read_texts(minutes_cache, ["1602", "985"])
    assert (two["texts"], two["votes"], two["unread_tallies"]) == (2, 22, 1)
    # Of an even number of passages the median is the lower of the two middle lengths.
    assert two["passage_chars"]["median"] == MEDIAN_OF_TWO
    assert one["votes"] + two["votes"] == THE_THREE["votes"]


def test_read_texts_counts_a_number_no_introduced_document_gives(tmp_path):
    """Plan `birmingham-vote-linking-pilot-rematch`, M2: clip 992 holds a vote on the veto of a
    resolution of another meeting, whose number the motion names, and clip 944 two adoptions
    whose number is printed after `as amended as follows:`. Each has a number and holds it
    among its heading numbers, so the count of first and last headings reads it."""
    from docket.services.vote_pilot import read_texts

    for clip in ("992", "944"):
        (tmp_path / f"minutes-{clip}.txt").write_bytes((PILOT_MINUTES / f"minutes-{clip}.txt").read_bytes())
    totals = read_texts(tmp_path)
    assert (totals["texts"], totals["votes"]) == (2, 32)
    assert (totals["opens_document"], totals["with_number"], totals["heading_differs"]) == (21, 16, 0)
    assert (totals["earlier_unit"], totals["no_unit"]) == (11, 0)
    assert totals["roles"] == {"adoption": 19, "unanimous_consent": 4, "amend": 3, "substitute": 0, "defer": 2,
                               "reconsider": 2, "consent_block": 2, "procedural": 0, "unknown": 0}


def test_read_texts_counts_what_was_declared_against_the_count(tmp_path):
    from docket.services.vote_pilot import read_texts

    (tmp_path / "minutes-7.txt").write_text(BUILT_MINUTES)
    assert read_texts(tmp_path) == BUILT
    (tmp_path / "minutes-8.txt").write_text(GRANTED_AGAINST_ITS_COUNT)
    other = read_texts(tmp_path, ["8"])
    assert (other["votes"], other["differs_from_count"], other["consent_failed_against_count"]) == (1, 1, 0)
    assert other["roles"]["unanimous_consent"] == 1


def test_read_texts_of_an_empty_cache_counts_nothing(tmp_path):
    from docket.services.vote_pilot import read_texts

    found = read_texts(tmp_path)
    assert (found["texts"], found["votes"], found["units"]) == (0, 0, 0)
    assert found["passage_chars"]["median"] == 0 and set(found["roles"].values()) == {0}


def test_read_texts_refuses_a_clip_whose_text_is_not_cached(minutes_cache):
    from docket.services.vote_pilot import read_texts

    with pytest.raises(ValueError, match="no minutes text of clip 479"):
        read_texts(minutes_cache, ["478", "479"])


def test_read_texts_opens_no_database(minutes_cache, monkeypatch):
    from docket.services import vote_pilot

    def refuse(*args, **kwargs):
        raise AssertionError("read_texts opened a database")

    monkeypatch.setattr(vote_pilot, "db", refuse)
    assert vote_pilot.read_texts(minutes_cache, ["478"])["votes"] == 7


READ_LINES_OF_THE_THREE = [
    "texts=3 votes=29",
    "declared=29 declared result=29 differs from the count=0",
    "opens a document=23 with a number=19 motion=28 caption=20",
    "takes an earlier vote's unit=6 no unit=0",
    "two or more introductions=0 first and last heading differ=1",
    ("roles: adoption=20 amend=0 consent_block=3 defer=1 procedural=0 reconsider=0 substitute=0 "
     "unanimous_consent=5 unknown=0"),
    "units=23 with more than one vote=6",
    "unanimous consent declared failed though its count passes=0",
    "a tally inside the passage that was not read=1",
    "passage chars under 600=5 600 to 1499=8 1500 to 4999=11 5000 and over=5 median=2054",
]


def test_script_read_prints_the_totals(minutes_cache, capsys):
    assert _script("read", "--cache", minutes_cache) == 0
    assert capsys.readouterr().out.splitlines() == READ_LINES_OF_THE_THREE
    assert _script("read", "--cache", minutes_cache, "--clip", "478", "--clip", "985") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "texts=2 votes=15" and len(lines) == 10


def test_script_read_prints_what_was_declared_against_the_count(tmp_path, capsys):
    (tmp_path / "minutes-7.txt").write_text(BUILT_MINUTES)
    assert _script("read", "--cache", tmp_path) == 0
    assert capsys.readouterr().out.splitlines() == [
        "texts=1 votes=3",
        "declared=2 declared result=2 differs from the count=2",
        "opens a document=1 with a number=1 motion=3 caption=1",
        "takes an earlier vote's unit=1 no unit=1",
        "two or more introductions=1 first and last heading differ=0",
        ("roles: adoption=1 amend=0 consent_block=0 defer=0 procedural=1 reconsider=0 substitute=0 "
         "unanimous_consent=1 unknown=0"),
        "units=1 with more than one vote=1",
        "unanimous consent declared failed though its count passes=1",
        "a tally inside the passage that was not read=0",
        "passage chars under 600=3 600 to 1499=0 1500 to 4999=0 5000 and over=0 median=136",
    ]


def test_script_read_exits_2_for_a_clip_whose_text_is_not_cached(minutes_cache, capsys):
    assert _script("read", "--cache", minutes_cache, "--clip", "479") == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "no minutes text of clip 479" in captured.err


# --- `passages`: every stored minutes vote paired with the vote its minutes print (M5) -----
#
# The minutes are files, `minutes-<clip>.txt`; the votes are stored under this file's city.
# Clip 478's text is the fixture, whose readings tests/unit/test_vote_passage.py holds vote
# by vote; the other texts are built here. Clips 444, 447, 448, 451, 453, 454, 455, 457 and
# 688 are `tuning` by the arithmetic of their ids, 443 and 952 `held_out`, 441 and 953 `reserve`.

NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"
EIGHT = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales"
_MOVED = ("The resolution was read by the City Clerk, whereupon Councilmember Abbott moved its adoption, which motion\n"
          "was seconded by Councilmember Tyson, and upon the roll being called, the vote was as follows:\n")
_BLOCK_INTRODUCED = ("The following resolutions and ordinances designated as Consent Agenda items were introduced by "
                     "Councilmember Abbott:\n")
_INTRODUCED = "The following resolution was introduced by Councilmember Abbott:\n"


def _sections(number: str) -> str:
    """The body of a document: more than a stored vote's window of 1,500 characters, as minutes
    are, and its own number in every line, so that no two votes share a stored text."""
    return "".join(
        f"Section {i}. The Mayor is authorized to execute paving agreement {number} as presented.\n"
        for i in range(1, 27))


def _printed(number: str, *, ayes: str = NINE, nays: str = "None", declared: str | None = "the resolution adopted",
             merged: bool = False, opens: bool = True, block: bool = False) -> str:
    """One vote as the minutes print it: its document, the motion, the tally and the declaration.

    `merged` prints the `Nays:` label at the end of the `Ayes:` line, which the reading before
    the tally rule ran past; `opens` False prints the second motion of a pair and no document;
    `block` introduces the document as the consent agenda's.
    """
    document = ((_BLOCK_INTRODUCED if block else _INTRODUCED) + f"RESOLUTION NO. {number}\n"
                f"BE IT RESOLVED that agreement {number} be signed.\n" + _sections(number) + _MOVED)
    if not opens:
        document = _SAID + "the vote was as follows:\n"
    tally = f"Ayes: {ayes} Nays:\n{nays}\n" if merged else f"Ayes: {ayes}\nNays: {nays}\n"
    return document + tally + (_ANNOUNCED + declared + ".\n" if declared else "")


_CONSENT_ADOPTED = "the motion to give unanimous consent for adoption of said resolution adopted"
# Clip 688: a vote, then a merged tally, then a pair whose first vote nobody stored.
MINUTES_688 = (
    "REGULAR MEETING\n" + _printed("1000-16") + _printed("1001-16", merged=True)
    + _printed("1002-16", declared=_CONSENT_ADOPTED) + _printed("-", opens=False))
# Clip 447: a vote stored twice; a resolution declared not adopted though nine voted for it; a
# consent agenda of one short document; unanimous consent refused on one nay of nine votes.
MINUTES_447 = (
    "REGULAR MEETING\n" + _printed("2001-16") + _printed("2002-16", declared="the resolution NOT adopted")
    + _printed("2003-16", block=True, declared="said resolutions and ordinances adopted")
    + _printed("2004-16", ayes=EIGHT, nays="Tyson", declared="the motion to give unanimous consent NOT granted"))
# Clips 453, 454 and 444, of three days, were stored from one text.
MINUTES_TWINS = "REGULAR MEETING\n" + _printed("3001-10") + _printed("3002-10")
# Clip 952, held out: a resolution and a motion to amend it.
MINUTES_952 = ("REGULAR MEETING\n" + _printed("4001-16")
               + _printed("4002-16", declared="the motion to amend the resolution adopted"))
# Clip 953, reserve: one tally and nothing declared after it.
MINUTES_953 = "REGULAR MEETING\n" + _printed("5001-16", declared=None)
MINUTES_448 = "REGULAR MEETING\n" + _printed("6001-10")
# Clip 457: one passage three times over, so that the first two votes share a stored text.
MINUTES_457 = "REGULAR MEETING\n" + _printed("7001-16") * 3
# Clips 441 and 443, held, of two days, were stored from one text.
MINUTES_HELD_TWINS = "REGULAR MEETING\n" + _printed("8001-16")
NOWHERE = "the vote was as follows:\nAyes: Abbott\nNays: None\nThese words are in no minutes text."


def _vote_meeting(cur, city_id: int, clip: str, day: date, *, link: bool = True) -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url,
                                 minutes_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
        (city_id, clip, day, f"http://city.invalid/MinutesViewer.php?clip_id={clip}" if link else None),
    )
    return cur.fetchone()["id"]


def _store(cur, meeting_id: int, external_id: str, vote, *, source: str = "minutes_text", raw_text=None,
           result=None, number="as read") -> int:
    """A parsed vote stored as ingest stores it; `raw_text`, `result` and `number` say otherwise."""
    cur.execute(
        """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                              needs_review, raw_text, match_context, resolution_number, video_timestamp)
           VALUES (%s, %s, %s, %s, %s, %s, %s, 'high', FALSE, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, external_id, source, result or vote.result, len(vote.ayes), len(vote.nays),
         len(vote.abstentions), raw_text if raw_text is not None else vote.raw_text, vote.context[-200:],
         vote.resolution_number if number == "as read" else number,
         float(next(_serial)) if source == "video_ocr" else None),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id: int, item_id: int, *, active: bool = True) -> None:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, is_active)
           VALUES (%s, %s, 'explicit', 'text_similarity', 0.9, %s)""",
        (vote_id, item_id, active),
    )


@pytest.fixture
def votes_seeded(tmp_path):
    """Meetings with minutes votes, each in one of the states `plan_passages` gives a meeting
    or a vote, and votes that are not this window's or this city's."""
    from docket.analysis.minutes_parser import parse_minutes, votes_as_first_read

    _delete_cities()
    cache = tmp_path / "minutes"
    cache.mkdir()
    s: dict = {"cache": cache, "out": tmp_path / "out"}

    def cached(clip: str, text: str) -> list:
        (cache / f"minutes-{clip}.txt").write_text(text, encoding="utf-8")
        return parse_minutes(text).votes

    with db_cursor() as cur:
        city = _city(cur, SLUG)

        # Clip 478, tuning, 2010: the fixture's seven votes, stored as ingest stores them.
        a = s["a"] = _vote_meeting(cur, city, "478", date(2010, 8, 24))
        fixture = (PILOT_MINUTES / "minutes-478.txt").read_text(encoding="utf-8")
        votes_478 = cached("478", fixture)
        s["a_votes"] = [_store(cur, a, f"478-vote-{n}", vote) for n, vote in enumerate(votes_478, 1)]
        s["a_item"], s["a_item_2"] = _row(cur, a, f"ITEM 1.\n{_text(1)}"), _row(cur, a, f"ITEM 2.\n{_text(2)}")
        _link(cur, s["a_votes"][0], s["a_item_2"])
        _link(cur, s["a_votes"][0], s["a_item"])
        _link(cur, s["a_votes"][1], s["a_item"], active=False)

        # Clip 688, tuning, 2016. Stored: the first vote; the merged block as the first reading
        # read it, its white space not the minutes'; the fourth vote, which opens no document,
        # under the place the first reading gave it and with the number of its pair's; a row
        # whose words no minutes hold. The third vote was never stored.
        b = s["b"] = _vote_meeting(cur, city, "688", date(2016, 3, 1))
        votes_688, first_688 = cached("688", MINUTES_688), votes_as_first_read(MINUTES_688)
        merged = next(vote for vote in first_688 if "1001-16" in vote.raw_text and "1002-16" in vote.raw_text)
        assert merged.raw_text not in [vote.raw_text for vote in votes_688]       # the seed is a merged block
        s["b_first"] = _store(cur, b, "688-vote-1", votes_688[0])
        s["b_merged"] = _store(cur, b, "688-vote-2", merged, raw_text=merged.raw_text.replace("\n", " \n"))
        s["b_fourth"] = _store(cur, b, "688-vote-3", votes_688[3], number="1002-16")
        s["b_nowhere"] = _store(cur, b, "688-vote-4", votes_688[3], raw_text=NOWHERE)
        # A video vote that holds the words of a minutes vote of another day is nobody's twin.
        s["b_video"] = _store(cur, b, "688-ocr-1", votes_478[1], source="video_ocr")

        # Clip 447, tuning, 2016. The first vote stored twice; the second declared not adopted,
        # stored with another vote's number; the consent agenda's; unanimous consent refused.
        c = s["c"] = _vote_meeting(cur, city, "447", date(2016, 5, 10))
        votes_447 = cached("447", MINUTES_447)
        s["c_first"] = _store(cur, c, "447-vote-1", votes_447[0])
        s["c_again"] = _store(cur, c, "447-vote-7", votes_447[0])
        s["c_second"] = _store(cur, c, "447-vote-2", votes_447[1], number="9999-16")
        s["c_block"] = _store(cur, c, "447-vote-3", votes_447[2])
        s["c_refused"] = _store(cur, c, "447-vote-4", votes_447[3])
        # Clip 455, of the same day, holds the second vote word for word, and its minutes were
        # never fetched: two clips of one day share nothing that keeps either from being read.
        s["e"] = _vote_meeting(cur, city, "455", date(2016, 5, 10))
        s["e_vote"] = _store(cur, s["e"], "455-vote-1", votes_447[1])

        # Clip 457, tuning, 2016: one row, stored under no place, whose text two printed votes hold.
        g = s["g"] = _vote_meeting(cur, city, "457", date(2016, 6, 7))
        votes_457 = cached("457", MINUTES_457)
        assert votes_457[0].raw_text == votes_457[1].raw_text != votes_457[2].raw_text
        s["g_vote"] = _store(cur, g, "457-recount", votes_457[0])

        # Clips 453 and 454, tuning, two days of 2010 stored from one text; clip 444, a third
        # day, holds one of the votes too, and its minutes were never fetched.
        votes_twins = cached("453", MINUTES_TWINS)
        cached("454", MINUTES_TWINS)
        d1 = s["d1"] = _vote_meeting(cur, city, "453", date(2010, 3, 23))
        d2 = s["d2"] = _vote_meeting(cur, city, "454", date(2010, 3, 30))
        s["d_votes"] = [_store(cur, meeting, f"{clip}-vote-{n}", vote)
                        for meeting, clip in ((d1, "453"), (d2, "454")) for n, vote in enumerate(votes_twins, 1)]
        s["d3"] = _vote_meeting(cur, city, "444", date(2010, 4, 6))
        s["d3_vote"] = _store(cur, s["d3"], "444-vote-1", votes_twins[0])

        # Clip 448, tuning, 2010: its minutes are cached and the meeting has no minutes link.
        # Clip 451 has neither a link nor a cached text.
        s["f"] = _vote_meeting(cur, city, "448", date(2010, 2, 16), link=False)
        votes_448 = cached("448", MINUTES_448)
        s["f_vote"] = _store(cur, s["f"], "448-vote-1", votes_448[0])
        s["f2_vote"] = _store(cur, _vote_meeting(cur, city, "451", date(2010, 2, 23), link=False), "451-vote-1",
                              votes_448[0], raw_text=NOWHERE + " Neither.")

        # Clip 952, held out, 2016: one vote stored with a result its declaration does not give,
        # the motion to amend, stored with no number, and a row found nowhere.
        h = s["h"] = _vote_meeting(cur, city, "952", date(2016, 4, 12))
        votes_952 = cached("952", MINUTES_952)
        s["h_first"] = _store(cur, h, "952-vote-1", votes_952[0], result="failed")
        s["h_second"] = _store(cur, h, "952-vote-2", votes_952[1], number=None)
        s["h_nowhere"] = _store(cur, h, "952-vote-3", votes_952[1], raw_text=NOWHERE + " Again.")
        # Clip 953, reserve, 2016.
        r = s["r"] = _vote_meeting(cur, city, "953", date(2016, 4, 19))
        s["r_vote"] = _store(cur, r, "953-vote-1", cached("953", MINUTES_953)[0])
        # Clips 441 (reserve) and 443 (held out), two days of 2016 stored from one text.
        held_twin = cached("441", MINUTES_HELD_TWINS)[0]
        cached("443", MINUTES_HELD_TWINS)
        s["t_votes"] = [
            _store(cur, _vote_meeting(cur, city, "441", date(2016, 7, 5)), "441-vote-1", held_twin),
            _store(cur, _vote_meeting(cur, city, "443", date(2016, 7, 12)), "443-vote-1", held_twin)]

        # Not this window's or this city's: a meeting before the window and one after it, an
        # upcoming row, and another city's meeting of another day that holds a vote of clip
        # 478 word for word.
        _store(cur, _vote_meeting(cur, city, "437", date(2009, 12, 29)), "437-vote-1", votes_478[0],
               raw_text=NOWHERE + " Earlier.")
        _store(cur, _vote_meeting(cur, city, "1602", date(2022, 10, 25)), "1602-vote-1", votes_478[0],
               raw_text=NOWHERE + " Later.")
        _store(cur, _vote_meeting(cur, city, "event-9", date(2016, 5, 3)), "event-9-vote-1", votes_478[0],
               raw_text=NOWHERE + " Upcoming.")
        other = _vote_meeting(cur, _city(cur, OTHER_SLUG), "478", date(2010, 9, 7))
        _store(cur, other, "478-vote-1", votes_478[0])
    yield s
    _delete_cities()


def _plan(s: dict, clips=None) -> dict:
    from docket.services.vote_pilot import plan_passages

    return plan_passages(SLUG, SINCE, UNTIL, s["cache"], clips)


def test_the_classes_of_the_clips_the_votes_are_seeded_under():
    from docket.services.pilot_snapshot import meeting_class

    assert {meeting_class(c) for c in ("444", "447", "448", "451", "453", "454", "455", "457", "478", "688")} == {
        "tuning"}
    assert [meeting_class(c) for c in ("952", "443", "953", "441")] == ["held_out", "held_out", "reserve", "reserve"]


def test_every_vote_of_the_fixture_minutes_is_paired_by_its_text(votes_seeded):
    s = votes_seeded
    lines = [line for line in _plan(s)["tuning"] if line["clip"] == "478"]
    assert [line["vote_id"] for line in lines] == s["a_votes"]
    assert {line["paired"] for line in lines} == {"by its text"}
    assert [line["index"] for line in lines] == list(range(7))
    # The reading is the reader's: the roles, the numbers and the units of the fixture.
    assert [line["role"] for line in lines] == [
        "unanimous_consent", "adoption", "consent_block", "adoption", "adoption", "unanimous_consent", "adoption"]
    assert [line["number"] for line in lines] == ["1264-10", None, None, "10-111", "10-112", "1286-10", None]
    assert [line["unit"] for line in lines] == [0, 0, 2, 3, 4, 5, 5]
    # The second vote of each pair names the stored vote that opened its document.
    v = s["a_votes"]
    assert [line["unit_vote_id"] for line in lines] == [v[0], v[0], v[2], v[3], v[4], v[5], v[5]]


def test_a_line_holds_the_stored_row_the_reading_and_the_minutes_own_words(votes_seeded):
    import hashlib

    from docket.analysis.minutes_parser import parse_minutes
    from docket.analysis.vote_passage import read_passages

    s = votes_seeded
    fixture = (PILOT_MINUTES / "minutes-478.txt").read_text(encoding="utf-8")
    parsed, passages = parse_minutes(fixture).votes, read_passages(fixture)
    plan = _plan(s)
    lines = [line for line in plan["tuning"] if line["clip"] == "478"]
    first = lines[0]
    assert list(first) == [
        "vote_id", "meeting_id", "clip", "meeting_date", "class", "paired", "raw_text_md5", "result",
        "resolution_number", "yeas", "nays", "abstentions",
        "index", "span_start", "start", "end", "declared_end", "text", "opens_document", "introductions",
        "unread_tallies", "heading_numbers", "number", "caption", "motion_text", "declared_text", "declared_result",
        "role", "unit", "unit_vote_id", "passage_chars", "tally", "after_tally", "minutes_url", "item_ids"]
    assert (first["meeting_id"], first["meeting_date"], first["class"]) == (s["a"], "2010-08-24", "tuning")
    assert first["raw_text_md5"] == hashlib.md5(parsed[0].raw_text.encode("utf-8")).hexdigest()
    assert (first["result"], first["yeas"], first["nays"], first["abstentions"]) == (
        "passed", len(parsed[0].ayes), 0, 0)
    assert first["resolution_number"] == parsed[0].resolution_number == "1264-10"
    assert first["minutes_url"] == "http://city.invalid/MinutesViewer.php?clip_id=478"
    # The active links' items, in the order of their ids; an inactive link is not named.
    assert first["item_ids"] == [s["a_item"], s["a_item_2"]] and lines[1]["item_ids"] == []
    for line, vote, passage in zip(lines, parsed, passages):
        for name in ("span_start", "start", "end", "declared_end", "opens_document", "introductions",
                     "unread_tallies", "number", "caption", "motion_text", "declared_text", "declared_result",
                     "role", "unit"):
            assert line[name] == getattr(passage, name), name
        assert line["heading_numbers"] == list(passage.heading_numbers)
        assert line["passage_chars"] == len(passage.text)
        assert line["tally"] == fixture[vote.tally_start:vote.block_end].strip()
        assert line["tally"].startswith("Ayes:") and "Nays:" in line["tally"]
        assert line["after_tally"] == fixture[vote.block_end:vote.block_end + 400]
    assert "Presiding Officer" in first["after_tally"]
    # A passage is written whole, however long; the consent agenda's is its first and its last
    # 3,000 characters, and a consent agenda's of fewer than 6,000 is whole too.
    assert lines[0]["text"] == passages[0].text
    assert lines[4]["text"] == passages[4].text and len(passages[4].text) > 6000
    block = passages[2].text
    assert len(block) > 6000
    assert lines[2]["text"] == block[:3000] + "\n[...]\n" + block[-3000:]
    assert lines[2]["passage_chars"] == len(block)
    short = next(line for line in plan["tuning"] if line["vote_id"] == s["c_block"])
    assert short["role"] == "consent_block" and "[...]" not in short["text"]
    assert short["text"] == read_passages(MINUTES_447)[2].text and 2000 < len(short["text"]) < 6000
    # The stored text's md5 is of the text as stored, not as it was compared.
    merged = next(line for line in plan["tuning"] if line["vote_id"] == s["b_merged"])
    with db_cursor() as cur:
        cur.execute("SELECT md5(raw_text) AS md5 FROM votes WHERE id = %s", (s["b_merged"],))
        assert merged["raw_text_md5"] == cur.fetchone()["md5"]


def test_a_merged_block_is_paired_by_the_first_reading_and_a_text_found_nowhere_is_not_found(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    lines = {line["vote_id"]: line for line in plan["tuning"]}
    assert (lines[s["b_first"]]["paired"], lines[s["b_first"]]["index"]) == ("by its text", 0)
    merged = lines[s["b_merged"]]
    # The merged block is the tally-rule vote at its own `Ayes:` label, the second the minutes
    # print, though its stored white space is not the minutes'.
    assert (merged["paired"], merged["index"], merged["number"], merged["role"]) == (
        "by the first reading", 1, "1001-16", "adoption")
    # The number stored for it is the number of the vote its block ran on to.
    assert merged["resolution_number"] == "1002-16"
    # The fourth vote, stored under the place the first reading gave it, is found by its text.
    fourth = lines[s["b_fourth"]]
    assert (fourth["paired"], fourth["index"], fourth["opens_document"], fourth["unit"]) == ("by its text", 3, False, 2)
    # Its document was opened by a vote no stored row is paired with.
    assert fourth["unit_vote_id"] is None and merged["unit_vote_id"] == s["b_merged"]
    assert s["b_nowhere"] not in lines and s["b_video"] not in lines
    assert {"kind": "not found in the minutes", "vote_id": s["b_nowhere"], "meeting_date": "2016-03-01",
            "clip": "688"} in plan["listed"]


def test_a_stored_text_that_two_printed_votes_hold_is_not_found(votes_seeded):
    s = votes_seeded
    plan = _plan(s, ["457"])
    assert plan["tuning"] == [] and plan["all"]["not_found"] == 1 and plan["all"]["printed_not_stored"] == 3
    assert plan["listed"] == [{"kind": "not found in the minutes", "vote_id": s["g_vote"],
                               "meeting_date": "2016-06-07", "clip": "457"}]


def test_two_stored_votes_paired_with_one_printed_vote_are_listed_and_not_read(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    of_447 = [line["vote_id"] for line in plan["tuning"] if line["clip"] == "447"]
    assert of_447 == [s["c_second"], s["c_block"], s["c_refused"]]
    assert [v["vote_id"] for v in plan["listed"] if v["kind"] == "paired twice"] == [s["c_first"], s["c_again"]]
    # A printed vote that two stored votes are paired with is not `printed and not stored`.
    assert _plan(s, ["447"])["all"]["printed_not_stored"] == 0


def test_meetings_of_two_days_stored_from_one_text_share_their_minutes_and_are_not_read(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    listed = {line["vote_id"] for line in plan["tuning"] + plan["held"]}
    assert not listed & {*s["d_votes"], s["d3_vote"], *s["t_votes"]}
    # Each names the first of the days that hold its votes; clip 444, whose minutes were never
    # fetched, is `minutes not fetched` and not listed here.
    assert plan["shares"] == [
        {"clip": "453", "meeting_date": "2010-03-23", "with": "454", "votes": 2},
        {"clip": "454", "meeting_date": "2010-03-30", "with": "453", "votes": 2},
    ]
    # Two clips of one day, another city's meeting and a video vote make no twin: clips 447,
    # 478 and 688 are read.
    assert {line["clip"] for line in plan["tuning"]} == {"447", "478", "688"}
    # The held meetings that share their minutes are counted and not named.
    assert plan["held_counts"]["shares"] == 2
    assert (plan["years"][2016]["shares"], plan["years"][2016]["votes_shares"]) == (2, 2)


def test_a_meeting_with_no_minutes_link_or_no_cached_text_is_counted_and_not_read(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    listed = {line["vote_id"] for line in plan["tuning"] + plan["held"]}
    assert not listed & {s["f_vote"], s["f2_vote"], s["e_vote"], s["d3_vote"]}
    # With neither a link nor a text a meeting has no minutes link; a text that was never
    # fetched comes before the minutes it would share.
    assert (plan["years"][2010]["no_minutes_link"], plan["years"][2010]["votes_no_minutes_link"]) == (2, 2)
    assert (plan["years"][2010]["not_fetched"], plan["years"][2010]["votes_not_fetched"]) == (1, 1)
    assert (plan["years"][2016]["not_fetched"], plan["years"][2016]["votes_not_fetched"]) == (1, 1)


def test_a_held_meetings_votes_are_in_the_held_list_and_named_in_no_listing(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    assert [(line["vote_id"], line["class"]) for line in plan["held"]] == [
        (s["h_first"], "held_out"), (s["h_second"], "held_out"), (s["r_vote"], "reserve")]
    assert {line["class"] for line in plan["tuning"]} == {"tuning"}
    held_ids = {s["h_first"], s["h_second"], s["h_nowhere"], s["r_vote"], *s["t_votes"]}
    assert not held_ids & {v["vote_id"] for v in plan["listed"]}
    assert not {"441", "443", "952", "953"} & ({v["clip"] for v in plan["listed"]} | {m["clip"] for m in plan["shares"]})
    # They are counted: one declared result that is not the stored one, one vote not found,
    # two meetings that share their minutes.
    assert plan["held_counts"] == {"result differs": 1, "not found in the minutes": 1, "paired twice": 0, "shares": 2}
    by_id = {line["vote_id"]: line for line in plan["held"]}
    assert (by_id[s["h_second"]]["role"], by_id[s["h_second"]]["declared_result"]) == ("amend", "passed")
    # Nothing was declared after the reserve meeting's one tally: no result is compared, and
    # the role is its motion's.
    assert (by_id[s["r_vote"]]["role"], by_id[s["r_vote"]]["declared_text"], by_id[s["r_vote"]]["number"]) == (
        "adoption", None, "5001-16")


def test_a_declared_result_that_is_not_the_stored_one_is_listed_for_a_tuning_meeting(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    assert [v for v in plan["listed"] if v["kind"] == "result differs"] == [
        {"kind": "result differs", "vote_id": s["c_second"], "meeting_date": "2016-05-10", "clip": "447",
         "result": "passed", "yeas": 9, "nays": 0, "declared_text": "the resolution NOT adopted"},
        {"kind": "result differs", "vote_id": s["c_refused"], "meeting_date": "2016-05-10", "clip": "447",
         "result": "passed", "yeas": 8, "nays": 1, "declared_text": "the motion to give unanimous consent NOT granted"},
    ]


YEAR_2010 = {
    "meetings": 6, "minutes_read": 1, "no_minutes_link": 2, "not_fetched": 1, "shares": 2, "minutes_votes": 14,
    "by_text": 7, "by_first_reading": 0, "not_found": 0, "paired_twice": 0, "votes_no_minutes_link": 2,
    "votes_not_fetched": 1, "votes_shares": 4, "printed_not_stored": 0, "video_votes": 0, "declared": 7,
    "declared_result": 7, "same_as_stored": 7, "differs": 0, "opens_document": 5, "earlier_unit": 2, "no_unit": 0,
    "two_introductions": 0, "unit_stored": 7, "with_number": 4, "number_same": 3, "number_differs": 1,
    "stored_not_read": 1, "read_not_stored": 0, "number_neither": 2, "heading_differs": 1, "motion": 7, "caption": 4,
    "consent_failed_against_count": 0, "unread_tallies": 0,
}
YEAR_2016 = {
    "meetings": 8, "minutes_read": 5, "no_minutes_link": 0, "not_fetched": 1, "shares": 2, "minutes_votes": 17,
    "by_text": 8, "by_first_reading": 1, "not_found": 3, "paired_twice": 2, "votes_no_minutes_link": 0,
    "votes_not_fetched": 1, "votes_shares": 2, "printed_not_stored": 4, "video_votes": 1, "declared": 8,
    "declared_result": 8, "same_as_stored": 5, "differs": 3, "opens_document": 8, "earlier_unit": 1, "no_unit": 0,
    "two_introductions": 0, "unit_stored": 8, "with_number": 7, "number_same": 4, "number_differs": 2,
    "stored_not_read": 2, "read_not_stored": 1, "number_neither": 0, "heading_differs": 0, "motion": 9, "caption": 7,
    "consent_failed_against_count": 1, "unread_tallies": 0,
}
ROLES_2010 = {"adoption": 4, "unanimous_consent": 2, "amend": 0, "substitute": 0, "defer": 0, "reconsider": 0,
              "consent_block": 1, "procedural": 0, "unknown": 0}
ROLES_2016 = {"adoption": 6, "unanimous_consent": 1, "amend": 1, "substitute": 0, "defer": 0, "reconsider": 0,
              "consent_block": 1, "procedural": 0, "unknown": 0}
PAIRED = 16        # 7 of clip 478, 3 of clip 688, 3 of clip 447, 2 of clip 952, 1 of clip 953


def test_the_years_figures_of_the_passages(votes_seeded):
    plan = _plan(votes_seeded)
    assert sorted(plan["years"]) == [2010, 2016]
    for year, expected in ((2010, YEAR_2010), (2016, YEAR_2016)):
        found = plan["years"][year]
        assert {key: found[key] for key in expected} == expected, year
    assert plan["years"][2010]["roles"] == ROLES_2010 and plan["years"][2016]["roles"] == ROLES_2016
    # `all` is the two years' sum, and its median the median of every passage's length.
    total = plan["all"]
    assert {key: total[key] for key in YEAR_2010} == {key: YEAR_2010[key] + YEAR_2016[key] for key in YEAR_2010}
    assert total["roles"] == {role: ROLES_2010[role] + ROLES_2016[role] for role in ROLES_2010}
    lengths = sorted(line["passage_chars"] for line in plan["tuning"] + plan["held"])
    assert len(lengths) == PAIRED and total["passage_chars"]["median"] == lengths[PAIRED // 2 - 1]
    assert sum(v for k, v in total["passage_chars"].items() if k != "median") == PAIRED
    assert plan["years"][2010]["passage_chars"] == {
        "under_600": 2, "600_to_1499": 1, "1500_to_4999": 2, "5000_and_over": 2, "median": 2095}
    # The bytes of the stored texts paired and of the passages as written, the consent agenda's cut.
    lines = [line for line in plan["tuning"] if line["clip"] == "478"]
    assert plan["years"][2010]["passage_bytes"] == sum(len(line["text"].encode("utf-8")) for line in lines)
    assert plan["years"][2010]["passage_bytes"] < sum(line["passage_chars"] for line in lines) - 40000
    with db_cursor() as cur:
        cur.execute("SELECT sum(octet_length(raw_text)) AS n FROM votes WHERE id = ANY(%s)", (votes_seeded["a_votes"],))
        assert plan["years"][2010]["raw_text_bytes"] == cur.fetchone()["n"]


def test_in_each_year_the_minutes_votes_are_paired_not_found_paired_twice_or_not_read(votes_seeded):
    plan = _plan(votes_seeded)
    for counts in [*plan["years"].values(), plan["all"]]:
        not_read = counts["votes_no_minutes_link"] + counts["votes_not_fetched"] + counts["votes_shares"]
        paired = counts["by_text"] + counts["by_first_reading"]
        assert paired + counts["not_found"] + counts["paired_twice"] + not_read == counts["minutes_votes"]
        assert counts["meetings"] == (counts["minutes_read"] + counts["no_minutes_link"] + counts["not_fetched"]
                                      + counts["shares"])
        # Every paired vote is counted once in each comparison.
        assert counts["same_as_stored"] + counts["differs"] == counts["declared_result"]
        assert (counts["number_same"] + counts["number_differs"] + counts["stored_not_read"]
                + counts["read_not_stored"] + counts["number_neither"]) == paired == sum(counts["roles"].values())
        assert counts["opens_document"] + counts["earlier_unit"] + counts["no_unit"] >= paired
    assert len(plan["tuning"]) + len(plan["held"]) == plan["all"]["by_text"] + plan["all"]["by_first_reading"] == PAIRED


def test_passages_of_the_clips_named_alone(votes_seeded):
    s = votes_seeded
    plan = _plan(s, ["688", "952", "453"])
    assert {line["clip"] for line in plan["tuning"]} == {"688"} and {line["clip"] for line in plan["held"]} == {"952"}
    assert plan["all"]["meetings"] == 3 and plan["all"]["minutes_votes"] == 9
    # A meeting named still shares its minutes with one that is not.
    assert plan["shares"] == [{"clip": "453", "meeting_date": "2010-03-23", "with": "454", "votes": 2}]
    assert plan["all"]["video_votes"] == 1


def test_passages_are_read_in_a_read_only_transaction_and_nothing_is_written(votes_seeded, monkeypatch):
    from psycopg2.extras import RealDictCursor

    from docket.services import vote_pilot

    def checksums() -> list:
        with db_cursor() as cur:
            sums = []
            for table in ("meetings", "agenda_items", "votes", "member_votes", "vote_agenda_items"):
                cur.execute(f"SELECT count(*) AS n, md5(coalesce(string_agg(t::text, '|' ORDER BY t.id), '')) AS h "
                            f"FROM {table} t")
                sums.append(dict(cur.fetchone()))
            cur.execute("SELECT count(*) AS n FROM pg_class WHERE relnamespace = 'public'::regnamespace")
            return [*sums, cur.fetchone()["n"]]

    before = checksums()
    made: list[str] = []

    class Recording(RealDictCursor):
        def execute(self, query, vars=None):
            made.append(query if isinstance(query, str) else query.decode())
            return super().execute(query, vars)

    monkeypatch.setattr(vote_pilot.psycopg2.extras, "RealDictCursor", Recording)
    assert len(_plan(votes_seeded)["tuning"]) == 13
    statements = [" ".join(statement.split()) for statement in made]
    assert statements[0] == "SET TRANSACTION READ ONLY"
    assert all(statement.startswith("SELECT") for statement in statements[1:]) and len(statements) == 6
    assert checksums() == before


def test_passages_of_an_unknown_city_is_a_value_error(votes_seeded):
    from docket.services.vote_pilot import plan_passages

    with pytest.raises(ValueError, match="no municipality with slug 'no_such_city'"):
        plan_passages("no_such_city", SINCE, UNTIL, votes_seeded["cache"])


PASSAGES_ARGS = ("passages", "--city", SLUG, "--since", "2010-01-01", "--until", "2016-12-31")


def test_script_passages_prints_each_years_lines_and_the_tuning_meetings_lists(votes_seeded, capsys):
    s = votes_seeded
    assert _script(*PASSAGES_ARGS, "--cache", s["cache"], "--out-dir", s["out"]) == 0
    lines = capsys.readouterr().out.splitlines()
    years = _plan(s)
    bytes_of = {label: (counts["raw_text_bytes"], counts["passage_bytes"])
                for label, counts in (("2010", years["years"][2010]), ("2016", years["years"][2016]),
                                      ("all", years["all"]))}
    assert lines[:36] == [
        "2010: meetings=6 minutes read=1 no minutes link=2 minutes not fetched=1 shares its minutes=2",
        ("2010: minutes votes=14 paired=7 (by its text=7, by the first reading=0) not found=0 paired twice=0 "
         "not read=7 | printed and not stored=0 | video votes=0"),
        "2010: not read: no minutes link=2 minutes not fetched=1 shares its minutes=4",
        "2010: declared=7 declared result=7 same as stored=7 differs=0",
        "2010: opens a document=5 takes an earlier vote's unit=2 no unit=0 two or more introductions=0",
        ("2010: a unit that is a stored vote=7 unanimous consent declared failed though its count passes=0 a "
         "tally inside the passage that was not read=0"),
        ("2010: with a number=4 stored number the same=3 differs=1 stored and not read=1 read and not "
         "stored=0 neither=2 | first and last heading differ=1"),
        "2010: motion=7 caption=4",
        ("2010: roles: adoption=4 amend=0 consent_block=1 defer=0 procedural=0 reconsider=0 substitute=0 "
         "unanimous_consent=2 unknown=0"),
        "2010: passage chars under 600=2 600 to 1499=1 1500 to 4999=2 5000 and over=2 median=2095",
        (f"2010: bytes: stored raw_text={bytes_of['2010'][0]} passages={bytes_of['2010'][1]} "
        "(consent passages cut to 6000)"),
        ("2010: shares: paired 100.0% of the votes of minutes read, declared 100.0% of the paired, unknown "
         "0.0% of the paired"),
        "2016: meetings=8 minutes read=5 no minutes link=0 minutes not fetched=1 shares its minutes=2",
        ("2016: minutes votes=17 paired=9 (by its text=8, by the first reading=1) not found=3 paired twice=2 "
         "not read=3 | printed and not stored=4 | video votes=1"),
        "2016: not read: no minutes link=0 minutes not fetched=1 shares its minutes=2",
        "2016: declared=8 declared result=8 same as stored=5 differs=3",
        "2016: opens a document=8 takes an earlier vote's unit=1 no unit=0 two or more introductions=0",
        ("2016: a unit that is a stored vote=8 unanimous consent declared failed though its count passes=1 a "
         "tally inside the passage that was not read=0"),
        ("2016: with a number=7 stored number the same=4 differs=2 stored and not read=2 read and not "
         "stored=1 neither=0 | first and last heading differ=0"),
        "2016: motion=9 caption=7",
        ("2016: roles: adoption=6 amend=1 consent_block=1 defer=0 procedural=0 reconsider=0 substitute=0 "
         "unanimous_consent=1 unknown=0"),
        "2016: passage chars under 600=1 600 to 1499=0 1500 to 4999=8 5000 and over=0 median=2565",
        (f"2016: bytes: stored raw_text={bytes_of['2016'][0]} passages={bytes_of['2016'][1]} "
        "(consent passages cut to 6000)"),
        ("2016: shares: paired 64.3% of the votes of minutes read, declared 88.9% of the paired, unknown "
         "0.0% of the paired"),
        "all: meetings=14 minutes read=6 no minutes link=2 minutes not fetched=2 shares its minutes=4",
        ("all: minutes votes=31 paired=16 (by its text=15, by the first reading=1) not found=3 paired twice=2 "
         "not read=10 | printed and not stored=4 | video votes=1"),
        "all: not read: no minutes link=2 minutes not fetched=2 shares its minutes=6",
        "all: declared=15 declared result=15 same as stored=12 differs=3",
        "all: opens a document=13 takes an earlier vote's unit=3 no unit=0 two or more introductions=0",
        ("all: a unit that is a stored vote=15 unanimous consent declared failed though its count passes=1 a "
         "tally inside the passage that was not read=0"),
        ("all: with a number=11 stored number the same=7 differs=3 stored and not read=3 read and not "
         "stored=1 neither=2 | first and last heading differ=1"),
        "all: motion=16 caption=11",
        ("all: roles: adoption=10 amend=1 consent_block=2 defer=0 procedural=0 reconsider=0 substitute=0 "
         "unanimous_consent=3 unknown=0"),
        "all: passage chars under 600=3 600 to 1499=1 1500 to 4999=10 5000 and over=2 median=2565",
        (f"all: bytes: stored raw_text={bytes_of['all'][0]} passages={bytes_of['all'][1]} "
        "(consent passages cut to 6000)"),
        ("all: shares: paired 76.2% of the votes of minutes read, declared 93.8% of the paired, unknown 0.0% "
         "of the paired"),
    ]
    assert lines[36:] == [
        (f"result differs: vote {s['c_second']} 2016-05-10 clip 447 stored passed 9-0 "
        'declared "the resolution NOT adopted"'),
        (f"result differs: vote {s['c_refused']} 2016-05-10 clip 447 stored passed 8-1 "
        'declared "the motion to give unanimous consent NOT granted"'),
        f"not found in the minutes: vote {s['b_nowhere']} 2016-03-01 clip 688",
        f"not found in the minutes: vote {s['g_vote']} 2016-06-07 clip 457",
        f"paired twice: vote {s['c_first']} 2016-05-10 clip 447",
        f"paired twice: vote {s['c_again']} 2016-05-10 clip 447",
        "shares its minutes: 2010-03-23 clip 453 with clip 454 votes=2",
        "shares its minutes: 2010-03-30 clip 454 with clip 453 votes=2",
        ("held meetings, counted and not listed: result differs=1 not found in the minutes=1 paired twice=0 "
         "meetings that share their minutes=2"),
        f"wrote: {s['out'] / 'passages-tuning.jsonl'} votes=13",
        f"wrote: {s['out'] / 'passages-held.jsonl'} votes=3",
    ]
    # No line names a vote or a clip of a held meeting.
    held = [str(v) for v in (s["h_first"], s["h_second"], s["h_nowhere"], s["r_vote"], *s["t_votes"])]
    assert not any(f"vote {vote_id} " in line for line in lines for vote_id in held)
    assert not any(f"clip {clip}" in line for line in lines for clip in ("441", "443", "952", "953"))


def test_script_passages_writes_the_tuning_votes_and_the_held_votes_to_two_files(votes_seeded, capsys):
    s = votes_seeded
    args = (*PASSAGES_ARGS, "--cache", s["cache"], "--out-dir", s["out"])
    assert _script(*args) == 0
    names = ("passages-tuning.jsonl", "passages-held.jsonl")
    first = [(s["out"] / name).read_bytes() for name in names]
    tuning, held = ([json.loads(line) for line in body.decode("utf-8").splitlines()] for body in first)
    plan = _plan(s)
    assert tuning == plan["tuning"] and held == plan["held"]
    assert {line["class"] for line in tuning} == {"tuning"} and {line["class"] for line in held} == {
        "held_out", "reserve"}
    # The minutes' own characters are written as they are, and a second run writes the same bytes.
    written = first[0].decode("utf-8")
    assert "\\u" not in written and any(ord(char) > 127 for char in written)
    assert _script(*args) == 0
    assert [(s["out"] / name).read_bytes() for name in names] == first


def test_script_passages_of_the_clips_named(votes_seeded, capsys):
    s = votes_seeded
    assert _script(*PASSAGES_ARGS, "--cache", s["cache"], "--out-dir", s["out"], "--clip", "478", "--clip", "953") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "2010: meetings=1 minutes read=1 no minutes link=0 minutes not fetched=0 shares its minutes=0"
    assert lines[-2:] == [f"wrote: {s['out'] / 'passages-tuning.jsonl'} votes=7",
                          f"wrote: {s['out'] / 'passages-held.jsonl'} votes=1"]


def test_script_passages_exits_2_for_an_unknown_city(votes_seeded, capsys):
    s = votes_seeded
    assert _script("passages", "--city", "no_such_city", "--since", "2010-01-01", "--until", "2016-12-31",
                   "--cache", s["cache"], "--out-dir", s["out"]) == 2
    assert "no municipality with slug 'no_such_city'" in capsys.readouterr().err
    assert not s["out"].exists()


# --- `sample-passages`: the sample of readings a person rules on (M5) ----------------------
#
# No database: the sample is a function of the lines of the tuning file.

THE_EIGHT = ("478", "482", "483", "955", "985", "991", "1602", "1611")


def _sample_line(vote_id: int, year: int, clip: str = "447", **given) -> dict:
    line = {
        "vote_id": vote_id, "meeting_id": 1000 - vote_id % 5, "clip": clip, "meeting_date": f"{year}-03-0{vote_id % 9 + 1}",
        "class": "tuning", "paired": "by its text", "result": "passed", "resolution_number": None,
        "yeas": 9, "nays": 0, "abstentions": 0, "index": vote_id, "text": f"The passage of vote {vote_id}.\n",
        "opens_document": True, "introductions": 1, "unread_tallies": 0, "heading_numbers": [f"{vote_id}-16"],
        "number": f"{vote_id}-16", "caption": f"RESOLUTION NO. {vote_id}-16 BE IT RESOLVED.",
        "motion_text": "Councilmember Abbott moved its adoption.", "declared_text": "the resolution adopted",
        "declared_result": "passed", "role": "adoption", "unit": vote_id, "unit_vote_id": vote_id,
        "passage_chars": 30, "tally": f"Ayes: {NINE}\nNays: None", "after_tally": "\nThe vote was then announced.\n",
        "minutes_url": f"http://city.invalid/MinutesViewer.php?clip_id={clip}", "item_ids": [],
    }
    line.update(given)
    return line


def _key(vote_id: int) -> str:
    import hashlib

    return hashlib.md5(f"passage-sample:{vote_id}".encode()).hexdigest()


def _built_file() -> list[dict]:
    """Votes 1 to 45 of 2010, 20 of them of clips the author read; 101 to 112 of 2016; 201 to 290
    of 2022, where every third is a motion to amend, every seventh was declared failed against a
    stored `passed`, and every eleventh has two introductions."""
    lines = [_sample_line(n, 2010, clip=THE_EIGHT[n % 8] if n <= 20 else "448") for n in range(1, 46)]
    lines += [_sample_line(n, 2016) for n in range(101, 113)]
    for n in range(201, 291):
        given: dict = {}
        if n % 3 == 0:
            given.update(role="amend", declared_text="the motion to amend the resolution adopted")
        if n % 7 == 0:
            given.update(declared_result="failed", declared_text="the resolution NOT adopted")
        if n % 11 == 0:
            given.update(introductions=2)
        lines.append(_sample_line(n, 2022, clip="451", **given))
    return lines


def _sample(lines: list[dict]) -> list[dict]:
    from docket.services.vote_pilot import sample_passages

    return sample_passages(lines)


def test_the_sample_takes_thirty_votes_of_each_year_and_none_of_the_clips_read_by_eye():
    rows = _sample(_built_file())
    by_stratum: dict[str, list[int]] = {}
    for row in rows:
        by_stratum.setdefault(row["stratum"], []).append(row["vote_id"])
    assert list(by_stratum) == ["2010", "2016", "2022", "rare"]
    # 2010 has 25 votes outside the eight clips and 2016 has 12: each gives all it has.
    assert sorted(by_stratum["2010"]) == list(range(21, 46)) and sorted(by_stratum["2016"]) == list(range(101, 113))
    assert not {row["clip"] for row in rows} & set(THE_EIGHT)
    # 2022 gives the 30 of its 90 with the lowest md5 of `passage-sample:<vote id>`.
    lowest = sorted(range(201, 291), key=_key)[:30]
    assert sorted(by_stratum["2022"]) == sorted(lowest) and len(lowest) == 30
    assert [row["n"] for row in rows] == list(range(1, len(rows) + 1))


def test_the_rare_stratum_is_drawn_from_the_rest():
    rows = _sample(_built_file())
    year_stratum = {row["vote_id"] for row in rows if row["stratum"] == "2022"}
    rare = [row["vote_id"] for row in rows if row["stratum"] == "rare"]
    rest = [n for n in range(201, 291) if n not in year_stratum]
    candidates = [n for n in rest if n % 3 == 0 or n % 7 == 0 or n % 11 == 0]
    # Each of the three reasons alone makes a vote rare, and no other vote is.
    assert set(rare) <= set(candidates) and not set(rare) & year_stratum
    assert sorted(rare) == sorted(sorted(candidates, key=_key)[:30])
    assert len(candidates) > 30 and len(rare) == 30
    for alone in (lambda n: n % 3 == 0 and n % 7 and n % 11, lambda n: n % 7 == 0 and n % 3 and n % 11,
                  lambda n: n % 11 == 0 and n % 3 and n % 7):
        assert any(alone(n) for n in rare)
    # With fewer than thirty, all of them: 2022 cut to its first 45 votes leaves fewer.
    few = _sample([line for line in _built_file() if line["vote_id"] <= 245])
    taken = {row["vote_id"] for row in few if row["stratum"] == "2022"}
    left = [n for n in range(201, 246) if n not in taken and (n % 3 == 0 or n % 7 == 0 or n % 11 == 0)]
    assert sorted(row["vote_id"] for row in few if row["stratum"] == "rare") == left and 0 < len(left) < 30


def test_a_declared_result_that_was_not_read_makes_no_vote_rare():
    lines = [_sample_line(n, 2022, clip="451") for n in range(201, 241)]
    for line in lines:
        line.update(declared_result=None, declared_text=None)
    assert [row["stratum"] for row in _sample(lines)] == ["2022"] * 30
    for line in lines:
        line.update(role="unknown")
    assert [row["stratum"] for row in _sample(lines)] == ["2022"] * 30 + ["rare"] * 10


@pytest.mark.parametrize("role", ["adoption", "unanimous_consent", "consent_block"])
def test_none_of_the_three_common_roles_makes_a_vote_rare(role):
    lines = [_sample_line(n, 2022, clip="451", role=role) for n in range(201, 241)]
    assert [row["stratum"] for row in _sample(lines)] == ["2022"] * 30


def test_a_sample_row_holds_the_sixteen_columns_the_line_and_the_line_of_its_unit():
    lines = _built_file()
    lines[44].update(opens_document=False, number=None, unit=44, unit_vote_id=44, declared_result=None)   # vote 45
    lines[43].update(unit_vote_id=None, unit=-1)                                                          # vote 44
    rows = {row["vote_id"]: row for row in _sample(lines)}
    row = rows[45]
    assert list(row) == ["n", "stratum", "vote_id", "clip", "meeting_date", "role", "declared_result",
                         "stored_result", "number", "unit_vote_id", "opens_document", "proposed", "wrong_fields",
                         "quote", "operator", "operator_note", "passage", "unit_passage"]
    assert (row["stratum"], row["clip"], row["meeting_date"], row["role"], row["declared_result"],
            row["stored_result"], row["number"], row["unit_vote_id"], row["opens_document"]) == (
        "2010", "448", "2010-03-01", "adoption", None, "passed", None, 44, False)
    assert [row[k] for k in ("proposed", "wrong_fields", "quote", "operator", "operator_note")] == [""] * 5
    assert row["passage"] is lines[44] and row["unit_passage"] is lines[43]
    # A vote that is its own unit, and one with none, have no other line beside them.
    assert rows[43]["unit_passage"] is None and rows[44]["unit_passage"] is None
    # A unit among the clips left out is still the line beside the row.
    lines[42].update(unit_vote_id=3)
    assert {r["vote_id"]: r for r in _sample(lines)}[43]["unit_passage"] is lines[2]


def test_the_sample_is_in_the_order_of_the_minutes_and_the_same_on_a_second_run():
    lines = _built_file()
    rows = _sample(lines)
    for stratum in ("2010", "2016", "2022", "rare"):
        of = [(r["meeting_date"], r["passage"]["meeting_id"], r["passage"]["index"]) for r in rows
              if r["stratum"] == stratum]
        assert of == sorted(of) and len({r[0] for r in of}) > 1
    again = _sample(list(reversed(lines)))
    assert [(r["n"], r["stratum"], r["vote_id"]) for r in again] == [(r["n"], r["stratum"], r["vote_id"]) for r in rows]


def test_the_sample_refuses_a_line_of_a_held_meeting():
    lines = _built_file()
    lines[50]["class"] = "reserve"
    with pytest.raises(ValueError, match="a line of a reserve meeting"):
        _sample(lines)


@pytest.fixture
def passages_file(tmp_path):
    lines = _built_file()
    long = "".join(f"Line {i} of a long passage of the minutes.\n" for i in range(1, 60))
    assert len(long) > 1600
    lines[20].update(text=long, passage_chars=len(long), unit_vote_id=22, opens_document=False, number=None,
                     caption=None, motion_text=None)                                    # vote 21
    lines[22].update(unit=-1, unit_vote_id=None, declared_text=None, declared_result=None, role="unknown")   # 23
    lines[23].update(unit=3, unit_vote_id=None)                                                              # 24
    path = tmp_path / "passages-tuning.jsonl"
    path.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8")
    return path


def test_script_sample_writes_the_rows_and_the_sheet(passages_file, tmp_path, capsys):
    out = tmp_path / "sample"
    assert _script("sample-passages", "--passages", passages_file, "--out-dir", out) == 0
    assert capsys.readouterr().out.splitlines() == [
        "lines=147 of the clips read by eye, left out=20 population=127",
        "stratum 2010=25", "stratum 2016=12", "stratum 2022=30", "stratum rare=30",
        f"wrote: {out / 'passage-sample.tsv'} rows=97",
        f"wrote: {out / 'passage-sample.md'} rows=97",
    ]
    table = [line.split("\t") for line in (out / "passage-sample.tsv").read_text(encoding="utf-8").split("\n")]
    assert table[-1] == [""] and len(table) == 99
    assert table[0] == ["n", "stratum", "vote_id", "clip", "meeting_date", "role", "declared_result",
                        "stored_result", "number", "unit_vote_id", "opens_document", "proposed", "wrong_fields",
                        "quote", "operator", "operator_note"]
    assert all(len(cells) == 16 and cells[11:] == [""] * 5 for cells in table[1:-1])
    by_vote = {cells[2]: cells for cells in table[1:-1]}
    # What was not read is an empty cell; yes and no for whether the vote opens a document.
    assert by_vote["21"][1:11] == ["2010", "21", "448", "2010-03-04", "adoption", "passed", "passed", "", "22", "no"]
    assert by_vote["23"][5:11] == ["unknown", "", "passed", "23-16", "", "yes"]
    assert [cells[0] for cells in table[1:-1]] == [str(n) for n in range(1, 98)]

    sheet = (out / "passage-sample.md").read_text(encoding="utf-8")
    assert sheet.startswith("# The passage sample: 97 votes of the tuning meetings\n")
    assert sheet.count("\n## ") == 97
    n21, n22, n23, n24 = (by_vote[v][0] for v in ("21", "22", "23", "24"))
    section = sheet.split(f"\n## {n21}. ")[1].split("\n## ")[0]
    assert section.startswith("vote 21, 2010-03-04, clip 448, stratum 2010\n\n"
                              "Minutes: http://city.invalid/MinutesViewer.php?clip_id=448\n")
    # The reading, and the document of the unit beside it.
    assert ("As read: role `adoption`; declared result `passed`; stored result `passed` (9-0); number `none`; "
            'opens a document: no; unit: vote 22 (number 22-16; caption "RESOLUTION NO. 22-16 BE IT RESOLVED.").'
            ) in section
    # A passage of 1,600 characters or more: its first and its last 800, each line indented.
    long = json.loads(passages_file.read_text(encoding="utf-8").splitlines()[20])["text"]
    shown = section.split("its first and last 800):\n\n")[1].split("\nTally:\n")[0]
    # (a line the cut leaves ending in a space is written without it)
    assert shown == ("".join(f"    {line}".rstrip() + "\n" for line in long[:800].strip("\n").split("\n"))
                     + "    [...]\n"
                     + "".join(f"    {line}".rstrip() + "\n" for line in long[-800:].strip("\n").split("\n")))
    assert f"Passage ({len(long)} characters; its first and last 800):" in section
    assert f"Tally:\n\n    Ayes: {NINE}\n    Nays: None\n" in section
    assert "After the tally, the minutes' next 400 characters:\n\n    The vote was then announced.\n" in section
    assert 'Declaration as read: "the resolution adopted"\n' in section
    assert "Motion as read: none read\n" in section and "Caption as read: none read\n" in section
    # A shorter passage is shown whole; a vote that is its own unit, one with none, and one
    # whose unit no stored vote is.
    section = sheet.split(f"\n## {n22}. ")[1].split("\n## ")[0]
    assert "Passage (30 characters, whole):\n\n    The passage of vote 22.\n\nTally:" in section
    assert "number `22-16`; opens a document: yes; unit: its own." in section
    assert 'Motion as read: "Councilmember Abbott moved its adoption."' in section
    section = sheet.split(f"\n## {n23}. ")[1].split("\n## ")[0]
    assert "role `unknown`; declared result `none`;" in section and "unit: none." in section
    assert "Declaration as read: none read\n" in section
    assert "unit: none of the stored votes." in sheet.split(f"\n## {n24}. ")[1].split("\n## ")[0]


def test_script_sample_twice_writes_the_same_bytes(passages_file, tmp_path, capsys):
    out = tmp_path / "sample"
    names = ("passage-sample.tsv", "passage-sample.md")
    assert _script("sample-passages", "--passages", passages_file, "--out-dir", out) == 0
    first = [(out / name).read_bytes() for name in names]
    assert _script("sample-passages", "--passages", passages_file, "--out-dir", out) == 0
    assert [(out / name).read_bytes() for name in names] == first


def test_script_sample_exits_2_for_a_file_with_a_held_meetings_line(passages_file, tmp_path, capsys):
    lines = passages_file.read_text(encoding="utf-8").splitlines()
    held = json.loads(lines[30])
    held["class"] = "held_out"
    passages_file.write_text("\n".join([*lines, json.dumps(held)]) + "\n", encoding="utf-8")
    out = tmp_path / "sample"
    assert _script("sample-passages", "--passages", passages_file, "--out-dir", out) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "a line of a held_out meeting" in captured.err
    assert not out.exists()


# --- `sample-held` and `compare-sample`: the reader's second sample ------------------------
#
# Plan `birmingham-vote-linking-pilot-rematch`, M3. No database. The lines and the minutes are
# built here: the test marks a line `reserve` or `held_out` whatever the arithmetic of its clip
# says, and no line or text of a held meeting is read. A vote whose id is a multiple of four is
# a motion to amend, which is rare.

HELD_CLIPS = {      # clip: (the day, the class the test gives its lines, the first vote id, its votes)
    "447": ("2010-02-02", "reserve", 1, 20),
    "448": ("2010-03-09", "reserve", 21, 20),
    "451": ("2016-04-05", "reserve", 101, 12),
    "455": ("2022-05-03", "reserve", 201, 5),
    "443": ("2016-06-07", "held_out", 401, 2),
}
BLIND_HEADER = ["n", "vote_id", "clip", "meeting_date", "stored_tally", "index", "tally_offset", "earlier_tallies",
                "role", "result", "number", "opens", "unit", "quote", "note"]
KEYED_HEADER = ["n", "stratum", "vote_id", "clip", "meeting_date", "role", "declared_result", "stored_result",
                "number", "unit_vote_id", "opens_document", "proposed", "wrong_fields", "quote", "operator",
                "operator_note", "unit"]


def _key2(vote_id: int) -> str:
    import hashlib

    return hashlib.md5(f"passage-sample-2:{vote_id}".encode()).hexdigest()


# The one vote of clip 444, of 2010: the odd id of 41 to 79 with the highest key, so that the
# year's thirty leave it out and its meeting has no sampled row.
LONE = max(range(41, 81, 2), key=_key2)
OF_2010 = [*range(1, 41), LONE]
THIRTY_OF_2010 = sorted(OF_2010, key=_key2)[:30]
RARE_OF_2010 = [n for n in OF_2010 if n not in THIRTY_OF_2010 and n % 4 == 0]
DRAWN = sorted([*THIRTY_OF_2010, *RARE_OF_2010, *range(101, 113), *range(201, 206)], key=_key2)


def _held_lines(clip: str, day: str, klass: str, first: int, count: int) -> tuple[str, list[dict]]:
    """The minutes of a meeting of `count` votes, and the line of each."""
    from docket.analysis.minutes_parser import parse_minutes

    text = "REGULAR MEETING\n" + "".join(_printed(f"{first + i}-16") for i in range(count))
    votes = parse_minutes(text).votes
    assert len(votes) == count
    lines = []
    for index, vote in enumerate(votes):
        line = _sample_line(first + index, int(day[:4]), clip=clip, meeting_date=day, meeting_id=int(clip),
                            index=index, unit=index, tally=text[vote.tally_start:vote.block_end].strip())
        line["class"] = klass
        if (first + index) % 4 == 0:
            line["role"] = "amend"
        lines.append(line)
    return text, lines


@pytest.fixture
def held_file(tmp_path):
    cache = tmp_path / "minutes"
    cache.mkdir()
    lines, texts = [], {}
    for clip, (day, klass, first, count) in {**HELD_CLIPS, "444": ("2010-01-05", "reserve", LONE, 1)}.items():
        texts[clip], of_clip = _held_lines(clip, day, klass, first, count)
        (cache / f"minutes-{clip}.txt").write_text(texts[clip], encoding="utf-8")
        lines += of_clip
    path = tmp_path / "passages-held.jsonl"
    return {"path": path, "cache": cache, "lines": lines, "texts": texts, "out": tmp_path / "out" / "reserve-sample"}


def _write_lines(s: dict) -> None:
    s["path"].write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in s["lines"]), encoding="utf-8")


def _held(s: dict, klass: str = "reserve") -> dict:
    from docket.services.vote_pilot import sample_held

    return sample_held(s["lines"], klass, s["cache"])


def _table(path: Path) -> list[list[str]]:
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n")]
    assert rows[-1] == [""]
    return rows[:-1]


def test_the_second_sample_takes_thirty_of_each_year_by_its_own_key_and_every_rare_vote_besides(held_file):
    rows = _held(held_file)["rows"]
    by_stratum: dict[str, list[int]] = {}
    for row in rows:
        by_stratum.setdefault(row["stratum"], []).append(row["vote_id"])
    assert sorted(by_stratum) == ["2010", "2016", "2022", "rare"]
    # 2010 has 41 votes and gives the thirty with the lowest md5 of `passage-sample-2:<vote id>`,
    # which are not the thirty part one's key gives; 2016 and 2022 have fewer and give all.
    assert sorted(by_stratum["2010"]) == sorted(THIRTY_OF_2010)
    assert sorted(THIRTY_OF_2010) != sorted(sorted(OF_2010, key=_key)[:30])
    assert sorted(by_stratum["2016"]) == list(range(101, 113)) and sorted(by_stratum["2022"]) == list(range(201, 206))
    # The rare stratum is every rare vote of the rest. A rare vote among a year's thirty is of the year.
    assert sorted(by_stratum["rare"]) == RARE_OF_2010 and RARE_OF_2010
    assert any(n % 4 == 0 for n in THIRTY_OF_2010) and LONE not in THIRTY_OF_2010
    # The rows stand in the order of that md5, all strata together, numbered from 1.
    assert [row["vote_id"] for row in rows] == DRAWN
    assert [row["n"] for row in rows] == list(range(1, len(DRAWN) + 1))
    # No line of the other held class is drawn.
    assert not {row["clip"] for row in rows} & {"443"}


def test_the_rare_stratum_of_the_second_sample_has_no_limit(tmp_path):
    from docket.services.vote_pilot import sample_held

    text, lines = _held_lines("448", "2010-03-09", "reserve", 1, 80)
    for line in lines:
        line["role"] = "defer"
    (tmp_path / "minutes-448.txt").write_text(text, encoding="utf-8")
    rows = sample_held(lines, "reserve", tmp_path)["rows"]
    assert [row["stratum"] for row in rows].count("2010") == 30
    assert [row["stratum"] for row in rows].count("rare") == 50


def test_a_keyed_row_holds_part_ones_sixteen_columns_and_the_unit_as_the_reader_gave_it(held_file):
    of_451 = {line["index"]: line for line in held_file["lines"] if line["clip"] == "451"}
    of_451[5].update(unit=3, unit_vote_id=104, opens_document=False, number=None)          # vote 106
    of_451[6].update(unit=-1, unit_vote_id=None, declared_result=None)                     # vote 107
    of_451[7].update(unit=0, unit_vote_id=None, opens_document=False)                      # vote 108
    rows = {row["vote_id"]: row for row in _held(held_file)["rows"]}
    assert all(list(row) == KEYED_HEADER for row in rows.values())
    row = rows[106]
    assert [row[k] for k in KEYED_HEADER[1:11]] == [
        "2016", 106, "451", "2016-04-05", "adoption", "passed", "passed", None, 104, False]
    assert [row[k] for k in ("proposed", "wrong_fields", "quote", "operator", "operator_note")] == [""] * 5
    # The unit as the blind reading names it: `own`, `none`, or the index of the earlier tally,
    # which says what `unit_vote_id` cannot where the vote of the unit is no stored vote.
    assert (rows[106]["unit"], rows[107]["unit"], rows[108]["unit"], rows[105]["unit"]) == (3, "none", 0, "own")
    assert rows[107]["unit_vote_id"] is None and rows[108]["unit_vote_id"] is None
    assert rows[104]["role"] == "amend" and rows[104]["stratum"] == "2016"


def test_a_blind_row_holds_the_tallies_of_the_meeting_and_the_minutes_words_and_no_reading(held_file):
    from docket.analysis.minutes_parser import parse_minutes

    result = _held(held_file)
    blind = {row["vote_id"]: row for row in result["blind"]}
    assert [row["vote_id"] for row in result["blind"]] == DRAWN
    assert [(row["n"], row["vote_id"]) for row in result["blind"]] == [(r["n"], r["vote_id"]) for r in result["rows"]]
    assert all(list(row) == [*BLIND_HEADER, "minutes_url", "before", "tally", "after"] for row in blind.values())
    text = held_file["texts"]["451"]
    votes = parse_minutes(text).votes
    row, vote = blind[106], votes[5]
    assert [row[k] for k in BLIND_HEADER[:7]] == [row["n"], 106, "451", "2016-04-05", "9-0-0", 5, vote.tally_start]
    # Each earlier tally of the meeting by its index and its offset, the parser's.
    assert row["earlier_tallies"] == " ".join(f"{i}@{votes[i].tally_start}" for i in range(5))
    assert row["earlier_tallies"].startswith("0@") and blind[101]["earlier_tallies"] == ""
    # The minutes' own words: 1,500 characters before the tally, the tally, 400 after.
    assert row["before"] == text[vote.tally_start - 1500:vote.tally_start] and len(row["before"]) == 1500
    assert row["tally"] == text[vote.tally_start:vote.block_end] and row["tally"].startswith("Ayes: ")
    assert row["after"] == text[vote.block_end:vote.block_end + 400] and len(row["after"]) == 400
    assert row["minutes_url"] == "http://city.invalid/MinutesViewer.php?clip_id=451"
    # The seven columns the reading fills are empty.
    assert all([r[k] for k in BLIND_HEADER[8:]] == [""] * 7 for r in blind.values())


def test_a_blind_row_of_a_tally_near_the_head_or_the_foot_of_the_minutes(tmp_path):
    from docket.analysis.minutes_parser import parse_minutes
    from docket.services.vote_pilot import sample_held

    # Two votes with more than 1,500 characters between them: the first tally stands fewer than
    # 1,500 from the head of the text, the second fewer than 400 from its foot.
    short = (_SAID + "the vote was as follows:\nAyes: Abbott, Austin\nNays: None\n"
             + _ANNOUNCED + "the resolution adopted.\n")
    text = "REGULAR MEETING\n" + _DOCUMENT + short + _sections("9-16") + short
    head, foot = parse_minutes(text).votes
    assert 0 < head.tally_start < 1500 < len(text) - head.tally_start and len(text) - foot.block_end < 400
    lines = []
    for index, vote in enumerate((head, foot)):
        lines.append(_sample_line(7 + index, 2016, clip="451", index=index, unit=0, yeas=2, nays=0, abstentions=None,
                                  tally=text[vote.tally_start:vote.block_end].strip()))
        lines[-1]["class"] = "reserve"
    (tmp_path / "minutes-451.txt").write_text(text, encoding="utf-8")
    rows = {row["vote_id"]: row for row in sample_held(lines, "reserve", tmp_path)["blind"]}
    assert rows[7]["before"] == text[:head.tally_start] and rows[7]["tally_offset"] == head.tally_start
    assert rows[8]["after"] == text[foot.block_end:] and rows[8]["after"]
    assert rows[7]["stored_tally"] == "2-0-" and rows[8]["earlier_tallies"] == f"0@{head.tally_start}"


def test_the_counts_of_the_second_sample(held_file):
    assert _held(held_file)["counts"] == {
        "lines": 60, "of_class": 58, "passed_over": 2,
        "years": {
            "2010": {"votes": 41, "meetings": 3, "of_the_year": 30, "rare": len(RARE_OF_2010),
                     "meetings_with_a_row": 2, "meetings_with_none": 1, "votes_of_those": 1},
            "2016": {"votes": 12, "meetings": 1, "of_the_year": 12, "rare": 0,
                     "meetings_with_a_row": 1, "meetings_with_none": 0, "votes_of_those": 0},
            "2022": {"votes": 5, "meetings": 1, "of_the_year": 5, "rare": 0,
                     "meetings_with_a_row": 1, "meetings_with_none": 0, "votes_of_those": 0},
        },
    }


@pytest.mark.parametrize("klass", ["tuning", "held_out", "reserved"])
def test_the_second_sample_is_drawn_for_the_reserve_class_and_no_other(held_file, klass):
    with pytest.raises(ValueError, match=f"class {klass}: the second sample is drawn from the reserve class only"):
        _held(held_file, klass)


def test_the_second_sample_refuses_a_file_with_a_tuning_line(held_file):
    next(line for line in held_file["lines"] if line["clip"] == "443")["class"] = "tuning"     # no draw would take it
    with pytest.raises(ValueError, match="a line of a tuning meeting"):
        _held(held_file)


@pytest.mark.parametrize("clip", ["453", "454", "952", "953"])
def test_the_second_sample_refuses_a_line_of_a_meeting_that_shares_its_minutes(held_file, clip):
    # A held_out line, which no draw would take: of whatever class, it is refused.
    next(line for line in held_file["lines"] if line["clip"] == "443")["clip"] = clip
    with pytest.raises(ValueError, match=f"a line of clip {clip}, which shares its minutes"):
        _held(held_file)


def test_the_second_sample_refuses_minutes_that_are_not_the_ones_the_lines_were_read_from(held_file):
    s = held_file
    (s["cache"] / "minutes-455.txt").unlink()
    with pytest.raises(ValueError, match="no minutes text of clip 455"):
        _held(s)
    # A text with fewer tallies than the line's index, and one whose tally there is another.
    text = s["texts"]["455"]
    (s["cache"] / "minutes-455.txt").write_text(text[:len(text) // 2], encoding="utf-8")
    with pytest.raises(ValueError, match="the minutes text of clip 455 is not the one"):
        _held(s)
    (s["cache"] / "minutes-455.txt").write_text(text.replace(f"Ayes: {NINE}", f"Ayes: {EIGHT}"), encoding="utf-8")
    with pytest.raises(ValueError, match="the minutes text of clip 455 is not the one"):
        _held(s)
    # The minutes of a meeting no row is drawn from are not asked for.
    (s["cache"] / "minutes-455.txt").write_text(text, encoding="utf-8")
    (s["cache"] / "minutes-443.txt").unlink()
    (s["cache"] / "minutes-444.txt").unlink()
    assert len(_held(s)["rows"]) == len(DRAWN)


def test_the_second_sample_opens_no_database(held_file, monkeypatch):
    from docket.services import vote_pilot

    def refuse(*args, **kwargs):
        raise AssertionError("the sample opened a database")

    monkeypatch.setattr(vote_pilot, "db", refuse)
    assert len(_held(held_file)["rows"]) == len(DRAWN)


def test_script_sample_held_prints_counts_and_writes_the_blind_files_and_the_keyed_file(held_file, capsys):
    s = held_file
    _write_lines(s)
    assert _script("sample-held", "--passages", s["path"], "--class", "reserve", "--cache", s["cache"],
                   "--out", s["out"]) == 0
    rare, rows = len(RARE_OF_2010), len(DRAWN)
    names = [Path(f"{s['out']}-blind.md"), Path(f"{s['out']}-blind.tsv"), Path(f"{s['out']}.tsv")]
    assert capsys.readouterr().out.splitlines() == [
        "lines=60 of class reserve=58 of another held class, passed over=2",
        (f"2010: votes=41 meetings=3 | rows={30 + rare} (of the year=30 rare={rare}) | meetings with a row=2 "
         "| meetings with no row=1 holding votes=1"),
        ("2016: votes=12 meetings=1 | rows=12 (of the year=12 rare=0) | meetings with a row=1 "
         "| meetings with no row=0 holding votes=0"),
        ("2022: votes=5 meetings=1 | rows=5 (of the year=5 rare=0) | meetings with a row=1 "
         "| meetings with no row=0 holding votes=0"),
        (f"all: votes=58 meetings=5 | rows={rows} (of the year=47 rare={rare}) | meetings with a row=4 "
         "| meetings with no row=1 holding votes=1"),
        f"votes with no row={58 - rows}",
        *[f"wrote: {name} rows={rows}" for name in names],
    ]
    assert sorted(p.name for p in s["out"].parent.iterdir()) == sorted(name.name for name in names)

    blind = _table(names[1])
    assert blind[0] == BLIND_HEADER and len(blind) == rows + 1
    assert [cells[1] for cells in blind[1:]] == [str(n) for n in DRAWN]
    assert [cells[0] for cells in blind[1:]] == [str(n) for n in range(1, rows + 1)]
    assert all(len(cells) == 15 and cells[8:] == [""] * 7 for cells in blind[1:])
    keyed = _table(names[2])
    assert keyed[0] == KEYED_HEADER and len(keyed) == rows + 1
    assert [cells[:1] + cells[2:5] for cells in keyed[1:]] == [cells[:4] for cells in blind[1:]]
    assert all(len(cells) == 17 and cells[11:16] == [""] * 5 for cells in keyed[1:])
    by_vote = {cells[2]: cells for cells in keyed[1:]}
    assert by_vote["104"][1:11] == ["2016", "104", "451", "2016-04-05", "amend", "passed", "passed", "104-16",
                                    "104", "yes"]
    assert by_vote["104"][16] == "own"
    assert {cells[1] for cells in keyed[1:]} == {"2010", "2016", "2022", "rare"}

    from docket.analysis.minutes_parser import parse_minutes

    sheet = names[0].read_text(encoding="utf-8")
    assert sheet.startswith(f"# The second sample of readings, read blind: {rows} votes\n")
    assert "`reserve-sample-blind.tsv`" in sheet.split("\n## ")[0] and sheet.count("\n## ") == rows
    text = s["texts"]["451"]
    vote = parse_minutes(text).votes[3]
    cells = next(cells for cells in blind[1:] if cells[1] == "104")
    assert cells[4:8] == ["9-0-0", "3", str(vote.tally_start),
                          " ".join(f"{i}@{v.tally_start}" for i, v in enumerate(parse_minutes(text).votes[:3]))]
    section = sheet.split(f"\n## {cells[0]}. ")[1].split("\n## ")[0]
    assert section.startswith("vote 104, 2016-04-05, clip 451\n\n"
                              "Minutes: http://city.invalid/MinutesViewer.php?clip_id=451\n\n"
                              f"Stored tally: 9-0-0. Its tally is index 3 of the meeting's, at offset "
                              f"{vote.tally_start} of `minutes-451.txt`.\n\n"
                              f"Earlier tallies of the meeting, index@offset: {cells[7]}\n\n"
                              "The minutes' 1500 characters before the tally:\n\n")
    before = text[vote.tally_start - 1500:vote.tally_start]
    assert section.split("before the tally:\n\n")[1].split("\nThe tally:\n")[0] == "".join(
        f"    {line}".rstrip() + "\n" for line in before.strip("\n").split("\n"))
    assert f"The tally:\n\n    Ayes: {NINE}\n    Nays: None\n" in section
    assert ("The minutes' 400 characters after the tally:\n\n    The vote was then announced by the City Clerk, "
            "whereupon the Presiding Officer\n    declared the resolution adopted.\n") in section
    first = next(cells for cells in blind[1:] if cells[1] == "101")
    assert "Earlier tallies of the meeting, index@offset: none\n" in sheet.split(f"\n## {first[0]}. ")[1]


def test_the_blind_files_hold_no_value_of_the_reader_and_no_stratum(held_file, capsys):
    s = held_file
    for line in s["lines"]:
        line.update(role="ROLEMARK", declared_result="DECLAREDRESULTMARK", number="NUMBERMARK", result="STOREDMARK",
                    caption="CAPTIONMARK", motion_text="MOTIONMARK", declared_text="DECLARATIONMARK",
                    text="PASSAGEMARK", heading_numbers=["HEADINGMARK"], unit_vote_id=987654321, paired="PAIREDMARK")
    _write_lines(s)
    assert _script("sample-held", "--passages", s["path"], "--class", "reserve", "--cache", s["cache"],
                   "--out", s["out"]) == 0
    sheet = Path(f"{s['out']}-blind.md").read_text(encoding="utf-8")
    table = Path(f"{s['out']}-blind.tsv").read_text(encoding="utf-8")
    assert set(table.split("\n")[0].split("\t")) == set(BLIND_HEADER)
    for blind in (sheet, table):
        assert "MARK" not in blind and "987654321" not in blind
        assert "stratum" not in blind and "rare" not in blind.lower()
    # The keyed file holds them: the marks were there to be written.
    keyed = Path(f"{s['out']}.tsv").read_text(encoding="utf-8")
    for mark in ("ROLEMARK", "DECLAREDRESULTMARK", "NUMBERMARK", "STOREDMARK", "987654321", "rare"):
        assert mark in keyed


def test_script_sample_held_twice_writes_the_same_bytes(held_file, capsys):
    s = held_file
    _write_lines(s)
    args = ("sample-held", "--passages", s["path"], "--class", "reserve", "--cache", s["cache"], "--out", s["out"])
    names = [Path(f"{s['out']}-blind.md"), Path(f"{s['out']}-blind.tsv"), Path(f"{s['out']}.tsv")]
    assert _script(*args) == 0
    first = [name.read_bytes() for name in names]
    # The order of the file's lines is no part of the sample.
    s["lines"].reverse()
    _write_lines(s)
    assert _script(*args) == 0
    assert [name.read_bytes() for name in names] == first


@pytest.mark.parametrize("klass, said", [("tuning", "class tuning: the second sample"),
                                         ("held_out", "class held_out: the second sample")])
def test_script_sample_held_exits_2_for_another_class_and_writes_nothing(held_file, capsys, klass, said):
    s = held_file
    _write_lines(s)
    assert _script("sample-held", "--passages", s["path"], "--class", klass, "--cache", s["cache"],
                   "--out", s["out"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and said in captured.err
    assert not s["out"].parent.exists()


def _blind_row(n: int, vote_id: int, index: int = 4, **read) -> dict:
    row = {"n": str(n), "vote_id": str(vote_id), "clip": "451", "meeting_date": "2016-04-05", "stored_tally": "9-0-0",
           "index": str(index), "tally_offset": "5000", "earlier_tallies": "0@100 1@900 2@1700 3@2500",
           "role": "adoption", "result": "passed", "number": "100-16", "opens": "yes", "unit": "own",
           "quote": "the resolution adopted", "note": ""}
    row.update(read)
    return row


def _keyed_row(n: int, vote_id: int, stratum: str = "2016", **read) -> dict:
    row = {"n": str(n), "stratum": stratum, "vote_id": str(vote_id), "clip": "451", "meeting_date": "2016-04-05",
           "role": "adoption", "declared_result": "passed", "stored_result": "passed", "number": "100-16",
           "unit_vote_id": str(vote_id), "opens_document": "yes", "proposed": "", "wrong_fields": "", "quote": "",
           "operator": "", "operator_note": "", "unit": "own"}
    row.update(read)
    return row


def _compare(blind: list[dict], keyed: list[dict]) -> list[dict]:
    from docket.services.vote_pilot import compare_sample

    return compare_sample(blind, keyed)


def test_a_reading_equal_to_the_readers_in_the_five_fields_is_right():
    keyed = [_keyed_row(1, 11)]
    (row,) = _compare([_blind_row(1, 11)], keyed)
    assert list(row) == KEYED_HEADER
    assert (row["proposed"], row["wrong_fields"]) == ("right", "")
    assert {k: v for k, v in row.items() if k not in ("proposed", "wrong_fields")} == {
        k: v for k, v in keyed[0].items() if k not in ("proposed", "wrong_fields")}
    assert keyed[0]["proposed"] == ""          # the rows given are not changed


@pytest.mark.parametrize("blind, keyed, wrong", [
    ({"role": "amend"}, {}, "role"),
    ({"result": "failed"}, {}, "declared_result"),
    ({"number": "101-16"}, {}, "number"),
    ({"opens": "no"}, {}, "opens_document"),
    ({"unit": "3"}, {}, "unit"),
    ({"unit": "none"}, {}, "unit"),
    ({"unit": "own"}, {"unit": "3"}, "unit"),
    ({"unit": "2"}, {"unit": "3"}, "unit"),
    ({"number": ""}, {}, "number"),
    ({"result": ""}, {}, "declared_result"),
    ({"opens": ""}, {}, "opens_document"),
    ({"role": "amend", "result": "failed", "number": "", "opens": "no", "unit": "3"}, {},
     "role,declared_result,number,opens_document,unit"),
    ({"number": "", "unit": "2"}, {"role": "amend"}, "role,number,unit"),
])
def test_a_reading_that_differs_names_the_fields(blind, keyed, wrong):
    (row,) = _compare([_blind_row(1, 11, **blind)], [_keyed_row(1, 11, **keyed)])
    assert (row["proposed"], row["wrong_fields"]) == ("differs", wrong)


@pytest.mark.parametrize("blind, keyed", [
    # What the reading left empty, or wrote as `none` or a dash, is nothing read.
    ({"result": ""}, {"declared_result": ""}),
    ({"result": "none"}, {"declared_result": ""}),
    ({"number": "-"}, {"number": ""}),
    ({"number": "None"}, {"number": ""}),
    ({"unit": "none"}, {"unit": "none"}),
    ({"unit": ""}, {"unit": "none"}),
    ({"unit": "-"}, {"unit": "none"}),
    # The space around a value and its capitals are no difference.
    ({"role": " Adoption "}, {}),
    ({"result": "Passed"}, {}),
    ({"opens": "Yes "}, {}),
    ({"number": "2065-g"}, {"number": "2065-G"}),
    ({"unit": " Own"}, {}),
    # The vote's own index is its own unit; an earlier tally's index is that tally.
    ({"unit": "4"}, {}),
    ({"unit": "3"}, {"unit": "3"}),
    ({"unit": " 3 "}, {"unit": "3"}),
    # Only a unit is an index: a number that reads as the row's index is a number.
    ({"number": "4"}, {"number": "4"}),
])
def test_what_is_no_difference_between_two_readings(blind, keyed):
    (row,) = _compare([_blind_row(1, 11, **blind)], [_keyed_row(1, 11, **keyed)])
    assert (row["proposed"], row["wrong_fields"]) == ("right", "")


def test_the_comparison_refuses_a_blind_file_with_a_row_not_read():
    blind = [_blind_row(1, 11), _blind_row(2, 12, role=""), _blind_row(3, 13, role="  ")]
    keyed = [_keyed_row(1, 11), _keyed_row(2, 12), _keyed_row(3, 13)]
    with pytest.raises(ValueError, match=r"no role on rows 2, 3 of the blind file"):
        _compare(blind, keyed)


def test_the_comparison_refuses_two_files_that_do_not_hold_the_same_rows():
    blind = [_blind_row(1, 11), _blind_row(2, 12)]
    for keyed in ([_keyed_row(1, 11)], [_keyed_row(1, 11), _keyed_row(2, 13)], [_keyed_row(2, 12), _keyed_row(1, 11)],
                  [_keyed_row(1, 11), _keyed_row(3, 12)]):
        with pytest.raises(ValueError, match="the two files do not hold the same rows"):
            _compare(blind, keyed)


def _fill(path: Path, keyed: list[list[str]], change: dict[str, dict]) -> None:
    """Fill the blind table with the keyed file's own readings, but for the votes of `change`."""
    table = _table(path)
    readings = {cells[2]: dict(zip(KEYED_HEADER, cells)) for cells in keyed[1:]}
    out = [table[0]]
    for cells in table[1:]:
        row = dict(zip(BLIND_HEADER, cells))
        read = readings[row["vote_id"]]
        row.update(role=read["role"], result=read["declared_result"], number=read["number"],
                   opens=read["opens_document"], unit=read["unit"], quote="the words of the minutes")
        row.update(change.get(row["vote_id"], {}))
        out.append([row[column] for column in BLIND_HEADER])
    path.write_text("".join("\t".join(cells) + "\n" for cells in out), encoding="utf-8")


def test_script_compare_sample_fills_the_keyed_file_and_prints_counts(held_file, capsys):
    s = held_file
    _write_lines(s)
    assert _script("sample-held", "--passages", s["path"], "--class", "reserve", "--cache", s["cache"],
                   "--out", s["out"]) == 0
    blind_path, keyed_path = Path(f"{s['out']}-blind.tsv"), Path(f"{s['out']}.tsv")
    capsys.readouterr()
    # An unfilled blind file is refused, and the keyed file is left as it was.
    before = keyed_path.read_bytes()
    assert _script("compare-sample", "--blind", blind_path, "--keyed", keyed_path) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "no role on rows 1, 2, 3, " in captured.err
    assert keyed_path.read_bytes() == before

    keyed = _table(keyed_path)
    rare = str(RARE_OF_2010[0])
    _fill(blind_path, keyed, {"104": {"role": "adoption", "unit": "2"}, "203": {"number": ""},
                              rare: {"role": "adoption"}})
    assert _script("compare-sample", "--blind", blind_path, "--keyed", keyed_path) == 0
    rows = len(DRAWN)
    assert capsys.readouterr().out.splitlines() == [
        f"rows={rows} right={rows - 3} differs=3",
        "differs by field: role=2 declared_result=0 number=1 opens_document=0 unit=1",
        "stratum 2010: rows=30 right=30 differs=0",
        "stratum 2016: rows=12 right=11 differs=1",
        "stratum 2022: rows=5 right=4 differs=1",
        f"stratum rare: rows={len(RARE_OF_2010)} right={len(RARE_OF_2010) - 1} differs=1",
        f"wrote: {keyed_path} rows={rows}",
    ]
    after = _table(keyed_path)
    assert after[0] == KEYED_HEADER
    by_vote = {cells[2]: cells for cells in after[1:]}
    assert by_vote["104"][11:13] == ["differs", "role,unit"] and by_vote["203"][11:13] == ["differs", "number"]
    assert by_vote[rare][11:13] == ["differs", "role"]
    assert all(cells[11:13] == ["right", ""] for vote, cells in by_vote.items() if vote not in ("104", "203", rare))
    # Nothing else of the keyed file is changed, and a second run writes the same bytes.
    assert [cells[:11] + cells[13:] for cells in after] == [cells[:11] + cells[13:] for cells in keyed]
    written = keyed_path.read_bytes()
    assert _script("compare-sample", "--blind", blind_path, "--keyed", keyed_path) == 0
    assert keyed_path.read_bytes() == written


def test_script_compare_sample_refuses_a_file_that_is_not_the_one_it_names(held_file, capsys):
    s = held_file
    _write_lines(s)
    assert _script("sample-held", "--passages", s["path"], "--class", "reserve", "--cache", s["cache"],
                   "--out", s["out"]) == 0
    blind_path, keyed_path = Path(f"{s['out']}-blind.tsv"), Path(f"{s['out']}.tsv")
    _fill(blind_path, _table(keyed_path), {})
    capsys.readouterr()
    before = keyed_path.read_bytes()
    # The keyed file given as the blind one, and the blind one as the keyed.
    assert _script("compare-sample", "--blind", keyed_path, "--keyed", keyed_path) == 2
    assert "is not a blind file" in capsys.readouterr().err
    assert _script("compare-sample", "--blind", blind_path, "--keyed", blind_path) == 2
    assert "is not a keyed file" in capsys.readouterr().err
    # A row with a cell too many: a tab inside a quotation.
    filled = blind_path.read_text(encoding="utf-8")
    blind_path.write_text(filled.replace("the words of the minutes", "the words\tof the minutes", 1), encoding="utf-8")
    assert _script("compare-sample", "--blind", blind_path, "--keyed", keyed_path) == 2
    assert "row 1 of" in capsys.readouterr().err and keyed_path.read_bytes() == before
    # A file with nothing in it.
    blind_path.write_text("", encoding="utf-8")
    assert _script("compare-sample", "--blind", blind_path, "--keyed", keyed_path) == 2
    assert "is not a blind file" in capsys.readouterr().err and keyed_path.read_bytes() == before


# --- The rematch, the sample of proposals and its comparison (plan `birmingham-vote-linking-pilot-rematch`, M5) --
#
# Four meetings built here, with their items: clips 448 (2010) and 936 (2016), tuning; 443,
# held_out; 441, reserve. No line or text of a held meeting of the pilot is read. The rules of
# the matcher are pinned in tests/unit/test_vote_item_match.py; here, what the service makes
# of its proposals.

_M5_TALLY = "the vote was as follows:\nAyes: Abbott, Austin, Hoyt\nNays: None\n"
_M5_ROLL = ", which motion was seconded by Councilmember Austin, and upon the roll being called, "


def _m5_document(number: str, body: str, *, moved: str = "moved its adoption",
                 declared: str = "the resolution adopted") -> str:
    return (f"The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. {number}\n{body}\n"
            f"The resolution was read by the City Clerk, whereupon Councilmember Abbott {moved}{_M5_ROLL}"
            + _M5_TALLY + _ANNOUNCED + declared + ".\n")


def _m5_motion(words: str, declared: str) -> str:
    return f"Councilmember Abbott made a motion {words}{_M5_ROLL}" + _M5_TALLY + _ANNOUNCED + declared + ".\n"


def _m5_item(clip: str, day: str, item_id: int, number: int, text: str, *, consent: bool = False) -> dict:
    from docket.services.pilot_snapshot import meeting_class

    marker = ("CONSENT\t\tITEM %d." if consent else "ITEM %d.") % number
    return {"item_id": item_id, "meeting_id": int(clip), "clip": clip, "meeting_date": day,
            "class": meeting_class(clip), "printed_number": str(number), "marker": marker, "is_consent": consent,
            "section": None, "title": f"{marker}\n{text[:40]}", "description": text, "position": number}


_M5_PAVING = "BE IT RESOLVED that the Mayor execute a paving agreement with Dunn Construction for Montclair Road."
_M5_LIBRARY = "BE IT RESOLVED that Harriet Quimby be appointed to the Library Board for a term of four years."
_M5_SIGNS = "BE IT RESOLVED that payment to Vulcan Signs in the amount of $7,250.40 for street signs be approved."
_M5_FLOOR = "BE IT RESOLVED that condolences be expressed to the family of Ezekiel Thorne."
_M5_UC = "made a motion that unanimous consent be granted to adopt said resolution"
_M5_UC_DECLARED = "the motion to give unanimous consent for adoption of said resolution adopted"
_M5_SAID = _m5_motion("that said resolution be adopted", "said resolution adopted")
_M5_BLOCK = (
    "The following resolutions and ordinances designated as Consent Agenda items were introduced by Councilmember "
    "Abbott:\nRESOLUTION NO. 1-10\nBE IT RESOLVED that a special assessment be fixed.\n"
    "The resolutions and ordinances were read by the City Clerk, and unanimous consent having been previously "
    "granted, Councilmember Abbott made a motion to adopt the resolutions and ordinances" + _M5_ROLL + _M5_TALLY
    + _ANNOUNCED + "said resolutions and ordinances adopted.\n")

# Clip 448: the consent agenda's vote (0); the paving resolution by unanimous consent and then
# adopted (1, 2); a floor motion the reader does not know, in the paving unit (3); the signs
# resolution, a consent item pulled (4); a motion to recess (5); a resolution from the floor (6).
M5_MINUTES = {
    "448": ("REGULAR MEETING\n" + _M5_BLOCK + _m5_document("2-10", _M5_PAVING, moved=_M5_UC, declared=_M5_UC_DECLARED)
            + _M5_SAID + _m5_motion("to hear from the applicant", "the motion adopted") + _m5_document("3-10", _M5_SIGNS)
            + _m5_motion("to go into recess", "the motion to go into recess adopted") + _m5_document("4-10", _M5_FLOOR)),
    "936": "REGULAR MEETING\n" + _m5_document("5-16", _M5_LIBRARY) + _m5_document("6-16", _M5_FLOOR),
    "443": "REGULAR MEETING\n" + _m5_document("7-10", _M5_LIBRARY),
    "441": "REGULAR MEETING\n" + _m5_document("8-10", _M5_PAVING) + _m5_document("9-10", _M5_FLOOR),
}
M5_DAYS = {"448": "2010-02-16", "936": "2016-01-12", "443": "2010-01-26", "441": "2010-01-19"}
M5_ITEMS = [
    _m5_item("448", "2010-02-16", 801, 1, "A Resolution fixing a special assessment against 12 Elm Street.", consent=True),
    _m5_item("448", "2010-02-16", 802, 2, "A Resolution approving payment to Vulcan Signs in the amount of $7,250.40 "
                                          "for street signs.", consent=True),
    _m5_item("448", "2010-02-16", 803, 3, "A Resolution accepting the bid of Magic City Mowers.", consent=True),
    _m5_item("448", "2010-02-16", 804, 4, "A Resolution authorizing the Mayor to execute a paving agreement with Dunn "
                                          "Construction for Montclair Road."),
    {**_m5_item("448", "2010-02-16", 805, 4, "ADDENDUM The agreement is for one year."), "position": 5},
    _m5_item("936", "2016-01-12", 811, 1, "A Resolution appointing Harriet Quimby to the Library Board for a term of "
                                          "four years."),
    _m5_item("936", "2016-01-12", 812, 2, "A Resolution regarding drainage on Oporto Avenue."),
    _m5_item("443", "2010-01-26", 821, 1, "A Resolution appointing Harriet Quimby to the Library Board for a term of "
                                          "four years."),
    _m5_item("441", "2010-01-19", 831, 1, "A Resolution authorizing the Mayor to execute a paving agreement with Dunn "
                                          "Construction for Montclair Road."),
]
# The stored active links: the consent vote holds items 1 and 2 (2 was pulled) and a row that is no
# item's; the paving pair is linked to the item's second row and to another item; the signs vote
# to nothing; the recess to the paving item; the library vote of 2016 rightly.
M5_STORED = {("448", 0): [801, 802, 899], ("448", 1): [805], ("448", 2): [803], ("448", 5): [804], ("936", 0): [811]}


def _m5_lines(clips=("448", "936", "443", "441")) -> list[dict]:
    from docket.analysis.minutes_parser import parse_minutes
    from docket.services.pilot_snapshot import meeting_class

    lines = []
    for clip in clips:
        text = M5_MINUTES[clip]
        for index, vote in enumerate(parse_minutes(text).votes):
            lines.append({"vote_id": int(clip) * 10 + index, "clip": clip, "meeting_date": M5_DAYS[clip],
                          "class": meeting_class(clip), "index": index,
                          "tally": text[vote.tally_start:vote.block_end].strip(),
                          "item_ids": M5_STORED.get((clip, index), [])})
    return lines


@pytest.fixture
def m5(tmp_path):
    cache = tmp_path / "minutes"
    cache.mkdir()
    for clip, text in M5_MINUTES.items():
        (cache / f"minutes-{clip}.txt").write_text(text, encoding="utf-8")
    paths = {"cache": cache, "passages": tmp_path / "passages.jsonl", "items": tmp_path / "items.jsonl",
             "out": tmp_path / "out" / "proposed.jsonl", "prefix": tmp_path / "out" / "sample"}
    paths["passages"].write_text("".join(json.dumps(line) + "\n" for line in _m5_lines()), encoding="utf-8")
    paths["items"].write_text("".join(json.dumps(item) + "\n" for item in M5_ITEMS), encoding="utf-8")
    return paths


def _m5_rematch(m5: dict, klass: str = "tuning", lines=None, items=None) -> dict:
    from docket.services.vote_pilot import rematch

    return rematch(_m5_lines() if lines is None else lines, M5_ITEMS if items is None else items, klass, m5["cache"])


def test_the_classes_of_the_clips_of_the_rematch():
    from docket.services.pilot_snapshot import meeting_class

    assert {clip: meeting_class(clip) for clip in M5_MINUTES} == {
        "448": "tuning", "936": "tuning", "443": "held_out", "441": "reserve"}


M5_PROPOSED_448 = [
    # index, unit, the unit's stored vote, role, number, proposal, items, other rows, method, reason
    (0, 0, 4480, "consent_block", None, "link", [801, 803], [], "consent_section", None),
    (1, 1, 4481, "unanimous_consent", "2-10", "link", [804], [805], "text", None),
    (2, 1, 4481, "adoption", None, "link", [804], [805], "text", None),
    (3, 1, 4481, "unknown", None, "unlinked", [], [], None, "role_unknown"),
    (4, 4, 4484, "adoption", "3-10", "link", [802], [], "amount", None),
    (5, -1, None, "procedural", None, "no_item", [], [], None, "procedural"),
    (6, 6, 4486, "adoption", "4-10", "unlinked", [], [], None, "no_candidate"),
]


def test_the_rematch_gives_a_proposal_for_each_vote_of_the_class(m5):
    from docket.services.vote_pilot import PROPOSED_FIELDS

    found = _m5_rematch(m5)
    lines = found["lines"]
    assert [line["vote_id"] for line in lines] == [4480, 4481, 4482, 4483, 4484, 4485, 4486, 9360, 9361]
    assert all(tuple(line) == PROPOSED_FIELDS for line in lines)
    assert all(line["class"] == "tuning" for line in lines)
    assert [(line["index"], line["unit"], line["unit_vote_id"], line["role"], line["number"], line["proposal"],
             line["item_ids"], line["other_rows"], line["method"], line["reason"]) for line in lines[:7]] == M5_PROPOSED_448
    assert lines[0]["evidence"] == "2 consent items" and lines[4]["evidence"] == "7250.40"
    assert lines[5]["evidence"] is None
    assert [(line["clip"], line["meeting_date"]) for line in lines[6:8]] == [("448", "2010-02-16"), ("936", "2016-01-12")]
    assert [line["stored_item_ids"] for line in lines] == [[801, 802, 899], [805], [803], [], [], [804], [], [811], []]
    assert (lines[7]["proposal"], lines[7]["item_ids"], lines[7]["method"]) == ("link", [811], "text")
    assert (lines[8]["proposal"], lines[8]["reason"]) == ("unlinked", "no_candidate")
    json.dumps(lines)       # every value is one a JSON line can hold


def test_the_rematch_counts_the_proposals_of_each_year_and_of_all(m5):
    from docket.analysis.vote_item_match import METHODS, REASONS

    found = _m5_rematch(m5)
    assert list(found["years"]) == ["2010", "2016"]
    y2010, y2016, total = found["years"]["2010"], found["years"]["2016"], found["all"]
    assert (y2010["votes"], y2010["link"], y2010["no_item"], y2010["unlinked"]) == (7, 4, 1, 2)
    assert (y2016["votes"], y2016["link"], y2016["no_item"], y2016["unlinked"]) == (2, 1, 0, 1)
    assert (total["votes"], total["link"], total["no_item"], total["unlinked"]) == (9, 5, 1, 3)
    assert tuple(y2010["votes_by_method"]) == tuple(y2010["links_by_method"]) == METHODS
    assert {m: n for m, n in y2010["votes_by_method"].items() if n} == {"consent_section": 1, "amount": 1, "text": 2}
    # The consent agenda's vote is one vote and two links.
    assert {m: n for m, n in y2010["links_by_method"].items() if n} == {"consent_section": 2, "amount": 1, "text": 2}
    assert {m: n for m, n in total["links_by_method"].items() if n} == {"consent_section": 2, "amount": 1, "text": 3}
    assert tuple(y2010["reasons"]) == REASONS
    assert {r: n for r, n in y2010["reasons"].items() if n} == {"procedural": 1, "role_unknown": 1, "no_candidate": 1}
    assert {r: n for r, n in total["reasons"].items() if n} == {"procedural": 1, "role_unknown": 1, "no_candidate": 2}


def test_the_rematch_sets_its_links_against_the_stored_active_links(m5):
    found = _m5_rematch(m5)
    y2010, y2016, total = found["years"]["2010"], found["years"]["2016"], found["all"]
    # The consent vote's two links: item 1 is stored (agree); item 3 is not, and the vote has links (differ).
    assert y2010["against_stored"]["consent_section"] == {"agree": 1, "differ": 1, "new": 0}
    # The paving pair: the first vote is linked to the item's second row, a row of the merge group
    # (agree); the second to another item (differ).
    assert y2010["against_stored"]["text"] == {"agree": 1, "differ": 1, "new": 0}
    # The signs vote has no stored link.
    assert y2010["against_stored"]["amount"] == {"agree": 0, "differ": 0, "new": 1}
    assert y2016["against_stored"]["text"] == {"agree": 1, "differ": 0, "new": 0}
    assert total["against_stored"]["text"] == {"agree": 2, "differ": 1, "new": 0}
    assert total["against_stored"]["cited_number"] == {"agree": 0, "differ": 0, "new": 0}
    # Stored links no proposal names: the consent vote's to the pulled item 2 and to row 899, the
    # second paving vote's to item 3, and the recess vote's.
    assert (y2010["stored_links"], y2010["stored_without"]) == (6, 4)
    assert (y2016["stored_links"], y2016["stored_without"]) == (1, 0)
    assert (total["stored_links"], total["stored_without"]) == (7, 4)


def test_a_stored_link_to_another_meetings_item_of_the_same_number_does_not_agree(m5):
    # The library vote of 2016 is proposed item 1 of its meeting; the stored link is to item 1 of clip 448.
    lines = [{**line, "item_ids": [801]} if line["vote_id"] == 9360 else line for line in _m5_lines()]
    y2016 = _m5_rematch(m5, lines=lines)["years"]["2016"]
    assert y2016["against_stored"]["text"] == {"agree": 0, "differ": 1, "new": 0}
    assert (y2016["stored_links"], y2016["stored_without"]) == (1, 1)


def test_the_rematch_of_a_held_class_takes_that_classes_lines_and_no_other(m5):
    held = _m5_rematch(m5, "held_out")
    assert [(line["vote_id"], line["class"], line["proposal"], line["item_ids"]) for line in held["lines"]] == [
        (4430, "held_out", "link", [821])]
    assert held["all"]["votes"] == 1
    reserve = _m5_rematch(m5, "reserve")
    assert [(line["vote_id"], line["class"], line["proposal"], line["item_ids"]) for line in reserve["lines"]] == [
        (4410, "reserve", "link", [831]), (4411, "reserve", "unlinked", [])]


def test_the_rematch_names_no_stored_vote_for_a_unit_whose_opening_vote_no_line_holds(m5):
    lines = [line for line in _m5_lines() if line["vote_id"] != 4481]
    found = _m5_rematch(m5, lines=lines)
    second = next(line for line in found["lines"] if line["vote_id"] == 4482)
    assert (second["unit"], second["unit_vote_id"], second["item_ids"]) == (1, None, [804])


def test_the_rematch_of_a_meeting_with_no_item_line(m5):
    found = _m5_rematch(m5, items=[item for item in M5_ITEMS if item["clip"] != "936"])
    assert [(line["proposal"], line["reason"]) for line in found["lines"][7:]] == [("unlinked", "no_items")] * 2
    assert found["years"]["2016"]["reasons"]["no_items"] == 2


def test_the_rematch_refuses_what_it_cannot_read(m5):
    with pytest.raises(ValueError, match="class held: a class is one of tuning, held_out, reserve"):
        _m5_rematch(m5, "held")
    with pytest.raises(ValueError, match="no line of class reserve in the passages file"):
        _m5_rematch(m5, "reserve", lines=_m5_lines(("448", "443")))
    for clip in ("453", "454"):
        twin = [{**_m5_lines(("448",))[0], "clip": clip}]
        with pytest.raises(ValueError, match=f"a line of clip {clip}, which shares its minutes"):
            _m5_rematch(m5, lines=twin)
    # A twin clip of another class is passed over with its class.
    assert _m5_rematch(m5, lines=[*_m5_lines(), {**_m5_lines(("443",))[0], "clip": "952"}])["all"]["votes"] == 9
    (m5["cache"] / "minutes-936.txt").unlink()
    with pytest.raises(ValueError, match="no minutes text of clip 936"):
        _m5_rematch(m5)


def test_the_rematch_refuses_minutes_that_are_not_the_text_its_lines_were_read_from(m5):
    lines = _m5_lines()
    lines[1] = {**lines[1], "tally": "Ayes: Abbott\nNays: Austin"}
    with pytest.raises(ValueError, match="the minutes text of clip 448 is not the one its lines were read from"):
        _m5_rematch(m5, lines=lines)
    beyond = [*_m5_lines(), {**_m5_lines(("936",))[0], "vote_id": 1, "index": 2}]
    with pytest.raises(ValueError, match="the minutes text of clip 936 is not the one"):
        _m5_rematch(m5, lines=beyond)


def test_the_rematch_opens_no_database(m5, monkeypatch):
    from docket.services import vote_pilot

    def refuse(*args, **kwargs):
        raise AssertionError("the rematch opened a database")

    monkeypatch.setattr(vote_pilot, "db", refuse)
    monkeypatch.setattr("psycopg2.connect", refuse)
    assert vote_pilot.rematch(_m5_lines(), M5_ITEMS, "tuning", m5["cache"])["all"]["votes"] == 9
    proposed = vote_pilot.rematch(_m5_lines(), M5_ITEMS, "tuning", m5["cache"])["lines"]
    sample = vote_pilot.sample_links(proposed, M5_ITEMS, "tuning", m5["cache"], "k")
    assert len(sample["rows"]) == 10         # nine votes, and the consent agenda's vote is two links
    assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "tuning", "--out", m5["out"]) == 0


# The methods of the rules of an item's matter (plan `birmingham-vote-rulings`): none fires on the built lines.
MATTER_METHODS = ("text+motion", "amount+fund", "text+account", "text+body", "text+fact")
NO_MATTER = " ".join(f"{method}=0" for method in MATTER_METHODS)

M5_PRINTED_ALL = [
    "all: votes=9 link=5 no_item=1 unlinked=3",
    ("all: votes linked by method: consent_section=1 consent_stretch=0 amount=1 case_number=0 cited_number=0 text=3 amount+order=0 "
     "case_number+order=0 cited_number+order=0 text+order=0 text+series=0 " + NO_MATTER),
    ("all: links by method: consent_section=2 consent_stretch=0 amount=1 case_number=0 cited_number=0 text=3 amount+order=0 "
     "case_number+order=0 cited_number+order=0 text+order=0 text+series=0 " + NO_MATTER),
    ("all: no link by reason: procedural=1 role_unknown=1 no_unit=0 no_items=0 no_candidate=2 two_or_more=0 "
     "no_consent_items=0 consent_unit=0 thin_text=0 kind_differs=0 series_differs=0 token_after_vote=0 no_own_name=0 "
     "consent_document=0"),
    "all: against the stored active links: proposed links=6 agree=3 differ=2 new=1 | stored links=7 with no proposal=4",
    "all: against the stored, consent_section: links=2 agree=1 differ=1 new=0",
    "all: against the stored, amount: links=1 agree=0 differ=0 new=1",
    "all: against the stored, text: links=3 agree=2 differ=1 new=0",
]


def test_script_rematch_prints_the_counts_and_writes_one_line_a_vote(m5, capsys):
    assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "tuning", "--out", m5["out"]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert printed[0] == "2010: votes=7 link=4 no_item=1 unlinked=2"
    assert printed[4] == ("2010: against the stored active links: proposed links=5 agree=2 differ=2 new=1 "
                          "| stored links=6 with no proposal=4")
    assert printed[8] == "2016: votes=2 link=1 no_item=0 unlinked=1"
    assert printed[13] == "2016: against the stored, text: links=1 agree=1 differ=0 new=0"
    assert printed[14:-1] == M5_PRINTED_ALL
    assert printed[-1] == f"wrote: {m5['out']} votes=9"
    written = m5["out"].read_bytes()
    lines = [json.loads(line) for line in written.decode("utf-8").splitlines()]
    assert lines == _m5_rematch(m5)["lines"]
    # A second run writes the same bytes; another class writes that class.
    assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "tuning", "--out", m5["out"]) == 0
    assert m5["out"].read_bytes() == written
    assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "held_out", "--out", m5["out"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"wrote: {m5['out']} votes=1"


def test_script_rematch_exits_2_and_writes_nothing_for_what_it_refuses(m5, capsys):
    assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "all", "--out", m5["out"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "class all: a class is one of" in captured.err
    (m5["cache"] / "minutes-448.txt").unlink()
    assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "tuning", "--out", m5["out"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "no minutes text of clip 448" in captured.err
    assert not m5["out"].exists()


# The sample. Lines as `rematch` writes them, built by hand: forty links of `text`, a consent vote
# of five links, three links of `amount`, and votes with no link in two years.

def _m5_link_key(key: str, vote_id: int, item_id) -> str:
    import hashlib

    return hashlib.md5(f"{key}:{vote_id}:{item_id}".encode()).hexdigest()


def _m5_proposed() -> list[dict]:
    """The proposals of clip 448 as the rematch gives them, and beside them lines that stand at its votes."""
    def line(vote_id, index, proposal, item_ids=(), method=None, reason=None, day="2010-02-16", clip="448"):
        return {"vote_id": vote_id, "clip": clip, "meeting_date": day, "class": "tuning", "index": index, "unit": index,
                "unit_vote_id": vote_id, "role": "adoption", "number": None, "proposal": proposal,
                "item_ids": list(item_ids), "other_rows": [], "method": method,
                "evidence": "MARKER-EVIDENCE" if method else None, "reason": reason, "stored_item_ids": []}

    lines = [line(1000 + n, 1, "link", [804], "text") for n in range(40)]
    lines.append(line(2000, 0, "link", [801, 802, 803], "consent_section"))
    lines += [line(3000 + n, 4, "link", [802], "amount") for n in range(3)]
    lines += [line(4000 + n, 6, "unlinked", reason="MARKER-REASON") for n in range(25)]
    lines += [line(5000 + n, 5, "no_item", reason="procedural") for n in range(2)]
    lines += [line(6000 + n, 1, "unlinked", reason="MARKER-REASON", day="2016-01-12", clip="936") for n in range(4)]
    lines.append(line(7000, 3, "unlinked", reason="role_unknown"))
    return lines


def _m5_sample(m5: dict, lines=None, klass: str = "tuning", key: str = "tuning-links-1", **more) -> dict:
    from docket.services.vote_pilot import sample_links

    return sample_links(_m5_proposed() if lines is None else lines, M5_ITEMS, klass, m5["cache"], key, **more)


def test_the_sample_of_links_takes_thirty_of_each_method_and_twenty_votes_with_none_of_each_year(m5):
    sample = _m5_sample(m5)
    rows = sample["rows"]
    by_stratum = {}
    for row in rows:
        by_stratum.setdefault(row["stratum"], []).append(row)
    assert {stratum: len(of) for stratum, of in by_stratum.items()} == {
        "text": 30, "consent_section": 3, "amount": 3, "2010": 20, "2016": 4}
    # The thirty of `text` are the thirty of the forty with the lowest md5 of `<key>:<vote id>:<item id>`.
    lowest = sorted(range(1000, 1040), key=lambda vote: _m5_link_key("tuning-links-1", vote, 804))[:30]
    assert sorted(row["vote_id"] for row in by_stratum["text"]) == sorted(lowest)
    # A vote with no link is drawn by the md5 of `<key>:<vote id>:`, the procedural and the unknown among them.
    no_link = [*range(4000, 4025), 5000, 5001, 7000]
    lowest = sorted(no_link, key=lambda vote: _m5_link_key("tuning-links-1", vote, ""))[:20]
    assert sorted(row["vote_id"] for row in by_stratum["2010"]) == sorted(lowest)
    # The consent vote's links are one row for each item.
    assert sorted(row["item_id"] for row in by_stratum["consent_section"]) == [801, 802, 803]
    assert {row["vote_id"] for row in by_stratum["consent_section"]} == {2000}
    assert sample["counts"] == {
        "lines": 76, "left_out": 0,
        "links": {"consent_section": 3, "consent_stretch": 0, "amount": 3, "case_number": 0, "cited_number": 0, "text": 40,
                  "amount+order": 0, "case_number+order": 0, "cited_number+order": 0, "text+order": 0, "text+series": 0,
                  **dict.fromkeys(MATTER_METHODS, 0)},
        "drawn": {"consent_section": 3, "consent_stretch": 0, "amount": 3, "case_number": 0, "cited_number": 0, "text": 30,
                  "amount+order": 0, "case_number+order": 0, "cited_number+order": 0, "text+order": 0, "text+series": 0,
                  **dict.fromkeys(MATTER_METHODS, 0)},
        "unlinked": {"2010": 28, "2016": 4}, "unlinked_drawn": {"2010": 20, "2016": 4},
        "other_years": 0, "passed_over": 0,
        "sizes": {"consent_section": 30, "consent_stretch": 30, "amount": 30, "case_number": 30, "cited_number": 30, "text": 30,
                  "amount+order": 30, "case_number+order": 30, "cited_number+order": 30, "text+order": 30,
                  "text+series": 30, **dict.fromkeys(MATTER_METHODS, 30)},
        "consent_votes": 1, "consent_votes_drawn": 1, "consent_most": 3,
        "no_item": 2, "no_item_drawn": sum(1 for row in rows if row["proposal"] == "no_item"),
        "meetings": {"tuning": {"meetings": 2, "with_a_row": 2}},
    }


def test_the_rows_of_the_sample_stand_in_the_order_of_the_md5_links_and_votes_with_none_together(m5):
    sample = _m5_sample(m5)
    rows = sample["rows"]
    keys = [_m5_link_key("tuning-links-1", row["vote_id"], row["item_id"] if row["item_id"] is not None else "")
            for row in rows]
    assert keys == sorted(keys)
    assert [row["n"] for row in rows] == list(range(1, 61))
    assert [(b["n"], b["vote_id"]) for b in sample["blind"]] == [(row["n"], row["vote_id"]) for row in rows]
    kinds = [row["item_id"] is None for row in rows]
    assert kinds != sorted(kinds) and kinds != sorted(kinds, reverse=True)
    # Another key is another draw; the same key the same.
    assert [row["vote_id"] for row in _m5_sample(m5, key="tuning-links-2")["rows"]] != [row["vote_id"] for row in rows]
    assert _m5_sample(m5, lines=list(reversed(_m5_proposed())))["rows"] == rows


def test_the_limits_of_the_sample_are_its_arguments(m5):
    sample = _m5_sample(m5, per_method=2, unlinked_per_year=3)
    strata = [row["stratum"] for row in sample["rows"]]
    assert {s: strata.count(s) for s in set(strata)} == {"text": 2, "consent_section": 2, "amount": 2, "2010": 3,
                                                         "2016": 3}
    from docket.services import vote_pilot

    assert (vote_pilot.LINKS_PER_METHOD, vote_pilot.UNLINKED_PER_YEAR) == (30, 20)


def test_a_keyed_row_holds_the_proposal_and_a_blind_row_does_not(m5):
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS, LINK_COLUMNS

    assert LINK_COLUMNS == ("n", "stratum", "vote_id", "clip", "meeting_date", "proposal", "method", "reason",
                            "item_id", "printed_number", "evidence", "proposed", "quote", "operator", "operator_note")
    assert BLIND_LINK_COLUMNS == ("n", "vote_id", "clip", "meeting_date", "index", "asks", "item", "quote", "note")
    sample = _m5_sample(m5)
    rows = {row["vote_id"]: row for row in sample["rows"]}
    blind = {(row["vote_id"], row["asks"]): row for row in sample["blind"]}
    assert all(tuple(row) == LINK_COLUMNS for row in sample["rows"])
    assert all(tuple(row) == (*BLIND_LINK_COLUMNS, "words", "asked", "at") for row in sample["blind"])
    text_row = next(row for row in sample["rows"] if row["stratum"] == "text")
    assert {k: text_row[k] for k in LINK_COLUMNS[3:]} == {
        "clip": "448", "meeting_date": "2010-02-16", "proposal": "link", "method": "text", "reason": None,
        "item_id": 804, "printed_number": "4", "evidence": "MARKER-EVIDENCE", "proposed": "", "quote": "",
        "operator": "", "operator_note": ""}
    none_row = rows[7000]
    assert (none_row["stratum"], none_row["proposal"], none_row["method"], none_row["reason"], none_row["item_id"],
            none_row["printed_number"]) == ("2010", "unlinked", None, "role_unknown", None, None)
    # A row that asks which item: the unit's text in full, and nothing of the proposal.
    asked = blind[(text_row["vote_id"], "")]
    assert (asked["index"], asked["item"], asked["quote"], asked["note"], asked["asked"]) == (1, "", "", "", None)
    assert asked["words"].startswith("The following resolution was introduced") and "RESOLUTION NO. 2-10" in asked["words"]
    assert asked["words"].count("Ayes:") == 2 and "hear from the applicant" not in asked["words"]
    assert asked["words"].endswith("said resolution adopted.")
    # The vote of role unknown: its unit's text, and after it its own words, which the unit's text leaves out.
    unknown = blind[(7000, "")]
    assert unknown["words"].startswith("The following resolution was introduced")
    assert unknown["words"].endswith("to hear from the applicant" + _M5_ROLL + _M5_TALLY + _ANNOUNCED + "the motion adopted.")
    # A procedural vote has no unit: its own words.
    (recess,) = _m5_sample(m5, lines=[line for line in _m5_proposed() if line["vote_id"] == 5000])["blind"]
    assert recess["words"] == ("\n" + _m5_motion("to go into recess", "the motion to go into recess adopted")).rstrip("\n")
    # A link of the consent agenda's vote asks about one item, and shows the words around the tally.
    consent = blind[(2000, "2")]
    assert consent["asked"] == "A Resolution approving payment to Vulcan Signs in the amount of $7,250.40 for street signs."
    assert consent["words"].endswith("said resolutions and ordinances adopted.") and "Ayes:" in consent["words"]
    assert {asks for (vote, asks) in blind if vote == 2000} == {"1", "2", "3"}


def test_the_words_of_a_consent_row_are_the_six_hundred_characters_before_the_tally_and_the_declaration(tmp_path):
    from docket.analysis.minutes_parser import parse_minutes
    from docket.services import vote_pilot

    assert vote_pilot.CONSENT_BEFORE == 600
    long_block = "REGULAR MEETING\n" + _M5_BLOCK.replace("be fixed.\n", "be fixed.\n" + "Section 1. It is so ordered.\n" * 40)
    (tmp_path / "minutes-448.txt").write_text(long_block, encoding="utf-8")
    line = {**_m5_proposed()[40], "item_ids": [801]}
    sample = vote_pilot.sample_links([line], M5_ITEMS, "tuning", tmp_path, "k")
    (row,) = sample["blind"]
    start = parse_minutes(long_block).votes[0].tally_start - 600
    assert row["words"] == long_block[start:].rstrip("\n")
    assert not row["words"].startswith("The following resolutions")


def test_the_words_of_a_consent_row_start_no_earlier_than_the_votes_own_stretch(tmp_path):
    from docket.services import vote_pilot

    # A consent agenda of under 600 characters, after another vote.
    text = "REGULAR MEETING\n" + _m5_document("2-10", _M5_PAVING) + _M5_BLOCK
    (tmp_path / "minutes-448.txt").write_text(text, encoding="utf-8")
    line = {**_m5_proposed()[40], "index": 1, "item_ids": [801]}
    (row,) = vote_pilot.sample_links([line], M5_ITEMS, "tuning", tmp_path, "k")["blind"]
    assert row["words"] == ("\n" + _M5_BLOCK).rstrip("\n")


def test_the_words_of_a_vote_with_no_unit_are_its_own_and_no_other_such_votes(tmp_path):
    from docket.services import vote_pilot

    recess = _m5_motion("to go into recess", "the motion to go into recess adopted")
    text = "REGULAR MEETING\n" + recess + _m5_document("2-10", _M5_PAVING) + recess
    (tmp_path / "minutes-448.txt").write_text(text, encoding="utf-8")
    line = {**next(line for line in _m5_proposed() if line["vote_id"] == 5000), "index": 2}
    (row,) = vote_pilot.sample_links([line], M5_ITEMS, "tuning", tmp_path, "k")["blind"]
    assert row["words"] == ("\n" + recess).rstrip("\n")


def test_the_agenda_of_a_sampled_meeting_is_its_items_by_printed_number(m5):
    sample = _m5_sample(m5)
    assert sorted(sample["agendas"]) == ["448", "936"]
    assert [(entry["printed_number"], entry["marker"]) for entry in sample["agendas"]["448"]] == [
        ("1", "CONSENT\t\tITEM 1."), ("2", "CONSENT\t\tITEM 2."), ("3", "CONSENT\t\tITEM 3."), ("4", "ITEM 4.")]
    # The two rows that print 4 are one item, their texts joined.
    assert sample["agendas"]["448"][3]["text"] == (
        "A Resolution authorizing the Mayor to execute a paving agreement with Dunn Construction for Montclair Road."
        "\nADDENDUM The agreement is for one year.")
    # A heading is no item of the agenda shown, and a meeting with no row is not shown.
    heading = {**M5_ITEMS[0], "item_id": 899, "printed_number": "9", "marker": None, "title": "ROLL CALL",
               "description": None, "position": 9}
    from docket.services.vote_pilot import sample_links

    shown = sample_links(_m5_proposed()[:1], [*M5_ITEMS, heading], "tuning", m5["cache"], "k")["agendas"]
    assert list(shown) == ["448"] and [entry["printed_number"] for entry in shown["448"]] == ["1", "2", "3", "4"]


def test_the_sample_of_links_leaves_out_the_clips_named(m5):
    sample = _m5_sample(m5, leave_out=("936",))
    assert {row["clip"] for row in sample["rows"]} == {"448"}
    assert (sample["counts"]["left_out"], sample["counts"]["unlinked"]) == (4, {"2010": 28})


def test_the_sample_of_links_refuses_a_line_of_another_class_and_a_twin(m5):
    lines = _m5_proposed()
    with pytest.raises(ValueError, match="a line of a held_out meeting in a sample of class tuning"):
        _m5_sample(m5, lines=[*lines, {**lines[0], "class": "held_out", "clip": "443"}])
    with pytest.raises(ValueError, match="a line of a tuning meeting in a sample of class held_out"):
        _m5_sample(m5, klass="held_out")
    with pytest.raises(ValueError, match="class held: a class is one of"):
        _m5_sample(m5, klass="held")
    with pytest.raises(ValueError, match="a line of clip 453, which shares its minutes"):
        _m5_sample(m5, lines=[*lines, {**lines[0], "clip": "453"}])
    with pytest.raises(ValueError, match="no minutes text of clip 936"):
        (m5["cache"] / "minutes-936.txt").unlink()
        _m5_sample(m5)


def test_a_sample_of_a_held_class_is_drawn_from_that_classes_file(m5):
    from docket.services.vote_pilot import sample_links

    proposed = _m5_rematch(m5, "held_out")["lines"]
    sample = sample_links(proposed, M5_ITEMS, "held_out", m5["cache"], "final-links")
    assert [(row["vote_id"], row["stratum"], row["item_id"]) for row in sample["rows"]] == [(4430, "text", 821)]


def _m5_draw(m5: dict, capsys) -> tuple[Path, Path, Path]:
    proposed = m5["out"].parent / "proposed-by-hand.jsonl"
    proposed.parent.mkdir(parents=True, exist_ok=True)
    proposed.write_text("".join(json.dumps(line) + "\n" for line in _m5_proposed()), encoding="utf-8")
    assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "tuning", "--key", "tuning-links-1", "--out", m5["prefix"]) == 0
    return Path(f"{m5['prefix']}-blind.md"), Path(f"{m5['prefix']}-blind.tsv"), Path(f"{m5['prefix']}.tsv")


def test_script_sample_links_writes_the_blind_pair_and_the_keyed_file(m5, capsys):
    sheet, blind, keyed = _m5_draw(m5, capsys)
    assert capsys.readouterr().out.splitlines() == [
        "lines=76 of clips left out=0 of years not named=0 of votes passed over=0",
        "consent_section: links=3 drawn=3 short of 30=27",
        "consent_stretch: links=0 drawn=0 short of 30=30",
        "amount: links=3 drawn=3 short of 30=27",
        "case_number: links=0 drawn=0 short of 30=30",
        "cited_number: links=0 drawn=0 short of 30=30",
        "text: links=40 drawn=30 short of 30=0",
        "amount+order: links=0 drawn=0 short of 30=30",
        "case_number+order: links=0 drawn=0 short of 30=30",
        "cited_number+order: links=0 drawn=0 short of 30=30",
        "text+order: links=0 drawn=0 short of 30=30",
        "text+series: links=0 drawn=0 short of 30=30",
        *(f"{method}: links=0 drawn=0 short of 30=30" for method in MATTER_METHODS),
        "consent_section: votes=1 with a link drawn=1 most links drawn of one vote=3",
        "2010: votes with no link=28 drawn=20 short of 20=0",
        "2016: votes with no link=4 drawn=4 short of 20=16",
        "tuning: meetings=2 with a row=2",
        "rows=60 links=36 votes with no link=24",
        f"wrote: {sheet} rows=60", f"wrote: {blind} rows=60", f"wrote: {keyed} rows=60",
    ]
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS, LINK_COLUMNS

    blind_table, keyed_table = _table(blind), _table(keyed)
    assert tuple(blind_table[0]) == BLIND_LINK_COLUMNS and tuple(keyed_table[0]) == LINK_COLUMNS
    assert len(blind_table) == len(keyed_table) == 61
    assert [cells[:2] for cells in blind_table[1:]] == [[cells[0], cells[2]] for cells in keyed_table[1:]]
    # The blind pair holds no proposal, method, reason, evidence or stratum; the keyed file holds them.
    for body in (sheet.read_text(encoding="utf-8"), blind.read_text(encoding="utf-8")):
        for word in ("MARKER-EVIDENCE", "MARKER-REASON", "role_unknown", "consent_section", "unlinked", "no_item",
                     "stratum", "proposal"):
            assert word not in body, word
    assert all(cells[6:] == ["", "", ""] for cells in blind_table[1:])
    keyed_text = keyed.read_text(encoding="utf-8")
    assert "MARKER-EVIDENCE" in keyed_text and "MARKER-REASON" in keyed_text and "consent_section" in keyed_text
    assert all(cells[11:] == ["", "", "", ""] for cells in keyed_table[1:])
    # A second run writes the same bytes.
    before = [path.read_bytes() for path in (sheet, blind, keyed)]
    _m5_draw(m5, capsys)
    assert [path.read_bytes() for path in (sheet, blind, keyed)] == before


def test_the_sheet_of_the_sample_shows_each_rows_words_and_each_meetings_items_once(m5, capsys):
    sheet, blind, _keyed = _m5_draw(m5, capsys)
    body = sheet.read_text(encoding="utf-8")
    table = _table(blind)
    assert body.startswith("# The sample of proposed links, read blind: 60 rows\n")
    first = table[1]
    assert f"## 1. vote {first[1]}, {first[3]}, clip {first[2]}\n" in body
    assert body.count("\n## Items of clip 448\n") == 1 and body.count("\n## Items of clip 936\n") == 1
    assert body.index("## Items of clip 448") > body.index("## 60. vote")
    assert "- 4 (ITEM 4.): A Resolution authorizing the Mayor to execute a paving agreement" in body
    assert "- 2 (CONSENT ITEM 2.): A Resolution approving payment to Vulcan Signs" in body
    # A consent row names the item asked about and prints it; another row asks which item.
    assert "Asks: did this vote, the consent agenda's, adopt item 2 of the meeting?" in body
    assert "Item 2:\n\n    A Resolution approving payment to Vulcan Signs in the amount of $7,250.40" in body
    assert "Asks: which item of the meeting (see `Items of clip 448` below), if any, did this vote act on?" in body
    assert "    RESOLUTION NO. 2-10\n" in body


def test_the_sheet_shows_the_first_three_hundred_characters_of_an_items_text(m5, capsys):
    from docket.services import vote_pilot

    assert vote_pilot.ITEM_SHOWN == 300
    long_item = {**M5_ITEMS[4], "description": "ADDENDUM " + "x" * 400 + "STOP"}
    m5["items"].write_text("".join(json.dumps(item) + "\n" for item in [*M5_ITEMS[:4], long_item, *M5_ITEMS[5:]]),
                           encoding="utf-8")
    sheet, _blind, _keyed = _m5_draw(m5, capsys)
    line = next(line for line in sheet.read_text(encoding="utf-8").splitlines() if line.startswith("- 4 (ITEM 4.)"))
    assert len(line) == len("- 4 (ITEM 4.): ") + 300 and line.endswith("x") and "STOP" not in line


def test_script_sample_links_exits_2_and_writes_nothing_for_what_it_refuses(m5, capsys):
    proposed = m5["out"].parent / "proposed-by-hand.jsonl"
    proposed.parent.mkdir(parents=True, exist_ok=True)
    proposed.write_text("".join(json.dumps(line) + "\n" for line in _m5_proposed()), encoding="utf-8")
    assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "held_out", "--key", "final-links", "--out", m5["prefix"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "a line of a tuning meeting in a sample of class held_out" in captured.err
    assert list(m5["out"].parent.iterdir()) == [proposed]


def test_script_sample_links_takes_its_limits_and_the_clips_to_leave_out(m5, capsys):
    proposed = m5["out"].parent / "proposed-by-hand.jsonl"
    proposed.parent.mkdir(parents=True, exist_ok=True)
    proposed.write_text("".join(json.dumps(line) + "\n" for line in _m5_proposed()), encoding="utf-8")
    assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"],
                   "--class", "tuning", "--key", "k", "--per-method", "2", "--unlinked-per-year", "3",
                   "--leave-out", "936", "--out", m5["prefix"]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert printed[0] == "lines=76 of clips left out=4 of years not named=0 of votes passed over=0"
    assert printed[6] == "text: links=40 drawn=2 short of 2=0"
    assert printed[11] == "text+series: links=0 drawn=0 short of 2=2"
    assert printed[16] == "text+fact: links=0 drawn=0 short of 2=2"
    assert printed[17:21] == ["consent_section: votes=1 with a link drawn=1 most links drawn of one vote=2",
                              "2010: votes with no link=28 drawn=3 short of 3=0",
                              "tuning: meetings=1 with a row=1", "rows=9 links=6 votes with no link=3"]


# The comparison.

def _m5_filled(blind: list[dict], answers: dict) -> list[dict]:
    """The blind rows as cells, each with an `item`: the answer given for its (vote, asks), else `none`."""
    return [{**{k: "" if v is None else str(v) for k, v in row.items()},
             "item": answers.get((row["vote_id"], row["asks"]), "none")} for row in blind]


def _m5_cells(rows: list[dict]) -> list[dict]:
    return [{k: "" if v is None else str(v) for k, v in row.items()} for row in rows]


def test_a_reading_of_the_sample_is_set_against_the_proposals(m5):
    from docket.services.vote_pilot import compare_links

    sample = _m5_sample(m5)
    keyed = _m5_cells(sample["rows"])
    text_votes = [row["vote_id"] for row in sample["rows"] if row["stratum"] == "text"]
    amount_votes = [row["vote_id"] for row in sample["rows"] if row["stratum"] == "amount"]
    none_votes = [row["vote_id"] for row in sample["rows"] if row["item_id"] is None]
    answers = {(vote, ""): "4" for vote in text_votes}
    answers[(text_votes[0], "")] = "3"            # another item
    answers[(text_votes[1], "")] = "none"         # no item at all
    answers[(text_votes[2], "")] = " 4 "          # the space around a cell is no difference
    answers.update({(amount_votes[0], ""): "2", (amount_votes[1], ""): "02", (amount_votes[2], ""): "2"})
    answers.update({(2000, "1"): "yes", (2000, "2"): "no", (2000, "3"): "YES"})
    answers.update({(none_votes[0], ""): "4", (none_votes[1], ""): "-", (none_votes[2], ""): ""})
    filled = _m5_filled(sample["blind"], answers)
    filled = [{**row, "item": "None"} if row["vote_id"] == str(none_votes[2]) else row for row in filled]
    out = compare_links(filled, keyed)
    verdict = {(row["vote_id"], row["item_id"]): row["proposed"] for row in out}
    assert verdict[(str(text_votes[0]), "804")] == "differs" and verdict[(str(text_votes[1]), "804")] == "differs"
    assert all(verdict[(str(vote), "804")] == "right" for vote in text_votes[2:])
    assert [verdict[(str(vote), "802")] for vote in amount_votes] == ["right", "differs", "right"]
    assert [verdict[("2000", item)] for item in ("801", "802", "803")] == ["right", "differs", "right"]
    assert verdict[(str(none_votes[0]), "")] == "should link"
    assert all(verdict[(str(vote), "")] == "right" for vote in none_votes[1:])
    # Nothing else of a keyed row is changed, and the rows given are not written into.
    assert [{**row, "proposed": ""} for row in out] == keyed
    assert all(row["proposed"] == "" for row in keyed)


def test_the_comparison_of_links_refuses_a_row_not_read_and_files_of_other_rows(m5):
    from docket.services.vote_pilot import compare_links

    sample = _m5_sample(m5)
    keyed = _m5_cells(sample["rows"])
    filled = _m5_filled(sample["blind"], {})
    unread = [{**row, "item": " "} if row["n"] in ("2", "5") else row for row in filled]
    with pytest.raises(ValueError, match="no item on rows 2, 5 of the blind file"):
        compare_links(unread, keyed)
    with pytest.raises(ValueError, match="the two files do not hold the same rows"):
        compare_links(filled[:-1], keyed)
    with pytest.raises(ValueError, match="the two files do not hold the same rows"):
        compare_links([{**filled[0], "vote_id": "1"}, *filled[1:]], keyed)


def test_script_compare_links_writes_the_verdicts_into_the_keyed_file(m5, capsys):
    _sheet, blind, keyed = _m5_draw(m5, capsys)
    capsys.readouterr()
    before = keyed.read_bytes()
    assert _script("compare-links", "--blind", blind, "--keyed", keyed) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "no item on rows 1, 2, 3, " in captured.err and keyed.read_bytes() == before

    from docket.services.vote_pilot import BLIND_LINK_COLUMNS

    table = _table(blind)
    keyed_table = _table(keyed)
    rows = []
    for cells, key in zip(table[1:], keyed_table[1:]):
        row = dict(zip(BLIND_LINK_COLUMNS, cells))
        if key[5] != "link":
            row["item"] = "4" if key[2] == "7000" else "none"
        elif key[6] == "consent_section":
            row["item"] = "no" if row["asks"] == "2" else "yes"
        else:
            row["item"] = key[9]
        row["quote"] = "the words of the minutes"
        rows.append(row)
    blind.write_text("".join("\t".join(line) + "\n" for line in [table[0], *[[row[c] for c in BLIND_LINK_COLUMNS]
                                                                             for row in rows]]), encoding="utf-8")
    assert _script("compare-links", "--blind", blind, "--keyed", keyed) == 0
    sampled_7000 = any(cells[2] == "7000" for cells in keyed_table[1:])
    should = 1 if sampled_7000 else 0
    assert capsys.readouterr().out.splitlines() == [
        f"rows=60 right={59 - should} differs=1 should link={should}",
        f"stratum 2010: rows=20 right={20 - should} differs=0 should link={should}",
        "stratum 2016: rows=4 right=4 differs=0 should link=0",
        "stratum amount: rows=3 right=3 differs=0 should link=0",
        "stratum consent_section: rows=3 right=2 differs=1 should link=0",
        "stratum text: rows=30 right=30 differs=0 should link=0",
        f"wrote: {keyed} rows=60",
    ]
    after = _table(keyed)
    assert [cells[:11] + cells[12:] for cells in after] == [cells[:11] + cells[12:] for cells in keyed_table]
    assert {cells[11] for cells in after[1:]} == ({"right", "differs", "should link"} if should else {"right", "differs"})
    # The files given the wrong way round are refused, and the keyed file is left as it was.
    written = keyed.read_bytes()
    assert _script("compare-links", "--blind", keyed, "--keyed", keyed) == 2
    assert "is not a blind file" in capsys.readouterr().err
    assert _script("compare-links", "--blind", blind, "--keyed", blind) == 2
    assert "is not a keyed file" in capsys.readouterr().err and keyed.read_bytes() == written


# --- Plan `birmingham-vote-linking-fixes`, M6: a sample over several classes, a size for each method, a
# cap for each consent vote, every vote proposed no item, votes and years passed over, a sheet that shows
# the head and the foot of long words; and `merge-readings`, one blind table from two readings and a third.
# The lines are built here or are the proposals of two tuning meetings of the old years (clips 944 and
# 1602, whose minutes and item lines the matcher's tests keep). No line of a held meeting is read.

def _m6_consent_items(count: int = 10) -> list[dict]:
    return [_m5_item("448", "2010-02-16", 900 + n, 20 + n, f"A Resolution fixing assessment number {n}.", consent=True)
            for n in range(count)]


def _m6_consent_lines() -> list[dict]:
    """Three consent agenda votes of five, four and one links, at the consent vote of clip 448."""
    base = next(line for line in _m5_proposed() if line["vote_id"] == 2000)
    return [{**base, "vote_id": 2000, "item_ids": [900, 901, 902, 903, 904]},
            {**base, "vote_id": 2001, "item_ids": [905, 906, 907, 908]},
            {**base, "vote_id": 2002, "item_ids": [909]}]


def _m6_strata(sample: dict) -> dict:
    strata = [row["stratum"] for row in sample["rows"]]
    return {stratum: strata.count(stratum) for stratum in sorted(set(strata))}


def test_one_sample_is_drawn_over_the_two_held_classes_together(m5):
    from docket.services.vote_pilot import sample_links

    lines = [*_m5_rematch(m5, "held_out")["lines"], *_m5_rematch(m5, "reserve")["lines"]]
    sample = sample_links(lines, M5_ITEMS, ("held_out", "reserve"), m5["cache"], "fixes-final")
    assert sorted((row["clip"], row["vote_id"], row["stratum"]) for row in sample["rows"]) == [
        ("441", 4410, "text"), ("441", 4411, "2010"), ("443", 4430, "text")]
    assert sample["counts"]["meetings"] == {"held_out": {"meetings": 1, "with_a_row": 1},
                                            "reserve": {"meetings": 1, "with_a_row": 1}}
    assert sample["counts"]["lines"] == 3
    # One class given as a list is the class given by its name.
    assert sample_links(lines[:1], M5_ITEMS, ["held_out"], m5["cache"], "k")["rows"] == sample_links(
        lines[:1], M5_ITEMS, "held_out", m5["cache"], "k")["rows"]
    # A class named that holds no line is counted as holding none.
    only = sample_links(lines[:1], M5_ITEMS, ("held_out", "reserve"), m5["cache"], "k")["counts"]["meetings"]
    assert only == {"held_out": {"meetings": 1, "with_a_row": 1}, "reserve": {"meetings": 0, "with_a_row": 0}}


def test_a_sample_of_several_classes_refuses_what_is_not_of_them(m5):
    from docket.services.vote_pilot import sample_links

    held = _m5_rematch(m5, "held_out")["lines"]
    reserve = _m5_rematch(m5, "reserve")["lines"]
    tuning = _m5_proposed()[:1]
    with pytest.raises(ValueError, match="a line of a reserve meeting in a sample of class held_out"):
        sample_links([*held, *reserve], M5_ITEMS, ("held_out",), m5["cache"], "k")
    with pytest.raises(ValueError, match="a line of a tuning meeting in a sample of classes held_out, reserve"):
        sample_links([*held, *reserve, *tuning], M5_ITEMS, ("held_out", "reserve"), m5["cache"], "k")
    # Tuning meetings and held meetings are never one sample, whatever the lines.
    for classes in (("tuning", "held_out"), ("reserve", "tuning"), ("held_out", "reserve", "tuning")):
        with pytest.raises(ValueError, match="class tuning with a held class"):
            sample_links(held, M5_ITEMS, classes, m5["cache"], "k")
    with pytest.raises(ValueError, match="class held: a class is one of"):
        sample_links(held, M5_ITEMS, ("held_out", "held"), m5["cache"], "k")
    with pytest.raises(ValueError, match="no class named"):
        sample_links(held, M5_ITEMS, (), m5["cache"], "k")
    with pytest.raises(ValueError, match="a line of clip 952, which shares its minutes"):
        sample_links([*held, *reserve, {**held[0], "vote_id": 1, "clip": "952"}], M5_ITEMS, ("held_out", "reserve"),
                     m5["cache"], "k")
    # A twin of the second class named is refused as one of the first is.
    with pytest.raises(ValueError, match="a line of clip 953, which shares its minutes"):
        sample_links([*held, {**reserve[0], "vote_id": 1, "clip": "953"}], M5_ITEMS, ("held_out", "reserve"),
                     m5["cache"], "k")


def test_a_vote_that_stands_on_two_lines_is_refused(m5):
    lines = _m5_proposed()
    with pytest.raises(ValueError, match="vote 1003 stands on two lines"):
        _m5_sample(m5, lines=[*lines, lines[3]])


def test_a_method_takes_its_own_size_where_one_is_given(m5):
    sample = _m5_sample(m5, per_method=2, method_sizes={"text": 5, "amount": 1}, unlinked_per_year=0)
    assert _m6_strata(sample) == {"amount": 1, "consent_section": 2, "text": 5}
    lowest = sorted(range(1000, 1040), key=lambda vote: _m5_link_key("tuning-links-1", vote, 804))[:5]
    assert sorted(row["vote_id"] for row in sample["rows"] if row["stratum"] == "text") == sorted(lowest)
    sizes = sample["counts"]["sizes"]
    assert (sizes["text"], sizes["amount"], sizes["consent_section"], sizes["text+series"]) == (5, 1, 2, 2)
    # A size over what there is draws all there is; a size of none draws none.
    sample = _m5_sample(m5, per_method=2, method_sizes={"text": 100, "consent_section": 0}, unlinked_per_year=0)
    assert _m6_strata(sample) == {"amount": 2, "text": 40}
    with pytest.raises(ValueError, match="method words: a method is one of consent_section, consent_stretch, amount"):
        _m5_sample(m5, method_sizes={"words": 5})


def test_no_consent_vote_gives_more_links_than_the_cap(m5):
    from docket.services.vote_pilot import sample_links

    lines, items = _m6_consent_lines(), [*M5_ITEMS, *_m6_consent_items()]
    links = sorted(((vote["vote_id"], item) for vote in lines for item in vote["item_ids"]),
                   key=lambda link: _m5_link_key("k", *link))

    def drawn(**more) -> list[tuple]:
        sample = sample_links(lines, items, "tuning", m5["cache"], "k", **more)
        return sorted(((row["vote_id"], row["item_id"]) for row in sample["rows"]),
                      key=lambda link: _m5_link_key("k", *link))

    assert drawn() == links                                          # no cap: all ten
    capped = drawn(consent_per_vote=2)
    assert [vote for vote, _item in capped].count(2000) == 2 and [vote for vote, _item in capped].count(2001) == 2
    assert len(capped) == 5 and (2002, 909) in capped
    # The links a vote gives are its own with the lowest md5, and a link passed over for the cap gives its
    # place to the next of another vote: three are drawn where the size is three.
    expected, taken = [], {}
    for vote, item in links:
        if taken.get(vote, 0) < 1 and len(expected) < 3:
            expected.append((vote, item))
            taken[vote] = taken.get(vote, 0) + 1
    assert drawn(consent_per_vote=1, method_sizes={"consent_section": 3}) == expected and len(expected) == 3
    assert drawn(consent_per_vote=1, method_sizes={"consent_section": 2}) == expected[:2]
    counts = sample_links(lines, items, "tuning", m5["cache"], "k", consent_per_vote=2)["counts"]
    assert (counts["consent_votes"], counts["consent_votes_drawn"], counts["consent_most"]) == (3, 3, 2)
    assert (counts["links"]["consent_section"], counts["drawn"]["consent_section"]) == (10, 5)
    counts = sample_links(lines, items, "tuning", m5["cache"], "k", consent_per_vote=4,
                          method_sizes={"consent_section": 1})["counts"]
    assert (counts["consent_votes"], counts["consent_votes_drawn"], counts["consent_most"]) == (3, 1, 1)
    # The cap is the consent agenda's alone: forty votes of one item by `text` are not held to it, nor would
    # a vote of another method that held two items be.
    assert _m6_strata(_m5_sample(m5, consent_per_vote=1))["text"] == 30
    two = [{**line, "item_ids": [801, 802]} if line["vote_id"] == 3000 else line for line in _m5_proposed()]
    assert _m6_strata(_m5_sample(m5, lines=two, consent_per_vote=1))["amount"] == 4
    with pytest.raises(ValueError, match="at most 0 links of a consent vote"):
        drawn(consent_per_vote=0)


def test_every_vote_proposed_no_item_is_drawn_beside_the_unlinked_of_each_year(m5):
    sample = _m5_sample(m5, unlinked_per_year=3, all_no_item=True, per_method=1)
    assert _m6_strata(sample) == {"2010": 3, "2016": 3, "amount": 1, "consent_section": 1, "no_item": 2, "text": 1}
    rows = sample["rows"]
    assert sorted(row["vote_id"] for row in rows if row["stratum"] == "no_item") == [5000, 5001]
    assert all(row["proposal"] == "no_item" and row["item_id"] is None for row in rows if row["stratum"] == "no_item")
    # The votes of a year are then drawn from those proposed `unlinked` alone.
    unlinked = [*range(4000, 4025), 7000]
    lowest = sorted(unlinked, key=lambda vote: _m5_link_key("tuning-links-1", vote, ""))[:3]
    assert sorted(row["vote_id"] for row in rows if row["stratum"] == "2010") == sorted(lowest)
    assert all(row["proposal"] == "unlinked" for row in rows if row["stratum"] in ("2010", "2016"))
    counts = sample["counts"]
    assert (counts["unlinked"], counts["unlinked_drawn"]) == ({"2010": 26, "2016": 4}, {"2010": 3, "2016": 3})
    assert (counts["no_item"], counts["no_item_drawn"]) == (2, 2)
    # With no unlinked vote asked for, every vote proposed no item is still drawn.
    assert _m6_strata(_m5_sample(m5, unlinked_per_year=0, all_no_item=True, per_method=0)) == {"no_item": 2}
    # Without it a vote proposed no item is one of its year's votes with no link, as before.
    plain = _m5_sample(m5, unlinked_per_year=28, per_method=0)
    assert _m6_strata(plain) == {"2010": 28, "2016": 4} and plain["counts"]["no_item_drawn"] == 2
    # The rows stand in the order of the md5 all the same.
    keys = [_m5_link_key("tuning-links-1", row["vote_id"], row["item_id"] if row["item_id"] is not None else "")
            for row in rows]
    assert keys == sorted(keys)


def test_the_votes_named_are_passed_over(m5):
    passed = {*range(1000, 1010), 2000, 5000, 4001}
    sample = _m5_sample(m5, exclude_votes=passed, all_no_item=True)
    assert not passed & {row["vote_id"] for row in sample["rows"]}
    counts = sample["counts"]
    assert (counts["passed_over"], counts["left_out"], counts["other_years"]) == (13, 0, 0)
    assert (counts["links"]["text"], counts["links"]["consent_section"], counts["no_item"]) == (30, 0, 1)
    assert counts["unlinked"]["2010"] == 25
    assert _m6_strata(sample) == {"2010": 20, "2016": 4, "amount": 3, "no_item": 1, "text": 30}
    # An id as a string names the same vote; a vote that is on no line is passed over without a word.
    again = _m5_sample(m5, exclude_votes=[str(vote) for vote in sorted(passed)] + ["99"], all_no_item=True)
    assert again["rows"] == sample["rows"]


def test_a_draw_of_the_years_named_holds_no_line_of_another_year(m5):
    # The years of the measurement and two years left out whole (2009 and 2014), whose lines stand in the same file.
    lines = []
    for n, year in enumerate(("2009", "2013", "2014", "2018", "2021")):
        for line in _m5_proposed():
            lines.append({**line, "vote_id": line["vote_id"] + 10_000 * (n + 1),
                          "meeting_date": year + line["meeting_date"][4:]})
    named = ("2013", "2018", "2021")
    sample = _m5_sample(m5, lines=lines, years=named, all_no_item=True, consent_per_vote=2)
    assert {row["meeting_date"][:4] for row in sample["rows"]} == set(named)
    assert {row["meeting_date"][:4] for row in sample["blind"]} == set(named)
    counts = sample["counts"]
    assert (counts["lines"], counts["other_years"], counts["left_out"], counts["passed_over"]) == (380, 152, 0, 0)
    assert sorted(counts["unlinked"]) == sorted(counts["unlinked_drawn"]) == list(named)
    # What there is to draw is counted over the years named alone: three years of forty links by `text`.
    assert (counts["links"]["text"], counts["links"]["consent_section"], counts["no_item"]) == (120, 9, 6)
    assert counts["consent_votes"] == 3 and counts["meetings"] == {"tuning": {"meetings": 2, "with_a_row": 2}}
    # The draw of three years is not the draw of five cut down: it is drawn from the lines of the three.
    lowest = sorted((line["vote_id"] for line in lines if line["method"] == "text" and line["meeting_date"][:4] in named),
                    key=lambda vote: _m5_link_key("tuning-links-1", vote, 804))[:30]
    assert sorted(row["vote_id"] for row in sample["rows"] if row["stratum"] == "text") == sorted(lowest)
    # A year as a number is the year; with no year named every year is drawn from.
    assert _m5_sample(m5, lines=lines, years=(2013, 2018, 2021), all_no_item=True, consent_per_vote=2)["rows"] == sample["rows"]
    every = _m5_sample(m5, lines=lines)
    assert {row["meeting_date"][:4] for row in every["rows"]} == {"2009", "2013", "2014", "2018", "2021"}
    assert every["counts"]["other_years"] == 0
    # A clip left out and a year not named are counted apart.
    counts = _m5_sample(m5, lines=lines, years=named, leave_out=("936",))["counts"]
    assert (counts["left_out"], counts["other_years"]) == (20, 144)
    with pytest.raises(ValueError, match="year 21: a year is four digits"):
        _m5_sample(m5, lines=lines, years=("2013", "21"))


def test_a_blind_row_says_where_its_words_begin_in_the_minutes(m5):
    sample = _m5_sample(m5, all_no_item=True)
    text = M5_MINUTES["448"]
    blind = {(row["vote_id"], row["asks"]): row for row in sample["blind"] if row["clip"] == "448"}
    for row in blind.values():
        first = row["words"].split("\n\n")[0][:80]
        assert text[row["at"]:].startswith(first), row["vote_id"]
    text_vote = next(row["vote_id"] for row in sample["rows"] if row["stratum"] == "text")
    assert blind[(text_vote, "")]["at"] == text.index("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 2-10")
    assert text[blind[(2000, "1")]["at"]:].rstrip("\n").startswith(blind[(2000, "1")]["words"])
    assert text[blind[(5000, "")]["at"]:].startswith("\nCouncilmember Abbott made a motion to go into recess")


def _m6_old_years() -> tuple[list[dict], list[dict]]:
    """The passages lines and the item lines of clips 944 (2016) and 1602 (2022), two tuning meetings."""
    from docket.analysis.minutes_parser import parse_minutes
    from docket.services.pilot_snapshot import meeting_class

    lines, items = [], []
    for clip, day in (("944", "2016-02-23"), ("1602", "2022-10-25")):
        assert meeting_class(clip) == "tuning"
        text = (PILOT_MINUTES / f"minutes-{clip}.txt").read_text(encoding="utf-8")
        for index, vote in enumerate(parse_minutes(text).votes):
            lines.append({"vote_id": int(clip) * 100 + index, "clip": clip, "meeting_date": day, "class": "tuning",
                          "index": index, "tally": text[vote.tally_start:vote.block_end].strip(), "item_ids": []})
        path = PILOT_MINUTES.parents[1] / "items" / "pilot" / f"items-{clip}.jsonl"
        items += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return lines, items


def test_the_rehearsals_arguments_on_the_tuning_lines_of_two_old_years():
    from docket.services.vote_pilot import rematch, sample_links

    lines, items = _m6_old_years()
    proposed = rematch(lines, items, "tuning", PILOT_MINUTES)["lines"]
    assert {(line["meeting_date"][:4], line["method"]) for line in proposed if line["method"] == "consent_section"} == {
        ("2016", "consent_section"), ("2022", "consent_section")}
    more = {"per_method": 20, "method_sizes": {"consent_section": 30}, "consent_per_vote": 2, "unlinked_per_year": 10,
            "all_no_item": True}
    both = sample_links(proposed, items, "tuning", PILOT_MINUTES, "fixes-rehearsal-1", **more)
    # Two consent votes of 24 and 21 links give two rows each, where thirty were asked.
    assert both["counts"]["links"]["consent_section"] == 45 and both["counts"]["drawn"]["consent_section"] == 4
    assert (both["counts"]["consent_votes"], both["counts"]["consent_votes_drawn"], both["counts"]["consent_most"]) == (2, 2, 2)
    assert both["counts"]["drawn"]["text"] == 16 and both["counts"]["drawn"]["amount"] == 7
    assert both["counts"]["meetings"] == {"tuning": {"meetings": 2, "with_a_row": 2}}
    one = sample_links(proposed, items, "tuning", PILOT_MINUTES, "fixes-rehearsal-1", years=("2022",), **more)
    assert {row["clip"] for row in one["rows"]} == {"1602"} and list(one["agendas"]) == ["1602"]
    assert one["counts"]["other_years"] == 22 and one["counts"]["drawn"]["consent_section"] == 2
    assert one["counts"]["drawn"] == {**{method: 0 for method in one["counts"]["drawn"]}, "consent_section": 2,
                                      "amount": 4, "case_number": 2, "cited_number": 2, "text": 1, "text+fact": 1}
    assert one["counts"]["unlinked"] == {"2022": 3} and one["counts"]["no_item"] == 0
    assert one["counts"]["meetings"] == {"tuning": {"meetings": 1, "with_a_row": 1}}
    text = (PILOT_MINUTES / "minutes-1602.txt").read_text(encoding="utf-8")
    assert all(text[row["at"]:].startswith(row["words"][:200]) for row in one["blind"])
    assert sample_links(list(reversed(proposed)), items, "tuning", PILOT_MINUTES, "fixes-rehearsal-1", years=("2022",),
                        **more)["rows"] == one["rows"]


def _m6_proposed_file(m5: dict, lines=None, name: str = "proposed-by-hand.jsonl") -> Path:
    path = m5["out"].parent / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(line) + "\n" for line in (_m5_proposed() if lines is None else lines)),
                    encoding="utf-8")
    return path


def test_script_sample_links_takes_the_sizes_the_cap_the_votes_and_the_years(m5, capsys):
    lines = [*_m5_proposed(), *[{**line, "vote_id": line["vote_id"] + 10_000, "meeting_date": "2014" + line["meeting_date"][4:]}
                               for line in _m5_proposed()]]
    proposed = _m6_proposed_file(m5, lines)
    passed = m5["out"].parent / "passed.txt"
    passed.write_text("1000\n1001\n\n1002\n", encoding="utf-8")
    argv = ("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"], "--class", "tuning",
            "--key", "fixes-rehearsal-1", "--per-method", "4", "--method-size", "consent_section=2", "--method-size",
            "text=6", "--consent-per-vote", "1", "--unlinked-per-year", "5", "--all-no-item", "--exclude-votes", passed,
            "--year", "2010", "--year", "2016", "--out", m5["prefix"])
    assert _script(*argv) == 0
    sheet, blind, keyed = Path(f"{m5['prefix']}-blind.md"), Path(f"{m5['prefix']}-blind.tsv"), Path(f"{m5['prefix']}.tsv")
    assert capsys.readouterr().out.splitlines() == [
        "lines=152 of clips left out=0 of years not named=76 of votes passed over=3",
        "consent_section: links=3 drawn=1 short of 2=1",
        "consent_stretch: links=0 drawn=0 short of 4=4",
        "amount: links=3 drawn=3 short of 4=1",
        "case_number: links=0 drawn=0 short of 4=4",
        "cited_number: links=0 drawn=0 short of 4=4",
        "text: links=37 drawn=6 short of 6=0",
        "amount+order: links=0 drawn=0 short of 4=4",
        "case_number+order: links=0 drawn=0 short of 4=4",
        "cited_number+order: links=0 drawn=0 short of 4=4",
        "text+order: links=0 drawn=0 short of 4=4",
        "text+series: links=0 drawn=0 short of 4=4",
        *(f"{method}: links=0 drawn=0 short of 4=4" for method in MATTER_METHODS),
        "consent_section: votes=1 with a link drawn=1 most links drawn of one vote=1 (at most 1)",
        "2010: votes left unlinked=26 drawn=5 short of 5=0",
        "2016: votes left unlinked=4 drawn=4 short of 5=1",
        "no_item: votes=2 drawn=2",
        "tuning: meetings=2 with a row=2",
        "rows=21 links=10 votes with no link=11",
        f"wrote: {sheet} rows=21", f"wrote: {blind} rows=21", f"wrote: {keyed} rows=21",
    ]
    keyed_table = _table(keyed)
    assert {cells[4][:4] for cells in keyed_table[1:]} == {"2010", "2016"}
    assert not {"1000", "1001", "1002"} & {cells[2] for cells in keyed_table[1:]}
    assert sorted(cells[1] for cells in keyed_table[1:]).count("no_item") == 2
    # The blind pair says of no row that it was proposed no item.
    for body in (sheet.read_text(encoding="utf-8"), blind.read_text(encoding="utf-8")):
        assert "no_item" not in body and "MARKER" not in body
    # A second run writes the same bytes.
    before = [path.read_bytes() for path in (sheet, blind, keyed)]
    assert _script(*argv) == 0
    assert [path.read_bytes() for path in (sheet, blind, keyed)] == before


def test_script_sample_links_reads_the_votes_to_pass_over_from_a_table_with_a_vote_id_column(m5, capsys):
    proposed = _m6_proposed_file(m5)
    assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"], "--class",
                   "tuning", "--key", "fixes-rehearsal-1", "--out", m5["prefix"]) == 0
    first = _table(Path(f"{m5['prefix']}.tsv"))
    votes = {cells[2] for cells in first[1:]}
    capsys.readouterr()
    # The first sample's keyed file or its blind table names the votes of a second draw to pass over.
    for table in (Path(f"{m5['prefix']}.tsv"), Path(f"{m5['prefix']}-blind.tsv")):
        second = m5["out"].parent / "second"
        assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"], "--class",
                       "tuning", "--key", "fixes-rehearsal-2", "--exclude-votes", table, "--out", second) == 0
        printed = capsys.readouterr().out.splitlines()
        assert printed[0] == f"lines=76 of clips left out=0 of years not named=0 of votes passed over={len(votes)}"
        assert not votes & {cells[2] for cells in _table(Path(f"{second}.tsv"))[1:]}
    bad = m5["out"].parent / "bad.txt"
    bad.write_text("1000\nvote 7\n", encoding="utf-8")
    assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"], "--class",
                   "tuning", "--key", "k", "--exclude-votes", bad, "--out", m5["out"].parent / "third") == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "line 2 is no vote id" in captured.err
    assert not Path(f"{m5['out'].parent / 'third'}.tsv").exists()


def test_script_sample_links_draws_one_sample_from_two_files_of_two_classes(m5, capsys):
    held, reserve = m5["out"].parent / "held.jsonl", m5["out"].parent / "reserve.jsonl"
    for klass, path in (("held_out", held), ("reserve", reserve)):
        assert _script("rematch", "--passages", m5["passages"], "--items", m5["items"], "--cache", m5["cache"],
                       "--class", klass, "--out", path) == 0
    capsys.readouterr()
    argv = ("sample-links", "--proposed", held, "--proposed", reserve, "--items", m5["items"], "--cache", m5["cache"],
            "--class", "held_out", "--class", "reserve", "--key", "fixes-final", "--out", m5["prefix"])
    assert _script(*argv) == 0
    printed = capsys.readouterr().out.splitlines()
    assert printed[0] == "lines=3 of clips left out=0 of years not named=0 of votes passed over=0"
    assert printed[17:22] == ["consent_section: votes=0 with a link drawn=0 most links drawn of one vote=0",
                              "2010: votes with no link=1 drawn=1 short of 20=19",
                              "held_out: meetings=1 with a row=1", "reserve: meetings=1 with a row=1",
                              "rows=3 links=2 votes with no link=1"]
    assert {cells[3] for cells in _table(Path(f"{m5['prefix']}.tsv"))[1:]} == {"441", "443"}
    # The two files with one of their classes named, and a tuning file beside a held class, are refused whole.
    assert _script(*argv[:11], "--key", "k", "--out", m5["out"].parent / "no") == 2
    assert "a line of a reserve meeting in a sample of class held_out" in capsys.readouterr().err
    assert _script("sample-links", "--proposed", held, "--items", m5["items"], "--cache", m5["cache"], "--class",
                   "held_out", "--class", "tuning", "--key", "k", "--out", m5["out"].parent / "no") == 2
    assert "class tuning with a held class" in capsys.readouterr().err
    assert _script("sample-links", "--proposed", held, "--items", m5["items"], "--cache", m5["cache"], "--class",
                   "held_out", "--method-size", "text", "--key", "k", "--out", m5["out"].parent / "no") == 2
    assert "--method-size text: METHOD=N" in capsys.readouterr().err
    assert not Path(f"{m5['out'].parent / 'no'}.tsv").exists()


def test_the_sheet_shows_the_head_and_the_foot_of_long_words_where_a_length_is_given(m5, capsys):
    proposed = _m6_proposed_file(m5)
    argv = ("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"], "--class", "tuning",
            "--key", "tuning-links-1", "--out", m5["prefix"])
    assert _script(*argv) == 0
    whole = Path(f"{m5['prefix']}-blind.md").read_text(encoding="utf-8")
    tables = [Path(f"{m5['prefix']}-blind.tsv").read_bytes(), Path(f"{m5['prefix']}.tsv").read_bytes()]
    assert "not shown" not in whole and "offset" not in whole
    assert _script(*argv, "--words-shown", "120") == 0
    cut = Path(f"{m5['prefix']}-blind.md").read_text(encoding="utf-8")
    # The tables are the same; only the sheet is shorter.
    assert [Path(f"{m5['prefix']}-blind.tsv").read_bytes(), Path(f"{m5['prefix']}.tsv").read_bytes()] == tables
    assert len(cut) < len(whole)
    sample = _m5_sample(m5)
    row = next(row for row in sample["blind"] if not row["asks"] and len(row["words"]) > 240)
    section = cut.split(f"## {row['n']}. vote {row['vote_id']}, ")[1].split("\n## ")[0]
    words, at = row["words"], row["at"]
    assert (f"The minutes' words for the vote's unit ({len(words)} characters, from offset {at} of "
            f"`minutes-448.txt`; the first and the last 120 are shown):") in section
    assert f"    [... {len(words) - 240} characters not shown ...]\n" in section
    # What is shown is the first 120 characters and the last 120, no more and no less, each indented as a block.
    block = section.split("are shown):\n\n")[1].rstrip("\n").split("\n")
    marker = block.index(f"    [... {len(words) - 240} characters not shown ...]")
    assert block[:marker] == [("    " + line).rstrip() for line in words[:120].strip("\n").split("\n")]
    assert block[marker + 1:] == [("    " + line).rstrip() for line in words[-120:].strip("\n").split("\n")]
    # The words about a consent vote's tally are cut the same way.
    about = next(row for row in sample["blind"] if row["asks"])
    assert len(about["words"]) > 240
    consent_section = cut.split(f"## {about['n']}. vote {about['vote_id']}, ")[1].split("\n## ")[0]
    assert (f"The minutes' words around the vote's tally ({len(about['words'])} characters, from offset {about['at']} of "
            f"`minutes-448.txt`; the first and the last 120 are shown):") in consent_section
    assert f"    [... {len(about['words']) - 240} characters not shown ...]\n" in consent_section
    shown = "\n".join(line[4:] for line in section.split("\n") if line.startswith("    "))
    assert shown.startswith(words[:120].strip("\n").split("\n")[0]) and shown.rstrip("\n").endswith(words[-120:].split("\n")[-1])
    assert words[120:-120].strip().split("\n")[2] not in section
    # Words no longer than twice the length are whole, with the offset they begin at: at exactly twice, whole.
    assert _script(*argv, "--words-shown", str((len(words) + 1) // 2)) == 0
    longer = Path(f"{m5['prefix']}-blind.md").read_text(encoding="utf-8")
    section = longer.split(f"## {row['n']}. vote {row['vote_id']}, ")[1].split("\n## ")[0]
    assert (f"The minutes' words for the vote's unit ({len(words)} characters, from offset {at} of "
            f"`minutes-448.txt`):") in section and "not shown" not in section
    assert section.split("`minutes-448.txt`):\n\n")[1] == whole.split(
        f"## {row['n']}. vote {row['vote_id']}, ")[1].split("\n## ")[0].split(" characters):\n\n")[1]
    assert _script(*argv, "--words-shown", str((len(words) + 1) // 2 - 1)) == 0
    assert "not shown" in Path(f"{m5['prefix']}-blind.md").read_text(encoding="utf-8").split(
        f"## {row['n']}. vote {row['vote_id']}, ")[1].split("\n## ")[0]
    consent = next(row for row in sample["blind"] if row["asks"])
    assert _script(*argv, "--words-shown", "5000") == 0
    longer = Path(f"{m5['prefix']}-blind.md").read_text(encoding="utf-8")
    assert "not shown" not in longer and len(longer) > len(whole)
    section = longer.split(f"## {consent['n']}. vote {consent['vote_id']}, ")[1].split("\n## ")[0]
    assert (f"The minutes' words around the vote's tally ({len(consent['words'])} characters, from offset "
            f"{consent['at']} of `minutes-448.txt`):") in section
    # The item a consent row asks about is cut the same way, and the items of each meeting stand as they did.
    long_item = {**M5_ITEMS[0], "description": "A Resolution " + "fixing " * 80 + "the END."}
    m5["items"].write_text("".join(json.dumps(item) + "\n" for item in [long_item, *M5_ITEMS[1:]]), encoding="utf-8")
    assert _script(*argv, "--words-shown", "120") == 0
    cut = Path(f"{m5['prefix']}-blind.md").read_text(encoding="utf-8")
    assert f"Item 1 ({len(long_item['description'])} characters; the first and the last 120 are shown):" in cut
    assert f"    [... {len(long_item['description']) - 240} characters not shown ...]\n" in cut
    assert cut.split("## Items of clip 448")[1] == whole.replace(
        "A Resolution fixing a special assessment against 12 Elm Street.", " ".join(long_item["description"].split())[:300]
    ).split("## Items of clip 448")[1]
    assert _script(*argv, "--words-shown", "0") == 2
    assert "--words-shown 0: a length of at least 1" in capsys.readouterr().err


# merge-readings. A reading is a table of the blind columns, filled by one reader for the rows of its batch.

def _m6_reading(rows: list[dict], answers: dict, quote: str = "upon the roll being called", note: str = "") -> list[dict]:
    """The blind rows named by `answers` (by `n`), as cells, each with its answer."""
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS

    out = []
    for row in rows:
        if row["n"] in answers:
            cells = {column: "" if row[column] is None else str(row[column]) for column in BLIND_LINK_COLUMNS}
            out.append({**cells, "item": answers[row["n"]], "quote": quote, "note": note})
    return out


def _m6_blind(m5: dict) -> list[dict]:
    """Six rows of clip 448: a consent row for each of items 1 to 3, then three rows that ask which item."""
    sample = _m5_sample(m5, per_method=3, unlinked_per_year=0, method_sizes={"amount": 0})
    rows = sorted(sample["blind"], key=lambda row: (not row["asks"], row["asks"], row["n"]))
    assert [bool(row["asks"]) for row in rows] == [True, True, True, False, False, False]
    return [{**row, "n": n} for n, row in enumerate(rows, start=1)]


def _m6_cells(rows: list[dict]) -> list[dict]:
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS

    return [{column: "" if row[column] is None else str(row[column]) for column in BLIND_LINK_COLUMNS} for row in rows]


def test_merge_takes_the_answer_two_readings_share(m5):
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS, merge_readings

    blind = _m6_blind(m5)
    a = _m6_reading(blind, {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}, quote="words A read", note="A's note")
    b = _m6_reading(blind, {1: "YES", 2: " no ", 3: "yes", 4: "4", 5: "-", 6: " 4"}, quote="words B read")
    merged = merge_readings(a, b)
    assert merged["unsettled"] == [] and merged["differing"] == []
    rows = merged["rows"]
    assert [tuple(row) for row in rows] == [BLIND_LINK_COLUMNS] * 6
    assert [row["n"] for row in rows] == ["1", "2", "3", "4", "5", "6"]
    # The answer, the quotation and the note are A's, as A wrote them less the space about them.
    assert [row["item"] for row in rows] == ["yes", "no", "yes", "4", "none", "4"]
    assert {row["quote"] for row in rows} == {"words A read"} and {row["note"] for row in rows} == {"A's note"}
    assert [(row["vote_id"], row["clip"], row["meeting_date"], row["index"], row["asks"]) for row in rows] == [
        (row["vote_id"], row["clip"], row["meeting_date"], row["index"], row["asks"]) for row in _m6_cells(blind)]
    assert merged["counts"] == {
        "rows": 6, "same": 6, "differed": 0,
        "kinds": {"which item": {"rows": 3, "same": 3, "differed": 0}, "one item": {"rows": 3, "same": 3, "differed": 0}},
        "third": {"with_a": 0, "with_b": 0, "with_neither": 0}}
    # B's note stands beside A's where it says something else; the rows of a reading may come in any order.
    b_noted = [{**row, "note": "unsure: two items alike"} if row["n"] == "4" else row for row in b]
    rows = merge_readings(list(reversed(a)), b_noted)["rows"]
    assert [row["n"] for row in rows] == ["1", "2", "3", "4", "5", "6"]
    assert rows[3]["note"] == "A's note | unsure: two items alike" and rows[4]["note"] == "A's note"
    a_bare = [{**row, "note": ""} for row in a]
    assert merge_readings(a_bare, b_noted)["rows"][3]["note"] == "unsure: two items alike"
    assert merge_readings(a_bare, [{**row, "note": ""} for row in b])["rows"][3]["note"] == ""
    # A note the two wrote alike stands once.
    assert merge_readings(a, [{**row, "note": "A's note"} for row in b])["rows"][3]["note"] == "A's note"


def test_merge_takes_the_third_readings_answer_where_two_differ_and_says_so(m5):
    from docket.services.vote_pilot import DIFFERING_COLUMNS, merge_readings

    blind = _m6_blind(m5)
    a = _m6_reading(blind, {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}, quote="words A read", note="A's note")
    b = _m6_reading(blind, {1: "yes", 2: "yes", 3: "yes", 4: "3", 5: "2", 6: "04"}, quote="words B read", note="B's note")
    c = _m6_reading(blind, {2: "yes", 4: "4", 5: "1", 6: "4"}, quote="words C read", note="C's note")
    merged = merge_readings(a, b, c)
    rows = merged["rows"]
    assert [row["item"] for row in rows] == ["yes", "yes", "yes", "4", "1", "4"]
    assert [row["quote"] for row in rows] == ["words A read", "words C read", "words A read", "words C read",
                                              "words C read", "words C read"]
    assert rows[1]["note"] == "readers differed: A no, B yes; C's note"
    assert rows[4]["note"] == "readers differed: A none, B 2; C's note"
    assert rows[5]["note"] == "readers differed: A 4, B 04; C's note"
    assert rows[0]["note"] == "A's note | B's note"
    assert merged["unsettled"] == []
    assert merged["counts"] == {
        "rows": 6, "same": 2, "differed": 4,
        "kinds": {"which item": {"rows": 3, "same": 0, "differed": 3}, "one item": {"rows": 3, "same": 2, "differed": 1}},
        "third": {"with_a": 2, "with_b": 1, "with_neither": 1}}
    # The rows that differ, with both answers, quotations and notes, for the third reader.
    assert [tuple(row) for row in merged["differing"]] == [DIFFERING_COLUMNS] * 4
    assert DIFFERING_COLUMNS == ("n", "vote_id", "clip", "meeting_date", "index", "asks", "a_item", "a_quote", "a_note",
                                 "b_item", "b_quote", "b_note")
    second = merged["differing"][0]
    assert (second["n"], second["asks"], second["a_item"], second["a_quote"], second["a_note"], second["b_item"],
            second["b_quote"], second["b_note"]) == ("2", blind[1]["asks"], "no", "words A read", "A's note", "yes",
                                                      "words B read", "B's note")
    assert [row["n"] for row in merged["differing"]] == ["2", "4", "5", "6"]
    # A third reading with no note of its own.
    bare = merge_readings(a, b, [{**row, "note": ""} for row in c])["rows"]
    assert bare[1]["note"] == "readers differed: A no, B yes"


def test_merge_gives_no_table_while_a_differing_row_has_no_third_reading(m5):
    from docket.services.vote_pilot import merge_readings

    blind = _m6_blind(m5)
    a = _m6_reading(blind, {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"})
    b = _m6_reading(blind, {1: "yes", 2: "yes", 3: "yes", 4: "3", 5: "none", 6: "4"})
    merged = merge_readings(a, b)
    assert merged["rows"] is None and merged["unsettled"] == ["2", "4"]
    assert [row["n"] for row in merged["differing"]] == ["2", "4"]
    assert (merged["counts"]["same"], merged["counts"]["differed"]) == (4, 2)
    partly = merge_readings(a, b, _m6_reading(blind, {4: "4"}))
    assert partly["rows"] is None and partly["unsettled"] == ["2"]
    assert merge_readings(a, b, _m6_reading(blind, {2: "no", 4: "4"}))["rows"] is not None


def test_merge_refuses_readings_that_are_not_two_readings_of_the_same_rows(m5):
    from docket.services.vote_pilot import merge_readings

    blind = _m6_blind(m5)
    answers = {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}
    a, b = _m6_reading(blind, answers), _m6_reading(blind, answers)
    with pytest.raises(ValueError, match="rows 3, 5 are in A and not in B"):
        merge_readings(a, [row for row in b if row["n"] not in ("3", "5")])
    with pytest.raises(ValueError, match="rows 6 are in B and not in A"):
        merge_readings(a[:-1], b)
    with pytest.raises(ValueError, match="row 2 is read twice in B"):
        merge_readings(a, [*b, b[1]])
    with pytest.raises(ValueError, match="no item on rows 1, 4 of A"):
        merge_readings([{**row, "item": " "} if row["n"] in ("1", "4") else row for row in a], b)
    with pytest.raises(ValueError, match="row 2 of B asks about one item and is answered 4: yes or no"):
        merge_readings(a, [{**row, "item": "4"} if row["n"] == "2" else row for row in b])
    with pytest.raises(ValueError, match="row 5 of A asks which item and is answered yes: a printed number or none"):
        merge_readings([{**row, "item": "yes"} if row["n"] == "5" else row for row in a], b)
    for column in ("vote_id", "clip", "meeting_date", "index", "asks"):
        other = [{**row, column: "1"} if row["n"] == "3" else row for row in b]
        with pytest.raises(ValueError, match="row 3 is not the same row in A and in B"):
            merge_readings(a, other)
    differs = [{**row, "item": "3"} if row["n"] == "4" else row for row in b]
    with pytest.raises(ValueError, match="row 5 of C: A and B do not differ on it"):
        merge_readings(a, differs, _m6_reading(blind, {4: "4", 5: "none"}))
    with pytest.raises(ValueError, match="row 4 is not the same row in A and in C"):
        merge_readings(a, differs, [{**row, "clip": "936"} for row in _m6_reading(blind, {4: "4"})])
    with pytest.raises(ValueError, match="row 4 is read twice in C"):
        merge_readings(a, differs, _m6_reading(blind, {4: "4"}) * 2)
    with pytest.raises(ValueError, match="no item on rows 4 of C"):
        merge_readings(a, differs, _m6_reading(blind, {4: ""}))


def test_merge_holds_the_readings_to_the_table_as_drawn_where_it_is_given(m5):
    from docket.services.vote_pilot import merge_readings

    blind = _m6_blind(m5)
    table = _m6_cells(blind)
    answers = {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}
    a, b = _m6_reading(blind, answers), _m6_reading(blind, answers)
    # The merged rows stand in the table's order, whatever the order of their numbers.
    turned = [table[5], *table[:5]]
    assert [row["n"] for row in merge_readings(a, b, blind=turned)["rows"]] == ["6", "1", "2", "3", "4", "5"]
    assert [row["n"] for row in merge_readings(a, b)["rows"]] == ["1", "2", "3", "4", "5", "6"]
    seventh = {**table[5], "n": "7", "vote_id": "77"}
    with pytest.raises(ValueError, match="rows 7 of the table are in neither reading"):
        merge_readings(a, b, blind=[*table, seventh])
    with pytest.raises(ValueError, match="rows 6 of the readings are not in the table"):
        merge_readings(a, b, blind=table[:5])
    with pytest.raises(ValueError, match="row 2 of the readings is not the table's row 2"):
        merge_readings(a, b, blind=[{**row, "vote_id": "5"} if row["n"] == "2" else row for row in table])


def test_merge_checks_each_quotation_against_the_minutes_where_a_cache_is_given(m5):
    from docket.services.vote_pilot import merge_readings

    blind = _m6_blind(m5)
    answers = {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}
    stands = "which motion was seconded by Councilmember Austin, and upon the roll being called"
    a, b = _m6_reading(blind, answers, quote=stands), _m6_reading(blind, answers, quote="Ayes: Abbott, Austin, Hoyt Nays: None")
    assert merge_readings(a, b, cache_dir=m5["cache"])["rows"] is not None       # a line end is a space
    for quote, why in (("words that stand nowhere", "does not stand in the minutes of clip 448"),
                       ("", "is empty"), ("Ayes: Abbott, " * 15, "is over 200 characters")):
        wrong = [{**row, "quote": quote} if row["n"] == "5" else row for row in b]
        with pytest.raises(ValueError, match=f"the quotation of row 5 of B {why}"):
            merge_readings(a, wrong, cache_dir=m5["cache"])
        assert merge_readings(a, wrong)["rows"] is not None                         # with no cache nothing is checked
    with pytest.raises(ValueError, match="the quotation of row 1 of A does not stand in the minutes of clip 448"):
        merge_readings([{**row, "quote": "words A made up"} if row["n"] == "1" else row for row in a], b,
                       cache_dir=m5["cache"])
    differs = [{**row, "item": "3"} if row["n"] == "4" else row for row in b]
    with pytest.raises(ValueError, match="the quotation of row 4 of C does not stand in the minutes of clip 448"):
        merge_readings(a, differs, _m6_reading(blind, {4: "4"}, quote="not there"), cache_dir=m5["cache"])
    (m5["cache"] / "minutes-448.txt").unlink()
    with pytest.raises(ValueError, match="no minutes text of clip 448"):
        merge_readings(a, b, cache_dir=m5["cache"])


def _m6_write(path: Path, rows: list[dict], columns=None) -> Path:
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS

    columns = columns or BLIND_LINK_COLUMNS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join("\t".join(line) + "\n" for line in [list(columns), *[[row[c] for c in columns] for row in rows]]),
                    encoding="utf-8")
    return path


def test_script_merge_readings_writes_the_blind_table_from_each_readers_own_file(m5, capsys):
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS, DIFFERING_COLUMNS

    blind = _m6_blind(m5)
    d = m5["out"].parent
    table = _m6_write(d / "drawn-blind.tsv", _m6_cells(blind))
    quote = "upon the roll being called"
    # Set A is two readers' files, set B one; they differ on rows 2 and 4.
    a1 = _m6_write(d / "a-1.tsv", _m6_reading(blind, {1: "yes", 2: "no", 3: "yes"}))
    a2 = _m6_write(d / "a-2.tsv", _m6_reading(blind, {4: "4", 5: "none", 6: "4"}))
    b1 = _m6_write(d / "b-1.tsv", _m6_reading(blind, {1: "yes", 2: "yes", 3: "yes", 4: "none", 5: "none", 6: "4"}))
    out, differing = d / "merged-blind.tsv", d / "differing.tsv"
    argv = ("merge-readings", "--a", a1, "--a", a2, "--b", b1, "--blind", table, "--cache", m5["cache"], "--out", out)
    assert _script(*argv, "--differing", differing) == 2
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        "A: files=2 rows=6 | B: files=1 rows=6 | C: files=0 rows=0",
        "rows=6 the same=4 differed=2",
        "which item: rows=3 the same=2 differed=1",
        "one item: rows=3 the same=2 differed=1",
        "differed: 2 4",
        f"wrote: {differing} rows=2",
    ]
    assert "rows 2, 4 differ between A and B and have no third reading: no table is written" in captured.err
    assert not out.exists()
    rows = _table(differing)
    assert tuple(rows[0]) == DIFFERING_COLUMNS and [cells[0] for cells in rows[1:]] == ["2", "4"]
    assert rows[1][6:] == ["no", quote, "", "yes", quote, ""]
    # Without a file for them the rows that differ are named all the same, and nothing is written.
    assert _script(*argv) == 2
    assert "differed: 2 4" in capsys.readouterr().out and not out.exists()
    # The third reader's file settles them.
    c1 = _m6_write(d / "c-1.tsv", _m6_reading(blind, {2: "no", 4: "3"}, note="read the agenda"))
    assert _script(*argv, "--c", c1) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        "A: files=2 rows=6 | B: files=1 rows=6 | C: files=1 rows=2",
        "rows=6 the same=4 differed=2",
        "which item: rows=3 the same=2 differed=1",
        "one item: rows=3 the same=2 differed=1",
        "differed: 2 4",
        "the third reading: with A=1 with B=0 with neither=1",
        f"wrote: {out} rows=6",
    ]
    merged = _table(out)
    assert tuple(merged[0]) == BLIND_LINK_COLUMNS and len(merged) == 7
    assert [cells[6] for cells in merged[1:]] == ["yes", "no", "yes", "3", "none", "4"]
    assert merged[2][8] == "readers differed: A no, B yes; read the agenda"
    assert [cells[:6] for cells in merged[1:]] == [cells[:6] for cells in _table(table)[1:]]
    written = out.read_bytes()
    assert _script(*argv, "--c", c1) == 0 and out.read_bytes() == written
    capsys.readouterr()
    # What it refuses leaves the table as it was and prints nothing.
    _m6_write(b1, _m6_reading(blind, {1: "yes", 2: "yes", 3: "yes", 4: "none", 5: "none"}))
    assert _script(*argv, "--c", c1) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "rows 6 are in A and not in B" in captured.err and out.read_bytes() == written
    assert _script("merge-readings", "--a", out.with_name("differing.tsv"), "--b", b1, "--out", out) == 2
    assert "is not a reading file" in capsys.readouterr().err
    # The table as drawn and the minutes are each held to where they are given, and not where they are not.
    _m6_write(b1, _m6_reading(blind, {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}))
    plain = ("merge-readings", "--a", a1, "--a", a2, "--b", b1, "--out", out)
    assert _script(*plain) == 0
    longer = _m6_write(d / "longer-blind.tsv", [*_m6_cells(blind), {**_m6_cells(blind)[5], "n": "7", "vote_id": "77"}])
    assert _script(*plain, "--blind", longer) == 2
    assert "rows 7 of the table are in neither reading" in capsys.readouterr().err
    _m6_write(b1, _m6_reading(blind, {1: "yes", 2: "no", 3: "yes", 4: "4", 5: "none", 6: "4"}, quote="words B made up"))
    assert _script(*plain) == 0
    assert _script(*plain, "--cache", m5["cache"]) == 2
    assert "the quotation of row 1 of B does not stand in the minutes of clip 448" in capsys.readouterr().err


def test_a_merged_table_is_one_compare_links_takes(m5, capsys):
    proposed = _m6_proposed_file(m5)
    assert _script("sample-links", "--proposed", proposed, "--items", m5["items"], "--cache", m5["cache"], "--class",
                   "tuning", "--key", "fixes-rehearsal-1", "--per-method", "3", "--unlinked-per-year", "2", "--out",
                   m5["prefix"]) == 0
    from docket.services.vote_pilot import BLIND_LINK_COLUMNS

    blind, keyed = Path(f"{m5['prefix']}-blind.tsv"), Path(f"{m5['prefix']}.tsv")
    drawn = [dict(zip(BLIND_LINK_COLUMNS, cells)) for cells in _table(blind)[1:]]
    by_n = {cells[0]: cells for cells in _table(keyed)[1:]}

    def reading(wrong: set) -> list[dict]:
        rows = []
        for row in drawn:
            key = by_n[row["n"]]
            answer = ("yes" if row["asks"] else key[9]) if key[5] == "link" else "none"
            if row["n"] in wrong:
                answer = "no" if row["asks"] else "77"
            rows.append({**row, "item": answer, "quote": "upon the roll being called"})
        return rows

    d = m5["out"].parent
    a, b = _m6_write(d / "a.tsv", reading(set())), _m6_write(d / "b.tsv", reading({"1", "2"}))
    c = _m6_write(d / "c.tsv", [row for row in reading({"2"}) if row["n"] in ("1", "2")])
    merged = d / "read-blind.tsv"
    assert _script("merge-readings", "--a", a, "--b", b, "--c", c, "--blind", blind, "--out", merged) == 0
    capsys.readouterr()
    assert _script("compare-links", "--blind", merged, "--keyed", keyed) == 0
    assert capsys.readouterr().out.splitlines()[0] in ("rows=13 right=12 differs=1 should link=0",
                                                      "rows=13 right=12 differs=0 should link=1")
