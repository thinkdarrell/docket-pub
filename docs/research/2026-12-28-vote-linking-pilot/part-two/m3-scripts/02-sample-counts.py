"""Plan birmingham-vote-linking-pilot-rematch, M3. The reserve sample of `$RUN/out2/`, by count.

Reads the keyed file, the blind table, the blind sheet and the held passages file by
program and prints counts only: rows by stratum and year, the class of each row's clip,
rows of the twin clips, meetings with a row, what of reserve has no row, that the draw is
the rule's (worked again here from the passages file), and what the blind files hold. It
prints the column names of the two tables and no value of any row: no vote id, no clip, no
reading and no word of any minutes. No database. Run from the worktree root:

    venv/bin/python docs/research/2026-12-28-vote-linking-pilot/part-two/m3-scripts/02-sample-counts.py
"""
import collections
import hashlib
import json
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_pilot import _is_rare

OUT2 = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot/out2")
YEARS = ("2010", "2016", "2022")
TWINS = ("453", "454", "952", "953")
READING = ("role", "result", "number", "opens", "unit", "quote", "note")


def table(path: Path) -> tuple[list[str], list[dict]]:
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n") if line]
    assert all(len(cells) == len(rows[0]) for cells in rows), "a row with another count of cells"
    return rows[0], [dict(zip(rows[0], cells)) for cells in rows[1:]]


def by_year(counter) -> str:
    return ", ".join(f"{year} {counter.get(year, 0)}" for year in YEARS)


def key(vote_id) -> str:
    return hashlib.md5(f"passage-sample-2:{vote_id}".encode()).hexdigest()


keyed_columns, keyed = table(OUT2 / "reserve-sample.tsv")
blind_columns, blind = table(OUT2 / "reserve-sample-blind.tsv")
sheet = (OUT2 / "reserve-sample-blind.md").read_text(encoding="utf-8")
held = [json.loads(line) for line in (OUT2 / "passages-held.jsonl").read_text(encoding="utf-8").splitlines()]
reserve = [line for line in held if line["class"] == "reserve"]

print("== the keyed file")
print("columns:", " ".join(keyed_columns))
print(f"rows={len(keyed)}")
strata = collections.Counter(row["stratum"] for row in keyed)
print("rows by stratum:", ", ".join(f"{name} {strata[name]}" for name in sorted(strata)))
print("rows of the rare stratum by year:",
      by_year(collections.Counter(row["meeting_date"][:4] for row in keyed if row["stratum"] == "rare")))
print("rows by year, both strata:", by_year(collections.Counter(row["meeting_date"][:4] for row in keyed)))
print("a year stratum's rows whose date is of another year:",
      sum(1 for row in keyed if row["stratum"] != "rare" and row["stratum"] != row["meeting_date"][:4]))
classes = collections.Counter(meeting_class(row["clip"]) for row in keyed)
print("rows by the class of the clip:", ", ".join(f"{name} {classes[name]}" for name in sorted(classes)))
print("rows of clip 953:", sum(1 for row in keyed if row["clip"] == "953"),
      "| rows of any twin clip:", sum(1 for row in keyed if row["clip"] in TWINS))
print("rows with anything in proposed, wrong_fields, quote, operator or operator_note:",
      sum(1 for row in keyed if any(row[k] for k in ("proposed", "wrong_fields", "quote", "operator", "operator_note"))))
print("the n of the rows is 1 to", len(keyed), ":", [row["n"] for row in keyed] == [str(n) for n in range(1, len(keyed) + 1)])

print("== reserve, and what has no row")
print(f"held lines={len(held)} of class reserve={len(reserve)}")
print("reserve votes by year:", by_year(collections.Counter(line["meeting_date"][:4] for line in reserve)))
meetings = {year: {line["clip"] for line in reserve if line["meeting_date"][:4] == year} for year in YEARS}
print("reserve meetings by year:", ", ".join(f"{year} {len(meetings[year])}" for year in YEARS))
touched = {year: {row["clip"] for row in keyed if row["meeting_date"][:4] == year} for year in YEARS}
print("meetings with a row by year:", ", ".join(f"{year} {len(touched[year])}" for year in YEARS),
      f"| all {sum(len(touched[year]) for year in YEARS)}")
print("meetings with a row of a year stratum, by year:", ", ".join(
    f"{year} {len({row['clip'] for row in keyed if row['stratum'] == year})}" for year in YEARS))
print("meetings with no row by year:", ", ".join(f"{year} {len(meetings[year] - touched[year])}" for year in YEARS),
      f"| all {sum(len(meetings[year] - touched[year]) for year in YEARS)}")
print("votes of the meetings with no row, by year:", ", ".join(
    f"{year} {sum(1 for line in reserve if line['clip'] in meetings[year] - touched[year])}" for year in YEARS))
sampled = {row["vote_id"] for row in keyed}
print("reserve votes with no row, by year:", by_year(collections.Counter(
    line["meeting_date"][:4] for line in reserve if str(line["vote_id"]) not in sampled)),
    f"| all {sum(1 for line in reserve if str(line['vote_id']) not in sampled)}")
print("rare by part one's rule, all of reserve, by year:",
      by_year(collections.Counter(line["meeting_date"][:4] for line in reserve if _is_rare(line))),
      f"| all {sum(1 for line in reserve if _is_rare(line))}")
print("of them, in a year stratum, by year:", by_year(collections.Counter(
    line["meeting_date"][:4] for line in reserve
    if _is_rare(line) and str(line["vote_id"]) in {row["vote_id"] for row in keyed if row["stratum"] != "rare"})))

print("== the draw, worked again from the passages file")
expected = {}
for year in YEARS:
    of_year = sorted((line["vote_id"] for line in reserve if line["meeting_date"][:4] == year), key=key)
    expected.update({str(vote_id): year for vote_id in of_year[:30]})
expected.update({str(line["vote_id"]): "rare" for line in reserve
                 if str(line["vote_id"]) not in expected and _is_rare(line)})
print("the rows are the rule's votes, each in the rule's stratum:",
      {row["vote_id"]: row["stratum"] for row in keyed} == expected)
print("the rows stand in the order of the key:", [row["vote_id"] for row in keyed] == sorted(expected, key=key))
print("every row's vote is a reserve line of the passages file:",
      sampled <= {str(line["vote_id"]) for line in reserve})

print("== the blind files")
print("columns:", " ".join(blind_columns))
print(f"rows={len(blind)}")
print("the same n, vote, clip and date as the keyed file, row by row:",
      [(r["n"], r["vote_id"], r["clip"], r["meeting_date"]) for r in blind]
      == [(r["n"], r["vote_id"], r["clip"], r["meeting_date"]) for r in keyed])
print("rows with anything in a column the reading fills:", sum(1 for row in blind if any(row[k] for k in READING)))
print("columns of the blind table that the keyed file's reader columns name:",
      sorted(set(blind_columns) & {"stratum", "declared_result", "stored_result", "unit_vote_id", "opens_document",
                                   "proposed", "wrong_fields"}))
print("sections of the sheet:", sum(1 for line in sheet.split("\n") if line.startswith("## ")))
print("the word stratum in the sheet:", sheet.count("stratum"), "| in the blind table:",
      (OUT2 / "reserve-sample-blind.tsv").read_text(encoding="utf-8").count("stratum"))
print("rows with no earlier tally:", sum(1 for row in blind if not row["earlier_tallies"]))

print("== how the rare votes fall under the key, and under 200 other keys")
for year in YEARS:
    ranked = sorted((line for line in reserve if line["meeting_date"][:4] == year), key=lambda line: key(line["vote_id"]))
    print(f"{year}: of {len(ranked)} votes in the order of the key, the places of the rare ones:",
          " ".join(str(place) for place, line in enumerate(ranked, start=1) if _is_rare(line)))
spread = collections.Counter()
for trial in range(200):
    def other(line, trial=trial) -> str:
        return hashlib.md5(f"trial-{trial}:{line['vote_id']}".encode()).hexdigest()
    spread[sum(_is_rare(line) for year in YEARS
               for line in sorted((line for line in reserve if line["meeting_date"][:4] == year), key=other)[:30])] += 1
print("rare votes among the three years' thirties, under keys trial-0 to trial-199 (rare votes: keys):",
      ", ".join(f"{count}: {spread[count]}" for count in sorted(spread)))
