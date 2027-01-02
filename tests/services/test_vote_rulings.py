"""Tests of docket.services.vote_rulings and scripts/vote_rulings.py on the throwaway database (plan
`birmingham-vote-rulings`, M3): the blind sheet built from stored votes and a cached minutes text, read
back by the reading aids of M2; the guarded apply of a rulings file; the check; the page's data files.

The rows are seeded under a city of the test's own, on a meeting whose clip is a development clip by the
arithmetic of `meeting_class` (the aids refuse a development sheet holding a held clip). The votes are
what `parse_minutes` reads from the fixture minutes, stored as ingest stores them (`external_id`
`<clip>-vote-<n>`, `raw_text` the parsed vote's). The service is imported inside each test, so the file
collects before it exists.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import psycopg2.extras
import pytest

from docket.db import db, db_cursor

REPO = Path(__file__).resolve().parents[2]
AIDS = REPO / "docs" / "research" / "2027-01-01-vote-links-finish" / "aids"
SLUG = "test_vote_rulings"

MINUTES = """CITY COUNCIL MINUTES
March 5, 2024

The Council of the City of Birmingham met in regular session. Present on Roll Call: Council
President Smitherman, Councilmembers Alexander, Williams, O'Quinn, Tate. Absent: None

Councilmember Alexander moved that the minutes of the meeting of February 27, 2024 be
approved as submitted, which motion was seconded by Councilmember Williams, and upon the
roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the
motion adopted.

The following resolution was introduced by Councilmember Williams:

RESOLUTION NO. 101-24

BE IT RESOLVED by the Council of the City of Birmingham that the Mayor be and is hereby
authorized to execute an agreement with HCL Contracting Inc. in the amount of two million
three hundred thousand dollars ($2,300,000) for paving services on 9th Avenue North.

Councilmember Williams moved its adoption, which motion was seconded by Councilmember
Alexander, and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the
resolution adopted.

Councilmember Alexander moved that Resolution No. 101-24 be amended by striking the words
"9th Avenue North" and inserting "9th Avenue North and 10th Avenue North", which motion was
seconded by Councilmember Tate, and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the
motion to amend adopted.

The following resolution was introduced by Councilmember Tate:

RESOLUTION NO. 102-24

BE IT RESOLVED by the Council of the City of Birmingham that the structure at 1200 Pine
Street be and is hereby ordered demolished as a public nuisance.

Councilmember Tate moved that said resolution be deferred for two weeks, which motion was
seconded by Councilmember O'Quinn, and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the
motion to defer adopted.

Councilmember O'Quinn moved to adjourn, which motion was seconded by Councilmember Tate,
and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the
motion adopted.
"""

AGENDA = """CITY COUNCIL AGENDA
March 5, 2024

ITEM 7. A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc.
in the amount of $2,300,000 for paving services on 9th Avenue North (Project No. 2024-014).

ITEM 9. A Resolution ordering the demolition of the structure at 1200 Pine Street.

ITEM 10. A Resolution ordering the demolition of the structure at 1208 Pine Street.
"""

FORBIDDEN = ("state", "method", "candidates", "evidence", "existing")
# Item 9's stored description, over 300 characters: the sheet prints the first 300.
LONG_NINE = ("A Resolution ordering the demolition of the structure at 1200 Pine Street, the owner having failed to "
             "abate the nuisance after notice under Section 11-40-30 of the Code of Alabama, and directing the "
             "Director of Planning, Engineering and Permits to proceed with the demolition and to assess the cost "
             "against the property as provided by law, the cost not to exceed the amount bid.")
assert len(LONG_NINE) > 300


def _development_clip() -> str:
    from docket.services.pilot_snapshot import meeting_class

    return next(c for c in map(str, range(1600, 9000)) if meeting_class(c) == "tuning")


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute("DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)", (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def seeded(tmp_path, monkeypatch):
    """A city, one development meeting with its parsed votes stored, four items and a heading, a run
    directory with the minutes and agenda cached; the aids importable. Returns what the tests name."""
    from docket.analysis.minutes_parser import parse_minutes

    monkeypatch.syspath_prepend(str(AIDS))
    _delete_city()
    clip = _development_clip()
    parsed = parse_minutes(MINUTES).votes
    assert len(parsed) == 5
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE) RETURNING id""", (SLUG, SLUG))
        city_id = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url, minutes_url)
               VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
            (city_id, clip, date(2024, 3, 5), f"https://example.test/minutes/{clip}"))
        meeting_id = cur.fetchone()["id"]
        items = {}
        for key, title, description, number in (
            ("heading", "ROLL CALL", None, None),
            ("heading2", "PLEDGE OF ALLEGIANCE", None, "2"),     # a player row: an item_number, no marker, no text
            ("7", "Item 7. A Resolution authorizing the Mayor to execute an agreement",
             "A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc. in the amount of "
             "$2,300,000 for paving services on 9th Avenue North (Project No. 2024-014).", None),
            ("10", "Item 10. A Resolution ordering the demolition of the structure at 1208 Pine Street.", None, None),
            ("10b", "Item 10. (second row of the pair)", "The second stored row of item 10.", None),
            ("9", "Item 9. A Resolution ordering the demolition of the structure at 1200 Pine Street.", LONG_NINE, None),
            ("nonumber", "A Resolution with no marker and no item number", "An unnumbered stored row with text.", None),
        ):
            cur.execute("INSERT INTO agenda_items (meeting_id, title, description, item_number) VALUES (%s, %s, %s, %s) "
                        "RETURNING id", (meeting_id, title, description, number))
            items[key] = cur.fetchone()["id"]
        votes = []
        for n, vote in enumerate(parsed, 1):
            cur.execute(
                """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                                      needs_review, resolution_number, raw_text)
                   VALUES (%s, %s, 'minutes_text', %s, %s, %s, 0, 'high', FALSE, %s, %s) RETURNING id""",
                (meeting_id, f"{clip}-vote-{n}", vote.result, len(vote.ayes), len(vote.nays), vote.resolution_number,
                 vote.raw_text))
            votes.append(cur.fetchone()["id"])
    run = tmp_path / "run"
    (run / "cache" / "minutes").mkdir(parents=True)
    (run / "cache" / "agendas").mkdir(parents=True)
    (run / "cache" / "minutes" / f"minutes-{clip}.txt").write_text(MINUTES, encoding="utf-8")
    (run / "cache" / "agendas" / f"{clip}.txt").write_text(AGENDA, encoding="utf-8")
    yield {"city_id": city_id, "meeting_id": meeting_id, "clip": clip, "items": items, "votes": votes,
           "parsed": parsed, "run": run}
    _delete_city()
    for name in ("common", "view", "items", "mins", "put"):
        sys.modules.pop(name, None)


def _service():
    from docket.services import vote_rulings

    return vote_rulings


def _main():
    from scripts.vote_rulings import main

    return main


def _keys(s) -> list[str]:
    return [s.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]


def _link(vote_id: int, item_id: int, *, method="text_similarity", active=True, manual=False) -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method, match_confidence,
                                              provisional, is_manual, is_active)
               VALUES (%s, %s, 'explicit', %s, 0.75, FALSE, %s, %s) RETURNING id""",
            (vote_id, item_id, method, manual, active))
        return cur.fetchone()["id"]


def _links(vote_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute("""SELECT agenda_item_id, is_active, is_manual, match_method, association_type, provisional,
                              match_confidence, excerpt_context, deactivated_reason
                         FROM vote_agenda_items WHERE vote_id = %s ORDER BY id""", (vote_id,))
        return [dict(row) for row in cur.fetchall()]


def _mark(vote_id: int):
    with db_cursor() as cur:
        cur.execute("SELECT no_item_reason FROM votes WHERE id = %s", (vote_id,))
        return cur.fetchone()["no_item_reason"]


def _checksum() -> tuple:
    with db_cursor() as cur:
        cur.execute("SELECT count(*) AS n, md5(string_agg(t::text, '|' ORDER BY id)) AS h FROM vote_agenda_items t")
        links = tuple(cur.fetchone().values())
        cur.execute("SELECT count(*) AS n, md5(string_agg(t::text, '|' ORDER BY id)) AS h FROM votes t")
        return links, tuple(cur.fetchone().values())


class _Seeded:
    def __init__(self, seeded: dict):
        self.__dict__.update(seeded)


# --- the sheet -------------------------------------------------------------------------------------


def test_the_whole_sheet_has_a_row_per_stored_vote_in_the_aids_format_and_nothing_a_program_proposed(seeded, capsys):
    vr = _service()
    s = _Seeded(seeded)
    from docket.analysis.vote_passage import read_passages

    sheet, table = vr.build_sheet(s.run, 2024, "development", queue=None, whole=True, cache=s.run / "cache", slug=SLUG)
    assert (sheet, table) == (s.run / "sheets" / "2024-development.md", s.run / "sheets" / "2024-development-rows.tsv")
    text = sheet.read_text(encoding="utf-8")
    head = text.split("\n", 1)[0]
    assert head.startswith("# Blind sheet 2024 development: 5 rows of 1 meetings; built ") and "conventions sha256 " in head
    common = importlib.import_module("common")
    meetings, rows, items = common.parse_sheet(text)
    assert meetings == {s.clip: "2024-03-05"}
    assert sorted(rows) == [1, 2, 3, 4, 5]
    keys = _keys(vr) if False else [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    assert [rows[n].key for n in range(1, 6)] == keys
    assert [rows[n].index for n in range(1, 6)] == [0, 1, 2, 3, 4]
    assert all(rows[n].asks is None for n in rows)   # `Asks: which item`
    passages = read_passages(MINUTES)
    # Row 3 is the bare motion to amend Resolution 101-24: it shows the unit's words (vote 1's passage,
    # at its offset) and then its own motion.
    row3 = rows[3].text
    assert f"Unit words (offset {passages[1].start}, {len(passages[1].text)} characters):" in row3
    assert "    RESOLUTION NO. 101-24" in row3 and "\nMotion:\n" in row3
    assert "    Councilmember Alexander moved that Resolution No. 101-24 be amended" in row3
    # Row 2 opens its own document: the same words, no Motion line.
    assert "Motion:" not in rows[2].text and "    RESOLUTION NO. 101-24" in rows[2].text
    # Row 5, the adjournment, has no unit: its own passage, whose words are its motion.
    assert "Motion:" not in rows[5].text and "moved to adjourn" in rows[5].text
    assert f"Its tally is index 4: Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate Nays: None" in rows[5].text
    # Every line of the words is indented, so a quotation copied from the sheet stands in the minutes.
    body = [line for line in row3.split("\n")[5:] if line and not line.startswith(("Motion:",))]
    assert all(line.startswith("    ") for line in body)
    # The items: by printed number, the heading left out, the two rows of 10 one line, 300 characters at most.
    assert items[s.clip] == [
        "- 7 (Item 7.): A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc. in the "
        "amount of $2,300,000 for paving services on 9th Avenue North (Project No. 2024-014).",
        "- 9 (Item 9.): " + LONG_NINE[:300],
        "- 10 (Item 10.): Item 10. A Resolution ordering the demolition of the structure at 1208 Pine Street. "
        "The second stored row of item 10.",
    ]
    assert "ROLL CALL" not in text and "PLEDGE" not in text and "unnumbered" not in text and "None (" not in text
    for word in FORBIDDEN:
        assert word not in text.lower().replace("the following resolution", ""), word
    # No vote id: every line that is not the words (indented) is one of the format's line forms.
    import re

    forms = re.compile(r"^(# Blind sheet |## Clip \S+ \(\d{4}-\d\d-\d\d\)$|### Row \d+$|Key: \S+$|Its tally is index \d+: |"
                       r"Asks: which item$|Unit words \(offset \d+, \d+ characters\):$|Motion:$|### Items of clip \S+$|- \S+ \(.*?\): )")
    for line in text.splitlines():
        if line and not line.startswith("    "):
            assert forms.match(line), line
    # The table names the same votes with their ids and carries the rules' columns, empty for a whole sheet.
    lines = table.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\tside"
    assert lines[1] == f"1\t{keys[0]}\t{s.votes[0]}\t{s.clip}\t2024-03-05\t0\t\t\t\t\t"
    assert len(lines) == 6
    # The aids accept the sheet: put.py writes a good reading of row 2 into the reader's own file.
    put = importlib.import_module("put")
    argv = ["--run", str(s.run), "--year", "2024", "--split", "development", "--log", str(s.run.parent / "scratch" / "log"),
            "--reader", "A", "--batch", "b1", "--rows", "1-5", "2", "7", "adoption",
            "agreement with HCL Contracting Inc. in the amount", "HCL Contracting Inc.\nin the amount of $2,300,000", "paving"]
    try:
        code = put.main(argv)
    except SystemExit as exc:
        code = exc.code
    out, err = capsys.readouterr()
    assert code == 0, err
    written = (s.run / "readings" / "2024" / "development" / "A-b1.tsv").read_text(encoding="utf-8").splitlines()
    assert written[1].startswith(f"2\t{keys[1]}\t\t{s.clip}\t2024-03-05\t1\t7\tadoption\t")


def test_the_queue_sheet_holds_the_queues_votes_of_the_split_and_the_table_carries_the_rules_columns(seeded):
    vr = _service()
    s = _Seeded(seeded)
    held_clip = next(c for c in map(str, range(1600, 9000)) if vr.split_of(c) == "held")
    queue = s.run / "queue-2024.jsonl"
    lines = [
        {"vote_id": s.votes[1], "clip": s.clip, "meeting_date": "2024-03-05", "index": 1, "role": "adoption",
         "unit_vote_id": s.votes[1], "state": "suggestion", "method": "text", "item_ids": [s.items["7"]],
         "printed_numbers": ["7"], "evidence": "0.61", "reason": None,
         "candidates": [[s.items["7"], "7", 0.61, 0.3]], "neighbours": [], "existing": []},
        {"vote_id": s.votes[3], "clip": s.clip, "meeting_date": "2024-03-05", "index": 3, "role": "defer",
         "unit_vote_id": s.votes[3], "state": "unlinked", "method": None, "item_ids": [], "printed_numbers": [],
         "evidence": None, "reason": "two_or_more", "candidates": [], "neighbours": [], "existing": []},
        {"vote_id": s.votes[4], "clip": s.clip, "meeting_date": "2024-03-05", "index": 2, "state": "unlinked"},
        {"vote_id": 1, "clip": held_clip, "meeting_date": "2024-03-12", "index": 0, "state": "unlinked"},
    ]
    queue.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    planned = vr.sheet_rows(SLUG, 2024, "development", queue=queue, whole=False, cache=s.run / "cache")
    assert [(row["n"], row["index"], row["vote_id"]) for row in planned["rows"]] == [(1, 1, s.votes[1]), (2, 3, s.votes[3])]
    assert planned["skipped"] == {"other split": 1, "index differs from the queue": 1}
    assert [(row["state"], row["method"], row["item"]) for row in planned["rows"]] == [("suggestion", "text", "7"), ("unlinked", "", "")]
    text = vr.sheet_text(2024, "development", planned)
    for word in FORBIDDEN:
        assert word not in text.lower().replace("the following resolution", ""), word
    assert "suggestion" not in text and "two_or_more" not in text and "0.61" not in text
    table = vr.table_text(planned).splitlines()
    assert table[1].endswith("\t1\t\tsuggestion\ttext\t7\t") and table[2].endswith("\t3\t\tunlinked\t\t\t")
    # The script writes both files and says what was left out.
    from scripts.vote_rulings import main

    code = main(["sheet", "--run", str(s.run), "--year", "2024", "--split", "development", "--queue", str(queue), "--city", SLUG])
    assert code == 0
    assert (s.run / "sheets" / "2024-development.md").is_file() and (s.run / "sheets" / "2024-development-rows.tsv").is_file()
    # The listing carries the queue's hidden fields for the development rows, with the sheet's n and key.
    result = vr.write_listing(s.run, 2024, queue)
    records = [json.loads(line) for line in Path(result["path"]).read_text().splitlines()]
    assert result["rows"] == 2 and result["held_left_out"] == 1 and result["not_in_sheet"] == 1
    assert records[0]["n"] == 1 and records[0]["key"] == vr.vote_key(s.clip, 1, s.parsed[1].raw_text)
    assert records[0]["state"] == "suggestion" and records[0]["candidates"] == [[s.items["7"], "7", 0.61, 0.3]]


def _run_aid(module, argv: list[str]) -> int:
    try:
        return module.main(list(argv))
    except SystemExit as exc:
        return exc.code


def _consent_queue(s: _Seeded, vr) -> Path:
    """A queue file in the rematch's M2b shape: two per-item lines of a `consent_differs` vote (vote 1,
    asked about item 7 from the links' side and item 9 from the proposal's), an `unlinked` line (vote 3)
    and a line whose `index` is None (vote 4: a vote the rules did not reach). The hidden fields carry
    words the sheet must not show."""
    queue = s.run / "queue-2024.jsonl"
    consent = {"vote_id": s.votes[1], "clip": s.clip, "meeting_date": "2024-03-05", "index": 1, "role": "adoption",
               "unit_vote_id": s.votes[1], "state": "consent_differs", "method": "consent_section",
               "evidence": "3 consent items", "reason": None, "candidates": [], "neighbours": {"before": [], "after": []},
               "existing": [{"item_id": s.items["7"], "method": "consent_named", "is_manual": False}],
               "only_in_links": [{"item_id": s.items["7"], "printed_number": "7"}],
               "only_in_proposal": [{"item_id": s.items["9"], "printed_number": "9"}], "in_both": []}
    lines = [
        {**consent, "item_ids": [s.items["7"]], "printed_numbers": ["7"], "asks": "7", "side": "links"},
        {**consent, "item_ids": [s.items["9"]], "printed_numbers": ["9"], "asks": "9", "side": "proposal"},
        {"vote_id": s.votes[3], "clip": s.clip, "meeting_date": "2024-03-05", "index": 3, "role": "defer",
         "unit_vote_id": s.votes[3], "state": "unlinked", "method": None, "item_ids": [], "printed_numbers": [],
         "evidence": None, "reason": "two_or_more", "candidates": [], "neighbours": [], "existing": [],
         "only_in_links": [], "only_in_proposal": [], "in_both": [], "asks": None, "side": None},
        {"vote_id": s.votes[4], "clip": s.clip, "meeting_date": "2024-03-05", "index": None, "role": None,
         "unit_vote_id": None, "state": "unlinked", "method": None, "item_ids": [], "printed_numbers": [],
         "evidence": None, "reason": "no_passage", "candidates": [], "neighbours": [], "existing": [],
         "only_in_links": [], "only_in_proposal": [], "in_both": [], "asks": None, "side": None},
    ]
    queue.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return queue


def test_a_consent_differs_line_is_a_yes_no_row_an_index_none_line_is_listed_with_its_reason_and_the_table_keeps_side(seeded, capsys):
    """M5, first part. A per-item line of a `consent_differs` vote is a row whose `Asks:` is `item <N>`, N
    the line's printed number, with the vote's words; a line whose `index` is None is not a row but a line
    of the listed-with-a-reason file beside the sheet; the table carries `side`."""
    vr = _service()
    s = _Seeded(seeded)
    queue = _consent_queue(s, vr)
    planned = vr.sheet_rows(SLUG, 2024, "development", queue=queue, whole=False, cache=s.run / "cache")
    assert [(row["n"], row["index"], row["asks"], row["side"]) for row in planned["rows"]] == [
        (1, 1, "7", "links"), (2, 1, "9", "proposal"), (3, 3, None, "")]
    assert planned["listed"] == [{"vote_id": s.votes[4], "clip": s.clip, "meeting_date": "2024-03-05",
                                  "state": "unlinked", "reason": "no_passage"}]
    assert planned["skipped"] == {}
    text = vr.sheet_text(2024, "development", planned)
    assert "\nAsks: item 7\n" in text and "\nAsks: item 9\n" in text and text.count("Asks: which item") == 1
    common = importlib.import_module("common")
    _meetings, rows, items = common.parse_sheet(text)
    assert (rows[1].asks, rows[2].asks, rows[3].asks) == ("7", "9", None) and rows[1].key == rows[2].key
    assert "    RESOLUTION NO. 101-24" in rows[1].text and "    RESOLUTION NO. 101-24" in rows[2].text
    assert [line.split(" ")[1] for line in items[s.clip]] == ["7", "9", "10"]
    table = vr.table_text(planned).splitlines()
    assert table[0] == "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\tside"
    assert table[1].endswith("\t1\t7\tconsent_differs\tconsent_section\t7\tlinks")
    assert table[2].endswith("\t1\t9\tconsent_differs\tconsent_section\t9\tproposal")
    assert table[3].endswith("\t3\t\tunlinked\t\t\t")
    assert vr.listed_text(planned).splitlines() == [
        "vote_id\tclip\tmeeting_date\tstate\treason", f"{s.votes[4]}\t{s.clip}\t2024-03-05\tunlinked\tno_passage"]
    # A whole sheet lists nothing and writes no listed file; the queue sheet writes it and the script says so.
    listed_path = s.run / "sheets" / "2024-development-listed.tsv"
    vr.build_sheet(s.run, 2024, "development", queue=None, whole=True, cache=s.run / "cache", slug=SLUG)
    assert not listed_path.exists()
    main = _main()
    code = main(["sheet", "--run", str(s.run), "--year", "2024", "--split", "development", "--queue", str(queue), "--city", SLUG])
    out = capsys.readouterr().out
    assert code == 0, out
    assert listed_path.read_text(encoding="utf-8").splitlines()[1].startswith(f"{s.votes[4]}\t{s.clip}\t")
    assert f"listed={listed_path} rows=1" in out and "skipped" not in out
    assert "# Blind sheet 2024 development: 3 rows of 1 meetings; " in out
    # put.py: a printed number is refused on a row that asks about an item; yes is written.
    put = importlib.import_module("put")
    g = ["--run", str(s.run), "--year", "2024", "--split", "development", "--log", str(s.run.parent / "scratch" / "log"),
         "--reader", "B", "--batch", "b1", "--rows", "1-3"]
    minutes_quote = "agreement with HCL Contracting Inc. in the amount"
    assert _run_aid(put, [*g, "1", "7", "consent_block", minutes_quote, "HCL Contracting Inc.", ""]) == 2
    assert "row 1 asks about item 7: yes or no" in capsys.readouterr().err
    assert _run_aid(put, [*g, "1", "yes", "consent_block", minutes_quote, "HCL Contracting Inc.", "consent"]) == 0
    assert _run_aid(put, [*g, "3", "none", "defer", "moved that said resolution be deferred", "none", ""]) == 0
    written = (s.run / "readings" / "2024" / "development" / "B-b1.tsv").read_text(encoding="utf-8").splitlines()
    assert written[1].startswith(f"1\t{rows[1].key}\t\t{s.clip}\t2024-03-05\t1\tyes\tconsent_block\t")


def test_a_development_sheet_holds_none_of_the_seven_words_a_program_would_leak(seeded):
    """M5, first part, the blind rule: the sheet built from queue lines that carry `state`, `method`,
    `evidence`, `existing`, `candidates`, `side` and `proposal` holds none of the seven words (whole words,
    any case); the table beside it does."""
    import re

    vr = _service()
    s = _Seeded(seeded)
    queue = _consent_queue(s, vr)
    sheet, table = vr.build_sheet(s.run, 2024, "development", queue=queue, whole=False, cache=s.run / "cache", slug=SLUG)
    text = sheet.read_text(encoding="utf-8")
    assert tuple(vr.HIDDEN_FROM_READER) == ("state", "method", "candidates", "evidence", "existing", "side", "proposal")
    leak = re.compile(r"\b(?:" + "|".join(vr.HIDDEN_FROM_READER) + r")\b", re.IGNORECASE)
    assert leak.search(text) is None, leak.search(text).group(0)
    assert text.count("### Row ") == 3 and "Asks: item 9" in text
    found = {match.group(0).lower() for match in leak.finditer(table.read_text(encoding="utf-8"))}
    assert {"state", "method", "side", "proposal"} <= found


def test_a_named_sheet_from_a_file_of_lines_finds_its_meetings_by_clip_across_years_and_the_aids_open_it_by_name(seeded, capsys):
    """M5, first part: `sheet --year consent-sample --lines FILE` builds `RUN/sheets/consent-sample-development.md`
    from lines of any year (the meetings found by clip), which the aids open with `--year consent-sample`;
    `--queue` with a four-digit year keeps to that year."""
    vr = _service()
    s = _Seeded(seeded)
    # A second development meeting, of 2023, with the same minutes under another clip, its votes and item 7.
    clip2 = next(c for c in map(str, range(int(s.clip) + 1, 9000)) if vr.split_of(c) == "development")
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url, minutes_url)
               VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', 'http://x/m') RETURNING id""",
            (s.city_id, clip2, date(2023, 3, 7)))
        meeting2 = cur.fetchone()["id"]
        cur.execute("INSERT INTO agenda_items (meeting_id, title, description) VALUES (%s, %s, %s)",
                    (meeting2, "Item 7. A Resolution authorizing the Mayor to execute an agreement", "HCL Contracting Inc."))
        votes2 = []
        for n, vote in enumerate(s.parsed, 1):
            cur.execute(
                """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                                      needs_review, raw_text)
                   VALUES (%s, %s, 'minutes_text', %s, %s, %s, 0, 'high', FALSE, %s) RETURNING id""",
                (meeting2, f"{clip2}-vote-{n}", vote.result, len(vote.ayes), len(vote.nays), vote.raw_text))
            votes2.append(cur.fetchone()["id"])
    (s.run / "cache" / "minutes" / f"minutes-{clip2}.txt").write_text(MINUTES, encoding="utf-8")
    (s.run / "cache" / "agendas" / f"{clip2}.txt").write_text(AGENDA, encoding="utf-8")
    lines = [
        {"vote_id": s.votes[1], "clip": s.clip, "meeting_date": "2024-03-05", "index": 1, "state": "consent_differs",
         "item_ids": [s.items["7"]], "printed_numbers": ["7"], "asks": "7", "side": "links"},
        {"vote_id": votes2[1], "clip": clip2, "meeting_date": "2023-03-07", "index": 1, "state": "consent_differs",
         "item_ids": [], "printed_numbers": ["7"], "asks": "7", "side": "proposal"},
    ]
    sample = s.run / "consent-sample-lines.jsonl"
    sample.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    main = _main()
    code = main(["sheet", "--run", str(s.run), "--year", "consent-sample", "--split", "development", "--lines", str(sample),
                 "--city", SLUG])
    out = capsys.readouterr().out
    assert code == 0, out
    sheet = s.run / "sheets" / "consent-sample-development.md"
    text = sheet.read_text(encoding="utf-8")
    assert text.startswith("# Blind sheet consent-sample development: 2 rows of 2 meetings; built ")
    common = importlib.import_module("common")
    meetings, rows, _items = common.parse_sheet(text)
    assert list(meetings.items()) == [(clip2, "2023-03-07"), (s.clip, "2024-03-05")]
    assert [(rows[n].clip, rows[n].asks) for n in (1, 2)] == [(clip2, "7"), (s.clip, "7")]
    table = (s.run / "sheets" / "consent-sample-development-rows.tsv").read_text(encoding="utf-8").splitlines()
    assert table[1].endswith("\tproposal") and table[2].endswith("\tlinks")
    assert (s.run / "sheets" / "consent-sample-development-listed.tsv").read_text(encoding="utf-8") == \
        "vote_id\tclip\tmeeting_date\tstate\treason\n"
    # With a four-digit year the queue keeps to that year: the 2023 line has `no meeting` in 2024.
    planned = vr.sheet_rows(SLUG, 2024, "development", queue=sample, whole=False, cache=s.run / "cache")
    assert [row["clip"] for row in planned["rows"]] == [s.clip] and planned["skipped"] == {"no meeting": 1}
    # A named sheet is built from a file of lines, never whole.
    assert main(["sheet", "--run", str(s.run), "--year", "consent-sample", "--split", "development", "--whole", "--city", SLUG]) == 2
    assert "four-digit year" in capsys.readouterr().err
    # The aids open the named sheet.
    view = importlib.import_module("view")
    g = ["--run", str(s.run), "--year", "consent-sample", "--split", "development", "--log", str(s.run.parent / "scratch" / "log")]
    assert _run_aid(view, [*g, "--rows-of", clip2]) == 0
    assert capsys.readouterr().out == "1\n"


def test_the_sheet_writes_the_stored_items_beside_the_agendas_and_the_subcommand_writes_them_from_the_tables_clips(seeded, capsys):
    """M5, tooling: for every meeting of a sheet, `RUN/cache/agendas-from-items/<clip>.txt` holds the meeting's
    stored items (the rows the items section uses; one block per printed number: `ITEM <N>`, the title, the
    description), so that an item with no words in the agenda's text (an addendum the video player listed, a
    meeting with no cached agenda) can be read and quoted; `agendas-from-items` writes them for an existing sheet
    from its table's clip column without touching the sheet or the table; put.py accepts a quotation found there
    when the note says `item not in agenda text`, and mins.py searches the file after the agenda's text."""
    vr = _service()
    s = _Seeded(seeded)
    stored = s.run / "cache" / "agendas-from-items" / f"{s.clip}.txt"
    sheet, table = vr.build_sheet(s.run, 2024, "development", queue=None, whole=True, cache=s.run / "cache", slug=SLUG)
    expected = (
        "ITEM 7\nItem 7. A Resolution authorizing the Mayor to execute an agreement\n"
        "A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc. in the amount of "
        "$2,300,000 for paving services on 9th Avenue North (Project No. 2024-014).\n\n"
        f"ITEM 9\nItem 9. A Resolution ordering the demolition of the structure at 1200 Pine Street.\n{LONG_NINE}\n\n"
        "ITEM 10\nItem 10. A Resolution ordering the demolition of the structure at 1208 Pine Street.\n"
        "Item 10. (second row of the pair)\nThe second stored row of item 10.\n")
    assert stored.read_text(encoding="utf-8") == expected
    assert "ROLL CALL" not in expected and "PLEDGE" not in expected and "unnumbered" not in expected
    # The subcommand writes the file again from the table's clip column and touches neither the sheet nor the table.
    stored.unlink()
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (sheet, table)}
    main = _main()
    code = main(["agendas-from-items", "--run", str(s.run), "--year", "2024", "--split", "development", "--city", SLUG])
    out, err = capsys.readouterr()
    assert code == 0, err
    assert out == f"agendas-from-items={stored.parent} files=1 clips=1\n"
    assert stored.read_text(encoding="utf-8") == expected
    assert {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (sheet, table)} == before
    # A clip of the table with no meeting on this database is named and gets no file.
    table.write_text(table.read_text(encoding="utf-8") + f"6\t9999/0/abcdef01\t\t9999\t2024-03-05\t0\t\t\t\t\t\n", encoding="utf-8")
    code = main(["agendas-from-items", "--run", str(s.run), "--year", "2024", "--split", "development", "--city", SLUG])
    out, err = capsys.readouterr()
    assert code == 0 and out == f"agendas-from-items={stored.parent} files=1 clips=2\nno meeting: 9999\n"
    assert not (stored.parent / "9999.txt").exists()
    # The script's sheet command writes it too.
    stored.unlink()
    code = main(["sheet", "--run", str(s.run), "--year", "2024", "--split", "development", "--whole", "--city", SLUG])
    out, err = capsys.readouterr()
    assert code == 0 and f"agendas-from-items={stored.parent} files=1\n" in out
    assert stored.read_text(encoding="utf-8") == expected
    # put.py: item 10's second row's words are in the stored items and not in the agenda's text.
    put = importlib.import_module("put")
    g = ["--run", str(s.run), "--year", "2024", "--split", "development", "--log", str(s.run.parent / "scratch" / "log"),
         "--reader", "A", "--batch", "b1", "--rows", "1-5"]
    assert _run_aid(put, [*g, "4", "10", "defer", "said resolution be deferred", "second stored row of item 10", "addendum"]) == 2
    assert "the note says `item not in agenda text`" in capsys.readouterr().err
    assert _run_aid(put, [*g, "4", "10", "defer", "said resolution be deferred", "second stored row of item 10",
                          "addendum; item not in agenda text"]) == 0
    assert "written: row 4" in capsys.readouterr().out
    # mins.py searches the stored items after the agenda's text.
    mins = importlib.import_module("mins")
    assert _run_aid(mins, [*g[:8], s.clip, "--agenda", "second stored row"]) == 0
    out = capsys.readouterr().out
    assert f"agendas/{s.clip}.txt: {len(AGENDA)} characters\n0 places\n" in out
    assert f"agendas-from-items/{s.clip}.txt (the stored items): {len(expected)} characters\n1 places\n" in out


def test_sheet_needs_a_queue_or_whole_and_a_known_city(seeded):
    vr = _service()
    s = _Seeded(seeded)
    with pytest.raises(ValueError, match="queue file or --whole"):
        vr.sheet_rows(SLUG, 2024, "development", queue=None, whole=False, cache=s.run / "cache")
    with pytest.raises(ValueError, match="no municipality"):
        vr.sheet_rows("no_such_city", 2024, "development", queue=None, whole=True, cache=s.run / "cache")
    from scripts.vote_rulings import main

    assert main(["sheet", "--run", str(s.run), "--year", "2024", "--split", "development", "--city", SLUG]) == 2
    assert main(["sheet", "--run", str(s.run), "--year", "2024", "--split", "development", "--whole", "--city", "nope"]) == 1


# --- the apply -------------------------------------------------------------------------------------


def _rulings_file(path: Path, keys: list[str], s: _Seeded) -> Path:
    wrong_md5 = keys[0].rsplit("/", 1)[0] + "/00000000"
    path.write_text("\n".join([
        "# rulings of the test",
        "",
        f'- vote {keys[1]} id {s.votes[1]} | item 7 | adoption | minutes "agreement with HCL Contracting Inc." | agenda "HCL Contracting Inc." | the paving contract',
        f'- vote {keys[4]} | none | procedural | procedural | minutes "moved to adjourn" | adjournment',
        f'- vote {keys[3]} | item 9 | defer | minutes "1200 Pine Street" | agenda "1200 Pine Street" | replaces link {s.items["10"]} the rule took the other address',
        f'- vote {keys[2]} | item 7 | amend | minutes "be amended by striking" | agenda "HCL Contracting Inc." | amendment of the paving resolution',
        f'- vote 453/0/abcdef01 | item 3 | adoption | minutes "q" | agenda "q" | a twin',
        f'- vote {wrong_md5} | item 7 | adoption | minutes "q" | agenda "q" | changed text',
        f'- vote {keys[0]} id {s.votes[0]} | none | procedural | unknown | minutes "minutes of the meeting" | the minutes',
        f'- vote {keys[0].replace("/0/", "/9/")} | item 7 | adoption | minutes "q" | agenda "q" | no such tally',
        f'- vote 9999/0/abcdef01 | item 7 | adoption | minutes "q" | agenda "q" | no such meeting',
    ]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def with_rulings(seeded):
    vr = _service()
    s = _Seeded(seeded)
    keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    # Vote 3 (the deferral) is linked by a rule to item 10, the wrong address; vote 2 (the amendment) to item 7;
    # vote 0 (the minutes' approval) to item 9, and the file rules it `none`.
    s.wrong_link = _link(s.votes[3], s.items["10"])
    s.right_link = _link(s.votes[2], s.items["7"])
    s.minutes_link = _link(s.votes[0], s.items["9"])
    s.rulings = _rulings_file(s.run / "2024.md", keys, s)
    s.keys = keys
    return s


EXPECTED_STATES = {
    1: "would link", 4: "would mark", 3: "would link (replacing link {item10})", 2: "left alone: has an active link",
}


def test_the_dry_run_resolves_every_line_and_writes_nothing(with_rulings, capsys):
    vr = _service()
    s = with_rulings
    before = _checksum()
    rulings = vr.read_rulings(s.rulings)
    result = vr.apply_rulings(SLUG, rulings, s.run / "cache", write=False, expect=None, save_path=None)
    states = {st["key"]: st["state"] for st in result["states"]}
    assert states[s.keys[1]] == "would link"
    assert states[s.keys[4]] == "would mark"
    assert states[s.keys[3]] == f"would link (replacing link {s.items['10']})"
    assert states[s.keys[2]] == "left alone: has an active link"
    assert states["453/0/abcdef01"] == "refused: twin clip"
    assert states[s.keys[0].rsplit("/", 1)[0] + "/00000000"].startswith("not found: the vote at index 0 of clip") and "md5" in states[s.keys[0].rsplit("/", 1)[0] + "/00000000"]
    assert states[s.keys[0]] == "left alone: has an active link"
    assert states[s.keys[0].replace("/0/", "/9/")] == f"not found: the minutes of clip {s.clip} have 5 tallies, no index 9"
    assert states["9999/0/abcdef01"] == "not found: no meeting with clip 9999"
    assert (result["outcome"], result["would_link"], result["would_mark"], result["would_replace"], result["would_hide"]) == (
        "dry run", 2, 1, 1, 0)
    assert result["linked"] == 0 and result["save_path"] is None and result["warnings"] == []
    assert _checksum() == before
    # The script prints the states in file order and the figures, and exits 0.
    code = _main()(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache")])
    out, err = capsys.readouterr()
    assert code == 0 and err == ""
    lines = out.splitlines()
    assert lines[0] == f"{s.keys[1]}: would link" and lines[1] == f"{s.keys[4]}: would mark"
    assert lines[-2] == "would link=2 would mark=1 would replace=1 would hide=0 confirmed=0" and lines[-1] == "nothing written; --yes writes"
    assert _checksum() == before


def test_a_wrong_expect_is_refused_with_nothing_written(with_rulings, capsys):
    vr = _service()
    s = with_rulings
    before = _checksum()
    save = s.run / "save.json"
    result = vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=2, save_path=save)
    assert result["outcome"] == "not as expected" and not save.exists()
    assert _checksum() == before
    code = _main()(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache"),
                    "--expect", "2", "--save", str(save), "--yes"])
    out, err = capsys.readouterr()
    assert code == 3 and "refused: the count is not the one expected; nothing written" in err
    assert "would link=2 would mark=1 would replace=1 would hide=0 confirmed=0 expected=2" in out
    assert not save.exists() and _checksum() == before
    with pytest.raises(ValueError):
        vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=None, save_path=save)


def test_the_apply_writes_two_links_one_mark_hides_one_link_saves_first_and_has_nothing_to_do_the_second_time(with_rulings, capsys):
    vr = _service()
    s = with_rulings
    save = s.run / "apply" / "2024.json"
    save.parent.mkdir()
    save.write_text("{}")
    with pytest.raises(FileExistsError):
        vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=3, save_path=save)
    save.unlink()
    code = _main()(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache"),
                    "--expect", "3", "--save", str(save), "--yes"])
    out, err = capsys.readouterr()
    assert code == 0, err
    lines = out.splitlines()
    assert lines[0] == f"{s.keys[1]}: linked" and lines[1] == f"{s.keys[4]}: marked"
    assert lines[2] == f"{s.keys[3]}: linked (replacing link {s.items['10']})"
    assert lines[3] == f"{s.keys[2]}: left alone: has an active link"
    assert lines[-1] == f"linked=2 marked=1 replaced=1 hidden=0 saved={save}"
    # The links, whole: manual, by ruling, explicit, not provisional, confidence 1, the minutes quotation as context.
    assert _links(s.votes[1]) == [{
        "agenda_item_id": s.items["7"], "is_active": True, "is_manual": True, "match_method": "ruling",
        "association_type": "explicit", "provisional": False, "match_confidence": 1.0,
        "excerpt_context": "agreement with HCL Contracting Inc.", "deactivated_reason": None}]
    three = _links(s.votes[3])
    assert [(l["agenda_item_id"], l["is_active"], l["deactivated_reason"]) for l in three] == [
        (s.items["10"], False, "ruling"), (s.items["9"], True, None)]
    assert three[1]["is_manual"] and three[1]["match_method"] == "ruling" and three[1]["excerpt_context"] == "1200 Pine Street"
    assert _mark(s.votes[4]) == "procedural" and _mark(s.votes[0]) is None and _links(s.votes[0])[0]["is_active"]
    assert _links(s.votes[2]) == [{
        "agenda_item_id": s.items["7"], "is_active": True, "is_manual": False, "match_method": "text_similarity",
        "association_type": "explicit", "provisional": False, "match_confidence": 0.75, "excerpt_context": None,
        "deactivated_reason": None}]
    # The save file holds what changed, as it stood.
    saved = json.loads(save.read_text())
    assert saved["slug"] == SLUG
    assert [(l["vote_id"], l["item_id"], l["key"]) for l in saved["linked"]] == [
        (s.votes[1], s.items["7"], s.keys[1]), (s.votes[3], s.items["9"], s.keys[3])]
    assert [v["id"] for v in saved["marked"]] == [s.votes[4]] and saved["marked"][0]["no_item_reason"] is None
    assert [(h["id"], h["is_active"], h["agenda_item_id"]) for h in saved["hidden"]] == [(s.wrong_link, True, s.items["10"])]
    # The second run: every written line is left alone, nothing to do, no file.
    before = _checksum()
    code = _main()(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache")])
    out, err = capsys.readouterr()
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == f"{s.keys[1]}: left alone: has an active link"
    assert lines[1] == f"{s.keys[4]}: left alone: marked procedural"
    assert lines[2] == f"{s.keys[3]}: left alone: has an active link"
    assert lines[-1] == "nothing to do" and _checksum() == before
    # An item line for the marked vote is left alone too: a vote is never both linked and marked.
    other = s.run / "other.md"
    other.write_text(f'- vote {s.keys[4]} | item 7 | adoption | minutes "q" | agenda "q" | n\n', encoding="utf-8")
    result = vr.apply_rulings(SLUG, vr.read_rulings(other), s.run / "cache", write=False, expect=None, save_path=None)
    assert [st["state"] for st in result["states"]] == ["left alone: marked procedural"]
    # The check counts the rulings' links and the hidden link, and finds no fault.
    check = vr.check_rulings(SLUG)
    assert (check["ruling_links"], check["ruling_votes"], check["ruling_hidden"], check["ruling_undone"]) == (2, 2, 1, 0)
    assert (check["votes"], check["linked"], check["no_item"], check["waiting"]) == (5, 4, 1, 0)
    assert check["ok"]
    code = _main()(["check", "--city", SLUG])
    out, err = capsys.readouterr()
    assert code == 0
    assert out.splitlines()[-2] == "linked by ruling=2 (2 links) hidden by ruling=1 undone rulings=0"
    assert out.splitlines()[-1] == "check: ok"


def test_a_ruling_reactivates_a_hidden_row_of_the_same_pair_as_the_manual_link(seeded):
    vr = _service()
    s = _Seeded(seeded)
    keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    hidden = _link(s.votes[1], s.items["7"], active=False)
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = 'heading' WHERE id = %s", (hidden,))
    path = s.run / "r.md"
    path.write_text(f'- vote {keys[1]} | item 7 | adoption | minutes "agreement with HCL" | agenda "HCL" | n\n')
    result = vr.apply_rulings(SLUG, vr.read_rulings(path), s.run / "cache", write=True, expect=1, save_path=s.run / "s.json")
    assert result["outcome"] == "written" and result["linked"] == 1
    assert _links(s.votes[1]) == [{
        "agenda_item_id": s.items["7"], "is_active": True, "is_manual": True, "match_method": "ruling",
        "association_type": "explicit", "provisional": False, "match_confidence": 1.0,
        "excerpt_context": "agreement with HCL", "deactivated_reason": None}]


def test_a_database_whose_check_does_not_admit_ruling_takes_a_dry_run_with_a_warning_and_refuses_a_write(with_rulings, monkeypatch, capsys):
    vr = _service()
    s = with_rulings
    from docket.services.heading_links import Refused

    monkeypatch.setattr(vr, "_constraint_admits", lambda cur, value: False)
    result = vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=False, expect=None, save_path=None)
    assert result["outcome"] == "dry run" and result["would_link"] == 2
    assert result["warnings"] == ["the CHECK on vote_agenda_items.deactivated_reason does not admit 'ruling' "
                                  "(migration 055_ruling_reasons is not applied): a writing run would be refused"]
    before = _checksum()
    with pytest.raises(Refused, match=r"migration 055_ruling_reasons is not applied\); nothing written"):
        vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=3, save_path=s.run / "s.json")
    assert _checksum() == before and not (s.run / "s.json").exists()
    code = _main()(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache"),
                    "--expect", "3", "--save", str(s.run / "s.json"), "--yes"])
    out, err = capsys.readouterr()
    assert code == 3 and "nothing written" in err


def test_an_id_that_is_not_the_keys_vote_and_a_replaces_note_on_a_vote_with_two_links_are_not_written(seeded):
    vr = _service()
    s = _Seeded(seeded)
    keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    _link(s.votes[3], s.items["10"])
    _link(s.votes[3], s.items["7"])
    path = s.run / "r.md"
    path.write_text(
        f'- vote {keys[1]} id 1 | item 7 | adoption | minutes "q" | agenda "q" | the id is another row\n'
        f'- vote {keys[3]} | item 9 | defer | minutes "q" | agenda "q" | replaces link {s.items["10"]} one of two links\n',
        encoding="utf-8")
    result = vr.apply_rulings(SLUG, vr.read_rulings(path), s.run / "cache", write=False, expect=None, save_path=None)
    states = [st["state"] for st in result["states"]]
    assert states[0] == f"not found: id 1 and the key name two rows (the key's vote is id {s.votes[1]})"
    assert states[1] == f"refused: the vote has an active link the line does not name ({s.items['7']})"
    assert result["outcome"] == "nothing to do"


@pytest.mark.parametrize("statement, broken", [
    ("_HIDE_SQL", " WHERE vai.id = ANY(%s) AND vai.is_active AND NOT vai.is_manual"),
    ("_LINK_SQL", " WHERE v.no_item_reason IS NULL"),
    ("_MARK_SQL", " WHERE v.id = r.vote_id"),
])
def test_a_statement_whose_row_count_is_not_the_one_resolved_is_refused_and_the_save_file_removed(
        with_rulings, monkeypatch, statement, broken):
    """Each statement's row count is checked; a mismatch rolls the transaction back and removes the save file."""
    vr = _service()
    s = with_rulings
    from docket.services.heading_links import Refused

    sql = getattr(vr, statement)
    assert broken in sql
    monkeypatch.setattr(vr, statement, sql.replace(broken, broken.replace("WHERE ", "WHERE FALSE AND ", 1)))
    before = _checksum()
    save = s.run / "save.json"
    with pytest.raises(Refused, match="rolled back"):
        vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=3, save_path=save)
    assert not save.exists() and _checksum() == before


@pytest.mark.parametrize("change, left", [
    ("is_active = FALSE", (False, False)),
    ("is_manual = TRUE", (True, True)),     # decision 0008: the statement itself hides no manual link
])
def test_a_link_another_writer_hid_or_made_manual_between_the_resolution_and_the_statements_is_refused_on_the_hide_count(
        with_rulings, monkeypatch, change, left):
    """The hide statement's own conditions and row count: when the link a `replaces link` note names was
    hidden, or made manual, by someone else after the lines were resolved, the statement hides nothing, and
    the apply is refused rather than writing the new link as if it had replaced the old."""
    vr = _service()
    s = with_rulings
    from docket.services.heading_links import Refused

    real = vr.resolve_rulings

    def resolve_then_someone_writes(cur, city_id, rulings, cache):
        resolved = real(cur, city_id, rulings, cache)
        with db_cursor() as other:     # another connection, committed before the locks are taken
            other.execute(f"UPDATE vote_agenda_items SET {change} WHERE id = %s", (s.wrong_link,))
        return resolved

    monkeypatch.setattr(vr, "resolve_rulings", resolve_then_someone_writes)
    save = s.run / "save.json"
    with pytest.raises(Refused, match="0 links would be hidden where 1 were resolved; rolled back"):
        vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=3, save_path=save)
    assert not save.exists()
    assert _links(s.votes[1]) == [] and _mark(s.votes[4]) is None
    assert [(l["agenda_item_id"], l["is_active"], l["is_manual"]) for l in _links(s.votes[3])] == [(s.items["10"], *left)]


@pytest.mark.parametrize("vote, state, why", [
    (2, "would link", "an active link"),
    (2, "would mark", "an active link"),
    (0, "would link", "a mark"),
    (0, "would mark", "a mark"),
])
def test_the_statements_repeat_their_conditions_and_write_nothing_a_lying_resolution_asks_for(seeded, monkeypatch, vote, state, why):
    """The link and mark statements carry `no active link` and `no mark` themselves: a resolution that says
    otherwise (here, patched to lie) writes no row and is refused on the row count."""
    vr = _service()
    s = _Seeded(seeded)
    from docket.services.heading_links import Refused

    _link(s.votes[2], s.items["7"])
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET no_item_reason = 'procedural' WHERE id = %s", (s.votes[0],))
    keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    path = s.run / "r.md"
    path.write_text(f'- vote {keys[vote]} | item 9 | adoption | minutes "q" | agenda "q" | n\n', encoding="utf-8")
    rulings = vr.read_rulings(path)

    def lying(cur, city_id, given, cache):
        return [{"ruling": rulings[0], "state": state, "vote_id": s.votes[vote], "item_id": s.items["9"], "hide_link_ids": []}]

    monkeypatch.setattr(vr, "resolve_rulings", lying)
    before = _checksum()
    with pytest.raises(Refused, match="rolled back"):
        vr.apply_rulings(SLUG, rulings, s.run / "cache", write=True, expect=1, save_path=s.run / "s.json")
    assert _checksum() == before and not (s.run / "s.json").exists()


# --- the page --------------------------------------------------------------------------------------


def test_the_page_writes_status_and_the_years_rulings_keeping_the_stages_and_prints_no_row(with_rulings, monkeypatch, capsys):
    vr = _service()
    s = with_rulings
    monkeypatch.setattr(vr, "RULINGS_DIR", s.run / "filed")     # not the repository's, which holds the years' files
    vr.build_sheet(s.run, 2024, "development", queue=None, whole=True, cache=s.run / "cache", slug=SLUG)
    header = "n\tkey\tid\tclip\tmeeting_date\tindex\tanswer\trole\tminutes_quote\tagenda_quote\tnote"
    readings = s.run / "readings" / "2024" / "development"
    readings.mkdir(parents=True)

    def reading(name, rows):
        (readings / name).write_text("\n".join([header, *(
            f"{n}\t{s.keys[n - 1]}\t\t{s.clip}\t2024-03-05\t{n - 1}\t{answer}\t{role}\t{mq}\t{aq}\t{note}"
            for n, answer, role, mq, aq, note in rows)]) + "\n", encoding="utf-8")

    reading("A-b1.tsv", [(2, "7", "adoption", "agreement with HCL", "HCL Contracting", ""),
                         (4, "9", "defer", "1200 Pine", "1200 Pine Street", "unsure: like items")])
    reading("B-b1.tsv", [(2, "7", "adoption", "agreement with HCL Contracting", "HCL", ""),
                         (4, "10", "defer", "1200 Pine", "1208 Pine Street", "")])
    reading("C-b1.tsv", [(4, "9", "defer", "1200 Pine Street", "1200 Pine Street", "the address is 1200")])
    # The keyed table says the rules proposed 7 for row 2 by `text` (the rules linked the same item) and 10 for row 4.
    table = s.run / "sheets" / "2024-development-rows.tsv"
    lines = table.read_text().splitlines()
    lines[2] = lines[2].replace("\t\t\t\t", "\t\tsuggestion\ttext\t7")
    lines[4] = lines[4].replace("\t\t\t\t", "\t\tsuggestion\ttext\t10")
    table.write_text("\n".join(lines) + "\n")
    merged = vr.merge_readings([readings / "A-b1.tsv"], [readings / "B-b1.tsv"], [readings / "C-b1.tsv"],
                               readings / "merged.tsv", table=table)
    assert merged["rows"] == 2 and merged["differed"] == 1
    # A held year's merged table, written as merge writes one, for a clip no row of this database names.
    held_clip = next(c for c in map(str, range(1600, 9000)) if vr.split_of(c) == "held")
    held = s.run / "readings" / "2024" / "held"
    held.mkdir()
    (held / "merged.tsv").write_text("\t".join(vr.MERGED_COLUMNS) + "\n" + "\t".join([
        "1", f"{held_clip}/0/0123abcd", "", held_clip, "2024-03-12", "0", "none", "procedural", "moved to adjourn", "none",
        "adjournment", "no", "no", "none", "none", "", "procedural", "procedural", ""]) + "\n", encoding="utf-8")
    # A named batch, the consent sample, under RUN/readings/consent-sample/ (M5, tooling), and a set-aside
    # directory (readings set aside by the directing session), which the page never reads.
    sample = s.run / "readings" / "consent-sample" / "development"
    sample.mkdir(parents=True)
    (sample / "merged.tsv").write_text("\t".join(vr.MERGED_COLUMNS) + "\n" + "\t".join([
        "1", s.keys[1], "", s.clip, "2024-03-05", "1", "yes", "consent_block", "agreement with HCL", "HCL Contracting",
        "consent", "no", "no", "yes", "yes", "", "consent_block", "consent_block", ""]) + "\n", encoding="utf-8")
    # The consent sample's keyed table says its row 1 asked about item 7 from the links' side (M5, tooling: the
    # per-item line form); the page names the item in the ruling and carries `asks`.
    (s.run / "sheets" / "consent-sample-development-rows.tsv").write_text(
        "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\tside\n"
        f"1\t{s.keys[1]}\t{s.votes[1]}\t{s.clip}\t2024-03-05\t1\t7\tconsent_differs\tconsent_section\t7\tlinks\n", encoding="utf-8")
    aside = s.run / "readings" / "set-aside" / "development"
    aside.mkdir(parents=True)
    (aside / "merged.tsv").write_text((sample / "merged.tsv").read_text(encoding="utf-8"), encoding="utf-8")
    out = s.run / "page"
    out.mkdir()
    (out / "status.json").write_text(json.dumps({
        "page_version": "v0.2", "export": {"date": None, "note": "no export"},
        "stages": [{"name": "Step 5", "state": "running", "note": "M3"}], "rulings_files": []}))
    code = _main()(["page", "--run", str(s.run), "--city", SLUG, "--out", str(out)])
    printed, err = capsys.readouterr()
    assert code == 0, err
    assert printed == f"status={out / 'status.json'}\n2024: rows=3 held=1\nconsent-sample: rows=1 held=0\n"
    for word in ("HCL", "Pine", s.keys[1], "adoption", "adjourn", held_clip):
        assert word not in printed
    assert not (out / "rulings-set-aside.json").exists()
    sample_records = json.loads((out / "rulings-consent-sample.json").read_text())
    assert [(r["vote_key"], r["ruling"], r["held"], r["by_rule"]) for r in sample_records] == [(s.keys[1], "item 7: yes", False, "")]
    assert sample_records[0]["asks"] == "7" and sample_records[0]["reader_a"] == "yes"
    status = json.loads((out / "status.json").read_text())
    assert status["stages"] == [{"name": "Step 5", "state": "running", "note": "M3"}]
    assert status["export"] == {"date": None, "note": "no export"} and status["page_version"] == "v0.2"
    counts = status["counts"]
    assert {k: counts[k] for k in ("votes", "linked", "no_item", "source_missing", "waiting", "linked_by_rule",
                                   "linked_by_ruling", "no_item_by_ruling")} == {
        "votes": 5, "linked": 3, "no_item": 0, "source_missing": 0, "waiting": 2, "linked_by_rule": 3,
        "linked_by_ruling": 0, "no_item_by_ruling": 0}
    assert counts["as_of"].endswith(")") and "T" in counts["as_of"]
    assert status["rulings_files"] == [
        {"year": 2024, "state": "merged: development, held", "file": "data/rulings-2024.json"},
        {"year": "consent-sample", "state": "merged: development", "file": "data/rulings-consent-sample.json"}]
    records = json.loads((out / "rulings-2024.json").read_text())
    assert [r["vote_key"] for r in records] == [s.keys[1], s.keys[3], f"{held_clip}/0/0123abcd"]
    assert records[2]["held"] is True and records[2]["minutes_url"] is None and records[2]["ruling"] == "none"
    assert all(r["held"] is False for r in records[:2])
    assert records[0] == {
        "vote_key": s.keys[1], "meeting_date": "2024-03-05", "minutes_url": f"https://example.test/minutes/{s.clip}",
        "minutes_quote": "agreement with HCL", "agenda_quote": "HCL Contracting", "ruling": "7", "role": "adoption",
        "differs": False, "unsure": False, "reader_a": "7", "reader_b": "7", "reader_c": "", "note": "", "held": False,
        "by_rule": "text", "asks": ""}
    assert all(r["asks"] == "" for r in records)     # a which-item row and a held `none` row asked about no one item
    assert records[1]["ruling"] == "9" and records[1]["differs"] is True and records[1]["unsure"] is True
    assert records[1]["reader_a"] == "9" and records[1]["reader_b"] == "10" and records[1]["reader_c"] == "9"
    assert records[1]["by_rule"] == "" and records[1]["note"] == "readers differed: A 9, B 10; the address is 1200"
    # The rulings file from the same table, then the page says so.
    vr.write_rulings_file(readings / "merged.tsv", s.run / "docs-2024.md", held=False)
    assert (s.run / "docs-2024.md").read_text().count("\n- vote ") == 2


# --- the per-item line form (M5, tooling: the second entry) ----------------------------------------


def _consent_rulings_file(path: Path, keys: list[str], s: _Seeded) -> Path:
    """Consent-item lines of the test. Vote 1 carries an active consent link to item 7 (not manual) and a
    manual link to item 10; vote 2 has no link; vote 3 has an active link to item 9; vote 4 is marked."""
    path.write_text("\n".join([
        "# the consent-item lines of the test",
        "",
        f'- vote {keys[1]} id {s.votes[1]} | consent item 7 | no | consent_block | minutes "agreement with HCL Contracting Inc." | agenda "HCL Contracting Inc." | voted on by itself (side: links)',
        f'- vote {keys[1]} | consent item 9 | yes | consent_block | minutes "1200 Pine Street" | agenda "1200 Pine Street" | in the consent stretch (side: proposal)',
        f'- vote {keys[1]} | consent item 10 | no | consent_block | minutes "1208 Pine Street" | agenda "1208 Pine Street" | nowhere (side: links)',
        f'- vote {keys[1]} | item 7 | adoption | minutes "agreement with HCL" | agenda "HCL Contracting Inc." | the which-item line beside them',
        f'- vote {keys[2]} | consent item 7 | no | consent_block | minutes "be amended by striking" | agenda "HCL Contracting Inc." | nowhere in the stretch',
        f'- vote {keys[3]} | consent item 9 | yes | consent_block | minutes "1200 Pine Street" | agenda "1200 Pine Street" | in the stretch',
        f'- vote {keys[3]} | consent item 99 | yes | consent_block | minutes "q" | agenda "q" | no such item',
        f'- vote {keys[4]} | consent item 7 | yes | consent_block | minutes "q" | agenda "q" | a marked vote',
        '- vote 453/0/abcdef01 | consent item 3 | yes | consent_block | minutes "q" | agenda "q" | a twin',
    ]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def with_consent_rulings(seeded):
    vr = _service()
    s = _Seeded(seeded)
    s.keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    s.consent_link = _link(s.votes[1], s.items["7"], method="consent_section")
    s.manual_link = _link(s.votes[1], s.items["10"], manual=True)
    s.three_link = _link(s.votes[3], s.items["9"])
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET no_item_reason = 'procedural' WHERE id = %s", (s.votes[4],))
    s.rulings = _consent_rulings_file(s.run / "2024.md", s.keys, s)
    return s


def _consent_states(result) -> dict:
    return {(st["key"], st["item"] if st["kind"] == "consent_item" else None): st["state"] for st in result["states"]}


def test_a_consent_item_line_is_confirmed_linked_hidden_or_left_alone_and_the_apply_writes_the_link_and_the_hide(with_consent_rulings, capsys):
    """M5, tooling, the per-item line form: the four outcomes of an approved consent-item line, the manual
    case (decision 0008), the dry run's per-line outcomes, `--expect` counting the links written and
    hidden, the save file, and `nothing to do` the second time."""
    vr = _service()
    s = with_consent_rulings
    before = _checksum()
    rulings = vr.read_rulings(s.rulings)
    result = vr.apply_rulings(SLUG, rulings, s.run / "cache", write=False, expect=None, save_path=None)
    states = _consent_states(result)
    assert states[(s.keys[1], "7")] == "would hide"
    assert states[(s.keys[1], "9")] == "would link"
    assert states[(s.keys[1], "10")] == "left alone: manual link"
    assert states[(s.keys[1], None)] == "left alone: has an active link"
    assert states[(s.keys[2], "7")] == "confirmed"
    assert states[(s.keys[3], "9")] == "confirmed"
    assert states[(s.keys[3], "99")] == f"not found: no item 99 among the items of clip {s.clip}"
    assert states[(s.keys[4], "7")] == "left alone: marked procedural"
    assert states[("453/0/abcdef01", "3")] == "refused: twin clip"
    assert (result["outcome"], result["would_link"], result["would_mark"], result["would_hide"], result["confirmed"]) == (
        "dry run", 1, 0, 1, 2)
    assert _checksum() == before
    # The script prints each line's outcome with the item asked about, and the figures with the confirmed count.
    main = _main()
    code = main(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache")])
    out, err = capsys.readouterr()
    assert code == 0 and err == ""
    lines = out.splitlines()
    assert lines[0] == f"{s.keys[1]} consent item 7: would hide" and lines[1] == f"{s.keys[1]} consent item 9: would link"
    assert lines[2] == f"{s.keys[1]} consent item 10: left alone: manual link"
    assert lines[3] == f"{s.keys[1]}: left alone: has an active link" and lines[4] == f"{s.keys[2]} consent item 7: confirmed"
    assert lines[-2] == "would link=1 would mark=0 would replace=0 would hide=1 confirmed=2" and lines[-1] == "nothing written; --yes writes"
    # --expect counts the link and the hide: 1 is refused, 2 writes.
    save = s.run / "consent.json"
    code = main(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache"),
                 "--expect", "1", "--save", str(save), "--yes"])
    _, err = capsys.readouterr()
    assert code == 3 and "refused: the count is not the one expected" in err and not save.exists() and _checksum() == before
    code = main(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache"),
                 "--expect", "2", "--save", str(save), "--yes"])
    out, err = capsys.readouterr()
    assert code == 0, err
    lines = out.splitlines()
    assert lines[0] == f"{s.keys[1]} consent item 7: hidden" and lines[1] == f"{s.keys[1]} consent item 9: linked"
    assert lines[-1] == f"linked=1 marked=0 replaced=0 hidden=1 saved={save}"
    one = _links(s.votes[1])
    assert [(l["agenda_item_id"], l["is_active"], l["is_manual"], l["deactivated_reason"]) for l in one] == [
        (s.items["7"], False, False, "ruling"), (s.items["10"], True, True, None), (s.items["9"], True, True, None)]
    assert one[2] == {
        "agenda_item_id": s.items["9"], "is_active": True, "is_manual": True, "match_method": "ruling",
        "association_type": "consent_named", "provisional": False, "match_confidence": 1.0,
        "excerpt_context": "1200 Pine Street", "deactivated_reason": None}
    assert one[0]["match_method"] == "consent_section" and one[1]["match_method"] == "text_similarity"
    assert _links(s.votes[2]) == [] and _links(s.votes[3])[0]["is_manual"] is False and _mark(s.votes[4]) == "procedural"
    saved = json.loads(save.read_text())
    assert [(l["vote_id"], l["item_id"], l["key"], l["line"]) for l in saved["linked"]] == [(s.votes[1], s.items["9"], s.keys[1], 4)]
    assert saved["marked"] == []
    assert [(h["id"], h["is_active"], h["agenda_item_id"], h["is_manual"]) for h in saved["hidden"]] == [
        (s.consent_link, True, s.items["7"], False)]
    # The second run: the `no` whose link is hidden and the `yes` whose link exists are confirmed; nothing to do.
    before = _checksum()
    code = main(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache")])
    out, err = capsys.readouterr()
    lines = out.splitlines()
    assert code == 0 and lines[0] == f"{s.keys[1]} consent item 7: confirmed" and lines[1] == f"{s.keys[1]} consent item 9: confirmed"
    assert lines[2] == f"{s.keys[1]} consent item 10: left alone: manual link" and lines[-1] == "nothing to do"
    assert _checksum() == before
    check = vr.check_rulings(SLUG)
    assert (check["ruling_links"], check["ruling_votes"], check["ruling_hidden"], check["ruling_undone"]) == (1, 1, 1, 0)
    assert check["ok"]


def test_a_consent_no_hides_every_active_link_of_the_printed_numbers_group_and_a_yes_reactivates_a_hidden_pair(seeded):
    vr = _service()
    s = _Seeded(seeded)
    keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    first, second = _link(s.votes[1], s.items["10"]), _link(s.votes[1], s.items["10b"])    # the two rows of item 10
    _link(s.votes[2], s.items["7"], active=False)     # a hidden row of the pair a `yes` names
    path = s.run / "r.md"
    path.write_text(f'- vote {keys[1]} | consent item 10 | no | consent_block | minutes "q" | agenda "q" | n\n'
                    f'- vote {keys[2]} | consent item 7 | yes | consent_block | minutes "amended" | agenda "q" | n\n', encoding="utf-8")
    result = vr.apply_rulings(SLUG, vr.read_rulings(path), s.run / "cache", write=False, expect=None, save_path=None)
    assert [st["state"] for st in result["states"]] == ["would hide", "would link"] and result["would_hide"] == 2
    result = vr.apply_rulings(SLUG, vr.read_rulings(path), s.run / "cache", write=True, expect=3, save_path=s.run / "s.json")
    assert (result["outcome"], result["hidden"], result["linked"]) == ("written", 2, 1)
    assert [(l["agenda_item_id"], l["is_active"], l["deactivated_reason"]) for l in _links(s.votes[1])] == [
        (s.items["10"], False, "ruling"), (s.items["10b"], False, "ruling")]
    assert _links(s.votes[2]) == [{
        "agenda_item_id": s.items["7"], "is_active": True, "is_manual": True, "match_method": "ruling",
        "association_type": "consent_named", "provisional": False, "match_confidence": 1.0,
        "excerpt_context": "amended", "deactivated_reason": None}]
    assert [h["id"] for h in json.loads((s.run / "s.json").read_text())["hidden"]] == [first, second]


@pytest.mark.parametrize("statement, broken", [
    ("_HIDE_SQL", " WHERE vai.id = ANY(%s) AND vai.is_active AND NOT vai.is_manual"),
    ("_CONSENT_LINK_SQL", " WHERE v.no_item_reason IS NULL"),
])
def test_a_consent_statement_whose_row_count_is_not_the_one_resolved_is_refused_and_the_save_file_removed(
        with_consent_rulings, monkeypatch, statement, broken):
    vr = _service()
    s = with_consent_rulings
    from docket.services.heading_links import Refused

    sql = getattr(vr, statement)
    assert broken in sql
    monkeypatch.setattr(vr, statement, sql.replace(broken, broken.replace("WHERE ", "WHERE FALSE AND ", 1)))
    before = _checksum()
    save = s.run / "save.json"
    with pytest.raises(Refused, match="rolled back"):
        vr.apply_rulings(SLUG, vr.read_rulings(s.rulings), s.run / "cache", write=True, expect=2, save_path=save)
    assert not save.exists() and _checksum() == before


@pytest.mark.parametrize("vote, item, state, hide", [
    (3, "9", "would link", None),       # vote 3 has that link active already
    (1, "10", "would hide", "manual"),  # the link is manual
])
def test_the_consent_statements_repeat_their_conditions_and_write_nothing_a_lying_resolution_asks_for(
        with_consent_rulings, monkeypatch, vote, item, state, hide):
    """The consent link statement writes only where the vote has no active link to the item; the consent hide
    statement hides only a link that is active and not manual (decision 0008)."""
    vr = _service()
    s = with_consent_rulings
    from docket.services.heading_links import Refused

    path = s.run / "lie.md"
    path.write_text(f'- vote {s.keys[vote]} | consent item {item} | {"yes" if hide is None else "no"} | consent_block | '
                    f'minutes "q" | agenda "q" | n\n', encoding="utf-8")
    rulings = vr.read_rulings(path)

    def lying(cur, city_id, given, cache):
        return [{"ruling": rulings[0], "state": state, "vote_id": s.votes[vote], "item_id": s.items[item],
                 "hide_link_ids": [s.manual_link] if hide else []}]

    monkeypatch.setattr(vr, "resolve_rulings", lying)
    before = _checksum()
    with pytest.raises(Refused, match="rolled back"):
        vr.apply_rulings(SLUG, rulings, s.run / "cache", write=True, expect=1, save_path=s.run / "s.json")
    assert _checksum() == before and not (s.run / "s.json").exists()


# --- the links a ruling replaces (M5, tooling: the fourth entry) -----------------------------------


def _merged_table(s: _Seeded, rows: list[tuple]) -> Path:
    """A merged table of the run's layout and the keyed table beside it. A row is (vote index or key,
    answer, role, note, unsure, the item a yes/no row asked about)."""
    vr = _service()
    merged = s.run / "readings" / "2024" / "development" / "merged.tsv"
    table = s.run / "sheets" / "2024-development-rows.tsv"
    lines, keyed = ["\t".join(vr.MERGED_COLUMNS)], ["\t".join(vr.TABLE_COLUMNS)]
    for n, (vote, answer, role, note, unsure, asks) in enumerate(rows, 1):
        key = _keys(vr_seeded(s))[vote] if isinstance(vote, int) else vote
        clip, index, _ = key.split("/")
        cells = {"n": n, "key": key, "clip": clip, "meeting_date": "2024-03-05", "index": index, "answer": answer, "role": role,
                 "minutes_quote": "m", "agenda_quote": "none" if answer == "none" else "a", "note": note, "differs": "no",
                 "unsure": unsure, "a": answer, "b": answer, "a_role": role, "b_role": role}
        lines.append("\t".join(str(cells.get(name, "")) for name in vr.MERGED_COLUMNS))
        keyed.append("\t".join(str({**cells, "asks": asks, "side": ""}.get(name, "")) for name in vr.TABLE_COLUMNS))
    for path, text in ((merged, lines), (table, keyed)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(text) + "\n", encoding="utf-8")
    return merged


def vr_seeded(s: _Seeded) -> _Seeded:
    """`_keys` reads the key's function off the object it is given."""
    s.vote_key = _service().vote_key
    return s


def _vote_lines(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("- vote ")]


def _foot(path: Path) -> list[str]:
    """The lines after the last ruling."""
    lines = path.read_text(encoding="utf-8").splitlines()
    last = max(i for i, line in enumerate(lines) if line.startswith("- vote "))
    return lines[last + 1:]


def test_file_names_every_link_of_a_vote_whose_links_the_ruling_all_contradicts_and_reads_only(seeded, monkeypatch, capsys):
    """An `item` ruling contradicts a link to an item outside the printed number's group and a `none` ruling
    contradicts every link; only such a vote's line names links, all of them, before the reader's note."""
    vr = _service()
    s = _Seeded(seeded)
    _link(s.votes[0], s.items["9"])
    _link(s.votes[0], s.items["7"])
    _link(s.votes[2], s.items["10b"])      # the second stored row of item 10, which the ruling names
    _link(s.votes[3], s.items["10"])
    _link(s.votes[3], s.items["7"], active=False)       # a hidden link is no link of the vote's
    _link(s.votes[4], s.items["7"])
    merged = _merged_table(s, [
        (0, "none", "procedural", "the minutes", "no", ""),
        (1, "7", "adoption", "no link yet", "no", ""),
        (2, "10", "amend", "linked as ruled", "no", ""),
        (3, "9", "defer", "the other address", "no", ""),
        (4, "no", "consent_block", "asked about one item", "no", "7"),
    ])
    before = _checksum()
    real, read_only = vr.resolve_rulings, []

    def resolve_and_ask(cur, *given):
        cur.execute("SHOW transaction_read_only")
        read_only.append(cur.fetchone()["transaction_read_only"])
        return real(cur, *given)

    monkeypatch.setattr(vr, "resolve_rulings", resolve_and_ask)
    out = s.run / "2024.md"
    result = vr.write_rulings_file(merged, out, held=False, slug=SLUG)
    assert read_only == ["on"]
    monkeypatch.setattr(vr, "resolve_rulings", real)
    lines = _vote_lines(out)
    assert [line.split(" | ")[-1] for line in lines] == [
        f"replaces link {s.items['9']}, {s.items['7']}; the minutes", "no link yet", "linked as ruled",
        f"replaces link {s.items['10']}; the other address", "asked about one item"]
    assert (result["replacing"], result["replaced"]) == (2, 3)
    assert result["not_named"] == {"by_hand": [], "unsure": [], "consent_vote": [], "some_agree": [], "not_placed": []}
    assert _checksum() == before
    # The apply reads the same ids back, and would hide exactly those.
    rulings = vr.read_rulings(out)
    assert [r["replaces"] for r in rulings] == [[s.items["9"], s.items["7"]], [], [], [s.items["10"]], []]
    dry = vr.apply_rulings(SLUG, rulings, s.run / "cache", write=False, expect=None, save_path=None)
    assert [st["state"] for st in dry["states"]] == [
        f"would mark (replacing link {s.items['9']}, {s.items['7']})", "would link", "left alone: has an active link",
        f"would link (replacing link {s.items['10']})", "would hide"]
    assert (dry["would_link"], dry["would_mark"], dry["would_replace"], dry["would_hide"]) == (2, 1, 3, 1)
    # The head says where the links were read and what an apply does with them; the foot has nothing to list.
    text = out.read_text(encoding="utf-8")
    with db_cursor() as cur:
        cur.execute("SELECT current_database() AS name")
        database = cur.fetchone()["name"]
    assert f"were read from the database `{database}` on 20" in text and "2 lines name 3 links" in text
    assert "`replaces link <item id>[, <item id>...]`" in text
    assert [line for line in _foot(out) if line.startswith("- ")] == [
        "- " + words + ": 0" for words in vr.NOT_NAMED.values()]
    # The script: the option, the cache found by the run's layout or given, and the figures.
    code = _main()(["file", "--merged", str(merged), "--out", str(s.run / "b.md"), "--city", SLUG, "--name-replaced-links"])
    printed, err = capsys.readouterr()
    assert code == 0 and err == "" and _vote_lines(s.run / "b.md") == lines
    assert printed.splitlines()[1] == ("replaced links=3 of 2 votes; listed, not named: by hand=0 unsure=0 consent vote=0 "
                                       "some agree=0 not placed=0")
    (s.run / "cache").rename(s.run / "elsewhere")
    code = _main()(["file", "--merged", str(merged), "--out", str(s.run / "c.md"), "--city", SLUG, "--name-replaced-links",
                    "--cache", str(s.run / "elsewhere")])
    assert code == 0 and _vote_lines(s.run / "c.md") == lines
    capsys.readouterr()
    code = _main()(["file", "--merged", str(merged), "--out", str(s.run / "d.md"), "--city", "no_such_city",
                    "--name-replaced-links", "--cache", str(s.run / "elsewhere")])
    assert code == 1 and "municipality" in capsys.readouterr().err and not (s.run / "d.md").exists()


def test_file_lists_and_does_not_name_a_manual_link_an_unsure_ruling_a_consent_vote_and_a_vote_one_of_whose_links_agrees(
        seeded, capsys):
    vr = _service()
    s = _Seeded(seeded)
    _link(s.votes[0], s.items["9"])
    _link(s.votes[0], s.items["7"], manual=True)        # one of its two links is made by hand, and a reader was unsure too
    _link(s.votes[1], s.items["9"])
    _link(s.votes[2], s.items["9"])
    _link(s.votes[3], s.items["10b"])
    _link(s.votes[3], s.items["9"])
    _link(s.votes[4], s.items["7"])
    merged = _merged_table(s, [
        (0, "none", "procedural", "unsure", "yes", ""),
        (1, "7", "adoption", "the third reader was sure", "yes", ""),     # `unsure` stands in the column alone
        (2, "7", "consent_block", "consent vote; item 7", "no", ""),
        (3, "10", "adoption", "two items taken up together", "no", ""),
        (4, "99", "adoption", "no such item here", "no", ""),
        ("9999/0/abcdef01", "7", "adoption", "no such meeting", "no", ""),
        ("453/0/abcdef01", "none", "adoption", "a twin of D263, which the apply refuses", "no", ""),
    ])
    out = s.run / "2024.md"
    result = vr.write_rulings_file(merged, out, held=False, slug=SLUG)
    keys = _keys(vr_seeded(s))
    assert (result["replacing"], result["replaced"]) == (0, 0)
    assert result["not_named"] == {"by_hand": [keys[0]], "unsure": [keys[1]], "consent_vote": [keys[2]], "some_agree": [keys[3]],
                                   "not_placed": [keys[4], "9999/0/abcdef01", "453/0/abcdef01"]}
    assert not any("replaces link" in line for line in _vote_lines(out)) and len(_vote_lines(out)) == 7
    words = vr.NOT_NAMED
    assert [line for line in _foot(out) if line.startswith("- ")] == [
        f"- {words['by_hand']}: 1: `{keys[0]}`", f"- {words['unsure']}: 1: `{keys[1]}`", f"- {words['consent_vote']}: 1: `{keys[2]}`",
        f"- {words['some_agree']}: 1: `{keys[3]}`", f"- {words['not_placed']}: 3: `{keys[4]}`, `9999/0/abcdef01`, `453/0/abcdef01`"]
    assert len(vr.read_rulings(out)) == 7
    # An apply of the file as written leaves each of the four as it is.
    dry = vr.apply_rulings(SLUG, vr.read_rulings(out), s.run / "cache", write=False, expect=None, save_path=None)
    assert [st["state"] for st in dry["states"]][:4] == ["left alone: has an active link"] * 4 and dry["outcome"] == "nothing to do"
    code = _main()(["file", "--merged", str(merged), "--out", str(s.run / "b.md"), "--city", SLUG, "--name-replaced-links"])
    assert code == 0 and capsys.readouterr().out.splitlines()[1] == (
        "replaced links=0 of 0 votes; listed, not named: by hand=1 unsure=1 consent vote=1 some agree=1 not placed=3")


def _replacing_file(s: _Seeded, *lines: tuple[int, str, str, str]) -> Path:
    path = s.run / "replacing.md"
    keys = _keys(vr_seeded(s))
    path.write_text("".join(f'- vote {keys[vote]} | {form} | {role} | minutes "q" | {"" if form.startswith("none") else "agenda " + chr(34) + "q" + chr(34) + " | "}'
                            f'{note}\n' for vote, form, role, note in lines), encoding="utf-8")
    return path


# The undo of an apply, from its save file, as the operator runs it (`docs/runbooks/birmingham-vote-rulings.md`, "Undo").
UNDO_FILE = REPO / "docs" / "runbooks" / "birmingham-vote-rulings-undo.sql"
# What each of the file's three jq filters reads from the save file; the keys are the filters, so a filter changed there fails here.
UNDO_ROWS = {
    "[.linked[] | {vote_id, agenda_item_id: .item_id}]":
        lambda saved: [{"vote_id": r["vote_id"], "agenda_item_id": r["item_id"]} for r in saved["linked"]],
    "[.marked[] | {id}]": lambda saved: [{"id": r["id"]} for r in saved["marked"]],
    ".hidden + (.written_over // [])": lambda saved: saved["hidden"] + (saved.get("written_over") or []),
}


def undo_statements() -> list[tuple[str, str]]:
    """The undo file's three statements in order, each with the jq filter of the variable it reads and that
    variable's place ready for a driver parameter."""
    lines = [line for line in UNDO_FILE.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("--")]
    assert lines[0] == "\\set ON_ERROR_STOP on" and lines[4] == "BEGIN;" and lines[-1] == "COMMIT;" and len(lines) == 9
    filters = {}
    for line in lines[1:4]:
        match = re.fullmatch(r"\\set (\w+) `jq -c '([^']+)' :'save'`", line)
        assert match is not None, line
        filters[match.group(1)] = match.group(2)
    statements = []
    for line, (name, jq) in zip(lines[5:8], filters.items()):
        assert line.startswith("UPDATE ") and line.count(";") == 1 and line.count(f":'{name}'::json") == 1, line
        statements.append((line.replace(f":'{name}'::json", "%s::json"), jq))
    return statements


def undo(save: Path) -> list[int]:
    """Run the undo file's statements on a save file in one transaction, as `psql -f` runs them; the three row counts."""
    saved, counts = json.loads(save.read_text()), []
    with db_cursor() as cur:
        for statement, jq in undo_statements():
            cur.execute(statement, (json.dumps(UNDO_ROWS[jq](saved)),))
            counts.append(cur.rowcount)
    return counts


def test_the_apply_hides_every_link_a_line_names_before_it_writes_and_the_save_file_undoes_them_all(seeded, capsys):
    """Two links replaced by one link, two by a mark, and two of which one agrees with the ruling, which is
    written again as the ruling's own; the undo brings back all six as they stood."""
    vr = _service()
    s = _Seeded(seeded)
    i = s.items
    named = [_link(s.votes[3], i["10"]), _link(s.votes[3], i["7"]), _link(s.votes[0], i["9"]), _link(s.votes[0], i["10b"]),
             _link(s.votes[1], i["7"]), _link(s.votes[1], i["9"])]
    stands = {vote: _links(vote) for vote in s.votes}
    path = _replacing_file(s, (3, "item 9", "defer", f"replaces link {i['10']}, {i['7']}; the other address"),
                           (0, "none | procedural", "procedural", f"replaces link {i['9']}, {i['10b']}; the minutes"),
                           (1, "item 7", "adoption", f"replaces link {i['7']}, {i['9']}; the second was not taken up"))
    args = ["apply", "--city", SLUG, "--rulings", str(path), "--cache", str(s.run / "cache")]
    save = s.run / "save.json"
    # The links named are not counted by --expect: two links and one mark are three.
    assert _main()([*args, "--expect", "9", "--save", str(save), "--yes"]) == 3 and not save.exists()
    capsys.readouterr()
    code = _main()([*args, "--expect", "3", "--save", str(save), "--yes"])
    out, err = capsys.readouterr()
    keys = _keys(vr_seeded(s))
    assert code == 0, err
    assert out.splitlines() == [
        f"{keys[3]}: linked (replacing link {i['10']}, {i['7']})", f"{keys[0]}: marked (replacing link {i['9']}, {i['10b']})",
        f"{keys[1]}: linked (replacing link {i['7']}, {i['9']})",
        "would link=2 would mark=1 would replace=6 would hide=0 confirmed=0 expected=3",
        f"linked=2 marked=1 replaced=6 hidden=0 saved={save}"]
    assert [[(l["agenda_item_id"], l["is_active"], l["deactivated_reason"]) for l in _links(s.votes[v])] for v in (3, 0, 1)] == [
        [(i["10"], False, "ruling"), (i["7"], False, "ruling"), (i["9"], True, None)],
        [(i["9"], False, "ruling"), (i["10b"], False, "ruling")],
        [(i["7"], True, None), (i["9"], False, "ruling")]]
    assert _mark(s.votes[0]) == "procedural" and _links(s.votes[1])[0]["is_manual"] and _links(s.votes[1])[0]["match_method"] == "ruling"
    saved = json.loads(save.read_text())
    assert [h["id"] for h in saved["hidden"]] == named and all(h["is_active"] for h in saved["hidden"])
    assert saved["written_over"] == []                  # the agreeing link is among the hidden ones, and saved once
    # The second run finds the rulings standing and has nothing to do.
    before = _checksum()
    assert _main()(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [f"{keys[3]}: left alone: has an active link", f"{keys[0]}: left alone: marked procedural",
                     f"{keys[1]}: left alone: has an active link", "nothing to do"]
    assert _checksum() == before
    # The undo: the links written are hidden, the marks cleared, and every link that was hidden stands as it stood.
    assert undo(save) == [2, 1, 6]
    assert _links(s.votes[0]) == stands[s.votes[0]] and _links(s.votes[1]) == stands[s.votes[1]] and _mark(s.votes[0]) is None
    three = _links(s.votes[3])
    assert three[:2] == stands[s.votes[3]]
    assert [(l["agenda_item_id"], l["is_active"], l["deactivated_reason"]) for l in three[2:]] == [(i["9"], False, "ruling_undo")]
    check = vr.check_rulings(SLUG)
    assert check["ok"] and (check["ruling_links"], check["ruling_hidden"], check["ruling_undone"]) == (0, 0, 1)
    # A second undo has nothing to change, and a link another writer hid since is that writer's.
    assert undo(save) == [0, 0, 0]
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_active = FALSE, deactivated_reason = 'reread' WHERE id = %s", (named[2],))
    assert undo(save) == [0, 0, 0] and _links(s.votes[0])[0]["deactivated_reason"] == "reread"


def test_a_hidden_row_a_rulings_link_is_written_over_is_saved_as_it_stood_and_the_undo_gives_it_back(seeded, capsys):
    """A link the operator hid before (a rematch undone) whose pair a ruling names is written over by the
    ruling's own; the save file holds what the row held, an item line's and a consent-item line's alike, and the
    undo gives it back, hidden as it was. Applied and undone a second time, the same."""
    s = _Seeded(seeded)
    i = s.items
    over = [_link(s.votes[1], i["7"], method="passage_text", active=False), _link(s.votes[2], i["9"], active=False)]
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = 'rematch_undo', excerpt_context = 'the rule''s' "
                    "WHERE id = %s", (over[0],))
        cur.execute("UPDATE vote_agenda_items SET provisional = TRUE WHERE id = %s", (over[1],))
    _link(s.votes[3], i["7"], active=False)             # a hidden row no line of the file rules the same way
    stands = {vote: _links(vote) for vote in s.votes}
    path = s.run / "over.md"
    keys = _keys(vr_seeded(s))
    path.write_text(f'- vote {keys[1]} | item 7 | adoption | minutes "HCL" | agenda "HCL" | the paving contract\n'
                    f'- vote {keys[2]} | consent item 9 | yes | consent_block | minutes "Pine" | agenda "Pine" | named there\n'
                    f'- vote {keys[3]} | item 9 | defer | minutes "Pine" | agenda "Pine" | deferred\n', encoding="utf-8")
    args = ["apply", "--city", SLUG, "--rulings", str(path), "--cache", str(s.run / "cache"), "--expect", "3", "--yes"]
    for turn in ("first", "second"):
        save = s.run / f"{turn}.json"
        assert _main()([*args, "--save", str(save)]) == 0, capsys.readouterr().err
        assert all(_links(s.votes[v])[0]["match_method"] == "ruling" and _links(s.votes[v])[0]["is_active"] for v in (1, 2))
        saved = json.loads(save.read_text())
        # The third line's own row stands hidden as `ruling_undo` at the second apply, and is written over like the two.
        assert [row["id"] for row in saved["written_over"]][:2] == over
        assert len(saved["written_over"]) == {"first": 2, "second": 3}[turn] and saved["hidden"] == []
        assert (saved["written_over"][0]["deactivated_reason"], saved["written_over"][0]["match_method"]) == ("rematch_undo", "passage_text")
        assert undo(save) == [3, 0, 2] and undo(save) == [0, 0, 0]
        assert all(_links(vote) == stands[vote] for vote in (s.votes[1], s.votes[2]))
        assert _links(s.votes[3])[:1] == stands[s.votes[3]]
        assert [(l["agenda_item_id"], l["is_active"], l["deactivated_reason"]) for l in _links(s.votes[3])[1:]] == [(i["9"], False, "ruling_undo")]
    capsys.readouterr()


@pytest.mark.parametrize("links, names, why", [
    ([("10", False, False), ("7", True, False)], ["10", "7"], "link {10} is no longer active"),
    ([("10", True, True), ("7", True, False)], ["10", "7"], "link {10} is manual"),
    ([("7", True, False)], ["10", "7"], "link {10} is not this vote's"),
    ([("10", True, False), ("7", True, False), ("10b", True, False)], ["10"], "the vote has an active link the line does not name ({7}, {10b})"),
    ([("10", False, False)], ["10"], "link {10} is no longer active"),
    ([("10", False, False), ("7", True, False)], ["10"],
     "link {10} is no longer active; the vote has an active link the line does not name ({7})"),
])
def test_the_apply_refuses_a_line_whose_named_links_are_not_the_votes_active_links_and_writes_the_others(
        seeded, capsys, links, names, why):
    """Nothing of a refused line is written, the links it names rightly included; the file's other lines are."""
    s = _Seeded(seeded)
    for item, active, manual in links:
        _link(s.votes[3], s.items[item], active=active, manual=manual)
    stands = _links(s.votes[3])
    for key, item_id in s.items.items():
        why = why.replace("{" + key + "}", str(item_id))
    path = _replacing_file(s, (3, "item 9", "defer", f"replaces link {', '.join(str(s.items[n]) for n in names)}; n"),
                           (1, "item 7", "adoption", "the paving contract"))
    code = _main()(["apply", "--city", SLUG, "--rulings", str(path), "--cache", str(s.run / "cache"),
                    "--expect", "1", "--save", str(s.run / "save.json"), "--yes"])
    out, err = capsys.readouterr()
    keys = _keys(vr_seeded(s))
    assert code == 0, err
    assert out.splitlines()[:2] == [f"{keys[3]}: refused: {why}", f"{keys[1]}: linked"]
    assert out.splitlines()[-1].startswith("linked=1 marked=0 replaced=0 hidden=0 ")
    assert _links(s.votes[3]) == stands and [l["agenda_item_id"] for l in _links(s.votes[1])] == [s.items["7"]]
