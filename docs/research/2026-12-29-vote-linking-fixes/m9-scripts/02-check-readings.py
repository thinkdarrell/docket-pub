"""The coverage of the readings, by program (plan `birmingham-vote-linking-fixes`, M9; M7's
`01-check-readings.py` with `--size`, the size of a batch given to `batches.py`).

    02-check-readings.py --run DIR --sheet FILE --class CLASS [--class CLASS] --size N --readings DIR [--c]

For each batch `batches.py` lays out, the reader's file is DIR/<batch>/readings-<batch>.tsv. Asserted
and printed, with no answer, quotation or note shown: each file holds rows of its own batch only and
every row of it once, each with an answer and a quotation; set A and set B each hold every row of
the sample exactly once. With `--c`, the same of the third reader's files DIR/C-*/readings-C-*.tsv
against the rows named in DIR/C-*/rows.txt. It reads the columns `n`, `item` and `quote` of the
readers' files (whether a cell is empty, not what it holds) and the `n` column of the blind table.
"""

import argparse
import csv
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCHES = HERE.parent / "m6-scripts" / "batches.py"


def rows_of(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def check(name, path, want):
    rows = read(path)
    got = [int(r["n"]) for r in rows]
    assert len(got) == len(set(got)), f"{name}: a row twice"
    assert set(got) <= set(want), f"{name}: rows not of its batch: {sorted(set(got) - set(want))}"
    missing = sorted(set(want) - set(got))
    assert not missing, f"{name}: rows unread: {missing}"
    empty = [int(r["n"]) for r in rows if not r["item"].strip() or not r["quote"].strip()]
    assert not empty, f"{name}: rows with an empty answer or quotation: {empty}"
    print(f"{name}: rows={len(got)} of its batch only, each once, each with an answer and a quotation")
    return got


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--sheet", required=True)
    p.add_argument("--class", dest="cls", required=True, action="append")
    p.add_argument("--size", required=True)
    p.add_argument("--readings", required=True)
    p.add_argument("--c", action="store_true")
    a = p.parse_args()
    readings = Path(a.readings)
    table = Path(a.sheet).with_suffix(".tsv")
    sample = sorted(int(r["n"]) for r in read(table))
    if a.c:
        total = []
        for d in sorted(readings.glob("C-*")):
            want = rows_of((d / "rows.txt").read_text().strip())
            total += check(d.name, d / f"readings-{d.name}.tsv", want)
        assert len(total) == len(set(total)), "a row read by two third readers"
        print(f"set C: rows={len(total)}, each once: {','.join(map(str, sorted(total)))}")
        return
    out = subprocess.run(
        [sys.executable, str(BATCHES), "--run", a.run, "--sheet", a.sheet]
        + [x for c in a.cls for x in ("--class", c)] + ["--size", a.size],
        check=True, capture_output=True, text=True).stdout
    sets = {"A": [], "B": []}
    for line in out.splitlines():
        if "--rows" not in line:
            continue
        name = line.split()[0]
        want = rows_of(line.split("--rows")[1].strip())
        sets[name[0]] += check(name, readings / name / f"readings-{name}.tsv", want)
    for s, got in sets.items():
        assert sorted(got) == sample, f"set {s} is not every row of the sample once"
        print(f"set {s}: rows={len(got)}, every row of the sample ({sample[0]} to {sample[-1]}) exactly once")


if __name__ == "__main__":
    main()
