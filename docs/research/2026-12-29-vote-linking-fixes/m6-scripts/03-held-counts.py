"""What the held meetings of 2013, 2018 and 2021 hold to draw from, counts only (plan
`birmingham-vote-linking-fixes`, M6).

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m6-scripts/03-held-counts.py

It sums `$NEW/out/proposed-links-held_out.jsonl` and `proposed-links-reserve.jsonl` by class, year,
proposal and method, and the tuning file the same way beside them. It prints no line of any file,
no vote id, no clip, no item and no evidence: sums only. The lines of 2009 and 2014 are passed over
and counted.
"""
import json
import sys
from collections import Counter
from pathlib import Path

from docket.analysis.vote_item_match import METHODS
from docket.services.pilot_snapshot import meeting_class

NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
YEARS = ("2013", "2018", "2021")
FINAL = {"consent_section": 100, "text": 60, "amount": 40, "case_number": 40, "cited_number": 40, "text+order": 40,
         "text+series": 40}
CAP = 3


def read(klass):
    lines = [json.loads(line) for line in (NEW / "out" / ("proposed-links-%s.jsonl" % klass)).read_text(encoding="utf-8").splitlines()]
    assert all(line["class"] == klass and meeting_class(line["clip"]) == klass for line in lines)
    return lines


def tell(label, lines):
    of = [line for line in lines if line["meeting_date"][:4] in YEARS]
    links = Counter()
    votes = Counter()
    capped = 0
    for line in of:
        if line["proposal"] == "link":
            votes[line["method"]] += 1
            links[line["method"]] += len(line["item_ids"])
            if line["method"] == "consent_section":
                capped += min(CAP, len(line["item_ids"]))
    proposals = Counter(line["proposal"] for line in of)
    print("%s: lines=%d of 2009 and 2014, passed over=%d | of the three years: votes=%d meetings=%d link=%d no_item=%d unlinked=%d" % (
        label, len(lines), len(lines) - len(of), len(of), len({line["clip"] for line in of}), proposals["link"],
        proposals["no_item"], proposals["unlinked"]))
    print("%s: links by method: %s" % (label, " ".join("%s=%d" % (m, links[m]) for m in METHODS)))
    print("%s: votes linked by method: %s" % (label, " ".join("%s=%d" % (m, votes[m]) for m in METHODS)))
    print("%s: consent links with at most %d of one consent vote=%d" % (label, CAP, capped))
    for year in YEARS:
        y = [line for line in of if line["meeting_date"][:4] == year]
        yl = Counter()
        for line in y:
            if line["proposal"] == "link":
                yl[line["method"]] += len(line["item_ids"])
        print("%s %s: votes=%d meetings=%d unlinked=%d no_item=%d | links: %s" % (
            label, year, len(y), len({line["clip"] for line in y}), sum(line["proposal"] == "unlinked" for line in y),
            sum(line["proposal"] == "no_item" for line in y), " ".join("%s=%d" % (m, yl[m]) for m in METHODS if yl[m])))
    return links, capped


def main():
    held_out, reserve, tuning = read("held_out"), read("reserve"), read("tuning")
    tell("held_out", held_out)
    tell("reserve", reserve)
    links, capped = tell("held_out and reserve together", [*held_out, *reserve])
    print("the final sample's sizes (the plan's M9) against what the held meetings of the three years hold:")
    for method, size in FINAL.items():
        there = capped if method == "consent_section" else links[method]
        print("  %s: asked %d, there are %d%s: drawn %d; %s" % (
            method, size, links[method], " (%d under the cap of %d a consent vote)" % (capped, CAP) if method == "consent_section" else "",
            min(size, there), "20 rows or more" if min(size, there) >= 20 else "UNDER 20 rows"))
    others = [m for m in METHODS if m not in FINAL]
    print("  other methods: %s" % " ".join("%s=%d" % (m, links[m]) for m in others))
    tell("tuning (what the rehearsal sample was drawn from)", tuning)
    return 0


if __name__ == "__main__":
    sys.exit(main())
