"""M7 of plan `birmingham-vote-linking-pilot`: counts for the closing sections.

No database. Reads three files of the run directory and prints numbers
alone; no line of any file is printed. The held file (`passages-held.jsonl`)
is counted by class and year and never listed.

    PYTHONPATH=src venv/bin/python docs/research/2026-12-28-vote-linking-pilot/m7-scripts/01-counts.py
"""
import json
import re
from collections import Counter
from pathlib import Path

from docket.services.vote_pilot import _is_rare

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")


def lines(name):
    with open(RUN / "out" / name, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


print("== meetings.txt: meetings that hold a minutes vote, by year and class")
counts = Counter()
votes = Counter()
for line in (RUN / "out" / "meetings.txt").read_text(encoding="utf-8").splitlines():
    found = re.match(r"(\d{4})-\d\d-\d\d clip (\S+) (\S+) (\S+) items=(\d+) minutes votes=(\d+)", line)
    if found and int(found.group(6)) > 0:
        counts[(found.group(1), found.group(4))] += 1
        votes[(found.group(1), found.group(4))] += int(found.group(6))
for key in sorted(counts):
    print(f"{key[0]} {key[1]} meetings={counts[key]} stored minutes votes={votes[key]}")

print("== passages-held.jsonl: paired votes by class and year, and those the sample's rule calls rare")
held = lines("passages-held.jsonl")
by = Counter((line["class"], line["meeting_date"][:4]) for line in held)
rare = Counter((line["class"], line["meeting_date"][:4]) for line in held if _is_rare(line))
clips = {}
for line in held:
    clips.setdefault((line["class"], line["meeting_date"][:4]), set()).add(line["clip"])
for key in sorted(by):
    print(f"{key[0]} {key[1]} paired votes={by[key]} meetings={len(clips[key])} rare by the sample's rule={rare[key]}")

print("== items-tuning.jsonl: what an item's text holds that a vote's passage could share (tuning meetings only)")
AMOUNT = re.compile(r"\$\s?\d[\d,]*\.\d\d")
CITED = re.compile(r"\b(?:Resolution|Ordinance)\s+No\.?\s*\d+-\d+", re.IGNORECASE)
CASE = re.compile(r"\bCase\s+No\.?\s*[A-Z0-9]", re.IGNORECASE)
items = lines("items-tuning.jsonl")
by_year = Counter()
with_text = Counter()
has_amount = Counter()
has_cited = Counter()
has_case = Counter()
alone = Counter()
per_meeting = {}
for item in items:
    year = item["meeting_date"][:4]
    by_year[year] += 1
    text = (item.get("title") or "") + "\n" + (item.get("description") or "")
    if (item.get("description") or "").strip():
        with_text[year] += 1
    amounts = {re.sub(r"[\s,]", "", a) for a in AMOUNT.findall(text)}
    item["_amounts"] = amounts
    if amounts:
        has_amount[year] += 1
    if CITED.search(text):
        has_cited[year] += 1
    if CASE.search(text):
        has_case[year] += 1
    seen = per_meeting.setdefault(item["meeting_id"], {})
    for amount in amounts:
        seen.setdefault(amount, set()).add(item["printed_number"])
for item in items:
    year = item["meeting_date"][:4]
    seen = per_meeting[item["meeting_id"]]
    if any(len(seen[a]) == 1 for a in item["_amounts"]):
        alone[year] += 1
for year in sorted(by_year):
    print(f"{year} items={by_year[year]} with full text={with_text[year]} "
          f"holds a dollar amount with cents={has_amount[year]} "
          f"holds an amount no other printed number of its meeting holds={alone[year]} "
          f"cites a resolution or ordinance by number={has_cited[year]} holds a case number={has_case[year]}")
