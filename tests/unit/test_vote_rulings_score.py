"""Tests of docket.services.vote_rulings_score, the `score` command of scripts/vote_rulings.py (plan
`birmingham-vote-rulings`, M-final's command, brought forward): a rematch plan's links set against the
merged blind readings of one class of meetings, counts and rates only.

Everything here is built by the tests: clips of the class by the arithmetic of `meeting_class`, a classes
file, a plan file, keyed tables and merged tables in a run directory of the test's own, and a checkout of
one commit. No reading of the city's votes is opened. The module is imported inside each test, so the file
collects before the module exists. The intervals written out below were computed apart from the code, by
inverting the score test with bisection.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys

import pytest

TWIN = "953"        # a `reserve` clip of the twins of `D263`
HEX8 = "feedface"   # stands for the vote's part of a key: printed nowhere
QUOTE, NOTE = "SECRETQUOTE", "SECRETNOTE"
CONSENT, STRETCH = "consent-sample", "stretch-sample"
LOG_COLUMNS = ["time", "class", "commit", "plan_sha256", "seed", "command"]


def _score():
    from docket.services import vote_rulings_score

    return vote_rulings_score


def _git(where, *args) -> str:
    return subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def _checkout(where):
    """A checkout of one commit, with something under src/."""
    (where / "src").mkdir(parents=True)
    (where / "src" / "rules.py").write_text("RULES = 1\n", encoding="utf-8")
    _git(where, "init", "-q")
    _git(where, "add", "-A")
    _git(where, "commit", "-q", "-m", "one")
    return where


@pytest.fixture(scope="module")
def checkout(tmp_path_factory):
    """One for the whole file: no test changes it, and the test that changes a checkout makes its own."""
    return _checkout(tmp_path_factory.mktemp("score") / "checkout")


class World:
    """A run directory, a classes file and a plan, filled a vote at a time and written by `score`."""

    def __init__(self, tmp_path, checkout):
        self.root = tmp_path
        self.run = tmp_path / "run"
        self.classes, self.plan = tmp_path / "meeting-classes.tsv", tmp_path / "plan.json"
        self.meetings: list[list[str]] = []
        self.lines: list[dict] = []
        self.sheets: dict[tuple[str, str], list[dict]] = {}
        self.methods_on = ["case_number", "consent_section", "text"]
        self.weights: dict[str, str] = {}
        self.no_merged: set[str] = set()
        self._clip, self._vote = 5000, 70000
        self.checkout = checkout
        self.commit = _git(checkout, "rev-parse", "HEAD")

    def meeting(self, year, name="held_out", *, spent="no", clip=None, listed=True) -> str:
        """The next clip of the class, a line of the classes file unless `listed` is False."""
        from docket.services.pilot_snapshot import meeting_class

        while clip is None:
            self._clip += 1
            if meeting_class(str(self._clip)) == name:
                clip = str(self._clip)
        if listed:
            self.meetings.append([clip, f"{year}-01-02", str(year), name, "development" if name == "tuning" else "held", spent])
        return clip

    def vote(self, clip, state=None, method=None, numbers=(), answer="none", *, unsure=False, role="adoption",
             rules_role="adoption", reason=None, existing=(), asks="", side="", sheet=None, read=True, year=None,
             stretch=(), only=(), **cells) -> int:
        """One vote: its plan line (none when `state` is None) and, when `read`, its row and its reading. `stretch`: the
        printed numbers the method `consent_stretch` proposes beside `numbers`; `only`: those of all that are not linked.
        Without either the line is as a plan made before the method has it."""
        from docket.services.vote_rulings import split_of

        self._vote += 1
        year = year or next((meeting[2] for meeting in self.meetings if meeting[0] == clip), "2024")
        if state is not None:
            self.lines.append({
                "vote_id": self._vote, "clip": clip, "meeting_date": f"{year}-01-02", "index": 0, "role": rules_role,
                "unit_vote_id": None, "state": state, "method": method, "item_ids": [90000 + i for i, _ in enumerate(numbers)],
                "printed_numbers": list(numbers), "evidence": QUOTE, "reason": reason, "candidates": [],
                "neighbours": {"before": [], "after": []}, "only_in_links": [], "only_in_proposal": [], "in_both": [],
                "existing": [{"item_id": 1, "method": "text_similarity", "is_manual": False} for _ in existing]})
            if stretch or only:
                line, its = self.lines[-1], dict.fromkeys(numbers, method) | dict.fromkeys(stretch, "consent_stretch")
                line.update(printed_numbers=list(its), item_methods=list(its.values()), item_ids=list(range(len(its))))
                line["only_in_proposal"] = [{"item_id": 1, "printed_number": n, "method": its[n], "evidence": None} for n in only]
        if read:
            rows = self.sheets.setdefault((sheet or str(year), split_of(clip)), [])
            row = {"n": str(len(rows) + 1), "key": f"{clip}/0/{HEX8}", "id": str(self._vote), "clip": clip,
                   "meeting_date": f"{year}-01-02", "index": "0", "asks": asks, "state": state or "", "method": method or "",
                   "item": "", "side": side, "answer": answer, "role": role, "minutes_quote": QUOTE, "agenda_quote": QUOTE,
                   "note": NOTE, "differs": "no", "unsure": "yes" if unsure else "no", "a": answer, "b": answer, "c": "",
                   "a_role": role, "b_role": role, "c_role": ""}
            row.update(cells)
            rows.append(row)
        return self._vote

    def write(self) -> World:
        from docket.services.vote_rulings import MERGED_COLUMNS, TABLE_COLUMNS

        def table(path, columns, rows):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("".join("\t".join(cells) + "\n" for cells in
                                    [list(columns), *([row[name] for name in columns] for row in rows)]), encoding="utf-8")

        self.classes.write_text("".join("\t".join(cells) + "\n" for cells in [
            ["clip", "meeting_date", "year", "class", "split", "spent"], *self.meetings]), encoding="utf-8")
        self.plan.write_text(json.dumps({"slug": "birmingham", "reader": "r", "methods_on": self.methods_on, "meetings": [],
                                         "lines": self.lines, "counts": {}, "years": {}}), encoding="utf-8")
        for (name, split), rows in self.sheets.items():
            table(self.run / "sheets" / f"{name}-{split}-rows.tsv", TABLE_COLUMNS, rows)
            if name not in self.no_merged:
                table(self.run / "readings" / name / split / "merged.tsv", MERGED_COLUMNS, rows)
        for year, text in self.weights.items():
            name = year if "/" in year else f"{year}/held"
            (self.run / "sheets" / f"{name.replace('/', '-')}-weights.tsv").write_text(text, encoding="utf-8")
        return self

    def merged(self, name, split="held"):
        return self.run / "readings" / name / split / "merged.tsv"

    def score(self, name="held_out", **more) -> list[str]:
        self.write()
        arguments = {"commit": self.commit, "command": "score --class " + name, "classes": self.classes,
                     "checkout": self.checkout, **more}
        return _score().score(self.run, self.plan, name, **arguments)

    def log(self) -> list[list[str]]:
        path = self.run / "scores" / "log.tsv"
        return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


@pytest.fixture()
def world(tmp_path, checkout):
    return World(tmp_path, checkout)


def _with(lines, start) -> list[str]:
    return [line for line in lines if line.startswith(start)]


# --- the links the rules make ------------------------------------------------------------------------


def test_a_link_is_right_on_its_own_number_wrong_on_another_or_none_and_cannot_be_told_when_the_reading_is_unsure(world):
    clip = world.meeting(2024)
    for state in ("confirmed", "new_link", "confirmed"):
        world.vote(clip, state, "text", ["8801"], "8801")
    world.vote(clip, "new_link", "text", ["8801"], "8802")
    world.vote(clip, "confirmed", "text", ["8801"], "none")
    world.vote(clip, "new_link", "text", ["8801"], "8801", unsure=True)   # right on its face, and not counted so
    lines = world.score()
    figures = ("rows=6 right=3 wrong=2 cannot tell=1 | rate=60.00% (23.07 to 88.24) | "
               "cannot tell as wrong=50.00% (18.76 to 81.24)")
    assert f"links text (on): {figures}" in lines
    assert f"links 2024: {figures}" in lines
    assert f"links all: {figures}" in lines


def test_links_are_tabled_by_method_and_by_year_and_a_method_switched_off_is_said_to_be_off(world):
    early, late = world.meeting(2019), world.meeting(2024)
    world.vote(early, "confirmed", "amount", ["8801"], "8801")
    world.vote(early, "new_link", "case_number", ["8802"], "8802")
    world.vote(late, "new_link", "case_number", ["8803"], "none")
    lines = world.score()
    one, half = "rate=100.00% (20.65 to 100.00)", "rate=50.00% (9.45 to 90.55)"
    assert [line.split(" | ")[:2] for line in _with(lines, "links ")] == [
        ["links amount (off): rows=1 right=1 wrong=0 cannot tell=0", one],       # the matcher's order of methods
        ["links case_number (on): rows=2 right=1 wrong=1 cannot tell=0", half],
        ["links 2019: rows=2 right=2 wrong=0 cannot tell=0", "rate=100.00% (34.24 to 100.00)"],
        ["links 2024: rows=1 right=0 wrong=1 cannot tell=0", "rate=0.00% (0.00 to 79.35)"],
        ["links all: rows=3 right=2 wrong=1 cannot tell=0", "rate=66.67% (20.77 to 93.85)"]]


def test_a_consent_vote_is_one_row_right_when_the_item_the_reader_named_is_among_its_items(world):
    clip = world.meeting(2024)
    numbers = ["8801", "8802", "8803"]
    world.vote(clip, "confirmed", "consent_section", numbers, "8803", role="consent_block", rules_role="consent_block")
    world.vote(clip, "new_link", "consent_section", numbers, "8809", role="consent_block", rules_role="consent_block")
    world.vote(clip, "confirmed", "amount", ["8801"], "8801")
    lines = world.score()
    assert [line.split(" | ")[0] for line in _with(lines, "links ")][:2] == [       # the matcher's order, not the alphabet's
        "links consent_section (on): rows=2 right=1 wrong=1 cannot tell=0",
        "links amount (off): rows=1 right=1 wrong=0 cannot tell=0"]


def test_suggestions_are_scored_the_same_way_in_a_table_of_their_own(world):
    clip = world.meeting(2024)
    world.vote(clip, "suggestion", "amount", ["8801"], "8801")
    world.vote(clip, "suggestion", "amount", ["8801"], "none")
    world.vote(clip, "suggestion", "text+order", ["8801"], "8801", unsure=True)
    lines = world.score()
    assert [line.split(" | ")[0] for line in _with(lines, "suggestions ")] == [
        "suggestions amount (off): rows=2 right=1 wrong=1 cannot tell=0",
        "suggestions text+order (off): rows=1 right=0 wrong=0 cannot tell=1",
        "suggestions 2024: rows=3 right=1 wrong=1 cannot tell=1",
        "suggestions all: rows=3 right=1 wrong=1 cannot tell=1"]
    assert _with(lines, "suggestions text+order")[0].endswith("| rate=- | cannot tell as wrong=0.00% (0.00 to 79.35)")
    assert _with(lines, "links ") == ["links all: rows=0 right=0 wrong=0 cannot tell=0 | rate=- | cannot tell as wrong=-"]


# --- which rows --------------------------------------------------------------------------------------


def test_only_the_classs_unspent_meetings_are_scored_and_every_row_left_out_is_counted(world):
    mine = world.meeting(2020)
    other, spent = world.meeting(2020, "reserve"), world.meeting(2020, spent="yes")
    twin = world.meeting(2020, clip=TWIN, name="reserve")
    unlisted = world.meeting(2020, listed=False)
    world.vote(mine, "confirmed", "text", ["8801"], "8801")
    for clip in (other, other, spent, twin, unlisted):
        world.vote(clip, "confirmed", "text", ["8801"], "8802", year="2020")
    lines = world.score()
    assert _with(lines, "links all: ")[0].startswith("links all: rows=1 right=1 wrong=0 cannot tell=0 |")
    assert "left out by clip: other class=3 spent=1 twin clip=0 not in the classes file=1" in lines
    final = world.score("reserve", final=True, seed="s")
    assert _with(final, "links all: ")[0].startswith("links all: rows=2 right=0 wrong=2 cannot tell=0 |")
    assert "left out by clip: other class=2 spent=0 twin clip=1 not in the classes file=1" in final


def test_the_development_class_takes_all_its_meetings_and_opens_nothing_of_a_held_one(world):
    clip, marked = world.meeting(2024, "tuning"), world.meeting(2024, "tuning", spent="yes", clip="1253")   # a twin too
    sealed = world.meeting(2024)
    world.vote(clip, "suggestion", "amount", ["8801"], "8801")
    world.vote(marked, "suggestion", "amount", ["8801"], "8801")
    world.vote(sealed, "suggestion", "amount", ["8801"], "8801")
    world.vote(sealed, "consent_differs", "text", ["8801"], "yes", asks="8801", sheet=CONSENT)
    world.weights["2024"] = "n\tchance\nnot a row\n"
    world.write()
    world.sheets = {key: rows for key, rows in world.sheets.items() if key[1] == "development"}
    for path in world.run.rglob("*held*"):
        for file in ([path] if path.is_file() else path.iterdir()):
            file.write_text("not a table\n", encoding="utf-8")   # opening one is an error
    lines = world.score("tuning")
    assert _with(lines, "suggestions all: ")[0].startswith("suggestions all: rows=2 right=2")
    assert "development readings: the rules are adjusted on them, so these figures are never a score" in lines
    assert world.log() == []


def test_a_year_whose_meetings_are_all_spent_is_not_opened_and_a_year_with_no_merged_table_is_said(world):
    world.vote(world.meeting(2018, spent="yes"), "confirmed", "text", ["8801"], "8801")
    world.vote(world.meeting(2019), "confirmed", "text", ["8801"], "8801")
    world.vote(world.meeting(2020), "confirmed", "text", ["8801"], "8801")
    world.meeting(2021)
    world.no_merged = {"2020"}
    world.write()
    world.sheets.pop(("2018", "held"))
    world.merged("2018").write_text("not a table\n", encoding="utf-8")
    lines = world.score()
    assert "years read: 2019" in lines
    assert "no merged table: 2020 2021" in lines
    assert "every meeting spent, not opened: 2018" in lines
    assert "consent sample: no merged table" in lines
    assert _with(lines, "links all: ")[0].startswith("links all: rows=1 ")


def test_a_row_with_no_plan_line_and_a_plan_line_with_no_reading_are_counted(world):
    clip, unread = world.meeting(2024), world.meeting(2023)
    other = world.meeting(2024, "reserve")
    world.vote(clip, "confirmed", "text", ["8801"], "8801")
    world.vote(clip, None, answer="8801")
    world.vote(clip, "new_link", "text", ["8801"], read=False)
    world.vote(clip, "unlinked", reason="no_items", read=False)
    world.vote(clip, "unlinked", reason="no_items", read=False)
    world.vote(unread, "new_link", "text", ["8801"], read=False)
    world.vote(other, "new_link", "text", ["8801"], read=False)
    lines = world.score()
    assert "rows: which item=2 joined to a plan line=1 no plan line=1" in lines
    assert ("plan lines with no reading: 4 (years with no merged table=1, years read=3: new_link=1 unlinked=2)") in lines


def test_a_state_no_table_scores_is_counted_by_its_name(world):
    clip = world.meeting(2024)
    world.vote(clip, "confirmed", "text", ["8801"], "8801")
    world.vote(clip, "contradicted", "text", ["8801"], "8801", existing=(1,))
    world.vote(clip, "contradicted", "text", ["8801"], "8801", existing=(1,))
    world.vote(clip, "unconfirmed", answer="none", existing=(1,))
    world.vote(clip, "unlinked", answer="8801", reason="no_items", existing=(1,))   # not left with no link
    lines = world.score()
    assert "in no table, by state: unconfirmed=1 contradicted=2 unlinked with a stored link=1" in lines
    assert _with(lines, "links all: ")[0].startswith("links all: rows=1 ")
    assert _with(lines, "unlinked all: ")[0].startswith("unlinked all: rows=0 ")


# --- the unlinked side, the role -----------------------------------------------------------------------


def test_the_unlinked_side_counts_by_reason_the_votes_the_readings_give_an_item(world):
    clip = world.meeting(2024)
    world.vote(clip, "unlinked", reason="no_candidate", answer="8801")
    world.vote(clip, "unlinked", reason="no_candidate", answer="none")
    world.vote(clip, "unlinked", reason="no_candidate", answer="none")
    world.vote(clip, "unlinked", reason="no_candidate", answer="8801", unsure=True)
    world.vote(clip, "unlinked", reason="two_or_more", answer="8801")
    world.vote(clip, "no_item_suggestion", reason="procedural", answer="none")
    lines = world.score()
    assert [line.split(" | ")[0] for line in _with(lines, "unlinked ")] == [
        "unlinked no_candidate: rows=4 should have been linked=1 rightly left=2 cannot tell=1",
        "unlinked two_or_more: rows=1 should have been linked=1 rightly left=0 cannot tell=0",
        "unlinked all: rows=5 should have been linked=2 rightly left=2 cannot tell=1"]
    assert _with(lines, "unlinked no_candidate")[0].endswith(
        "| rate=33.33% (6.15 to 79.23) | cannot tell as should have been linked=50.00% (15.00 to 85.00)")
    assert _with(lines, "no item suggested all: ")[0].startswith(
        "no item suggested all: rows=1 should have been linked=0 rightly left=1 cannot tell=0 | rate=0.00%")


def test_the_role_agreement_is_over_every_row_whose_line_has_a_role(world):
    clip = world.meeting(2024)
    world.vote(clip, "confirmed", "text", ["8801"], "8801", role="adoption", rules_role="adoption")
    world.vote(clip, "unlinked", reason="no_candidate", role="defer", rules_role="adoption", unsure=True)
    world.vote(clip, "contradicted", "text", ["8801"], "8801", role="defer", rules_role="defer", existing=(1,))
    world.vote(clip, "unlinked", reason="no_passage", role="defer", rules_role=None)
    lines = world.score()
    assert _with(lines, "role ") == [
        "role adoption: rows=2 agree=1 | rate=50.00% (9.45 to 90.55)",
        "role defer: rows=1 agree=1 | rate=100.00% (20.65 to 100.00)",
        "role all: rows=3 agree=2 | rate=66.67% (20.77 to 93.85)"]


# --- the consent sample ------------------------------------------------------------------------------


def _items(world, clip, method, proposed, left_out, state="consent_differs", **more):
    """Consent-sample rows of one method: `proposed` and `left_out` are strings of y, n and u (an unsure yes)."""
    for answers, numbers, side in ((proposed, ["8801", "8802"], "proposal"), (left_out, ["8802"], "links")):
        for letter in answers:
            world.vote(clip, state, method, numbers, "no" if letter == "n" else "yes", unsure=letter == "u", asks="8801",
                       side=side, sheet=CONSENT, role="consent_block", rules_role="consent_block", **more)


def test_the_consent_sample_judges_the_proposal_one_item_at_a_time_in_a_table_of_its_own(world):
    clip, spent = world.meeting(2024), world.meeting(2022, spent="yes")
    _items(world, clip, "consent_section", "yynu", "nny")
    _items(world, clip, "text", "y", "n")
    _items(world, spent, "text", "nnn", "yyy")
    world.vote(clip, None, answer="yes", asks="8801", sheet=CONSENT)
    world.vote(clip, "confirmed", "text", ["8801"], "8801")
    lines = world.score()
    assert "consent sample: one-item rows=10 joined to a plan line=9 no plan line=1" in lines
    assert [line.split(" | ")[0] for line in _with(lines, "item ")] == [
        "item proposed consent_section (on): rows=4 right=2 wrong=1 cannot tell=1",
        "item proposed text (on): rows=1 right=1 wrong=0 cannot tell=0",
        "item proposed all: rows=5 right=3 wrong=1 cannot tell=1",
        "item left out consent_section (on): rows=3 right=2 wrong=1 cannot tell=0",
        "item left out text (on): rows=1 right=1 wrong=0 cannot tell=0",
        "item left out all: rows=4 right=3 wrong=1 cannot tell=0"]
    assert _with(lines, "links all: ")[0].startswith("links all: rows=1 ")
    assert _with(lines, "role all: ")[0].startswith("role all: rows=1 ")
    assert "left out by clip: other class=0 spent=6 twin clip=0 not in the classes file=0" in lines


def test_the_side_of_a_sample_row_is_the_plans_and_not_the_one_it_was_drawn_for(world):
    """A rule changed since the draw may take an item in or drop it: what is scored is the plan given."""
    clip = world.meeting(2024)
    for _ in range(2):
        world.vote(clip, "consent_differs", "consent_section", ["8801"], "yes", asks="8801", side="links", sheet=CONSENT)
    world.vote(clip, "consent_differs", "consent_section", ["8802"], "no", asks="8801", side="proposal", sheet=CONSENT)
    lines = world.score()
    assert _with(lines, "item proposed all: ")[0].startswith("item proposed all: rows=2 right=2 ")
    assert _with(lines, "item left out all: ")[0].startswith("item left out all: rows=1 right=1 ")
    assert "consent sample: rows whose side the plan has changed since the draw=3" in lines


def test_a_one_item_row_of_a_year_batch_is_counted_and_scored_in_no_table(world):
    clip = world.meeting(2024)
    world.vote(clip, "confirmed", "text", ["8801"], "8801")
    world.vote(clip, "consent_differs", "text", ["8801"], "yes", asks="8801", side="proposal")
    lines = world.score()
    assert "one-item rows of the year batches=1, in no table: the consent sample is the drawn one" in lines
    assert _with(lines, "item proposed all: ")[0].startswith("item proposed all: rows=0 ")
    assert "rows: which item=1 joined to a plan line=1 no plan line=0" in lines


# --- the gate ----------------------------------------------------------------------------------------


def _many(world, clip, state, method, right=0, wrong=0, unsure=0):
    for n, answer, doubt in ((right, "8801", False), (wrong, "8802", False), (unsure, "8801", True)):
        for _ in range(n):
            world.vote(clip, state, method, ["8801"], answer, unsure=doubt)


def _gate(lines, label) -> tuple[str, list[str]]:
    """A gate line's rows, and its two verdicts: cannot tell left out, and counted as wrong."""
    (line,) = _with(lines, f"gate {label}: ")
    rows, settled, strict = line.removeprefix(f"gate {label}: ").split(" | ")
    return rows, [settled.rsplit(": ", 1)[1], strict.rsplit(": ", 1)[1]]


def test_the_gate_asks_twenty_rows_and_95_percent_of_a_method_both_ways_of_counting_cannot_tell(world):
    clip = world.meeting(2024)
    _many(world, clip, "confirmed", "text", right=19, wrong=1)                 # 95% exactly
    _many(world, clip, "new_link", "case_number", right=19, unsure=5)          # 19 settled rows
    _many(world, clip, "confirmed", "amount", right=10)
    _many(world, clip, "suggestion", "amount", right=28, wrong=2, unsure=0)    # 38 of 40 with the links
    _many(world, clip, "suggestion", "cited_number", right=20, unsure=2)       # 100%, 90.9% with cannot tell as wrong
    _many(world, clip, "suggestion", "text+series", right=18, wrong=2)
    lines = world.score()
    assert _gate(lines, "text (on)") == ("right or wrong=20 (links 20, suggestions 0)", ["passes", "passes"])
    assert _gate(lines, "case_number (on)") == ("right or wrong=19 (links 19, suggestions 0)", ["too few rows"] * 2)
    assert _gate(lines, "amount (off)") == ("right or wrong=40 (links 10, suggestions 30)", ["passes", "passes"])
    assert _gate(lines, "cited_number (off)") == ("right or wrong=20 (links 0, suggestions 20)", ["passes", "fails"])
    assert _gate(lines, "text+series (off)") == ("right or wrong=20 (links 0, suggestions 20)", ["fails", "fails"])
    assert _with(lines, "gate text (on): ")[0] == (
        "gate text (on): right or wrong=20 (links 20, suggestions 0) | rate=95.00% (76.39 to 99.11): passes | "
        "cannot tell as wrong=95.00% (76.39 to 99.11): passes")


def test_a_method_switched_on_has_its_gate_line_when_no_row_is_its_own(world):
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801")
    lines = world.score()
    assert [line.split(":")[0] for line in _with(lines, "gate ")] == [
        "gate consent_section (on)", "gate case_number (on)", "gate text (on)", "gate whole"]
    assert _with(lines, "gate case_number")[0] == ("gate case_number (on): right or wrong=0 (links 0, suggestions 0) | "
                                                   "rate=-: too few rows | cannot tell as wrong=-: too few rows")


def test_the_whole_must_reach_97_percent_as_the_links_stand_and_with_each_method_off_switched_on(world):
    clip = world.meeting(2024)
    _many(world, clip, "confirmed", "text", right=97, wrong=3)                 # 97% exactly
    _many(world, clip, "suggestion", "amount", right=19, wrong=1)              # 116 of 120: 96.67%
    _many(world, clip, "suggestion", "cited_number", right=20, unsure=1)       # 117 of 120, 97.5%; 117 of 121, 96.69%
    lines = world.score()
    assert _gate(lines, "whole") == ("right or wrong=100", ["passes", "passes"])
    assert _gate(lines, "amount (off)")[1] == ["passes", "passes"]
    assert _gate(lines, "whole with amount on") == ("right or wrong=120", ["fails", "fails"])
    assert _gate(lines, "whole with cited_number on") == ("right or wrong=120", ["passes", "fails"])


def test_the_whole_has_too_few_rows_under_twenty(world):
    _many(world, world.meeting(2024), "confirmed", "text", right=19)
    assert _gate(world.score(), "whole")[1] == ["too few rows"] * 2


def test_the_consent_gate_takes_the_samples_proposed_items_too_and_the_whole_does_not(world):
    clip = world.meeting(2024)
    for _ in range(2):
        world.vote(clip, "confirmed", "consent_section", ["8801", "8802"], "8801")
    _items(world, clip, "consent_section", "y" * 17 + "n", "yy")     # 19 of 20; the two left out by mistake are no link
    _items(world, clip, "text", "nnn", "")                           # another method's items
    lines = world.score()
    assert _gate(lines, "consent_section (on)") == (
        "right or wrong=20 (links 2, suggestions 0, consent sample items 18)", ["passes", "passes"])
    assert _gate(lines, "text (on)")[0] == "right or wrong=0 (links 0, suggestions 0)"
    assert _gate(lines, "whole")[0] == "right or wrong=2"


# --- a consent vote's two methods ---------------------------------------------------------------------


def _consent(world, clip, answer, *, state="confirmed", only=("8811", "8812"), **more):
    """A consent vote of two marked items and two of its stretch, the latter proposed and not linked."""
    return world.vote(clip, state, "consent_section", ["8801", "8802"], answer, stretch=["8811", "8812"], only=only,
                      role="consent_block", rules_role="consent_block", **more)


def test_an_item_the_rules_only_propose_is_no_link_of_the_vote_and_the_method_that_proposes_it_is_right(world):
    clip = world.meeting(2024)
    for answer in ("8801", "8811", "8812", "8899"):
        _consent(world, clip, answer)
    _consent(world, clip, "8811", unsure=True)
    lines = world.score()
    # The set as it is linked holds one of the items named; what switching the method on would add is a suggestion.
    assert [line.split(" | ")[0] for line in _with(lines, "links ")] == [
        "links consent_section (on): rows=5 right=1 wrong=3 cannot tell=1",
        "links 2024: rows=5 right=1 wrong=3 cannot tell=1", "links all: rows=5 right=1 wrong=3 cannot tell=1"]
    assert "consent votes by the item the reader named: linked=1 only proposed=2 neither=1" in lines
    assert [line.split(" | ")[0] for line in _with(lines, "suggestions ")] == [
        "suggestions consent_stretch (off): rows=3 right=2 wrong=0 cannot tell=1",
        "suggestions 2024: rows=3 right=2 wrong=0 cannot tell=1", "suggestions all: rows=3 right=2 wrong=0 cannot tell=1"]


def test_each_consent_method_is_judged_by_the_items_it_names_and_the_whole_by_what_is_linked(world):
    clip = world.meeting(2024)
    for answer, votes in (("8801", 15), ("8811", 4), ("8899", 1)):
        for _ in range(votes):
            _consent(world, clip, answer)
    lines = world.score()
    # The item no method names is counted against the vote's first method, and an item the other names against neither.
    assert _gate(lines, "consent_section (on)")[0] == "right or wrong=16 (links 16, suggestions 0, consent sample items 0)"
    assert " | rate=93.75% (" in _with(lines, "gate consent_section (on): ")[0]
    assert _gate(lines, "consent_stretch (off)")[0] == "right or wrong=4 (links 0, suggestions 4, stretch sample items 0)"
    assert " | rate=100.00% (" in _with(lines, "gate consent_stretch (off): ")[0]
    assert " | rate=75.00% (" in _with(lines, "gate whole: ")[0]
    assert " | rate=95.00% (" in _with(lines, "gate whole with consent_stretch on: ")[0]
    assert _gate(lines, "whole with consent_stretch on")[0] == "right or wrong=20"


def test_a_consent_votes_new_link_holds_the_items_of_the_methods_switched_on(world):
    clip = world.meeting(2024)
    world.methods_on = ["consent_stretch", "text"]
    for answer in ("8801", "8811"):
        _consent(world, clip, answer, state="new_link", only=("8801", "8802", "8811", "8812"))
    lines = world.score()
    assert "consent votes by the item the reader named: linked=1 only proposed=1 neither=0" in lines
    assert [line.split(" | ")[0] for line in _with(lines, "suggestions consent")] == [
        "suggestions consent_section (off): rows=1 right=1 wrong=0 cannot tell=0"]
    # Found linked already, each item that is not in the links is only proposed, whatever is switched on.
    world.lines[1]["state"] = "confirmed"
    assert "consent votes by the item the reader named: linked=0 only proposed=2 neither=0" in world.score()


def test_a_suggested_consent_vote_is_judged_by_every_item_proposed(world):
    clip = world.meeting(2024)
    for answer in ("8801", "8811", "8899"):
        _consent(world, clip, answer, state="suggestion", only=("8801", "8802", "8811", "8812"))
    lines = world.score()
    assert [line.split(" | ")[0] for line in _with(lines, "suggestions consent")] == [
        "suggestions consent_section (on): rows=2 right=1 wrong=1 cannot tell=0",
        "suggestions consent_stretch (off): rows=1 right=1 wrong=0 cannot tell=0"]
    assert not _with(lines, "consent votes by")


def _stretch_rows(world, clip, answers, **more):
    for letter in answers:
        world.vote(clip, "confirmed", "consent_section", ["8801"], "no" if letter == "n" else "yes", stretch=["8811"],
                   only=["8811"], asks="8811", side="proposal", sheet=STRETCH, role="consent_block",
                   rules_role="consent_block", **more)


def test_the_stretch_sample_judges_its_method_alone_and_the_consent_sample_the_other(world):
    clip = world.meeting(2024)
    _stretch_rows(world, clip, "y" * 19 + "n")
    world.vote(clip, "confirmed", "consent_section", ["8801"], "no", asks="8811", side="proposal", sheet=STRETCH)   # proposed no more
    world.vote(clip, "confirmed", "consent_section", ["8801"], "no", stretch=["8811"], only=["8811"], asks="8811", side="links",
               sheet=CONSENT)
    world.vote(clip, "confirmed", "consent_section", ["8801"], "yes", stretch=["8811"], asks="8801", side="links", sheet=CONSENT)
    lines = world.score()
    assert [line.split(" | ")[0] for line in _with(lines, "stretch item ")] == [
        "stretch item proposed consent_stretch (off): rows=20 right=19 wrong=1 cannot tell=0",
        "stretch item proposed all: rows=20 right=19 wrong=1 cannot tell=0",
        "stretch item left out consent_section (on): rows=1 right=1 wrong=0 cannot tell=0",
        "stretch item left out all: rows=1 right=1 wrong=0 cannot tell=0"]
    assert [line.split(" | ")[0] for line in _with(lines, "item proposed ")] == [
        "item proposed consent_section (on): rows=1 right=1 wrong=0 cannot tell=0",
        "item proposed consent_stretch (off): rows=1 right=0 wrong=1 cannot tell=0",
        "item proposed all: rows=2 right=1 wrong=1 cannot tell=0"]
    assert _gate(lines, "consent_stretch (off)") == (
        "right or wrong=20 (links 0, suggestions 0, stretch sample items 20)", ["passes", "passes"])
    assert _gate(lines, "consent_section (on)")[0] == "right or wrong=1 (links 0, suggestions 0, consent sample items 1)"
    assert "stretch sample: one-item rows=21 joined to a plan line=21 no plan line=0" in lines
    assert "stretch sample: rows whose side the plan has changed since the draw=1" in lines


def test_with_no_stretch_sample_the_output_says_so_and_has_no_table_of_it(world):
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801")
    lines = world.score()
    assert "stretch sample: no merged table" in lines and not _with(lines, "stretch item")


@pytest.mark.parametrize(("name", "split"), [("held_out", "held"), ("tuning", "development")])
def test_the_stretch_samples_rows_weigh_by_the_chances_they_were_drawn_with(world, name, split):
    clip = world.meeting(2024, name)
    _stretch_rows(world, clip, "yn")
    world.weights[f"stretch-sample/{split}"] = "1\t0.25\n2\t1\n"
    lines = world.score(name)
    assert _with(lines, "stretch item proposed consent_stretch")[0].split(" | ")[1].startswith("rate=80.00% (")
    assert "weights: stretch-sample rows named=2 of 2, the rest weigh 1" in lines


def test_a_plan_made_before_the_items_had_methods_is_read_as_it_was(world):
    clip = world.meeting(2024)
    world.vote(clip, "consent_differs", "consent_section", ["8801", "8802"], "yes", asks="8801", side="proposal", sheet=CONSENT)
    world.lines[0]["only_in_proposal"] = [{"item_id": 1, "printed_number": "8801"}]
    assert "item_methods" not in world.lines[0]
    assert _with(world.score(), "item proposed consent_section (on): ")[0].split(" | ")[0].endswith("rows=1 right=1 wrong=0 cannot tell=0")


def test_a_plan_whose_items_have_a_method_the_matcher_does_not_or_too_few_methods_is_refused(world):
    clip = world.meeting(2024)
    _consent(world, clip, "8801")
    for methods in (["consent_section"] * 3 + ["guess"], ["consent_section"]):
        world.lines[0]["item_methods"] = methods
        with pytest.raises(ValueError, match="not a rematch plan"):
            world.score()


# --- the weights -------------------------------------------------------------------------------------


def test_a_row_weighs_one_over_its_chance_of_being_drawn_in_the_rates_and_not_in_the_counts(world):
    clip = world.meeting(2017)
    world.vote(clip, "confirmed", "text", ["8801"], "8801")      # row 1, one in four: weighs 4
    world.vote(clip, "confirmed", "text", ["8801"], "8802")      # row 2, not named: weighs 1
    world.vote(clip, "confirmed", "text", ["8801"], "8801", unsure=True)   # row 3, one in five: weighs 5
    world.weights["2017"] = "n\tchance\n1\t1/4\n3\t0.2\n"
    lines = world.score()
    # 4 of 5; effective rows 25/17 and 100/42, the squared sum of the weights over the sum of their squares
    assert _with(lines, "links text (on): ")[0].startswith(
        "links text (on): rows=3 right=1 wrong=1 cannot tell=1 | rate=80.00% (")
    assert " | cannot tell as wrong=40.00% (" in _with(lines, "links text (on): ")[0]
    assert "weights: 2017 rows named=2 of 3, the rest weigh 1" in lines
    assert "weights: every row weighs 1" not in lines


def test_the_interval_of_weighted_rows_is_on_their_effective_count(world):
    """Four rows of weight 3 and four of weight 1: 16 squared over 40 is 6.4 rows, not 8 and not 16."""
    clip = world.meeting(2017)
    _many(world, clip, "confirmed", "text", right=8)
    world.weights["2017"] = "".join(f"{n}\t1/3\n" for n in range(1, 5))
    low = 100 * 6.4 / (6.4 + 1.959963984540054 ** 2)        # Wilson's lower bound of n rows all right
    assert _with(world.score(), "links all: ")[0].startswith(
        f"links all: rows=8 right=8 wrong=0 cannot tell=0 | rate=100.00% ({low:.2f} to 100.00) |")


def test_with_no_weights_file_every_row_weighs_one_and_the_output_says_so(world):
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801")
    assert "weights: every row weighs 1" in world.score()


@pytest.mark.parametrize("text", ["1\t0\n", "1\t1.5\n", "1\t-1\n", "1\tSECRETNOTE\n", "1\t1/0\n", "1\n", "2\t0.5\n",
                                  "1\t0.5\n1\t0.5\n", "1\t0.5\nn\t0.5\n"])
def test_a_weights_file_that_is_not_one_chance_a_row_of_the_sheet_is_refused_before_the_class_is_opened(world, text):
    world.vote(world.meeting(2017), "confirmed", "text", ["8801"], "8801")
    world.weights["2017"] = text
    with pytest.raises(ValueError, match="2017-held-weights.tsv") as refused:
        world.score()
    assert "SECRET" not in str(refused.value)
    assert world.log() == []


# --- the final check ---------------------------------------------------------------------------------


def _pool(world) -> None:
    """A `reserve` pool: text 600 rows in two years, amount 24, case_number 12, consent_section 1; 130 left unlinked."""
    first, second = world.meeting(2019, "reserve"), world.meeting(2020, "reserve")
    _many(world, first, "confirmed", "text", right=200)
    _many(world, second, "confirmed", "text", wrong=400)
    _many(world, first, "confirmed", "amount", right=12)
    _many(world, second, "confirmed", "amount", right=12)
    _many(world, second, "new_link", "case_number", right=12)
    _many(world, second, "suggestion", "cited_number", right=5)
    world.vote(second, "confirmed", "consent_section", ["8801", "8802"], "8801")
    for _ in range(120):
        world.vote(first, "unlinked", reason="no_candidate", answer="none")
    for _ in range(10):
        world.vote(first, "no_item_suggestion", reason="procedural", answer="8801")


def test_the_final_check_draws_by_year_and_method_gives_each_method_its_twenty_and_weighs_the_strata_back(world):
    _pool(world)
    lines = world.score("reserve", final=True, seed="s1", links=300, unlinked=100)
    assert "drawn by the seed s1: links=300 of 637, unlinked=100 of 130" in lines
    (text,), (amount,) = _with(lines, "links text (on): "), _with(lines, "links amount (off): ")
    # the two small methods give all they have, amount its twenty (11 in proportion), and text the rest
    rows = {line.split(":")[0]: int(re.search(r"rows=(\d+)", line).group(1)) for line in _with(lines, "links ")}
    assert rows["links case_number (on)"] == 12 and rows["links consent_section (on)"] == 1
    assert rows["links amount (off)"] == 20 and rows["links text (on)"] == 267 and rows["links all"] == 300
    assert amount.split(" | ")[1].startswith("rate=100.00%")
    # the strata are all right or all wrong, so the weighted rate is the pool's, whatever was drawn: 200 of 600
    assert text.split(" | ")[1].startswith("rate=33.33% (")
    assert _with(lines, "links all: ")[0].split(" | ")[1].startswith("rate=37.21% (")     # 237 of 637
    both = [int(re.search(r"rows=(\d+)", _with(lines, label)[0]).group(1)) for label in
            ("unlinked all: ", "no item suggested all: ")]
    assert sum(both) == 100 and both[1] > 0
    assert _with(lines, "suggestions") == ["suggestions: no part of the final check"]


def test_the_final_draw_is_the_same_for_a_seed_and_another_for_another_and_300_and_100_by_default(world):
    first, second = world.meeting(2019, "reserve"), world.meeting(2020, "reserve")
    for clip in (first, second):
        _many(world, clip, "confirmed", "text", right=150, wrong=50)
    for i in range(300):
        world.vote(first, "unlinked", reason="no_candidate", answer="none" if i % 2 else "8801")

    def drawn(seed) -> list[str]:
        lines = world.score("reserve", final=True, seed=seed)
        return [line for line in lines if line.startswith(("links ", "unlinked ", "role ", "gate "))]

    one = drawn("s1")
    assert _with(one, "links all: ")[0].startswith("links all: rows=300 ")
    assert _with(one, "unlinked all: ")[0].startswith("unlinked all: rows=100 ")
    assert _with(one, "role all: ")[0].startswith("role all: rows=400 ")
    assert [re.search(r"rows=\d+", line).group() for line in _with(one, "links 20")] == ["rows=150", "rows=150"]
    assert drawn("s1") == one
    assert any(drawn(f"s{i}") != one for i in range(2, 5))


def test_the_final_check_takes_all_there_is_when_the_class_has_less(world):
    _many(world, world.meeting(2019, "reserve"), "confirmed", "text", right=3)
    lines = world.score("reserve", final=True, seed="s1")
    assert "drawn by the seed s1: links=3 of 3, unlinked=0 of 0" in lines


@pytest.mark.parametrize(("name", "more", "said"), [
    ("reserve", {}, "only by --final"),
    ("held_out", {"final": True, "seed": "s"}, "class reserve alone"),
    ("tuning", {"final": True, "seed": "s"}, "class reserve alone"),
    ("reserve", {"final": True}, "needs --seed"),
    ("reserve", {"final": True, "seed": " "}, "needs --seed"),
    ("reserve", {"final": True, "seed": "s", "links": 39}, "at least 40: 20 for each of the 2 methods the plan links by"),
    ("reserve", {"final": True, "seed": "s", "unlinked": 0}, "at least 1"),
    ("held_out", {"seed": "s"}, "belong to --final"),
    ("held_out", {"links": 300}, "belong to --final"),
    ("held_out", {"unlinked": 100}, "belong to --final"),
    ("spent", {}, "held_out, reserve or tuning"),
])
def test_a_class_scored_the_wrong_way_is_refused_and_nothing_is_logged(world, name, more, said):
    for held in ("held_out", "reserve", "tuning"):
        world.vote(world.meeting(2024, held), "confirmed", "text", ["8801"], "8801")
    world.vote(world.meeting(2024), "new_link", "amount", ["8801"], "8801")
    world.vote(world.meeting(2024), "suggestion", "cited_number", ["8801"], "8801")          # no link: it asks for no rows
    with pytest.raises(ValueError, match=said):
        world.score(name, **more)
    assert world.log() == []


# --- the log and the commit --------------------------------------------------------------------------


def test_a_sealed_run_is_logged_before_a_reading_is_opened_and_says_how_often_the_class_was_scored(world, monkeypatch):
    service = _score()
    for name in ("held_out", "reserve"):
        world.vote(world.meeting(2024, name), "confirmed", "text", ["8801"], "8801")
    seen = []
    plain = service.read_merged
    monkeypatch.setattr(service, "read_merged", lambda path: seen.append(len(world.log())) or plain(path))
    assert "sealed readings (held_out); times this class was scored before: 0" in world.score(command="one\ttwo\nthree")
    assert "sealed readings (reserve); times this class was scored before: 0" in world.score("reserve", final=True, seed="s1")
    assert "sealed readings (held_out); times this class was scored before: 1" in world.score()
    assert seen == [2, 3, 4]          # the header and this run's line stand before the first table is opened
    header, first, second, third = world.log()
    assert header == LOG_COLUMNS
    sha256 = hashlib.sha256(world.plan.read_bytes()).hexdigest()
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", first[0])
    assert first[1:] == ["held_out", world.commit, sha256, "", "one two three"]
    assert second[1:] == ["reserve", world.commit, sha256, "s1", "score --class reserve"]
    assert third[1] == "held_out"


def test_a_run_that_fails_on_a_reading_stays_in_the_log(world):
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801")
    world.write()
    world.sheets = {}
    world.merged("2024").write_bytes(b"\xff SECRETNOTE\n")
    with pytest.raises(ValueError, match="2024/held/merged.tsv: does not parse"):
        world.score()
    assert [line[1] for line in world.log()[1:]] == ["held_out"]


def test_a_keyed_table_that_does_not_parse_is_named_by_its_path_before_the_class_is_opened(world):
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801", n=NOTE)
    with pytest.raises(ValueError, match="2024-held-rows.tsv: does not parse") as refused:
        world.score()
    assert NOTE not in str(refused.value)
    assert world.log() == []


def test_the_commit_must_be_the_checkouts_head_with_nothing_changed_under_src(tmp_path):
    world = World(tmp_path, _checkout(tmp_path / "checkout"))
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801")
    assert _with(world.score(commit=world.commit[:7]), "score: ")[0].startswith(
        f"score: class=held_out commit={world.commit} plan sha256=")
    logged = len(world.log())
    for wrong, said in (("0" * 40, "is not the checkout's HEAD"), ("HEAD", "sha"), (world.commit[:6], "sha")):
        with pytest.raises(ValueError, match=said):
            world.score(commit=wrong)
    (world.checkout / "notes.txt").write_text("outside src\n", encoding="utf-8")
    world.score()
    (world.checkout / "src" / "new.py").write_text("", encoding="utf-8")
    _git(world.checkout, "config", "status.showUntrackedFiles", "no")      # an operator's own setting hides nothing
    with pytest.raises(ValueError, match="1 path under src/"):
        world.score()
    (world.checkout / "src" / "new.py").unlink()
    (world.checkout / "src" / "rules.py").write_text("RULES = 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="1 path under src/"):
        world.score()
    with pytest.raises(ValueError, match="git rev-parse failed"):
        world.score(checkout=world.root)
    assert len(world.log()) == logged + 1


# --- what does not fit together is refused ------------------------------------------------------------


def test_a_classes_file_that_disagrees_with_the_arithmetic_is_refused_before_a_reading_is_opened(world):
    """The seal rests on the class: a held clip written down as a development one is not read as one."""
    clip = world.meeting(2024)
    world.vote(clip, "confirmed", "text", ["8801"], "8801")
    world.meetings[0][3:5] = ["tuning", "development"]
    with pytest.raises(ValueError, match="1 clip whose class is not the arithmetic's"):
        world.score("tuning")
    world.write()
    world.classes.write_text("clip\tyear\tclass\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not the classes file"):
        _score().Scope(world.classes, "tuning")


def test_a_plan_that_is_not_the_rematchs_or_is_of_another_database_is_refused(world):
    clip, other = world.meeting(2024), world.meeting(2024)
    world.vote(clip, "confirmed", "text", ["8801"], "8801")
    world.lines[0]["clip"] = other
    with pytest.raises(ValueError, match="1 row whose vote is another meeting's in the plan"):
        world.score()
    world.lines[0]["clip"] = clip
    world.lines.append(dict(world.lines[0]))
    with pytest.raises(ValueError, match="1 vote on more than one line"):
        world.score()
    del world.lines[1]
    for field in ("state", "method"):
        kept, world.lines[0][field] = world.lines[0][field], "guess"
        with pytest.raises(ValueError, match="not a rematch plan"):
            world.score()
        world.lines[0][field] = kept
    for text in ('{"lines": 3, "methods_on": []}', '{"methods_on": []}', "not JSON"):
        world.plan.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="not a rematch plan"):
            _score().read_plan(world.plan)


def test_a_merged_table_that_does_not_fit_its_keyed_table_is_refused_with_a_count_and_no_row(world):
    clip = world.meeting(2024)
    for _ in range(3):
        world.vote(clip, "confirmed", "text", ["8801"], "8801")
    rows = world.sheets["2024", "held"]
    world.write()
    table = world.run / "sheets" / "2024-held-rows.tsv"
    kept = table.read_text(encoding="utf-8").splitlines(keepends=True)

    def refused(said):
        with pytest.raises(ValueError, match=said) as error:
            _score().score(world.run, world.plan, "held_out", commit=world.commit, command="", classes=world.classes,
                           checkout=world.checkout)
        assert not re.search(rf"{clip}|{HEX8}|8801|SECRET|7000\d", str(error.value))

    table.write_text("".join(kept[:-1]), encoding="utf-8")
    refused("2024/held/merged.tsv: 1 row that is not the keyed table's")
    table.write_text("".join(kept).replace(HEX8, "0000beef"), encoding="utf-8")
    refused("3 rows that are not the keyed table's")
    table.write_text("".join(kept).replace("70003", "70002"), encoding="utf-8")
    refused("1 vote read in two which-item rows")
    table.write_text("".join(kept), encoding="utf-8")
    merged, other = world.merged("2024"), world.meeting(2024)
    world.write()
    merged.write_text(merged.read_text(encoding="utf-8").replace(f"\t{clip}\t", f"\t{other}\t", 1), encoding="utf-8")
    refused("1 row that is not the keyed table's")          # a clip that is not its key's
    for answer in ("yes", "no", ""):
        rows[0]["answer"] = answer
        with pytest.raises(ValueError, match="1 row whose answer its question does not allow"):
            world.score()
    table.unlink()
    with pytest.raises(OSError, match="2024-held-rows.tsv"):
        _score().score(world.run, world.plan, "held_out", commit=world.commit, command="", classes=world.classes,
                       checkout=world.checkout)


def test_an_answer_about_one_item_is_yes_or_no(world):
    clip = world.meeting(2024)
    world.vote(clip, "consent_differs", "text", ["8801"], "8801", asks="8801", sheet=CONSENT)
    with pytest.raises(ValueError, match="1 row whose answer its question does not allow"):
        world.score()


def test_a_class_with_no_merged_table_is_refused_and_not_logged(world):
    world.vote(world.meeting(2024), "confirmed", "text", ["8801"], "8801")
    world.no_merged = {"2024"}
    with pytest.raises(ValueError, match="no merged table of class held_out"):
        world.score()
    assert world.log() == []


# --- the command ------------------------------------------------------------------------------------


@pytest.fixture()
def command(world, monkeypatch, capsys):
    """`scripts/vote_rulings.py score` on the test's own classes file and checkout: (exit status, all it printed)."""
    from scripts.vote_rulings import main

    service = _score()
    monkeypatch.setattr(service, "CLASSES", world.classes)
    monkeypatch.setattr(service, "CHECKOUT", world.checkout)

    def run(*words) -> tuple[int, str]:
        monkeypatch.setattr(sys, "argv", ["scripts/vote_rulings.py", "score", "--run", str(world.run), "--plan", str(world.plan),
                                          "--commit", world.commit, *words])
        try:
            status = main()
        except SystemExit as stopped:
            status = stopped.code
        printed = capsys.readouterr()
        return status, printed.out + printed.err

    return run


def _everything(world) -> None:
    """Rows of every kind in every class, so that every table has lines and every left-out count a row."""
    for name in ("held_out", "reserve", "tuning"):
        for year in (2019, 2024):
            clip = world.meeting(year, name)
            _many(world, clip, "confirmed", "text", right=8, wrong=7, unsure=2)
            _many(world, clip, "suggestion", "amount", right=3, wrong=2, unsure=1)
            _many(world, clip, "contradicted", "amount", right=1)
            world.vote(clip, "confirmed", "consent_section", ["8801", "8802"], "8801")
            world.vote(clip, "unlinked", reason="no_candidate", answer="8803")
            world.vote(clip, "no_item_suggestion", reason="procedural", answer="8803")
            world.vote(clip, None, answer="8803")
            world.vote(clip, "new_link", "text", ["8801"], read=False)
            world.vote(clip, "consent_differs", "text", ["8801"], "yes", asks="8801")
            _items(world, clip, "consent_section", "ynu", "ynu")
            _consent(world, clip, "8811")
            _stretch_rows(world, clip, "yn")
        world.vote(world.meeting(2024, name, spent="yes"), "confirmed", "text", ["8801"], "8801")


def _names_no_row(world, printed: str) -> None:
    """No vote key or its part, vote id, clip, printed number, quotation or note, whole or beside other words."""
    bare = re.sub(r"\b[0-9a-f]{40,64}\b", "", printed).replace(str(world.root), "")
    secrets = {HEX8, QUOTE, NOTE, "8801", "8802", "8803", "8811", "8812", *(meeting[0] for meeting in world.meetings),
               *(str(line["vote_id"]) for line in world.lines)}
    assert [word for word in secrets if word in bare] == []


@pytest.mark.parametrize("words", [["--class", "tuning"], ["--class", "held_out"],
                                   ["--class", "reserve", "--final", "--seed", "s1"]])
def test_the_command_prints_counts_and_rates_and_never_a_key_a_clip_a_quotation_a_note_or_an_answer(world, command, words):
    _everything(world)
    world.write()
    status, printed = command(*words)
    assert status == 0
    for start in ("links text", "consent votes by", "item proposed", "item left out", "stretch item proposed", "unlinked no_candidate", "role adoption", "gate whole: "):
        assert f"\n{start}" in printed
    _names_no_row(world, printed)
    assert len(world.log()) == (0 if "tuning" in words else 2)


@pytest.mark.parametrize("cells", [{"n": "8803"}, {"n": "SECRETNOTE"}, {"answer": "yes"}, {"key": "SECRETNOTE"}])
def test_a_refusal_on_a_sealed_row_names_the_file_and_not_the_row(world, command, cells):
    _everything(world)
    world.write()
    path = world.merged("2024")
    header, first, *rest = path.read_text(encoding="utf-8").splitlines()
    row = dict(zip(header.split("\t"), first.split("\t"), strict=True), **cells)
    path.write_text("\n".join([header, "\t".join(row.values()), *rest]) + "\n", encoding="utf-8")
    status, printed = command("--class", "held_out")
    assert status == 2 and "merged.tsv" in printed and "links" not in printed
    _names_no_row(world, printed)


def test_the_command_exits_2_on_a_class_or_a_commit_it_refuses_and_logs_the_command_it_was_given(world, command):
    _everything(world)
    world.write()
    for words in (["--class", "reserve"], ["--class", "held_out", "--final", "--seed", "s"], ["--class", "tuning", "--final"],
                  ["--class", "spent"], [], ["--class", "held_out", "--commit", "0" * 40],
                  ["--class", "reserve", "--final", "--seed", "s", "--links", "39"]):
        assert command(*words)[0] == 2
    assert world.log() == []
    status, printed = command("--class", "reserve", "--final", "--seed", "s 1", "--links", "350", "--unlinked", "3")
    assert status == 0 and "\ndrawn by the seed s 1: links=38 of 38, unlinked=3 of 4\n" in printed
    (_, line) = world.log()
    assert line[4] == "s 1"
    assert line[5].startswith("vote_rulings.py score --run ") and line[5].endswith("--final --seed 's 1' --links 350 --unlinked 3")
