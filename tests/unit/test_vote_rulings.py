"""Tests of docket.services.vote_rulings that need no database (plan `birmingham-vote-rulings`, M3):
the key, the queue reader, the words' two-ends rule, the merge of two readers and a third, the rulings
file's two line forms and their reader.

The module is imported inside each test, so the file collects before it exists and each test fails on
its own. The database tests (the sheet from stored votes, the apply, the check, the page) are in
tests/services/test_vote_rulings.py.
"""

from __future__ import annotations

import hashlib
import json

import pytest

CLIP = "1681"
KEY0 = f"{CLIP}/0/" + hashlib.md5(b"first vote").hexdigest()[:8]
KEY1 = f"{CLIP}/1/" + hashlib.md5(b"second vote").hexdigest()[:8]
KEY2 = f"{CLIP}/2/" + hashlib.md5(b"third vote").hexdigest()[:8]
KEY3 = f"{CLIP}/3/" + hashlib.md5(b"fourth vote").hexdigest()[:8]
HEADER ="n\tkey\tid\tclip\tmeeting_date\tindex\tanswer\trole\tminutes_quote\tagenda_quote\tnote"


def _service():
    from docket.services import vote_rulings

    return vote_rulings


def _reading(path, rows):
    lines = [HEADER]
    for n, key, answer, role, minutes, agenda, note in rows:
        index = key.split("/")[1]
        lines.append(f"{n}\t{key}\t\t{CLIP}\t2024-01-02\t{index}\t{answer}\t{role}\t{minutes}\t{agenda}\t{note}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# --- the key and the queue -------------------------------------------------------------------------


def test_the_key_is_clip_index_and_eight_hex_of_the_md5_of_the_stored_text():
    s = _service()
    assert s.vote_key("1681", 3, "first vote") == "1681/3/" + hashlib.md5(b"first vote").hexdigest()[:8]
    assert s.vote_key("1681", 0, None) == "1681/0/" + hashlib.md5(b"").hexdigest()[:8]
    assert s.parse_key(KEY1) == (CLIP, 1, KEY1.split("/")[2])
    with pytest.raises(ValueError):
        s.parse_key("1681/x/abcd")


def test_the_queue_reader_takes_the_rematchs_line_shape_and_refuses_a_line_without_vote_id_or_clip(tmp_path):
    s = _service()
    line = {"vote_id": 597, "clip": "1681", "meeting_date": "2024-01-02", "index": 0, "role": "adoption",
            "unit_vote_id": 597, "state": "suggestion", "method": "text", "item_ids": [12], "printed_numbers": ["7"],
            "evidence": "0.61", "reason": None, "candidates": [[12, "7", 0.61, 0.2]], "neighbours": [], "existing": []}
    queue = tmp_path / "queue-2024.jsonl"
    queue.write_text(json.dumps(line) + "\n\n" + json.dumps({"vote_id": "598", "clip": 1681, "index": "1"}) + "\n")
    lines = s.read_queue(queue)
    assert [(l["vote_id"], l["clip"], l["index"]) for l in lines] == [(597, "1681", 0), (598, "1681", 1)]
    assert lines[0]["state"] == "suggestion" and lines[0]["candidates"] == [[12, "7", 0.61, 0.2]]
    assert lines[1]["state"] is None and lines[1]["candidates"] == [] and lines[1]["printed_numbers"] == []
    queue.write_text(json.dumps({"vote_id": 1, "index": 0}) + "\n")
    with pytest.raises(ValueError, match="line 1 lacks clip"):
        s.read_queue(queue)
    queue.write_text("not json\n")
    with pytest.raises(ValueError, match="line 1 is not JSON"):
        s.read_queue(queue)


def test_the_queue_reader_takes_an_index_none_line_the_six_states_asks_and_side(tmp_path):
    """M5, first part: the rematch's M2b lines. `index` None is a vote the rules did not reach (listed, not
    read); a `consent_differs` per-item line carries `asks` (the printed number, a string) and `side`."""
    s = _service()
    queue = tmp_path / "queue-2023.jsonl"
    lines = [
        {"vote_id": 1, "clip": "1681", "meeting_date": "2023-01-03", "index": None, "state": "unlinked",
         "reason": "no_items", "asks": None, "side": None},
        {"vote_id": 2, "clip": "1681", "index": 0, "state": "consent_differs", "asks": "19", "side": "links",
         "only_in_links": [{"item_id": 5, "printed_number": "19"}], "only_in_proposal": [], "in_both": []},
        {"vote_id": 3, "clip": "1681", "index": 1, "state": "consent_differs", "asks": 20, "side": "proposal"},
        {"vote_id": 4, "clip": "1681", "index": 2, "state": "unconfirmed"},
        {"vote_id": 5, "clip": "1681", "index": 3, "state": "contradicted"},
        {"vote_id": 6, "clip": "1681", "index": 4, "state": "suggestion"},
        {"vote_id": 7, "clip": "1681", "index": 5, "state": "no_item_suggestion"},
    ]
    queue.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    read = s.read_queue(queue)
    assert [line["index"] for line in read] == [None, 0, 1, 2, 3, 4, 5]
    assert {line["state"] for line in read} == set(s.QUEUE_STATES) and len(s.QUEUE_STATES) == 6
    assert [line["asks"] for line in read] == [None, "19", "20", None, None, None, None]
    assert [line["side"] for line in read] == [None, "links", "proposal", None, None, None, None]
    assert read[1]["only_in_links"] == [{"item_id": 5, "printed_number": "19"}] and read[1]["in_both"] == []
    assert read[4]["only_in_links"] == [] and read[4]["only_in_proposal"] == []
    queue.write_text(json.dumps({"vote_id": 2, "clip": "1681", "index": 0, "state": "consent_differs", "side": "links"}) + "\n")
    with pytest.raises(ValueError, match="line 1: a consent_differs line needs asks"):
        s.read_queue(queue)
    queue.write_text(json.dumps({"vote_id": 2, "clip": "1681", "index": 0, "state": "unlinked", "side": "both"}) + "\n")
    with pytest.raises(ValueError, match="line 1: side is links or proposal"):
        s.read_queue(queue)
    queue.write_text(json.dumps({"vote_id": 2, "clip": "1681", "index": "x"}) + "\n")
    with pytest.raises(ValueError, match="whole numbers"):
        s.read_queue(queue)


def test_reader_batches_keep_a_meetings_rows_together_under_the_limit_and_the_script_writes_the_batches_file(tmp_path):
    """M5, first part: rows (n, clip) in sheet order are cut into batches of at most the limit, a meeting's
    rows never split; a meeting alone over the limit is a batch of its own. `batches` writes
    RUN/readings/batches.tsv from every keyed table under RUN/sheets."""
    s = _service()
    rows = [(1, "a"), (2, "a"), (3, "b"), (4, "c"), (5, "c"), (6, "c"), (7, "d"), (8, "d"), (9, "e")]
    assert s.reader_batches(rows, limit=4) == [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert s.reader_batches(rows, limit=2) == [[1, 2], [3], [4, 5, 6], [7, 8], [9]]
    assert s.reader_batches([], limit=40) == []
    assert s.row_ranges([1, 2, 3, 5, 9, 10]) == "1-3,5,9-10" and s.row_ranges([4]) == "4"
    assert s.BATCH_LIMIT == 40
    sheets = tmp_path / "run" / "sheets"
    sheets.mkdir(parents=True)
    header = "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\tside\n"

    def table(rows):
        return header + "".join(f"{n}\t{clip}/0/0123abcd\t\t{clip}\t2023-01-01\t0\t\t\t\t\t\n" for n, clip in rows)

    (sheets / "2023-development-rows.tsv").write_text(table(rows), encoding="utf-8")
    (sheets / "2023-held-rows.tsv").write_text(table([(1, "62"), (2, "62"), (3, "78")]), encoding="utf-8")
    (sheets / "consent-sample-development-rows.tsv").write_text(table([(1, "a"), (2, "b")]), encoding="utf-8")
    (sheets / "2023-development.md").write_text("# not read by batches\n", encoding="utf-8")
    from scripts.vote_rulings import main

    assert main(["batches", "--run", str(tmp_path / "run"), "--limit", "4"]) == 0
    out = tmp_path / "run" / "readings" / "batches.tsv"
    assert out.read_text(encoding="utf-8").splitlines() == [
        "sheet\tsplit\tbatch\trows",
        "2023-development\tdevelopment\t2023-dev-1\t1-3",
        "2023-development\tdevelopment\t2023-dev-2\t4-6",
        "2023-development\tdevelopment\t2023-dev-3\t7-9",
        "2023-held\theld\t2023-held-1\t1-3",
        "consent-sample-development\tdevelopment\tconsent-sample-dev-1\t1-2",
    ]
    result = s.write_batches(tmp_path / "run", tmp_path / "b.tsv", limit=2)
    assert result["sheets"]["2023-development"] == {"rows": 9, "batches": 5}
    assert result["over_limit"] == [("2023-dev-3", 3)]


def test_the_split_of_a_clip_is_the_pilots_arithmetic():
    s = _service()
    from docket.services.pilot_snapshot import meeting_class

    for clip in ("1681", "62", "953"):
        assert s.split_of(clip) == {"held_out": "held", "reserve": "held", "tuning": "development"}[meeting_class(clip)]


# --- the words -------------------------------------------------------------------------------------


def test_the_words_are_indented_and_over_3000_characters_printed_at_both_ends():
    s = _service()
    assert s.format_words("one\ntwo") == ["    one", "    two"]
    words = "a" * 1500 + "b" * 200 + "c" * 1500
    lines = s.format_words(words)
    assert lines == ["    " + "a" * 1500, "    [... 200 characters ...]", "    " + "c" * 1500]
    whole = "x" * 3000
    assert s.format_words(whole) == ["    " + whole]


CONSENT_MINUTES = """CITY COUNCIL MINUTES
March 5, 2024

The following resolutions and ordinances were introduced as consent agenda matters:

RESOLUTION NO. 201-24

BE IT RESOLVED that the travel of Jane Doe, Clerk, to Montgomery, AL, $412.00, be approved.

RESOLUTION NO. 202-24

BE IT RESOLVED that the contract with Acme Paving for $90,000.00 be approved.

The resolutions and ordinances introduced as consent agenda matters were read by the City
Clerk, all public hearings having been announced, and unanimous consent having been
previously granted, Councilmember Moore moved their adoption which motion was seconded by
Councilmember Smitherman, and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared said
resolutions and ordinances adopted.

Councilmember O'Quinn moved to adjourn, which motion was seconded by Councilmember Tate,
and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn, Tate
Nays: None
The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the
motion adopted.
"""


def test_the_consent_blocks_row_shows_the_600_characters_before_its_tally_through_its_declaration():
    s = _service()
    from docket.analysis.minutes_parser import parse_minutes
    from docket.analysis.vote_passage import read_passages

    parsed = parse_minutes(CONSENT_MINUTES).votes
    passages = read_passages(CONSENT_MINUTES)
    assert passages[0].role == "consent_block" and passages[1].role == "procedural"
    offset, words, motion = s._words_of(CONSENT_MINUTES, parsed, passages, 0)
    assert offset == parsed[0].tally_start - 600 and motion is None
    assert words == CONSENT_MINUTES[offset:passages[0].declared_end]
    assert words.endswith("declared said\nresolutions and ordinances adopted.") and "$412.00" in words
    # The adjournment has no unit: its own passage, no motion line.
    offset, words, motion = s._words_of(CONSENT_MINUTES, parsed, passages, 1)
    assert (offset, words, motion) == (passages[1].start, passages[1].text, None)


# --- the stored items beside the agendas (M5, tooling) ---------------------------------------------


def test_items_text_is_one_block_per_printed_number_with_the_title_and_the_description():
    """The file `RUN/cache/agendas-from-items/<clip>.txt`: the meeting's stored items as the copy has them, one
    block per printed number, `ITEM <N>` then each stored row's title and description, blocks a blank line apart,
    so that an item with no words in the agenda's text (an addendum, a meeting with no cached agenda) can be
    searched and quoted by the aids."""
    from pathlib import Path

    s = _service()
    groups = [
        {"printed_number": "7", "marker": "Item 7.", "item_ids": [11], "text": "A Resolution authorizing",
         "stored": [{"title": "Item 7. A Resolution authorizing the Mayor",
                     "description": "A Resolution authorizing the Mayor to execute an agreement\nwith HCL Contracting Inc.\n"}]},
        {"printed_number": "10", "marker": "Item 10.", "item_ids": [12, 13], "text": "Item 10. A Resolution",
         "stored": [{"title": "Item 10. A Resolution ordering the demolition", "description": None},
                    {"title": "  ", "description": "The second stored row of item 10."}]},
    ]
    assert s.items_text(groups) == (
        "ITEM 7\nItem 7. A Resolution authorizing the Mayor\n"
        "A Resolution authorizing the Mayor to execute an agreement\nwith HCL Contracting Inc.\n\n"
        "ITEM 10\nItem 10. A Resolution ordering the demolition\nThe second stored row of item 10.\n")
    assert s.items_text([]) == ""
    assert s.items_texts_path(Path("/run/cache"), "1764") == Path("/run/cache/agendas-from-items/1764.txt")
    assert s.items_texts_dir(Path("/run/cache")) == Path("/run/cache/agendas-from-items")


# --- the merge -------------------------------------------------------------------------------------


@pytest.fixture
def readings(tmp_path):
    a = _reading(tmp_path / "A-b1.tsv", [
        (1, KEY0, "7", "adoption", "agreement with HCL", "HCL Contracting", ""),
        (2, KEY1, "none", "procedural", "moved to adjourn", "none", "adjournment"),
        (3, KEY2, "9", "defer", "said resolution be deferred", "1200 Pine", "unsure: two demolitions"),
    ])
    b = _reading(tmp_path / "B-b1.tsv", [
        (1, KEY0, "7", "adoption", "agreement with HCL Contracting", "HCL", "the paving contract"),
        (2, KEY1, "None", "procedural", "moved to adjourn", "none", "adjournment"),
        (3, KEY2, "10", "defer", "said resolution be deferred", "1201 Pine", ""),
    ])
    c = _reading(tmp_path / "C-b1.tsv", [
        (3, KEY2, "9", "defer", "resolution be deferred for two weeks", "1200 Pine Street", "B misread the address"),
    ])
    return tmp_path, a, b, c


def test_merge_agrees_rows_takes_c_on_differing_rows_and_flags_unsure(readings):
    s = _service()
    tmp_path, a, b, c = readings
    table = tmp_path / "2024-development-rows.tsv"
    table.write_text("n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\n"
                     f"1\t{KEY0}\t597\t{CLIP}\t2024-01-02\t0\t\tsuggestion\ttext\t7\n"
                     f"2\t{KEY1}\t598\t{CLIP}\t2024-01-02\t1\t\tunlinked\t\t\n"
                     f"3\t{KEY2}\t599\t{CLIP}\t2024-01-02\t2\t\tsuggestion\ttext\t10\n")
    out = tmp_path / "merged.tsv"
    result = s.merge_readings([a], [b], [c], out, table=table)
    assert result["rows"] == 3 and result["same"] == 2 and result["differed"] == 1 and result["unsure"] == 1
    assert result["unsettled"] == [] and result["path"] == out
    assert result["third"] == {"with_a": 1, "with_b": 0, "with_neither": 0}
    rows = s.read_merged(out)
    assert [row["n"] for row in rows] == ["1", "2", "3"]
    assert rows[0]["id"] == "597" and rows[0]["answer"] == "7" and rows[0]["differs"] == "no"
    assert rows[0]["minutes_quote"] == "agreement with HCL" and rows[0]["note"] == "the paving contract"
    assert rows[0]["a"] == "7" and rows[0]["b"] == "7" and rows[0]["c"] == ""
    assert rows[1]["answer"] == "none" and rows[1]["note"] == "adjournment" and rows[1]["differs"] == "no"
    assert rows[2]["answer"] == "9" and rows[2]["differs"] == "yes" and rows[2]["unsure"] == "yes"
    assert rows[2]["minutes_quote"] == "resolution be deferred for two weeks" and rows[2]["agenda_quote"] == "1200 Pine Street"
    assert rows[2]["note"] == "readers differed: A 9, B 10; B misread the address"
    assert rows[2]["a"] == "9" and rows[2]["b"] == "10" and rows[2]["c"] == "9" and rows[2]["c_role"] == "defer"


def test_merge_writes_nothing_while_a_differing_row_has_no_third_reading(readings):
    s = _service()
    tmp_path, a, b, _ = readings
    out = tmp_path / "merged.tsv"
    result = s.merge_readings([a], [b], [], out)
    assert result["unsettled"] == [3] and result["path"] is None and result["differed"] == 1
    assert not out.exists()
    # The script says so and exits 2.
    from scripts.vote_rulings import main

    code = main(["merge", "--a", str(a), "--b", str(b), "--out", str(out)])
    assert code == 2 and not out.exists()


def test_merge_takes_a_row_only_one_reader_wrote_as_differing_with_the_missing_side_empty(tmp_path):
    """M5, tooling: two readers who left different rows unwritten (a reader that stopped short, a reading set
    aside) make a batch whose rows with one reading are `differs`, the missing side empty, so that the third
    reader reads them; `merge` takes only the files named and nothing is written until C has read each."""
    s = _service()
    a = _reading(tmp_path / "A.tsv", [
        (1, KEY0, "7", "adoption", "agreement with HCL", "HCL Contracting", ""),
        (2, KEY1, "none", "procedural", "moved to adjourn", "none", "adjournment"),
        (3, KEY2, "9", "defer", "said resolution be deferred", "1200 Pine", "unsure: two demolitions"),
    ])
    b = _reading(tmp_path / "B.tsv", [
        (1, KEY0, "7", "adoption", "agreement with HCL Contracting", "HCL", ""),
        (4, KEY3, "none", "procedural", "moved to recess", "none", ""),
    ])
    out = tmp_path / "m.tsv"
    result = s.merge_readings([a], [b], [], out)
    assert result["rows"] == 4 and result["same"] == 1 and result["differed"] == 3
    assert result["unsettled"] == [2, 3, 4] and result["path"] is None and not out.exists()
    c = _reading(tmp_path / "C.tsv", [
        (2, KEY1, "none", "procedural", "moved to adjourn", "none", "adjournment"),
        (3, KEY2, "10", "defer", "said resolution be deferred", "1208 Pine", "the address is 1208"),
        (4, KEY3, "none", "procedural", "moved to recess", "none", ""),
    ])
    result = s.merge_readings([a], [b], [c], out)
    assert result["unsettled"] == [] and result["path"] == out and result["unsure"] == 1
    assert result["third"] == {"with_a": 1, "with_b": 1, "with_neither": 1}
    rows = {row["n"]: row for row in s.read_merged(out)}
    assert sorted(rows) == ["1", "2", "3", "4"]
    assert rows["1"]["differs"] == "no" and rows["1"]["a"] == "7" and rows["1"]["b"] == "7"
    assert rows["2"]["differs"] == "yes" and rows["2"]["a"] == "none" and rows["2"]["b"] == "" and rows["2"]["b_role"] == ""
    assert rows["2"]["answer"] == "none" and rows["2"]["note"] == "readers differed: A none, B (no reading); adjournment"
    assert rows["3"]["a"] == "9" and rows["3"]["b"] == "" and rows["3"]["c"] == "10" and rows["3"]["unsure"] == "yes"
    assert rows["3"]["answer"] == "10" and rows["3"]["agenda_quote"] == "1208 Pine"
    assert rows["4"]["a"] == "" and rows["4"]["a_role"] == "" and rows["4"]["b"] == "none" and rows["4"]["c"] == "none"
    assert rows["4"]["key"] == KEY3 and rows["4"]["index"] == "3" and rows["4"]["clip"] == CLIP
    assert rows["4"]["note"] == "readers differed: A (no reading), B none"
    # A row only B read takes B's row as its own; C must still name the same row.
    c_other = _reading(tmp_path / "C-other.tsv", [(4, KEY2, "none", "procedural", "q", "none", "")])
    with pytest.raises(ValueError, match="row 4 is not the same row in B and in C"):
        s.merge_readings([a], [b], [c_other], tmp_path / "m2.tsv")


def test_merge_refuses_c_on_an_agreed_row_or_a_row_that_is_not_the_same_in_two_files(readings):
    s = _service()
    tmp_path, a, b, c = readings
    # Rows only one reader wrote are not refused: they are unsettled until C reads them (M5, tooling).
    short = _reading(tmp_path / "B-short.tsv", [(1, KEY0, "7", "adoption", "q", "q", "")])
    result = s.merge_readings([a], [short], [], tmp_path / "m.tsv")
    assert result["unsettled"] == [2, 3] and result["same"] == 1 and not (tmp_path / "m.tsv").exists()
    c_agreed = _reading(tmp_path / "C-agreed.tsv", [(1, KEY0, "8", "adoption", "q", "q", "")])
    with pytest.raises(ValueError, match="row 1 of C: A and B do not differ"):
        s.merge_readings([a], [b], [c_agreed], tmp_path / "m.tsv")
    other_key = _reading(tmp_path / "B-key.tsv", [
        (1, KEY1, "7", "adoption", "q", "q", ""), (2, KEY1, "none", "procedural", "q", "none", ""),
        (3, KEY2, "10", "defer", "q", "q", "")])
    with pytest.raises(ValueError, match="row 1 is not the same row in A and in B"):
        s.merge_readings([a], [other_key], [c], tmp_path / "m.tsv")


def test_merge_notes_roles_that_differ_on_an_agreed_row(tmp_path):
    s = _service()
    a = _reading(tmp_path / "A.tsv", [(1, KEY0, "7", "adoption", "q", "q", "")])
    b = _reading(tmp_path / "B.tsv", [(1, KEY0, "7", "amend", "q", "q", "")])
    s.merge_readings([a], [b], [], tmp_path / "m.tsv")
    row = s.read_merged(tmp_path / "m.tsv")[0]
    assert row["role"] == "adoption" and row["note"] == "roles differed: A adoption, B amend"
    assert row["a_role"] == "adoption" and row["b_role"] == "amend"


# --- the rulings file ------------------------------------------------------------------------------


def _merged(path, s, readings):
    tmp_path, a, b, c = readings
    s.merge_readings([a], [b], [c], path)
    return path


def test_the_rulings_file_has_the_two_line_forms_and_a_head_with_the_merged_hash(readings):
    s = _service()
    tmp_path = readings[0]
    merged = _merged(tmp_path / "merged.tsv", s, readings)
    out = tmp_path / "2024.md"
    result = s.write_rulings_file(merged, out, held=False)
    text = out.read_text(encoding="utf-8")
    assert result["lines"] == 3 and result["items"] == 2 and result["none"] == 1 and result["year"] == 2024
    assert text.startswith("# Birmingham vote rulings, 2024: development meetings\n")
    assert result["sha256"] == hashlib.sha256(merged.read_bytes()).hexdigest() and result["sha256"] in text
    lines = [line for line in text.splitlines() if line.startswith("- vote ")]
    assert lines[0] == f'- vote {KEY0} | item 7 | adoption | minutes "agreement with HCL" | agenda "HCL Contracting" | the paving contract'
    assert lines[1] == f'- vote {KEY1} | none | procedural | procedural | minutes "moved to adjourn" | adjournment'
    assert lines[2] == (f'- vote {KEY2} | item 9 | defer | minutes "resolution be deferred for two weeks" | '
                        'agenda "1200 Pine Street" | readers differed: A 9, B 10; B misread the address')
    held = s.write_rulings_file(merged, tmp_path / "2024-held.md", held=True)
    assert (tmp_path / "2024-held.md").read_text().startswith("# Birmingham vote rulings, 2024: held meetings\n")
    assert held["lines"] == 3


def test_a_none_line_is_off_agenda_unless_the_role_is_procedural_and_carries_the_nearest_item(tmp_path):
    s = _service()
    row = {"key": KEY1, "id": "598", "answer": "none", "role": "adoption", "minutes_quote": "a resolution from the floor",
           "agenda_quote": "ITEM 9. demolition", "note": "off agenda; a resolution from the floor"}
    assert s.ruling_line(row) == (f'- vote {KEY1} id 598 | none | off_agenda | adoption | minutes "a resolution from the floor" | '
                                  'off agenda; a resolution from the floor (agenda: "ITEM 9. demolition")')
    row.update(role="procedural", agenda_quote="none", note="", id="")
    assert s.ruling_line(row) == f'- vote {KEY1} | none | procedural | procedural | minutes "a resolution from the floor" | (no note)'


def test_read_rulings_reads_both_forms_the_id_and_a_replaces_note_and_refuses_the_rest(tmp_path):
    s = _service()
    path = tmp_path / "2024.md"
    path.write_text(
        "# head\n\nprose about a vote\n\n"
        f'- vote {KEY0} id 597 | item 7 | adoption | minutes "agreement with HCL" | agenda "HCL Contracting" | replaces link 44 wrong item\n'
        f'- vote {KEY1} | none | procedural | procedural | minutes "moved to adjourn" | adjournment\n'
        f'- vote {KEY2} | item 9A | defer | minutes "a" | agenda "b" | addendum\n',
        encoding="utf-8")
    rulings = s.read_rulings(path)
    assert [r["kind"] for r in rulings] == ["item", "none", "item"]
    first = rulings[0]
    assert first["key"] == KEY0 and first["clip"] == CLIP and first["index"] == 0 and first["hex8"] == KEY0.split("/")[2]
    assert first["id"] == 597 and first["item"] == "7" and first["role"] == "adoption" and first["replaces"] == [44]
    assert first["minutes_quote"] == "agreement with HCL" and first["agenda_quote"] == "HCL Contracting"
    assert first["note"] == "replaces link 44 wrong item" and first["line"] == 5
    second = rulings[1]
    assert second["id"] is None and second["item"] is None and second["reason"] == "procedural"
    assert second["agenda_quote"] is None and second["replaces"] == [] and second["note"] == "adjournment"
    assert rulings[2]["item"] == "9A" and rulings[2]["replaces"] == []
    for bad, why in (
        (f"- vote {KEY0} | item 7 | adoption | minutes \"q\" | agenda \"q\"\n", "not a ruling in any of the three line forms"),
        (f"- vote {KEY0} | item 7 | nonsense | minutes \"q\" | agenda \"q\" | n\n", "not one of the nine"),
        (f"- vote {KEY0} | none | heading | procedural | minutes \"q\" | n\n", "not procedural or off_agenda"),
        (f"- vote {KEY0} | item 7 | adoption | minutes \"q\" | agenda \"q\" | n\n"
         f"- vote {KEY0} | none | procedural | procedural | minutes \"q\" | n\n", "rules again on vote"),
        ("- vote 1681/0/zzzz | item 7 | adoption | minutes \"q\" | agenda \"q\" | n\n", "not a ruling in any of the three line forms"),
    ):
        path.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError, match=why):
            s.read_rulings(path)


def test_the_script_exits_2_on_a_rulings_file_that_does_not_parse_before_the_database_is_read(tmp_path, monkeypatch):
    from scripts.vote_rulings import main

    path = tmp_path / "bad.md"
    path.write_text("- vote 1681/0/abcdef01 | item\n", encoding="utf-8")
    opened = []
    monkeypatch.setattr("docket.services.vote_rulings.db", lambda: opened.append(1))
    code = main(["apply", "--city", "birmingham", "--rulings", str(path), "--cache", str(tmp_path)])
    assert code == 2 and opened == []
    code = main(["apply", "--city", "birmingham", "--rulings", str(path), "--cache", str(tmp_path), "--yes"])
    assert code == 2 and opened == []


# --- the per-item line form (M5, tooling: the second entry) ----------------------------------------

CONSENT_KEY = f"{CLIP}/5/" + hashlib.md5(b"the consent vote").hexdigest()[:8]
TABLE_HEADER = "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\tside"


def _consent_run(tmp_path, s):
    """A run directory in the layout `page_data` reads: a merged table of two per-item rows of one consent
    vote (`yes` about item 12, `no` about item 14) and one which-item row under RUN/readings/2024/
    development/, and the keyed table RUN/sheets/2024-development-rows.tsv, which alone says which item
    each per-item row asked about (`asks`) and from which side."""
    run = tmp_path / "run"
    readings = run / "readings" / "2024" / "development"
    readings.mkdir(parents=True)
    (run / "sheets").mkdir()
    merged = readings / "merged.tsv"
    merged.write_text("\t".join(s.MERGED_COLUMNS) + "\n" + "\n".join("\t".join(cells) for cells in [
        ["1", CONSENT_KEY, "2280", CLIP, "2024-01-02", "5", "yes", "consent_block", "Purchase and Sale Agreement",
         "A Resolution authorizing a Purchase and Sale Agreement", "in the consent stretch", "no", "no", "yes", "yes", "",
         "consent_block", "consent_block", ""],
        ["2", CONSENT_KEY, "2280", CLIP, "2024-01-02", "5", "no", "consent_block", "RESOLUTION NO. 48-23",
         "Event Sponsorship Agreement", "its own roll call at tally 3", "yes", "no", "yes", "no", "no",
         "consent_block", "consent_block", "consent_block"],
        ["3", KEY0, "597", CLIP, "2024-01-02", "0", "7", "adoption", "agreement with HCL", "HCL Contracting", "",
         "no", "no", "7", "7", "", "adoption", "adoption", ""],
    ]) + "\n", encoding="utf-8")
    table = run / "sheets" / "2024-development-rows.tsv"
    table.write_text(TABLE_HEADER + "\n"
                     f"1\t{CONSENT_KEY}\t2280\t{CLIP}\t2024-01-02\t5\t12\tconsent_differs\tconsent_section\t12\tproposal\n"
                     f"2\t{CONSENT_KEY}\t2280\t{CLIP}\t2024-01-02\t5\t14\tconsent_differs\tconsent_section\t14\tlinks\n"
                     f"3\t{KEY0}\t597\t{CLIP}\t2024-01-02\t0\t\tsuggestion\ttext\t7\t\n", encoding="utf-8")
    return run, merged, table


def test_a_yes_no_row_is_a_consent_item_line_naming_the_item_the_keyed_table_says_it_asked_about(tmp_path, capsys):
    """M5, tooling, the per-item line form. A merged row that answered `yes` or `no` about one item is written
    `| consent item <N> | yes|no |`, N from the keyed table's `asks` (the merged table does not carry it),
    the side in the note; the table is found beside the merged table by the run's layout, or given."""
    s = _service()
    run, merged, table = _consent_run(tmp_path, s)
    row = {"n": "2", "key": CONSENT_KEY, "id": "2280", "answer": "no", "role": "consent_block", "asks": "14", "side": "links",
           "minutes_quote": "RESOLUTION NO. 48-23", "agenda_quote": "Event Sponsorship Agreement", "note": "its own roll call"}
    assert s.ruling_line(row) == (f'- vote {CONSENT_KEY} id 2280 | consent item 14 | no | consent_block | minutes "RESOLUTION NO. 48-23" | '
                                  'agenda "Event Sponsorship Agreement" | its own roll call (side: links)')
    row.update(answer="Yes", side="", note="")
    assert s.ruling_line(row).split(" | ")[1:4] == ["consent item 14", "yes", "consent_block"] and s.ruling_line(row).endswith("| (no note)")
    with pytest.raises(ValueError, match="answers yes about one item and nothing says which"):
        s.ruling_line({**row, "asks": ""})
    # The file: the table found by the layout; the head names the third form and that a vote may have several.
    out = tmp_path / "2024.md"
    result = s.write_rulings_file(merged, out, held=False)
    assert (result["lines"], result["items"], result["none"], result["consent_items"]) == (3, 1, 0, 2)
    text = out.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.startswith("- vote ")]
    assert lines[0] == (f'- vote {CONSENT_KEY} id 2280 | consent item 12 | yes | consent_block | minutes "Purchase and Sale Agreement" | '
                        'agenda "A Resolution authorizing a Purchase and Sale Agreement" | in the consent stretch (side: proposal)')
    assert lines[1] == (f'- vote {CONSENT_KEY} id 2280 | consent item 14 | no | consent_block | minutes "RESOLUTION NO. 48-23" | '
                        'agenda "Event Sponsorship Agreement" | its own roll call at tally 3 (side: links)')
    assert lines[2].startswith(f"- vote {KEY0} id 597 | item 7 | adoption | ")
    assert ('    - vote <key> [id <id>] | consent item <printed number> | yes|no | <role> | minutes "<quotation>" | '
            'agenda "<quotation>" | <note>') in text
    assert "several such lines, one per item asked, beside at most one `item` or `none` line" in text
    assert "`confirmed`" in text and "`consent_named`" in text and "left alone" in text
    # A merged table outside the layout needs the table given; without it the row is named.
    elsewhere = tmp_path / "elsewhere.tsv"
    elsewhere.write_bytes(merged.read_bytes())
    with pytest.raises(ValueError, match="row 1 answers yes about one item and no keyed table says which"):
        s.write_rulings_file(elsewhere, tmp_path / "x.md", held=False)
    given = s.write_rulings_file(elsewhere, tmp_path / "given.md", held=True, table=table)
    given_lines = [line for line in (tmp_path / "given.md").read_text(encoding="utf-8").splitlines() if line.startswith("- vote ")]
    assert given["consent_items"] == 2 and sum("| consent item " in line for line in given_lines) == 2
    # A table whose row is another vote's is refused.
    other = tmp_path / "other-rows.tsv"
    other.write_text(TABLE_HEADER + f"\n1\t{KEY1}\t\t{CLIP}\t2024-01-02\t1\t12\t\t\t\tlinks\n", encoding="utf-8")
    with pytest.raises(ValueError, match="row 1 of the table is not the row the readings name"):
        s.write_rulings_file(elsewhere, tmp_path / "y.md", held=False, table=other)
    assert s.table_beside(merged) == table and s.table_beside(elsewhere) is None
    # The script prints the count and takes --table.
    from scripts.vote_rulings import main

    code = main(["file", "--merged", str(merged), "--out", str(tmp_path / "s.md")])
    printed = capsys.readouterr().out
    assert code == 0 and printed.startswith(f"wrote {tmp_path / 's.md'}: lines=3 item=1 none=0 consent item=2 merged sha256=")
    code = main(["file", "--merged", str(elsewhere), "--out", str(tmp_path / "t.md"), "--table", str(table)])
    assert code == 0 and "consent item=2" in capsys.readouterr().out
    code = main(["file", "--merged", str(elsewhere), "--out", str(tmp_path / "u.md")])
    assert code == 2 and "no keyed table says which" in capsys.readouterr().err


def test_read_rulings_reads_consent_item_lines_several_per_vote_beside_one_item_line_and_refuses_the_rest(tmp_path):
    s = _service()
    path = tmp_path / "2024.md"
    path.write_text(
        "# head\n\n"
        f'- vote {KEY0} id 597 | consent item 12 | yes | consent_block | minutes "Purchase and Sale" | agenda "Purchase and Sale Agreement" | in the stretch (side: proposal)\n'
        f'- vote {KEY0} | consent item 14 | no | consent_block | minutes "own roll call" | agenda "Event Sponsorship" | replaces link 3 is only words here\n'
        f'- vote {KEY0} | item 7 | adoption | minutes "agreement with HCL" | agenda "HCL Contracting" | the which-item line of the same vote\n'
        f'- vote {KEY1} | consent item 12 | no | adoption | minutes "q" | agenda "q" | another vote, the same item\n',
        encoding="utf-8")
    rulings = s.read_rulings(path)
    assert [r["kind"] for r in rulings] == ["consent_item", "consent_item", "item", "consent_item"]
    first = rulings[0]
    assert first["key"] == KEY0 and first["id"] == 597 and first["item"] == "12" and first["answer"] == "yes"
    assert first["role"] == "consent_block" and first["reason"] is None and first["replaces"] == []
    assert first["minutes_quote"] == "Purchase and Sale" and first["agenda_quote"] == "Purchase and Sale Agreement"
    assert first["note"] == "in the stretch (side: proposal)" and first["line"] == 3
    assert rulings[1]["answer"] == "no" and rulings[1]["replaces"] == []     # a consent-item line replaces nothing
    assert rulings[2]["kind"] == "item" and rulings[2]["answer"] is None and rulings[2]["item"] == "7"
    assert rulings[3]["key"] == KEY1 and rulings[3]["item"] == "12"
    for bad, why in (
        (f'- vote {KEY0} | consent item 12 | yes | consent_block | minutes "q" | agenda "q" | n\n'
         f'- vote {KEY0} | consent item 12 | no | consent_block | minutes "q" | agenda "q" | n\n', "line 2 asks again about item 12 of vote"),
        (f'- vote {KEY0} | consent item 12 | maybe | consent_block | minutes "q" | agenda "q" | n\n', "not a ruling in any of the three line forms"),
        (f'- vote {KEY0} | consent item 12 | yes | consent_block | minutes "q" | n\n', "not a ruling in any of the three line forms"),
        (f'- vote {KEY0} | consent item 12 | yes | nonsense | minutes "q" | agenda "q" | n\n', "not one of the nine"),
        (f'- vote {KEY0} | item yes | consent_block | minutes "q" | agenda "q" | n\n', "`item yes` names no item"),
        (f'- vote {KEY0} | item no | consent_block | minutes "q" | agenda "q" | n\n', "`item no` names no item"),
        (f'- vote {KEY0} | item 7 | adoption | minutes "q" | agenda "q" | n\n'
         f'- vote {KEY0} | consent item 7 | yes | consent_block | minutes "q" | agenda "q" | n\n'
         f'- vote {KEY0} | none | procedural | procedural | minutes "q" | n\n', "line 3 rules again on vote"),
    ):
        path.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError, match=why):
            s.read_rulings(path)


# --- the conventions hash a rulings file names (M5, tooling: the third entry) -----------------------

HASH_ONE = "9f85b31ea471a04cd78bdf589882dc137a8c66c76c9852474f561ac73b6d6750"
HASH_TWO = "8bfad09f113eaa939a7c990fe2ae4fe8b033eeb9a0acd947f1b81aa67463ba02"
UNDER = "differed, under `docs/research/2027-01-01-vote-links-finish/conventions.txt` "
THEN = " This file was written by `scripts/vote_rulings.py file` on "


@pytest.fixture
def live_hash(tmp_path, monkeypatch):
    """The hash of the live conventions file, which here is one the test writes: the repository's own is
    revised between batches, so its hash may come to be either of the two above."""
    path = tmp_path / "conventions.txt"
    path.write_text("the conventions as they stand at writing\n", encoding="utf-8")
    monkeypatch.setattr(_service(), "CONVENTIONS", path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_the_head_names_the_conventions_hash_it_is_given_and_not_the_live_files(readings, live_hash):
    s = _service()
    tmp_path = readings[0]
    merged = _merged(tmp_path / "merged.tsv", s, readings)
    out = tmp_path / "2024.md"
    s.write_rulings_file(merged, out, held=False, conventions_sha256=[HASH_ONE])
    text = out.read_text(encoding="utf-8")
    assert f"{UNDER}at sha256 `{HASH_ONE}`.{THEN}" in text
    assert live_hash not in text and "as the file stands" not in text and "in force when each began" not in text


def test_the_head_names_every_conventions_hash_given_in_order_and_says_each_batch_had_the_text_in_force(readings):
    s = _service()
    tmp_path = readings[0]
    merged = _merged(tmp_path / "merged.tsv", s, readings)
    out = tmp_path / "2024.md"
    s.write_rulings_file(merged, out, held=False, conventions_sha256=[HASH_ONE, HASH_TWO])
    text = out.read_text(encoding="utf-8")
    assert (f"{UNDER}at sha256 `{HASH_ONE}`, `{HASH_TWO}` (the batches were read under the text in force when each "
            f"began).{THEN}") in text
    s.write_rulings_file(merged, out, held=False, conventions_sha256=[HASH_TWO, HASH_ONE])
    assert f"at sha256 `{HASH_TWO}`, `{HASH_ONE}` (" in out.read_text(encoding="utf-8")


def test_the_head_with_no_conventions_hash_given_names_the_live_files_and_says_so(readings, live_hash):
    s = _service()
    tmp_path = readings[0]
    merged = _merged(tmp_path / "merged.tsv", s, readings)
    out = tmp_path / "2024.md"
    s.write_rulings_file(merged, out, held=False)
    text = out.read_text(encoding="utf-8")
    assert f"{UNDER}(sha256 `{live_hash}`, as the file stands when this file was written).{THEN}" in text
    assert "at sha256" not in text


def test_the_script_takes_conventions_sha256_and_exits_2_on_a_malformed_digest_writing_nothing(readings, capsys):
    from scripts.vote_rulings import main

    s = _service()
    tmp_path = readings[0]
    merged = _merged(tmp_path / "merged.tsv", s, readings)
    out = tmp_path / "2024.md"
    args = ["file", "--merged", str(merged), "--out", str(out), "--conventions-sha256"]
    for bad, named in (
        (HASH_ONE[:8], HASH_ONE[:8]),                          # a prefix, as the plan's prose shortens one
        (HASH_ONE + "0", HASH_ONE + "0"),
        ("z" + HASH_ONE[1:], "z" + HASH_ONE[1:]),
        (HASH_ONE.upper(), HASH_ONE.upper()),
        (f"{HASH_ONE},{HASH_TWO[:63]}", HASH_TWO[:63]),        # the second of two
        (f"{HASH_ONE},", ""),
        ("", ""),
    ):
        assert main([*args, bad]) == 2
        said = capsys.readouterr()
        assert f"the conventions sha256 {named!r} is not a full digest (64 lower-case hex digits)" in said.err
        assert said.out == "" and not out.exists()
    assert main([*args, f"{HASH_ONE},{HASH_TWO}"]) == 0
    assert capsys.readouterr().out.startswith(f"wrote {out}: lines=3 ")
    assert f"at sha256 `{HASH_ONE}`, `{HASH_TWO}` (the batches" in out.read_text(encoding="utf-8")


# --- the links a ruling replaces (M5, tooling: the fourth entry) -----------------------------------


@pytest.mark.parametrize("note, ids", [
    ("replaces link 44, 45,46; 12 Pine Street is another address", [44, 45, 46]),
    ("replaces link 44; 12 Pine Street is another address", [44]),
    ("replaces link 44 12 Pine Street is another address", [44]),
    ("the rule's choice replaces link 44", []),
])
def test_read_rulings_reads_every_link_a_note_names_and_none_of_the_notes_other_numbers(tmp_path, note, ids):
    s = _service()
    path = tmp_path / "2024.md"
    path.write_text(f'- vote {KEY0} | item 7 | adoption | minutes "q" | agenda "q" | {note}\n'
                    f'- vote {KEY1} | none | off_agenda | adoption | minutes "q" | {note}\n'
                    f'- vote {KEY2} | consent item 7 | no | consent_block | minutes "q" | agenda "q" | {note}\n', encoding="utf-8")
    assert [(r["replaces"], r["note"]) for r in s.read_rulings(path)] == [(ids, note), (ids, note), ([], note)]


def test_a_line_names_the_links_it_replaces_in_front_of_the_readers_note():
    s = _service()
    row = {"key": KEY0, "id": "597", "answer": "7", "role": "adoption", "minutes_quote": "m", "agenda_quote": "a", "note": "12 Pine Street",
           "replaces": [44, 45]}
    assert s.ruling_line(row).split(" | ")[-1] == "replaces link 44, 45; 12 Pine Street"
    row.update(answer="none", agenda_quote="ITEM 9", note="", replaces=[44])
    assert s.ruling_line(row).split(" | ")[-1] == 'replaces link 44; (no note) (agenda: "ITEM 9")'
    row.update(replaces=[])
    assert s.ruling_line(row).split(" | ")[-1] == '(no note) (agenda: "ITEM 9")'


def test_file_names_replaced_links_only_when_asked_with_a_city_and_a_cache_and_reads_no_database_otherwise(
        readings, monkeypatch, capsys):
    s = _service()
    from scripts.vote_rulings import main

    tmp_path = readings[0]
    merged = _merged(tmp_path / "merged.tsv", s, readings)
    opened = []
    monkeypatch.setattr("docket.services.vote_rulings.db", lambda: opened.append(1))
    out = tmp_path / "2024.md"
    for given, why in (
        (["--name-replaced-links"], "--name-replaced-links needs --city"),
        (["--city", "birmingham"], "--city and --cache go with --name-replaced-links"),
        (["--cache", str(tmp_path)], "--city and --cache go with --name-replaced-links"),
        (["--city", "birmingham", "--name-replaced-links"], "no cache beside it by the run layout; give the cache"),
    ):
        code = main(["file", "--merged", str(merged), "--out", str(out), *given])
        assert code == 2 and why in capsys.readouterr().err and not out.exists() and opened == []
    code = main(["file", "--merged", str(merged), "--out", str(out)])
    printed = capsys.readouterr().out
    assert code == 0 and opened == [] and printed.count("\n") == 1 and "replaced links=" not in printed
    text = out.read_text(encoding="utf-8")
    assert not any("replaces link" in line for line in text.splitlines() if line.startswith("- vote "))
    assert text.rstrip("\n").splitlines()[-1].startswith("- vote ") and "were read from the database" not in text
