"""docket.services.no_vote_items and scripts/mark_no_vote_items.py: the listing of the items whose documents say why
no vote was taken, the one guarded write of `agenda_items.no_vote_reason`, and the check (plan
`birmingham-vote-rematch`, M6).

The seeded city has the made-up meeting of `tests/support/no_vote_meeting.py` (clip 9501, 2019-04-16), its votes stored
as the passages backfill stores them and the paving vote linked to its item, so that of the meeting's items one
is linked, one is a second row of the linked number, and those the matcher would link are left to it; the same
meeting again a week later (9502), for the hold file; a meeting whose minutes are not in the cache (9503); one with
no minutes vote (9504), whose items are not asked about; and a meeting of 2020 (9505). Every row is stored under
this file's own city and deleted after. The service's names are imported inside each test, so the file collects
before it exists. Runs in the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date

import psycopg2
import pytest

from docket.db import db, db_cursor
from tests.services.test_vote_passage_rematch import (
    _city,
    _item,
    _link,
    _meeting,
    _store_votes,
)
from tests.support import no_vote_meeting as meeting

SLUG, OTHER_SLUG = "test_no_vote_items", "test_no_vote_items_other"
READ_ONLY = "-c default_transaction_read_only=on"
# What the rematch would link in the meeting, by its own rules: the consent vote's marked item, and the roll calls'.
PLANNED = {"mowing", "picked up", "referred and adopted"}
LINKED, DUPLICATE = {"paving"}, {"paving again"}
# The values the listing gives, by the item's key.
VALUES = {key: said[0] for key, said in meeting.EXPECTED.items() if said[0] is not None}
NO_VALUE = {key: said[2] for key, said in meeting.EXPECTED.items()
            if said[0] is None and key not in PLANNED | LINKED}


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute("""DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = ANY(%s))""",
                    ([SLUG, OTHER_SLUG],))
        cur.execute("DELETE FROM municipalities WHERE slug = ANY(%s)", ([SLUG, OTHER_SLUG],))


@pytest.fixture
def seeded(tmp_path):
    _delete_cities()
    cache, agendas = tmp_path / "minutes", tmp_path / "agendas"
    cache.mkdir()
    agendas.mkdir()
    s: dict = {"cache": cache, "agendas": agendas, "run": tmp_path, "meetings": {}, "items": {}, "votes": {}}
    with db_cursor() as cur:
        city = s["city"] = _city(cur, SLUG)
        for clip, day, text in (("9501", date(2019, 4, 16), True), ("9502", date(2019, 4, 23), True),
                                ("9503", date(2019, 4, 30), False)):
            m = s["meetings"][clip] = _meeting(cur, city, clip, day)
            s["items"][clip] = {key: _item(cur, m, title, description=description, number=number, consent=consent)
                                for key, title, description, number, consent in meeting.ROWS}
            s["votes"][clip] = _store_votes(cur, m, clip, meeting.MINUTES)
            # The roll calls stand in the minutes' order: the consent agenda's, the paving, the mowing, and two more.
            _link(cur, s["votes"][clip][1], s["items"][clip]["paving"])
            (agendas / f"{clip}.txt").write_text(meeting.AGENDA, encoding="utf-8")
            if text:
                (cache / f"minutes-{clip}.txt").write_text(meeting.MINUTES, encoding="utf-8")
        for clip, day in (("9504", date(2019, 5, 7)), ("9505", date(2020, 1, 7))):
            s["meetings"][clip] = _meeting(cur, city, clip, day)
            s["items"][clip] = {"withdrawn": _item(cur, s["meetings"][clip], "ITEM 8. WITHDRAWN",
                                                   description=meeting.WITHDRAWN_BY_AGENDA, number="8")}
        _store_votes(cur, s["meetings"]["9505"], "9505", meeting.MINUTES)
    yield s
    _delete_cities()


def _list(s, year=2019, hold=("9502", "9503")) -> dict:
    from docket.services.no_vote_items import list_no_vote_items

    return list_no_vote_items(SLUG, year, minutes_dir=s["cache"], agendas_dir=s["agendas"], hold_clips=hold)


def _apply(listing, s, **kwargs) -> dict:
    from docket.services.no_vote_items import apply_no_vote

    return apply_no_vote(SLUG, listing, **{"expect": len(VALUES), "save_path": s["run"] / "saved.json", "write": True,
                                           **kwargs})


def _main(*argv) -> int:
    from scripts.mark_no_vote_items import main

    return main([str(arg) for arg in argv])


def _list_args(s, out, year=2019) -> list:
    hold = s["run"] / "hold.txt"
    hold.write_text("# the twins\n9502\n9503\n")
    return ["list", "--city", SLUG, "--year", year, "--cache", s["cache"], "--agendas", s["agendas"],
            "--hold-clips", hold, "--out", out]


def _apply_args(s, listing, *more, expect=None, save="saved.json", year=2019) -> list:
    return ["apply", "--city", SLUG, "--year", year, "--list", listing,
            "--expect", len(VALUES) if expect is None else expect, "--save", s["run"] / save, *more]


def _marked() -> dict[int, str]:
    """Every value any row of `agenda_items` holds."""
    with db_cursor() as cur:
        cur.execute("SELECT id, no_vote_reason FROM agenda_items WHERE no_vote_reason IS NOT NULL")
        return {row["id"]: row["no_vote_reason"] for row in cur.fetchall()}


def _rows(s) -> dict[int, dict]:
    """The city's item rows whole, but for the one column the write sets."""
    with db_cursor() as cur:
        cur.execute("""SELECT ai.* FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id
                        WHERE m.municipality_id = %s""", (s["city"],))
        return {row["id"]: {key: value for key, value in row.items() if key != "no_vote_reason"} for row in cur.fetchall()}


# --- the listing ------------------------------------------------------------------------------------


def test_the_listing_gives_each_unlinked_item_what_its_documents_say(seeded):
    s = seeded
    listing = _list(s)
    of = {item_id: key for key, item_id in s["items"]["9501"].items()}
    assert {of[item["item_id"]]: item["no_vote_reason"] for item in listing["items"]} == VALUES
    assert (listing["slug"], listing["year"], listing["migrated"]) == (SLUG, 2019, True)
    counts = listing["counts"]
    assert counts["by_reason"] == {**dict.fromkeys(counts["by_reason"], 0), **Counter(VALUES.values())}
    assert list(counts["by_reason"]) == ["withdrawn", "deferred", "referred", "communication", "presentation", "hearing",
                                         "tabled", "held_over", "preliminary", "nomination", "no_action"]
    assert counts["no_value"] == {**dict.fromkeys(counts["no_value"], 0), **Counter(NO_VALUE.values())}
    assert (counts["meetings"], counts["held"], counts["no_minutes_text"], counts["no_agenda_text"]) == (3, 2, 0, 0)
    assert (counts["linked"], counts["planned"], counts["duplicates"]) == (len(LINKED), len(PLANNED), len(DUPLICATE))
    assert counts["items"] == len(meeting.EXPECTED) + len(DUPLICATE)
    # Every item is counted once: linked, left to the rematch, a second row, or asked about.
    assert counts["items"] == counts["linked"] + counts["planned"] + counts["duplicates"] + counts["asked"]
    assert counts["asked"] == sum(counts["by_reason"].values()) + sum(counts["no_value"].values())
    assert (counts["would_mark"], counts["already_marked"], counts["marked_otherwise"]) == (len(VALUES), 0, 0)
    assert counts["withheld"] == 1           # the hydrant's notice, which the consent agenda's vote holds
    (deferred,) = [item for item in listing["items"] if of[item["item_id"]] == "deferred"]
    assert deferred == {
        "item_id": s["items"]["9501"]["deferred"], "meeting_id": s["meetings"]["9501"], "clip": "9501",
        "meeting_date": "2019-04-16", "printed_number": "10", "no_vote_reason": "deferred", "source": "minutes",
        "basis": "minutes_heading", "text": meeting.DEFERRED, "state": "would mark", "words_md5": deferred["words_md5"],
        "words": f"THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | {meeting.DEFERRED}"}
    numbers = [int(item["printed_number"]) for item in listing["items"]]
    assert numbers == sorted(numbers)
    assert _marked() == {}


def test_a_meeting_whose_minutes_are_not_cached_gives_only_the_agendas_marks(seeded):
    s = seeded
    listing = _list(s, hold=("9501", "9502"))
    of = {item_id: key for key, item_id in s["items"]["9503"].items()}
    assert {of[item["item_id"]]: item["no_vote_reason"] for item in listing["items"]} == {
        "withdrawn by agenda": "withdrawn", "no action": "no_action", "carried over": "deferred"}
    assert (listing["counts"]["no_minutes_text"], listing["counts"]["planned"]) == (1, 0)
    (s["agendas"] / "9503.txt").unlink()
    assert _list(s, hold=("9501", "9502"))["counts"]["no_agenda_text"] == 1


def test_only_the_years_meetings_with_minutes_votes_are_read(seeded):
    s = seeded
    # 9504 holds a WITHDRAWN item and no minutes vote; 9505 is another year's.
    listed = {item["meeting_id"] for item in _list(s, hold=())["items"]}
    assert listed == {s["meetings"][clip] for clip in ("9501", "9502", "9503")}
    later = _list(s, year=2020, hold=())
    assert [item["item_id"] for item in later["items"]] == [s["items"]["9505"]["withdrawn"]]
    # A vote another city's reader wrote makes no meeting one of these.
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET minutes_reader = 'mobile' WHERE meeting_id = %s", (s["meetings"]["9505"],))
    assert _list(s, year=2020, hold=())["counts"]["meetings"] == 0


def test_a_hidden_link_leaves_an_item_to_be_asked_about(seeded):
    s = seeded
    item = s["items"]["9501"]["withdrawn by agenda"]
    with db_cursor() as cur:
        link = _link(cur, s["votes"]["9501"][4], item, active=False, reason="rematch_undo")
    assert item in {listed["item_id"] for listed in _list(s)["items"]}
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_active = TRUE, deactivated_reason = NULL WHERE id = %s", (link,))
    assert item not in {listed["item_id"] for listed in _list(s)["items"]}


# --- the write ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("method, left_to_it", [("consent_section", {"orchestra"}), ("consent_stretch", {"consent"})])
def test_only_what_the_rematch_would_write_is_left_to_it(seeded, monkeypatch, method, left_to_it):
    """A consent vote's items stand beside their methods (decision `0189`): one method switched on is left its own items, and
    the other's are asked about still, the consent vote that holds their words being no reason of theirs."""
    import docket.services.vote_passage_rematch as rematch

    with db_cursor() as cur:          # the agenda marks one of the consent vote's two matters, and not the other
        cur.execute("UPDATE agenda_items SET is_consent = FALSE, title = replace(title, 'CONSENT ', '') WHERE id = %s",
                    (seeded["items"]["9501"]["consent"],))
    monkeypatch.setattr(rematch, "METHODS_ON", rematch.METHODS_ON | {method})
    monkeypatch.setattr(rematch, "CONFIDENCE", {**rematch.CONFIDENCE, method: 0.97})
    counts = _list(seeded)["counts"]
    assert counts["planned"] == len(PLANNED | left_to_it)
    assert counts["no_value"]["consent_vote"] == sum(said == "consent_vote" for said in NO_VALUE.values()) - len(left_to_it)


def test_the_script_lists_applies_once_and_checks(seeded, capsys, monkeypatch):
    s = seeded
    before = _rows(s)
    ids = s["items"]["9501"]
    listing = s["run"] / "list-2019.json"
    values = Counter(VALUES.values())
    # The listing, the dry run and the check read only, and say so to the database.
    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    assert _main(*_list_args(s, listing)) == 0
    out = capsys.readouterr().out.splitlines()
    assert (f"item {ids['withdrawn by agenda']} clip 9501 2019-04-16 no. 8: withdrawn (agenda): "
            "ITEM 8. WITHDRAWN PER CITY ATTORNEY") in out
    assert out[-7:] == [
        f"city={SLUG} year=2019 meetings=3 held=2 without agenda text=0 without minutes text=0",
        "items=30 linked=1 the rematch would link=3 duplicate rows=1 asked=25",
        " ".join(f"{reason}={values.get(reason, 0)}" for reason in json.loads(listing.read_text())["counts"]["by_reason"]),
        "no value=9 (no_text=2 no_minutes=0 consent_vote=4 roll_call=0 elsewhere=1 nowhere=2) withheld=1",
        "would mark=16 already marked=0 marked otherwise=0",
        f"list: {listing}", "nothing written"]
    assert len(out) == len(VALUES) + 7
    assert _main(*_apply_args(s, listing)) == 0
    assert capsys.readouterr().out.splitlines() == [
        "would mark=16 expected=16 skipped=0 (no such item=0 has a value=0 has an active link=0 other words=0)",
        "nothing written; --yes writes"]
    assert _main(*_apply_args(s, listing, expect=15)) == 3
    assert capsys.readouterr().err == "refused: --expect 15 where the list has would mark=16; nothing written\n"
    assert _marked() == {} and not (s["run"] / "saved.json").exists()

    # The writing run with PGOPTIONS still set is refused by the database, and leaves no file.
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        _main(*_apply_args(s, listing, "--yes"))
    assert not (s["run"] / "saved.json").exists()
    monkeypatch.delenv("PGOPTIONS")
    assert _main(*_apply_args(s, listing, "--yes")) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"marked=16 saved={s['run'] / 'saved.json'}"
    assert _marked() == {ids[key]: value for key, value in VALUES.items()}
    assert _rows(s) == before                # one column and no other, and no other row
    saved = json.loads((s["run"] / "saved.json").read_text())
    assert (saved["slug"], saved["year"]) == (SLUG, 2019)
    assert {row["id"]: row["no_vote_reason"] for row in saved["rows"]} == _marked()

    # The second run, on the same list or on a new one.
    assert _main(*_apply_args(s, listing, "--yes", save="again.json")) == 0
    assert capsys.readouterr().out == "nothing to do\n" and not (s["run"] / "again.json").exists()
    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    again = s["run"] / "list-again.json"
    assert _main(*_list_args(s, again)) == 0
    out = capsys.readouterr().out.splitlines()
    assert "would mark=0 already marked=16 marked otherwise=0" in out
    assert sum(line.endswith(" [already marked]") for line in out) == 16
    assert _main(*_apply_args(s, again, expect=0)) == 0
    assert capsys.readouterr().out == "nothing to do\n"

    # The check: every value counted, and the one fault once an item with a value is linked.
    assert _main("check", "--city", SLUG) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == f"city={SLUG} items={len(before)} with a value=16"
    assert out[1].startswith("withdrawn=2 deferred=4 referred=1 communication=2 ")
    assert out[2:] == ["a value on an item with an active vote link=0", "check: ok"]
    monkeypatch.delenv("PGOPTIONS")
    with db_cursor() as cur:
        _link(cur, s["votes"]["9501"][4], ids["referred"])
        _link(cur, s["votes"]["9501"][4], ids["tabled"], active=False, reason="rematch_undo")
    assert _main("check", "--city", SLUG) == 4
    out = capsys.readouterr().out.splitlines()
    assert out[2:] == [f"item {ids['referred']} clip 9501 2019-04-16: referred, and has an active vote link",
                       "a value on an item with an active vote link=1", "check: FAILED"]


def test_an_item_that_changed_since_the_listing_is_passed_over_and_counted(seeded):
    s = seeded
    ids = s["items"]["9501"]
    listing = _list(s)
    with db_cursor() as cur:
        _link(cur, s["votes"]["9501"][4], ids["referred"])
        cur.execute("UPDATE agenda_items SET title = 'ITEM 8.' WHERE id = %s", (ids["withdrawn by agenda"],))
        cur.execute("UPDATE agenda_items SET description = description || ' as amended' WHERE id = %s", (ids["deferred"],))
        cur.execute("UPDATE agenda_items SET no_vote_reason = 'tabled' WHERE id = %s", (ids["held over"],))
        cur.execute("DELETE FROM agenda_items WHERE id = %s", (ids["pump"],))
        # A row that is now another city's is no row of this one.
        other = _meeting(cur, _city(cur, OTHER_SLUG), "9501", date(2019, 4, 16))
        cur.execute("UPDATE agenda_items SET meeting_id = %s WHERE id = %s", (other, ids["boiler"]))
    result = _apply(listing, s)
    assert result["skipped"] == {"no such item": 2, "has a value": 1, "has an active link": 1, "other words": 2}
    assert (result["outcome"], result["listed"], result["would_mark"], result["marked"]) == ("written", 16, 10, 10)
    left = {"referred", "withdrawn by agenda", "deferred", "held over", "pump", "boiler"}
    assert _marked() == {**{ids[key]: value for key, value in VALUES.items() if key not in left}, ids["held over"]: "tabled"}
    assert len(json.loads((s["run"] / "saved.json").read_text())["rows"]) == 10
    # A new listing names the other value and would not write over it.
    (held_over,) = [item for item in _list(s)["items"] if item["item_id"] == ids["held over"]]
    assert held_over["state"] == "marked tabled, left alone"
    assert _list(s)["counts"]["marked_otherwise"] == 1


@pytest.mark.parametrize("change", ["linked", "marked", "words", "city"])
def test_the_statement_repeats_each_condition_and_a_short_count_rolls_back(seeded, monkeypatch, change):
    """With the look under the lock blinded, the statement itself still leaves the changed row alone; the count
    is then short, nothing is kept and the save file goes."""
    from docket.services import no_vote_items
    from docket.services.heading_links import Refused

    s = seeded
    ids = s["items"]["9501"]
    listing = _list(s)
    with db_cursor() as cur:
        if change == "linked":
            _link(cur, s["votes"]["9501"][4], ids["referred"])
        elif change == "marked":
            cur.execute("UPDATE agenda_items SET no_vote_reason = 'tabled' WHERE id = %s", (ids["referred"],))
        elif change == "words":
            cur.execute("UPDATE agenda_items SET title = 'ITEM 11' WHERE id = %s", (ids["referred"],))
        else:
            other = _meeting(cur, _city(cur, OTHER_SLUG), "9501", date(2019, 4, 16))
            cur.execute("UPDATE agenda_items SET meeting_id = %s WHERE id = %s", (other, ids["referred"]))
    before = _marked()
    monkeypatch.setattr(no_vote_items, "_skip", lambda item, row: None)
    with pytest.raises(Refused, match=r"^refused: 15 rows would change where 16 were to be marked; rolled back$"):
        _apply(listing, s)
    assert _marked() == before and not (s["run"] / "saved.json").exists()


def test_the_rows_are_locked_between_the_look_and_the_statement(seeded, monkeypatch):
    """A link to a listed item waits for the write: made from another session in between, it is refused the row."""
    from docket.services import no_vote_items

    s = seeded
    tried = []

    def skip(item, row):
        if not tried:
            with pytest.raises(psycopg2.errors.LockNotAvailable), db_cursor() as cur:
                cur.execute("SET LOCAL lock_timeout = '200ms'")
                _link(cur, s["votes"]["9501"][4], item["item_id"])
            tried.append(item["item_id"])

    listing = _list(s)
    monkeypatch.setattr(no_vote_items, "_skip", skip)
    assert _apply(listing, s)["marked"] == 16 and len(tried) == 1


def test_a_save_file_that_exists_is_not_written_over(seeded, capsys):
    s = seeded
    listing = s["run"] / "list.json"
    assert _main(*_list_args(s, listing)) == 0
    (s["run"] / "saved.json").write_text("another run's\n")
    capsys.readouterr()
    assert _main(*_apply_args(s, listing, "--yes")) == 2
    assert capsys.readouterr().err == (f"{s['run'] / 'saved.json'} exists and is not written over; "
                                       "name a save file that does not exist\n")
    assert (s["run"] / "saved.json").read_text() == "another run's\n" and _marked() == {}


# --- what stops the script ----------------------------------------------------------------------------


def test_a_wrong_city_year_or_file_stops_the_script_with_nothing_written(seeded, capsys):
    s = seeded
    listing = s["run"] / "list.json"
    args = _list_args(s, listing)
    assert _main(*["no-such-city" if arg == SLUG else arg for arg in args]) == 1
    assert "no municipality with slug 'no-such-city'" in capsys.readouterr().err
    assert _main("check", "--city", "no-such-city") == 1
    assert _main(*[s["run"] / "nowhere" if arg == s["agendas"] else arg for arg in args]) == 2
    assert capsys.readouterr().err.endswith("nowhere is not a directory\n")
    (s["run"] / "bad-hold.txt").write_text("the twins\n")
    assert _main(*[s["run"] / "bad-hold.txt" if arg == s["run"] / "hold.txt" else arg for arg in args]) == 2
    assert not listing.exists()
    assert _main(*_apply_args(s, listing, "--yes")) == 2               # no such file
    listing.write_text("[]\n")
    assert _main(*_apply_args(s, listing, "--yes")) == 2               # not a listing
    assert _main(*args) == 0
    capsys.readouterr()
    assert _main(*_apply_args(s, listing, "--yes", year=2020)) == 2
    assert capsys.readouterr().err == f"{listing} lists {SLUG} 2019, not {SLUG} 2020\n"
    assert _marked() == {}


def test_a_database_without_the_migration_is_listed_and_refused_a_write(seeded, capsys):
    from docket.migrations import runner

    s = seeded
    listing = s["run"] / "list.json"
    with db() as conn:
        runner.rollback_migration(conn, 56)
    try:
        capsys.readouterr()
        assert _main(*_list_args(s, listing)) == 0
        out = capsys.readouterr().out.splitlines()
        assert "would mark=16 already marked=0 marked otherwise=0" in out
        assert "migration 056_no_vote_reason is not applied: a writing run would be refused" in out
        refused = ("refused: this database has no column agenda_items.no_vote_reason "
                   "(migration 056_no_vote_reason is not applied); nothing written\n")
        for more in ((), ("--yes",)):
            assert _main(*_apply_args(s, listing, *more)) == 3
            assert capsys.readouterr().err == refused
        assert _main("check", "--city", SLUG) == 3
        assert capsys.readouterr().err == refused
        assert not (s["run"] / "saved.json").exists()
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
    assert _apply(json.loads(listing.read_text()), s)["marked"] == 16
