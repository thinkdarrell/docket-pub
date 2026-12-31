"""Plan birmingham-vote-linking-fixes, M1: the figures of the items given to the meetings that had none.

Reads files only and opens no database: the pilot's proposals ($OLD/out2), the proposals and
item files M1 wrote ($OLD/out3), the record files of the two applies, and the pilot's final
sample (keyed and blind) and the saved transcript of the applies in the repository. Every class of the old years may be read from M1
on (the plan's Decision Log; Open question 1 at its default). Run from the worktree root:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m1-scripts/04-figures.py > docs/research/2026-12-29-vote-linking-fixes/m1-figures.txt
"""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
PILOT = Path("docs/research/2026-12-28-vote-linking-pilot/part-two")
CLASSES = ("tuning", "held_out", "reserve")
GIVEN = ("460", "954", "985", "988", "1541")
SAMPLED = ("954", "1541")


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def table(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def what(p: dict) -> str:
    """A proposal in one word: the method of a link, or the reason there is none."""
    return p["method"] if p["proposal"] == "link" else f"{p['proposal']}:{p['reason']}"


def counts(c: Counter) -> str:
    return " ".join(f"{k}={c[k]}" for k in sorted(c)) or "none"


before = {c: lines(OLD / "out2" / f"proposed-links-{c}.jsonl") for c in CLASSES}
after = {c: lines(OLD / "out3" / f"proposed-links-{c}.jsonl") for c in CLASSES}
items = lines(OLD / "out3" / "items-tuning.jsonl") + lines(OLD / "out3" / "items-held.jsonl")
old_items = lines(OLD / "out" / "items-tuning.jsonl") + lines(OLD / "out" / "items-held.jsonl")
item_by_id = {i["item_id"]: i for i in items}
after_by_vote = {p["vote_id"]: p for c in CLASSES for p in after[c]}
before_by_vote = {p["vote_id"]: p for c in CLASSES for p in before[c]}

print("# Plan birmingham-vote-linking-fixes, M1: figures. Written by m1-scripts/04-figures.py; files only, no database.")
print("# 'before' is the pilot's rematch ($OLD/out2, item files $OLD/out); 'after' is M1's ($OLD/out3), the matcher unchanged.")
print()
print("== the files read")
for path in [OLD / "out2" / f"proposed-links-{c}.jsonl" for c in CLASSES] + \
            [OLD / "out3" / f"proposed-links-{c}.jsonl" for c in CLASSES] + \
            [OLD / "out3" / "items-tuning.jsonl", OLD / "out3" / "items-held.jsonl",
             PILOT / "final-sample.tsv", PILOT / "final-sample-blind.tsv",
             Path("src/docket/analysis/vote_item_match.py")]:
    print(f"{sha(path)[:16]}  {len(path.read_text().splitlines()):>5} lines  {path}")

print()
print("== the five meetings given their agenda's items (from the item files of out3; every such row has no marker)")
old_clips = {i["clip"] for i in old_items}
for clip in GIVEN:
    rows = [i for i in items if i["clip"] == clip]
    klass = rows[0]["class"] if rows else "?"
    print(f"clip {clip} {rows[0]['meeting_date'] if rows else '?'} class={klass} items={len(rows)} "
          f"consent={sum(1 for i in rows if i['is_consent'])} with a marker={sum(1 for i in rows if i['marker'] is not None)} "
          f"with full text={sum(1 for i in rows if (i['description'] or '').strip())} "
          f"with a section={sum(1 for i in rows if i['section'])} "
          f"numbers={rows[0]['printed_number']}..{rows[-1]['printed_number']} distinct={len({i['printed_number'] for i in rows})} "
          f"in the pilot's item files before={'yes' if clip in old_clips else 'no'}")
print(f"all five: items={sum(1 for i in items if i['clip'] in GIVEN)} consent={sum(1 for i in items if i['clip'] in GIVEN and i['is_consent'])}")
print(f"item lines before={len(old_items)} after={len(items)} more={len(items) - len(old_items)}")
print(f"items of every other meeting, the same lines as before: "
      f"{[i for i in items if i['clip'] not in GIVEN] == old_items}")

print()
print("== the applies (the record files of out3)")
for name in ("agenda-applied", "agenda-applied-second"):
    for year in (2010, 2016, 2022):
        path = OLD / "out3" / f"{name}-{year}.jsonl"
        if not path.exists():
            print(f"{path.name}: no file (an apply that writes nothing writes no line)")
            continue
        for line in lines(path):
            print(f"{path.name}: clip {line['clip']} {line['date']} updated={len(line['updated'])} "
                  f"inserted={len(line['inserted'])} refused={len(line['refused'])}")

print("what each apply printed, in the order run (three first applies, then three second), from the saved transcript:")
transcript = Path("docs/research/2026-12-29-vote-linking-fixes/m1-run-02-apply-twice.txt").read_text().splitlines()
for line in transcript:
    if line.startswith(("== apply", "meetings with no stored item", "  clip ", "meetings applied=", "exit=")):
        print("  " + line)

print()
print("== the old years' paired votes, before and after")
for label, files in (("before", before), ("after", after)):
    every = [p for c in CLASSES for p in files[c]]
    proposals = Counter(p["proposal"] for p in every)
    methods = Counter(p["method"] for p in every if p["proposal"] == "link")
    links = Counter()
    for p in every:
        if p["proposal"] == "link":
            links[p["method"]] += len(p["item_ids"])
    reasons = Counter(p["reason"] for p in every if p["proposal"] != "link")
    print(f"{label}: votes={len(every)} {counts(proposals)}")
    print(f"{label}: votes linked by method: {counts(methods)}")
    print(f"{label}: links by method: {counts(links)} all={sum(links.values())}")
    print(f"{label}: no link by reason: {counts(reasons)}")
for c in CLASSES:
    print(f"{c}: no_items before={sum(1 for p in before[c] if p['reason'] == 'no_items')} "
          f"after={sum(1 for p in after[c] if p['reason'] == 'no_items')}")
changed_elsewhere = [v for v, p in after_by_vote.items() if p["clip"] not in GIVEN and p != before_by_vote[v]]
print(f"votes of every other meeting whose proposal line differs from the pilot's: {len(changed_elsewhere)}")

print()
print("== the votes that were no_items, by what they are proposed now")
were = [p for c in CLASSES for p in before[c] if p["reason"] == "no_items"]
print(f"votes that were no_items={len(were)}")
for c in CLASSES:
    mine = [p for p in were if p["class"] == c]
    print(f"{c}: votes={len(mine)} now: {counts(Counter(what(after_by_vote[p['vote_id']]) for p in mine))}")
for clip in GIVEN:
    mine = [p for p in were if p["clip"] == clip]
    now = [after_by_vote[p["vote_id"]] for p in mine]
    consent = [p for p in now if p["method"] == "consent_section"]
    print(f"clip {clip}: votes={len(mine)} now: {counts(Counter(what(p) for p in now))}"
          + (f"; the consent vote takes {len(consent[0]['item_ids'])} items" if consent else ""))
print(f"all: now: {counts(Counter(what(after_by_vote[p['vote_id']]) for p in were))}")
print("two units of one meeting given the same item (a unit is the votes that share `unit`):")
for clip in GIVEN:
    by_item: dict = {}
    for p in after_by_vote.values():
        if p["clip"] == clip and p["proposal"] == "link" and p["method"] != "consent_section":
            for item_id in p["item_ids"]:
                by_item.setdefault(item_id, set()).add(p["unit"])
    for item_id, units in sorted(by_item.items()):
        if len(units) > 1:
            votes = sorted(p["vote_id"] for p in after_by_vote.values() if p["clip"] == clip and p["unit"] in units
                           and item_id in p["item_ids"])
            print(f"  clip {clip}: item {item_by_id[item_id]['printed_number']} is given to units {sorted(units)} (stored votes {votes})")

print()
print("== the 18 rows of the pilot's final sample that are votes of clips 954 and 1541, against their blind readings")
print("# These rows could have failed: no rule was adjusted on them, and the matcher is the pilot's.")
print("# `read` is the blind table's `item` column (the printed number the reader took from the agenda's text, or none);")
print("# `keyed` is the keyed file's `operator` column. `now` is the proposal of out3.")
keyed = {r["n"]: r for r in table(PILOT / "final-sample.tsv") if r["clip"] in SAMPLED}
blind = {r["n"]: r for r in table(PILOT / "final-sample-blind.tsv") if r["clip"] in SAMPLED}
assert sorted(keyed) == sorted(blind)
tally: Counter = Counter()
listed: list[str] = []
print("row  clip  vote  read  keyed        now              now's item(s)  evidence")
for n in sorted(keyed, key=int):
    k, b = keyed[n], blind[n]
    assert k["vote_id"] == b["vote_id"] and k["reason"] == "no_items"
    p = after_by_vote[int(k["vote_id"])]
    numbers = [item_by_id[i]["printed_number"] for i in p["item_ids"]]
    read = b["item"].strip()
    if p["method"] == "consent_section":
        shown = f"{len(numbers)} consent items"
    else:
        shown = ",".join(numbers) or "-"
    if read == "none":
        if p["proposal"] == "link" and p["method"] == "consent_section":
            outcome = "read none (the consent agenda's vote), now the consent items"
        elif p["proposal"] == "link":
            outcome = "read none, now given a link"
        else:
            outcome = "read none, now no link"
    elif p["proposal"] != "link":
        outcome = "read a number, now left unlinked"
    elif numbers == [read]:
        outcome = "read a number, now linked to that number"
    else:
        outcome = "read a number, now linked to another"
    tally[outcome] += 1
    evidence = p['evidence'] or ''
    evidence = evidence if len(evidence) <= 60 else f"{evidence[:60]}... ({len(evidence.split())} amounts)"
    print(f"{n:>3}  {k['clip']:>4}  {k['vote_id']:>4}  {read:>4}  {k['operator']:<11}  {what(p):<15}  {shown:<13}  {evidence}")
    if outcome not in ("read a number, now linked to that number", "read none, now no link"):
        listed.append(f"row {n} (clip {k['clip']}, stored vote {k['vote_id']}, unit {p['unit']}, role {p['role']}): {outcome}; "
                      f"read {read}, now {what(p)} {shown}")
print()
print(f"rows={len(keyed)} read a number={sum(1 for b in blind.values() if b['item'].strip() != 'none')} "
      f"read none={sum(1 for b in blind.values() if b['item'].strip() == 'none')} "
      f"keyed should link={sum(1 for k in keyed.values() if k['operator'] == 'should link')} "
      f"keyed right={sum(1 for k in keyed.values() if k['operator'] == 'right')}")
for outcome in sorted(tally):
    print(f"{outcome}: {tally[outcome]}")
print()
print("the rows that are not as the reading says (the session's reading of each from the minutes is in the README):")
for line in listed:
    print("  " + line)
