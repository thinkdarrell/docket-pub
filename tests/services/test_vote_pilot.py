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
