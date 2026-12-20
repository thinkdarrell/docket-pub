"""Totals of the paired comparison, and the check that every evidence quote is in the source text.

Run from the repository root: python3 docs/research/2026-12-19-summary-recheck/tally.py
"""
import glob, json, os, re
from collections import Counter

D = os.path.dirname(os.path.abspath(__file__))
SRC = {"2026-12-15": "agenda-2046", "2026-12-08": "agenda-2045", "2026-12-01": "agenda-2043",
       "2026-11-24": "agenda-2041", "2026-11-17": "agenda-2039", "2026-09-01": "minutes-2008",
       "2026-09-08": "minutes-2009", "2026-09-15": "minutes-2010", "2026-09-22": "minutes-2011",
       "2026-09-29": "minutes-2014"}
NO_QUOTE = ("accurate_informative", "no_line", "not_found")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


tot = {t: {"old": Counter(), "new": Counter(), "better": Counter()} for t in ("agenda", "minutes")}
for p in sorted(glob.glob(f"{D}/grades/*.json")):
    date = os.path.basename(p)[:-5]
    test = SRC[date].split("-")[0]
    src = norm(open(f"{D}/sources/{SRC[date]}.txt").read())
    rows = json.load(open(p))
    c = {"old": Counter(), "new": Counter()}
    b = Counter()
    quotes = matched = 0
    for r in rows:
        for w in ("old", "new"):
            c[w][r[w]["verdict"]] += 1
            if r[w]["verdict"] not in NO_QUOTE:
                quotes += 1
                matched += len(r[w]["quote"]) > 10 and norm(r[w]["quote"]) in src
        b[r["better"]] += 1
    for w in ("old", "new"):
        tot[test][w] += c[w]
    tot[test]["better"] += b
    print(date, test, len(rows), "items; quotes matched", matched, "of", quotes, "| better", dict(b))
    print("   old", dict(c["old"]))
    print("   new", dict(c["new"]))
for t in tot:
    print("TOTAL", t)
    for w in ("old", "new", "better"):
        print("  ", w, dict(tot[t][w]))
