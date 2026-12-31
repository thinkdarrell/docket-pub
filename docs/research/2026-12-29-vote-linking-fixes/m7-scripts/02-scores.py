"""Why a unit was or was not given an item (plan `birmingham-vote-linking-fixes`, M7; after the blind commit).

    02-scores.py --run DIR CLIP UNIT [CLIP UNIT ...]

For each clip and unit (the index of the unit's opening vote), from the cached minutes and the tuning
item file alone: the unit's length, the tokens each anchor method reads in it and the items each names,
and the four items highest by words with their scores as `text` scores them. It reads tuning meetings
only (the class is asserted by the clip id's arithmetic), changes nothing and writes nothing. It uses
the matcher's own functions, private ones among them, so its figures are the matcher's.
"""

import argparse
import hashlib
import json
from pathlib import Path

from docket.analysis import vote_item_match as m
from docket.analysis.vote_passage import read_passages


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("pairs", nargs="+")
    a = p.parse_args()
    run = Path(a.run)
    rows = {}
    for line in open(run / "out" / "items-tuning.jsonl", encoding="utf-8"):
        d = json.loads(line)
        rows.setdefault(str(d["clip"]), []).append(d)
    for clip, unit in zip(a.pairs[::2], map(int, a.pairs[1::2])):
        assert int(hashlib.md5(clip.encode()).hexdigest()[:8], 16) % 4 in (2, 3), f"clip {clip} is not tuning"
        text = (run / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
        passages = read_passages(text)
        agenda = m._items(rows[clip])
        number = {d["item_id"]: d["printed_number"] for d in rows[clip]}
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
        print(f"clip {clip} unit {unit}: characters={len(words)} votes (index, role, start, declared end)={votes}")
        for name, tokens in m._TOKENS.items():
            found = tokens(words)
            named = m._named(found, [tokens(item.text) for item in agenda])
            print(f"  {name}: tokens in the unit={len(found)} items named="
                  f"{ {number[agenda[i].ids[0]]: t for i, t in named.items()} }")
        print("  by words: " + "; ".join(
            f"item {number[agenda[i].ids[0]]} {scores[i]:.3f}"
            f"{' consent' if agenda[i].consent else ''}{' WITHDRAWN' if agenda[i].withdrawn else ''}"
            f" ({len(agenda[i].text)} characters)" for i in ranked))


if __name__ == "__main__":
    main()
