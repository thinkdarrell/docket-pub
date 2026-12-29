"""Plan birmingham-vote-linking-fixes, M2: the figures of the rule for like items of one series.

Reads files only and opens no database: M1's proposals ($OLD/out3) as "before", M2's
($OLD/out3/m2, written by 01-rematch.sh) as "after", the pilot's passages files and M1's item
files, the cached minutes of the old years, and the pilot's three link samples (keyed and blind)
in the repository. It writes six keyed files under $OLD/out3/m2/ (each sample's rows with the
proposal before and after) and runs `scripts/vote_pilot.py compare-links` on each against the
sample's blind table. Every class of the old years may be read (the plan's Decision Log; Open
question 1 at its default). Every figure on a row the rule was built on is "adjusted on", not a
score. Run from the worktree root, after 01-rematch.sh:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m2-scripts/02-figures.py > docs/research/2026-12-29-vote-linking-fixes/m2-figures.txt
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
OUT = OLD / "out3" / "m2"
PILOT = Path("docs/research/2026-12-28-vote-linking-pilot/part-two")
CLASSES = ("tuning", "held_out", "reserve")
# The keyed file of each sample that holds the proposals the operator ruled on.
SAMPLES = {"tuning-sample": "tuning-sample-after.tsv", "tuning-sample-2": "tuning-sample-2.tsv",
           "final-sample": "final-sample.tsv"}
TWELVE = {"993": (16, 56, 67, 78, 103), "945": (52, 55, 60, 70, 75), "1578": (59, 165)}
LINK_COLUMNS = ("n", "stratum", "vote_id", "clip", "meeting_date", "proposal", "method", "reason", "item_id",
                "printed_number", "evidence", "proposed", "quote", "operator", "operator_note")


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


before = {c: lines(OLD / "out3" / f"proposed-links-{c}.jsonl") for c in CLASSES}
after = {c: lines(OUT / f"proposed-links-{c}.jsonl") for c in CLASSES}
items = lines(OLD / "out3" / "items-tuning.jsonl") + lines(OLD / "out3" / "items-held.jsonl")
number_of = {i["item_id"]: i["printed_number"] for i in items}
items_of: dict[str, list[dict]] = {}
for i in items:
    items_of.setdefault(i["clip"], []).append(i)
before_by_vote = {p["vote_id"]: p for c in CLASSES for p in before[c]}
after_by_vote = {p["vote_id"]: p for c in CLASSES for p in after[c]}

print("# Plan birmingham-vote-linking-fixes, M2: figures. Written by m2-scripts/02-figures.py; files only, no database.")
print("# 'before' is M1's rematch ($OLD/out3); 'after' is M2's ($OLD/out3/m2), the series rule in place; the item files are M1's.")
print("# Every figure on rows the rule was built or adjusted on is 'adjusted on', never a score.")
print()
print("== the files read")
for path in [OLD / "out3" / f"proposed-links-{c}.jsonl" for c in CLASSES] + [OUT / f"proposed-links-{c}.jsonl" for c in CLASSES] + \
        [OLD / "out3" / "items-tuning.jsonl", OLD / "out3" / "items-held.jsonl",
         OLD / "out2" / "passages-tuning.jsonl", OLD / "out2" / "passages-held.jsonl"] + \
        [PILOT / name for name in SAMPLES.values()] + [PILOT / f"{name}-blind.tsv" for name in SAMPLES] + \
        [Path("src/docket/analysis/vote_item_match.py")]:
    print(f"{sha(path)[:16]}  {len(path.read_text(encoding='utf-8').splitlines()):>5} lines  {path}")
print(f"SERIES_SHARE={m.SERIES_SHARE} SERIES_LEAD={m.SERIES_LEAD} TEXT_FLOOR={m.TEXT_FLOOR} TEXT_LEAD={m.TEXT_LEAD}")

print()
print("== the old years' paired votes, before and after")
for label, files in (("before", before), ("after", after)):
    every = [p for c in CLASSES for p in files[c]]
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
print("== two_or_more and text+series, by class and year (votes; a unit is the votes that share one opening vote)")
for c in CLASSES:
    for year in sorted({p["meeting_date"][:4] for p in after[c]}):
        b = [p for p in before[c] if p["meeting_date"][:4] == year]
        a = [p for p in after[c] if p["meeting_date"][:4] == year]
        series = [p for p in a if p["method"] == "text+series"]
        was = Counter(what(before_by_vote[p["vote_id"]]) for p in series)
        print(f"{c} {year}: two_or_more votes before={sum(1 for p in b if p['reason'] == 'two_or_more')} "
              f"after={sum(1 for p in a if p['reason'] == 'two_or_more')} | text+series votes={len(series)} "
              f"units={len({(p['clip'], p['unit']) for p in series})} (before: {counts(was)})")
every_b = [p for c in CLASSES for p in before[c]]
every_a = [p for c in CLASSES for p in after[c]]
series = [p for p in every_a if p["method"] == "text+series"]
print(f"all: two_or_more votes before={sum(1 for p in every_b if p['reason'] == 'two_or_more')} "
      f"units before={len({(p['clip'], p['unit']) for p in every_b if p['reason'] == 'two_or_more'})} "
      f"after={sum(1 for p in every_a if p['reason'] == 'two_or_more')} "
      f"units after={len({(p['clip'], p['unit']) for p in every_a if p['reason'] == 'two_or_more'})} | "
      f"text+series votes={len(series)} units={len({(p['clip'], p['unit']) for p in series})} "
      f"(before: {counts(Counter(what(before_by_vote[p['vote_id']]) for p in series))})")

print()
print("== every vote whose proposal differs from M1's (class clip vote: before -> after)")
changed = [(b, after_by_vote[b["vote_id"]]) for b in every_b
           if (b["proposal"], b["method"], b["item_ids"], b["reason"], b["evidence"]) !=
           tuple(after_by_vote[b["vote_id"]][k] for k in ("proposal", "method", "item_ids", "reason", "evidence"))]
print(f"votes whose proposal differs: {len(changed)}; by change: "
      + counts(Counter(f"{what(b)}->{what(a)}" for b, a in changed)))
print(f"of them, votes linked before and now linked to another item: "
      f"{sum(1 for b, a in changed if b['proposal'] == 'link' and b['method'] != 'consent_section' and a['proposal'] == 'link' and b['item_ids'] != a['item_ids'])}")
for b, a in changed:
    def shown(p: dict) -> str:
        if p["proposal"] != "link":
            return what(p)
        if p["method"] == "consent_section":
            return f"consent_section {len(p['item_ids'])} items"
        return f"{p['method']} item {number_of[p['item_ids'][0]]} ({p['evidence']})"
    more = ""
    if b["method"] == "consent_section":
        gone = sorted(set(b["item_ids"]) - set(a["item_ids"]))
        more = f"; no longer takes item {', '.join(number_of[i] for i in gone)}"
    print(f"  {a['class']} clip {a['clip']} vote {a['vote_id']} index {a['index']} unit {a['unit']}: {shown(b)} -> {shown(a)}{more}")

# The units `text` left with an item over the floor and no lead, and what the series rule did with each.
print()
print("== the units text left without a lead (the matcher's own functions over the minutes and the item files)")
passages_lines = lines(OLD / "out2" / "passages-tuning.jsonl") + lines(OLD / "out2" / "passages-held.jsonl")
by_clip: dict[str, list[dict]] = {}
for line in passages_lines:
    by_clip.setdefault(line["clip"], []).append(line)
why = Counter()
listing = []
for clip in sorted(by_clip, key=int):
    text = (OLD / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
    read = read_passages(text)
    rows = items_of.get(clip, [])
    agenda = m._items(rows)
    if not agenda:
        continue
    words = [m._words(item.text) for item in agenda]
    held = Counter(word for of in words for word in of)
    weight = {word: 1 / count for word, count in held.items()}
    klass = by_clip[clip][0]["class"]
    for unit in sorted({p["unit"] for p in (after_by_vote[line["vote_id"]] for line in by_clip[clip])}):
        of_unit = [after_by_vote[line["vote_id"]] for line in by_clip[clip] if after_by_vote[line["vote_id"]]["unit"] == unit]
        now = of_unit[0]
        was = before_by_vote[now["vote_id"]]
        if what(now) not in ("unlinked:two_or_more", "text+order", "text+series") and what(was) != "unlinked:two_or_more":
            continue
        unit_words = m._words(m.unit_text(read, text, unit))
        scores = [0.0 if item.withdrawn else score for item, score in zip(agenda, m._scores(unit_words, words, weight))]
        ranked = sorted(range(len(agenda)), key=lambda place: (-scores[place], place))
        top = ranked[0]
        near = [place for place in ranked if scores[place] >= m.TEXT_FLOOR and scores[top] - scores[place] < m.TEXT_LEAD]
        second = scores[ranked[1]] if len(ranked) > 1 else 0.0
        if not near or scores[top] - second >= m.TEXT_LEAD:
            kind = "text names none or one with a lead: left two_or_more by a token method" if what(now) == "unlinked:two_or_more" else "not left by text"
            shares = ""
        else:
            common = set.intersection(*(words[place] for place in near))
            telling = [words[place] - common for place in near]
            shares = "; ".join(f"item {number_of[agenda[place].ids[0]]}: score {scores[place]:.3f}"
                               + ("" if len(near) == 1 else f", {len(t & unit_words)} of {len(t)} telling" if t
                                  else ", no telling word")
                               for place, t in zip(near, telling))
            if len(near) == 1:
                shares += f"; the second: {second:.3f}"
            got = m._series(near, words, unit_words)
            if got:
                kind = "taken by the series rule"
            elif len(near) == 1:
                kind = "refused: one near item (the second is under the floor), not a series"
            elif not all(telling):
                kind = "refused: a near item has no telling word"
            else:
                best = sorted((len(t & unit_words) / len(t) for t in telling), reverse=True)
                kind = ("refused: no share reaches 0.6" if best[0] < m.SERIES_SHARE
                        else "refused: the highest share does not lead the second by 0.3")
        why[(klass, kind)] += 1
        read_votes = [p["vote_id"] for p in of_unit]
        listing.append(f"  {klass} clip {clip} unit {unit} votes {read_votes}: before {what(was)}, now {what(now)}"
                       + (f" item {number_of[now['item_ids'][0]]} ({now['evidence']})" if now["proposal"] == "link" else "")
                       + f" | {kind}" + (f" | {shares}" if shares else ""))
for (klass, kind), n in sorted(why.items()):
    print(f"{klass}: units {n}: {kind}")
print("each unit:")
print("\n".join(listing))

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
                # A vote the pilot sampled as one with no link and that is now the consent agenda's own
                # (final-sample row 133, clip 1541, since M1 gave the meeting items): a consent row
                # asks of one item and this row asks of none, so it names no item and is set apart below.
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
    print(f"set apart, and in no tally below: {sample} row {n}, a vote the pilot sampled with no link (its meeting had no stored "
          f"item) that is the consent agenda's own vote and since M1 takes its consent items, before and after alike; "
          f"compare-links counts it `differs` because its blind answer is `none`.")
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
print("the rows whose proposal differs before and after, each against its blind reading and, where the pilot's keyed file "
      "holds the same proposal, the operator's column:")
made = Counter()
for sample in SAMPLES:
    blind = {row["n"]: row for row in table(PILOT / f"{sample}-blind.tsv")}
    pilot = {row["n"]: row for row in table(PILOT / SAMPLES[sample])}
    for b, a in zip(compared[(sample, "before")], compared[(sample, "after")]):
        if (b["proposal"], b["method"], b["item_id"]) == (a["proposal"], a["method"], a["item_id"]):
            continue
        made[f"{b['proposed']} -> {a['proposed']}"] += 1
        same_item = b["item_id"] == a["item_id"] and b["proposal"] == a["proposal"]
        print(f"  {sample} row {a['n']} clip {a['clip']} vote {a['vote_id']}: before {b['method'] or b['reason']} "
              f"{('item ' + b['printed_number']) if b['printed_number'] else ''} ({b['proposed']}) -> after {a['method'] or a['reason']} "
              f"{('item ' + a['printed_number']) if a['printed_number'] else ''} ({a['proposed']}); blind reading: item {blind[a['n']]['item']}; "
              f"the pilot's keyed row: {pilot[a['n']]['method'] or pilot[a['n']]['reason']} "
              f"{pilot[a['n']]['printed_number']} operator={pilot[a['n']]['operator']}"
              + ("; the same item, another method" if same_item else ""))
print("rows changed, by verdict before -> after: " + counts(made))
wrong_new = sum(1 for sample in SAMPLES for row in compared[(sample, "after")]
                if row["method"] == "text+series" and row["proposed"] != "right")
print(f"sampled rows now linked by text+series: "
      f"{sum(1 for sample in SAMPLES for row in compared[(sample, 'after')] if row['method'] == 'text+series')}; "
      f"of them not as the blind reading says: {wrong_new}")

print()
print("== the twelve rows of the final sample that were like items of one series (adjusted on: the rule was built on them)")
blind = {row["n"]: row for row in table(PILOT / "final-sample-blind.tsv")}
pilot = {row["n"]: row for row in table(PILOT / "final-sample.tsv")}
now = {row["n"]: row for row in compared[("final-sample", "after")]}
linked = 0
for clip, rows in TWELVE.items():
    for n in rows:
        row = now[str(n)]
        assert row["clip"] == clip and pilot[str(n)]["operator"] == "should link"
        right = row["proposal"] == "link" and row["printed_number"] == blind[str(n)]["item"]
        linked += right
        print(f"  row {n} clip {clip} vote {row['vote_id']}: read item {blind[str(n)]['item']}; operator: {pilot[str(n)]['operator']}; "
              f"now {row['method'] or row['reason']}{(' item ' + row['printed_number'] + ' (' + row['evidence'] + ')') if row['proposal'] == 'link' else ''}"
              f" -> {'links to the item read' if right else 'stays in the queue' if row['proposal'] != 'link' else 'LINKS TO ANOTHER ITEM'} [adjusted on]")
print(f"of the twelve: link to the item read={linked}, stay two_or_more={sum(1 for rows in TWELVE.values() for n in rows if now[str(n)]['reason'] == 'two_or_more')}, "
      f"link to another item={sum(1 for rows in TWELVE.values() for n in rows if now[str(n)]['proposal'] == 'link' and now[str(n)]['printed_number'] != blind[str(n)]['item'])} [adjusted on]")
