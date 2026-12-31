"""What another floor or lead of the text method would do to the votes both tuning samples
read blind (plan `birmingham-vote-linking-pilot-rematch`, M6). Run after both blind pairs
and both comparisons. For each value: the votes with a blind reading of which item (consent
rows apart) whose proposal is a link to the item read, a link to another or to none, no link
where none was read, and no link where an item was read. Tuning only; it writes nothing.
"""
import collections
import csv
import json
from pathlib import Path

from docket.analysis import vote_item_match as m
from docket.analysis.vote_passage import read_passages
from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
PART = Path(__file__).resolve().parents[1]

lines = [json.loads(line) for line in (RUN / "out2" / "passages-tuning.jsonl").open(encoding="utf-8")]
items = collections.defaultdict(list)
for line in (RUN / "out" / "items-tuning.jsonl").open(encoding="utf-8"):
    row = json.loads(line)
    items[row["clip"]].append(row)
clips = sorted({line["clip"] for line in lines}, key=int)
assert all(meeting_class(clip) == "tuning" for clip in clips)
text = {clip: (RUN / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8") for clip in clips}
passages = {clip: read_passages(text[clip]) for clip in clips}
read = {}
for name in ("tuning-sample-blind.tsv", "tuning-sample-2-blind.tsv"):
    for row in csv.DictReader((PART / name).open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        if not row["asks"]:
            read[int(row["vote_id"])] = row["item"]


def run():
    count = collections.Counter()
    for clip in clips:
        rows = items.get(clip, [])
        number = {row["item_id"]: str(row["printed_number"]) for row in rows}
        proposals = m.propose_links(passages[clip], text[clip], rows)
        for line in lines:
            if line["clip"] != clip:
                continue
            proposal = proposals[line["index"]]
            count["votes linked"] += proposal.kind == "link"
            want = read.get(line["vote_id"])
            if want is None:
                continue
            if proposal.kind == "link":
                count["link right" if number[proposal.item_ids[0]] == want else "link wrong"] += 1
            else:
                count["no link right" if want == "none" else "no link, an item read"] += 1
    return " ".join(f"{key}={count[key]}" for key in ("link right", "link wrong", "no link right", "no link, an item read", "votes linked"))


print("votes with a blind reading of which item, both samples: %d" % len(read))
print("floor %.2f lead %.2f (as mended): %s" % (m.TEXT_FLOOR, m.TEXT_LEAD, run()))
for floor in (0.45, 0.40, 0.30):
    m.TEXT_FLOOR = floor
    print("floor %.2f lead %.2f: %s" % (floor, m.TEXT_LEAD, run()))
m.TEXT_FLOOR = 0.5
for lead in (0.10, 0.05):
    m.TEXT_LEAD = lead
    print("floor %.2f lead %.2f: %s" % (m.TEXT_FLOOR, lead, run()))
