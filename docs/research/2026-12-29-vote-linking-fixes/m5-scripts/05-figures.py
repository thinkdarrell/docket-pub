"""Plan birmingham-vote-linking-fixes, M5: the figures of the five fresh years, as counts.

The counting script the plan's M5 asks to be committed. Files only; opens no database. Reads,
under $NEW: out/meetings.txt (one line a meeting: date, clip, type, class, counts), the names
of the files in agendas/ and the reasons in its .skip files, out/agenda-plan-<year>.jsonl,
out/items-*.jsonl, out/passages-*.jsonl and out/proposed-links-*.jsonl.

What it prints of the held meetings (classes held_out and reserve) is sums over whole files, by
year and by class: it names no vote, no item and no clip of a held meeting, and prints no text
of any line. It names a clip only in the section on the six agendas that were not fetched, and
there only a clip of class tuning, the class asserted on the line.

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m5-scripts/05-figures.py > docs/research/2026-12-29-vote-linking-fixes/m5-figures.txt
"""
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "src")
from docket.services.pilot_snapshot import meeting_class  # noqa: E402

NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
OUT = NEW / "out"
YEARS = (2009, 2013, 2014, 2018, 2021)
CLASSES = ("tuning", "held_out", "reserve")
# the agendas the fetch skipped: the .skip files the fetch left (the directing session's entry names the six)
NOT_FETCHED = sorted((p.stem for p in (NEW / "agendas").glob("*.skip")), key=int)
assert len(NOT_FETCHED) == 6
METHODS = ("consent_section", "amount", "case_number", "cited_number", "text", "text+order", "text+series")
C = collections.Counter


def pct(a, b, places=1):
    return "n/a" if not b else f"{100 * a / b:.{places}f}%"


def lines(name):
    with (OUT / name).open() as f:
        for line in f:
            yield json.loads(line)


def show(label, counter, keys=None):
    keys = keys if keys is not None else sorted(counter)
    print(f"{label}: " + (" ".join(f"{k}={counter[k]}" for k in keys) or "none"))


# --- the meetings -----------------------------------------------------------------------------
MEETING = re.compile(r"(\d{4})-\d\d-\d\d clip (\S+) (\S+) (held_out|reserve|tuning) items=(\d+) minutes votes=(\d+) "
                     r"video votes=(\d+) agenda link=(yes|no) minutes link=(yes|no)")
meetings = {}
for line in (OUT / "meetings.txt").read_text().splitlines():
    m = MEETING.match(line)
    if m:
        year, clip, kind, klass, items, votes, video, agenda, minutes = m.groups()
        assert meeting_class(clip) == klass
        meetings[clip] = dict(year=int(year), kind=kind, klass=klass, items=int(items), votes=int(votes),
                              agenda=agenda == "yes", minutes=minutes == "yes")
print("# The five fresh years on the second copy (M5): figures, as counts. Written by m5-scripts/05-figures.py.")
print("# Of the held meetings (held_out, reserve): sums by year and class only.")
print()
print("## The meetings, as loaded (out/meetings.txt)")
for year in YEARS:
    of = [m for m in meetings.values() if m["year"] == year]
    council = [m for m in of if m["kind"] == "council"]
    print(f"{year}: meetings={len(of)} council={len(council)} of another type={len(of) - len(council)} "
          f"| stored minutes votes={sum(m['votes'] for m in of)}")
    for klass in CLASSES:
        k = [m for m in council if m["klass"] == klass]
        print(f"{year} {klass}: council meetings={len(k)} with an agenda link={sum(m['agenda'] for m in k)} "
              f"with a minutes link={sum(m['minutes'] for m in k)} with a stored vote={sum(m['votes'] > 0 for m in k)} "
              f"with no stored item, as loaded={sum(m['items'] == 0 for m in k)} "
              f"| stored minutes votes={sum(m['votes'] for m in k)} "
              f"of them in meetings with no stored item, as loaded={sum(m['votes'] for m in k if m['items'] == 0)}")
    other = [m for m in of if m["kind"] != "council"]
    print(f"{year} meetings of another type: " + " ".join(f"{k}={sum(m['klass'] == k for m in other)}" for k in CLASSES)
          + f" | their stored minutes votes={sum(m['votes'] for m in other)}")

# --- the agendas ------------------------------------------------------------------------------
print()
print("## The agendas: fetched, planned, skipped; rows by outcome (out/agenda-plan-<year>.jsonl, the dry runs)")
plans = {}
for year in YEARS:
    with (OUT / f"agenda-plan-{year}.jsonl").open() as f:
        head = json.loads(f.readline())
        plans[year] = (head, [json.loads(line) for line in f])
doubt = collections.defaultdict(list)
for year in YEARS:
    head, found = plans[year]
    t = head["totals"]
    council = [c for c, m in meetings.items() if m["year"] == year and m["kind"] == "council"]
    linked = [c for c in council if meetings[c]["agenda"]]
    fetched = [c for c in linked if (NEW / "agendas" / f"{c}.txt").exists()]
    skips = C((NEW / "agendas" / f"{c}.skip").read_text().strip() for c in council
              if (NEW / "agendas" / f"{c}.skip").exists())
    planned_linked = sum(1 for m in found if m["status"] == "planned" and meetings[m["clip"]]["agenda"])
    # the agenda command takes the council meetings whose id is a number; any other is counted here
    assert {m["clip"] for m in found} == {c for c in council if c.isdigit()}, "the plan's meetings are the year's council meetings"
    outside = [c for c in council if not c.isdigit()]
    if outside:
        print(f"{year}: council meetings whose id is not a number, which the agenda command does not take={len(outside)} "
              f"(with an agenda link={sum(meetings[c]['agenda'] for c in outside)}, "
              f"stored minutes votes={sum(meetings[c]['votes'] for c in outside)}, stored items={sum(meetings[c]['items'] for c in outside)})")
    print(f"{year}: council meetings={len(council)} with an agenda link={len(linked)} agenda text fetched={len(fetched)} "
          f"| the fetch's skip files: " + (" ".join(f"[{k}]={v}" for k, v in sorted(skips.items())) or "none"))
    print(f"{year}: dry run stop={head['stop']} | planned={t['meetings_planned']} "
          f"({pct(planned_linked, len(linked))} of the council meetings with an agenda link: {planned_linked} of {len(linked)}) "
          f"| skipped: " + (" ".join(f"[{k}]={v}" for k, v in sorted(t["meetings_skipped"].items())) or "none"))
    r = t["rows_by_outcome"]
    matched = r["matched_number_only"] + r["matched_text"]
    print(f"{year}: rows by outcome: " + " ".join(f"{k}={v}" for k, v in r.items()))
    print(f"{year}: unmatched={t['unmatched_rows']} of {t['marker_rows']} rows with a marker "
          f"({pct(t['unmatched_rows'], t['marker_rows'], 2)}) | matched rows={matched}, of them matched_number_only="
          f"{r['matched_number_only']} ({pct(r['matched_number_only'], matched)}) [D272]")
    print(f"{year}: rows that would change={t['rows_to_change']} items to insert={t['items_to_insert']} "
          f"meetings with no stored item given the agenda's items={t.get('meetings_given_items', 0)}")
    for klass in CLASSES:
        of = [m for m in found if meeting_class(m["clip"]) == klass]
        given = [m for m in of if m.get("whole_agenda")]
        skipped = C(m["reason"] for m in of if m["status"] == "skipped")
        votes_skipped = sum(meetings[m["clip"]]["votes"] for m in of if m["status"] == "skipped")
        print(f"{year} {klass}: council meetings={len(of)} planned={sum(m['status'] == 'planned' for m in of)} "
              f"skipped={sum(skipped.values())} ("
              + (" ".join(f"[{k}]={v}" for k, v in sorted(skipped.items())) or "none")
              + f"), stored votes of the skipped meetings={votes_skipped} "
              f"| given the agenda's items: meetings={len(given)} items={sum(len(m['inserts']) for m in given)} "
              f"consent={sum(1 for m in given for i in m['inserts'] if i['is_consent'])} "
              f"stored votes of those meetings={sum(meetings[m['clip']]['votes'] for m in given)} "
              f"| unmatched rows={sum(len(m['unmatched']) for m in of)}")
    if head["stop"]:
        doubt[year].append(f"its agenda dry run stops (unmatched share {pct(t['unmatched_rows'], t['marker_rows'], 2)}, over 5%)")
    if planned_linked * 10 < len(linked) * 9:
        doubt[year].append(f"its dry run plans {planned_linked} of its {len(linked)} council meetings with an agenda link, fewer than nine in ten")

# --- the six agendas not fetched --------------------------------------------------------------
print()
print("## The six agendas the fetch skipped, and what they cost")
held = C()
for clip in NOT_FETCHED:
    m = meetings[clip]
    reason = (NEW / "agendas" / f"{clip}.skip").read_text().strip()
    if m["klass"] == "tuning":
        assert meeting_class(clip) == "tuning"
        print(f"tuning clip {clip} of {m['year']}: [{reason}] agenda link={'yes' if m['agenda'] else 'no'} "
              f"stored items={m['items']} stored minutes votes={m['votes']}")
    else:
        held["meetings"] += 1
        held[f"of {m['year']}"] += 1
        held[f"[{reason}]"] += 1
        held["with no agenda link"] += not m["agenda"]
        held["with no stored item"] += m["items"] == 0
        held["with a stored vote"] += m["votes"] > 0
        held["stored items"] += m["items"]
        held["stored minutes votes"] += m["votes"]
show("held meetings among the six (sums)", held)
six = [meetings[c] for c in NOT_FETCHED]
print(f"all six: stored items={sum(m['items'] for m in six)} (they keep the stored title and get no description) "
      f"stored minutes votes={sum(m['votes'] for m in six)} meetings with no stored item={sum(m['items'] == 0 for m in six)} "
      f"with no agenda link={sum(not m['agenda'] for m in six)}")

# --- the items --------------------------------------------------------------------------------
print()
print("## The item files (out/items-tuning.jsonl, out/items-held.jsonl): rows that are not headings")
items = collections.defaultdict(C)
for name in ("items-tuning.jsonl", "items-held.jsonl"):
    for it in lines(name):
        assert it["class"] == meeting_class(it["clip"])
        assert (name == "items-tuning.jsonl") == (it["class"] == "tuning")
        c = items[(int(it["meeting_date"][:4]), it["class"])]
        c["items"] += 1
        c["with full text"] += bool(it["description"])
        c["consent"] += bool(it["is_consent"])
        c["from the agenda alone (no marker)"] += it["marker"] is None
        c["meetings"] = c["meetings"]  # keep the key
        items[("meetings", int(it["meeting_date"][:4]), it["class"])][it["clip"]] += 1
for year in YEARS:
    total = sum((items[(year, k)] for k in CLASSES), C())
    print(f"{year}: items={total['items']} with full text={total['with full text']} "
          f"({pct(total['with full text'], total['items'])}) consent={total['consent']}")
    for klass in CLASSES:
        c = items[(year, klass)]
        print(f"{year} {klass}: meetings with an item={len(items[('meetings', year, klass)])} items={c['items']} "
              f"with full text={c['with full text']} ({pct(c['with full text'], c['items'])}) consent={c['consent']} "
              f"with no marker={c['from the agenda alone (no marker)']}")

# --- the passages -----------------------------------------------------------------------------
print()
print("## The passages files (out/passages-tuning.jsonl, out/passages-held.jsonl): the stored votes paired")
print("# The command's own lines by year (every class together) are in m5-run-04-items-passages-rematch.txt;")
print("# from them: paired of the votes of minutes read, declared of the paired, unknown of the paired.")
passages = collections.defaultdict(C)
for name in ("passages-tuning.jsonl", "passages-held.jsonl"):
    for p in lines(name):
        assert p["class"] == meeting_class(p["clip"])
        assert (name == "passages-tuning.jsonl") == (p["class"] == "tuning")
        year = int(p["meeting_date"][:4])
        for key in ((year, p["class"]), (year, "all")):
            c = passages[key]
            c["paired"] += 1
            c["declared"] += bool(p["declared_text"])
            c["role " + p["role"]] += 1
            c["by the first reading"] += p["paired"] != "by its text"
        passages[("meetings", year, p["class"])][p["clip"]] += 1
for year in YEARS:
    stored = sum(m["votes"] for m in meetings.values() if m["year"] == year)
    a = passages[(year, "all")]
    print(f"{year}: stored minutes votes={stored} paired={a['paired']} ({pct(a['paired'], stored)}) "
          f"declared={a['declared']} ({pct(a['declared'], a['paired'])} of the paired) "
          f"role unknown={a['role unknown']} ({pct(a['role unknown'], a['paired'])} of the paired)")
    for klass in CLASSES:
        c = passages[(year, klass)]
        stored_k = sum(m["votes"] for m in meetings.values() if m["year"] == year and m["klass"] == klass)
        print(f"{year} {klass}: meetings with a paired vote={len(passages[('meetings', year, klass)])} "
              f"stored minutes votes={stored_k} paired={c['paired']} declared={c['declared']} "
              + " ".join(f"{k[5:]}={c[k]}" for k in sorted(c) if k.startswith("role ")))
    if a["paired"] * 100 < stored * 97:
        doubt[year].append(f"paired {pct(a['paired'], stored)} of the stored votes, under 97 in 100")
    if a["declared"] * 100 < a["paired"] * 98:
        doubt[year].append(f"declared {pct(a['declared'], a['paired'])} of the paired, under 98 in 100")
    if a["role unknown"] * 100 > a["paired"] * 3:
        doubt[year].append(f"role unknown {pct(a['role unknown'], a['paired'])} of the paired, over 3 in 100")

# --- the rematch ------------------------------------------------------------------------------
print()
print("## The rematch (out/proposed-links-<class>.jsonl): one line a paired stored vote")
props = collections.defaultdict(C)
links = collections.defaultdict(C)
for klass in CLASSES:
    for p in lines(f"proposed-links-{klass}.jsonl"):
        assert p["class"] == klass == meeting_class(p["clip"])
        year = int(p["meeting_date"][:4])
        for key in ((year, klass), ("all five years", klass), (year, "held"), ("all five years", "held"),
                    ("2013, 2018 and 2021", klass), ("2013, 2018 and 2021", "held")):
            if key[1] == "held" and klass == "tuning":
                continue
            if key[0] == "2013, 2018 and 2021" and year not in (2013, 2018, 2021):
                continue
            c = props[key]
            c["votes"] += 1
            c[p["proposal"]] += 1
            if p["proposal"] == "link":
                c["votes by " + p["method"]] += 1
                links[key][p["method"]] += len(p["item_ids"])
            else:
                c["reason " + (p["reason"] or "none")] += 1


def rematch(label, key):
    c, l = props[key], links[key]
    print(f"{label}: votes={c['votes']} link={c['link']} ({pct(c['link'], c['votes'])}) no_item={c['no_item']} unlinked={c['unlinked']}")
    print(f"{label}: votes linked by method: " + " ".join(f"{m}={c['votes by ' + m]}" for m in METHODS)
          + "".join(f" {k[9:]}={c[k]}" for k in sorted(c) if k.startswith("votes by ") and k[9:] not in METHODS))
    print(f"{label}: links by method: " + " ".join(f"{m}={l[m]}" for m in METHODS)
          + "".join(f" {k}={l[k]}" for k in sorted(l) if k not in METHODS) + f" | all links={sum(l.values())}")
    print(f"{label}: no link by reason: " + (" ".join(f"{k[7:]}={c[k]}" for k in sorted(c) if k.startswith("reason ")) or "none"))


for klass in CLASSES + ("held",):
    name = "held_out and reserve together" if klass == "held" else klass
    print(f"### {name}")
    for year in YEARS + ("2013, 2018 and 2021", "all five years"):
        rematch(f"{year} {name}", (year, klass))

# --- the files --------------------------------------------------------------------------------
print()
print("## The files under $NEW/out (lines, bytes, sha256)")
for name in ("items-tuning.jsonl", "items-held.jsonl", "passages-tuning.jsonl", "passages-held.jsonl",
             "proposed-links-tuning.jsonl", "proposed-links-held_out.jsonl", "proposed-links-reserve.jsonl",
             *(f"agenda-plan-{y}.jsonl" for y in YEARS), "copy-as-loaded-m5.dump"):
    data = (OUT / name).read_bytes()
    count = data.count(b"\n") if name.endswith(".jsonl") else "n/a"
    print(f"{name}: lines={count} bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}")

# --- doubtful ---------------------------------------------------------------------------------
print()
print("## Which years are doubtful, by the plan's test")
print("# The test: the dry run stops (unmatched share over 5%) or plans fewer than nine in ten of the council meetings")
print("# with an agenda link; under 97 in 100 of the stored votes of the minutes read paired; under 98 in 100 of the paired")
print("# declared; over 3 in 100 of the paired of role unknown; or `passages` reports a meeting that shares its minutes")
print("# (it reported `shares its minutes=0` for every year; m5-run-04-items-passages-rematch.txt).")
for year in YEARS:
    print(f"{year}: " + ("DOUBTFUL: " + "; ".join(doubt[year]) if doubt[year] else "not doubtful"))
