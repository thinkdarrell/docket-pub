"""Why the matcher proposed what it did for one vote of a tuning meeting (plan
`birmingham-vote-linking-pilot-rematch`, M6). Run only after the blind readings
of the sample were committed. It reads the minutes and the item lines of a
meeting of class tuning, runs `read_passages` and `propose_links`, and prints the
vote's unit, the tokens each anchor names and the items highest by words.

    diagnose.py <clip> <index> [<index> ...]
"""
import json
import sys
from pathlib import Path

from docket.analysis import vote_item_match as m
from docket.analysis.vote_passage import read_passages
from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")


def load(clip):
    assert meeting_class(clip) == "tuning" and clip not in {"453", "454"}, clip
    text = (RUN / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
    rows = [row for row in map(json.loads, (RUN / "out" / "items-tuning.jsonl").open(encoding="utf-8")) if row["clip"] == clip]
    return text, rows


def main(argv):
    clip = argv[0]
    text, rows = load(clip)
    passages = read_passages(text)
    proposals = m.propose_links(passages, text, rows)
    agenda = m._items(rows)
    number = {item.ids[0]: next(r["printed_number"] for r in rows if r["item_id"] == item.ids[0]) for item in agenda}
    item_words = [m._words(item.text) for item in agenda]
    counts = {}
    for words in item_words:
        for word in words:
            counts[word] = counts.get(word, 0) + 1
    weight = {word: 1 / count for word, count in counts.items()}
    for index in map(int, argv[1:]):
        vote, proposal = passages[index], proposals[index]
        print(f"== clip {clip} index {index}: role={vote.role} unit={vote.unit} opens={vote.opens_document} number={vote.number} "
              f"-> {proposal.kind} {proposal.method or proposal.reason} item={[number.get(i) for i in proposal.item_ids][:3]} {proposal.evidence}")
        if vote.unit < 0:
            continue
        votes = m._unit_votes(passages, vote.unit)
        print("   unit votes:", [(v.index, v.role, v.start, v.declared_end, v.heading_numbers) for v in votes])
        words = m.unit_text(passages, text, vote.unit)
        print("   unit text %d chars, begins: %r" % (len(words), words[:420]))
        scores = m._scores(m._words(words), item_words, weight)
        for name in m.ANCHORS:
            tokens = m._TOKENS[name](words)
            held = [m._TOKENS[name](item.text) for item in agenda]
            where = {t: [number[agenda[p].ids[0]] for p, of in enumerate(held) if t in of] for t in sorted(tokens)}
            if tokens:
                print("   %s: %s" % (name, where))
        for place in sorted(range(len(agenda)), key=lambda p: -scores[p])[:2]:
            print("   %.3f item %s%s: %s" % (scores[place], number[agenda[place].ids[0]], " (consent)" if agenda[place].consent else "", agenda[place].text[:260].replace("\n", " ")))


if __name__ == "__main__":
    main(sys.argv[1:])
