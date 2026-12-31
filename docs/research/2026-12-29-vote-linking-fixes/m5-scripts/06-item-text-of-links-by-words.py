"""Plan birmingham-vote-linking-fixes, M5: how much text the item of a link by words holds, tuning only.

Reads $NEW/out/items-tuning.jsonl and proposed-links-tuning.jsonl and no file of a held class;
asserts class tuning on every line read. For each year and each method by words (text,
text+order, text+series): the links, the median length of the linked item's title and
description together, and how many are under 40 characters; and for 2009, the first four
links of each such method with the item's title. Opens no database.

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m5-scripts/06-item-text-of-links-by-words.py
"""
import collections
import json
import sys

sys.path.insert(0, "src")
from docket.services.pilot_snapshot import meeting_class  # noqa: E402

OUT = "/home/thinkdarrell/docket-pub-runs/vote-fixes/out/"
items = {}
for line in open(OUT + "items-tuning.jsonl"):
    d = json.loads(line)
    assert d["class"] == "tuning" == meeting_class(d["clip"])
    items[d["item_id"]] = d
shown = collections.Counter()
lengths = collections.defaultdict(list)
for line in open(OUT + "proposed-links-tuning.jsonl"):
    p = json.loads(line)
    assert p["class"] == "tuning" == meeting_class(p["clip"])
    year = p["meeting_date"][:4]
    if p["proposal"] == "link" and p["method"] in ("text", "text+series", "text+order"):
        item = items[p["item_ids"][0]]
        title = " ".join((item["title"] or "").split())
        lengths[(year, p["method"])].append(len(title) + len(item["description"] or ""))
        if year == "2009" and shown[p["method"]] < 4:
            shown[p["method"]] += 1
            print(f"{year} {p['method']} tuning clip {p['clip']} | {p['evidence']} | the item's title: {title[:90]}")
for key in sorted(lengths):
    v = sorted(lengths[key])
    print(f"{key[0]} tuning {key[1]}: links={len(v)} median characters of the item's title and description={v[len(v) // 2]} "
          f"under 40 characters={sum(x < 40 for x in v)}")
for year in ("2009", "2013", "2014", "2018", "2021"):
    v = sorted(len(" ".join((d["title"] or "").split())) + len(d["description"] or "")
               for d in items.values() if d["meeting_date"][:4] == year)
    print(f"{year} tuning items: n={len(v)} median characters of title and description={v[len(v) // 2]} "
          f"under 40 characters={sum(x < 40 for x in v)}")
