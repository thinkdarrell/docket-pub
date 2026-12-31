"""Plan birmingham-vote-linking-fixes, M8: each mend the rehearsal could ask for, tried and counted.

Reads files only, opens no database and writes nothing. No mend is built here: each variant is
the matcher's own source as it stood before M8 (`src/docket/analysis/vote_item_match.py` at
commit `a9b776f`, read with `git show` and checked by its sha256) with one named piece of text
replaced, loaded as a module of its own, and run over every meeting that may be read. The last
section runs the module as it stands in the tree beside them.

  the old years (2010, 2016, 2022), every class (the plan's Decision Log: both held classes of
  those years are spent), from M4's proposals ($OLD/out3/m4), M1's item files and the minutes;
  the tuning meetings of 2013, 2018 and 2021, from `$NEW/out/proposed-links-tuning.jsonl`,
  `items-tuning.jsonl` and the minutes. Every clip of `$NEW` read here is asserted `tuning` by
  the clip id's arithmetic; no file of the held meetings is opened, and no line of 2009 or 2014.

Each variant is scored on every read row there is: the rehearsal sample (the blind table and the
M7 session's proposed verdicts) and the pilot's three link samples (their blind tables and the
operator's column). A link is `right` or `wrong` by the operator's column or M7's verdict where
the link is the one that column judged, else by whether it is to the item the blind reading
gave; a vote with no link is `none read` or `should link` by the blind reading. Every figure is
on rows the rules were built or adjusted on, or on rehearsal rows after their comparison:
"adjusted on", never a score. Run from the worktree root:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m8-scripts/01-trials.py [--units]

`--units` lists every unit whose proposal a variant changes.
"""
import hashlib
import json
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

from docket.analysis import vote_item_match as in_the_tree
from docket.analysis.vote_passage import read_passages
from docket.services.pilot_snapshot import meeting_class

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
HERE = Path("docs/research/2026-12-29-vote-linking-fixes")
PILOT = Path("docs/research/2026-12-28-vote-linking-pilot/part-two")
SOURCE = Path("src/docket/analysis/vote_item_match.py")
BEFORE_M8 = "a9b776f"
BEFORE_SHA = "57220f5f2d5b71fa00ae48c97c532af7fcb9ccedfdab39dd634b4d214e05104f"
YEARS = ("2013", "2018", "2021")
PILOT_SAMPLES = {"tuning-sample": "tuning-sample-after.tsv", "tuning-sample-2": "tuning-sample-2.tsv",
                 "final-sample": "final-sample.tsv"}
# Read `none` under the pilot's first convention for a meeting with no stored item (clip 985; M1's and
# M4's entries): the reading does not say which item, so these rows judge nothing here.
NO_ITEMS_THEN = {("tuning-sample", "72"), ("tuning-sample", "111"), ("tuning-sample", "155"), ("tuning-sample-2", "45")}


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(path):
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n") if line]
    return [dict(zip(rows[0], cells)) for cells in rows[1:]]


def variant(*changes):
    """The matcher with each (old text, new text) replaced, each old text standing exactly once."""
    source = subprocess.run(["git", "show", f"{BEFORE_M8}:{SOURCE}"], capture_output=True, check=True).stdout
    assert hashlib.sha256(source).hexdigest() == BEFORE_SHA
    source = source.decode("utf-8")
    for old, new in changes:
        assert source.count(old) == 1, (source.count(old), old)
        source = source.replace(old, new)
    module = types.ModuleType("vote_item_match_variant")
    module.__dict__["__name__"] = "vote_item_match_variant"
    sys.modules["vote_item_match_variant"] = module
    exec(compile(source, "vote_item_match_variant", "exec"), module.__dict__)
    return module


# --- the meetings that may be read -------------------------------------------------------------

MEETINGS = {}          # (copy, clip) -> {"text", "passages", "items", "votes": the proposals lines as they stand}
for klass in ("tuning", "held_out", "reserve"):
    for line in lines(OLD / "out3" / "m4" / f"proposed-links-{klass}.jsonl"):
        MEETINGS.setdefault(("old", line["clip"]), {"votes": []})["votes"].append(line)
for line in lines(NEW / "out" / "proposed-links-tuning.jsonl"):
    assert line["class"] == "tuning" and meeting_class(line["clip"]) == "tuning"
    if line["meeting_date"][:4] in YEARS:
        MEETINGS.setdefault(("new", line["clip"]), {"votes": []})["votes"].append(line)
ITEM_FILES = {"old": [OLD / "out3" / "items-tuning.jsonl", OLD / "out3" / "items-held.jsonl"],
              "new": [NEW / "out" / "items-tuning.jsonl"]}
NUMBER = {}            # (copy, item id) -> printed number
for copy, paths in ITEM_FILES.items():
    for path in paths:
        for item in lines(path):
            if copy == "new":
                assert meeting_class(item["clip"]) == "tuning"
            NUMBER[(copy, item["item_id"])] = item["printed_number"]
            if (copy, item["clip"]) in MEETINGS:
                MEETINGS[(copy, item["clip"])].setdefault("items", []).append(item)
for (copy, clip), meeting in MEETINGS.items():
    run_dir = OLD if copy == "old" else NEW
    meeting["text"] = (run_dir / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
    meeting["passages"] = read_passages(meeting["text"])
    meeting.setdefault("items", [])

# --- what has been read ------------------------------------------------------------------------

READ = {}              # (copy, vote id) -> [{"sample", "n", "read", "judged": (printed number, verdict) or None}]
CONSENT = {}           # (copy, vote id, item id) -> [{"sample", "n", "read": yes/no, "operator"}]
for sample, keyed in PILOT_SAMPLES.items():
    keys = {row["n"]: row for row in table(PILOT / keyed)}
    for row in table(PILOT / f"{sample}-blind.tsv"):
        key = keys[row["n"]]
        if row["asks"]:
            CONSENT.setdefault(("old", int(row["vote_id"]), int(key["item_id"])), []).append(
                {"sample": sample, "n": row["n"], "read": row["item"], "operator": key["operator"]})
        elif (sample, row["n"]) not in NO_ITEMS_THEN:
            judged = (key["printed_number"], key["operator"]) if key["proposal"] == "link" and key["operator"] else None
            READ.setdefault(("old", int(row["vote_id"])), []).append(
                {"sample": sample, "n": row["n"], "read": row["item"], "judged": judged})
keys = {row["n"]: row for row in table(HERE / "rehearsal-sample.tsv")}
for row in table(HERE / "rehearsal-sample-blind.tsv"):
    key = keys[row["n"]]
    if row["asks"]:
        CONSENT.setdefault(("new", int(row["vote_id"]), int(key["item_id"])), []).append(
            {"sample": "rehearsal", "n": row["n"], "read": row["item"], "operator": key["proposed"]})
    else:
        judged = (key["printed_number"], key["proposed"]) if key["proposal"] == "link" else None
        READ.setdefault(("new", int(row["vote_id"])), []).append(
            {"sample": "rehearsal", "n": row["n"], "read": row["item"], "judged": judged})


def none(cell):
    return cell.strip().lower() in ("none", "-", "")


def judge(copy, vote_id, proposal):
    """Of a proposal for a read vote: `link right`, `link wrong`, `no link, none read`, `no link, should link`; or None."""
    rows = READ.get((copy, vote_id))
    if not rows or proposal["method"] == "consent_section":
        return None
    said = set()
    for row in rows:
        if proposal["proposal"] != "link":
            said.add("no link, none read" if none(row["read"]) else "no link, should link")
            continue
        number = NUMBER[(copy, proposal["item_ids"][0])]
        if row["judged"] and row["judged"][0] == number:
            said.add("link right" if row["judged"][1] == "right" else "link wrong")
        else:
            said.add("link right" if row["read"].strip() == number else "link wrong")
    assert len(said) == 1, (copy, vote_id, rows, proposal)
    return said.pop()


def run(module):
    """The matcher `module` over every meeting: (copy, vote id) -> a dict like a proposals line."""
    out = {}
    for (copy, clip), meeting in MEETINGS.items():
        proposals = module.propose_links(meeting["passages"], meeting["text"], meeting["items"])
        for vote in meeting["votes"]:
            p = proposals[vote["index"]]
            out[(copy, vote["vote_id"])] = {
                "clip": clip, "copy": copy, "unit": p.unit, "index": vote["index"], "proposal": p.kind,
                "item_ids": list(p.item_ids), "method": p.method, "reason": p.reason, "evidence": p.evidence}
    return out


def what(p):
    if p["proposal"] != "link":
        return f"{p['proposal']}:{p['reason']}"
    if p["method"] == "consent_section":
        return f"consent_section {len(p['item_ids'])} items"
    return f"{p['method']} item {NUMBER[(p['copy'], p['item_ids'][0])]}"


def counts(c):
    return " ".join(f"{k}={c[k]}" for k in sorted(c)) or "none"


BASE = run(variant())
stored = {(copy, vote["vote_id"]): vote for (copy, _clip), meeting in MEETINGS.items() for vote in meeting["votes"]}
differs = [key for key, p in BASE.items() if (p["proposal"], p["method"], p["item_ids"], p["reason"], p["evidence"]) !=
           tuple(stored[key][k] for k in ("proposal", "method", "item_ids", "reason", "evidence"))]


def report(label, module, units):
    after = run(module)
    changed = [key for key in BASE if (BASE[key]["proposal"], BASE[key]["method"], BASE[key]["item_ids"]) !=
               (after[key]["proposal"], after[key]["method"], after[key]["item_ids"])]
    kinds = Counter()
    for key in changed:
        b, a = BASE[key], after[key]
        if b["method"] == "consent_section" or a["method"] == "consent_section":
            kinds["the consent agenda's vote, its items"] += 1
        elif b["proposal"] != "link":
            kinds["no link -> link"] += 1
        elif a["proposal"] != "link":
            kinds["link -> no link"] += 1
        elif b["item_ids"] != a["item_ids"]:
            kinds["link -> another item"] += 1
        else:
            kinds["the method alone"] += 1
    by = Counter(p["method"] for p in after.values() if p["proposal"] == "link")
    print(f"== {label}")
    print(f"  votes={len(after)} link={sum(1 for p in after.values() if p['proposal'] == 'link')} "
          f"(as built {sum(1 for p in BASE.values() if p['proposal'] == 'link')}) | votes whose proposal changes={len(changed)}: {counts(kinds)}")
    print(f"  votes linked by method: {counts(by)}")
    moved = Counter()
    rows = []
    for key in changed:
        before, now = judge(*key, BASE[key]), judge(*key, after[key])
        if before is None and now is None:
            continue
        moved[f"{before} -> {now}"] += 1
        read = "; ".join(f"{row['sample']} row {row['n']} read {row['read']}" for row in READ[key])
        rows.append(f"    {key[0]} clip {BASE[key]['clip']} vote {key[1]}: {what(BASE[key])} -> {what(after[key])}"
                    f"{' (' + after[key]['evidence'] + ')' if after[key]['evidence'] and after[key]['method'] != 'consent_section' else ''}"
                    f" | {before} -> {now} | {read}")
    print(f"  read votes whose proposal changes={len(rows)}: {counts(moved)}")
    for row in rows:
        print(row)
    consent = Counter()
    for (copy, vote_id, item_id), read in CONSENT.items():
        was, now = item_id in BASE[(copy, vote_id)]["item_ids"], item_id in after[(copy, vote_id)]["item_ids"]
        if was != now:
            for row in read:
                consent[f"{'taken' if was else 'not taken'} -> {'taken' if now else 'not taken'}, read {row['read']}"
                        f" ({row['sample']} row {row['n']})"] += 1
    print(f"  read consent rows whose item the consent vote takes or gives up: {counts(consent)}")
    gained = sum(1 for k in moved if k.endswith("-> link right") and not k.startswith("link right"))
    print("  the trade: right links sent to the queue={q} | links not right removed={r} | new links right={g} | "
          "new links wrong={w} | a right link moved to a wrong item={m}".format(
              q=moved["link right -> no link, should link"] + moved["link right -> no link, none read"],
              r=moved["link wrong -> no link, should link"] + moved["link wrong -> no link, none read"],
              g=sum(moved[k] for k in moved if k.endswith("-> link right") and not k.startswith("link right")) if gained else 0,
              w=sum(moved[k] for k in moved if k.endswith("-> link wrong") and k.startswith("no link")),
              m=moved["link right -> link wrong"]))
    if units:
        seen = {}
        for key in changed:
            seen.setdefault((key[0], BASE[key]["clip"], BASE[key]["unit"]), []).append(key)
        for (copy, clip, unit), keys_ in sorted(seen.items(), key=lambda found: (found[0][0], int(found[0][1]), found[0][2])):
            key = keys_[0]
            judged = {judge(*k, after[k]) for k in keys_} - {None}
            print(f"    unit: {copy} clip {clip} unit {unit} votes {[k[1] for k in keys_]}: {what(BASE[key])} -> {what(after[key])}"
                  f" ({after[key]['evidence']}) | {'read: ' + ', '.join(sorted(judged)) if judged else 'unread'}")
    return after


def text_floor(x):
    """The floor of a link by words alone at `x`; the floor an amount's item must reach and the consent rule's stay."""
    return variant(("            if scores[top] >= TEXT_FLOOR:\n", f"            if scores[top] >= {x}:\n"),
                   ("                            if scores[place] >= TEXT_FLOOR and scores[top] - scores[place] < TEXT_LEAD]",
                    f"                            if scores[place] >= {x} and scores[top] - scores[place] < TEXT_LEAD]"))


TEXT_FLOOR_495 = (("            if scores[top] >= TEXT_FLOOR:\n", "            if scores[top] >= 0.495:\n"),
                  ("                            if scores[place] >= TEXT_FLOOR and scores[top] - scores[place] < TEXT_LEAD]",
                   "                            if scores[place] >= 0.495 and scores[top] - scores[place] < TEXT_LEAD]"))

# A vote declared before any token that names its unit's item stands in the minutes.
_SEEN = '''
    def seen(unit, vote, name):
        """The tokens of `name` in the unit's words up to the end of `vote`'s declaration."""
        own = {number.upper() for other in _unit_votes(passages, unit) for number in other.heading_numbers}
        found = set()
        for other in _unit_votes(passages, unit):
            if other.index <= vote.index:
                found |= _TOKENS[name](text[other.start:other.declared_end])
        return found - own if name == CITED_NUMBER else found
'''
_SETTLE = ("            if unit in taken:\n                settle(vote, LINK, found=taken[unit])\n",)
LATE_VOTE = (
    ("    for unit, votes in members.items():\n        if unit in consent_units:\n            continue\n        for vote in votes:\n",
     _SEEN + "    for unit, votes in members.items():\n        if unit in consent_units:\n            continue\n        for vote in votes:\n"),
    (_SETTLE[0],
     "            if unit in taken and taken[unit][1] in ANCHORS and not set(taken[unit][2].split()) & seen(unit, vote, taken[unit][1]):\n"
     "                settle(vote, UNLINKED, 'token_after_vote', why=f'item {taken[unit][0].ids[0]}: ' + taken[unit][2])\n"
     "            elif unit in taken:\n                settle(vote, LINK, found=taken[unit])\n"),
)
LATE_UNIT = (
    LATE_VOTE[0],
    (_SETTLE[0],
     "            if unit in taken and taken[unit][1] in ANCHORS and not set(taken[unit][2].split()) & seen(unit, opening[unit], taken[unit][1]):\n"
     "                settle(vote, UNLINKED, 'token_after_vote', why=f'item {taken[unit][0].ids[0]}: ' + taken[unit][2])\n"
     "            elif unit in taken:\n                settle(vote, LINK, found=taken[unit])\n"),
)
# A number names one item while the unit's words hold another item clearly: the floor and the lead of `text`.
AGAINST_WORDS = (
    ("            if len(named) == 1:\n                (place, found), = named.items()\n                taken[unit] = (agenda[place], name, \" \".join(found))\n                break\n",
     "            if len(named) == 1:\n                (place, found), = named.items()\n"
     "                if name != AMOUNT and place != top and scores[top] >= TEXT_FLOOR and scores[top] - scores[place] >= TEXT_LEAD:\n"
     "                    refused[unit] = ('words_name_another', f'item {agenda[place].ids[0]} by {name}; item {agenda[top].ids[0]} at {scores[top]:.3f} over {scores[place]:.3f}')\n"
     "                    break\n"
     "                taken[unit] = (agenda[place], name, \" \".join(found))\n                break\n"),
)


def main():
    units = "--units" in sys.argv[1:]
    print("# Plan birmingham-vote-linking-fixes, M8: the mends tried. Written by m8-scripts/01-trials.py; files only, no database.")
    print("# Every figure is adjusted on (rows the rules were built on, or rehearsal rows after their comparison): none is a score.")
    print(f"the matcher as built before M8: {SOURCE} at {BEFORE_M8}, sha256 {BEFORE_SHA}")
    old = [key for key in BASE if key[0] == "old"]
    new = [key for key in BASE if key[0] == "new"]
    print(f"meetings read: old years={sum(1 for k in MEETINGS if k[0] == 'old')} (votes {len(old)}), tuning meetings of 2013, 2018 and 2021="
          f"{sum(1 for k in MEETINGS if k[0] == 'new')} (votes {len(new)}), every one of them of class tuning by the clip id")
    print(f"votes whose proposal by the module as built is not the proposals file's: {len(differs)}")
    print(f"read votes that ask which item: {len(READ)} (old years {sum(1 for k in READ if k[0] == 'old')}, rehearsal "
          f"{sum(1 for k in READ if k[0] == 'new')}); read consent rows: {sum(len(v) for v in CONSENT.values())}; "
          f"rows read `none` under the pilot's first convention for a meeting with no stored item, which judge nothing: {len(NO_ITEMS_THEN)}")
    print("as built, the read votes: " + counts(Counter(judge(*key, BASE[key]) for key in READ if judge(*key, BASE[key]))))
    print("as built, the read consent rows: " + counts(Counter(
        f"{'taken' if item_id in BASE[(copy, vote_id)]['item_ids'] else 'not taken'}, read {row['read']}"
        for (copy, vote_id, item_id), rows in CONSENT.items() for row in rows)))
    print()
    print("#### 1. The floor of a link by words alone (TEXT_FLOOR is 0.5; row 79's item stands at 0.499)")
    for x in (0.499, 0.495, 0.49, 0.48, 0.47, 0.45, 0.40):
        report(f"the floor of `text` at {x} (the refusals of M3 in force; the amount rule's and the consent rule's floor stay 0.5)",
               text_floor(x), units)
    for x in (0.495, 0.45):
        report(f"TEXT_FLOOR itself at {x} (every use of it)", variant(("TEXT_FLOOR = 0.5\n", f"TEXT_FLOOR = {x}\n")), units)
    print("row 79 (new clip 1440 vote 3045) under each floor above: "
          + "; ".join(f"{x}: {what(run(text_floor(x))[('new', 3045)])} ({run(text_floor(x))[('new', 3045)]['evidence']})" for x in (0.499, 0.495, 0.45)))
    report("the floor of `text` at 0.495, and `thin_text` asking fewer of an item's own pairs where it has fewer than three "
           "(what it would take to link row 79, whose item has two own pairs; a rule for one row)",
           variant(*TEXT_FLOOR_495, ("        if shared < THIN_PAIRS:\n", "        if shared < min(THIN_PAIRS, len(own)):\n")), units)
    print()
    print("#### 2. A unit the reader of passages joined two documents into (rows 120, 144; the matcher's side only)")
    report("a vote declared before any token that names its unit's item stands in the unit is left unlinked (the other votes keep the item)",
           variant(*LATE_VOTE), units)
    report("a unit none of whose naming tokens stands in its opening vote's own stretch is left unlinked, every vote of it",
           variant(*LATE_UNIT), units)
    report("a case number or a cited number names one item while the unit's words hold another at the floor and by the lead: left unlinked",
           variant(*AGAINST_WORDS), units)
    print()
    print("#### 3. The module as it stands in the tree, beside the matcher as built before M8")
    print(f"{SOURCE} sha256 {hashlib.sha256(SOURCE.read_bytes()).hexdigest()}")
    report("the module in the tree", in_the_tree, units)
    return 0


if __name__ == "__main__":
    sys.exit(main())
