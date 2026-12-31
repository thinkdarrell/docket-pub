"""Plan birmingham-vote-linking-fixes, M2: the variants of the series rule that were tried, and what each takes.

Reads files only and opens no database. For every unit of the old years in which `text` names an
item over the floor with no lead and no token names one (the units M2's rematch leaves
`two_or_more` by text, or gives to `text+order` or `text+series`), each variant is asked which
item it would take, and the answer is set beside the blind reading of the unit's votes in the
pilot's three link samples. The variant as built is the first. This is the rule's arithmetic
alone: it does not run agenda order after a variant. Every figure is on rows the rule was
adjusted on. Run from the worktree root, after 01-rematch.sh:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m2-scripts/03-variants.py > docs/research/2026-12-29-vote-linking-fixes/m2-variants.txt
"""

import json
from fractions import Fraction
from pathlib import Path

from docket.analysis import vote_item_match as m
from docket.analysis.vote_passage import read_passages

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
PILOT = Path("docs/research/2026-12-28-vote-linking-pilot/part-two")
CLASSES = ("tuning", "held_out", "reserve")
TWELVE = {5406, 5408, 5398, 5403, 5401, 5770, 5760, 5768, 5761, 5769, 2438, 2439}


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(path: Path) -> list[dict]:
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n") if line]
    return [dict(zip(rows[0], cells)) for cells in rows[1:]]


def pairs(text: str) -> set:
    words = m._WORD_RE.findall(text.lower())
    return set(zip(words, words[1:]))


def rule(near, of_item, of_unit, share, lead):
    """The series rule over any kind of token: the place taken and the two highest shares, or None."""
    if len(near) < 2:
        return None
    common = set.intersection(*(of_item[place] for place in near))
    telling = [of_item[place] - common for place in near]
    if not all(telling):
        return None
    shares = sorted(((Fraction(len(t & of_unit), len(t)), place) for t, place in zip(telling, near)),
                    key=lambda found: (-found[0], found[1]))
    (first, place), (second, _other) = shares[:2]
    if first >= share and first - second >= lead:
        return place, f"{float(first):.3f} over {float(second):.3f}"
    return None


# name -> (share, lead, the unit's words from: whole text or caption, near items: over the floor or all within the lead, tokens)
VARIANTS = {
    "as built: share 0.6, lead 0.3, whole text": (0.6, 0.3, "text", "floor", "words"),
    "share 0.5": (0.5, 0.3, "text", "floor", "words"),
    "share 0.75": (0.75, 0.3, "text", "floor", "words"),
    "lead 0.5": (0.6, 0.5, "text", "floor", "words"),
    "lead 0.2": (0.6, 0.2, "text", "floor", "words"),
    "lead 0.15": (0.6, 0.15, "text", "floor", "words"),
    "lead 0.05": (0.6, 0.05, "text", "floor", "words"),
    "the caption in place of the whole text": (0.6, 0.3, "caption", "floor", "words"),
    "an item under the floor and within the lead counted as near": (0.6, 0.3, "text", "wide", "words"),
    "adjacent pairs of words in place of words": (0.6, 0.3, "text", "floor", "pairs"),
    "words, and pairs where words take nothing": (0.6, 0.3, "text", "floor", "words then pairs"),
}

read = {}
for name in ("tuning-sample", "tuning-sample-2", "final-sample"):
    for row in table(PILOT / f"{name}-blind.tsv"):
        if not row["asks"]:
            read[int(row["vote_id"])] = row["item"]
after = {p["vote_id"]: p for c in CLASSES for p in lines(OLD / "out3" / "m2" / f"proposed-links-{c}.jsonl")}
items_of: dict[str, list[dict]] = {}
for i in lines(OLD / "out3" / "items-tuning.jsonl") + lines(OLD / "out3" / "items-held.jsonl"):
    items_of.setdefault(i["clip"], []).append(i)
by_clip: dict[str, list[dict]] = {}
for line in lines(OLD / "out2" / "passages-tuning.jsonl") + lines(OLD / "out2" / "passages-held.jsonl"):
    by_clip.setdefault(line["clip"], []).append(line)

units = []          # (class, clip, unit, votes, how it stands, per-variant inputs)
for clip in sorted(by_clip, key=int):
    rows = items_of.get(clip, [])
    agenda = m._items(rows)
    if not agenda:
        continue
    text = (OLD / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
    passages = read_passages(text)
    number = {row["item_id"]: row["printed_number"] for row in rows}
    words = [m._words(item.text) for item in agenda]
    held: dict[str, int] = {}
    for of in words:
        for word in of:
            held[word] = held.get(word, 0) + 1
    weight = {word: 1 / count for word, count in held.items()}
    proposals = [after[line["vote_id"]] for line in by_clip[clip]]
    for unit in sorted({p["unit"] for p in proposals}):
        of_unit = [p for p in proposals if p["unit"] == unit]
        stands = of_unit[0]["method"] or of_unit[0]["reason"]
        if stands not in ("two_or_more", "text+order", "text+series"):
            continue
        whole = m.unit_text(passages, text, unit)
        scores = [0.0 if item.withdrawn else score for item, score in zip(agenda, m._scores(m._words(whole), words, weight))]
        ranked = sorted(range(len(agenda)), key=lambda place: (-scores[place], place))
        top = ranked[0]
        second = scores[ranked[1]] if len(ranked) > 1 else 0.0
        if scores[top] < m.TEXT_FLOOR or scores[top] - second >= m.TEXT_LEAD:
            continue
        within = [place for place in ranked if scores[top] - scores[place] < m.TEXT_LEAD and scores[place] > 0]
        units.append({
            "class": of_unit[0]["class"], "clip": clip, "unit": unit, "votes": [p["vote_id"] for p in of_unit],
            "stands": stands, "number": [number[item.ids[0]] for item in agenda], "words": words,
            "pairs": [pairs(item.text) for item in agenda],
            "text": whole, "caption": passages[unit].caption or "",
            "floor": [place for place in within if scores[place] >= m.TEXT_FLOOR], "wide": within,
        })

print("# Plan birmingham-vote-linking-fixes, M2: the variants tried. Written by m2-scripts/03-variants.py; files only, no database.")
print(f"# units in which text names an item over the floor with no lead and no token names one: {len(units)} "
      f"({sum(len(u['votes']) for u in units)} votes); votes of them with a blind reading: "
      f"{sum(1 for u in units for v in u['votes'] if v in read)}. All figures adjusted on.")
built = {}
for name, (share, lead, source, near, tokens) in VARIANTS.items():
    taken = {}
    for u in units:
        got = None
        if tokens in ("words", "words then pairs"):
            got = rule(u[near], u["words"], m._words(u[source]), share, lead)
        if got is None and tokens in ("pairs", "words then pairs"):
            got = rule(u[near], u["pairs"], pairs(u[source]), share, lead)
        if got:
            taken[(u["clip"], u["unit"])] = (u["number"][got[0]], got[1], u)
    if not built:
        built = taken
    votes = [(v, number) for number, _e, u in taken.values() for v in u["votes"]]
    right = sum(1 for v, number in votes if v in read and read[v] == number)
    wrong = [(v, number, read[v]) for v, number in votes if v in read and read[v] != number]
    twelve = sum(1 for v, number in votes if v in TWELVE and read[v] == number)
    print()
    print(f"== {name}")
    print(f"units taken={len(taken)} votes={len(votes)} | votes with a blind reading: to the item read={right} "
          f"to another item={len(wrong)} | of the twelve rows: {twelve} | units of the variant as built not taken="
          f"{len(set(built) - set(taken))} units taken that it does not take={len(set(taken) - set(built))} "
          f"units given another item than it gives={sum(1 for k in set(taken) & set(built) if taken[k][0] != built[k][0])}")
    for v, number, said in wrong:
        print(f"  NOT AS READ: vote {v} taken to item {number}; the blind reading says {said}")
    for key in sorted(set(taken) - set(built), key=lambda k: (int(k[0]), k[1])):
        number, evidence, u = taken[key]
        print(f"  takes, where the variant as built takes nothing: {u['class']} clip {key[0]} unit {key[1]} votes {u['votes']} "
              f"(stands {u['stands']}) -> item {number} ({evidence}); blind: {[read.get(v) for v in u['votes']]}")
    for key in sorted(set(built) - set(taken), key=lambda k: (int(k[0]), k[1])):
        number, evidence, u = built[key]
        print(f"  takes nothing, where the variant as built takes item {number}: {u['class']} clip {key[0]} unit {key[1]} "
              f"votes {u['votes']}; blind: {[read.get(v) for v in u['votes']]}")
