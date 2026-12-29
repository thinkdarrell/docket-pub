"""The figures of M8 (plan `birmingham-vote-linking-fixes`): the rematch with `token_after_vote` beside the
rematch before it, the rehearsal rows after the mend, and what the held meetings hold to draw from.

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m8-scripts/03-figures.py > .../m8-figures.txt

Reads the proposals files `m8-scripts/02-rematch.sh` wrote (`$OLD/out3/m8/`, `$NEW/out/m8/`) and those of the
milestones before (`$OLD/out3/m4/`, `$NEW/out/`), and the committed keyed table of the rehearsal sample. It
opens no database and writes nothing.

Of the held classes (`held_out`, `reserve`) of the new copy it prints sums only: no line, vote id, clip,
item or evidence. Of the new copy's `tuning` file and of every file of the old copy (whose three years
were read in full by the pilot) it names the votes whose proposal changed. Lines of 2009 and 2014 are
passed over by program in everything it counts or shows.
"""
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

from docket.analysis.vote_item_match import METHODS, REASONS
from docket.services.pilot_snapshot import meeting_class

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
HERE = Path(__file__).resolve().parent.parent
CLASSES = ("tuning", "held_out", "reserve")
FRESH = ("2013", "2018", "2021")
OLD_YEARS = ("2010", "2016", "2022")
FINAL = {"consent_section": 100, "text": 60, "amount": 40, "case_number": 40, "cited_number": 40, "text+order": 40,
         "text+series": 40}
CAP = 3
SAME = ("proposal", "method", "reason", "item_ids", "other_rows", "evidence")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, klass, years):
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert all(line["class"] == klass and meeting_class(line["clip"]) == klass for line in lines)
    return [line for line in lines if line["meeting_date"][:4] in years], len(lines)


def sums(label, of):
    votes, links = Counter(), Counter()
    capped = 0
    for line in of:
        if line["proposal"] == "link":
            votes[line["method"]] += 1
            links[line["method"]] += len(line["item_ids"])
            if line["method"] == "consent_section":
                capped += min(CAP, len(line["item_ids"]))
    proposals = Counter(line["proposal"] for line in of)
    reasons = Counter(line["reason"] for line in of if line["proposal"] != "link")
    print("%s: votes=%d meetings=%d link=%d no_item=%d unlinked=%d" % (
        label, len(of), len({line["clip"] for line in of}), proposals["link"], proposals["no_item"], proposals["unlinked"]))
    print("%s: votes linked by method: %s" % (label, " ".join("%s=%d" % (m, votes[m]) for m in METHODS)))
    print("%s: links by method: %s" % (label, " ".join("%s=%d" % (m, links[m]) for m in METHODS)))
    print("%s: no link by reason: %s" % (label, " ".join("%s=%d" % (r, reasons[r]) for r in REASONS)))
    return links, capped


def changed(before, after):
    was = {line["vote_id"]: line for line in before}
    assert len(was) == len(before) == len(after) and {line["vote_id"] for line in after} == set(was)
    return [(was[line["vote_id"]], line) for line in after if any(was[line["vote_id"]][k] != line[k] for k in SAME)]


def what(line):
    if line["proposal"] == "link":
        return "link %s items %s" % (line["method"], ",".join(str(i) for i in line["item_ids"]))
    return "%s %s%s" % (line["proposal"], line["reason"], " (%s)" % line["evidence"] if line["evidence"] else "")


def main():
    print("# Plan birmingham-vote-linking-fixes, M8: the rematch with `token_after_vote`, the rehearsal rows after it,")
    print("# and what the held meetings hold. Of the held classes of the fresh years: sums only. 2009 and 2014 are passed")
    print("# over by program in every figure.")
    print()
    print("sha256 of src/docket/analysis/vote_item_match.py: %s" % sha(Path("src/docket/analysis/vote_item_match.py")))
    print("sha256 of src/docket/analysis/vote_passage.py: %s" % sha(Path("src/docket/analysis/vote_passage.py")))
    print()
    print("## 1. The proposals files, before M8 and after (m8-scripts/02-rematch.sh)")
    print()
    pairs = {}
    for copy, before_dir, after_dir, years in (("old", OLD / "out3" / "m4", OLD / "out3" / "m8", OLD_YEARS),
                                               ("new", NEW / "out", NEW / "out" / "m8", FRESH)):
        for klass in CLASSES:
            name = "proposed-links-%s.jsonl" % klass
            b, a = before_dir / name, after_dir / name
            same = b.read_bytes() == a.read_bytes()
            before, total = read(b, klass, years)
            after, total_after = read(a, klass, years)
            assert total == total_after
            pairs[copy, klass] = (before, after)
            print("%s copy, %s: lines=%d of the years %s=%d | before sha256 %s | after sha256 %s | %s" % (
                copy, klass, total, ", ".join(years), len(after), sha(b)[:16], sha(a)[:16],
                "byte for byte the same" if same else "DIFFERENT"))
            print("%s copy, %s: votes of those years whose proposal changes=%d" % (copy, klass, len(changed(before, after))))
    print()
    print("## 2. The votes whose proposal changes (the new copy's tuning meetings and the old copy)")
    print()
    for (copy, klass), (before, after) in pairs.items():
        if copy == "new" and klass != "tuning":
            continue
        for was, now in changed(before, after):
            print("%s copy, %s, %s clip %s vote %d (index %d, unit %d): %s -> %s" % (
                copy, klass, now["meeting_date"], now["clip"], now["vote_id"], now["index"], now["unit"], what(was), what(now)))
    print("held classes of the new copy: votes whose proposal changes=%d (a count; none is shown)" % sum(
        len(changed(*pairs["new", k])) for k in ("held_out", "reserve")))
    print("the old copy, the three classes together: votes whose proposal changes=%d" % sum(
        len(changed(*pairs["old", k])) for k in CLASSES))
    print()
    print("## 3. The rematch after M8, by class and year")
    print()
    for klass in CLASSES:
        after = pairs["old", klass][1]
        for year in OLD_YEARS:
            sums("old copy %s %s" % (klass, year), [line for line in after if line["meeting_date"][:4] == year])
        sums("old copy %s, the three years" % klass, after)
    sums("old copy, every class", [line for k in CLASSES for line in pairs["old", k][1]])
    print()
    held = {}
    for klass in CLASSES:
        before, after = pairs["new", klass]
        for year in FRESH:
            sums("new copy %s %s" % (klass, year), [line for line in after if line["meeting_date"][:4] == year])
        held[klass] = sums("new copy %s, the three years" % klass, after)
        print("new copy %s, the three years, before M8: link=%d unlinked=%d" % (
            klass, sum(line["proposal"] == "link" for line in before), sum(line["proposal"] == "unlinked" for line in before)))
    print()
    print("## 4. The rehearsal rows after the mend: ADJUSTED ON. `token_after_vote` was fitted to rows 120 and 144 of")
    print("## this very sample, so nothing below is a score; it is what the same 155 rows show with the mend in place.")
    print()
    rows = list(csv.DictReader((HERE / "rehearsal-sample.tsv").open(encoding="utf-8"), delimiter="\t"))
    now = {line["vote_id"]: line for line in pairs["new", "tuning"][1]}
    by_method, queue, moved = {}, Counter(), []
    for row in rows:
        line = now[int(row["vote_id"])]
        kept = (line["proposal"] == row["proposal"] and (line["method"] or "") == row["method"]
                and (line["reason"] or "") == row["reason"]
                and (row["proposal"] != "link" or int(row["item_id"]) in line["item_ids"]))
        if row["proposal"] == "link":
            if kept:
                by_method.setdefault(row["method"], Counter())[row["proposed"]] += 1
            else:
                assert row["proposed"] == "wrong" and line["proposal"] == "unlinked", row["n"]
                queue["should link"] += 1
                moved.append("row %s (clip %s vote %s): link %s item %s, proposed %s by M7 -> %s | now a vote with no link "
                             "that should link" % (row["n"], row["clip"], row["vote_id"], row["method"], row["printed_number"],
                                                   row["proposed"], what(line)))
        else:
            assert kept, row["n"]
            if row["proposal"] == "unlinked":
                queue[row["proposed"]] += 1
    print("rows=%d | rows whose proposal changes=%d" % (len(rows), len(moved)))
    for line in moved:
        print("  " + line)
    total = Counter()
    for method in METHODS:
        if method in by_method:
            c = by_method[method]
            n = sum(c.values())
            total.update(c)
            print("  %s: rows=%d right=%d wrong=%d | threshold %d | %s" % (
                method, n, c["right"], c["wrong"], math.ceil(0.95 * n),
                "under 20 rows: too small to show 95%" if n < 20 else ("meets" if c["right"] >= math.ceil(0.95 * n) else "DOES NOT MEET")))
    n = sum(total.values())
    print("  all links: rows=%d right=%d wrong=%d | threshold %d (97%%) | %.1f%%" % (
        n, total["right"], total["wrong"], math.ceil(0.97 * n), 100 * total["right"] / n))
    print("  before the mend (m7-figures.txt): all links: rows=107 right=105 wrong=2")
    print("  votes with no link: rows=%d %s" % (sum(queue.values()), " ".join("%s=%d" % kv for kv in sorted(queue.items()))))
    print("  before the mend (m7-figures.txt): votes with no link: rows=30 right=25 should link=5")
    print()
    print("## 5. What the held meetings of 2013, 2018 and 2021 hold to draw from (sums only)")
    print()
    together = Counter()
    capped = 0
    for klass in ("held_out", "reserve"):
        links, cap = held[klass]
        together.update(links)
        capped += cap
        print("%s: links by method: %s | consent links with at most %d of one consent vote=%d" % (
            klass, " ".join("%s=%d" % (m, links[m]) for m in METHODS), CAP, cap))
        print("%s: votes left `token_after_vote`=%d" % (klass, sum(
            line["reason"] == "token_after_vote" for line in pairs["new", klass][1])))
    print("held_out and reserve together: links by method: %s" % " ".join("%s=%d" % (m, together[m]) for m in METHODS))
    print("the final sample's sizes (the plan's M9) against what the held meetings of the three years hold:")
    for method, size in FINAL.items():
        there = capped if method == "consent_section" else together[method]
        print("  %s: asked %d, there are %d%s: drawn %d; %s" % (
            method, size, together[method],
            " (%d under the cap of %d a consent vote)" % (capped, CAP) if method == "consent_section" else "",
            min(size, there), "20 rows or more" if min(size, there) >= 20 else "UNDER 20 rows"))
    print("  other methods: %s" % " ".join("%s=%d" % (m, together[m]) for m in METHODS if m not in FINAL))
    for klass in ("held_out", "reserve"):
        links, cap = held[klass]
        print("  %s alone: %s" % (klass, " ".join("%s=%d%s" % (
            m, cap if m == "consent_section" else links[m], "" if min(FINAL[m], cap if m == "consent_section" else links[m]) >= 20
            else " (under 20)") for m in FINAL)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
