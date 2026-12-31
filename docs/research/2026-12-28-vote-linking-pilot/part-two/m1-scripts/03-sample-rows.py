"""Plan birmingham-vote-linking-pilot-rematch, M1. Of the 120 rows of part one's sample
(`passage-sample.tsv`, every one a tuning vote), which readings the reader now gives
differently from part one's file: the rows the operator ruled right must not change; the
rows ruled wrong are listed with what changed. No database, no held file. Run from the
worktree root: venv/bin/python <this file>
"""
import csv
import json
from pathlib import Path

from docket.analysis.vote_passage import read_passages
from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
HERE = Path(__file__).resolve().parents[2]
FIELDS = ("role", "declared_result", "number", "opens_document", "unit")

lines = {json.loads(line)["vote_id"]: json.loads(line) for line in open(RUN / "out" / "passages-tuning.jsonl")}
rows = list(csv.DictReader(open(HERE / "passage-sample.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
read = {}
right_same = right_changed = wrong_same = wrong_changed = 0
for row in rows:
    line = lines[int(row["vote_id"])]
    assert line["clip"] == row["clip"] and meeting_class(row["clip"]) == "tuning"
    if row["clip"] not in read:
        read[row["clip"]] = read_passages((RUN / "minutes" / f"minutes-{row['clip']}.txt").read_text())
    passage = read[row["clip"]][line["index"]]
    differs = [field for field in FIELDS if getattr(passage, field) != line[field]]
    if row["operator"] == "right":
        right_same += not differs
        right_changed += bool(differs)
        if differs:
            print(f"RULED RIGHT AND CHANGED: row {row['n']} vote {row['vote_id']} clip {row['clip']} {differs}")
    else:
        assert row["operator"] == "wrong"
        wrong_same += not differs
        wrong_changed += bool(differs)
        print(f"ruled wrong, row {row['n']} vote {row['vote_id']} clip {row['clip']} index {line['index']} "
              f"(wrong: {row['wrong_fields']}): " + ("; ".join(
                  f"{field} {line[field]!r} -> {getattr(passage, field)!r}" for field in differs) or "unchanged"))
print(f"rows={len(rows)} ruled right: {right_same} of {right_same + right_changed} unchanged; "
      f"ruled wrong: {wrong_changed} of {wrong_same + wrong_changed} changed")
