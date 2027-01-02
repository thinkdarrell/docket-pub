"""The score of the vote rules on blind readings: a rematch plan's links set against the merged readings
of one class of Birmingham meetings, as counts and rates and never a row (plan `birmingham-vote-rulings`,
the `score` command of `scripts/vote_rulings.py`).

What it reads. `RUN/readings/<year>/<split>/merged.tsv` (the readings, `read_merged`) with the keyed
table of the same sheet, `RUN/sheets/<year>-<split>-rows.tsv` (`read_table`), for every year in which the
class has a meeting to score; the two files of the same split of each sample of items, the consent sample and the
stretch sample (`ITEM_SAMPLES`); the plan file of a
rematch dry run (`docket.services.vote_passage_rematch`, one line per vote with its `state`, `method`,
`printed_numbers`, `item_methods` and `only_in_proposal`); and the classes file (`CLASSES`: clip, year, class, `spent`), whose class column
is checked against the arithmetic of `meeting_class` before anything else is believed. It reads no
database and writes one thing, the log line below.

The seal (decisions `0165` and `0176`). Classes `held_out` and `reserve` are sealed: no session reads
their rows, so nothing this module returns or raises names one. Its lines hold counts, rates and the names
of states, methods, reasons, roles and years; its errors name a file and a count. A merged table that does
not parse is reported by its path alone, since the parser's own words could quote a cell. A `tuning` run
opens no path of the held split, and a year whose meetings of the class are all spent is not opened.
Every run on a sealed class appends one line to `RUN/scores/log.tsv` (`LOG_COLUMNS`) before the first
reading is opened, so a run that fails afterwards is counted too, and the output says how many times the
class had been scored before. `held_out` is scored whenever a rule is to be judged; `reserve` is scored
only by the final check (`final`), which takes no other class.

Which rows. For a sealed class, the rows of its meetings whose `spent` is `no` and that are not one of
the ten twin clips; for `tuning`, all its rows, whose figures the rules are adjusted on and which are
never a score. What is left out is counted by reason. A `which item` row is joined by vote id to the
plan's line of the same vote (the clip must agree, or the plan is another database's). A row with no line
and a line with no row are counted.

What is right. A link the rules make is a line in state `confirmed` or `new_link`; a `suggestion` is
what a method switched off would do if it were on. Either is right when the reading's answer is one of the
line's own printed numbers, wrong when it is another number or `none`, and cannot be told when the
reading is marked unsure, whatever it answers. The rate is right over right plus wrong; a second rate
counts cannot tell as wrong (decision `0176`: a row that cannot be settled is not right). On the unlinked
side (`unlinked` with no stored link, and `no_item_suggestion`) the question is how many votes the
readings give an item, which should have been linked. A vote in any other state (`contradicted`,
`unconfirmed`, `consent_differs`, `no_item_ruled`, or `unlinked` with a stored link the rules did not
reach) is counted by state and scored in no table: the rules neither make its link nor leave it without one.

A consent vote. The rules link the consent agenda's vote to many items, and the conventions have a
reader answer its `which item` row with one of the items it adopted. So it is one row among the links,
under its line's method, right when the item named is among those the vote is linked to or would be: that shows
the set holds one right item and nothing about the rest. An item the rules propose beside those and do not link
(`only`: by `consent_stretch` while it is off, decision `0189`) is no link of the vote's: a row that names one is wrong
among the links, since the set as made lacks an item the vote adopted, and right among the suggestions, under the
method that proposes the item. A line says how many votes' named item is linked, only proposed, or neither.

The items are judged one at a time by the samples' rows (`asks` a printed
number, answered yes or no), in tables of their own, each item under the method that proposes it: an item the plan's
line holds is right on yes, an item it leaves out is right on no. The consent sample is drawn from the items on which
the rules and the stored links differ, and the stretch sample from those `consent_stretch` proposes; each judges its
own method (`SAMPLE_OF`). Which of the two sides an item is on comes from the plan given, not from the
`side` the row was drawn for, since a rule may have changed since the draw; the rows where the two
disagree are counted. One-item rows of the year batches are every differing item of a few votes, not a
draw, and stand in no table.

The gate (decision `0175`'s bar): a method passes with at least `MIN_ROWS` right or wrong rows and a rate of
at least `METHOD_BAR`; the whole, all the links the rules make, with a rate of at least `WHOLE_BAR`. Both
are said for both rates, and the count of rows is the right or wrong ones either way: a row that cannot be
told measures nothing. A method's rows are its links and its suggestions together; a method switched off
also gets the whole as it would be with its suggestions linked. A consent vote's row is its two methods' by the item it
names: right for the method that proposes the item, no matter to the other, and wrong, where neither proposes it, for
the method of the line; the whole counts every vote whose linked set lacks the item named as wrong. Each consent method
also takes the items of its own sample that its lines hold (the whole does not: a sample is no draw from the links).

Weights. A year of which only a sample of the linked votes was read has
`RUN/sheets/<year>-held-weights.tsv`: a row number of the sheet and its chance of being drawn, tab-separated,
with or without a header; the stretch sample has `RUN/sheets/stretch-sample-<split>-weights.tsv`, of either split.
A row weighs one over its chance, a row not named weighs 1, and rates are of
weights where counts are of rows. Every rate has Wilson's 95% interval; with unequal weights the number of
rows it is computed on is the effective one, the square of the sum of the weights over the sum of their squares
(Kish), which is the plain count when they are equal. Rows are taken as independent, which the rows of one
meeting are not quite, so the intervals are if anything too narrow.

The final check draws from the class's rows `links` links and `unlinked` votes of the unlinked side, by
the seed. The links are stratified by method and year: each method gets `MIN_ROWS` rows, or all it has, and
the rest of the draw in proportion to its rows, so `links` is at least `MIN_ROWS` for each method the plan makes a link
by; within a method the years share in proportion, each at
least one row. A drawn row's weight is multiplied by its stratum's rows over the rows drawn from it. The same
seed, readings and plan draw the same rows. A suggestion is no part of it.
"""

from __future__ import annotations

import json
import random
import re
import subprocess
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from fractions import Fraction
from functools import partial
from math import sqrt
from pathlib import Path
from typing import NamedTuple

from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_passage_rematch import (
    CONFIRMED,
    CONSENT_METHODS,
    CONSENT_SECTION,
    CONSENT_STRETCH,
    METHODS,
    NEW_LINK,
    NO_ITEM_SUGGESTION,
    STATES,
    SUGGESTION,
    UNLINKED,
)
from docket.services.vote_rulings import (
    SPLIT_OF,
    TWIN_CLIPS,
    YES_NO,
    _flat,
    _now,
    _sha256,
    read_merged,
    read_table,
    sheet_paths,
)

CHECKOUT = Path(__file__).resolve().parents[3]
CLASSES = CHECKOUT / "docs" / "research" / "2027-01-01-vote-links-finish" / "meeting-classes.tsv"
CLASS_COLUMNS = ("clip", "year", "class", "spent")      # the columns read; the file has others
CLASS_NAMES = ("held_out", "reserve", "tuning")
SEALED = ("held_out", "reserve")
FINAL_CLASS = "reserve"
CONSENT_SAMPLE = "consent-sample"                         # items the links and the proposals differ on, both sides
STRETCH_SAMPLE = "stretch-sample"                         # items the method `consent_stretch` proposes
ITEM_SAMPLES = (CONSENT_SAMPLE, STRETCH_SAMPLE)
SAMPLE_OF = {CONSENT_SECTION: CONSENT_SAMPLE, CONSENT_STRETCH: STRETCH_SAMPLE}     # the sample that judges each
LOG_COLUMNS = ("time", "class", "commit", "plan_sha256", "seed", "command")

LINK_STATES = (CONFIRMED, NEW_LINK)
MIN_ROWS = 20                                            # the right or wrong rows a rate needs to decide anything
METHOD_BAR, WHOLE_BAR = Fraction(95, 100), Fraction(97, 100)
Z = 1.959963984540054                                    # two-sided 95%
FINAL_LINKS, FINAL_UNLINKED = 300, 100

NOTHING_PROPOSED = "nothing proposed"                    # a one-item row whose vote the plan proposes no link for
RIGHT, WRONG, CANNOT_TELL = "right", "wrong", "cannot tell"
PASSES, FAILS, TOO_FEW = "passes", "fails", "too few rows"
_COMMIT_RE = re.compile(r"[0-9a-f]{7,40}")


class Row(NamedTuple):
    """One reading beside the plan's line of its vote."""
    year: str
    line: dict
    answer: str
    role: str
    unsure: bool
    asks: str               # the printed number a one-item row asked about, else empty
    side: str               # the side it was drawn for
    weight: Fraction


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


# --- what is checked before a reading is opened ----------------------------------------------------


def _check_request(name: str, final: bool, links: int | None, unlinked: int | None, seed: str | None) -> None:
    if name not in CLASS_NAMES:
        raise ValueError(f"the class is {CLASS_NAMES[0]}, {CLASS_NAMES[1]} or {CLASS_NAMES[2]}, not {name!r}")
    if final and name != FINAL_CLASS:
        raise ValueError(f"--final draws from class {FINAL_CLASS} alone, not {name}")
    if name == FINAL_CLASS and not final:
        raise ValueError(f"class {FINAL_CLASS} is scored only by --final, once, at the end")
    if not final:
        if links is not None or unlinked is not None or seed is not None:
            raise ValueError("--links, --unlinked and --seed belong to --final")
        return
    if not (seed or "").strip():
        raise ValueError("--final needs --seed")
    if unlinked is not None and unlinked < 1:
        raise ValueError("--unlinked is at least 1")


def _check_links(links: int, by_vote: dict[int, dict]) -> None:
    """The final draw gives `MIN_ROWS` rows to each method the plan makes a link by, so it must hold them."""
    methods = {line["method"] for line in by_vote.values() if line["state"] in LINK_STATES}
    if links < MIN_ROWS * len(methods):
        raise ValueError(f"--links is at least {MIN_ROWS * len(methods)}: {MIN_ROWS} for each of the {len(methods)} methods "
                         "the plan links by")


def _git(checkout: Path, *words: str) -> str:
    ran = subprocess.run(["git", "-C", str(checkout), *words], capture_output=True, text=True, check=False)
    if ran.returncode != 0:
        raise ValueError(f"git {words[0]} failed in {checkout}: {ran.stderr.strip()}")
    return ran.stdout


def check_commit(commit: str, checkout: Path) -> str:
    """The checkout's HEAD in full, when `commit` names it (seven hex digits of it or more) and nothing under
    `src/` differs from it, an untracked file included; ValueError otherwise."""
    if not _COMMIT_RE.fullmatch(commit or ""):
        raise ValueError("--commit is the sha of the commit scored, 7 to 40 lower-case hex digits")
    head = _git(checkout, "rev-parse", "HEAD").strip()
    if not head.startswith(commit):
        raise ValueError(f"--commit {commit} is not the checkout's HEAD, {head}")
    changed = _git(checkout, "status", "--porcelain", "--untracked-files=all", "--", "src").splitlines()
    if changed:
        raise ValueError(f"{_count(len(changed), 'path', 'paths')} under src/ not as committed: a score is of a commit")
    return head


def read_plan(path: Path) -> tuple[dict[int, dict], list[str]]:
    """Of the rematch plan, each line's fields the score uses by vote id, and the methods it was made with switched on.
    `numbers` is the line's printed numbers, each with the method that proposes it; `only` those the rules propose and
    neither find linked nor would write, each with its method (a consent vote's items by a method switched off);
    `linked` whether a stored link stands. A plan made before `item_methods` has the line's method for every number."""
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
        methods_on = [str(method) for method in plan["methods_on"]]
        lines = []
        for line in plan["lines"]:
            numbers = [str(number) for number in line["printed_numbers"]]
            methods = line.get("item_methods", [line["method"]] * len(numbers))
            written = methods_on if line["state"] == NEW_LINK else ()
            lines.append({
                "vote_id": int(line["vote_id"]), "clip": str(line["clip"]), "state": line["state"], "method": line["method"],
                "role": line["role"], "reason": line["reason"], "linked": bool(line["existing"]),
                "numbers": dict(zip(numbers, methods, strict=True)),
                "only": {str(item["printed_number"]): item["method"] for item in line["only_in_proposal"]
                         if line["state"] in LINK_STATES and item["method"] not in written}})
        if any(line["state"] not in STATES or not {line["method"], *line["numbers"].values()} <= {None, *METHODS}
               for line in lines):
            raise ValueError("a state or a method the rematch does not have")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError(f"{path}: not a rematch plan (lines and methods_on, as rematch_vote_passages writes them)") from None
    by_vote = {line["vote_id"]: line for line in lines}
    if len(by_vote) != len(lines):
        raise ValueError(f"{path}: {_count(len(lines) - len(by_vote), 'vote', 'votes')} on more than one line")
    return by_vote, methods_on


class Scope:
    """Which clips a class is scored on, by the classes file."""

    def __init__(self, path: Path, name: str):
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        header = lines[0].split("\t") if lines else []
        if any(column not in header for column in CLASS_COLUMNS):
            raise ValueError(f"{path}: not the classes file (columns {' '.join(CLASS_COLUMNS)})")
        place = [header.index(column) for column in CLASS_COLUMNS]
        self.name = name
        self.sealed = name in SEALED
        self.split = SPLIT_OF[name]
        self.clips = {cells[place[0]]: [cells[i] for i in place[1:]] for cells in (line.split("\t") for line in lines[1:])}
        wrong = sum(1 for clip, (_, given, _) in self.clips.items() if given != meeting_class(clip))
        if wrong:
            raise ValueError(f"{path}: {_count(wrong, 'clip', 'clips')} whose class is not the arithmetic's")
        self.years = sorted({year for year, given, _ in self.clips.values() if given == name})
        self.open_years = sorted({self.clips[clip][0] for clip in self.clips if self.left_out(clip) is None})

    def left_out(self, clip: str) -> str | None:
        """Why a clip is not scored (`LEFT_OUT`), or None when it is."""
        if clip not in self.clips:
            return "not in the classes file"
        _, given, spent = self.clips[clip]
        if given != self.name:
            return "other class"
        if self.sealed and clip in TWIN_CLIPS:
            return "twin clip"
        if self.sealed and spent != "no":
            return "spent"
        return None


LEFT_OUT = ("other class", "spent", "twin clip", "not in the classes file")


def _merged_path(run: Path, name: str, split: str) -> Path:
    return run / "readings" / name / split / "merged.tsv"


def _read_weights(path: Path, table: dict[int, dict]) -> dict[int, Fraction]:
    """One over the chance each row named was drawn with."""
    weights: dict[int, Fraction] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        cells = [cell.strip() for cell in line.split("\t")]
        if not line.strip() or (number == 1 and not cells[0].isdigit()):
            continue
        try:
            n, chance = int(cells[0]), Fraction(cells[1])
        except (ValueError, IndexError, ZeroDivisionError):
            raise ValueError(f"{path}: line {number} is not a row number and a chance") from None
        if n not in table or n in weights or not 0 < chance <= 1:
            raise ValueError(f"{path}: line {number}: a row of the sheet, named once, and a chance over 0 and at most 1")
        weights[n] = 1 / chance
    return weights


def _log_run(run: Path, cells: Sequence[str]) -> int:
    """Append the run to the log; how often its class stood there before."""
    path = run / "scores" / "log.tsv"
    path.parent.mkdir(parents=True, exist_ok=True)
    logged = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    with path.open("a", encoding="utf-8") as handle:
        for line in ([] if logged else [LOG_COLUMNS]) + [cells]:
            handle.write("\t".join(_flat(cell) for cell in line) + "\n")
    return sum(1 for line in logged if line.split("\t")[1:2] == [cells[1]])


# --- the readings beside the plan ---------------------------------------------------------------------


def _parsed(read: Callable, path: Path):
    """A table by `read`. Its words on a cell it cannot take would quote the cell, so they are not passed on."""
    try:
        return read(path)
    except ValueError:
        raise ValueError(f"{path}: does not parse as the table it should be") from None


class _Joined:
    """The rows of the class beside their plan lines, and the counts of what was left out."""

    def __init__(self):
        self.votes: list[Row] = []           # the which-item rows with a plan line
        self.items: dict[str, list[Row]] = {name: [] for name in ITEM_SAMPLES}   # each sample's one-item rows with one
        self.left_out: Counter = Counter()
        self.sample_no_line: Counter = Counter()
        self.no_line = self.batch_items = 0
        self.read: set[int] = set()          # the votes with a which-item row


def _join(joined: _Joined, scope: Scope, name: str, path: Path, table: dict[int, dict], weights: dict[int, Fraction],
          plan: dict[int, dict]) -> None:
    """Add one merged table's rows to `joined`. A row's clip is looked at first: one left out is counted by
    the reason and nothing else of it is used."""
    faults: Counter = Counter()
    for cells in _parsed(read_merged, path):
        reason = scope.left_out(cells["clip"])
        if reason is not None:
            joined.left_out[reason] += 1
            continue
        n = int(cells["n"]) if cells["n"].isdigit() else -1
        keyed = table.get(n)
        if keyed is None or keyed["key"] != cells["key"] or keyed["clip"] != cells["clip"]:
            faults["keyed"] += 1
            continue
        asks, answer = keyed["asks"], cells["answer"]       # `asks` is empty on a which-item row
        if not answer or (answer in YES_NO) != bool(asks):
            faults["answer"] += 1
            continue
        vote = int(keyed["id"]) if keyed["id"].isdigit() else -1
        line = plan.get(vote)
        if line is not None and line["clip"] != cells["clip"]:
            faults["plan"] += 1
            continue
        if asks and name not in ITEM_SAMPLES:
            joined.batch_items += 1
            continue
        if not asks and line is not None:
            faults["twice"] += vote in joined.read
            joined.read.add(vote)
        if line is None:
            joined.sample_no_line[name] += bool(asks)
            joined.no_line += not asks
            continue
        row = Row(year=scope.clips[cells["clip"]][0], line=line, answer=answer, role=cells["role"],
                  unsure=cells["unsure"] == "yes", asks=asks, side=keyed["side"], weight=weights.get(n, Fraction(1)))
        (joined.items[name] if asks else joined.votes).append(row)
    for fault, one, many in (
            ("keyed", "row that is not the keyed table's", "rows that are not the keyed table's"),
            ("answer", "row whose answer its question does not allow", "rows whose answer their question does not allow"),
            ("plan", "row whose vote is another meeting's in the plan", "rows whose vote is another meeting's in the plan"),
            ("twice", "vote read in two which-item rows", "votes read in two which-item rows")):
        if faults[fault]:
            raise ValueError(f"{path}: {_count(faults[fault], one, many)}")


# --- the figures ----------------------------------------------------------------------------------------


def _method(row: Row) -> str:
    """The method that proposes the item a row names; where the plan proposes it by none, the line's own."""
    return row.line["numbers"].get(row.asks or row.answer) or row.line["method"] or NOTHING_PROPOSED


def _verdict(row: Row, on: str | None = None) -> str:
    """A link or a suggestion against the item read; for a one-item row, the plan's holding the item or not. An item the
    rules only propose beside the links they make (`only`) is no link of the vote's, unless its method is the one given."""
    if row.unsure:
        return CANNOT_TELL
    if row.asks:
        return RIGHT if (row.asks in row.line["numbers"]) == (row.answer == "yes") else WRONG
    return RIGHT if row.answer in row.line["numbers"] and row.line["only"].get(row.answer, on) == on else WRONG


def _proposed(row: Row) -> str:
    """The same with every item the plan proposes, by a method switched on or off."""
    return _verdict(row, _method(row))


def _linked_by_reader(row: Row) -> str:
    """The unlinked side: `right` here is a vote the reading gives an item."""
    return CANNOT_TELL if row.unsure else WRONG if row.answer == "none" else RIGHT


def _rate(good: Iterable[Fraction], other: Iterable[Fraction]) -> tuple[Fraction | None, str]:
    """The weighted share of `good`, and the words for it with Wilson's interval on the effective count."""
    good, other = list(good), list(other)
    weights = good + other
    if not weights:
        return None, "-"
    total = sum(weights)
    share = sum(good, Fraction(0)) / total
    n = float(total * total / sum(weight * weight for weight in weights))
    p = float(share)
    middle = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z / (1 + Z * Z / n) * sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    low = max(0.0, middle - half)       # at a share of none the two are equal but for the last bit
    return share, f"{100 * p:.2f}% ({100 * low:.2f} to {100 * (middle + half):.2f})"


class _Tally:
    """Rows by verdict, and the two rates: cannot tell left out, and counted against the first kind (`worse`,
    the verdict it is counted as)."""

    def __init__(self, rows: Iterable[Row], verdict: Callable[[Row], str] = _verdict, *, worse: str = WRONG):
        self.weights: dict[str, list[Fraction]] = {RIGHT: [], WRONG: [], CANNOT_TELL: []}
        for row in rows:
            self.weights[verdict(row)].append(row.weight)
        self.right, self.wrong, self.cannot = (len(self.weights[name]) for name in (RIGHT, WRONG, CANNOT_TELL))
        self.rows = self.right + self.wrong + self.cannot
        right, wrong, cannot = self.weights.values()
        self.settled = _rate(right, wrong)
        self.strict = _rate(right + cannot, wrong) if worse == RIGHT else _rate(right, wrong + cannot)


def _links_line(label: str, rows: Iterable[Row], verdict: Callable[[Row], str] = _verdict) -> str:
    tally = _Tally(rows, verdict)
    return (f"{label}: rows={tally.rows} right={tally.right} wrong={tally.wrong} cannot tell={tally.cannot} | "
            f"rate={tally.settled[1]} | cannot tell as wrong={tally.strict[1]}")


def _unlinked_line(label: str, rows: Iterable[Row]) -> str:
    tally = _Tally(rows, _linked_by_reader, worse=RIGHT)
    return (f"{label}: rows={tally.rows} should have been linked={tally.right} rightly left={tally.wrong} "
            f"cannot tell={tally.cannot} | rate={tally.settled[1]} | cannot tell as should have been linked={tally.strict[1]}")


def _role_line(label: str, rows: Sequence[Row]) -> str:
    agree = [row.weight for row in rows if row.role == row.line["role"]]
    return (f"{label}: rows={len(rows)} agree={len(agree)} | "
            f"rate={_rate(agree, [row.weight for row in rows if row.role != row.line['role']])[1]}")


def _groups(rows: Iterable[Row], key: Callable[[Row], str], order: Sequence[str] = ()) -> list[tuple[str, list[Row]]]:
    """The rows by `key`, in the order given, then the rest by name."""
    groups: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return sorted(groups.items(), key=lambda group: (order.index(group[0]) if group[0] in order else len(order), group[0]))


def _own_method(row: Row) -> str:
    """The method the line makes its links by, whatever item the row names."""
    return row.line["method"] or NOTHING_PROPOSED


def _only_proposed(row: Row) -> bool:
    """Whether the rules propose the item a which-item row names beside the links they make, and do not link it."""
    return row.answer in row.line["only"]


def _gate_line(label: str, rows: Sequence[Row], bar: Fraction, parts: str = "",
               verdict: Callable[[Row], str] = _verdict) -> str:
    tally = _Tally(rows, verdict)
    settled = tally.right + tally.wrong

    def says(rate: tuple[Fraction | None, str]) -> str:
        verdict = TOO_FEW if settled < MIN_ROWS else PASSES if rate[0] >= bar else FAILS
        return f"{rate[1]}: {verdict}"

    return (f"gate {label}: right or wrong={settled}{parts} | rate={says(tally.settled)} | "
            f"cannot tell as wrong={says(tally.strict)}")


def _gate(links: list[Row], suggestions: list[Row], items: dict[str, list[Row]], methods_on: Sequence[str]) -> list[str]:
    def settled(rows: Iterable[Row]) -> int:
        return sum(1 for row in rows if not row.unsure)

    lines = []
    links_of, would = [row for row in links if not _only_proposed(row)], _would(links, suggestions)
    seen = {_method(row) for row in (*links, *suggestions)}
    for method in METHODS:
        own, more = ([row for row in rows if _method(row) == method] for rows in (links_of, would))
        sample = [row for row in items[SAMPLE_OF[method]] if row.asks in row.line["numbers"] and _method(row) == method
                  ] if method in SAMPLE_OF else []
        if method not in seen and method not in methods_on and not sample:
            continue
        parts = f"links {settled(own)}, suggestions {settled(more)}"
        if method in SAMPLE_OF:
            parts += f", {SAMPLE_OF[method].replace('-', ' ')} items {settled(sample)}"
        lines.append(_gate_line(f"{method} ({'on' if method in methods_on else 'off'})", own + more + sample, METHOD_BAR,
                                f" ({parts})", _proposed))
    lines.append(_gate_line("whole", links, WHOLE_BAR))
    for method in METHODS:
        if any(_method(row) == method for row in would):
            lines.append(_gate_line(f"whole with {method} on", links + [row for row in suggestions if _method(row) == method],
                                    WHOLE_BAR, verdict=partial(_verdict, on=method)))
    return lines


def _would(links: Iterable[Row], suggestions: Iterable[Row]) -> list[Row]:
    """What the rules only propose: the suggestions, and the consent votes linked whose named item they do not link."""
    return [*suggestions, *(row for row in links if _only_proposed(row))]


# --- the final draw --------------------------------------------------------------------------------------


def allocate(sizes: dict[str, int], total: int, floor: int) -> dict[str, int]:
    """`total` rows shared over groups of the sizes given: `floor` to each, or all it has, then one at a time to
    the group that has least of its size so far, the first of equals in the order given; so a group with none
    is served first. All the rows, when `total` is more than there are; `total` must hold the floors."""
    given = {name: min(floor, size) for name, size in sizes.items()}
    for _ in range(min(total, sum(sizes.values())) - sum(given.values())):
        name = min((name for name in sizes if given[name] < sizes[name]), key=lambda name: Fraction(given[name], sizes[name]))
        given[name] += 1
    return given


def _draw(rows: Sequence[Row], count: int, seed: str) -> list[Row]:
    """`count` of the rows by the seed, each standing for the rows not drawn."""
    if not count:
        return []
    return [row._replace(weight=row.weight * Fraction(len(rows), count)) for row in random.Random(seed).sample(rows, count)]


def _draw_links(links: Sequence[Row], total: int, seed: str) -> list[Row]:
    methods = dict(_groups(links, _own_method, METHODS))
    drawn = []
    for method, share in allocate({name: len(rows) for name, rows in methods.items()}, total, MIN_ROWS).items():
        years = dict(_groups(methods[method], lambda row: row.year))
        for year, count in allocate({name: len(rows) for name, rows in years.items()}, share, 0).items():
            drawn += _draw(years[year], count, f"{seed}/{method}/{year}")
    return drawn


# --- the score ---------------------------------------------------------------------------------------------


def score(run: Path, plan: Path, name: str, *, commit: str, command: str, final: bool = False, links: int | None = None,
          unlinked: int | None = None, seed: str | None = None, classes: Path | None = None,
          checkout: Path | None = None) -> list[str]:
    """The lines of the score of the plan file `plan` on class `name` of the readings under `run`, as the
    module's docstring says; `command` is the words of the log line. Everything that can be refused without
    a reading is refused first; ValueError (or OSError) for each, and for a table that does not fit the others."""
    run, plan = Path(run), Path(plan)
    _check_request(name, final, links, unlinked, seed)
    head = check_commit(commit, Path(checkout or CHECKOUT))
    by_vote, methods_on = read_plan(plan)
    if final:
        _check_links(FINAL_LINKS if links is None else links, by_vote)
    plan_sha256 = _sha256(plan)
    scope = Scope(Path(classes or CLASSES), name)

    found = [year for year in scope.open_years if _merged_path(run, year, scope.split).is_file()]
    sample = [name for name in ITEM_SAMPLES if _merged_path(run, name, scope.split).is_file()]
    if not found and not sample:
        raise ValueError(f"{run}: no merged table of class {name}")
    tables = {sheet: _parsed(read_table, sheet_paths(run, sheet, scope.split)[1]) for sheet in found + sample}
    weights = {sheet: _read_weights(path, tables[sheet]) for sheet in found + sample
               if (scope.sealed or sheet == STRETCH_SAMPLE)
               and (path := run / "sheets" / f"{sheet}-{scope.split}-weights.tsv").is_file()}

    on = ",".join(method for method in METHODS if method in methods_on)
    said = [f"score: class={name} commit={head} plan sha256={plan_sha256} methods on={on}"]
    if scope.sealed:
        before = _log_run(run, [_now(), name, head, plan_sha256, seed or "", command])
        said.append(f"sealed readings ({name}); times this class was scored before: {before}")
    else:
        said.append("development readings: the rules are adjusted on them, so these figures are never a score")

    joined = _Joined()
    for sheet in found + sample:
        _join(joined, scope, sheet, _merged_path(run, sheet, scope.split), tables[sheet], weights.get(sheet, {}), by_vote)

    said += _said_of_rows(joined, scope, found, sample, by_vote)
    said += [f"weights: {year} rows named={len(named)} of {len(tables[year])}, the rest weigh 1"
             for year, named in weights.items()] or ["weights: every row weighs 1"]

    made = [row for row in joined.votes if row.line["state"] in LINK_STATES]
    would = _would(made, [row for row in joined.votes if row.line["state"] == SUGGESTION])
    left = [row for row in joined.votes if row.line["state"] == NO_ITEM_SUGGESTION
            or (row.line["state"] == UNLINKED and not row.line["linked"])]
    roles = joined.votes
    if final:
        pools = len(made), len(left)
        made = _draw_links(made, FINAL_LINKS if links is None else links, seed)
        left = _draw(left, min(FINAL_UNLINKED if unlinked is None else unlinked, len(left)), f"{seed}/unlinked")
        would, roles = [], made + left
        said.append(f"drawn by the seed {_flat(seed)}: links={len(made)} of {pools[0]}, unlinked={len(left)} of {pools[1]}")

    def named(method: str) -> str:
        return method if method == NOTHING_PROPOSED else f"{method} ({'on' if method in methods_on else 'off'})"

    said += ["", "Counts are of rows. A rate weighs each row by one over its chance of being drawn; the interval is Wilson's at 95%",
             "on the effective count of the rows. A consent vote is one row, right when the one item the reader named is among its",
             "items; its items are judged one at a time in the samples' tables."]
    for title, rows, method_of, verdict in (("links", made, _own_method, _verdict), ("suggestions", would, _method, _proposed)):
        said.append("")
        if final and title == "suggestions":
            said.append("suggestions: no part of the final check")
            continue
        said += [_links_line(f"{title} {named(method)}", group, verdict)
                 for method, group in _groups(rows, method_of, METHODS)]
        said += [_links_line(f"{title} {year}", group, verdict) for year, group in _groups(rows, lambda row: row.year)]
        said.append(_links_line(f"{title} all", rows, verdict))
        consent = [row for row in rows if title == "links" and _own_method(row) in CONSENT_METHODS and not row.unsure]
        if consent:
            held, only = sum(_verdict(row) == RIGHT for row in consent), sum(map(_only_proposed, consent))
            said.append(f"consent votes by the item the reader named: linked={held} only proposed={only} "
                        f"neither={len(consent) - held - only}")

    for sheet, words in ((CONSENT_SAMPLE, "item"), (STRETCH_SAMPLE, "stretch item")):
        if sheet == STRETCH_SAMPLE and sheet not in sample:
            continue
        said.append("")
        for title, holds in (("proposed", True), ("left out", False)):
            rows = [row for row in joined.items[sheet] if (row.asks in row.line["numbers"]) == holds]
            said += [_links_line(f"{words} {title} {named(method)}", group)
                     for method, group in _groups(rows, _method, METHODS)]
            said.append(_links_line(f"{words} {title} all", rows))

    said.append("")
    for title, state in (("unlinked", UNLINKED), ("no item suggested", NO_ITEM_SUGGESTION)):
        rows = [row for row in left if row.line["state"] == state]
        said += [_unlinked_line(f"{title} {reason}", group)
                 for reason, group in _groups(rows, lambda row: str(row.line["reason"] or "(no reason)"))]
        said.append(_unlinked_line(f"{title} all", rows))

    said.append("")
    roles = [row for row in roles if row.line["role"]]
    said += [_role_line(f"role {role}", group) for role, group in _groups(roles, lambda row: row.line["role"])]
    said.append(_role_line("role all", roles))

    said.append("")
    said.append(f"The gate: at least {MIN_ROWS} right or wrong rows, and {float(100 * METHOD_BAR):g}% of a method's or "
                f"{float(100 * WHOLE_BAR):g}% of the whole's.")
    return said + _gate(made, [row for row in would if row.line["state"] == SUGGESTION], joined.items, methods_on)


def _said_of_rows(joined: _Joined, scope: Scope, found: Sequence[str], samples: Sequence[str],
                  by_vote: dict[int, dict]) -> list[str]:
    """What was read and what was not, as counts."""
    unread = [line for line in by_vote.values() if line["vote_id"] not in joined.read and scope.left_out(line["clip"]) is None]
    in_read = Counter(line["state"] for line in unread if scope.clips[line["clip"]][0] in found)
    states = Counter(row.line["state"] for row in joined.votes)
    linked = sum(1 for row in joined.votes if row.line["state"] == UNLINKED and row.line["linked"])
    scored = (*LINK_STATES, SUGGESTION, UNLINKED, NO_ITEM_SUGGESTION)
    other = [f"{state}={states[state]}" for state in STATES if states[state] and state not in scored]
    other += [f"unlinked with a stored link={linked}"] if linked else []
    said = [f"years read: {' '.join(found) or '-'}"]
    for words, years in (("no merged table", [year for year in scope.open_years if year not in found]),
                         ("every meeting spent, not opened", [year for year in scope.years if year not in scope.open_years])):
        if years:
            said.append(f"{words}: {' '.join(years)}")
    said.append(f"rows: which item={len(joined.votes) + joined.no_line} joined to a plan line={len(joined.votes)} "
                f"no plan line={joined.no_line}")
    said.append("left out by clip: " + " ".join(f"{reason}={joined.left_out[reason]}" for reason in LEFT_OUT))
    said.append(f"one-item rows of the year batches={joined.batch_items}, in no table: the consent sample is the drawn one")
    for name in ITEM_SAMPLES:
        words, rows, lost = name.replace("-", " "), joined.items[name], joined.sample_no_line[name]
        if name not in samples:
            said.append(f"{words}: no merged table")
            continue
        moved = sum(1 for row in rows if (row.asks in row.line["numbers"]) != (row.side == "proposal"))
        said.append(f"{words}: one-item rows={len(rows) + lost} joined to a plan line={len(rows)} no plan line={lost}")
        said.append(f"{words}: rows whose side the plan has changed since the draw={moved}")
    said.append(f"plan lines with no reading: {len(unread)} (years with no merged table={len(unread) - in_read.total()}, "
                f"years read={in_read.total()}" +
                (": " + " ".join(f"{state}={in_read[state]}" for state in STATES if in_read[state]) if in_read else "") + ")")
    said.append("in no table, by state: " + (" ".join(other) or "-"))
    return said
