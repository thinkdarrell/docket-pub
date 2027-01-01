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
        for key, title, description in (
            ("heading", "ROLL CALL", None),
            ("7", "Item 7. A Resolution authorizing the Mayor to execute an agreement",
             "A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc. in the amount of "
             "$2,300,000 for paving services on 9th Avenue North (Project No. 2024-014)."),
            ("9", "Item 9. A Resolution ordering the demolition of the structure at 1200 Pine Street.", None),
            ("10", "Item 10. A Resolution ordering the demolition of the structure at 1208 Pine Street.", None),
            ("10b", "Item 10. (second row of the pair)", "The second stored row of item 10."),
        ):
            cur.execute("INSERT INTO agenda_items (meeting_id, title, description) VALUES (%s, %s, %s) RETURNING id",
                        (meeting_id, title, description))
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
        "- 9 (Item 9.): Item 9. A Resolution ordering the demolition of the structure at 1200 Pine Street.",
        "- 10 (Item 10.): Item 10. A Resolution ordering the demolition of the structure at 1208 Pine Street. "
        "The second stored row of item 10.",
    ]
    assert "ROLL CALL" not in text
    for word in FORBIDDEN:
        assert word not in text.lower().replace("the following resolution", ""), word
    for vote_id in s.votes:
        assert f"\t{vote_id}\t" not in text and f" {vote_id}\n" not in text
    # The table names the same votes with their ids and carries the rules' columns, empty for a whole sheet.
    lines = table.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem"
    assert lines[1] == f"1\t{keys[0]}\t{s.votes[0]}\t{s.clip}\t2024-03-05\t0\t\t\t\t"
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
    assert table[1].endswith(f"\t1\t\tsuggestion\ttext\t7") and table[2].endswith("\t3\t\tunlinked\t\t")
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
        f'- vote {keys[0]} id 1 | none | procedural | unknown | minutes "minutes of the meeting" | the minutes',
        f'- vote {keys[0].replace("/0/", "/9/")} | item 7 | adoption | minutes "q" | agenda "q" | no such tally',
        f'- vote 9999/0/abcdef01 | item 7 | adoption | minutes "q" | agenda "q" | no such meeting',
    ]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def with_rulings(seeded):
    vr = _service()
    s = _Seeded(seeded)
    keys = [vr.vote_key(s.clip, i, v.raw_text) for i, v in enumerate(s.parsed)]
    # Vote 3 (the deferral) is linked by a rule to item 10, the wrong address; vote 2 (the amendment) to item 7.
    s.wrong_link = _link(s.votes[3], s.items["10"])
    s.right_link = _link(s.votes[2], s.items["7"])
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
    assert states[s.keys[0]] == f"not found: id 1 and the key name two rows (the key's vote is id {s.votes[0]})"
    assert states[s.keys[0].replace("/0/", "/9/")] == f"not found: the minutes of clip {s.clip} have 5 tallies, no index 9"
    assert states["9999/0/abcdef01"] == "not found: no meeting with clip 9999"
    assert (result["outcome"], result["would_link"], result["would_mark"], result["would_hide"]) == ("dry run", 2, 1, 1)
    assert result["linked"] == 0 and result["save_path"] is None and result["warnings"] == []
    assert _checksum() == before
    # The script prints the states in file order and the figures, and exits 0.
    code = _main()(["apply", "--city", SLUG, "--rulings", str(s.rulings), "--cache", str(s.run / "cache")])
    out, err = capsys.readouterr()
    assert code == 0 and err == ""
    lines = out.splitlines()
    assert lines[0] == f"{s.keys[1]}: would link" and lines[1] == f"{s.keys[4]}: would mark"
    assert lines[-2] == "would link=2 would mark=1 would hide=1" and lines[-1] == "nothing written; --yes writes"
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
    assert "would link=2 would mark=1 would hide=1 expected=2" in out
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
    assert lines[-1] == f"linked=2 marked=1 hidden=1 saved={save}"
    # The links, whole: manual, by ruling, explicit, not provisional, confidence 1, the minutes quotation as context.
    assert _links(s.votes[1]) == [{
        "agenda_item_id": s.items["7"], "is_active": True, "is_manual": True, "match_method": "ruling",
        "association_type": "explicit", "provisional": False, "match_confidence": 1.0,
        "excerpt_context": "agreement with HCL Contracting Inc.", "deactivated_reason": None}]
    three = _links(s.votes[3])
    assert [(l["agenda_item_id"], l["is_active"], l["deactivated_reason"]) for l in three] == [
        (s.items["10"], False, "ruling"), (s.items["9"], True, None)]
    assert three[1]["is_manual"] and three[1]["match_method"] == "ruling" and three[1]["excerpt_context"] == "1200 Pine Street"
    assert _mark(s.votes[4]) == "procedural" and _mark(s.votes[0]) is None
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
    # The check counts the rulings' links and the hidden link, and finds no fault.
    check = vr.check_rulings(SLUG)
    assert (check["ruling_links"], check["ruling_votes"], check["ruling_hidden"], check["ruling_undone"]) == (2, 2, 1, 0)
    assert (check["votes"], check["linked"], check["no_item"], check["waiting"]) == (5, 3, 1, 1)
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


# --- the page --------------------------------------------------------------------------------------


def test_the_page_writes_status_and_the_years_rulings_keeping_the_stages_and_prints_no_row(with_rulings, capsys):
    vr = _service()
    s = with_rulings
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
    out = s.run / "page"
    out.mkdir()
    (out / "status.json").write_text(json.dumps({
        "page_version": "v0.2", "export": {"date": None, "note": "no export"},
        "stages": [{"name": "Step 5", "state": "running", "note": "M3"}], "rulings_files": []}))
    code = _main()(["page", "--run", str(s.run), "--city", SLUG, "--out", str(out)])
    printed, err = capsys.readouterr()
    assert code == 0, err
    assert printed == f"status={out / 'status.json'}\n2024: rows=2 held=0\n"
    for word in ("HCL", "Pine", s.keys[1], "adoption"):
        assert word not in printed
    status = json.loads((out / "status.json").read_text())
    assert status["stages"] == [{"name": "Step 5", "state": "running", "note": "M3"}]
    assert status["export"] == {"date": None, "note": "no export"} and status["page_version"] == "v0.2"
    counts = status["counts"]
    assert {k: counts[k] for k in ("votes", "linked", "no_item", "source_missing", "waiting", "linked_by_rule",
                                   "linked_by_ruling", "no_item_by_ruling")} == {
        "votes": 5, "linked": 2, "no_item": 0, "source_missing": 0, "waiting": 3, "linked_by_rule": 2,
        "linked_by_ruling": 0, "no_item_by_ruling": 0}
    assert counts["as_of"].endswith(")") and "T" in counts["as_of"]
    assert status["rulings_files"] == [{"year": 2024, "state": "merged: development", "file": "data/rulings-2024.json"}]
    records = json.loads((out / "rulings-2024.json").read_text())
    assert [r["vote_key"] for r in records] == [s.keys[1], s.keys[3]]
    assert records[0] == {
        "vote_key": s.keys[1], "meeting_date": "2024-03-05", "minutes_url": f"https://example.test/minutes/{s.clip}",
        "minutes_quote": "agreement with HCL", "agenda_quote": "HCL Contracting", "ruling": "7", "role": "adoption",
        "differs": False, "unsure": False, "reader_a": "7", "reader_b": "7", "reader_c": "", "note": "", "held": False,
        "by_rule": "text"}
    assert records[1]["ruling"] == "9" and records[1]["differs"] is True and records[1]["unsure"] is True
    assert records[1]["reader_a"] == "9" and records[1]["reader_b"] == "10" and records[1]["reader_c"] == "9"
    assert records[1]["by_rule"] == "" and records[1]["note"] == "readers differed: A 9, B 10; the address is 1200"
    # The rulings file from the same table, then the page says so.
    vr.write_rulings_file(readings / "merged.tsv", s.run / "docs-2024.md", held=False)
    assert (s.run / "docs-2024.md").read_text().count("\n- vote ") == 2
