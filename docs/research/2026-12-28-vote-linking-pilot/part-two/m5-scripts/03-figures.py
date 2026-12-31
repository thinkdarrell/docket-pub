"""Plan birmingham-vote-linking-pilot-rematch, M5. Counts over the tuning files, by program.

Reads `out2/proposed-links-tuning.jsonl`, the tuning sample's three files, `out/items-tuning.jsonl`
and the minutes of tuning clips; every line read is asserted to be of class tuning. No held
file is named. No database. Run from the worktree root with the worktree's python:
    venv/bin/python <this file>
"""
import collections
import csv
import json
import re
import sys

sys.path.insert(0, "src")
from docket.analysis.vote_item_match import METHODS, REASONS, _items, unit_text  # noqa: E402
from docket.analysis.vote_passage import read_passages  # noqa: E402
from docket.services.pilot_snapshot import meeting_class  # noqa: E402
from docket.services.vote_pilot import TWIN_CLIPS  # noqa: E402

RUN = "/home/thinkdarrell/docket-pub-runs/vote-pilot"


def lines_of(path):
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    assert all(row["class"] == "tuning" and meeting_class(row["clip"]) == "tuning" for row in rows), path
    return rows


def table(path):
    rows = list(csv.reader(open(path, newline="", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
    return rows[0], [dict(zip(rows[0], row)) for row in rows[1:]]


proposed = lines_of(RUN + "/out2/proposed-links-tuning.jsonl")
items = lines_of(RUN + "/out/items-tuning.jsonl")
passages = lines_of(RUN + "/out2/passages-tuning.jsonl")

print("== the proposals file")
kinds = collections.Counter(p["proposal"] for p in proposed)
print(f"lines={len(proposed)} of the passages file={len(passages)} "
      f"the same votes in the same order={[p['vote_id'] for p in proposed] == [p['vote_id'] for p in passages]}")
print(f"link={kinds['link']} no_item={kinds['no_item']} unlinked={kinds['unlinked']} sum={sum(kinds.values())}")
print("meetings=%d twin clips=%d" % (len({p["clip"] for p in proposed}), sum(p["clip"] in TWIN_CLIPS for p in proposed)))
methods = collections.Counter(p["method"] for p in proposed if p["proposal"] == "link")
print("votes linked by method: " + " ".join(f"{m}={methods[m]}" for m in METHODS))
reasons = collections.Counter(p["reason"] for p in proposed if p["proposal"] != "link")
print("no link by reason: " + " ".join(f"{r}={reasons[r]}" for r in REASONS))
for year in ("2010", "2016", "2022"):
    of = [p for p in proposed if p["meeting_date"][:4] == year]
    k = collections.Counter(p["proposal"] for p in of)
    print(f"{year}: votes={len(of)} link={k['link']} no_item={k['no_item']} unlinked={k['unlinked']}")
roles = collections.Counter(p["role"] for p in proposed)
print("roles as read now: " + " ".join(f"{r}={n}" for r, n in sorted(roles.items())))
numbered = sum(1 for p in proposed if p["number"])
print(f"votes with a number read={numbered}")
units = {(p["clip"], p["unit"]) for p in proposed if p["unit"] >= 0}
linked_units = {(p["clip"], p["unit"]) for p in proposed if p["proposal"] == "link"}
print(f"units={len(units)} with a link={len(linked_units)}")
with_stored = [p for p in proposed if p["stored_item_ids"]]
print(f"votes with a stored active link={len(with_stored)} "
      f"of them proposed a link={sum(p['proposal'] == 'link' for p in with_stored)} "
      f"proposed none={sum(p['proposal'] != 'link' for p in with_stored)}")
without = [p for p in proposed if not p["stored_item_ids"]]
print(f"votes with no stored active link={len(without)} "
      f"of them proposed a link={sum(p['proposal'] == 'link' for p in without)}")

print("== consent: `is_consent` against the marker, over the item rows of the tuning meetings")
agree = collections.Counter((bool(row["is_consent"]), bool(re.search("CONSENT", row["marker"] or ""))) for row in items)
print(f"rows={len(items)} both={agree[(True, True)]} neither={agree[(False, False)]} "
      f"flag only={agree[(True, False)]} marker only={agree[(False, True)]}")
print("flag only, by clip: " + " ".join(f"{c}={n}" for c, n in sorted(collections.Counter(
    row["clip"] for row in items if row["is_consent"] and not re.search("CONSENT", row["marker"] or "")).items(), key=lambda kv: int(kv[0]))))
print("marker only, by clip: " + " ".join(f"{c}={n}" for c, n in sorted(collections.Counter(
    row["clip"] for row in items if not row["is_consent"] and re.search("CONSENT", row["marker"] or "")).items(), key=lambda kv: int(kv[0]))))
print("rows with a section=%d of them whose section says consent=%d" % (
    sum(1 for row in items if row["section"]), sum(1 for row in items if row["section"] and re.search("consent", row["section"], re.I))))
consent_votes = collections.Counter(p["clip"] for p in proposed if p["role"] == "consent_block")
with_items = {row["clip"] for row in items}
print("meetings with votes and items=%d by their consent votes: %s" % (
    len({p["clip"] for p in proposed} & with_items),
    " ".join(f"{n} votes={m}" for n, m in sorted(collections.Counter(
        consent_votes.get(clip, 0) for clip in {p["clip"] for p in proposed} & with_items).items()))))

print("== consent: the units that are not the consent agenda's and are proposed an item marked consent")
by_clip = collections.defaultdict(list)
for row in items:
    by_clip[row["clip"]].append(row)
consent_row = {}
for clip, rows in by_clip.items():
    for entry in _items(rows):
        for row_id in entry.ids:
            consent_row[row_id] = entry.consent
unit_of = {}
for p in proposed:
    if p["proposal"] == "link" and p["method"] != "consent_section":
        unit_of[(p["clip"], p["unit"])] = p
counts, says = collections.Counter(), collections.Counter()
read = {}
for (clip, unit), p in unit_of.items():
    marked = consent_row[p["item_ids"][0]]
    counts[(p["method"], marked)] += 1
    if marked:
        if clip not in read:
            text = open(f"{RUN}/minutes/minutes-{clip}.txt", encoding="utf-8").read()
            read[clip] = (text, read_passages(text))
        text, of_clip = read[clip]
        says[bool(re.search(r"consent\s+agenda", unit_text(of_clip, text, unit), re.I))] += 1
print(f"units with a link by a method other than consent_section={len(unit_of)} "
      f"to an item marked consent={sum(n for (m, marked), n in counts.items() if marked)}")
print("by method, to an item marked consent: " + " ".join(
    f"{m}={counts[(m, True)]}" for m in METHODS if counts[(m, True)]))
print(f"of those, units whose own words say `consent agenda`={says[True]} that do not={says[False]}")
taken = sum(len(p["item_ids"]) for p in proposed if p["method"] == "consent_section")
print(f"links of the consent agenda's votes={taken}")

print("== the sample")
head, keyed = table(RUN + "/out2/tuning-sample.tsv")
blind_head, blind = table(RUN + "/out2/tuning-sample-blind.tsv")
print("keyed columns: " + " ".join(head))
print("blind columns: " + " ".join(blind_head))
print(f"rows={len(keyed)} blind rows={len(blind)} "
      f"the same rows in the same order={[(r['n'], r['vote_id']) for r in keyed] == [(r['n'], r['vote_id']) for r in blind]}")
classes = collections.Counter(meeting_class(row["clip"]) for row in keyed)
print("rows by the class of the clip: " + " ".join(f"{c}={n}" for c, n in classes.items())
      + f" twin clips={sum(row['clip'] in TWIN_CLIPS for row in keyed)}")
links = [row for row in keyed if row["proposal"] == "link"]
none = [row for row in keyed if row["proposal"] != "link"]
print(f"links={len(links)} votes with no link={len(none)}")
strata = collections.Counter(row["stratum"] for row in keyed)
available = collections.Counter()
for p in proposed:
    if p["proposal"] == "link":
        available[p["method"]] += len(p["item_ids"])
    else:
        available[p["meeting_date"][:4]] += 1
for stratum in (*METHODS, "2010", "2016", "2022"):
    limit = 30 if stratum in METHODS else 20
    print(f"stratum {stratum}: there are={available[stratum]} drawn={strata[stratum]} short of {limit}={limit - strata[stratum]}")
print("links by year: " + " ".join(f"{y}={n}" for y, n in sorted(collections.Counter(r["meeting_date"][:4] for r in links).items())))
print("votes with no link, by proposal and reason: " + " ".join(
    f"{k[0]}/{k[1]}={n}" for k, n in sorted(collections.Counter((r["proposal"], r["reason"]) for r in none).items())))
print("meetings with a row=%d of %d; votes with a row=%d of %d" % (
    len({r["clip"] for r in keyed}), len({p["clip"] for p in proposed}), len({r["vote_id"] for r in keyed}), len(proposed)))
print("consent rows=%d from consent votes=%d" % (
    sum(1 for r in blind if r["asks"]), len({r["vote_id"] for r in blind if r["asks"]})))
print("blind cells filled in `item`, `quote`, `note`=%d" % sum(1 for r in blind for c in ("item", "quote", "note") if r[c]))
print("keyed cells filled in `proposed`, `quote`, `operator`, `operator_note`=%d" % sum(
    1 for r in keyed for c in ("proposed", "quote", "operator", "operator_note") if r[c]))
sheet = open(RUN + "/out2/tuning-sample-blind.md", encoding="utf-8").read()
# The names of the proposals that are no word of the minutes: those with an underscore or a plus, and two more.
names = [w for w in (*METHODS, *REASONS) if "_" in w or "+" in w] + ["unlinked", "no_item", "stratum"]
words = [w for w in names if w in sheet]
print("sheet: sections of rows=%d sections of items=%d words of the proposals found=%s" % (
    len(re.findall(r"(?m)^## \d+\. vote ", sheet)), len(re.findall(r"(?m)^## Items of clip ", sheet)), words or "none"))
