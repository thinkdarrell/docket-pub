"""docket.services.minutes_reread.plan_passages and apply_passages, and the `passages` command of
scripts/reread_minutes_votes.py: the backfill that gives each stored Birmingham minutes vote its own
passage, caption, motion, declaration, role and the vote that opened its document (plan
`birmingham-vote-passages`, M3).

A city of this file's own; its meetings are seeded from the pilot's fixture
`tests/fixtures/minutes/pilot/minutes-478.txt` (2010-08-24: seven votes, two unanimous-consent pairs
and the consent agenda's block) and from texts built here, through `raw_votes_from_parse` and the
eleven columns ingest wrote before the passage columns, so that every passage column starts NULL, as
production's rows stand. Every row is deleted after; no test makes a network request. The new names
of the service are imported inside each test, so the file collects before they exist. Runs in the
services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from docket.adapters.granicus import raw_votes_from_parse
from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_passage import passage_columns
from docket.db import db_cursor
from docket.services import minutes_reread as reread

SLUG = "test_minutes_reread_passages"
CLIP = "478"
ON = date(2010, 8, 24)
FIXTURE = Path(__file__).parent.parent / "fixtures" / "minutes" / "pilot" / "minutes-478.txt"
SHA256 = "6040746f85abd3b6b1692eedbed7f1ea99d3e59241a927fe2e27abf62062350e"

SCALAR = ("passage", "passage_start", "passage_end", "caption", "motion_text", "declared_text", "vote_role",
          "passage_reader")
NINE_COLUMNS = (*SCALAR, "unit_vote_id")
ROLES_478 = ["unanimous_consent", "adoption", "consent_block", "adoption", "adoption", "unanimous_consent", "adoption"]

# --- built texts -----------------------------------------------------------------------------

NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"


def _resolution(number: str, subject: str) -> str:
    return (f"RESOLUTION NO. {number}\n"
            f"BE IT RESOLVED by the Council of the City of Birmingham that the {subject} be approved.\n"
            "The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its\n"
            "adoption, which motion was seconded by Councilmember Tyson, and upon the roll being\n"
            f"called the vote was as follows:\nAyes: {NINE}\nNays: None\n"
            "The Presiding Officer declared the resolution adopted.\n")


# A motion the reader has no kind for, with no declaration after its tally: role `unknown`.
HEARING = ("Councilmember Abbott moved to hear from the applicant, which motion was seconded by\n"
           f"Councilmember Tyson, and upon the roll being called the vote was as follows:\nAyes: {NINE}\nNays: None\n")


def _minutes(key: str, kinds: list[str]) -> str:
    """A minutes text of its own: one resolution numbered `<key>-<n>` per `adoption`, `HEARING` per `hearing`."""
    parts = ["REGULAR MEETING OF THE COUNCIL\n"]
    for n, kind in enumerate(kinds, 1):
        parts.append(_resolution(f"{key}-{n}", f"contract {key}/{n}") if kind == "adoption" else HEARING)
    parts.append("There being no further business, the meeting was adjourned.\n")
    return "".join(parts)


# --- rows ---------------------------------------------------------------------------------------


def _text() -> str:
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA256
    return raw.decode("utf-8")


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute("DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)",
                    (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def seeded() -> dict:
    """A city of this file's own, inactive, with no meeting."""
    _delete_city()
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'AL', 'GranicusAdapter',
                       '{"base_url": "http://city.invalid", "view_id": 1}'::jsonb, FALSE) RETURNING id""",
            (SLUG, SLUG),
        )
        city_id = cur.fetchone()["id"]
    yield {"city_id": city_id}
    _delete_city()


def _seed(s: dict, clip: str, text: str, *, on: date, minutes_link: bool = True) -> list[int]:
    """A meeting and its votes as ingest stored them before the passage columns: the eleven columns, nothing of the reader."""
    ids = []
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url, minutes_url)
               VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
            (s["city_id"], clip, on, f"http://city.invalid/minutes/{clip}" if minutes_link else None),
        )
        meeting_id = cur.fetchone()["id"]
        for raw in raw_votes_from_parse(parse_minutes(text), clip):
            cur.execute(
                """INSERT INTO votes (meeting_id, external_id, result, yeas, nays, abstentions, source, confidence,
                                      resolution_number, match_context, raw_text)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                (meeting_id, raw.external_id, raw.result, raw.yeas, raw.nays, raw.abstentions, raw.source,
                 raw.confidence, raw.resolution_number, raw.match_context, raw.raw_text),
            )
            ids.append(cur.fetchone()["id"])
    s.setdefault("meetings", {})[clip] = meeting_id
    return ids


def _cache(tmp_path, texts: dict[str, str]) -> Path:
    cache = tmp_path / "cache"
    cache.mkdir(exist_ok=True)
    for clip, text in texts.items():
        (cache / f"minutes-{clip}.txt").write_bytes(text.encode("utf-8"))
    return cache


def _rows(ids: list[int]) -> list[dict]:
    with db_cursor() as cur:
        cur.execute(
            f"""SELECT id, external_id, raw_text, minutes_reader, {', '.join(NINE_COLUMNS)}
                  FROM votes WHERE id = ANY(%s) ORDER BY id""",
            (ids,),
        )
        return [dict(row) for row in cur.fetchall()]


def _set(vote_id: int, **values) -> None:
    with db_cursor() as cur:
        cur.execute(
            f"UPDATE votes SET {', '.join(f'{column} = %s' for column in values)} WHERE id = %s",
            (*values.values(), vote_id),
        )


def _checksum() -> str:
    with db_cursor() as cur:
        cur.execute("SELECT md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) AS h FROM votes v")
        return cur.fetchone()["h"]


def _recording(monkeypatch, *, fail_on: str | None = None) -> list[str]:
    """Every statement the service runs on the connections it opens, in order, white space collapsed;
    when `fail_on` is given, the first statement that begins with it raises instead."""
    from contextlib import contextmanager

    import psycopg2.extensions
    import psycopg2.extras

    from docket.db import db

    statements: list[str] = []

    class _Recording(psycopg2.extras.RealDictCursor):
        def execute(self, query, vars=None):
            flat = " ".join((query if isinstance(query, str) else query.decode()).split())
            statements.append(flat)
            if fail_on is not None and flat.startswith(fail_on):
                raise RuntimeError(f"failed on purpose: {fail_on}")
            return super().execute(query, vars)

    class _Connection:
        def __init__(self, conn):
            self._conn = conn

        def cursor(self, *args, **kwargs):
            kwargs["cursor_factory"] = _Recording
            return self._conn.cursor(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self._conn, name)

    @contextmanager
    def recording():
        with db() as conn:
            yield _Connection(conn)

    monkeypatch.setattr(reread, "db", recording)
    return statements


def _script_main():
    from scripts.reread_minutes_votes import main

    return main


# --- the plan -----------------------------------------------------------------------------------


def test_the_plan_pairs_each_vote_by_text_and_gives_it_the_readers_columns_and_its_unit(seeded, tmp_path, monkeypatch):
    from docket.services.minutes_reread import (
        BY_TEXT,
        PASSAGE_COLUMNS,
        READ,
        plan_passages,
    )

    text = _text()
    ids = _seed(seeded, CLIP, text, on=ON)
    # A row another reader wrote is not the backfill's: neither planned nor counted.
    _seed(seeded, "479", _minutes("479", ["adoption"]), on=date(2010, 8, 31))
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET minutes_reader = 'another reader' WHERE external_id = '479-vote-1'")
    cache = _cache(tmp_path, {CLIP: text, "479": _minutes("479", ["adoption"])})
    statements = _recording(monkeypatch)
    before = _checksum()

    plan = plan_passages(SLUG, cache, years=[2010])

    assert statements[0] == "SET TRANSACTION READ ONLY" and _checksum() == before
    meeting, other = plan["meetings"]
    assert (meeting["clip"], meeting["state"], meeting["stored_votes"]) == (CLIP, READ, 7)
    assert (other["clip"], other["state"], other["stored_votes"], other["votes"]) == ("479", READ, 0, [])
    votes = meeting["votes"]
    assert [vote["id"] for vote in votes] == ids and [vote["place"] for vote in votes] == list(range(7))
    assert {vote["paired"] for vote in votes} == {BY_TEXT} and not any(vote["same"] for vote in votes)
    columns = passage_columns(text)
    for vote, given, row in zip(votes, columns, _rows(ids), strict=True):
        assert {key: vote[key] for key in SCALAR} == {key: given[key] for key in SCALAR}
        assert vote["raw_text_md5"] == hashlib.md5(row["raw_text"].encode("utf-8")).hexdigest()
    assert [vote["vote_role"] for vote in votes] == ROLES_478
    # The second roll call of each unanimous-consent pair has for its unit the id of the first.
    assert [vote["unit_vote_id"] for vote in votes] == [None, ids[0], None, None, None, None, ids[5]]
    assert [vote["reading"]["unit_index"] for vote in votes] == [None, 0, None, None, None, None, 5]
    # The consent block's passage is stored capped; its offsets are whole.
    block = votes[2]
    assert " [... " in block["passage"] and block["passage_end"] - block["passage_start"] > len(block["passage"])
    assert votes[0]["passage"].startswith("The following resolution was introduced")
    assert PASSAGE_COLUMNS == (*SCALAR[:7], "unit_vote_id", "passage_reader")

    counts = plan["years"][2010]
    assert {key: counts[key] for key in ("meetings", "read", "stored_votes", "votes", "paired", "by_text",
                                         "by_first_reading", "not_found", "to_write", "same", "units_unpaired",
                                         "number", "opens", "motion_only", "declared", "unknown")} == {
        "meetings": 2, "read": 2, "stored_votes": 7, "votes": 7, "paired": 7, "by_text": 7, "by_first_reading": 0,
        "not_found": 0, "to_write": 7, "same": 0, "units_unpaired": 0,
        "number": 5, "opens": 5, "motion_only": 2, "declared": 7, "unknown": 0}
    assert counts["roles"] == {"adoption": 4, "unanimous_consent": 2, "amend": 0, "substitute": 0, "defer": 0,
                               "reconsider": 0, "consent_block": 1, "procedural": 0, "unknown": 0}
    lengths = sorted(len(passage["passage"]) for passage in columns)
    assert (counts["median"], counts["p90"], counts["max"]) == (2095, 48208, 48208) and lengths[3] == 2095
    assert counts["bytes"] == sum(len(passage["passage"].encode("utf-8")) for passage in columns)
    assert counts["shares"] == {"paired": 100.0, "number": 71.4, "opens": 71.4, "motion_only": 28.6,
                                "declared": 100.0, "unknown": 0.0}
    assert counts["pilot"] == {"paired": 99.8, "declared": 99.8, "unknown": 0.4} and counts["stop"] == []
    assert plan["counts"] == counts and plan["slug"] == SLUG


def test_a_meeting_with_no_cached_text_no_minutes_link_or_another_days_minutes_is_listed_and_not_read(seeded, tmp_path):
    from docket.services.minutes_reread import (
        NO_CACHED_TEXT,
        NO_MINUTES_LINK,
        READ,
        SHARES_ITS_MINUTES,
        UnknownCity,
        plan_passages,
    )

    text = _text()
    _seed(seeded, CLIP, text, on=ON)
    _seed(seeded, "480", _minutes("480", ["adoption", "adoption"]), on=date(2010, 9, 7))      # not cached
    _seed(seeded, "481", _minutes("481", ["adoption"]), on=date(2010, 9, 14), minutes_link=False)
    # Two meetings of different days seeded from one text hold each other's votes word for word.
    twin = _minutes("490", ["adoption", "adoption"])
    _seed(seeded, "490", twin, on=date(2010, 10, 5))
    _seed(seeded, "491", twin, on=date(2010, 10, 12))
    # Two clips of one day that share votes hold that day's minutes, both: both are read.
    same_day = _minutes("495", ["adoption"])
    _seed(seeded, "495", same_day, on=date(2010, 11, 2))
    _seed(seeded, "496", same_day, on=date(2010, 11, 2))
    # Another year's meeting is not in this year's plan, and a meeting of no archived clip never is.
    _seed(seeded, "520", _minutes("520", ["adoption"]), on=date(2011, 1, 4))
    _seed(seeded, "event-7", _minutes("e7", ["adoption"]), on=date(2010, 12, 7))
    cache = _cache(tmp_path, {CLIP: text, "481": _minutes("481", ["adoption"]), "490": twin, "491": twin,
                              "495": same_day, "496": same_day, "520": _minutes("520", ["adoption"]),
                              "event-7": _minutes("e7", ["adoption"])})

    plan = plan_passages(SLUG, cache, years=[2010])

    assert {meeting["clip"]: meeting["state"] for meeting in plan["meetings"]} == {
        CLIP: READ, "480": NO_CACHED_TEXT, "481": NO_MINUTES_LINK,
        "490": f"{SHARES_ITS_MINUTES} clip 491 (2010-10-12), 2 of 2 votes word for word",
        "491": f"{SHARES_ITS_MINUTES} clip 490 (2010-10-05), 2 of 2 votes word for word",
        "495": READ, "496": READ}
    assert [meeting["votes"] for meeting in plan["meetings"] if meeting["state"] != READ] == [[], [], [], []]
    assert [len(meeting["votes"]) for meeting in plan["meetings"] if meeting["state"] == READ] == [7, 1, 1]
    counts = plan["counts"]
    assert {key: counts[key] for key in ("meetings", "read", "no_cached_text", "no_minutes_link", "shares_its_minutes",
                                         "reader_disagrees", "stored_votes", "votes_not_read", "votes", "paired",
                                         "to_write")} == {
        "meetings": 7, "read": 3, "no_cached_text": 1, "no_minutes_link": 1, "shares_its_minutes": 2,
        "reader_disagrees": 0, "stored_votes": 16, "votes_not_read": 7, "votes": 9, "paired": 9, "to_write": 9}
    assert list(plan["years"]) == [2010]
    # Clips restrict the plan to those meetings, in date order; a clip the city holds no archived meeting for is
    # refused, and so is a city with no row.
    assert [meeting["clip"] for meeting in plan_passages(SLUG, cache, clips=["520", CLIP])["meetings"]] == [CLIP, "520"]
    with pytest.raises(ValueError, match="no archived meeting of 'test_minutes_reread_passages' with clip 999"):
        plan_passages(SLUG, cache, clips=["999"])
    with pytest.raises(UnknownCity):
        plan_passages("no_such_city", cache, years=[2010])
    # With no year and no clip, every archived meeting of the city.
    assert [meeting["clip"] for meeting in plan_passages(SLUG, cache)["meetings"]][-1] == "520"


def test_a_paired_vote_whose_opening_vote_is_not_paired_gets_no_unit_and_a_place_claimed_twice_pairs_nobody(
        seeded, tmp_path):
    from docket.services.minutes_reread import (
        BY_TEXT,
        NOT_PAIRED,
        UNIT_NOT_PAIRED,
        apply_passages,
        plan_passages,
    )

    text = _text()
    ids = _seed(seeded, CLIP, text, on=ON)
    cache = _cache(tmp_path, {CLIP: text})
    # The first roll call of the first pair no longer holds the minutes' words.
    _set(ids[0], raw_text="not the words of the minutes")
    # A second row with the text of the seventh vote, and a place of its own beyond the minutes' votes.
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO votes (meeting_id, external_id, result, yeas, nays, abstentions, source, confidence, raw_text)
               SELECT meeting_id, '478-vote-8', result, yeas, nays, abstentions, source, confidence, raw_text
                 FROM votes WHERE id = %s RETURNING id""",
            (ids[6],),
        )
        twice = cur.fetchone()["id"]

    plan = plan_passages(SLUG, cache, clips=[CLIP])

    votes = plan["meetings"][0]["votes"]
    assert [vote["id"] for vote in votes] == [*ids, twice]
    first, second = votes[0], votes[1]
    assert (first["paired"], first["place"], first["passage"], first["same"]) == (NOT_PAIRED, None, None, False)
    assert (second["paired"], second["unit_vote_id"], second["note"], second["reading"]["unit_index"]) == (
        BY_TEXT, None, UNIT_NOT_PAIRED, 0)
    assert (votes[5]["unit_vote_id"], votes[6]["unit_vote_id"]) == (None, None)
    assert votes[6]["paired"] == NOT_PAIRED and votes[6]["note"] == f"vote 7 of the minutes is also vote {twice}'s"
    assert votes[7]["paired"] == NOT_PAIRED and votes[7]["note"] == f"vote 7 of the minutes is also vote {ids[6]}'s"
    counts = plan["counts"]
    assert (counts["votes"], counts["paired"], counts["not_found"], counts["to_write"], counts["units_unpaired"]) == (
        8, 5, 3, 5, 1)
    # The write writes the five and leaves the three as they are.
    result = apply_passages(SLUG, plan, tmp_path / "saved.json", expect=5)
    assert (result["counts"]["written"], result["counts"]["refused"]) == (5, 0)
    rows = _rows([*ids, twice])
    assert [row["passage_reader"] for row in rows] == [None, *["vote_passage/2"] * 5, None, None]
    assert rows[1]["unit_vote_id"] is None and rows[1]["vote_role"] == "adoption"


# --- the stop line and the script's lines ------------------------------------------------------------


def test_the_stop_line_names_a_year_whose_paired_declared_or_unknown_share_is_outside_the_pilots_range(
        seeded, tmp_path, capsys):
    main = _script_main()
    text = _text()
    _seed(seeded, CLIP, text, on=ON)
    built = _minutes("600", ["adoption", "hearing", "adoption"])
    ids = _seed(seeded, "600", built, on=date(2011, 3, 1))
    _set(ids[2], raw_text="not the words of the minutes")
    cache = _cache(tmp_path, {CLIP: text, "600": built})

    assert main(["passages", "--city", SLUG, "--cache", str(cache), "--year", "2010", "--year", "2011"]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("year=2010 meetings=1 read=1 votes=7 paired=7 to write=7 same=0 ")
    assert lines[1] == ("year=2011 meetings=1 read=1 votes=3 paired=2 to write=2 same=0 number=0.0% opens=0.0% "
                        "motion-only=100.0% declared=50.0% unknown=50.0% median=252 p90=343 max=343 bytes=1KB")
    assert lines[2:5] == [
        "STOP: 2011 paired outside the pilot's range by more than 2 points",
        "STOP: 2011 declared outside the pilot's range by more than 2 points",
        "STOP: 2011 unknown outside the pilot's range by more than 2 points"]
    assert lines[5].startswith("all meetings=2 read=2 votes=10 paired=9 to write=9 same=0 ")
    assert lines[6] == ("not read: no cached text=0 no minutes link=0 shares its minutes=0 reader disagrees=0; "
                        "stored votes not read=0 not found=1 units whose opening vote is not paired=0")
    assert lines[7] == ("roles: adoption=5 unanimous_consent=2 amend=0 substitute=0 defer=0 reconsider=0 "
                        "consent_block=1 procedural=0 unknown=1")
    assert lines[8:] == ["nothing written"]


def test_the_script_prints_the_years_line_and_the_totals_and_writes_nothing(seeded, tmp_path, capsys):
    main = _script_main()
    text = _text()
    _seed(seeded, CLIP, text, on=ON)
    cache = _cache(tmp_path, {CLIP: text})
    out, figures = tmp_path / "plan-2010.json", tmp_path / "figures-2010.txt"
    before = _checksum()

    assert main(["passages", "--city", SLUG, "--cache", str(cache), "--year", "2010",
                 "--out", str(out), "--figures", str(figures)]) == 0

    printed = capsys.readouterr().out
    line = ("year=2010 meetings=1 read=1 votes=7 paired=7 to write=7 same=0 number=71.4% opens=71.4% "
            "motion-only=28.6% declared=100.0% unknown=0.0% median=2095 p90=48208 max=48208 bytes=22KB")
    assert printed == (
        line + "\n" + line.replace("year=2010", "all") + "\n"
        "not read: no cached text=0 no minutes link=0 shares its minutes=0 reader disagrees=0; "
        "stored votes not read=0 not found=0 units whose opening vote is not paired=0\n"
        "roles: adoption=4 unanimous_consent=2 amend=0 substitute=0 defer=0 reconsider=0 consent_block=1 "
        "procedural=0 unknown=0\n"
        "nothing written\n")
    assert figures.read_text() == printed and _checksum() == before
    saved = json.loads(out.read_text())
    assert saved["slug"] == SLUG and [meeting["clip"] for meeting in saved["meetings"]] == [CLIP]
    assert len(saved["meetings"][0]["votes"]) == 7 and saved["years"]["2010"]["to_write"] == 7
    assert saved["meetings"][0]["votes"][1]["unit_vote_id"] == saved["meetings"][0]["votes"][0]["id"]

    # Bad arguments exit 2 before the database is read: neither --year nor --clip, both, --save or --expect
    # without --apply, --apply without --save and --expect.
    for argv in ([], ["--year", "2010", "--clip", CLIP], ["--year", "2010", "--save", str(tmp_path / "s.json")],
                 ["--year", "2010", "--expect", "7"], ["--year", "2010", "--apply"],
                 ["--year", "2010", "--apply", "--save", str(tmp_path / "s.json")],
                 ["--year", "2010", "--apply", "--expect", "7"]):
        with pytest.raises(SystemExit) as refused:
            main(["passages", "--city", SLUG, "--cache", str(cache), *argv])
        assert refused.value.code == 2, argv
    capsys.readouterr()
    # An unknown city exits 1; a clip the city holds no archived meeting for exits 2.
    assert main(["passages", "--city", "no_such_city", "--cache", str(cache), "--year", "2010"]) == 1
    assert "no municipality with slug 'no_such_city'" in capsys.readouterr().err
    assert main(["passages", "--city", SLUG, "--cache", str(cache), "--clip", "999"]) == 2
    assert "with clip 999" in capsys.readouterr().err
    assert _checksum() == before


# --- the write --------------------------------------------------------------------------------------


def test_the_apply_writes_behind_expect_and_a_save_file_and_a_second_run_has_nothing_to_write(seeded, tmp_path, capsys):
    from docket.services.minutes_reread import PASSAGE_COLUMNS

    main = _script_main()
    text = _text()
    ids = _seed(seeded, CLIP, text, on=ON)
    cache = _cache(tmp_path, {CLIP: text})
    common = ["passages", "--city", SLUG, "--cache", str(cache), "--year", "2010"]
    save = tmp_path / "saved-2010.json"
    before = _checksum()

    # A wrong --expect is refused: exit 3, nothing written, no save file.
    assert main([*common, "--apply", "--save", str(save), "--expect", "6"]) == 3
    captured = capsys.readouterr()
    assert "expected 6 votes to write where the plan holds 7; nothing written" in captured.err
    assert captured.out.splitlines()[-1].startswith("roles: ") and not save.exists() and _checksum() == before
    # A save file that exists is never written over: exit 2 before the database is read.
    save.write_text("the rows of an earlier run\n")
    assert main([*common, "--apply", "--save", str(save), "--expect", "7"]) == 2
    captured = capsys.readouterr()
    assert str(save) in captured.err and captured.out == ""
    assert save.read_text() == "the rows of an earlier run\n" and _checksum() == before
    save.unlink()

    figures = tmp_path / "apply-2010.txt"
    assert main([*common, "--apply", "--save", str(save), "--expect", "7", "--figures", str(figures)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("year=2010 meetings=1 read=1 votes=7 paired=7 to write=7 same=0 ")
    assert lines[-1] == f"written=7 refused=0 saved={save}" and figures.read_text().splitlines() == lines
    rows = _rows(ids)
    for row, given in zip(rows, passage_columns(text), strict=True):
        assert {key: row[key] for key in SCALAR} == {key: given[key] for key in SCALAR}
    assert [row["unit_vote_id"] for row in rows] == [None, ids[0], None, None, None, None, ids[5]]
    assert [row["vote_role"] for row in rows] == ROLES_478
    assert rows[0]["passage"].startswith("The following resolution was introduced") and " [... " in rows[2]["passage"]
    assert rows[2]["passage_end"] - rows[2]["passage_start"] > len(rows[2]["passage"]) > 6000
    assert all(row["raw_text"] and row["minutes_reader"] is None for row in rows)
    # The save file holds the nine columns of every row written, as they stood: NULL, every one.
    saved = json.loads(save.read_text())
    assert (saved["slug"], saved["expect"], saved["columns"]) == (SLUG, 7, list(PASSAGE_COLUMNS))
    [meeting] = saved["meetings"]
    assert (meeting["clip"], meeting["meeting_id"]) == (CLIP, seeded["meetings"][CLIP])
    assert [vote["id"] for vote in meeting["votes"]] == ids
    assert {vote[column] for vote in meeting["votes"] for column in PASSAGE_COLUMNS} == {None}

    # A second run has nothing to write: `same=7`, `nothing written`, exit 0, and no save file.
    second = tmp_path / "second.json"
    after = _checksum()
    assert main([*common, "--apply", "--save", str(second), "--expect", "0"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("year=2010 meetings=1 read=1 votes=7 paired=7 to write=0 same=7 ")
    assert lines[-1] == "nothing written" and not second.exists() and _checksum() == after
    # The dry run after says the same.
    assert main(common) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "to write=0 same=7 " in lines[0] and lines[-1] == "nothing written"


def test_a_row_changed_since_the_plan_is_refused_with_its_whole_meeting_after_the_rows_are_saved(
        seeded, tmp_path, monkeypatch):
    from docket.services.minutes_reread import apply_passages, plan_passages

    text = _text()
    ids = _seed(seeded, CLIP, text, on=ON)
    cache = _cache(tmp_path, {CLIP: text})
    plan = plan_passages(SLUG, cache, clips=[CLIP])
    before = _rows(ids)

    # A row whose text changed since the plan was read: the statement finds six rows, and the meeting is rolled back.
    _set(ids[3], raw_text=before[3]["raw_text"] + " (changed since)")
    save = tmp_path / "saved.json"
    result = apply_passages(SLUG, plan, save, expect=7)
    assert result["counts"] == {"to_write": 7, "written": 0, "refused": 7, "same": 0,
                                "meetings_written": 0, "meetings_refused": 1}
    assert result["meetings"] == [{"meeting_id": seeded["meetings"][CLIP], "clip": CLIP, "planned": 7, "written": 0,
                                   "refused": 7, "changed": 6}]
    assert result["save_path"] == save and not result["nothing_to_do"]
    rows = _rows(ids)
    assert [{key: row[key] for key in NINE_COLUMNS} for row in rows] == [{key: None for key in NINE_COLUMNS}] * 7
    # The rows were saved before the statement, as they stood.
    saved = json.loads(save.read_text())
    assert [vote["id"] for vote in saved["meetings"][0]["votes"]] == ids
    assert {vote[key] for vote in saved["meetings"][0]["votes"] for key in NINE_COLUMNS} == {None}

    # A row another reader has written since is not the backfill's either.
    _set(ids[3], raw_text=before[3]["raw_text"])
    _set(ids[4], minutes_reader="another reader")
    result = apply_passages(SLUG, plan, tmp_path / "saved-2.json", expect=7)
    assert (result["counts"]["written"], result["counts"]["refused"], result["meetings"][0]["changed"]) == (0, 7, 6)
    assert [{key: row[key] for key in NINE_COLUMNS} for row in _rows(ids)] == [{key: None for key in NINE_COLUMNS}] * 7
    _set(ids[4], minutes_reader=None)

    # A plan made for another city is refused before anything is read, and so is a save file that exists.
    with pytest.raises(ValueError, match="made for 'test_minutes_reread_passages', not 'other'"):
        apply_passages("other", plan, tmp_path / "saved-3.json", expect=7)
    with pytest.raises(ValueError, match="saved.json exists and is not written over"):
        apply_passages(SLUG, plan, save, expect=7)
    assert [{key: row[key] for key in NINE_COLUMNS} for row in _rows(ids)] == [{key: None for key in NINE_COLUMNS}] * 7

    # The save file is written before the first statement: a statement that fails leaves it behind.
    statements = _recording(monkeypatch, fail_on="UPDATE votes")
    save_4 = tmp_path / "saved-4.json"
    with pytest.raises(RuntimeError, match="failed on purpose"):
        apply_passages(SLUG, plan, save_4, expect=7)
    assert save_4.exists() and [vote["id"] for vote in json.loads(save_4.read_text())["meetings"][0]["votes"]] == ids
    assert [s for s in statements if s.startswith("UPDATE votes")] == statements[-1:]
    assert [{key: row[key] for key in NINE_COLUMNS} for row in _rows(ids)] == [{key: None for key in NINE_COLUMNS}] * 7
    # One statement per meeting, and the statement repeats every condition the plan read.
    statement = statements[-1]
    assert "md5(coalesce(v.raw_text, '')) = w.raw_text_md5" in statement and "v.minutes_reader IS NULL" in statement
    assert f"v.meeting_id = {seeded['meetings'][CLIP]}" in statement and "v.source = 'minutes_text'" in statement


# --- the pairing ---------------------------------------------------------------------------------------


def test_the_pairing_follows_the_pilots_rule_by_text_then_by_the_first_reading_then_not_found():
    from types import SimpleNamespace as Vote

    from docket.services.minutes_reread import (
        BY_FIRST_READING,
        BY_TEXT,
        NOT_PAIRED,
        _pair_stored,
    )

    parsed = [Vote(raw_text="first  vote", tally_start=10), Vote(raw_text="second vote", tally_start=50),
              Vote(raw_text="second vote", tally_start=90)]
    first = [Vote(raw_text="a merged block", tally_start=50), Vote(raw_text="a block of no tally", tally_start=70)]

    def row(n: int, text: str) -> dict:
        return {"id": n, "external_id": f"1-vote-{n}", "raw_text": text}

    # At the place its external_id names, the texts agreeing white space apart; else the one parsed vote with its text.
    assert _pair_stored(row(1, "first vote"), parsed, first) == (BY_TEXT, 0)
    assert _pair_stored(row(9, "first vote"), parsed, first) == (BY_TEXT, 0)
    assert _pair_stored(row(2, "second vote"), parsed, first) == (BY_TEXT, 1)
    # Two parsed votes with its text and none at its place: not found.
    assert _pair_stored(row(9, "second vote"), parsed, first) == (NOT_PAIRED, None)
    # The text of one vote of the reading before the tally rule: the rule's vote at that vote's tally.
    assert _pair_stored(row(1, "a merged block"), parsed, first) == (BY_FIRST_READING, 1)
    assert _pair_stored(row(1, "a block of no tally"), parsed, first) == (NOT_PAIRED, None)
    assert _pair_stored(row(1, "nowhere in the minutes"), parsed, first) == (NOT_PAIRED, None)
