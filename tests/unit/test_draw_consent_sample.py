"""docs/research/2027-01-01-vote-links-finish/draw_consent_sample.py: which per-item queue lines a draw takes, and the
chance each had. The second rules milestone of plan `birmingham-vote-rulings` added the draw of the items by `consent_stretch`
alone; the consent sample's own draw, made before it, leaves them out. The queue files are built here; the script opens no
reading and its counts name no row.
"""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "research" / "2027-01-01-vote-links-finish" / "draw_consent_sample.py"


@pytest.fixture(scope="module")
def draw():
    spec = importlib.util.spec_from_file_location("draw_consent_sample", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _clips(name: str, count: int, *, spent: str = "no") -> list[str]:
    """Clips of the classes file, of a class, in its order."""
    lines = [line.split("\t") for line in SCRIPT.with_name("meeting-classes.tsv").read_text(encoding="utf-8").splitlines()]
    place = {column: lines[0].index(column) for column in lines[0]}
    found = [cells[place["clip"]] for cells in lines[1:] if cells[place["class"]] == name and cells[place["spent"]] == spent]
    return [clip for clip in found if clip not in {"453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"}][:count]


def _line(vote: int, clip: str, year: int, asks: int, *, method="consent_stretch", side="proposal", state="consent_differs") -> dict:
    return {"vote_id": vote, "clip": clip, "meeting_date": f"{year}-03-04", "index": 0, "state": state, "method": method,
            "asks": str(asks), "side": side}


@pytest.fixture
def queue(tmp_path):
    """Two years of two classes: of `held_out` forty items in 2019 and four in 2020, of `tuning` five; and lines of other kinds."""
    held, tuning, (spent,) = _clips("held_out", 4), _clips("tuning", 1), _clips("held_out", 1, spent="yes")
    lines = {2019: [_line(vote, held[vote % 2], 2019, n) for vote in (1, 2) for n in range(20)]
             + [_line(7, tuning[0], 2019, n) for n in range(5)] + [_line(8, "453", 2019, 1), _line(9, spent, 2019, 1)],
             2020: [_line(3, held[2], 2020, n) for n in range(4)]
             + [_line(4, held[3], 2020, n, method="consent_section", side=side) for side in ("links", "proposal") for n in range(3)]
             + [_line(5, held[3], 2020, 1, state="unlinked")]}
    for year, of_year in lines.items():
        (tmp_path / f"queue-{year}.jsonl").write_text("".join(json.dumps(line) + "\n" for line in of_year) + "\n", encoding="utf-8")
    return tmp_path


def _run(draw, capsys, *words) -> tuple[int, list[dict], str]:
    status = draw.main([str(word) for word in words])
    printed = capsys.readouterr()
    return status, [json.loads(line) for line in printed.out.splitlines()], printed.err


def _stretch(draw, capsys, queue, *words, name="held_out", seed="s1"):
    chances = queue / "drawn.tsv"
    status, lines, said = _run(draw, capsys, queue, "--stretch", "--class", name, "--seed", seed, "--chances", chances, *words)
    rows = [line.split("\t") for line in chances.read_text(encoding="utf-8").splitlines()]
    return status, lines, said, [dict(zip(rows[0], cells)) for cells in rows[1:]]


def test_the_stretch_draw_takes_its_methods_items_of_one_class_and_says_each_ones_chance(draw, capsys, queue):
    status, lines, said, chances = _stretch(draw, capsys, queue, "--rows", "14", "--least", "3")
    assert status == 0 and len(lines) == 14
    assert {line["method"] for line in lines} == {"consent_stretch"} and {line["vote_id"] for line in lines} <= {1, 2, 3}
    # Three of each year at least, the rest to the year with least of its own drawn: 10 or 11 of 40, and 3 or 4 of 4.
    drawn = Counter(line["meeting_date"][:4] for line in lines)
    assert drawn["2020"] >= 3 and drawn["2019"] == 14 - drawn["2020"]
    assert {(row["vote_id"], row["asks"]) for row in chances} == {(str(line["vote_id"]), line["asks"]) for line in lines}
    assert {(row["class"], row["year"], row["drawn"], row["pool"]) for row in chances} == {
        ("held_out", "2019", str(drawn["2019"]), "40"), ("held_out", "2020", str(drawn["2020"]), "4")}
    # In the order of the queue files, and counts only on the other stream.
    assert lines == sorted(lines, key=lambda line: (line["meeting_date"], line["vote_id"], int(line["asks"])))
    assert said.splitlines()[0] == "pool: 44 lines; drawn: 14" and lines[0]["clip"] not in said.split()


def test_a_class_and_a_seed_draw_the_same_rows_twice_and_others_for_another_seed(draw, capsys, queue):
    one = _stretch(draw, capsys, queue, "--rows", "14")
    assert _stretch(draw, capsys, queue, "--rows", "14") == one
    assert any(_stretch(draw, capsys, queue, "--rows", "14", seed=f"s{n}")[1] != one[1] for n in (2, 3))
    _status, tuning, _said, _chances = _stretch(draw, capsys, queue, "--rows", "4", name="tuning")
    assert {line["vote_id"] for line in tuning} == {7}


def test_a_split_is_drawn_by_class_and_year_with_no_twin_and_no_spent_meeting(draw, capsys, queue):
    chances = queue / "drawn.tsv"
    _status, lines, _said = _run(draw, capsys, queue, "--stretch", "--split", "held", "--seed", "s1", "--chances", chances, "--rows", "44")
    assert len(lines) == 44 and not {8, 9} & {line["vote_id"] for line in lines}


def test_more_rows_than_there_are_takes_all_and_fewer_than_the_floors_is_refused(draw, capsys, queue):
    assert len(_stretch(draw, capsys, queue, "--rows", "100")[1]) == 44
    with pytest.raises(ValueError, match="--rows is at least 6: 3 of each of 2 strata"):
        _stretch(draw, capsys, queue, "--rows", "5")


@pytest.mark.parametrize("words", [["--stretch", "--seed", "s"], ["--stretch", "--chances", "x"], [], ["--weights", "run"]])
def test_what_a_draw_needs_is_asked_for(draw, capsys, queue, words):
    with pytest.raises(SystemExit) as stopped:
        draw.main([*([str(queue)] if "--stretch" in words else []), *words])
    assert stopped.value.code == 2


def test_the_consent_sample_leaves_the_stretchs_items_out(draw, capsys, queue):
    status, lines, said = _run(draw, capsys, queue, "--split", "held", "--per-meeting", "9")
    assert status == 0 and {(line["vote_id"], line["method"]) for line in lines} == {(4, "consent_section")} and len(lines) == 6
    assert said.startswith("pool: 6 lines (proposal 3, links 3)")


def test_the_weights_are_the_chances_by_the_row_numbers_of_the_sheet(draw, capsys, queue, tmp_path):
    _status, lines, _said, chances = _stretch(draw, capsys, queue, "--rows", "14")
    run = tmp_path / "run"
    (run / "sheets").mkdir(parents=True)
    table = run / "sheets" / "stretch-sample-held-rows.tsv"
    rows = [f"{n}\t{line['vote_id']}\t{line['asks']}" for n, line in enumerate(reversed(lines), start=1)]
    table.write_text("n\tid\tasks\n" + "\n".join(rows) + "\n", encoding="utf-8")
    words = ("--weights", run, "--split", "held", "--chances", queue / "drawn.tsv")
    status, _lines, said = _run(draw, capsys, *words)
    assert (status, said) == (0, "weights=14 rows or drawn lines with no partner=0\n")
    written = [line.split("\t") for line in (run / "sheets" / "stretch-sample-held-weights.tsv").read_text().splitlines()]
    assert [cells[0] for cells in written] == [str(n) for n in range(1, 15)]
    chance = {(row["vote_id"], row["asks"]): int(row["drawn"]) / int(row["pool"]) for row in chances}
    for cells, line in zip(written, reversed(lines), strict=True):
        assert float(cells[1]) == pytest.approx(chance[str(line["vote_id"]), line["asks"]], abs=1e-9)
    # A drawn line the sheet does not have is said, and the status with it.
    table.write_text("n\tid\tasks\n" + "\n".join(rows[1:]) + "\n", encoding="utf-8")
    status, _lines, said = _run(draw, capsys, *words)
    assert (status, said) == (1, "weights=13 rows or drawn lines with no partner=1\n")
