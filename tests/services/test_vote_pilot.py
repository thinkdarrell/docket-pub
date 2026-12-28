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
    "roles": {"adoption": 0, "unanimous_consent": 1, "amend": 0, "substitute": 0, "defer": 0,
              "reconsider": 0, "consent_block": 0, "procedural": 1, "unknown": 1},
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
        ("roles: adoption=0 amend=0 consent_block=0 defer=0 procedural=1 reconsider=0 substitute=0 "
         "unanimous_consent=1 unknown=1"),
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
# by vote; the other texts are built here. Clips 447, 448, 451, 453, 454, 455 and 688 are
# `tuning` by the arithmetic of their ids, 952 is `held_out` and 953 `reserve`.

NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"


def _sections(number: str) -> str:
    """The body of a document: more than a stored vote's window of 1,500 characters, as minutes
    are, and its own number in every line, so that no two votes share a stored text."""
    return "".join(
        f"Section {i}. The Mayor is authorized to execute paving agreement {number} as presented.\n"
        for i in range(1, 27))


_MOVED = ("The resolution was read by the City Clerk, whereupon Councilmember Abbott moved its adoption, which motion\n"
          "was seconded by Councilmember Tyson, and upon the roll being called, the vote was as follows:\n")


def _printed(number: str, *, nays: str = "None", declared: str | None = "the resolution adopted",
             merged: bool = False, opens: bool = True) -> str:
    """One vote as the minutes print it: its document, the motion, the tally and the declaration.

    `merged` prints the `Nays:` label at the end of the `Ayes:` line, which the reading before
    the tally rule ran past; `opens` False prints the second motion of a pair and no document.
    """
    document = (f"The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. {number}\n"
                f"BE IT RESOLVED that agreement {number} be signed.\n" + _sections(number) + _MOVED)
    if not opens:
        document = _SAID + "the vote was as follows:\n"
    tally = f"Ayes: {NINE} Nays:\n{nays}\n" if merged else f"Ayes: {NINE}\nNays: {nays}\n"
    return document + tally + (_ANNOUNCED + declared + ".\n" if declared else "")


# Clip 688: a merged tally, a vote nobody stored, and the second vote of that vote's pair.
MINUTES_688 = (
    "REGULAR MEETING\n" + _printed("1001-16", merged=True)
    + _printed("1002-16", declared="the motion to give unanimous consent for adoption of said resolution adopted")
    + _printed("-", opens=False))
# Clip 447: a vote stored twice, and a resolution declared not adopted though nine voted for it.
MINUTES_447 = ("REGULAR MEETING\n" + _printed("2001-16") + _printed("2002-16", declared="the resolution NOT adopted"))
# Clips 453 and 454, of two days, were stored from one text.
MINUTES_TWINS = "REGULAR MEETING\n" + _printed("3001-10") + _printed("3002-10")
# Clip 952, held out: a resolution and a motion to amend it.
MINUTES_952 = ("REGULAR MEETING\n" + _printed("4001-16")
               + _printed("4002-16", declared="the motion to amend the resolution adopted"))
# Clip 953, reserve: one tally and nothing declared after it.
MINUTES_953 = "REGULAR MEETING\n" + _printed("5001-16", declared=None)
MINUTES_448 = "REGULAR MEETING\n" + _printed("6001-10")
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
    """Nine meetings with minutes votes, each in one of the states `plan_passages` gives a
    meeting or a vote, and votes that are not this window's or this city's."""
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

        # Clip 688, tuning, 2016. Stored: the merged block as the first reading read it; the
        # third vote; a row whose words no minutes hold. The second vote was never stored.
        b = s["b"] = _vote_meeting(cur, city, "688", date(2016, 3, 1))
        votes_688, first_688 = cached("688", MINUTES_688), votes_as_first_read(MINUTES_688)
        assert first_688[0].raw_text not in [vote.raw_text for vote in votes_688]       # the seed is a merged block
        s["b_merged"] = _store(cur, b, "688-vote-1", first_688[0])
        # The third vote opens no document and is stored with the number of its pair's.
        s["b_third"] = _store(cur, b, "688-vote-2", votes_688[2], number="1002-16")
        s["b_nowhere"] = _store(cur, b, "688-vote-3", votes_688[2], raw_text=NOWHERE)
        # A video vote that holds the words of a minutes vote of another day is nobody's twin.
        s["b_video"] = _store(cur, b, "688-ocr-1", votes_478[1], source="video_ocr")

        # Clip 447, tuning, 2016. The first vote stored twice; the second declared not adopted.
        c = s["c"] = _vote_meeting(cur, city, "447", date(2016, 5, 10))
        votes_447 = cached("447", MINUTES_447)
        s["c_first"] = _store(cur, c, "447-vote-1", votes_447[0])
        s["c_again"] = _store(cur, c, "447-vote-7", votes_447[0])
        s["c_second"] = _store(cur, c, "447-vote-2", votes_447[1], number="9999-16")
        # Clip 455, of the same day, holds the second vote word for word, and its minutes were
        # never fetched: two clips of one day share nothing that keeps either from being read.
        s["e"] = _vote_meeting(cur, city, "455", date(2016, 5, 10))
        s["e_vote"] = _store(cur, s["e"], "455-vote-1", votes_447[1])

        # Clips 453 and 454, tuning, two days of 2010 stored from one text.
        votes_twins = cached("453", MINUTES_TWINS)
        cached("454", MINUTES_TWINS)
        d1 = s["d1"] = _vote_meeting(cur, city, "453", date(2010, 3, 23))
        d2 = s["d2"] = _vote_meeting(cur, city, "454", date(2010, 3, 30))
        s["d_votes"] = [_store(cur, meeting, f"{clip}-vote-{n}", vote)
                        for meeting, clip in ((d1, "453"), (d2, "454")) for n, vote in enumerate(votes_twins, 1)]

        # Clip 448, tuning, 2010: its minutes are cached and the meeting has no minutes link.
        s["f"] = _vote_meeting(cur, city, "448", date(2010, 2, 16), link=False)
        s["f_vote"] = _store(cur, s["f"], "448-vote-1", cached("448", MINUTES_448)[0])

        # Clip 952, held out, 2016: one vote stored with a result its declaration does not give,
        # the motion to amend, and a row found nowhere.
        h = s["h"] = _vote_meeting(cur, city, "952", date(2016, 4, 12))
        votes_952 = cached("952", MINUTES_952)
        s["h_first"] = _store(cur, h, "952-vote-1", votes_952[0], result="failed")
        s["h_second"] = _store(cur, h, "952-vote-2", votes_952[1], number=None)
        s["h_nowhere"] = _store(cur, h, "952-vote-3", votes_952[1], raw_text=NOWHERE + " Again.")
        # Clip 953, reserve, 2016.
        r = s["r"] = _vote_meeting(cur, city, "953", date(2016, 4, 19))
        s["r_vote"] = _store(cur, r, "953-vote-1", cached("953", MINUTES_953)[0])

        # Not this window's or this city's: a meeting after the window, an upcoming row, and
        # another city's meeting of another day that holds a vote of clip 478 word for word.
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

    assert {meeting_class(c) for c in ("447", "448", "453", "454", "455", "478", "688")} == {"tuning"}
    assert (meeting_class("952"), meeting_class("953")) == ("held_out", "reserve")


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
    lines = [line for line in _plan(s)["tuning"] if line["clip"] == "478"]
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
    # A passage is written whole; the consent agenda's is its first and its last 3,000 characters.
    assert lines[0]["text"] == passages[0].text and lines[4]["text"] == passages[4].text
    block = passages[2].text
    assert len(block) > 6000
    assert lines[2]["text"] == block[:3000] + "\n[...]\n" + block[-3000:]
    assert lines[2]["passage_chars"] == len(block)
    assert "Presiding Officer" in first["after_tally"]


def test_a_merged_block_is_paired_by_the_first_reading_and_a_text_found_nowhere_is_not_found(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    lines = {line["vote_id"]: line for line in plan["tuning"]}
    merged = lines[s["b_merged"]]
    # The merged block is the tally-rule vote at its own `Ayes:` label: the first the minutes print.
    assert (merged["paired"], merged["index"], merged["number"], merged["role"]) == (
        "by the first reading", 0, "1001-16", "adoption")
    # The third vote, stored under the place the first reading gave it, is found by its text.
    third = lines[s["b_third"]]
    assert (third["paired"], third["index"], third["opens_document"], third["unit"]) == ("by its text", 2, False, 1)
    # Its document was opened by a vote no stored row is paired with.
    assert third["unit_vote_id"] is None and merged["unit_vote_id"] == s["b_merged"]
    assert s["b_nowhere"] not in lines and s["b_video"] not in lines
    assert {"kind": "not found in the minutes", "vote_id": s["b_nowhere"], "meeting_date": "2016-03-01",
            "clip": "688"} in plan["listed"]


def test_two_stored_votes_paired_with_one_printed_vote_are_listed_and_not_read(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    of_447 = [line["vote_id"] for line in plan["tuning"] if line["clip"] == "447"]
    assert of_447 == [s["c_second"]]
    assert [v["vote_id"] for v in plan["listed"] if v["kind"] == "paired twice"] == [s["c_first"], s["c_again"]]
    # A printed vote that two stored votes are paired with is not `printed and not stored`.
    assert _plan(s, ["447"])["all"]["printed_not_stored"] == 0


def test_meetings_of_two_days_stored_from_one_text_share_their_minutes_and_are_not_read(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    listed = {line["vote_id"] for line in plan["tuning"] + plan["held"]}
    assert not listed & set(s["d_votes"])
    assert plan["shares"] == [
        {"clip": "453", "meeting_date": "2010-03-23", "with": "454", "votes": 2},
        {"clip": "454", "meeting_date": "2010-03-30", "with": "453", "votes": 2},
    ]
    # Two clips of one day, another city's meeting and a video vote make no twin: clips 447,
    # 478 and 688 are read.
    assert {line["clip"] for line in plan["tuning"]} == {"447", "478", "688"}


def test_a_meeting_with_no_minutes_link_or_no_cached_text_is_counted_and_not_read(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    listed = {line["vote_id"] for line in plan["tuning"] + plan["held"]}
    assert s["f_vote"] not in listed and s["e_vote"] not in listed
    assert (plan["years"][2010]["no_minutes_link"], plan["years"][2010]["votes_no_minutes_link"]) == (1, 1)
    assert (plan["years"][2016]["not_fetched"], plan["years"][2016]["votes_not_fetched"]) == (1, 1)


def test_a_held_meetings_votes_are_in_the_held_list_and_named_in_no_listing(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    assert [(line["vote_id"], line["class"]) for line in plan["held"]] == [
        (s["h_first"], "held_out"), (s["h_second"], "held_out"), (s["r_vote"], "reserve")]
    assert {line["class"] for line in plan["tuning"]} == {"tuning"}
    held_ids = {s["h_first"], s["h_second"], s["h_nowhere"], s["r_vote"]}
    assert not held_ids & {v["vote_id"] for v in plan["listed"]}
    assert not {"952", "953"} & ({v["clip"] for v in plan["listed"]} | {m["clip"] for m in plan["shares"]})
    # They are counted: one declared result that is not the stored one, one vote not found.
    assert plan["held_counts"] == {"result differs": 1, "not found in the minutes": 1, "paired twice": 0, "shares": 0}
    by_id = {line["vote_id"]: line for line in plan["held"]}
    assert (by_id[s["h_second"]]["role"], by_id[s["h_second"]]["declared_result"]) == ("amend", "passed")
    # Nothing was declared after the reserve meeting's one tally.
    assert (by_id[s["r_vote"]]["role"], by_id[s["r_vote"]]["declared_text"], by_id[s["r_vote"]]["number"]) == (
        "unknown", None, "5001-16")


def test_a_declared_result_that_is_not_the_stored_one_is_listed_for_a_tuning_meeting(votes_seeded):
    s = votes_seeded
    plan = _plan(s)
    assert [v for v in plan["listed"] if v["kind"] == "result differs"] == [
        {"kind": "result differs", "vote_id": s["c_second"], "meeting_date": "2016-05-10", "clip": "447",
         "result": "passed", "yeas": 9, "nays": 0, "declared_text": "the resolution NOT adopted"}]


YEAR_2010 = {
    "meetings": 4, "minutes_read": 1, "no_minutes_link": 1, "not_fetched": 0, "shares": 2,
    "minutes_votes": 12, "by_text": 7, "by_first_reading": 0, "not_found": 0, "paired_twice": 0,
    "votes_no_minutes_link": 1, "votes_not_fetched": 0, "votes_shares": 4, "printed_not_stored": 0, "video_votes": 0,
    "declared": 7, "declared_result": 7, "same_as_stored": 7, "differs": 0,
    "opens_document": 5, "earlier_unit": 2, "no_unit": 0, "two_introductions": 0, "unit_stored": 7,
    "with_number": 4, "number_same": 3, "number_differs": 1, "stored_not_read": 1, "read_not_stored": 0,
    "number_neither": 2, "heading_differs": 1, "motion": 7, "caption": 4,
    "consent_failed_against_count": 0, "unread_tallies": 0,
}
YEAR_2016 = {
    "meetings": 5, "minutes_read": 4, "no_minutes_link": 0, "not_fetched": 1, "shares": 0,
    "minutes_votes": 11, "by_text": 5, "by_first_reading": 1, "not_found": 2, "paired_twice": 2,
    "votes_no_minutes_link": 0, "votes_not_fetched": 1, "votes_shares": 0, "printed_not_stored": 1, "video_votes": 1,
    "declared": 5, "declared_result": 5, "same_as_stored": 3, "differs": 2,
    "opens_document": 5, "earlier_unit": 1, "no_unit": 0, "two_introductions": 0, "unit_stored": 5,
    "with_number": 5, "number_same": 2, "number_differs": 2, "stored_not_read": 1, "read_not_stored": 1,
    "number_neither": 0, "heading_differs": 0, "motion": 6, "caption": 5,
    "consent_failed_against_count": 0, "unread_tallies": 0,
}
ROLES_2016 = {"adoption": 4, "unanimous_consent": 0, "amend": 1, "substitute": 0, "defer": 0, "reconsider": 0,
              "consent_block": 0, "procedural": 0, "unknown": 1}


def test_the_years_figures_of_the_passages(votes_seeded):
    plan = _plan(votes_seeded)
    assert sorted(plan["years"]) == [2010, 2016]
    for year, expected in ((2010, YEAR_2010), (2016, YEAR_2016)):
        found = plan["years"][year]
        assert {key: found[key] for key in expected} == expected, year
    assert plan["years"][2010]["roles"] == {
        "adoption": 4, "unanimous_consent": 2, "amend": 0, "substitute": 0, "defer": 0, "reconsider": 0,
        "consent_block": 1, "procedural": 0, "unknown": 0}
    assert plan["years"][2016]["roles"] == ROLES_2016
    # `all` is the two years' sum, and its median the median of every passage's length.
    total = plan["all"]
    assert {key: total[key] for key in YEAR_2010} == {key: YEAR_2010[key] + YEAR_2016[key] for key in YEAR_2010}
    assert total["roles"]["adoption"] == 8 and total["roles"]["unknown"] == 1
    lengths = sorted(line["passage_chars"] for line in plan["tuning"] + plan["held"])
    assert len(lengths) == 13 and total["passage_chars"]["median"] == lengths[6]
    assert sum(v for k, v in total["passage_chars"].items() if k != "median") == 13
    assert plan["years"][2010]["passage_chars"] == {
        "under_600": 2, "600_to_1499": 1, "1500_to_4999": 2, "5000_and_over": 2, "median": 2095}
    # The bytes of the stored texts paired and of the passages as written, the consent agenda's cut.
    lines = [line for line in plan["tuning"] if line["clip"] == "478"]
    assert plan["years"][2010]["passage_bytes"] == sum(len(line["text"].encode("utf-8")) for line in lines)
    assert plan["years"][2010]["raw_text_bytes"] > 7 * 1500


def test_in_each_year_the_minutes_votes_are_paired_not_found_paired_twice_or_not_read(votes_seeded):
    plan = _plan(votes_seeded)
    for counts in [*plan["years"].values(), plan["all"]]:
        not_read = counts["votes_no_minutes_link"] + counts["votes_not_fetched"] + counts["votes_shares"]
        assert (counts["by_text"] + counts["by_first_reading"] + counts["not_found"] + counts["paired_twice"]
                + not_read) == counts["minutes_votes"]
        assert counts["meetings"] == (counts["minutes_read"] + counts["no_minutes_link"] + counts["not_fetched"]
                                      + counts["shares"])
    assert len(plan["tuning"]) + len(plan["held"]) == plan["all"]["by_text"] + plan["all"]["by_first_reading"] == 13


def test_passages_of_the_clips_named_alone(votes_seeded):
    s = votes_seeded
    plan = _plan(s, ["688", "952", "453"])
    assert {line["clip"] for line in plan["tuning"]} == {"688"} and {line["clip"] for line in plan["held"]} == {"952"}
    assert plan["all"]["meetings"] == 3 and plan["all"]["minutes_votes"] == 8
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
            return sums + [cur.fetchone()["n"]]

    before = checksums()
    made: list[str] = []

    class Recording(RealDictCursor):
        def execute(self, query, vars=None):
            made.append(query if isinstance(query, str) else query.decode())
            return super().execute(query, vars)

    monkeypatch.setattr(vote_pilot.psycopg2.extras, "RealDictCursor", Recording)
    assert len(_plan(votes_seeded)["tuning"]) == 10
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
    assert lines[:12] == [
        "2010: meetings=4 minutes read=1 no minutes link=1 minutes not fetched=0 shares its minutes=2",
        ("2010: minutes votes=12 paired=7 (by its text=7, by the first reading=0) not found=0 paired twice=0 "
         "not read=5 | printed and not stored=0 | video votes=0"),
        "2010: not read: no minutes link=1 minutes not fetched=0 shares its minutes=4",
        "2010: declared=7 declared result=7 same as stored=7 differs=0",
        "2010: opens a document=5 takes an earlier vote's unit=2 no unit=0 two or more introductions=0",
        ("2010: a unit that is a stored vote=7 unanimous consent declared failed though its count passes=0 "
         "a tally inside the passage that was not read=0"),
        ("2010: with a number=4 stored number the same=3 differs=1 stored and not read=1 read and not stored=0 "
         "neither=2 | first and last heading differ=1"),
        "2010: motion=7 caption=4",
        ("2010: roles: adoption=4 amend=0 consent_block=1 defer=0 procedural=0 reconsider=0 substitute=0 "
         "unanimous_consent=2 unknown=0"),
        "2010: passage chars under 600=2 600 to 1499=1 1500 to 4999=2 5000 and over=2 median=2095",
        (f"2010: bytes: stored raw_text={_plan(s)['years'][2010]['raw_text_bytes']} "
        f"passages={_plan(s)['years'][2010]['passage_bytes']} (consent passages cut to 6000)"),
        ("2010: shares: paired 100.0% of the votes of minutes read, declared 100.0% of the paired, "
        "unknown 0.0% of the paired"),
    ]
    assert lines[12:15] == [
        "2016: meetings=5 minutes read=4 no minutes link=0 minutes not fetched=1 shares its minutes=0",
        ("2016: minutes votes=11 paired=6 (by its text=5, by the first reading=1) not found=2 paired twice=2 "
         "not read=1 | printed and not stored=1 | video votes=1"),
        "2016: not read: no minutes link=0 minutes not fetched=1 shares its minutes=0",
    ]
    assert lines[15] == "2016: declared=5 declared result=5 same as stored=3 differs=2"
    assert lines[20] == ("2016: roles: adoption=4 amend=1 consent_block=0 defer=0 procedural=0 reconsider=0 "
                         "substitute=0 unanimous_consent=0 unknown=1")
    assert lines[23] == ("2016: shares: paired 60.0% of the votes of minutes read, declared 83.3% of the paired, "
                         "unknown 16.7% of the paired")
    assert lines[24] == "all: meetings=9 minutes read=5 no minutes link=1 minutes not fetched=1 shares its minutes=2"
    assert lines[25] == ("all: minutes votes=23 paired=13 (by its text=12, by the first reading=1) not found=2 "
                         "paired twice=2 not read=6 | printed and not stored=1 | video votes=1")
    assert lines[36:] == [
        (f"result differs: vote {s['c_second']} 2016-05-10 clip 447 stored passed 9-0 "
        'declared "the resolution NOT adopted"'),
        f"not found in the minutes: vote {s['b_nowhere']} 2016-03-01 clip 688",
        f"paired twice: vote {s['c_first']} 2016-05-10 clip 447",
        f"paired twice: vote {s['c_again']} 2016-05-10 clip 447",
        "shares its minutes: 2010-03-23 clip 453 with clip 454 votes=2",
        "shares its minutes: 2010-03-30 clip 454 with clip 453 votes=2",
        ("held meetings, counted and not listed: result differs=1 not found in the minutes=1 paired twice=0 "
         "meetings that share their minutes=0"),
        f"wrote: {s['out'] / 'passages-tuning.jsonl'} votes=10",
        f"wrote: {s['out'] / 'passages-held.jsonl'} votes=3",
    ]
    # No line names a vote or a clip of a held meeting.
    held = [str(s[k]) for k in ("h_first", "h_second", "h_nowhere", "r_vote")]
    assert not any(f"vote {vote_id} " in line for line in lines for vote_id in held)
    assert not any("clip 952" in line or "clip 953" in line for line in lines)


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
    assert "“" in first[0].decode("utf-8") or "\\u" not in first[0].decode("utf-8")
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
        "vote_id": vote_id, "meeting_id": int(clip), "clip": clip, "meeting_date": f"{year}-03-0{vote_id % 9 + 1}",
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
