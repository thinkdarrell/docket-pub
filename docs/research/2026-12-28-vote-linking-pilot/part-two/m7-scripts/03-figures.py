"""Plan birmingham-vote-linking-pilot-rematch, M7. Counts over the files M7 wrote, and nothing else.

Prints counts, classes and the two clip numbers the final sample must not hold (952, 1572). It
prints no word of any minutes or agenda, no vote id, no item id, and no row's method, proposal
or reason: for the held_out and reserve files a count is all a session before M8 may see.
Run from the worktree root, after 01-rematch.sh and 02-sample.sh:
    venv/bin/python <this file>
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_pilot import BLIND_LINK_COLUMNS, LINK_COLUMNS, TWIN_CLIPS

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
OUT = RUN / "out2"
CLASSES = ("tuning", "held_out", "reserve")
YEARS = ("2010", "2016", "2022")


def spread(counter, keys=None):
    return " ".join(f"{k}={counter[k]}" for k in (keys or sorted(counter)))


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(path, columns):
    lines = path.read_text(encoding="utf-8").split("\n")
    assert lines[-1] == "" and lines[0].split("\t") == list(columns), path.name
    rows = [line.split("\t") for line in lines[1:-1]]
    assert all(len(row) == len(columns) for row in rows), path.name
    return [dict(zip(columns, row)) for row in rows]


print("== the three proposals files, by count")
proposals = {}
for klass in CLASSES:
    lines = proposals[klass] = jsonl(OUT / f"proposed-links-{klass}.jsonl")
    passages = jsonl(OUT / ("passages-tuning.jsonl" if klass == "tuning" else "passages-held.jsonl"))
    of_class = [line["vote_id"] for line in passages if line["class"] == klass]
    print(f"{klass}: lines={len(lines)} meetings={len({l['clip'] for l in lines})} "
          f"by year: {spread(Counter(l['meeting_date'][:4] for l in lines), YEARS)}")
    print(f"{klass}: the votes are the passages file's of that class, in its order: "
          f"{[l['vote_id'] for l in lines] == of_class}")
    print(f"{klass}: lines by their own class: {spread(Counter(l['class'] for l in lines))}; "
          f"by meeting_class of their clip: {spread(Counter(meeting_class(l['clip']) for l in lines))}; "
          f"of a twin clip: {sum(1 for l in lines if l['clip'] in TWIN_CLIPS)}")
    print(f"{klass}: roles as read now: {spread(Counter(l['role'] for l in lines))}")
    print(f"{klass}: votes with a number as read now: {sum(1 for l in lines if l['number'])}")

print("== the three years together, summed from the lines `rematch` printed (out2/m7-rematch-<class>.txt)")
sums, skeletons = {}, {}
for klass in CLASSES:
    for line in (OUT / f"m7-rematch-{klass}.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("wrote:"):
            continue
        label, rest = line.split(": ", 1)
        skeleton = re.sub(r"=[0-9]+", "={}", rest)
        counts = [int(n) for n in re.findall(r"=([0-9]+)", rest)]
        skeletons.setdefault(label, []).append(skeleton) if skeleton not in skeletons.get(label, []) else None
        have = sums.setdefault((label, skeleton), [0] * len(counts))
        sums[(label, skeleton)] = [x + y for x, y in zip(have, counts)]
for label in (*YEARS, "all"):
    for skeleton in skeletons[label]:
        print(f"{label}: " + skeleton.format(*sums[(label, skeleton)]))

print("== what the three years would leave for hand rulings, counted from the three proposals files")
every = [line for klass in CLASSES for line in proposals[klass]]
print(f"votes={len(every)} proposed a link={sum(1 for l in every if l['proposal'] == 'link')} "
      f"no_item={sum(1 for l in every if l['proposal'] == 'no_item')} "
      f"unlinked={sum(1 for l in every if l['proposal'] == 'unlinked')}")
reasons = sorted({l["reason"] for l in every if l["proposal"] != "link"})
for scope in (*CLASSES, "all"):
    of = [l for l in every if scope == "all" or l["class"] == scope]
    for year in (*YEARS, "all"):
        rows = [l for l in of if year == "all" or l["meeting_date"][:4] == year]
        unlinked = Counter(l["reason"] for l in rows if l["proposal"] == "unlinked")
        no_item = Counter(l["reason"] for l in rows if l["proposal"] == "no_item")
        print(f"{scope} {year}: votes={len(rows)} unlinked={sum(unlinked.values())} ({spread(unlinked, [r for r in reasons if r in unlinked])}) "
              f"no_item={sum(no_item.values())} ({spread(no_item)})")
for scope in (*CLASSES, "all"):
    of = [l for l in every if scope == "all" or l["class"] == scope]
    stored = [l for l in of if l["stored_item_ids"]]
    print(f"{scope}: votes with a stored active link={len(stored)}, of them proposed a link={sum(1 for l in stored if l['proposal'] == 'link')} "
          f"none={sum(1 for l in stored if l['proposal'] != 'link')}; votes with no stored link={len(of) - len(stored)}, "
          f"of them proposed a link={sum(1 for l in of if not l['stored_item_ids'] and l['proposal'] == 'link')}")

print("== the final sample, by count")
keyed = table(OUT / "final-sample.tsv", LINK_COLUMNS)
blind = table(OUT / "final-sample-blind.tsv", BLIND_LINK_COLUMNS)
links = [r for r in keyed if r["item_id"]]
none = [r for r in keyed if not r["item_id"]]
print(f"rows={len(keyed)} links={len(links)} votes with no link={len(none)}")
print(f"links by stratum: {spread(Counter(r['stratum'] for r in links))}")
print(f"links by year: {spread(Counter(r['meeting_date'][:4] for r in links), YEARS)}")
print(f"votes with no link by stratum: {spread(Counter(r['stratum'] for r in none), YEARS)}")
print(f"votes with no link by proposal: {spread(Counter(r['proposal'] for r in none))}; by reason: {spread(Counter(r['reason'] for r in none))}")
print(f"rows by year: {spread(Counter(r['meeting_date'][:4] for r in keyed), YEARS)}")
print(f"every link row's stratum is its method: {all(r['stratum'] == r['method'] for r in links)}; "
      f"every other row's stratum is its year: {all(r['stratum'] == r['meeting_date'][:4] for r in none)}")
consent = [r for r in links if r["method"] == "consent_section"]
print(f"the consent rows={len(consent)} come from consent votes={len({r['vote_id'] for r in consent})}")
print(f"distinct votes={len({r['vote_id'] for r in keyed})}")
print("== the final sample: class and clips, by program")
clips = sorted({r["clip"] for r in keyed}, key=int)
print(f"rows by meeting_class of their clip: {spread(Counter(meeting_class(r['clip']) for r in keyed))}")
held = {l["vote_id"]: l for l in proposals["held_out"]}
print(f"rows whose vote is a line of proposed-links-held_out.jsonl of the same clip, of class held_out: "
      f"{sum(1 for r in keyed if int(r['vote_id']) in held and held[int(r['vote_id'])]['clip'] == r['clip'] and held[int(r['vote_id'])]['class'] == 'held_out')} of {len(keyed)}")
print(f"rows of clip 952={sum(1 for r in keyed if r['clip'] == '952')} of clip 1572={sum(1 for r in keyed if r['clip'] == '1572')} "
      f"of any twin clip={sum(1 for r in keyed if r['clip'] in TWIN_CLIPS)}")
population = [l for l in proposals["held_out"] if l["clip"] != "1572"]
print(f"lines of clip 1572 in the held_out proposals={len(held) - len(population)} of clip 952={sum(1 for l in held.values() if l['clip'] == '952')}")
all_clips = {l["clip"] for l in population}
print(f"meetings with a row={len(clips)} of the {len(all_clips)} held_out meetings drawn from "
      f"(by year: {spread(Counter(r['meeting_date'][:4] for r in {r['clip']: r for r in keyed}.values()), YEARS)}); "
      f"meetings with no row={len(all_clips - set(clips))} holding votes={sum(1 for l in population if l['clip'] not in clips)}")
print(f"votes of those meetings with a row={len({r['vote_id'] for r in keyed})} of {len(population)}")
print("== the final sample: the blind table and the sheet, by count")
print(f"blind rows={len(blind)}; the same n, vote, clip and date in the same order: "
      f"{[(r['n'], r['vote_id'], r['clip'], r['meeting_date']) for r in blind] == [(r['n'], r['vote_id'], r['clip'], r['meeting_date']) for r in keyed]}")
print(f"blind rows with anything in item, quote or note={sum(1 for r in blind if r['item'] or r['quote'] or r['note'])}; "
      f"asking about one item={sum(1 for r in blind if r['asks'])} asking which item={sum(1 for r in blind if not r['asks'])}")
print(f"keyed rows with anything in proposed, quote, operator or operator_note="
      f"{sum(1 for r in keyed if r['proposed'] or r['quote'] or r['operator'] or r['operator_note'])}")
print(f"the blind table's columns: {' '.join(BLIND_LINK_COLUMNS)}")
sheet = (OUT / "final-sample-blind.md").read_text(encoding="utf-8")
print(f"the sheet: sections of rows={len(re.findall(r'^## [0-9]+[.] vote ', sheet, re.M))} "
      f"sections of items={len(re.findall(r'^## Items of clip ', sheet, re.M))} bytes={len(sheet.encode())}")
