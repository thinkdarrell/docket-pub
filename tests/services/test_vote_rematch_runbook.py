"""The operator's runbook of the rematch of each stored Birmingham minutes vote against its meeting's
agenda items, `docs/runbooks/birmingham-vote-rematch.md` (plan `birmingham-vote-rematch`, M4; its step 8, the
items whose documents say why no vote was taken, M6), and its two undo statements,
`docs/runbooks/birmingham-vote-rematch-undo.sql` and `docs/runbooks/birmingham-vote-rematch-no-vote-undo.sql`.

The runbook is what the operator types from. The first test takes every line of it that runs a
script, from the file, and runs each in the runbook's order with the runbook's flags and the
test's own city, cache, directory, year and figure in place of the runbook's, in a session that may
not write for every line but the two that write (the apply, and the matching run by hand the
morning after); so a line the runbook gains or changes is a line a test runs or a test that fails.
The hold file is written by the runbook's own `printf` line. Each undo is read from its committed
file and run on the save file its apply wrote, as the runbook's `psql -f` line runs it, on the database as the
migrations build it (056 admits `rematch_undo` and adds `agenda_items.no_vote_reason`).

Step 8's lines run on the made-up meeting of `tests/support/no_vote_meeting.py`, seeded by
`tests/services/test_no_vote_items.py`, the others on clip 980.

The city, the seeded meeting (clip 980 of 2016, the matcher's tuning fixture, its votes stored as the
backfill stores them) and the helpers are `tests/services/test_vote_passage_rematch.py`'s. Every row
is deleted after; no test makes a network request. Runs in the services tier (DATABASE_URL names
docket_test_*).
"""

from __future__ import annotations

import json
import os
import runpy
import shlex
import subprocess
from pathlib import Path

import psycopg2.errors
import pytest

from docket.db import db_cursor
from tests.services.test_no_vote_items import SLUG as NO_VOTE_SLUG
from tests.services.test_no_vote_items import VALUES, _marked
from tests.services.test_no_vote_items import seeded as no_vote_seeded  # noqa: F401  (a fixture)
from tests.services.test_vote_passage_rematch import (  # noqa: F401  (seeded is a fixture)
    CASE_ITEM,
    CASE_VOTE,
    CONSENT_VOTE,
    OTHER_ITEM,
    SLUG,
    _link_count,
    _links_of,
    seeded,
)

REPO = Path(__file__).resolve().parents[2]
RUNBOOK = REPO / "docs/runbooks/birmingham-vote-rematch.md"
UNDO_FILE = REPO / "docs/runbooks/birmingham-vote-rematch-undo.sql"
NO_VOTE_UNDO_FILE = REPO / "docs/runbooks/birmingham-vote-rematch-no-vote-undo.sql"
RUNBOOK_COMMAND = "    venv/bin/python scripts/"
HOLD_FILE_LINE = "    printf "
READ_ONLY = "-c default_transaction_read_only=on"
# The ten twin clips the runbook's printf line writes (docs/research/2027-01-01-vote-links-finish/twins.md).
TWIN_CLIPS = ["453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"]

CHECK_LINE = ["hide_heading_links.py", "check", "--city", "birmingham", "--by-year"]
REMATCH = ["rematch_vote_passages.py", "--city", "birmingham"]
DRY_RUN_LINE = [*REMATCH, "--cache", "$CACHE", "--year", "<Y>", "--hold-clips", "$RUN/hold-clips.txt",
                "--out", "$RUN/plan-<Y>.json", "--queue", "$RUN/queue", "--figures", "$RUN/figures-<Y>.txt"]
APPLY_LINE = [*REMATCH, "--plan", "$RUN/plan-<Y>.json", "--apply", "--save", "$RUN/saved-<Y>.json",
              "--expect", "<N>"]
SECOND_RUN_LINE = [*REMATCH, "--plan", "$RUN/plan-<Y>.json", "--apply", "--save", "$RUN/saved-<Y>-again.json",
                   "--expect", "<N>"]
AFTER_LINE = [*REMATCH, "--cache", "$CACHE", "--year", "<Y>", "--hold-clips", "$RUN/hold-clips.txt",
              "--out", "$RUN/plan-<Y>-after.json", "--queue", "$RUN/queue-after",
              "--figures", "$RUN/figures-<Y>-after.txt"]
MATCHING_LINE = ["run_vote_matching.py"]
RUNBOOK_LINES = [
    CHECK_LINE,                                   # step 1, before the deploy
    DRY_RUN_LINE,                                 # step 3
    APPLY_LINE, SECOND_RUN_LINE, AFTER_LINE,      # step 4
    CHECK_LINE,                                   # step 5
    MATCHING_LINE, CHECK_LINE,                    # step 6, the morning after
]
NO_VOTE = ["mark_no_vote_items.py"]
FETCH_LINE = ["match_agenda_text.py", "fetch", "--city", "birmingham", "--since", "2024-01-01", "--until", "2026-12-31",
              "--cache", "$AGENDAS"]
LIST_LINE = [*NO_VOTE, "list", "--city", "birmingham", "--year", "<Y>", "--cache", "$CACHE", "--agendas", "$AGENDAS",
             "--hold-clips", "$RUN/hold-clips.txt", "--out", "$RUN/no-vote-<Y>.json"]
MARK_LINE = [*NO_VOTE, "apply", "--city", "birmingham", "--year", "<Y>", "--list", "$RUN/no-vote-<Y>.json",
             "--expect", "<M>", "--save", "$RUN/no-vote-saved-<Y>.json"]
MARK_AGAIN_LINE = [*MARK_LINE[:-1], "$RUN/no-vote-saved-<Y>-again.json", "--yes"]
NO_VOTE_CHECK_LINE = [*NO_VOTE, "check", "--city", "birmingham"]
NO_VOTE_LINES = [
    FETCH_LINE, LIST_LINE,                        # step 8, the agendas and the list
    MARK_LINE,                                    # the dry run
    [*MARK_LINE, "--yes"], MARK_AGAIN_LINE,       # the write and the second run
    NO_VOTE_CHECK_LINE,
]
YEAR_980 = "2016"
NEW_LINK_980 = "12"      # the dry run's new_link for the seeded meeting: vote 1, seven amount and four text votes
ROWS_980 = 12            # the rows the apply writes, one a vote
DAILY_980 = 68           # the links the daily matcher gives the consent vote the rematch leaves: its marked items, one pair hidden
# The queue lines of the seeded year: 1 no_item_suggestion, 5 unlinked, 1 contradicted, and the consent vote's 74 items one by one.
QUEUE_980 = 81


def _runbook_lines() -> list[list[str]]:
    """Every line of the runbook that runs a script, in the file's order, split as a shell splits it."""
    return [shlex.split(line[len(RUNBOOK_COMMAND):]) for line in RUNBOOK.read_text().splitlines()
            if line.startswith(RUNBOOK_COMMAND)]


def _hold_file_line() -> str:
    """The one line of the runbook that writes the hold file."""
    (line,) = [line.strip() for line in RUNBOOK.read_text().splitlines()
               if line.startswith(HOLD_FILE_LINE) and line.rstrip().endswith('> "$RUN/hold-clips.txt"')]
    return line


def _undo_statement(path: Path = UNDO_FILE) -> str:
    """The one UPDATE of an undo file, with the rows' place ready for a driver parameter."""
    lines = [line for line in path.read_text().splitlines() if line.strip() and not line.startswith(("\\", "--"))]
    statement = " ".join(lines)
    assert statement.count(";") == 1 and statement.startswith("UPDATE ")
    assert ":'rows'::json" in statement
    return statement.replace(":'rows'::json", "%s::json")


def _undo(save_path: Path, path: Path = UNDO_FILE) -> int:
    rows = json.loads(save_path.read_text())["rows"]
    with db_cursor() as cur:
        cur.execute(_undo_statement(path), (json.dumps(rows),))
        return cur.rowcount


def _active_rows(save_path: Path) -> list[dict]:
    rows = json.loads(save_path.read_text())["rows"]
    with db_cursor() as cur:
        cur.execute(
            """SELECT vote_id, agenda_item_id, is_active, is_manual, deactivated_reason
                 FROM vote_agenda_items WHERE (vote_id, agenda_item_id) IN %s ORDER BY vote_id, agenda_item_id""",
            (tuple((row["vote_id"], row["agenda_item_id"]) for row in rows),),
        )
        return [dict(row) for row in cur.fetchall()]


def test_the_runbooks_command_lines_run_as_written(seeded, tmp_path, capsys, monkeypatch):  # noqa: F811
    """The runbook's lines, read from the runbook: the check before, the hold file, the dry run, the
    apply (refused by the database while `PGOPTIONS` is set, then written), the second run with
    nothing to do, the dry run after with nothing new, the check after, the matching by hand and the
    check again, and then the undo from the save file: every row but the one locked as manual meanwhile,
    after which the dry run lists the votes whose every pair is now hidden `unlinked hidden_pair` and the
    undo a second time changes nothing."""
    from scripts.hide_heading_links import main as check_main
    from scripts.rematch_vote_passages import main, read_hold_clips

    s = seeded
    lines = _runbook_lines()
    assert lines == RUNBOOK_LINES + NO_VOTE_LINES
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    figures: dict[str, str] = {"<Y>": YEAR_980}

    def argv(tokens: list[str]) -> list[str]:
        """A line of the runbook with the test's city, cache, directory, year and figure in place of its own."""
        swaps = {"birmingham": SLUG, "$CACHE": str(s["cache"]), **figures}
        swapped = [swaps.get(token, token) for token in tokens[1:]]
        swapped = [token.replace("$RUN", str(run_dir)).replace("<Y>", figures["<Y>"]) for token in swapped]
        assert not any("<" in token or "$" in token for token in swapped), swapped
        return swapped

    def run(tokens: list[str], *, writes: bool = False) -> tuple[int, list[str]]:
        """One line in the session the runbook gives it: `PGOPTIONS` unset for a line that writes."""
        if writes:
            monkeypatch.delenv("PGOPTIONS")
        if tokens == MATCHING_LINE:
            runpy.run_path(str(REPO / "scripts" / tokens[0]), run_name="__main__")
            status = 0
        else:
            status = (check_main if tokens[0] == "hide_heading_links.py" else main)(argv(tokens))
        monkeypatch.setenv("PGOPTIONS", READ_ONLY)
        return status, capsys.readouterr().out.splitlines()

    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction), db_cursor() as cur:
        cur.execute("UPDATE votes SET yeas = yeas")
    before = _link_count()
    check_before, dry_run, apply, second_run, after, check_after, matching, check_morning = RUNBOOK_LINES

    # Step 1: the check reads the city's votes and finds no fault; its lines are kept for step 5.
    status, checked = run(check_before)
    assert status == 0 and checked[0] == f"city={SLUG} votes=26" and checked[-1] == "check: ok"
    assert "linked=2 (7.7%)" in checked
    assert any(line.startswith(f"{YEAR_980}: votes=23 linked=2 ") for line in checked)

    # Step 3: the hold file, written by the runbook's own line, then the dry run: the year's line, the
    # total, the plan, the queue and the figures, nothing else.
    subprocess.run(["bash", "-c", _hold_file_line()], check=True, env={**os.environ, "RUN": str(run_dir)})
    assert read_hold_clips(run_dir / "hold-clips.txt") == TWIN_CLIPS
    status, out = run(dry_run)
    assert status == 0 and out[-1] == "nothing written"
    assert out[0].startswith(f"year={YEAR_980} meetings=1 read=1 votes=22 linked_before=2 no_item_ruled=1 "
                             f"new_link={NEW_LINK_980} (amount=7 case_number=1 text=4) confirmed=1 ")
    assert " held=0 " in out[0] and out[1].startswith("total meetings=1 read=1 votes=22 ")
    assert out[2:5] == [f"plan: {run_dir / f'plan-{YEAR_980}.json'}",
                        f"queue: 1 files in {run_dir / 'queue'} ({QUEUE_980} lines)",
                        f"figures: {run_dir / f'figures-{YEAR_980}.txt'}"]
    assert (run_dir / "queue" / f"queue-{YEAR_980}.jsonl").exists()
    assert (run_dir / f"figures-{YEAR_980}.txt").read_text().splitlines() == out[:2]
    assert _link_count() == before
    figures["<N>"] = out[0].split(" new_link=")[1].split(" ")[0]
    assert figures["<N>"] == NEW_LINK_980

    # Step 4: the writing line with PGOPTIONS still set saves the rows and is then refused by the
    # database at its first locking read, having written nothing; the runbook says to remove the
    # save file it made, which records no write. Then the writing line, the second run with another
    # save file's name, the writing line typed again as it stands, and the dry run after.
    save_path = run_dir / f"saved-{YEAR_980}.json"
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        main(argv(apply))
    capsys.readouterr()
    assert save_path.exists() and _link_count() == before
    assert len(json.loads(save_path.read_text())["rows"]) == ROWS_980
    save_path.unlink()
    status, out = run(apply, writes=True)
    assert status == 0
    assert out[0].startswith(f"year={YEAR_980} meetings=1 read=1 votes=22 linked_before=2 no_item_ruled=1 "
                             f"new_link={NEW_LINK_980} (")
    assert out[-1] == f"written={ROWS_980} votes={NEW_LINK_980} hidden=0 skipped=0 refused=0 saved={save_path}"
    assert _link_count() == before + ROWS_980
    saved = json.loads(save_path.read_text())
    assert (saved["slug"], saved["expect"], len(saved["rows"])) == (SLUG, int(NEW_LINK_980), ROWS_980)
    assert set(saved["rows"][0]) == {"vote_id", "agenda_item_id", "match_method"}
    assert all(row["is_active"] and not row["is_manual"] and row["deactivated_reason"] is None
               for row in _active_rows(save_path))
    status, out = run(second_run)
    assert status == 0 and out[-1] == "nothing to do"
    assert not (run_dir / f"saved-{YEAR_980}-again.json").exists() and _link_count() == before + ROWS_980
    assert main(argv(apply)) == 2
    assert capsys.readouterr().err.rstrip().endswith("exists and is not written over; name a save file that does not exist")
    status, out = run(after)
    assert status == 0 and out[-1] == "nothing written"
    assert out[0].startswith(f"year={YEAR_980} meetings=1 read=1 votes=22 linked_before=14 no_item_ruled=1 "
                             "new_link=0 (amount=0 case_number=0 text=0) confirmed=13 ")
    assert out[3] == f"queue: 1 files in {run_dir / 'queue-after'} ({QUEUE_980} lines)"
    assert (run_dir / f"plan-{YEAR_980}-after.json").exists()
    assert (run_dir / f"figures-{YEAR_980}-after.txt").read_text().splitlines() == out[:2]

    # Step 5: the check after: linked up by the votes written, no fault.
    status, checked_after = run(check_after)
    assert status == 0 and checked_after[-1] == "check: ok"
    assert "linked=14 (53.8%)" in checked_after and "an active link that carries a reason=0" in checked_after
    assert any(line.startswith(f"{YEAR_980}: votes=23 linked=14 ") for line in checked_after)

    # Step 6: the matching run by hand, then the check: the daily matcher moves nothing of the rematch's, and links the
    # one vote here the rematch leaves to it, the consent agenda's (`consent_section` is off, decision `0188`).
    status, out = run(matching, writes=True)
    assert status == 0 and any(line.startswith("Matched across ") for line in out)
    of_the_consent_vote = [link for link in _links_of(s["votes"][CONSENT_VOTE]) if link["is_active"]]
    assert len(of_the_consent_vote) == DAILY_980 and not any(
        link["match_method"].startswith("passage_") for link in of_the_consent_vote)
    assert _link_count() == before + ROWS_980 + DAILY_980
    assert all(row["is_active"] for row in _active_rows(save_path))
    status, morning = run(check_morning)
    assert status == 0 and morning[-1] == "check: ok" and "linked=15 (57.7%)" in morning

    # The undo, from the save file: every saved row but the one the operator locked as manual meanwhile is
    # hidden with the reason migration 056 admits (a link another writer made on one of the votes is not a
    # saved pair and is left), the check is clean, the dry run lists the votes whose every pair is now
    # hidden unlinked hidden_pair, and the undo a second time changes nothing.
    monkeypatch.delenv("PGOPTIONS")
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_manual = TRUE WHERE vote_id = %s AND agenda_item_id = %s",
                    (s["votes"][CASE_VOTE], s["items"][CASE_ITEM]))
        cur.execute("""INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                                     match_confidence, provisional, is_manual, is_active)
                       VALUES (%s, %s, 'explicit', 'text_similarity', 0.75, FALSE, FALSE, TRUE)""",
                    (s["votes"][12], s["items"][OTHER_ITEM]))
    assert _undo(save_path) == ROWS_980 - 1
    rows = _active_rows(save_path)
    assert len(rows) == ROWS_980 and _link_count() == before + ROWS_980 + DAILY_980 + 1
    (kept,) = [row for row in rows if row["is_manual"]]
    assert (kept["vote_id"], kept["is_active"], kept["deactivated_reason"]) == (s["votes"][CASE_VOTE], True, None)
    assert all(not row["is_active"] and row["deactivated_reason"] == "rematch_undo"
               for row in rows if not row["is_manual"])
    assert _undo(save_path) == 0
    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    status, checked_undone = run(check_after)
    assert status == 0 and checked_undone[-1] == "check: ok"
    assert "linked=5 (19.2%)" in checked_undone and "an active link that carries a reason=0" in checked_undone
    status, out = run(dry_run)
    assert status == 0 and out[-1] == "nothing written"
    assert out[0].startswith(f"year={YEAR_980} meetings=1 read=1 votes=22 linked_before=5 no_item_ruled=1 "
                             "new_link=0 (amount=0 case_number=0 text=0) confirmed=3 ")
    # Ten of the eleven votes undone have no active pair left, and join the vote whose only pair was
    # seeded hidden; the fifth keeps the other writer's link and reads contradicted.
    assert " contradicted=2 " in out[0] and " hidden_pair=11" in out[0]
    assert [link["is_manual"] for link in _links_of(s["votes"][CASE_VOTE])] == [True]
    assert sorted((link["match_method"], link["is_active"]) for link in _links_of(s["votes"][12])) == [
        ("passage_text", False), ("text_similarity", True)]


def test_step_8s_command_lines_run_as_written(no_vote_seeded, tmp_path, capsys, monkeypatch):  # noqa: F811
    """Step 8's lines, read from the runbook: the agendas' fetch (the test's city has no meeting in its window, so it
    asks for nothing), the list, the dry run, the write and the second run in the session the runbook unsets
    `PGOPTIONS` for, and the check; then the undo from the save file, which leaves a value another writer set
    and has nothing to change the second time."""
    from scripts.mark_no_vote_items import main as mark_main
    from scripts.match_agenda_text import main as agenda_main

    s = no_vote_seeded
    lines = _runbook_lines()[len(RUNBOOK_LINES):]
    assert lines == NO_VOTE_LINES
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    subprocess.run(["bash", "-c", _hold_file_line()], check=True, env={**os.environ, "RUN": str(run_dir)})
    figures = {"<Y>": "2019"}

    def run(tokens: list[str], *, writes: bool = False) -> tuple[int, list[str]]:
        swaps = {"birmingham": NO_VOTE_SLUG, "$CACHE": str(s["cache"]), "$AGENDAS": str(s["agendas"]), **figures}
        argv = [swaps.get(token, token).replace("$RUN", str(run_dir)).replace("<Y>", "2019") for token in tokens[1:]]
        assert not any("<" in token or "$" in token for token in argv), argv
        if writes:
            monkeypatch.delenv("PGOPTIONS")
        status = (mark_main if tokens[0] == NO_VOTE[0] else agenda_main)(argv)
        monkeypatch.setenv("PGOPTIONS", READ_ONLY)
        return status, capsys.readouterr().out.splitlines()

    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    fetch, listing, dry_run, write, second_run, check = lines
    assert run(fetch) == (0, ["fetched=0 seeded=0 cached=0 skipped=0"])

    # None of the seeded clips is a twin's, so the three meetings of 2019 are read: two with their minutes.
    status, out = run(listing)
    assert status == 0 and out[-1] == "nothing written"
    (would,) = [line for line in out if line.startswith("would mark=")]
    figures["<M>"] = would.removeprefix("would mark=").split(" ")[0]
    assert figures["<M>"] == str(2 * len(VALUES) + 3)
    status, out = run(dry_run)
    assert status == 0 and out[-1] == "nothing written; --yes writes" and _marked() == {}
    status, out = run(write, writes=True)
    save_path = run_dir / "no-vote-saved-2019.json"
    assert status == 0 and out[-1] == f"marked={figures['<M>']} saved={save_path}"
    written = _marked()
    assert len(written) == int(figures["<M>"])
    assert run(second_run, writes=True) == (0, ["nothing to do"]) and _marked() == written
    assert not (run_dir / "no-vote-saved-2019-again.json").exists()
    status, out = run(check)
    assert status == 0 and out[0].endswith(f" with a value={figures['<M>']}") and out[-1] == "check: ok"

    # The undo: one value has been changed by another writer since, and stands.
    monkeypatch.delenv("PGOPTIONS")
    changed = s["items"]["9501"]["deferred"]
    with db_cursor() as cur:
        cur.execute("UPDATE agenda_items SET no_vote_reason = 'held_over' WHERE id = %s", (changed,))
    assert _undo(save_path, NO_VOTE_UNDO_FILE) == len(written) - 1
    assert _marked() == {changed: "held_over"}
    assert _undo(save_path, NO_VOTE_UNDO_FILE) == 0


def test_the_undo_is_one_statement_that_the_runbook_shows_in_full():
    """The undo file holds the `\\set` of the rows and one UPDATE that hides the saved links with the
    reason `rematch_undo` while they are active and not manual, and the runbook quotes that statement
    word for word beside the line that runs the file."""
    lines = [line for line in UNDO_FILE.read_text().splitlines() if line.strip() and not line.startswith("--")]
    assert lines[0] == "\\set rows `jq -c '.rows' :'save'`"
    statement = " ".join(lines[1:])
    assert statement.count(";") == 1 and statement.endswith(";")
    assert statement.startswith("UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'rematch_undo', "
                                "updated_at = NOW() FROM json_populate_recordset(NULL::vote_agenda_items, :'rows'::json) AS s")
    assert statement.endswith("WHERE vai.vote_id = s.vote_id AND vai.agenda_item_id = s.agenda_item_id "
                              "AND vai.is_active AND NOT vai.is_manual;")
    runbook = RUNBOOK.read_text()
    assert f'psql "$DATABASE_URL" -v save="$RUN/saved-<Y>.json" -f {UNDO_FILE.relative_to(REPO)}' in runbook
    assert statement in runbook.replace("\n    ", " ")
    assert "migration 056" in runbook


def test_step_8s_undo_is_one_statement_of_one_column_that_the_runbook_shows_in_full():
    lines = [line for line in NO_VOTE_UNDO_FILE.read_text().splitlines() if line.strip() and not line.startswith("--")]
    assert lines == [
        "\\set rows `jq -c '.rows' :'save'`",
        ("UPDATE agenda_items ai SET no_vote_reason = NULL FROM json_populate_recordset(NULL::agenda_items, "
         ":'rows'::json) AS s WHERE ai.id = s.id AND ai.no_vote_reason = s.no_vote_reason;")]
    runbook = RUNBOOK.read_text()
    assert f'psql "$DATABASE_URL" -v save="$RUN/no-vote-saved-<Y>.json" -f {NO_VOTE_UNDO_FILE.relative_to(REPO)}' in runbook
    assert lines[1] in runbook.replace("\n    ", " ")
