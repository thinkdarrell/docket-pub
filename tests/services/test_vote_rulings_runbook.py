"""The operator's runbook of the vote rulings, `docs/runbooks/birmingham-vote-rulings.md`, and its undo,
`docs/runbooks/birmingham-vote-rulings-undo.sql` (plan `birmingham-vote-rulings`, M-final).

The runbook is what the operator types from. The test takes every command line of it, the indented lines, holds the
list of those that run a script to the five below, and runs each line of steps 1 to 6 through a shell in the runbook's
order, `$F` and `$RUN` set as the runbook sets them, with the test's city, rulings file, interpreter and figure in place
of the runbook's, in a session that may not write for every line but the ones typed with `PGOPTIONS` unset. So a line
the runbook gains or changes is a line the test runs or a test that fails. The undo runs as the runbook's own `psql -f`
line where `jq` is on the machine, and through the statements of the same file where it is not.

The city and the seeded meeting are `tests/services/test_vote_rulings.py`'s. Runs in the services tier (DATABASE_URL
names docket_test_*); no test makes a network request.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from docket.db import db_cursor
from tests.services.test_vote_rulings import (  # noqa: F401  (seeded is a fixture)
    SLUG,
    UNDO_FILE,
    _keys,
    _link,
    _links,
    _mark,
    _Seeded,
    seeded,
    undo,
    vr_seeded,
)

REPO = Path(__file__).resolve().parents[2]
RUNBOOK = REPO / "docs" / "runbooks" / "birmingham-vote-rulings.md"
READ_ONLY = "-c default_transaction_read_only=on"
SET_READ_ONLY = f"export PGOPTIONS='{READ_ONLY}'"
SCRIPT = "venv/bin/python scripts/vote_rulings.py "
RULINGS = '"docs/runbooks/birmingham-vote-rulings/$F.md"'

APPLY = f'apply --city birmingham --rulings {RULINGS} --cache "$RUN/cache"'
DRY_LINE = f'{SCRIPT}{APPLY} > "$RUN/$F-dry.txt"; echo "exit=$?"'
WRITE_LINE = f'{SCRIPT}{APPLY} --expect <N> --save "$RUN/$F-saved.json" --yes > "$RUN/$F-write.txt"; echo "exit=$?"'
AGAIN_LINE = f'{SCRIPT}{APPLY} --expect <N> --save "$RUN/$F-saved-again.json" --yes > "$RUN/$F-again.txt"; echo "exit=$?"'
CHECK_BEFORE_LINE = f'{SCRIPT}check --city birmingham --by-year > "$RUN/check-before.txt"; echo "exit=$?"'
CHECK_LINE = f'{SCRIPT}check --city birmingham --by-year > "$RUN/$F-check.txt"; echo "exit=$?"'
SCRIPT_LINES = [CHECK_BEFORE_LINE, DRY_LINE, WRITE_LINE, AGAIN_LINE, CHECK_LINE]
UNDO_LINE = 'psql "$DATABASE_URL" -v save="$RUN/$F-saved.json" -f docs/runbooks/birmingham-vote-rulings-undo.sql; echo "exit=$?"'


def _commands(heading: str | None = None) -> list[str]:
    """The runbook's command lines in order, all of them or those under one `## ` heading."""
    text = RUNBOOK.read_text(encoding="utf-8")
    if heading is not None:
        parts = re.split(r"^## ", text, flags=re.MULTILINE)
        (text,) = [part for part in parts if part.startswith(heading)]
    return [line.strip() for line in text.splitlines() if line.startswith("    ") and line.strip()]


@pytest.fixture
def operator(seeded, tmp_path):  # noqa: F811
    """A terminal as the runbook has it: a shell line with the test's own city, file and interpreter, `$RUN` and
    `$DATABASE_URL` set, and `PGOPTIONS` read-only unless the line is typed with it unset."""
    s = _Seeded(seeded)
    run = tmp_path / "operator"
    (run / "cache").mkdir(parents=True)
    (run / "cache" / "minutes").symlink_to(s.run / "cache" / "minutes")
    rulings = tmp_path / "rulings"
    rulings.mkdir()
    figures: dict[str, str] = {}

    def sh(line: str, *, writes: bool = False) -> list[str]:
        typed = line.replace("venv/bin/python", shlex.quote(sys.executable)).replace("--city birmingham", f"--city {SLUG}")
        typed = typed.replace("docs/runbooks/birmingham-vote-rulings/$F.md", f"{rulings}/$F.md")
        for name, value in figures.items():
            typed = typed.replace(name, value)
        assert not re.search(r"<[A-Za-z ]+>", typed), typed
        env = {**os.environ, "RUN": str(run), "F": "2024", "PYTHONPATH": f"{REPO / 'src'}:{REPO}"}
        env.pop("PGOPTIONS", None)
        if not writes:
            env["PGOPTIONS"] = READ_ONLY
        done = subprocess.run(["bash", "-c", typed], cwd=REPO, env=env, text=True, capture_output=True,
                              check=False)
        return done.stdout.splitlines()

    return {"s": s, "sh": sh, "run": run, "rulings": rulings, "figures": figures}


def _file_of_2024(operator) -> dict:
    """A rulings file with a line for each figure of the dry run: a link, a mark that replaces two links, a consent
    item hidden and one confirmed, a line left alone and one whose item is not on the site; the links it meets."""
    s, i, keys = operator["s"], operator["s"].items, _keys(vr_seeded(operator["s"]))
    _link(s.votes[0], i["9"])
    _link(s.votes[0], i["10b"])
    _link(s.votes[2], i["9"], method="consent_block_named")
    _link(s.votes[3], i["7"])
    quoted = 'minutes "q" | agenda "q"'
    (operator["rulings"] / "2024.md").write_text(
        "# The rulings of a year, for the operator\n\n"
        f'- vote {keys[1]} | item 7 | adoption | {quoted} | the paving contract\n'
        f'- vote {keys[0]} | none | procedural | procedural | minutes "q" | replaces link {i["9"]}, {i["10b"]}; the minutes\n'
        f"- vote {keys[2]} | consent item 9 | no | consent_block | {quoted} | not among the matters\n"
        f"- vote {keys[2]} | consent item 7 | no | consent_block | {quoted} | nor this\n"
        f"- vote {keys[3]} | item 9 | defer | {quoted} | unsure; the vote's link is to another item\n"
        f"- vote {keys[4]} | item 88 | adoption | {quoted} | an item the site does not hold\n", encoding="utf-8")
    return {vote: _links(vote) for vote in s.votes}


def test_the_runbooks_command_lines_run_as_written(operator):
    """Steps 1 to 6 as typed, one file: the check, the dry run and its figures, the writing line refused while the
    terminal is read-only and refused on another count, then written; the second run with nothing to do; the check
    after; the pages to open; then the undo, which leaves every vote and every link as it stood."""
    assert [line for line in _commands() if "venv/bin/python scripts/" in line] == SCRIPT_LINES
    stands = _file_of_2024(operator)
    sh, run, s, figures = operator["sh"], operator["run"], operator["s"], operator["figures"]
    saved = run / "2024-saved.json"

    # Step 1: the migrations, the cache and the check before.
    migrations, cache, check, figures_line = _commands("Step 1.")
    assert migrations.startswith("env -u PGOPTIONS ") and check == CHECK_BEFORE_LINE
    applied = sh(migrations, writes=True)
    assert [re.match(r"\s*\[applied\] (\d+): ", line).group(1) for line in applied] == ["54", "55", "56"]
    assert sh(cache) == ["1"]
    assert sh(check) == ["exit=0"]
    assert sh(figures_line) == ["linked=3 (60.0%)", "no item=0 (procedural=0, off_agenda=0)", "waiting=2",
                                "linked by ruling=0 (0 links) hidden by ruling=0 undone rulings=0", "check: ok"]

    # Step 2: the file is named once, and the dry run's figures are read.
    name_it, dry_run, last, others = _commands("Step 2.")
    assert re.fullmatch(r"export F=\d{4}", name_it) and dry_run == DRY_LINE
    assert sh(dry_run) == ["exit=0"]
    assert sh(last) == ["would link=1 would mark=1 would replace=2 would hide=1 confirmed=1", "nothing written; --yes writes"]
    assert [line.split() for line in sh(others)] == [["1", ":", "left", "alone"], ["1", ":", "not", "found"]]
    assert not saved.exists()
    figures["<N>"] = "3"

    # Step 3: the writing line, and what stops it.
    unset, echo, write, set_again, last = _commands("Step 3.")
    assert (unset, echo, write, set_again) == ("unset PGOPTIONS", 'echo "${PGOPTIONS:-not set}"', WRITE_LINE, SET_READ_ONLY)
    assert sh(echo) == [READ_ONLY] and sh(echo, writes=True) == ["not set"]
    assert sh(write) == ["exit=1"] and not saved.exists()              # the terminal is still read-only
    assert sh(write.replace("<N>", "4"), writes=True) == ["exit=3"] and not saved.exists()
    assert {vote: _links(vote) for vote in s.votes} == stands
    assert sh(write, writes=True) == ["exit=0"]
    assert sh(last) == [f"linked=1 marked=1 replaced=2 hidden=1 saved={saved}"]
    assert _mark(s.votes[0]) == "procedural" and [l["match_method"] for l in _links(s.votes[1])] == ["ruling"]
    assert [l["is_active"] for l in _links(s.votes[2])] == [False] and _links(s.votes[3]) == stands[s.votes[3]]
    assert sh(write, writes=True) == ["exit=0"]                        # typed again: nothing to do, the save file untouched
    assert json.loads(saved.read_text())["linked"][0]["item_id"] == s.items["7"]

    # Step 4: the second run, under a name of its own.
    again, last = _commands("Step 4.")
    assert again == AGAIN_LINE and sh(again) == ["exit=0"] and sh(last) == ["nothing to do"]
    assert not (run / "2024-saved-again.json").exists()

    # Step 5: the check after.
    check, figures_line = _commands("Step 5.")
    assert check == CHECK_LINE and sh(check) == ["exit=0"]
    assert sh(figures_line) == ["linked=2 (40.0%)", "no item=1 (procedural=1, off_agenda=0)", "waiting=2",
                                "2024: votes=5 linked=2 no item=1 source missing=0 waiting=2",
                                "linked by ruling=1 (1 links) hidden by ruling=3 undone rulings=0", "check: ok"]

    # Step 6: the pages, read from the save file and asking nothing of the database.
    gained, lost = _commands("Step 6.")
    if shutil.which("jq"):
        page = "https://docket.pub/al/birmingham/items/%d/"
        assert sh(gained) == [page % s.items["7"]]
        assert sh(lost) == [page % item for item in sorted(s.items[name] for name in ("9", "10b"))]

    # The undo: refused while the terminal is read-only, then everything as it stood, and nothing the second time.
    unset, line, set_again = _commands("Undo")
    assert (unset, line, set_again) == ("unset PGOPTIONS", UNDO_LINE, SET_READ_ONLY)
    if shutil.which("jq"):
        assert sh(line) == ["BEGIN", "exit=3"]
        assert sh(line, writes=True) == ["BEGIN", "UPDATE 1", "UPDATE 1", "UPDATE 3", "COMMIT", "exit=0"]
        assert sh(line, writes=True) == ["BEGIN", "UPDATE 0", "UPDATE 0", "UPDATE 0", "COMMIT", "exit=0"]
    else:
        assert undo(saved) == [1, 1, 3] and undo(saved) == [0, 0, 0]
    assert _mark(s.votes[0]) is None and {v: _links(v) for v in s.votes if v != s.votes[1]} == {
        v: stands[v] for v in s.votes if v != s.votes[1]}
    assert [(l["is_active"], l["deactivated_reason"]) for l in _links(s.votes[1])] == [(False, "ruling_undo")]
    assert sh(dry_run) == ["exit=0"] and sh(_commands("Step 2.")[2])[0] == (
        "would link=1 would mark=1 would replace=2 would hide=1 confirmed=1")


def test_the_commands_that_write_are_each_between_an_unset_and_a_set():
    """`PGOPTIONS` is unset for one writing line at a time and set again after it; the lines that write are the
    apply of step 3 and the undo, and no other line of the page is typed in a session that may write."""
    typed, writing = None, []
    for line in _commands():
        if line == SET_READ_ONLY:
            typed = "read-only"
        elif line == "unset PGOPTIONS":
            assert typed == "read-only"
            typed = "writes"
        elif typed == "writes" and not line.startswith("echo "):
            writing.append(line)
    assert typed == "read-only" and writing == [WRITE_LINE, UNDO_LINE]


def test_a_printed_refusal_the_runbook_explains_is_one_the_code_prints():
    """Every state and refusal quoted in the runbook's table of refusals stands in the service or the script, word for
    word up to its figures, so that the operator who searches the page for what was printed finds it."""
    parts = re.split(r"^## ", RUNBOOK.read_text(encoding="utf-8"), flags=re.MULTILINE)
    (section,) = [part for part in parts if part.startswith("What a refusal means")]
    quoted = [row.split("|")[1].strip() for row in section.splitlines() if row.startswith("| `")]
    assert len(quoted) >= 15
    code = "".join((REPO / path).read_text(encoding="utf-8") for path in (
        "src/docket/services/vote_rulings.py", "scripts/vote_rulings.py"))
    code = re.sub(r'"\s*\n\s*f?"', "", code)                            # a message written over two lines of code
    for cell in quoted:
        for words in re.findall(r"`([^`]+)`", cell):
            for piece in re.split(r"<[^>]+>", words):
                piece = piece.strip(" ;:,()")
                if len(piece) > 3 and not piece.startswith("cannot execute"):    # that one is PostgreSQL's
                    assert piece in code, piece


def test_the_undo_file_is_named_by_the_runbook_and_deletes_no_row():
    text = UNDO_FILE.read_text(encoding="utf-8")
    assert f"-f {UNDO_FILE.relative_to(REPO)}" in RUNBOOK.read_text(encoding="utf-8")
    assert "DELETE" not in text.upper().replace("DELETED", "") and text.count("\nUPDATE ") == 3


def test_the_undo_reaches_only_what_a_ruling_wrote_and_hid(seeded):  # noqa: F811
    """A link the operator made by hand over the ruling's pair, a link with the ruling's method that is no manual one, a
    link hidden since for another reason, and a mark on a vote the file does not name are left as they are."""
    s, i = _Seeded(seeded), seeded["items"]
    kept = _link(s.votes[1], i["7"], method="by_hand", manual=True)
    _link(s.votes[0], i["7"], method="ruling")
    other = _link(s.votes[2], i["9"], active=False)
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = 'heading' WHERE id = %s", (other,))
        cur.execute("UPDATE votes SET no_item_reason = 'off_agenda' WHERE id = %s", (s.votes[4],))
        cur.execute("SELECT to_jsonb(l) AS row FROM vote_agenda_items l WHERE id = %s", (other,))
        was = {**cur.fetchone()["row"], "is_active": True, "deactivated_reason": None}
    save = s.run / "made-up.json"
    save.write_text(json.dumps({"slug": SLUG, "linked": [{"vote_id": v, "item_id": i["7"], "key": "k", "line": 1}
                                                         for v in (s.votes[1], s.votes[0])],
                                "marked": [{"id": s.votes[3]}], "hidden": [was]}))    # no `written_over`: an older save file
    assert undo(save) == [0, 0, 0]
    assert [(l["is_active"], l["match_method"]) for l in _links(s.votes[1])] == [(True, "by_hand")] and kept
    assert [l["is_active"] for l in _links(s.votes[0])] == [True]
    assert [(l["is_active"], l["deactivated_reason"]) for l in _links(s.votes[2])] == [(False, "heading")]
    assert _mark(s.votes[4]) == "off_agenda"
