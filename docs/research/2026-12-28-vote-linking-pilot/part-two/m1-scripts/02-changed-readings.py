"""Plan birmingham-vote-linking-pilot-rematch, M1. How many readings of the tuning votes the
reader now gives differently from part one's file, by field, year and clip.

Reads `$RUN/out/passages-tuning.jsonl` (741 lines, every one of class tuning, asserted) and
the minutes of the clips it names; opens no held file. For each line it reads the meeting's
minutes with `read_passages` as the tree has it and sets the five judged fields of the vote
at the line's `index` beside the line's. No database. Run from the worktree root:

    venv/bin/python docs/research/2026-12-28-vote-linking-pilot/part-two/m1-scripts/02-changed-readings.py [--each]

`--each` also prints every changed reading, with the declaration and the end of its passage.
"""
import collections
import json
import sys
from pathlib import Path

from docket.analysis.vote_passage import _role_and_result, read_passages
from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
FIELDS = ("role", "declared_result", "number", "opens_document", "unit")
each = "--each" in sys.argv[1:]

lines = [json.loads(line) for line in open(RUN / "out" / "passages-tuning.jsonl")]
assert all(line["class"] == "tuning" and meeting_class(line["clip"]) == "tuning" for line in lines)
by_clip = collections.defaultdict(list)
for line in lines:
    by_clip[line["clip"]].append(line)

by_field, by_year, by_changed_clip = collections.Counter(), collections.Counter(), collections.Counter()
old_roles, new_roles, cross = collections.Counter(), collections.Counter(), collections.Counter()
changed = opens = with_number = no_unit = 0
for clip in sorted(by_clip, key=int):
    passages = read_passages((RUN / "minutes" / f"minutes-{clip}.txt").read_text())
    for line in by_clip[clip]:
        passage = passages[line["index"]]
        old_roles[line["role"]] += 1
        new_roles[passage.role] += 1
        cross[(_role_and_result(passage.declared_text)[0], passage.motion_kind)] += 1
        opens += passage.opens_document
        with_number += passage.number is not None
        no_unit += passage.unit < 0
        differs = [field for field in FIELDS if getattr(passage, field) != line[field]]
        if not differs:
            continue
        changed += 1
        by_year[line["meeting_date"][:4]] += 1
        by_changed_clip[clip] += 1
        by_field.update(differs)
        if each:
            print(f"clip {clip} index {line['index']} vote {line['vote_id']}: "
                  + "; ".join(f"{field} {line[field]!r} -> {getattr(passage, field)!r}" for field in differs)
                  + f" | motion {passage.motion_kind} | declared {passage.declared_text!r}")
            print("    ..." + " ".join(passage.text[-300:].split()))

def table(counter):
    return ", ".join(f"{key} {count}" for key, count in sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0]))))

print(f"lines={len(lines)} clips={len(by_clip)} changed={changed}")
print("changed by field:", table(by_field))
print("changed by year:", ", ".join(f"{year} {by_year[year]}" for year in sorted(by_year)))
print("changed by clip:", ", ".join(f"{clip} {by_changed_clip[clip]}" for clip in sorted(by_changed_clip, key=int)))
print("roles in part one's file:", table(old_roles))
print("roles now:", table(new_roles))
print(f"opens a document now: {opens}; with a number now: {with_number}; no unit now: {no_unit}")
print("(declaration's role, motion's kind):", table(cross))
