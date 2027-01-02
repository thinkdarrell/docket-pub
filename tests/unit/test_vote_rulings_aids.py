"""The reading aids of plan `birmingham-vote-rulings` (M2), under
docs/research/2027-01-01-vote-links-finish/aids/: chiefly put.py's refusals and one accepted
reading, on a tiny sheet, table, minutes text and agenda text the test writes into tmp_path in the
format common.py's docstring fixes.

The aids are imported inside each test (the aids directory is put on sys.path by a fixture), so
the file collects before they exist and each test fails on its own. No database: the aids read
files and import `meeting_class` for the clip's split, which is arithmetic.
"""

from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
AIDS = REPO / "docs" / "research" / "2027-01-01-vote-links-finish" / "aids"
SECRET = "XYZZY_METHOD"  # a cell of the table's columns no aid may read

MINUTES = """CITY COUNCIL MINUTES
March 3, 2023

A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc.
in the amount of two million three hundred thousand dollars ($2,300,000) for paving
services on 9th Avenue North.

The resolution was read by the City Clerk, whereupon Councilmember Smitherman moved
its adoption which motion was seconded by Councilmember Williams, and upon the roll
being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn
Nays: None

The Council recessed. On the roll being called the members present answered
Ayes: (the roll call was not recorded)

Councilmember Alexander moved to adjourn, which motion was seconded by Councilmember
Williams, and upon the roll being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn
Nays: None
"""

AGENDA = """CITY COUNCIL AGENDA
March 3, 2023

ITEM 12. A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc.
in the amount of $2,300,000 for paving services on 9th Avenue North (Project No. 2023-014).

ITEM 13. A Resolution approving the demolition of the structure at 1200 Pine Street.
"""


def _clip(split: str) -> str:
    from docket.services.pilot_snapshot import meeting_class

    wanted = {"development": ("tuning",), "held": ("held_out", "reserve")}[split]
    return next(c for c in map(str, range(100, 5000)) if meeting_class(c) in wanted)


def _sheet(clip: str) -> str:
    unit = "\n".join("    " + line for line in MINUTES.split("\n")[3:12])
    return (
        "# Blind sheet 2023 development: 3 rows of 1 meeting; built 2027-01-01T00:00:00Z by a test; "
        "conventions sha256 test\n"
        "\n"
        f"## Clip {clip} (2023-03-03)\n"
        "\n"
        "### Row 1\n"
        f"Key: {clip}/0/0123abcd\n"
        "Its tally is index 0: Ayes: Alexander, Smitherman, Williams, O'Quinn Nays: None\n"
        "Asks: which item\n"
        "Unit words (offset 36, 430 characters):\n"
        f"{unit}\n"
        "\n"
        "### Row 2\n"
        f"Key: {clip}/1/89abcdef\n"
        "Its tally is index 1: Ayes: Alexander, Smitherman, Williams, O'Quinn Nays: None\n"
        "Asks: which item\n"
        "Unit words (offset 618, 190 characters):\n"
        "    Councilmember Alexander moved to adjourn, which motion was seconded by Councilmember\n"
        "    Williams, and upon the roll being called, the vote was as follows:\n"
        "Motion:\n"
        "    moved to adjourn\n"
        "\n"
        "### Row 3\n"
        f"Key: {clip}/0/0123abcd\n"
        "Its tally is index 0: Ayes: Alexander, Smitherman, Williams, O'Quinn Nays: None\n"
        "Asks: item 12\n"
        "Unit words (offset 36, 430 characters):\n"
        f"{unit}\n"
        "\n"
        f"### Items of clip {clip}\n"
        "- 12 (Item 12): A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc. "
        "in the amount of $2,300,000 for paving services on 9th Avenue North (Project No. 2023-014).\n"
        "- 13 (Item 13): A Resolution approving the demolition of the structure at 1200 Pine Street.\n"
    )


def _table(clip: str) -> str:
    return (
        "n\tkey\tid\tclip\tmeeting_date\tindex\tasks\tstate\tmethod\titem\n"
        f"1\t{clip}/0/0123abcd\t\t{clip}\t2023-03-03\t0\t\tsuggestion\t{SECRET}\t12\n"
        f"2\t{clip}/1/89abcdef\t\t{clip}\t2023-03-03\t1\t\tunlinked\t{SECRET}\t\n"
        f"3\t{clip}/0/0123abcd\t\t{clip}\t2023-03-03\t0\t12\tsuggestion\t{SECRET}\t12\n"
    )


@pytest.fixture
def run_dir(tmp_path, monkeypatch):
    """A run directory in the layout common.py fixes, with one development meeting; the aids importable."""
    monkeypatch.syspath_prepend(str(AIDS))
    clip = _clip("development")
    run = tmp_path / "run"
    (run / "sheets").mkdir(parents=True)
    (run / "cache" / "minutes").mkdir(parents=True)
    (run / "cache" / "agendas").mkdir(parents=True)
    (run / "sheets" / "2023-development.md").write_text(_sheet(clip), encoding="utf-8")
    (run / "sheets" / "2023-development-rows.tsv").write_text(_table(clip), encoding="utf-8")
    (run / "cache" / "minutes" / f"minutes-{clip}.txt").write_text(MINUTES, encoding="utf-8")
    (run / "cache" / "agendas" / f"{clip}.txt").write_text(AGENDA, encoding="utf-8")
    yield run, clip
    for name in ("common", "view", "items", "mins", "put"):
        sys.modules.pop(name, None)


def _g(run: Path, split: str = "development") -> list[str]:
    return ["--run", str(run), "--year", "2023", "--split", split, "--log", str(run.parent / "scratch" / "calls.log")]


def _aid(name: str, argv: list[str], capsys) -> tuple[int, str, str]:
    module = importlib.import_module(name)
    try:
        code = module.main(list(argv))
    except SystemExit as exc:
        code = exc.code
    out, err = capsys.readouterr()
    return code, out, err


def _put(run: Path, reading: list[str], capsys, rows: str = "1-3", reader: str = "A"):
    return _aid("put", _g(run) + ["--reader", reader, "--batch", "b1", "--rows", rows, *reading], capsys)


GOOD = ["1", "12", "adoption", "agreement with HCL Contracting Inc.\nin the amount",
        "HCL Contracting Inc.\nin the amount of $2,300,000", "the paving contract"]


def _reading_file(run: Path, reader: str = "A") -> Path:
    return run / "readings" / "2023" / "development" / f"{reader}-b1.tsv"


# --- put.py's refusals ---------------------------------------------------------------------


def test_put_refuses_a_minutes_quotation_not_in_the_minutes(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, ["1", "12", "adoption", "words that are nowhere in the minutes",
                                "HCL Contracting Inc.", ""], capsys)
    assert code == 2
    assert "REFUSED: the minutes quotation does not stand in minutes-" in err
    assert not (run / "readings").exists()


def test_put_refuses_an_agenda_quotation_not_in_the_agenda_for_an_item_answer(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, ["1", "12", "adoption", "agreement with HCL Contracting Inc.",
                                "words that are nowhere in the agenda", ""], capsys)
    assert code == 2
    assert "REFUSED: the agenda quotation does not stand in agendas/" in err
    assert not (run / "readings").exists()


def test_put_refuses_an_agenda_quotation_not_in_the_agenda_for_a_none_answer_unless_it_is_the_word_none(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, ["2", "none", "procedural", "moved to adjourn", "not an item's words", "adjourn"], capsys)
    assert code == 2
    assert "REFUSED: the agenda quotation does not stand in agendas/" in err
    code, out, err = _put(run, ["2", "none", "procedural", "moved to adjourn", "none", "adjourn"], capsys)
    assert code == 0, err
    code, out, err = _put(run, ["2", "none", "procedural", "moved to adjourn", "1200 Pine Street", "nearest: 13"], capsys)
    assert code == 0, err


def test_put_refuses_a_role_outside_the_nine(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, GOOD[:2] + ["chair"] + GOOD[3:], capsys)
    assert code == 2
    assert "REFUSED: the role is one of adoption unanimous_consent amend substitute defer reconsider " \
           "consent_block procedural unknown, not 'chair'" in err
    assert not (run / "readings").exists()


def test_put_refuses_a_row_outside_the_batch(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, ["3", "yes", "consent_block", "HCL Contracting", "HCL Contracting", ""], capsys, rows="1-2")
    assert code == 2
    assert "REFUSED: row 3 is not of this batch" in err
    assert not (run / "readings").exists()
    code, out, err = _put(run, GOOD, capsys, rows="1,9")
    assert code == 2
    assert "REFUSED: row 9 of --rows is not in the sheet" in err


def test_put_refuses_an_answer_the_row_does_not_allow(run_dir, capsys):
    run, clip = run_dir
    for n, answer, said in (
        ("1", "yes", "row 1 asks which item: a printed number or none, not 'yes'"),
        ("1", "14", f"row 1: '14' is not a printed number the sheet lists for clip {clip}"),
        ("3", "12", "row 3 asks about item 12: yes or no, not '12'"),
        ("3", "none", "row 3 asks about item 12: yes or no, not 'none'"),
    ):
        code, out, err = _put(run, [n, answer, "adoption", "HCL Contracting Inc.", "HCL Contracting Inc.", ""], capsys)
        assert code == 2, (n, answer)
        assert "REFUSED: " + said in err, (n, answer)
    assert not (run / "readings").exists()


def test_put_refuses_an_empty_or_long_quotation(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, ["1", "12", "adoption", "   ", "HCL Contracting Inc.", ""], capsys)
    assert code == 2 and "REFUSED: the minutes quotation is empty or over 200 characters (0)" in err
    code, out, err = _put(run, ["1", "12", "adoption", "HCL Contracting Inc.", "x" * 201, ""], capsys)
    assert code == 2 and "REFUSED: the agenda quotation is empty or over 200 characters (201)" in err
    assert not (run / "readings").exists()


def test_put_refuses_a_batch_on_which_the_sheet_and_the_table_disagree(run_dir, capsys):
    run, clip = run_dir
    table = run / "sheets" / "2023-development-rows.tsv"
    table.write_text(table.read_text(encoding="utf-8").replace(f"2\t{clip}/1/89abcdef", f"2\t{clip}/1/00000000"),
                     encoding="utf-8")
    code, out, err = _put(run, GOOD, capsys)
    assert code == 2
    assert "REFUSED: the sheet and the table beside it disagree on row 2" in err


def test_put_refuses_a_file_holding_another_batchs_row(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, GOOD, capsys, rows="1-3")
    assert code == 0, err
    code, out, err = _put(run, ["2", "none", "procedural", "moved to adjourn", "none", ""], capsys, rows="2-3")
    assert code == 2
    assert "holds a row that is not of this batch" in err


# --- one accepted reading --------------------------------------------------------------------


def test_put_accepts_a_good_reading_and_writes_one_line_to_the_readers_own_file(run_dir, capsys):
    run, clip = run_dir
    code, out, err = _put(run, GOOD, capsys)
    assert code == 0, err
    assert out == "written: row 1 (1 of 3 read)\n"
    written = sorted(p.relative_to(run).as_posix() for p in run.rglob("*") if p.is_file() and "readings" in p.parts)
    assert written == ["readings/2023/development/A-b1.tsv"]
    lines = _reading_file(run).read_text(encoding="utf-8").split("\n")
    assert lines[0] == "n\tkey\tid\tclip\tmeeting_date\tindex\tanswer\trole\tminutes_quote\tagenda_quote\tnote"
    assert lines[1] == (f"1\t{clip}/0/0123abcd\t\t{clip}\t2023-03-03\t0\t12\tadoption\t"
                        "agreement with HCL Contracting Inc. in the amount\t"
                        "HCL Contracting Inc. in the amount of $2,300,000\tthe paving contract")
    assert lines[2:] == [""]
    # --list shows the row read and the rows not read, and nothing of the table's other columns.
    code, out, err = _put(run, ["--list"], capsys)
    assert code == 0
    assert "1\tclip %s\tindex 0\twhich item\tread: 12 adoption" % clip in out
    assert "2\tclip %s\tindex 1\twhich item\tNOT READ" % clip in out
    assert "3\tclip %s\tindex 0\tasks about item 12\tNOT READ" % clip in out
    assert out.endswith("rows=3 read=1\n")
    # A second reading of the row replaces the first; a reading of another row is added in batch order.
    code, out, err = _put(run, ["3", "yes", "consent_block", "HCL Contracting Inc.", "HCL Contracting Inc.", ""], capsys)
    assert code == 0, err
    code, out, err = _put(run, ["1", "none", "procedural", "moved to adjourn", "none", "again"], capsys)
    assert code == 0, err
    lines = _reading_file(run).read_text(encoding="utf-8").split("\n")
    assert [line.split("\t")[0] for line in lines[1:3]] == ["1", "3"]
    assert lines[1].split("\t")[6:8] == ["none", "procedural"]
    # Every call appended a line to the log, naming put and its own arguments, not the shared ones.
    log = (run.parent / "scratch" / "calls.log").read_text(encoding="utf-8").split("\n")
    assert len([line for line in log if line]) == 4
    assert "\t--reader A --batch b1 --rows 1-3 --list" in log[1]
    assert str(run) not in log[0]


def test_put_never_prints_or_writes_a_cell_of_the_tables_other_columns(run_dir, capsys):
    run, _ = run_dir
    seen = ""
    for reading in (GOOD, ["--list"], ["9", "12", "adoption", "x", "y", ""]):
        code, out, err = _put(run, reading, capsys)
        seen += out + err
    assert SECRET not in seen
    assert SECRET not in _reading_file(run).read_text(encoding="utf-8")
    assert "suggestion" not in seen and "unlinked" not in seen


def test_a_reader_b_writes_its_own_file_and_not_a(run_dir, capsys):
    run, _ = run_dir
    code, out, err = _put(run, GOOD, capsys, reader="B")
    assert code == 0, err
    assert _reading_file(run, "B").is_file() and not _reading_file(run, "A").exists()


# --- what every aid refuses ------------------------------------------------------------------


def test_every_aid_refuses_a_clip_not_in_the_sheet(run_dir, capsys):
    run, clip = run_dir
    other = str(int(clip) + 1)
    for name, argv in (("mins", [other, "--tallies"]), ("items", [other]), ("view", ["--rows-of", other])):
        code, out, err = _aid(name, _g(run) + argv, capsys)
        assert code == 2, name
        assert f"REFUSED: clip {other} has no row in the sheet of 2023 development" in err, name
        assert out == ""


def test_an_aid_refuses_a_sheet_holding_a_meeting_of_the_other_split(run_dir, capsys):
    run, clip = run_dir
    held = _clip("held")
    sheet = run / "sheets" / "2023-development.md"
    sheet.write_text(sheet.read_text(encoding="utf-8").replace(clip, held), encoding="utf-8")
    code, out, err = _aid("items", _g(run) + [held], capsys)
    assert code == 2
    assert f"REFUSED: the sheet holds clip {held}, which is not a development meeting" in err
    assert not (run.parent / "scratch" / "calls.log").exists()


def test_an_aid_refuses_a_log_under_the_run_directorys_data(run_dir, capsys):
    run, clip = run_dir
    argv = ["--run", str(run), "--year", "2023", "--split", "development", "--log", str(run / "sheets" / "x.log"), clip]
    code, out, err = _aid("items", argv, capsys)
    assert code == 2
    assert "REFUSED: the log is under RUN/sheets" in err


# --- view.py, items.py and mins.py on the tiny sheet -----------------------------------------


def test_view_prints_whole_rows_under_their_meeting_and_names_the_rows_not_shown(run_dir, capsys):
    run, clip = run_dir
    code, out, err = _aid("view", _g(run) + ["2", "1", "--most", "100"], capsys)
    assert code == 0, err
    assert out.startswith(f"## Clip {clip} (2023-03-03)\n### Row 2\nKey: {clip}/1/89abcdef\n")
    assert "Motion:\n    moved to adjourn\n" in out
    assert "### Row 1" not in out
    assert out.rstrip().endswith("NOT SHOWN, over 100 characters in one call; ask for them in another call: 1")
    code, out, err = _aid("view", _g(run) + ["--rows-of", clip], capsys)
    assert out == "1 2 3\n"
    code, out, err = _aid("view", _g(run) + ["4"], capsys)
    assert code == 2 and "REFUSED: row 4 is not in the sheet" in err


def test_the_aids_open_a_sheet_named_rather_than_dated_such_as_the_consent_sample(run_dir, capsys):
    """M5, first part: `--year` is a four-digit year or the name of a sample sheet (`consent-sample`), and
    the readings of a named sheet go under RUN/readings/<name>/<split>/."""
    run, clip = run_dir
    for name in ("2023-development.md", "2023-development-rows.tsv"):
        shutil.copy(run / "sheets" / name, run / "sheets" / name.replace("2023", "consent-sample"))
    g = ["--run", str(run), "--year", "consent-sample", "--split", "development", "--log", str(run.parent / "scratch" / "calls.log")]
    code, out, err = _aid("view", [*g, "--rows-of", clip], capsys)
    assert code == 0, err
    assert out == "1 2 3\n"
    code, out, err = _aid("put", [*g, "--reader", "A", "--batch", "s1", "--rows", "3", "--list"], capsys)
    assert code == 0 and "asks about item 12" in out and "NOT READ" in out
    code, out, err = _aid("put", [*g, "--reader", "A", "--batch", "s1", "--rows", "3", "3", "yes", "consent_block",
                                  "agreement with HCL Contracting Inc.\nin the amount", "HCL Contracting Inc.", "consent"], capsys)
    assert code == 0, err
    written = (run / "readings" / "consent-sample" / "development" / "A-s1.tsv").read_text(encoding="utf-8").splitlines()
    assert written[1].startswith(f"3\t{clip}/0/0123abcd\t\t{clip}\t2023-03-03\t0\tyes\tconsent_block\t")
    # A year that is neither four digits nor such a name is refused before anything is read.
    bad = ["--run", str(run), "--year", "Consent Sample", "--split", "development", "--log", str(run.parent / "scratch" / "calls.log")]
    code, out, err = _aid("view", [*bad, "1"], capsys)
    assert code == 2 and "a four-digit year" in err


def test_items_lists_the_sheets_items_and_finds_words_at_a_word_start(run_dir, capsys):
    run, clip = run_dir
    code, out, err = _aid("items", _g(run) + [clip], capsys)
    assert out.split("\n")[0] == f"Items of clip {clip}: 2"
    assert all(len(line) <= 170 for line in out.split("\n"))
    assert "(Project No. 2023-014)" not in out
    code, out, err = _aid("items", _g(run) + [clip, "--full"], capsys)
    assert "9th Avenue North (Project No. 2023-014).\n" in out
    code, out, err = _aid("items", _g(run) + [clip, "pine", "street"], capsys)
    assert "- 13 (Item 13)" in out and "- 12 (Item 12)" not in out
    assert "1 of 2 items hold every word" in out
    code, out, err = _aid("items", _g(run) + [clip, "ine"], capsys)
    assert "0 of 2 items hold every word" in out


def test_mins_numbers_the_tallies_as_the_sheet_does_and_places_a_pattern_between_them(run_dir, capsys):
    run, clip = run_dir
    code, out, err = _aid("mins", _g(run) + [clip, "--tallies"], capsys)
    assert code == 0, err
    assert f"minutes-{clip}.txt: {len(MINUTES)} characters, 2 tallies of the index, 1 `Ayes:` labels that are no tally of the index" in out
    assert "--- tally 0 at " in out and "--- tally 1 at " in out and "--- tally 2" not in out
    assert "--- no tally of the index: an `Ayes:` label at " in out
    # A space in the pattern stands for any white space: the second place breaks over a line end.
    code, out, err = _aid("mins", _g(run) + [clip, "seconded by Councilmember Williams"], capsys)
    assert "2 places" in out and "(before tally 0)" in out and "(after tally 0, before tally 1)" in out
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda", "Pine Street"], capsys)
    assert out.startswith(f"agendas/{clip}.txt: {len(AGENDA)} characters\n1 places\n")
    code, out, err = _aid("mins", _g(run) + [clip, "--at", "0", "20"], capsys)
    assert "--- 0 (before tally 0)\nCITY COUNCIL MINUTES" in out


# --- M5, tooling: an item with no words in the agenda's text (the stored items beside the agendas) ----


STORED_ITEMS = """ITEM 12
Item 12. A Resolution authorizing the Mayor to execute an agreement
A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc. in the amount of $2,300,000 for paving services on 9th Avenue North (Project No. 2023-014).

ITEM 13
Item 13. A Resolution approving the demolition of the structure at 1200 Pine Street.

ITEM 14
Addendum. A Resolution approving a lease of the Lyric Theatre to Lyric Fine Arts Inc.
"""


def _with_stored_items(run: Path, clip: str) -> None:
    """The stored items' file beside the agendas, RUN/cache/agendas-from-items/<clip>.txt, as `scripts/vote_rulings.py`
    writes it (one block per printed number: `ITEM <N>`, the title, the description), and item 14, an addendum whose
    words are not in the agenda's text, added to the sheet's items."""
    (run / "cache" / "agendas-from-items").mkdir()
    (run / "cache" / "agendas-from-items" / f"{clip}.txt").write_text(STORED_ITEMS, encoding="utf-8")
    sheet = run / "sheets" / "2023-development.md"
    sheet.write_text(sheet.read_text(encoding="utf-8")
                     + "- 14 (Addendum): A Resolution approving a lease of the Lyric Theatre to Lyric Fine Arts Inc.\n",
                     encoding="utf-8")


def test_mins_agenda_searches_the_stored_items_after_the_agendas_text_and_says_which(run_dir, capsys):
    run, clip = run_dir
    _with_stored_items(run, clip)
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda", "Lyric Theatre"], capsys)
    assert code == 0, err
    assert out.startswith(f"agendas/{clip}.txt: {len(AGENDA)} characters\n0 places\n")
    assert f"agendas-from-items/{clip}.txt (the stored items): {len(STORED_ITEMS)} characters\n1 places\n" in out
    assert "Lyric Fine Arts Inc." in out
    # A pattern in both is found in both, the agenda's text first.
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda", "Pine Street"], capsys)
    assert out.index(f"agendas/{clip}.txt") < out.index("1 places") < out.index(f"agendas-from-items/{clip}.txt") < out.rindex("1 places")
    # --agenda-at prints both texts from the offset, each under its label.
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda-at", "0", "19"], capsys)
    assert code == 0, err
    assert f"agendas/{clip}.txt: {len(AGENDA)} characters\n--- 0\nCITY COUNCIL AGENDA\n" in out
    assert f"agendas-from-items/{clip}.txt (the stored items): {len(STORED_ITEMS)} characters\n--- 0\nITEM 12\nItem 12. A" in out
    # With no cached agenda (39 clips have no agenda link), the stored items alone are searched, and the call says so.
    (run / "cache" / "agendas" / f"{clip}.txt").unlink()
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda", "Lyric Theatre"], capsys)
    assert code == 0, err
    assert out.startswith(f"agendas/{clip}.txt: not cached\n")
    assert f"agendas-from-items/{clip}.txt (the stored items): {len(STORED_ITEMS)} characters\n1 places\n" in out
    # With neither, the call is refused.
    (run / "cache" / "agendas-from-items" / f"{clip}.txt").unlink()
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda", "Lyric Theatre"], capsys)
    assert code == 2
    assert f"REFUSED: no agenda text cached for clip {clip} and no agendas-from-items/{clip}.txt" in err


def test_mins_agenda_without_the_stored_items_file_reads_as_before_and_says_the_file_is_not_there(run_dir, capsys):
    run, clip = run_dir
    code, out, err = _aid("mins", _g(run) + [clip, "--agenda", "Pine Street"], capsys)
    assert code == 0, err
    assert out.startswith(f"agendas/{clip}.txt: {len(AGENDA)} characters\n1 places\n")
    assert out.rstrip().endswith(f"agendas-from-items/{clip}.txt (the stored items): none")


def test_put_accepts_an_agenda_quotation_from_the_stored_items_when_the_note_says_item_not_in_agenda_text(run_dir, capsys):
    run, clip = run_dir
    _with_stored_items(run, clip)
    reading = ["1", "14", "adoption", "agreement with HCL Contracting Inc.", "lease of the Lyric Theatre to Lyric Fine Arts Inc."]
    # Found in the stored items and not in the agenda's text: the note must say so (conventions, item 9).
    code, out, err = _put(run, reading + ["addendum"], capsys)
    assert code == 2
    assert (f"REFUSED: the agenda quotation stands in agendas-from-items/{clip}.txt (the stored items) and not in the "
            f"agenda's text (agendas/{clip}.txt): the note says `item not in agenda text` (conventions, item 9)") in err
    assert not (run / "readings").exists()
    code, out, err = _put(run, reading + ["addendum; item not in agenda text"], capsys)
    assert code == 0, err
    assert out == "written: row 1 (1 of 3 read)\n"
    assert _reading_file(run).read_text(encoding="utf-8").splitlines()[1].endswith(
        "\tlease of the Lyric Theatre to Lyric Fine Arts Inc.\taddendum; item not in agenda text")
    # In neither: refused, naming both files.
    code, out, err = _put(run, ["1", "14", "adoption", "agreement with HCL Contracting Inc.", "words in neither",
                                "item not in agenda text"], capsys)
    assert code == 2
    assert (f"REFUSED: the agenda quotation does not stand in agendas/{clip}.txt as typed, nor in "
            f"agendas-from-items/{clip}.txt") in err
    # In the agenda's text: accepted as before, no note needed.
    code, out, err = _put(run, GOOD, capsys)
    assert code == 0, err
    # With no cached agenda, the stored items alone are the source, and the note is still owed.
    (run / "cache" / "agendas" / f"{clip}.txt").unlink()
    code, out, err = _put(run, ["2", "none", "procedural", "moved to adjourn", "1200 Pine Street",
                                "nearest: 13; item not in agenda text"], capsys)
    assert code == 0, err
    code, out, err = _put(run, GOOD, capsys)
    assert code == 2
    assert (f"REFUSED: the agenda quotation stands in agendas-from-items/{clip}.txt (the stored items) and not in the "
            f"agenda's text (agendas/{clip}.txt, not cached): the note says `item not in agenda text`") in err
    code, out, err = _put(run, ["1", "12", "adoption", "agreement with HCL Contracting Inc.", "words in neither",
                                "item not in agenda text"], capsys)
    assert code == 2
    assert (f"REFUSED: the agenda quotation does not stand in agendas-from-items/{clip}.txt as typed "
            f"(agendas/{clip}.txt is not cached)") in err
    # With neither file, a reading that needs the agenda's words is refused; the word none needs no source.
    (run / "cache" / "agendas-from-items" / f"{clip}.txt").unlink()
    code, out, err = _put(run, GOOD, capsys)
    assert code == 2 and f"REFUSED: no agenda text cached for clip {clip} and no agendas-from-items/{clip}.txt" in err
    code, out, err = _put(run, ["2", "none", "procedural", "moved to adjourn", "none", "adjourn"], capsys)
    assert code == 0, err
