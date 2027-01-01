"""The operator's runbook of the backfill of each stored Birmingham minutes vote's own passage,
`docs/runbooks/birmingham-vote-passages.md` (plan `birmingham-vote-passages`, M4), and its undo
statement, `docs/runbooks/birmingham-vote-passages-undo.sql`.

The runbook is what the operator types from. The first test takes every line of it that runs a
script, from the file, and runs each in the runbook's order with the runbook's flags and the
test's own city, cache, directory, year and figure in place of the runbook's, in a session that may
not write for every line but the writing one; so a line the runbook gains or changes is a line a
test runs or a test that fails. The undo is read from the committed file and run on the save file
the apply wrote, as the runbook's `psql -f` line runs it. The fetch line is held to its shape and
not run: it asks the city for its minutes.

The city, the seeded meeting (the pilot's fixture for clip 478, 2010-08-24, seven votes) and the
helpers are `tests/services/test_minutes_reread_passages.py`'s. Every row is deleted after; no
test makes a network request. Runs in the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path

import psycopg2.errors
import pytest

from docket.db import db_cursor
from tests.services.test_minutes_reread_passages import (  # noqa: F401  (seeded is a fixture)
    CLIP,
    NINE_COLUMNS,
    ON,
    ROLES_478,
    SLUG,
    _cache,
    _checksum,
    _rows,
    _script_main,
    _seed,
    _text,
    seeded,
)

REPO = Path(__file__).resolve().parents[2]
RUNBOOK = REPO / "docs/runbooks/birmingham-vote-passages.md"
UNDO_FILE = REPO / "docs/runbooks/birmingham-vote-passages-undo.sql"
RUNBOOK_COMMAND = "    venv/bin/python scripts/"
READ_ONLY = "-c default_transaction_read_only=on"

CHECK_LINE = ["hide_heading_links.py", "check", "--city", "birmingham"]
FETCH_LINE = ["reread_minutes_votes.py", "fetch", "--city", "birmingham", "--cache", "$CACHE", "--delay", "2.0",
              "$(sed", "s/^/--clip /", "$RUN/clips.txt)"]
PASSAGES = ["reread_minutes_votes.py", "passages", "--city", "birmingham", "--cache", "$CACHE", "--year", "<Y>"]
DRY_RUN_LINE = [*PASSAGES, "--out", "$RUN/plan-<Y>.json", "--figures", "$RUN/figures-<Y>.txt"]
APPLY_LINE = [*PASSAGES, "--apply", "--save", "$RUN/saved-<Y>.json", "--expect", "<N>",
              "--figures", "$RUN/apply-<Y>.txt"]
SECOND_RUN_LINE = [*PASSAGES, "--out", "$RUN/plan-<Y>-after.json", "--figures", "$RUN/figures-<Y>-after.txt"]
RUNBOOK_LINES = [
    CHECK_LINE,                      # step 1, before the deploy
    FETCH_LINE,                      # step 3
    DRY_RUN_LINE,                    # step 4
    APPLY_LINE, SECOND_RUN_LINE,     # step 5
    CHECK_LINE,                      # step 6
]


def _runbook_lines() -> list[list[str]]:
    """Every line of the runbook that runs a script, in the file's order, split as a shell splits it."""
    return [shlex.split(line[len(RUNBOOK_COMMAND):]) for line in RUNBOOK.read_text().splitlines()
            if line.startswith(RUNBOOK_COMMAND)]


def _undo_statement() -> str:
    """The one UPDATE of the undo file, with the rows' place ready for a driver parameter."""
    lines = [line for line in UNDO_FILE.read_text().splitlines() if line.strip() and not line.startswith(("\\", "--"))]
    statement = " ".join(lines)
    assert statement.count(";") == 1 and statement.startswith("UPDATE votes v SET passage = s.passage")
    assert ":'rows'::json" in statement
    return statement.replace(":'rows'::json", "%s::json")


def _undo(save_path: Path) -> int:
    rows = [vote for meeting in json.loads(save_path.read_text())["meetings"] for vote in meeting["votes"]]
    with db_cursor() as cur:
        cur.execute(_undo_statement(), (json.dumps(rows),))
        return cur.rowcount


def test_the_runbooks_command_lines_run_as_written(seeded, tmp_path, capsys, monkeypatch):  # noqa: F811
    """The runbook's lines, read from the runbook: the check before, the dry run, the apply (refused
    by the database while `PGOPTIONS` is set, then written), the second run with nothing to write,
    the check after, and then the undo from the save file, after which the dry run shows the rows
    to write once more and the undo a second time changes nothing."""
    from scripts.hide_heading_links import main as check_main

    main = _script_main()
    lines = _runbook_lines()
    assert lines == RUNBOOK_LINES
    text = _text()
    ids = _seed(seeded, CLIP, text, on=ON)
    cache = _cache(tmp_path, {CLIP: text})
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    figures: dict[str, str] = {"<Y>": str(ON.year)}

    def argv(tokens: list[str]) -> list[str]:
        """A line of the runbook with the test's city, cache, directory, year and figure in place of its own."""
        swaps = {"birmingham": SLUG, "$CACHE": str(cache), **figures}
        swapped = [swaps.get(token, token) for token in tokens[1:]]
        swapped = [token.replace("$RUN", str(run_dir)).replace("<Y>", figures["<Y>"]) for token in swapped]
        assert not any("<" in token or "$" in token for token in swapped), swapped
        return swapped

    def run(tokens: list[str]) -> tuple[int, list[str]]:
        """One line in the session the runbook gives it: `PGOPTIONS` unset for the line that writes."""
        if "--apply" in tokens:
            monkeypatch.delenv("PGOPTIONS")
        status = (check_main if tokens[0] == "hide_heading_links.py" else main)(argv(tokens))
        monkeypatch.setenv("PGOPTIONS", READ_ONLY)
        return status, capsys.readouterr().out.splitlines()

    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction), db_cursor() as cur:
        cur.execute("UPDATE votes SET yeas = yeas")
    before = _checksum()
    check_before, fetch, dry_run, apply, second_run, check_after = lines

    # Step 1: the check reads the city's votes and finds no fault; its lines are kept for step 6.
    status, checked = run(check_before)
    assert status == 0 and checked[0] == f"city={SLUG} votes=7" and checked[-1] == "check: ok"
    assert any(line.startswith("linked=") for line in checked)

    # Step 3: the fetch asks the city for its minutes, so it is held to its shape and not run here.
    assert fetch == FETCH_LINE

    # Step 4: the dry run prints the year's line and writes the plan and the figures, nothing else.
    status, out = run(dry_run)
    assert status == 0 and out[-1] == "nothing written"
    assert out[0].startswith(f"year={ON.year} meetings=1 read=1 votes=7 paired=7 to write=7 same=0 ")
    assert out[1].startswith("all meetings=1 ") and out[2].startswith("not read: ") and out[3].startswith("roles: ")
    assert (run_dir / f"plan-{ON.year}.json").exists()
    assert (run_dir / f"figures-{ON.year}.txt").read_text().splitlines() == out
    assert _checksum() == before
    figures["<N>"] = out[0].split(" to write=")[1].split(" ")[0]
    assert figures["<N>"] == "7"

    # Step 5: the writing line with PGOPTIONS still set saves the rows and is then refused by the
    # database at its first statement, having written nothing; the runbook says to name another
    # save file, the one made recording no write. Then the writing line, and the second run.
    save_path = run_dir / f"saved-{ON.year}.json"
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        main(argv(apply))
    capsys.readouterr()
    assert save_path.exists() and _checksum() == before
    saved_under_read_only = json.loads(save_path.read_text())
    assert [vote["id"] for meeting in saved_under_read_only["meetings"] for vote in meeting["votes"]] == ids
    save_path.unlink()
    status, out = run(apply)
    assert status == 0 and out[0].startswith(f"year={ON.year} meetings=1 read=1 votes=7 paired=7 to write=7 same=0 ")
    assert out[-1] == f"written=7 refused=0 saved={save_path}"
    assert (run_dir / f"apply-{ON.year}.txt").read_text().splitlines() == out
    rows = _rows(ids)
    assert [row["vote_role"] for row in rows] == ROLES_478
    assert [row["unit_vote_id"] for row in rows] == [None, ids[0], None, None, None, None, ids[5]]
    assert all(row["passage"] and row["passage_reader"] for row in rows)
    written = _checksum()
    status, out = run(second_run)
    assert status == 0 and out[-1] == "nothing written"
    assert out[0].startswith(f"year={ON.year} meetings=1 read=1 votes=7 paired=7 to write=0 same=7 ")
    assert (run_dir / f"plan-{ON.year}-after.json").exists() and _checksum() == written

    # Step 6: the check reads as before the apply; no link changed.
    assert run(check_after) == (0, checked)

    # The undo, from the save file: the nine columns back as they stood, then the dry run shows the
    # rows to write once more, and the undo a second time changes nothing.
    monkeypatch.delenv("PGOPTIONS")
    assert _undo(save_path) == 7
    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    assert _checksum() == before
    assert all(row[column] is None for row in _rows(ids) for column in NINE_COLUMNS)
    status, out = run(dry_run)
    assert status == 0 and out[0].startswith(f"year={ON.year} meetings=1 read=1 votes=7 paired=7 to write=7 same=0 ")
    monkeypatch.delenv("PGOPTIONS")
    assert _undo(save_path) == 0
    assert _checksum() == before


def test_the_undo_is_one_statement_that_the_runbook_shows_in_full():
    """The undo file holds the `\\set` of the rows and one UPDATE of the nine columns, and the
    runbook quotes that statement word for word beside the line that runs the file."""
    lines = [line for line in UNDO_FILE.read_text().splitlines() if line.strip() and not line.startswith("--")]
    assert lines[0].startswith("\\set rows `jq -c '[.meetings[].votes[]]' :'save'`")
    statement = " ".join(lines[1:])
    assert statement.count(";") == 1 and statement.endswith(";")
    for column in NINE_COLUMNS:
        assert f"{column} = s.{column}" in statement, column
    assert "FROM json_populate_recordset(NULL::votes, :'rows'::json) AS s" in statement
    assert "WHERE v.id = s.id AND v.meeting_id = s.meeting_id AND v.passage_reader IS DISTINCT FROM s.passage_reader" in statement
    runbook = RUNBOOK.read_text()
    assert f'psql "$DATABASE_URL" -v save="$RUN/saved-<Y>.json" -f {UNDO_FILE.relative_to(REPO)}' in runbook
    assert statement in runbook.replace("\n    ", " ")
