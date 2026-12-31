"""Plan birmingham-vote-linking-fixes, M4: the clerk's headings in the minutes of the old years.

Reads files only and opens no database: the pilot's two passages files (for the list of meetings
with paired votes) and the cached minutes of 2010, 2016 and 2022. It counts the lines in capitals
that hold FOLLOWING or MATTER, the lines that begin NOTE, and the mixed-case lines that begin `The
following` and say what was done, and says where each stands: in the last no-vote stretch (after
the last declaration), in a no-vote stretch between two votes, inside a vote's passage, or before
the first vote. Run from the worktree root:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m4-scripts/02-headings.py > docs/research/2026-12-29-vote-linking-fixes/m4-headings.txt
"""
import os
os.environ.setdefault("DATABASE_URL", "postgresql://nobody@no-database.invalid:1/none")
import collections
import json
import re
from pathlib import Path
from docket.analysis.vote_passage import read_passages
OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
def lines(p): return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
clips = sorted({l["clip"] for f in ("passages-tuning.jsonl","passages-held.jsonl") for l in lines(OLD/"out2"/f)}, key=int)
foll = collections.Counter(); note = collections.Counter(); where = collections.Counter(); caps_after = collections.Counter(); lower_foll = collections.Counter()
for clip in clips:
    T = (OLD/"minutes"/f"minutes-{clip}.txt").read_text(encoding="utf-8")
    pas = read_passages(T)
    gaps = [(a.declared_end, b.start) for a, b in zip(pas, pas[1:]) if b.start > a.declared_end]
    if pas: gaps.append((pas[-1].declared_end, len(T)))
    def ingap(pos):
        for i, (s, e) in enumerate(gaps):
            if s <= pos < e: return "last gap" if i == len(gaps)-1 else "gap"
        return "before first vote" if pas and pos < pas[0].start else "in a passage"
    for mm in re.finditer(r"^.*$", T, re.M):
        ln = mm.group(0).strip()
        if not ln: continue
        up = not re.search(r"[a-z]", ln)
        if up and re.search(r"FOLLOWING|MATTER", ln):
            k = re.sub(r"\s+", " ", ln); foll[k] += 1; where[k, ingap(mm.start())] += 1
        elif re.match(r"NOTE\b", ln): note[re.sub(r"\s+"," ",ln)[:90]] += 1; where["NOTE", ingap(mm.start())] += 1
        elif re.search(r"(?i)^the following .*(deferred|referred|withdrawn|held over|laid|tabled|read)", ln): lower_foll[re.sub(r"\s+"," ",ln)[:100]] += 1
print("== capital lines with FOLLOWING or MATTER"); [print(f"  {n:4d} {k}  {[ (w[1], c) for w, c in where.items() if w[0]==k]}") for k, n in sorted(foll.items(), key=lambda x: -x[1])]
print("== NOTE lines", [(w[1], c) for w, c in where.items() if w[0]=="NOTE"]); [print(f"  {n:4d} {k}") for k, n in sorted(note.items(), key=lambda x: -x[1])]
print("== mixed-case 'The following ...' lines"); [print(f"  {n:4d} {k}") for k, n in sorted(lower_foll.items(), key=lambda x: -x[1])[:40]]
