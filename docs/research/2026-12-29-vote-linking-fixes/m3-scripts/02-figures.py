"""Plan birmingham-vote-linking-fixes, M3: the figures of the three refusals of a link by words alone.

Reads files only and opens no database: M2's proposals ($OLD/out3/m2) as "before", M3's
($OLD/out3/m3, written by 01-rematch.sh) as "after", the pilot's passages files and M1's item
files, the pilot's first item file for tuning (to count the author's figure again), the cached
minutes of the old years, and the pilot's three link samples (keyed and blind) in the
repository. It runs the matcher itself over every meeting with each refusal alone in force,
with all three, and with none, by setting `REFUSALS`; it writes six keyed files under
$OLD/out3/m3/ (each sample's rows with the proposal before and after) and runs
`scripts/vote_pilot.py compare-links` on each against the sample's blind table. Every class of
the old years may be read (the plan's Decision Log; Open question 1 at its default). Every
figure on a row a rule was built or adjusted on is "adjusted on", not a score. Run from the
worktree root, after 01-rematch.sh:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m3-scripts/02-figures.py > docs/research/2026-12-29-vote-linking-fixes/m3-figures.txt
"""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

from docket.analysis import vote_item_match as m
from docket.analysis.vote_passage import read_passages

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
BEFORE = OLD / "out3" / "m2"
OUT = OLD / "out3" / "m3"
PILOT = Path("docs/research/2026-12-28-vote-linking-pilot/part-two")
CLASSES = ("tuning", "held_out", "reserve")
SAMPLES = {"tuning-sample": "tuning-sample-after.tsv", "tuning-sample-2": "tuning-sample-2.tsv",
           "final-sample": "final-sample.tsv"}
LINK_COLUMNS = ("n", "stratum", "vote_id", "clip", "meeting_date", "proposal", "method", "reason", "item_id",
                "printed_number", "evidence", "proposed", "quote", "operator", "operator_note")
BY_WORDS = ("text", "text+order", "text+series")
REFUSALS = (m.THIN_TEXT, m.KIND_DIFFERS, m.SERIES_DIFFERS)
BUILT = m.REFUSALS

# What the session read in the minutes of each unit a refusal takes that no sample read, and of the
# links by words it read to see that they stay: (clip, unit) -> (verdict, what the minutes print).
SESSION = {
    ("474", 1): ("not right", "Ordinance No. 1893-G, `Case No. ZAC2008-00160`, the rezoning the agenda prints as item 1; the stored "
                              "item 46 is the stub `CONSENT ITEM 46. WITH 1 & 21`, and the agenda's item 46 (the dedication of the "
                              "Tuscaloosa Avenue Relocation Record Map) is adopted apart as Resolution No. 1193-10"),
    ("980", 19): ("not right", "Resolution No. 1110-16, `a resolution expressing condolences to the family of Dr. Jerome Scales`, given "
                               "`An Ordinance rescinding Ordinance No. 15-9`"),
    ("992", 0): ("not right", "Resolution No. 1592-16 congratulates `Paralympian Sergeant Delvin Maston`, given `Notice from the City "
                              "Clerk of the Mayor's Veto of Resolution No. 1515-16`"),
    ("1003", 0): ("not right", "Resolution No. 2433-16, `in opposition of statewide Amendment 14 of the Alabama Constitution`, given the "
                               "demolition of `14 Center Place S.W.`"),
    ("1520", 9): ("not right", "Resolution No. 142-22, `declaring that freedom from human trafficking is a fundamental human right`, given "
                               "the demolition of `18 - 3rd Street South`"),
    ("949", 7): ("cannot tell", "Ordinance No. 16-61, `$42,735,000 GENERAL OBLIGATION REFUNDING BONDS, SERIES 2016-B`, given `$23,990,000.00 "
                                "General Obligation Refunding Bonds, Series 2016A`; the meeting's item file prints no other series"),
    ("1541", 5): ("right", "ORDINANCE NO. 22-48, the redevelopment agreement with `Black & White Photography`, which the agenda prints as "
                           "item 25, `A Resolution approving and authorizing the Mayor to execute a Redevelopment Agreement`"),
    ("943", 4): ("right", "Resolution No. 261-16, `John Scott Vowell ... reappointed to the Birmingham Library Board`; item 14 appoints "
                          "four members to that board"),
    ("943", 5): ("right", "Resolution No. 263-16, `Eunice Johnson Rogers ... appointed to the Birmingham Library Board`; item 14"),
    ("937", 8): ("right", "Resolution No. 115-16, `Mike Oatridge ... confirmed a member of the Board of Directors of the Birmingham Civil "
                          "Rights Institute`; item 34 confirms three members of that board"),
    ("451", 22): ("right", "`A Resolution of intent to support the Alabama State Legislature in their efforts to secure funding for the "
                           "Genesis Corporation`, picked up from the table; item 40"),
    ("971", 1): ("right", "Resolution No. 927-16 recognises `Mr. Mario Lumzy, Principal at Inglenook K-8 School`; item 37 supports `the "
                          "Principal and Staff of Inglenook Elementary School`"),
}
# Where the minutes print the document of each consent item a refusal gives back to the consent agenda's vote.
FREED = {
    ("474", "46"): ("Tuscaloosa Ave. Relocation Record Map", "not right: the minutes adopt it apart, as Resolution No. 1193-10, by a roll "
                    "call of its own (stored vote 9505), which has no link because the stored item is a stub"),
    ("1003", "23"): ("14 Center Place SW", "right: Resolution No. 2453-16, printed among the consent agenda's resolutions"),
    ("1520", "27"): ("18 3rd Street South", "right: Resolution No. 112-22, printed among the consent agenda's resolutions"),
}


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(path: Path) -> list[dict]:
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n") if line]
    return [dict(zip(rows[0], cells)) for cells in rows[1:]]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def what(p: dict) -> str:
    return p["method"] if p["proposal"] == "link" else f"{p['proposal']}:{p['reason']}"


def counts(c: Counter) -> str:
    return " ".join(f"{k}={c[k]}" for k in sorted(c)) or "none"


before = {c: lines(BEFORE / f"proposed-links-{c}.jsonl") for c in CLASSES}
after = {c: lines(OUT / f"proposed-links-{c}.jsonl") for c in CLASSES}
items = lines(OLD / "out3" / "items-tuning.jsonl") + lines(OLD / "out3" / "items-held.jsonl")
number_of = {i["item_id"]: i["printed_number"] for i in items}
items_of: dict[str, list[dict]] = {}
for i in items:
    items_of.setdefault(i["clip"], []).append(i)
before_by_vote = {p["vote_id"]: p for c in CLASSES for p in before[c]}
after_by_vote = {p["vote_id"]: p for c in CLASSES for p in after[c]}
every_b = [p for c in CLASSES for p in before[c]]
every_a = [p for c in CLASSES for p in after[c]]
by_clip: dict[str, list[dict]] = {}
for p in every_b:
    by_clip.setdefault(p["clip"], []).append(p)
clips = sorted(by_clip, key=int)
minutes = {clip: (OLD / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8") for clip in clips}
passages = {clip: read_passages(minutes[clip]) for clip in clips}

# What the samples say of each vote: the blind reading's item, and the operator's word on the pilot's proposal.
sampled: dict[int, list[dict]] = {}
for sample, keyed in SAMPLES.items():
    keys = {row["n"]: row for row in table(PILOT / keyed)}
    for row in table(PILOT / f"{sample}-blind.tsv"):
        if not row["asks"]:
            key = keys[row["n"]]
            sampled.setdefault(int(row["vote_id"]), []).append(
                {"sample": sample, "n": row["n"], "read": row["item"], "operator": key["operator"],
                 "pilot": key["printed_number"] if key["proposal"] == "link" else ""})


def verdict(clip: str, unit: int, number: str) -> tuple[str, str]:
    """Of a link of a unit to the item printed `number`: right, not right or unread, and by whom."""
    rows = [(vote["vote_id"], row) for vote in by_clip[clip] if vote["unit"] == unit for row in sampled.get(vote["vote_id"], [])]
    said = []
    for vote_id, row in rows:
        if row["pilot"] == number and row["operator"]:
            said.append(("right" if row["operator"] == "right" else "not right",
                         f"the operator's column, {row['sample']} row {row['n']} (vote {vote_id}): {row['operator']}"))
        else:
            said.append(("right" if row["read"] == number else "not right",
                         f"the blind reading, {row['sample']} row {row['n']} (vote {vote_id}): item {row['read']}"))
    if said:
        words = {word for word, _by in said}
        assert len(words) == 1, (clip, unit, said)
        return words.pop(), "; ".join(dict.fromkeys(by for _word, by in said))
    if (clip, unit) in SESSION:
        word, quote = SESSION[(clip, unit)]
        return ("not right" if word == "cannot tell" else word), f"the session's reading of the minutes: {quote}"
    return "unread", "no sample and no reading"


def run(refusals: tuple, item_rows: dict[str, list[dict]] = items_of) -> dict[int, object]:
    """The matcher over every meeting with `refusals` in force: stored vote id -> its Proposal."""
    kept = m.REFUSALS
    m.REFUSALS = refusals
    try:
        out = {}
        for clip in clips:
            proposals = m.propose_links(passages[clip], minutes[clip], item_rows.get(clip, []))
            for vote in by_clip[clip]:
                out[vote["vote_id"]] = proposals[vote["index"]]
        return out
    finally:
        m.REFUSALS = kept


def facts(clip: str) -> dict:
    """Of each link by words of a meeting before the refusals: unit -> the score, the own pairs, the kinds, the designations."""
    agenda = m._items(items_of.get(clip, []))
    if not agenda:
        return {}
    words = [m._words(item.text) for item in agenda]
    held = Counter(word for of in words for word in of)
    weight = {word: 1 / count for word, count in held.items()}
    pairs = [m._pairs(item.text) for item in agenda]
    holders = Counter(pair for of in pairs for pair in of)
    place_of = {item.ids[0]: place for place, item in enumerate(agenda)}
    out = {}
    for vote in by_clip[clip]:
        if vote["method"] not in BY_WORDS or vote["unit"] in out:
            continue
        place = place_of[vote["item_ids"][0]]
        text = m.unit_text(passages[clip], minutes[clip], vote["unit"])
        score = m._scores(m._words(text), words, weight)[place]
        own = {pair for pair in pairs[place] if holders[pair] == 1}
        of_unit, of_item = m._UNIT_KIND_RE.search(text[:400]), m._ITEM_KIND_RE.search(agenda[place].text[:200])
        out[vote["unit"]] = {
            "score": score, "shared": len(own & m._pairs(text)), "own": len(own),
            "kinds": f"{of_unit.group(0) if of_unit else 'no heading'} / {of_item.group(0) if of_item else 'no kind'}",
            "series": f"{' '.join(sorted(m._designations(text))) or 'none'} / {' '.join(sorted(m._designations(agenda[place].text))) or 'none'}",
            "method": vote["method"], "number": number_of[vote["item_ids"][0]], "evidence": vote["evidence"],
            "class": vote["class"], "votes": [v["vote_id"] for v in by_clip[clip] if v["unit"] == vote["unit"]]}
    return out


FACTS = {clip: facts(clip) for clip in clips}

print("# Plan birmingham-vote-linking-fixes, M3: figures. Written by m3-scripts/02-figures.py; files only, no database.")
print("# 'before' is M2's rematch ($OLD/out3/m2); 'after' is M3's ($OLD/out3/m3), the refusals in force; the item files are M1's.")
print("# Every figure on rows a rule was built or adjusted on is 'adjusted on', never a score.")
print()
print("== the files read")
for path in [BEFORE / f"proposed-links-{c}.jsonl" for c in CLASSES] + [OUT / f"proposed-links-{c}.jsonl" for c in CLASSES] + \
        [OLD / "out3" / "items-tuning.jsonl", OLD / "out3" / "items-held.jsonl", OLD / "out" / "items-tuning.jsonl",
         OLD / "out2" / "passages-tuning.jsonl", OLD / "out2" / "passages-held.jsonl"] + \
        [PILOT / name for name in SAMPLES.values()] + [PILOT / f"{name}-blind.tsv" for name in SAMPLES] + \
        [Path("src/docket/analysis/vote_item_match.py")]:
    print(f"{sha(path)[:16]}  {len(path.read_text(encoding='utf-8').splitlines()):>5} lines  {path}")
print(f"REFUSALS={m.REFUSALS} THIN_SCORE={m.THIN_SCORE} THIN_PAIRS={m.THIN_PAIRS} TEXT_FLOOR={m.TEXT_FLOOR} TEXT_LEAD={m.TEXT_LEAD} "
      f"SERIES_SHARE={m.SERIES_SHARE} SERIES_LEAD={m.SERIES_LEAD}")

print()
print("== the old years' paired votes, before and after")
for label, every in (("before", every_b), ("after", every_a)):
    kinds = Counter(p["proposal"] for p in every)
    print(f"{label}: votes={len(every)} link={kinds['link']} no_item={kinds['no_item']} unlinked={kinds['unlinked']}")
    print(f"{label}: votes linked by method: " + counts(Counter(p["method"] for p in every if p["proposal"] == "link")))
    by = Counter()
    for p in every:
        if p["proposal"] == "link":
            by[p["method"]] += len(p["item_ids"])
    print(f"{label}: links by method: " + counts(by) + f" all={sum(by.values())}")
    print(f"{label}: no link by reason: " + counts(Counter(p["reason"] for p in every if p["proposal"] != "link")))

print()
print("== the votes each refusal leaves unlinked, as built, by class and year (a unit is the votes that share one opening vote)")
for c in CLASSES:
    for year in sorted({p["meeting_date"][:4] for p in after[c]}):
        a = [p for p in after[c] if p["meeting_date"][:4] == year]
        b = [p for p in before[c] if p["meeting_date"][:4] == year]
        print(f"{c} {year}: votes linked by words before={sum(1 for p in b if p['method'] in BY_WORDS)} after="
              f"{sum(1 for p in a if p['method'] in BY_WORDS)} | "
              + " ".join(f"{name}: votes={sum(1 for p in a if p['reason'] == name)} "
                         f"units={len({(p['clip'], p['unit']) for p in a if p['reason'] == name})}" for name in REFUSALS))
    a = after[c]
    print(f"{c}, all years: votes linked by words before={sum(1 for p in before[c] if p['method'] in BY_WORDS)} after="
          f"{sum(1 for p in a if p['method'] in BY_WORDS)} | "
          + " ".join(f"{name}: votes={sum(1 for p in a if p['reason'] == name)} "
                     f"units={len({(p['clip'], p['unit']) for p in a if p['reason'] == name})}" for name in REFUSALS))
print(f"all: votes linked by words before={sum(1 for p in every_b if p['method'] in BY_WORDS)} "
      f"(units {len({(p['clip'], p['unit']) for p in every_b if p['method'] in BY_WORDS})}) after="
      f"{sum(1 for p in every_a if p['method'] in BY_WORDS)} | "
      + " ".join(f"{name}: votes={sum(1 for p in every_a if p['reason'] == name)} "
                 f"units={len({(p['clip'], p['unit']) for p in every_a if p['reason'] == name})}" for name in REFUSALS))

print()
print("== every vote whose proposal differs from M2's (class clip vote: before -> after)")
changed = [(b, after_by_vote[b["vote_id"]]) for b in every_b
           if (b["proposal"], b["method"], b["item_ids"], b["reason"], b["evidence"]) !=
           tuple(after_by_vote[b["vote_id"]][k] for k in ("proposal", "method", "item_ids", "reason", "evidence"))]
print(f"votes whose proposal differs: {len(changed)}; by change: " + counts(Counter(f"{what(b)}->{what(a)}" for b, a in changed)))
print("of them, votes linked before and now linked to another item: "
      f"{sum(1 for b, a in changed if b['proposal'] == 'link' and b['method'] != 'consent_section' and a['proposal'] == 'link' and b['item_ids'] != a['item_ids'])}")
print("of them, votes with no link before and a link now: "
      f"{sum(1 for b, a in changed if b['proposal'] != 'link' and a['proposal'] == 'link')}")
print("of them, votes of a method that is not by words (the consent agenda's vote gains the item a refused link had taken from it): "
      f"{sum(1 for b, a in changed if b['method'] not in BY_WORDS)}")


def shown(p: dict) -> str:
    if p["proposal"] != "link":
        return what(p) + (f" ({p['evidence']})" if p["evidence"] else "")
    if p["method"] == "consent_section":
        return f"consent_section {len(p['item_ids'])} items"
    return f"{p['method']} item {number_of[p['item_ids'][0]]} ({p['evidence']})"


for b, a in changed:
    more = ""
    if b["method"] == "consent_section":
        gained = sorted(set(a["item_ids"]) - set(b["item_ids"]))
        lost = sorted(set(b["item_ids"]) - set(a["item_ids"]))
        more = f"; gains item {', '.join(number_of[i] for i in gained) or 'none'}; loses {', '.join(number_of[i] for i in lost) or 'none'}"
    print(f"  {a['class']} clip {a['clip']} vote {a['vote_id']} index {a['index']} unit {a['unit']}: {shown(b)} -> {shown(a)}{more}")

print()
print("== the consent items a refusal gives back to the consent agenda's vote, and where the minutes print each")
for b, a in changed:
    if b["method"] != "consent_section":
        continue
    clip = a["clip"]
    vote = passages[clip][a["index"]]
    for item_id in sorted(set(a["item_ids"]) - set(b["item_ids"])):
        phrase, reading = FREED[(clip, number_of[item_id])]
        at = [i for i in range(len(minutes[clip])) if minutes[clip].startswith(phrase, i)]
        inside = [vote.start <= i < vote.declared_end for i in at]
        print(f"  clip {clip} consent vote {a['vote_id']} (its stretch: characters {vote.start} to {vote.declared_end}) gains item "
              f"{number_of[item_id]}: `{phrase}` stands at {at}, inside the consent vote's stretch: {inside}. The session's reading: {reading}")

print()
print("== each refusal alone, all three, and none: the matcher run over every meeting with REFUSALS set (not the rematch files)")
runs = {"none": run(()), "as built": run(BUILT), "all three": run(REFUSALS)}
for name in REFUSALS:
    runs[name + " alone"] = run((name,))


def same(p, line: dict) -> bool:
    return (p.kind, p.method, list(p.item_ids), p.reason, p.evidence) == \
        (line["proposal"], line["method"], line["item_ids"], line["reason"], line["evidence"])


print(f"with none in force, votes whose proposal is not M2's: {sum(1 for p in every_b if not same(runs['none'][p['vote_id']], p))}")
print(f"as built, votes whose proposal is not M3's rematch file's: {sum(1 for p in every_a if not same(runs['as built'][p['vote_id']], p))}")
tally: dict[str, Counter] = {}
units_of: dict[str, dict] = {}
for label, proposals in runs.items():
    if label == "none":
        continue
    taken = {}
    for p in every_b:
        new = proposals[p["vote_id"]]
        if p["method"] in BY_WORDS and new.kind != "link":
            taken.setdefault((p["clip"], p["unit"]), (new.reason, new.evidence))
    units_of[label] = taken
    c = Counter()
    for (clip, unit), (reason, _evidence) in taken.items():
        f = FACTS[clip][unit]
        word, _by = verdict(clip, unit, f["number"])
        c[(reason, word, "units")] += 1
        c[(reason, word, "votes")] += len(f["votes"])
    tally[label] = c
    print(f"{label}: units taken={len(taken)} votes={sum(len(FACTS[clip][unit]['votes']) for clip, unit in taken)} | "
          + "; ".join(f"{reason}: " + ", ".join(
              f"{word} units={c[(reason, word, 'units')]} votes={c[(reason, word, 'votes')]}" for word in ("not right", "right", "unread"))
              for reason in REFUSALS if any(key[0] == reason for key in c)))
print("each unit a refusal takes, with every refusal that would take it alone, and the reading:")
for clip, unit in sorted({key for label in units_of for key in units_of[label]}, key=lambda key: (int(key[0]), key[1])):
    f = FACTS[clip][unit]
    word, by = verdict(clip, unit, f["number"])
    alone = [name for name in REFUSALS if (clip, unit) in units_of[name + " alone"]]
    built = units_of["as built"].get((clip, unit))
    print(f"  {f['class']} clip {clip} unit {unit} votes {f['votes']}: {f['method']} item {f['number']} ({f['evidence']}), score of the item "
          f"{f['score']:.3f}, own pairs shared {f['shared']} of {f['own']}, kinds {f['kinds']}, series {f['series']}")
    print(f"      alone: {', '.join(alone)} | as built: {built[0] + ' (' + built[1] + ')' if built else 'the link stays'}")
    print(f"      the link was {word.upper()}: {by}")

print()
print("== the trade (the plan's Decision Log: kept at up to five right links sent to the queue for each link not right removed)")
print("counted in units and in votes over the old years; 'right' and 'not right' by the operator's column, a blind reading or the "
      "session's reading, as each unit above says; adjusted on.")
for name in REFUSALS:
    alone, c = tally[name + " alone"], Counter()
    order = REFUSALS[:REFUSALS.index(name)]
    earlier = {key for other in order for key in units_of[other + " alone"]}
    for (clip, unit) in units_of[name + " alone"]:
        if (clip, unit) in earlier:
            continue
        f = FACTS[clip][unit]
        word, _by = verdict(clip, unit, f["number"])
        c[(word, "units")] += 1
        c[(word, "votes")] += len(f["votes"])
    print(f"{name}, alone: not right removed units={alone[(name, 'not right', 'units')]} votes={alone[(name, 'not right', 'votes')]}; "
          f"right sent to the queue units={alone[(name, 'right', 'units')]} votes={alone[(name, 'right', 'votes')]}; "
          f"unread units={alone[(name, 'unread', 'units')]}")
    print(f"{name}, beyond the refusals asked before it ({', '.join(order) or 'none'}): not right removed units={c[('not right', 'units')]} "
          f"votes={c[('not right', 'votes')]}; right sent to the queue units={c[('right', 'units')]} votes={c[('right', 'votes')]}; "
          f"unread units={c[('unread', 'units')]} | in force as built: {name in BUILT}")

print()
print("== tuning, against the author's counts (`thin_text` takes the link of 4 votes of 186 and `kind_differs` of none beyond them)")
tuning_b = [p for p in before["tuning"] if p["method"] in BY_WORDS]
old_items: dict[str, list[dict]] = {}
for i in lines(OLD / "out" / "items-tuning.jsonl"):
    old_items.setdefault(i["clip"], []).append(i)
with_old = run((), old_items)
old_links = [p for p in before["tuning"] if with_old[p["vote_id"]].method in BY_WORDS]
more = sorted({p["clip"] for p in tuning_b} - {p["clip"] for p in old_links}, key=int)
print(f"tuning votes linked by words before the refusals, with M1's item files: {len(tuning_b)}; with the pilot's item file "
      f"($OLD/out/items-tuning.jsonl, which the author read): {len(old_links)}; the meetings that make the difference: "
      + ", ".join(f"clip {clip} ({sum(1 for p in tuning_b if p['clip'] == clip)} votes)" for clip in more))
share, m.SERIES_SHARE = m.SERIES_SHARE, 2.0        # the series rule off: the matcher the author ran, of before M2
try:
    as_authored = run((), old_items)
finally:
    m.SERIES_SHARE = share
print(f"with the pilot's item file and the series rule off (the matcher as the author ran it): "
      f"{sum(1 for p in before['tuning'] if as_authored[p['vote_id']].method in BY_WORDS)}; the series rule of M2 links "
      f"{sum(1 for p in before['tuning'] if with_old[p['vote_id']].method in BY_WORDS and as_authored[p['vote_id']].method not in BY_WORDS)} "
      f"tuning votes that had no link by words")
for name in (m.THIN_TEXT, m.KIND_DIFFERS, m.SERIES_DIFFERS):
    got = [(clip, unit) for (clip, unit) in units_of[name + " alone"] if FACTS[clip][unit]["class"] == "tuning"]
    listed = ", ".join(f"clip {clip} votes {FACTS[clip][unit]['votes']}" for clip, unit in sorted(got, key=lambda k: int(k[0])))
    print(f"tuning, {name} alone: units={len(got)} votes={sum(len(FACTS[clip][unit]['votes']) for clip, unit in got)} "
          f"({listed or 'none'})")
beyond = [key for key in units_of[m.KIND_DIFFERS + " alone"] if key not in units_of[m.THIN_TEXT + " alone"]
          and FACTS[key[0]][key[1]]["class"] == "tuning"]
print(f"tuning, kind_differs beyond thin_text: units={len(beyond)}")

print()
print("== the links by words whose item scores under 0.60, before the refusals: what each shares of its item's own pairs")
band = sorted(((FACTS[clip][unit], clip, unit) for clip in clips for unit in FACTS[clip] if FACTS[clip][unit]["score"] < 0.60),
              key=lambda found: (found[0]["score"], int(found[1]), found[2]))
c = Counter()
for f, clip, unit in band:
    word, by = verdict(clip, unit, f["number"])
    gone = units_of["as built"].get((clip, unit))
    c[("taken" if gone else "stays", word)] += 1
    print(f"  {f['class']} clip {clip} unit {unit} votes {f['votes']}: {f['method']} item {f['number']} at {f['score']:.3f}, own pairs shared "
          f"{f['shared']} of {f['own']} -> {gone[0] if gone else 'stays'} | {word}" + (f" ({by.split(':')[0]})" if word != "unread" else ""))
print(f"units under 0.60: {len(band)}; " + "; ".join(f"{state}: " + ", ".join(f"{word}={c[(state, word)]}" for word in ("not right", "right", "unread"))
                                                    for state in ("taken", "stays")))
print("what other thresholds of thin_text would take (units; not right / right / unread by the same readings), for the record; none was tried in the code:")
for score in (0.55, 0.60, 0.65, 0.70):
    for pairs in (2, 3, 4):
        c = Counter()
        for clip in clips:
            for unit, f in FACTS[clip].items():
                if f["score"] < score and f["shared"] < pairs:
                    c[verdict(clip, unit, f["number"])[0]] += 1
        print(f"  score under {score:.2f} and fewer than {pairs} own pairs: units={sum(c.values())} not right={c['not right']} right={c['right']} "
              f"unread={c['unread']}" + ("   <- as built" if (score, pairs) == (m.THIN_SCORE, m.THIN_PAIRS) else ""))

# The three samples, scored again by program against their blind readings.
print()
print("== the pilot's three link samples scored again (compare-links against each blind table)")
SET_APART: set[tuple[str, str]] = set()


def keyed_rows(sample: str, proposals: dict) -> list[dict]:
    """The sample's rows with the proposal `proposals` holds for each row's vote."""
    out = []
    for row in table(PILOT / SAMPLES[sample]):
        p = proposals[int(row["vote_id"])]
        new = {**row, "proposal": p["proposal"], "method": p["method"] or "", "reason": p["reason"] or "",
               "evidence": p["evidence"] or "", "proposed": "", "quote": "", "operator": "", "operator_note": ""}
        if row["method"] == "consent_section":
            # A consent row asks of one item; it stays a row while the consent vote still takes that item.
            if p["method"] != "consent_section" or int(row["item_id"]) not in p["item_ids"]:
                raise SystemExit(f"{sample} row {row['n']}: the consent vote no longer takes the item asked about")
        elif p["proposal"] == "link":
            if p["method"] == "consent_section":
                # Final-sample row 133 (clip 1541): the consent agenda's own vote, sampled by the pilot
                # as a vote with no link; it names no one item and is set apart, as M1 and M2 set it.
                SET_APART.add((sample, row["n"]))
                new["item_id"] = new["printed_number"] = ""
            else:
                new["item_id"] = str(p["item_ids"][0])
                new["printed_number"] = number_of[p["item_ids"][0]]
        else:
            new["item_id"] = new["printed_number"] = ""
        out.append(new)
    return out


def tsv(rows: list[dict]) -> str:
    return "\n".join("\t".join(str(cell) for cell in line)
                     for line in [LINK_COLUMNS, *([row[c] for c in LINK_COLUMNS] for row in rows)]) + "\n"


env = {**os.environ, "DATABASE_URL": "postgresql://nobody@no-database.invalid:1/none"}
compared = {}
for sample in SAMPLES:
    for label, proposals in (("before", before_by_vote), ("after", after_by_vote)):
        path = OUT / f"rescored-{sample}-{label}.tsv"
        path.write_text(tsv(keyed_rows(sample, proposals)), encoding="utf-8")
        done = subprocess.run([sys.executable, "scripts/vote_pilot.py", "compare-links", "--blind",
                               str(PILOT / f"{sample}-blind.tsv"), "--keyed", str(path)],
                              capture_output=True, text=True, env=env)
        if done.returncode != 0:
            raise SystemExit(f"compare-links exit {done.returncode}: {done.stderr}")
        print(f"{sample}, {label}: " + done.stdout.splitlines()[0] + f"  [{path.name} sha256 {sha(path)[:16]}]")
        compared[(sample, label)] = table(path)

print()
for sample, n in sorted(SET_APART):
    print(f"set apart, and in no tally below: {sample} row {n} (the consent agenda's own vote of clip 1541, as in M1's and M2's figures).")
print("links and votes with no link, by the blind table (right: the link is to the item read, or no link and none read):")
total = {label: Counter() for label in ("before", "after")}
for sample in SAMPLES:
    for label in ("before", "after"):
        c = Counter()
        for row in compared[(sample, label)]:
            if (sample, row["n"]) in SET_APART:
                continue
            kind = "link" if row["proposal"] == "link" else "no link"
            c[f"{kind} {row['proposed']}"] += 1
            total[label][f"{kind} {row['proposed']}"] += 1
        print(f"{sample}, {label}: " + counts(c))
for label in ("before", "after"):
    print(f"the three samples, {label}: " + counts(total[label]))

print()
print("the rows whose proposal differs before and after, each against its blind reading and the operator's column of the pilot's keyed file:")
made = Counter()
lost_right = removed_not_right = 0
for sample in SAMPLES:
    blind = {row["n"]: row for row in table(PILOT / f"{sample}-blind.tsv")}
    pilot = {row["n"]: row for row in table(PILOT / SAMPLES[sample])}
    for b, a in zip(compared[(sample, "before")], compared[(sample, "after")]):
        if (b["proposal"], b["method"], b["item_id"]) == (a["proposal"], a["method"], a["item_id"]):
            continue
        made[f"{b['proposed']} -> {a['proposed']}"] += 1
        operator = pilot[a["n"]]["operator"]
        was_link_of_pilot = pilot[a["n"]]["proposal"] == "link" and pilot[a["n"]]["printed_number"] == b["printed_number"]
        if b["proposal"] == "link" and a["proposal"] != "link":
            if was_link_of_pilot and operator == "right":
                lost_right += 1
            elif was_link_of_pilot and operator in ("wrong", "cannot tell"):
                removed_not_right += 1
        print(f"  {sample} row {a['n']} clip {a['clip']} vote {a['vote_id']}: before {b['method'] or b['reason']} "
              f"{('item ' + b['printed_number']) if b['printed_number'] else ''} ({b['proposed']} by the blind table) -> after "
              f"{a['method'] or a['reason']} ({a['proposed']} by the blind table); blind reading: item {blind[a['n']]['item']}; "
              f"the pilot's keyed row: {pilot[a['n']]['method'] or pilot[a['n']]['reason']} {pilot[a['n']]['printed_number']} "
              f"operator={operator}")
print("rows changed, by the blind table's verdict before -> after: " + counts(made))
print(f"sampled links the operator's column holds `right` that are no longer proposed: {lost_right}; sampled links it holds `wrong` or "
      f"`cannot tell` that are no longer proposed: {removed_not_right}")
print("the sampled links not right in the operator's column, and what is proposed for each now:")
for sample in SAMPLES:
    now = {row["n"]: row for row in compared[(sample, "after")]}
    for row in table(PILOT / SAMPLES[sample]):
        if row["proposal"] == "link" and row["operator"] in ("wrong", "cannot tell"):
            a = now[row["n"]]
            still = a["proposal"] == "link" and (row["method"] == "consent_section" or a["printed_number"] == row["printed_number"])
            print(f"  {sample} row {row['n']} clip {row['clip']} vote {row['vote_id']}: {row['method']} item {row['printed_number']} "
                  f"({row['evidence']}), operator={row['operator']} -> now {a['method'] or a['reason']}"
                  f"{(' (' + a['evidence'] + ')') if a['proposal'] != 'link' and a['evidence'] else ''}: "
                  f"{'still proposed' if still else 'no longer proposed'}")

print()
print("== the named cases")
NAMED = (("992", 0, "tuning-sample row 74 (the recognition given the notice of a veto)"),
         ("980", 19, "Resolution No. 1110-16 (the condolence given the ordinance that rescinds another; in no sample)"),
         ("1003", 0, "final-sample row 84 (the resolution from the floor given a demolition)"),
         ("949", 7, "final-sample rows 40 and 73 (the bond ordinance)"),
         ("1541", 5, "final-sample row 150 (the ordinance the agenda calls a resolution)"))
for clip, unit, label in NAMED:
    f = FACTS[clip][unit]
    alone = [name for name in REFUSALS if (clip, unit) in units_of[name + " alone"]]
    built = units_of["as built"].get((clip, unit))
    print(f"  clip {clip} votes {f['votes']}, {label}: {f['method']} item {f['number']} at {f['score']:.3f}, own pairs shared {f['shared']} "
          f"of {f['own']}, kinds {f['kinds']}, series {f['series']} | taken alone by: {', '.join(alone) or 'none'} | as built: "
          f"{built[0] if built else 'the link stays'}")
for name in REFUSALS:
    got = units_of[name + " alone"]
    named = {(clip, unit) for clip, unit, _label in NAMED}
    print(f"{name}, alone, takes {len(got)} units: {len([key for key in got if key in named])} of the named cases and "
          f"{len([key for key in got if key not in named])} other ("
          + (", ".join(f"clip {clip} unit {unit}" for clip, unit in sorted(got, key=lambda k: int(k[0])) if (clip, unit) not in named) or "none") + ")")
