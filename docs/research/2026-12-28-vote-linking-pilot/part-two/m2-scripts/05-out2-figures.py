"""Plan birmingham-vote-linking-pilot-rematch, M2. The two passages files of `$RUN/out2/`
(the mended reader) beside part one's two of `$RUN/out/`, by count.

The tuning file: its lines, that its vote ids are part one's, the readings changed in the
five judged fields by field and by year, the roles, and the 120 rows of part one's sample
(the 17 ruled wrong against the M6 session's own readings, the 103 ruled right against
part one's file). The held file: counts only, per class: lines, that the vote ids are part
one's, changed readings by field and by year, roles, and what is rare by part one's rule.
No line of the held file is printed; nothing here prints a field's value of a held vote
but a role's name beside its count. No database. Run from the worktree root:

    venv/bin/python docs/research/2026-12-28-vote-linking-pilot/part-two/m2-scripts/05-out2-figures.py
"""
import collections
import csv
import json
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_pilot import _is_rare

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
HERE = Path(__file__).resolve().parents[2]
FIELDS = ("role", "declared_result", "number", "opens_document", "unit")


def load(path: Path) -> dict:
    lines = {}
    for raw in open(path):
        line = json.loads(raw)
        assert line["vote_id"] not in lines
        lines[line["vote_id"]] = line
    return lines


def table(counter) -> str:
    return ", ".join(f"{key} {count}" for key, count in sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0]))))


def by_year(counter) -> str:
    return ", ".join(f"{year} {counter[year]}" for year in ("2010", "2016", "2022"))


def compare(name: str, old: dict, new: dict) -> None:
    by_field, years, year_lines, year_meetings = collections.Counter(), collections.Counter(), collections.Counter(), {}
    changed = 0
    for vote_id, line in new.items():
        year = line["meeting_date"][:4]
        year_lines[year] += 1
        year_meetings.setdefault(year, set()).add(line["clip"])
        differs = [field for field in FIELDS if line[field] != old[vote_id][field]]
        if differs:
            changed += 1
            years[year] += 1
            by_field.update(differs)
    print(f"{name}: lines={len(new)} meetings={len({line['clip'] for line in new.values()})} "
          f"by year: lines {by_year(year_lines)}; meetings "
          + ", ".join(f"{year} {len(year_meetings.get(year, ()))}" for year in ("2010", "2016", "2022")))
    print(f"{name}: the vote ids are part one's: {set(new) == set(old)} ({len(set(new) & set(old))} shared, "
          f"{len(set(new) - set(old))} only here, {len(set(old) - set(new))} only there); "
          f"every line pairs the same index: {all(new[v]['index'] == old[v]['index'] for v in new if v in old)}")
    print(f"{name}: changed readings={changed}; by field: {table(by_field) or 'none'}; by year: {by_year(years)}")
    print(f"{name}: roles in part one's file: {table(collections.Counter(line['role'] for line in old.values()))}")
    print(f"{name}: roles now: {table(collections.Counter(line['role'] for line in new.values()))}")
    opens = sum(line["opens_document"] for line in new.values())
    numbered = sum(line["number"] is not None for line in new.values())
    no_unit = sum(line["unit"] < 0 for line in new.values())
    print(f"{name}: opens a document {opens}; with a number {numbered}; no unit {no_unit}")
    rare_old, rare_new = collections.Counter(), collections.Counter()
    for vote_id, line in new.items():
        rare_new[line["meeting_date"][:4]] += _is_rare(line)
        rare_old[line["meeting_date"][:4]] += _is_rare(old[vote_id])
    print(f"{name}: rare by part one's rule: in part one's file {sum(rare_old.values())} ({by_year(rare_old)}); "
          f"now {sum(rare_new.values())} ({by_year(rare_new)})")


def own_unit(value: str, index: int, index_of_vote: dict) -> int:
    if value in ("own", "prev", "prev2"):
        return index - ("own", "prev", "prev2").index(value)
    return -1 if value == "none" else index_of_vote[int(value)]


def sample(old: dict, new: dict) -> None:
    rows = list(csv.DictReader(open(HERE / "passage-sample.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
    owns = {row["n"]: row for row in csv.DictReader(
        open(HERE / "passage-sample-own-readings.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
    right_same = right_all = wrong_equal = wrong_all = ruled_equal = 0
    for row in rows:
        vote_id = int(row["vote_id"])
        line = new[vote_id]
        if row["operator"] == "right":
            right_all += 1
            same = all(line[field] == old[vote_id][field] for field in FIELDS)
            right_same += same
            if not same:
                print(f"RULED RIGHT AND CHANGED: row {row['n']} vote {vote_id}")
            continue
        wrong_all += 1
        own = owns[row["n"]]
        index_of_vote = {other["vote_id"]: other["index"] for other in new.values() if other["clip"] == line["clip"]}
        expected = {"role": own["role"], "declared_result": own["result"] or None, "number": own["number"] or None,
                    "opens_document": own["opens"] == "yes",
                    "unit": own_unit(own["unit"], line["index"], index_of_vote)}
        differs = [field for field in FIELDS if line[field] != expected[field]]
        wrong_equal += not differs
        ruled_equal += all(line[field] == expected[field] for field in row["wrong_fields"].split(","))
        if differs:
            print(f"row {row['n']} vote {vote_id} clip {line['clip']} index {line['index']}: differs from the own "
                  "reading in " + "; ".join(f"{f} (own {expected[f]!r}, the file {line[f]!r})" for f in differs))
    print(f"the sample, from the file: {wrong_equal} of {wrong_all} equal the own readings in five fields")
    print(f"the sample, from the file: {ruled_equal} of {wrong_all} equal the own readings in every field the row "
          "was ruled wrong for")
    print(f"the sample, from the file: {right_same} of {right_all} unchanged")


def main() -> None:
    old_tuning, new_tuning = load(RUN / "out" / "passages-tuning.jsonl"), load(RUN / "out2" / "passages-tuning.jsonl")
    assert all(line["class"] == "tuning" and meeting_class(line["clip"]) == "tuning" for line in new_tuning.values())
    compare("tuning", old_tuning, new_tuning)
    sample(old_tuning, new_tuning)
    old_held, new_held = load(RUN / "out" / "passages-held.jsonl"), load(RUN / "out2" / "passages-held.jsonl")
    classes = collections.Counter(line["class"] for line in new_held.values())
    print("the held file: lines by class: " + table(classes))
    assert set(classes) == {"held_out", "reserve"}
    for name in ("held_out", "reserve"):
        new = {vote_id: line for vote_id, line in new_held.items() if line["class"] == name}
        assert all(meeting_class(line["clip"]) == name for line in new.values())
        old = {vote_id: line for vote_id, line in old_held.items() if line["class"] == name}
        compare(name, old, new)


main()
