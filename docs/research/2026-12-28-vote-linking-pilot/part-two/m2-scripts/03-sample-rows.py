"""Plan birmingham-vote-linking-pilot-rematch, M2. The 120 rows of part one's sample
(`passage-sample.tsv`, every one a tuning vote) against the reader as the tree has it.

For each of the 103 rows the operator ruled right: is the reading, in the five judged
fields, the one part one's file holds. For each of the 17 ruled wrong: is the reading the
M6 session's own (`passage-sample-own-readings.tsv`) in the five fields, and in the fields
the row was ruled wrong for. In the own readings a unit is `own`, `prev` (the vote before),
`prev2` (two before), `none`, or the id of a stored vote of the same meeting.

No database, no held file. Run from the worktree root: venv/bin/python <this file>
"""
import csv
import json
from pathlib import Path

from docket.analysis.vote_passage import read_passages
from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
HERE = Path(__file__).resolve().parents[2]
FIELDS = ("role", "declared_result", "number", "opens_document", "unit")


def own_reading(own: dict, index: int, index_of_vote: dict) -> dict:
    unit = own["unit"]
    if unit == "own":
        unit = index
    elif unit == "prev":
        unit = index - 1
    elif unit == "prev2":
        unit = index - 2
    elif unit == "none":
        unit = -1
    else:
        unit = index_of_vote[int(unit)]
    return {"role": own["role"], "declared_result": own["result"] or None, "number": own["number"] or None,
            "opens_document": {"yes": True, "no": False}[own["opens"]], "unit": unit}


def main() -> None:
    lines = {}
    for raw in open(RUN / "out" / "passages-tuning.jsonl"):
        line = json.loads(raw)
        lines[line["vote_id"]] = line
    rows = list(csv.DictReader(open(HERE / "passage-sample.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
    owns = {row["n"]: row for row in csv.DictReader(
        open(HERE / "passage-sample-own-readings.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
    read = {}
    right_same = right_all = wrong_equal = wrong_all = ruled_fields_equal = 0
    for row in rows:
        line = lines[int(row["vote_id"])]
        clip = row["clip"]
        assert line["clip"] == clip and meeting_class(clip) == "tuning"
        if clip not in read:
            read[clip] = read_passages((RUN / "minutes" / f"minutes-{clip}.txt").read_text())
        passage = read[clip][line["index"]]
        now = {field: getattr(passage, field) for field in FIELDS}
        if row["operator"] == "right":
            right_all += 1
            changed = [field for field in FIELDS if now[field] != line[field]]
            right_same += not changed
            if changed:
                print(f"RULED RIGHT AND CHANGED: row {row['n']} vote {row['vote_id']} clip {clip} {changed}")
            continue
        assert row["operator"] == "wrong"
        wrong_all += 1
        index_of_vote = {other["vote_id"]: other["index"] for other in lines.values() if other["clip"] == clip}
        own = own_reading(owns[row["n"]], line["index"], index_of_vote)
        differs = [field for field in FIELDS if now[field] != own[field]]
        ruled = row["wrong_fields"].split(",")
        wrong_equal += not differs
        ruled_fields_equal += all(now[field] == own[field] for field in ruled)
        print(f"ruled wrong, row {row['n']} vote {row['vote_id']} clip {clip} index {line['index']} "
              f"(wrong: {row['wrong_fields']}): now {now['role']}, {now['declared_result']}, {now['number']}, "
              f"{'opens' if now['opens_document'] else 'opens nothing'}, unit {now['unit']}: "
              + ("equals the own reading" if not differs else "DIFFERS from the own reading in " + "; ".join(
                  f"{field} (own {own[field]!r}, now {now[field]!r})" for field in differs)))
    print(f"rows={len(rows)}")
    print(f"{wrong_equal} of {wrong_all} equal the own readings in five fields")
    print(f"{ruled_fields_equal} of {wrong_all} equal the own readings in every field the row was ruled wrong for")
    print(f"{right_same} of {right_all} unchanged")


main()
