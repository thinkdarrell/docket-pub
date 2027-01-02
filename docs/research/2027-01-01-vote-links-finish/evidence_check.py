"""For every first write of a row in a reader's calls.log: had the reader opened the minutes at that vote's own
tally before writing? Prints row numbers and counts only (never an answer, a role or a quotation): safe on held batches.

  before  a `mins.py --at` covering the stretch up to the tally ran at least GAP seconds before the row's first write
  mended  the first write came too early, and a later write of the row followed such a call by GAP seconds or more
  early   the first write came less than GAP seconds after the first such call, or before it, and no later write mends it
  other   no `--at` there; the tally's place was opened by --key-lines, --tallies or a pattern search before the write
  never   the minutes of the meeting were not opened before the write at all
"""
import csv, datetime as dt, functools, glob, os, re, shlex, sys
from docket.analysis.minutes_parser import parse_minutes
RUN = os.environ.get("RUN", "/home/user/docket-pub-runs/vote-links"); GAP = 3.0; REACH = 2500
@functools.lru_cache(None)
def tallies(clip):
    return [v.tally_start for v in parse_minutes(open(f"{RUN}/cache/minutes/minutes-{clip}.txt", encoding="utf-8", errors="replace").read()).votes]
@functools.lru_cache(None)
def table(year, split):
    return {int(r["n"]): (r["clip"], int(r["index"])) for r in csv.DictReader(open(f"{RUN}/sheets/{year}-{split}-rows.tsv", newline="", encoding="utf-8"), delimiter="\t")}
def check(log, year, split):
    tab, at, other, writes = table(year, split), {}, {}, {}
    for line in open(log, encoding="utf-8", errors="replace"):
        p = line.rstrip("\n").split("\t", 2)
        if len(p) < 3: continue
        t = dt.datetime.fromisoformat(p[0].replace("Z", "+00:00"))
        if p[1] == "mins.py":
            m = re.match(r"(\d+)\b", p[2].strip())
            if not m: continue
            a = re.search(r"--at (\d+) (\d+)", p[2])
            if a: at.setdefault(m[1], []).append((t, int(a[1]), int(a[1]) + int(a[2])))
            elif "--agenda" not in p[2]: other.setdefault(m[1], []).append(t)
        elif p[1] == "put.py" and "--list" not in p[2]:
            m = re.search(r"--rows \S+ (\d+) ", p[2])
            if m: writes.setdefault(int(m[1]), []).append(t)
    out = {k: [] for k in ("before", "mended", "early", "other", "never")}
    for n, ws in sorted(writes.items()):
        clip, index = tab[n]; off = tallies(clip)[index]
        seen = sorted(t for t, lo, hi in at.get(clip, []) if lo <= off + 50 and hi >= off - REACH)
        if seen and (ws[0] - seen[0]).total_seconds() >= GAP: out["before"].append(n)
        elif seen and any((w - seen[0]).total_seconds() >= GAP for w in ws[1:]): out["mended"].append(n)
        elif [t for t in other.get(clip, []) if (ws[0] - t).total_seconds() >= GAP]: out["other"].append(n)
        elif seen or other.get(clip): out["early"].append(n)
        else: out["never"].append(n)
    return out
if __name__ == "__main__":
    def show(label, r):
        print(label.ljust(34), " ".join(f"{k}={len(v)}" for k, v in r.items()), {k: v for k, v in r.items() if k in ("early", "never", "mended") and v} or "")
    if sys.argv[1] == "known":
        SA = RUN + "/readings/set-aside"
        for lab, log, y, s in (("B-2021-dev-1.first said 4", SA + "/2021-development/scratch-B-2021-dev-1.first/calls.log", "2021", "development"),
            ("B-2022-held-3.first said 8", SA + "/2022-held/scratch-B-2022-held-3.first/calls.log", "2022", "held"),
            ("B-2022-held-1.first said 3", SA + "/2022-held/scratch-B-2022-held-1.first/calls.log", "2022", "held"),
            ("B-2021-held-6.first said 1", SA + "/2021-held/scratch-B-2021-held-6.first/calls.log", "2021", "held")): show(lab, check(log, y, s))
    else:
        tot = {}
        for log in sorted(glob.glob(f"{RUN}/scratch/*/*/[ABC]-*/calls.log")):
            _, _, rest = log.partition("/scratch/"); year, split, who, _ = rest.split("/")
            if "set-aside" in log: continue
            try: r = check(log, year, split)
            except Exception as e: print(who.ljust(34), "NOT CHECKED:", type(e).__name__, str(e)[:80]); continue
            show(who, r)
            for k, v in r.items(): tot.setdefault(who[0], {}).setdefault(k, 0); tot[who[0]][k] += len(v)
        print("TOTALS", tot)
