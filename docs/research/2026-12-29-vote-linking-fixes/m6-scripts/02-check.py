"""The rehearsal sample checked by program (plan `birmingham-vote-linking-fixes`, M6).

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m6-scripts/02-check.py

It reads the three files of the rehearsal sample and `$NEW/out/meetings.txt` and prints sums,
classes, years, sizes and hashes. It prints no row, no vote id, no clip, no item and no word of
the minutes; the session that ran it opened none of the three files. Each `assert` is a thing the
sample must hold: every row of a tuning meeting of 2013, 2018 or 2021, and nothing filled in.
"""
import csv
import hashlib
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

from batches import batches

from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_pilot import BLIND_LINK_COLUMNS, LINK_COLUMNS

NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
PREFIX = NEW / "out" / "rehearsal-sample"
YEARS = ("2013", "2018", "2021")
LEFT_OUT = ("2009", "2014")


def table(path, columns):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    assert tuple(rows[0].keys()) == columns, path.name
    return rows


def line(counter, order=None):
    keys = order if order is not None else sorted(counter)
    return " ".join("%s=%d" % (key, counter[key]) for key in keys if counter[key] or order is None)


def main():
    keyed = table(Path(str(PREFIX) + ".tsv"), LINK_COLUMNS)
    blind = table(Path(str(PREFIX) + "-blind.tsv"), BLIND_LINK_COLUMNS)
    sheet = Path(str(PREFIX) + "-blind.md").read_text(encoding="utf-8")
    listed = {}
    for entry in (NEW / "out" / "meetings.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\d{4})-\d\d-\d\d clip (\S+) \S+ (\S+) ", entry)
        if m:
            listed[m.group(2)] = (m.group(1), m.group(3))

    print("rows: keyed=%d blind=%d" % (len(keyed), len(blind)))
    assert [(r["n"], r["vote_id"], r["clip"], r["meeting_date"]) for r in keyed] == [
        (r["n"], r["vote_id"], r["clip"], r["meeting_date"]) for r in blind]
    assert [r["n"] for r in keyed] == [str(i) for i in range(1, len(keyed) + 1)]
    print("the two tables hold the same rows in one order, numbered from 1: yes")

    clips = {r["clip"] for r in keyed}
    classes = Counter(meeting_class(clip) for clip in clips)
    assert set(classes) == {"tuning"}, classes
    assert all(listed[clip][1] == "tuning" for clip in clips)
    print("meetings with a row: %d; by class (the arithmetic of the clip id, and meetings.txt agrees): %s" % (len(clips), line(classes)))
    years = Counter(r["meeting_date"][:4] for r in keyed)
    assert set(years) <= set(YEARS), years
    assert all(listed[r["clip"]][0] == r["meeting_date"][:4] for r in keyed)
    assert not any(r["meeting_date"][:4] in LEFT_OUT for r in keyed)
    print("rows by year: %s; rows of 2009 or 2014: %d" % (line(years), sum(years[y] for y in LEFT_OUT)))
    print("meetings with a row by year: %s" % line(Counter(listed[clip][0] for clip in clips)))
    tuning = Counter(year for year, klass in listed.values() if klass == "tuning" and year in YEARS)
    print("tuning meetings of the three years in meetings.txt (with or without votes): %s" % line(tuning))

    links = [r for r in keyed if r["proposal"] == "link"]
    none = [r for r in keyed if r["proposal"] != "link"]
    assert all(r["item_id"] and r["method"] == r["stratum"] for r in links)
    assert all(not r["item_id"] and not r["method"] for r in none)
    print("links=%d votes with no link=%d (proposed unlinked=%d, proposed no_item=%d)" % (
        len(links), len(none), sum(r["proposal"] == "unlinked" for r in none), sum(r["proposal"] == "no_item" for r in none)))
    print("rows by stratum: %s" % line(Counter(r["stratum"] for r in keyed)))
    print("links by method: %s" % line(Counter(r["method"] for r in links)))
    for year in YEARS:
        of = [r for r in keyed if r["meeting_date"][:4] == year]
        print("%s: rows=%d links=%d (%s) | proposed unlinked=%d | proposed no_item=%d | meetings=%d" % (
            year, len(of), sum(r["proposal"] == "link" for r in of),
            line(Counter(r["method"] for r in of if r["proposal"] == "link")),
            sum(r["proposal"] == "unlinked" for r in of), sum(r["proposal"] == "no_item" for r in of),
            len({r["clip"] for r in of})))
    assert all((r["stratum"] == "no_item") == (r["proposal"] == "no_item") for r in none)
    assert all(r["stratum"] == r["meeting_date"][:4] for r in none if r["proposal"] == "unlinked")

    consent = [r for r in links if r["method"] == "consent_section"]
    per_vote = Counter(r["vote_id"] for r in consent)
    assert max(per_vote.values(), default=0) <= 2
    print("consent rows=%d, of %d consent votes in %d meetings; most rows of one consent vote=%d; consent votes by year: %s" % (
        len(consent), len(per_vote), len({r["clip"] for r in consent}), max(per_vote.values(), default=0),
        line(Counter(r["meeting_date"][:4] for r in {r["vote_id"]: r for r in consent}.values()))))
    assert all(bool(b["asks"]) == (k["method"] == "consent_section") for b, k in zip(blind, keyed))
    print("blind rows that ask about one item=%d, that ask which item=%d" % (
        sum(bool(b["asks"]) for b in blind), sum(not b["asks"] for b in blind)))
    votes = Counter(r["vote_id"] for r in keyed)
    print("distinct votes=%d; votes with more than one row=%d" % (len(votes), sum(n > 1 for n in votes.values())))
    per_meeting = sorted(Counter(r["clip"] for r in keyed).values())
    print("rows of one meeting: fewest=%d median=%s most=%d" % (per_meeting[0], statistics.median(per_meeting), per_meeting[-1]))

    assert all(b["item"] == b["quote"] == b["note"] == "" for b in blind)
    assert all(k["proposed"] == k["quote"] == k["operator"] == k["operator_note"] == "" for k in keyed)
    print("nothing is filled in: the blind table's item, quote and note and the keyed file's proposed, quote, operator and operator_note are empty on every row")

    parts = re.split(r"(?m)^## ", sheet)
    row_parts = [p for p in parts[1:] if re.match(r"\d+\. vote ", p)]
    item_parts = [p for p in parts[1:] if p.startswith("Items of clip ")]
    assert len(row_parts) == len(keyed) and len(row_parts) + len(item_parts) == len(parts) - 1
    size = lambda texts: sum(len(("## " + t).encode("utf-8")) for t in texts)
    print("the sheet: bytes=%d | its %d rows=%d bytes (longest row=%d, median=%d) | the items of its %d meetings=%d bytes (longest=%d)" % (
        len(sheet.encode("utf-8")), len(row_parts), size(row_parts), max(len(p.encode()) for p in row_parts),
        statistics.median(len(p.encode()) for p in row_parts), len(item_parts), size(item_parts),
        max(len(p.encode()) for p in item_parts)))
    assert {re.match(r"Items of clip (\d+)", p).group(1) for p in item_parts} <= clips
    print("meetings with a row and no `Items of clip` section in the sheet: %d" % (len(clips) - len(item_parts)))
    shown = [int(n) for n in re.findall(r"\[\.\.\. (\d+) characters not shown \.\.\.\]", sheet)]
    print("blocks of the sheet cut to their first and last 1500 characters: %d, holding %d characters not shown (the most in one block=%d)" % (
        len(shown), sum(shown), max(shown, default=0)))
    # What one reader is given to read, by the batches of M7's protocol (batches.py): the rows of its batch as
    # view.py prints them and the items of its batch's meetings as items.py lists them (170 characters each).
    rows_of = {}
    for r in keyed:
        rows_of.setdefault(r["clip"], []).append(int(r["n"]))
    row_bytes = {int(re.match(r"(\d+)\.", p).group(1)): len(("## " + p).encode("utf-8")) for p in row_parts}
    items_short = {re.match(r"Items of clip (\d+)", p).group(1): sum(
        len(line[:170].encode("utf-8")) + 1 for line in p.split("\n") if line.startswith("- ")) for p in item_parts}
    for name, order in (("A", sorted(rows_of, key=int)),
                        ("B", sorted(rows_of, key=lambda clip: hashlib.md5(clip.encode()).hexdigest()))):
        made = batches(order, rows_of, 35)
        print("set %s: batches=%d; rows a batch: %s; bytes a batch (its rows + its meetings' items at 170 characters): %s" % (
            name, len(made), " ".join(str(len(b)) for b in made),
            " ".join("%d+%d" % (sum(row_bytes[n] for _c, n in b), sum(items_short.get(c, 0) for c in {c for c, _n in b}))
                     for b in made)))
    for word in ("consent_section", "cited_number", "case_number", "no_candidate", "two_or_more", "role_unknown",
                 "thin_text", "series_differs", "unlinked", "no_item", "stratum", "text+order", "text+series"):
        assert word not in sheet and all(word not in "\t".join(b.values()) for b in blind), word
    print("the blind sheet and the blind table hold no name of a method, a reason, a proposal or a stratum: yes")
    for end in ("-blind.md", "-blind.tsv", ".tsv"):
        path = Path(str(PREFIX) + end)
        data = path.read_bytes()
        print("$NEW/out/rehearsal-sample%s: bytes=%d lines=%d sha256=%s" % (end, len(data), data.count(b"\n"), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
