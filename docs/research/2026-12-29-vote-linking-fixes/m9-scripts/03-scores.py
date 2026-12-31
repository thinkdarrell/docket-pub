"""Why a unit was or was not given an item (plan `birmingham-vote-linking-fixes`, M9; after the blind commit).

    03-scores.py --run DIR ROW [ROW ...]

M7's `02-scores.py` for rows of the final sample. For each row named, from the committed keyed and blind
tables, the cached minutes and the held item file: the vote's unit (the index of its opening vote), the
unit's length and votes, the tokens each anchor method reads in it and the items each names, the four
items highest by words with their scores as `text` scores them, and the first 260 characters of the
item proposed and of the item read. It reads only meetings that have a row in the final sample (held
meetings of 2013, 2018 and 2021, spent by that sample), changes nothing and writes nothing. It uses the
matcher's own functions, private ones among them, so its figures are the matcher's.
"""

import argparse
import csv
import json
import re
from pathlib import Path

from docket.analysis import vote_item_match as m
from docket.analysis.vote_passage import read_passages

R = Path(__file__).resolve().parent.parent


def table(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("rows", nargs="+", type=int)
    a = p.parse_args()
    run = Path(a.run)
    keyed = {int(r["n"]): r for r in table(R / "final-sample.tsv")}
    blind = {int(r["n"]): r for r in table(R / "final-sample-blind.tsv")}
    clips = {r["clip"] for r in keyed.values()}
    assert all(r["meeting_date"][:4] in ("2013", "2018", "2021") for r in keyed.values())
    items = {}
    for line in open(run / "out" / "items-held.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if str(d["clip"]) in clips:
            items.setdefault(str(d["clip"]), []).append(d)
    for n in a.rows:
        k, b = keyed[n], blind[n]
        clip = k["clip"]
        text = (run / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
        passages = read_passages(text)
        vote = next(v for v in passages if v.index == int(b["index"]))
        unit = vote.unit
        agenda = m._items(items[clip])
        number = {d["item_id"]: d["printed_number"] for d in items[clip]}
        words = m.unit_text(passages, text, unit)
        votes = [(v.index, v.role, v.start, v.declared_end) for v in m._unit_votes(passages, unit)]
        item_words = [m._words(item.text) for item in agenda]
        counts = {}
        for ws in item_words:
            for w in ws:
                counts[w] = counts.get(w, 0) + 1
        weight = {w: 1 / c for w, c in counts.items()}
        scores = m._scores(m._words(words), item_words, weight)
        ranked = sorted(range(len(agenda)), key=lambda i: (-scores[i], i))[:4]
        what = k["method"] or k["reason"]
        print(f"row {n} clip {clip} {k['meeting_date']} vote index {b['index']} role {vote.role} | proposed {k['proposal']} "
              f"{what} {k['printed_number']} ({k['evidence']}) | read {b['item']}"
              + (f" (asks about item {b['asks']})" if b["asks"] else ""))
        print(f"  unit {unit}: characters={len(words)} votes (index, role, start, declared end)={votes}")
        for name, tokens in m._TOKENS.items():
            found = tokens(words)
            named = m._named(found, [tokens(item.text) for item in agenda])
            print(f"  {name}: tokens in the unit={len(found)} items named="
                  f"{ {number[agenda[i].ids[0]]: t for i, t in named.items()} }")
        print("  by words: " + "; ".join(
            f"item {number[agenda[i].ids[0]]} {scores[i]:.3f}"
            f"{' consent' if agenda[i].consent else ''}{' WITHDRAWN' if agenda[i].withdrawn else ''}"
            f" ({len(agenda[i].text)} characters)" for i in ranked))
        for label, num in (("proposed", k["printed_number"]), ("asked", b["asks"]), ("read", b["item"])):
            if str(num).strip().isdigit():
                for i, item in enumerate(agenda):
                    if str(number[item.ids[0]]) == str(num).strip():
                        shown = re.sub(r"\s+", " ", item.text)[:260]
                        print(f"  item {num} ({label}; {scores[i]:.3f}{' consent' if item.consent else ''}"
                              f"{' WITHDRAWN' if item.withdrawn else ''}): {shown}")


if __name__ == "__main__":
    main()
