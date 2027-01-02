"""The final check of plan `birmingham-vote-rulings`: 300 links and 100 votes with no link, drawn from what the site
would show, and read afresh (the plan's Decision Log, "the final check, its design"; 2027-01-02).

    PGOPTIONS='-c default_transaction_read_only=on' DATABASE_URL=<the copy with every ruling and rematch applied> \
      venv/bin/python docs/research/2027-01-01-vote-links-finish/final_check.py draw --run RUN --plan PLAN --seed final-check-1
    venv/bin/python scripts/vote_rulings.py sheet --run RUN --year final-votes --split held --lines RUN/final/votes.jsonl --city birmingham
    venv/bin/python scripts/vote_rulings.py sheet --run RUN --year final-items --split held --lines RUN/final/items.jsonl --city birmingham
    venv/bin/python docs/research/2027-01-01-vote-links-finish/final_check.py score --run RUN

`draw` reads the copy and the plan file of the rematch's dry run the copy was made from, and prints counts only. Of
the meetings of `--class` (reserve) that are not spent and no twin it takes: `amount` 45, `text` 45 and `case_number` 30
votes the rules link by themselves from 2017 on (by the plan, whatever a ruling then made of them, so that a link a reader
took away still counts against its method), and of all other linked votes, by year in proportion, as many as make 200 votes
with an active link that are not the consent agenda's; 100 links of
consent votes, by year in proportion; 100 votes with no active link, by year in proportion, of meetings with an agenda and
with a place in the minutes. Each stratum is `random.Random("<seed>/<stratum>")`'s sample of its votes in order of id. The
keys (`RUN/final/key.json`: what each row's vote is linked to, its stratum, the stratum's size) are opened by `score`
alone. The sheets hold none of it.

`score` joins the key to the merged readings (`RUN/readings/final-votes/held/merged.tsv`, `.../final-items/...`) and
prints counts and the four verdicts. A linked vote is right when the item the reader named is among its links; for a
method's own rate the item the plan gives by that method is held to the reading instead. A row still unsure after the third
reading is not right.
"""
import argparse
import csv
import json
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

from docket.services.vote_rulings import TWIN_CLIPS, items_of

CLASSES = Path(__file__).with_name("meeting-classes.tsv")
METHODS = {"amount": 45, "text": 45, "case_number": 30}
LINKED, CONSENT, UNLINKED = 200, 100, 100
STATES = ("confirmed", "new_link")


def shares(sizes: dict, total: int) -> dict:
    """`total` rows over the strata in proportion to their sizes, by largest remainder, none more than it has."""
    whole = sum(sizes.values())
    total = min(total, whole)
    exact = {k: total * n / whole for k, n in sizes.items()}
    got = {k: int(v) for k, v in exact.items()}
    for k in sorted(sizes, key=lambda k: (got[k] - exact[k], k))[:total - sum(got.values())]:
        got[k] += 1
    return got


def sample(rows: list, count: int, seed: str) -> list:
    return random.Random(seed).sample(sorted(rows, key=lambda r: r["id"]), min(count, len(rows)))


def by_year(rows: list, total: int, seed: str) -> list:
    years = defaultdict(list)
    for row in rows:
        years[row["year"]].append(row)
    got = shares({y: len(v) for y, v in years.items()}, total)
    return [r for y in sorted(years) for r in sample(years[y], got[y], f"{seed}/{y}")]


def draw(run: Path, plan: Path, name: str, seed: str, out: Path) -> None:
    with open(CLASSES, newline="", encoding="utf-8") as fh:
        keep = {r["clip"] for r in csv.DictReader(fh, delimiter="\t")
                if r["class"] == name and r["spent"] == "no" and r["clip"] not in TWIN_CLIPS}
    lines = {line["vote_id"]: line for line in json.loads(plan.read_text(encoding="utf-8"))["lines"]
             if str(line["clip"]) in keep}
    with psycopg2.connect(os.environ["DATABASE_URL"]) as con, con.cursor() as cur:
        cur.execute("""SELECT v.id, m.external_id, EXTRACT(YEAR FROM m.meeting_date)::int, v.source, v.no_item_reason,
                              COALESCE(ARRAY_AGG(l.agenda_item_id ORDER BY l.agenda_item_id)
                                       FILTER (WHERE l.is_active), '{}'),
                              (SELECT COUNT(*) FROM agenda_items a WHERE a.meeting_id = m.id)
                         FROM votes v JOIN meetings m ON m.id = v.meeting_id
                         JOIN municipalities u ON u.id = m.municipality_id
                         LEFT JOIN vote_agenda_items l ON l.vote_id = v.id
                        WHERE u.slug = 'birmingham' GROUP BY v.id, m.id""")
        votes = [dict(zip(("id", "clip", "year", "source", "none", "links", "items"), row, strict=True))
                 for row in cur.fetchall() if str(row[1]) in keep]
        cur.execute("SELECT id FROM meetings WHERE external_id = ANY(%s)", (sorted(keep),))
        meetings = [row[0] for row in cur.fetchall()]
    with psycopg2.connect(os.environ["DATABASE_URL"]) as con, con.cursor(cursor_factory=RealDictCursor) as cur:
        number = {i: g["printed_number"] for groups in items_of(cur, meetings).values() for g in groups for i in g["item_ids"]}
    left = Counter()
    pools: dict[str, list] = defaultdict(list)
    for vote in votes:
        line = lines.get(vote["id"])
        if vote["source"] != "minutes_text":
            left["read from the video"] += 1
        elif vote["items"] == 0:
            left["no agenda on the site"] += 1
        elif line is None or line["index"] is None:
            left["no place in the minutes"] += 1
        elif line["role"] == "consent_block":
            if not vote["links"]:
                pools["unlinked"].append(vote)
            pools["consent"] += [{**vote, "id": (vote["id"], item), "item": item} for item in vote["links"] if item in number]
            left["consent links to an item with no printed number"] += sum(item not in number for item in vote["links"])
        else:
            if vote["year"] >= 2017 and line["state"] in STATES and line["method"] in METHODS:
                pools[line["method"]].append(vote)
            elif vote["links"]:
                pools["other"].append(vote)
            if not vote["links"]:
                pools["unlinked"].append(vote)
    took = {m: sample(pools[m], n, f"{seed}/{m}") for m, n in METHODS.items()}
    linked = sum(bool(vote["links"]) for drawn in took.values() for vote in drawn)
    took["other"] = by_year(pools["other"], LINKED - linked, f"{seed}/other")
    met = {vote["id"] for drawn in took.values() for vote in drawn}
    pools["unlinked"] = [vote for vote in pools["unlinked"] if vote["id"] not in met]
    took["consent"] = by_year(pools["consent"], CONSENT, f"{seed}/consent")
    took["unlinked"] = by_year(pools["unlinked"], UNLINKED, f"{seed}/unlinked")
    key, rows, items = [], [], []
    for stratum, drawn in took.items():
        for vote in drawn:
            vid = vote["id"][0] if stratum == "consent" else vote["id"]
            line = dict(lines[vid])
            line.pop("asks", None)
            rule = line["printed_numbers"] if stratum in METHODS else []
            one = {"vote_id": vid, "stratum": stratum, "pool": sum(stratum == "unlinked" or bool(v["links"]) for v in pools[stratum]),
                   "drawn": len(drawn), "year": vote["year"], "links": [str(number[i]) for i in vote["links"] if i in number],
                   "rule": [str(n) for n in rule]}
            if stratum == "consent":
                one["asks"] = str(number[vote["item"]])
                items.append({**line, "state": "consent_differs", "asks": one["asks"], "side": "links"})
            else:
                rows.append({**line, "state": "unlinked", "method": None, "item_ids": [], "printed_numbers": []})
            key.append(one)
    out.mkdir(parents=True, exist_ok=True)
    for file, found in (("votes.jsonl", rows), ("items.jsonl", items)):
        found.sort(key=lambda r: (int(r["clip"]), r["index"], int("".join(filter(str.isdigit, r.get("asks") or "0")) or 0)))
        (out / file).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found), encoding="utf-8")
    (out / "key.json").write_text(json.dumps({"seed": seed, "class": name, "rows": key}), encoding="utf-8")
    print(f"class={name} meetings={len(keep)} votes={len(votes)} left out={dict(left)}")
    print(f"drawn for a method, with no link on the site: {sum(not v['links'] for m in METHODS for v in took[m])}")
    for stratum, drawn in took.items():
        years = Counter(r["year"] for r in drawn)
        print(f"{stratum}: drawn={len(drawn)} of {len(pools[stratum])}; " + " ".join(f"{y}={n}" for y, n in sorted(years.items())))


def table(run: Path, name: str, split: str) -> dict:
    """`{(vote id, item asked about or ""): (answer, unsure)}` of a sheet's merged readings."""
    with open(run / "sheets" / f"{name}-{split}-rows.tsv", newline="", encoding="utf-8") as fh:
        asked = {r["n"]: r["asks"].strip() for r in csv.DictReader(fh, delimiter="\t")}
    with open(run / "readings" / name / split / "merged.tsv", newline="", encoding="utf-8") as fh:
        return {(int(r["id"]), asked[r["n"]]): (r["answer"], r["unsure"].strip().lower() not in ("", "no", "0", "false"))
                for r in csv.DictReader(fh, delimiter="\t")}


def say(label: str, verdicts: list[str], bar: float | None) -> bool:
    c = Counter(verdicts)
    rate = c["right"] / len(verdicts) if verdicts else 0.0
    print(f"{label}: rows={len(verdicts)} right={c['right']} wrong={c['wrong']} unsure={c['unsure']} rate={rate:.2%}"
          + ("" if bar is None else f" bar={bar:.0%}: {'passes' if rate >= bar else 'FAILS'}"))
    return bar is None or rate >= bar


def score(run: Path, out: Path, split: str) -> bool:
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))["rows"]
    votes, items = table(run, "final-votes", split), table(run, "final-items", split)
    seen: dict[str, list] = defaultdict(list)
    rule: dict[str, list] = defaultdict(list)
    size = {}
    for row in key:
        asks = row.get("asks", "")
        answer, unsure = (items if asks else votes)[(row["vote_id"], asks)]
        size[row["stratum"]] = row["pool"]
        if row["stratum"] == "unlinked":
            verdict = "unsure" if unsure else ("rightly left" if answer == "none" else "should have been linked")
        else:
            if row["rule"]:
                rule[row["stratum"]].append("unsure" if unsure else ("right" if answer in row["rule"] else "wrong"))
            if not asks and not row["links"]:
                continue                                 # the method's row alone: the site shows no link
            good = answer == "yes" if asks else answer in row["links"]
            verdict = "unsure" if unsure else ("right" if good else "wrong")
        seen[row["stratum"]].append(verdict)
    votes_side = [s for s in (*METHODS, "other") if seen[s]]
    links = [v for s in (*votes_side, "consent") for v in seen[s]]
    ok = [say("the 300 links", links, 0.97), say("consent agenda's links, item by item", seen["consent"], 0.97)]
    weighted = sum(size[s] * seen[s].count("right") / len(seen[s]) for s in votes_side) / sum(size[s] for s in votes_side)
    print(f"other votes' links, weighted by stratum: rate={weighted:.2%} bar=97%: {'passes' if weighted >= 0.97 else 'FAILS'}")
    ok.append(weighted >= 0.97)
    say("  other votes' links, as drawn", [v for s in votes_side for v in seen[s]], None)
    say("  of them, not by a rule of 2017 on", seen["other"], None)
    ok += [say(f"method {m}", rule[m], 0.95) and len(rule[m]) >= 20 for m in METHODS]
    c = Counter(seen["unlinked"])
    ok.append(c["should have been linked"] <= 5)
    print(f"votes with no link: rows={sum(c.values())} rightly left={c['rightly left']} unsure={c['unsure']} "
          f"should have been linked={c['should have been linked']} (at most 5): {'passes' if ok[-1] else 'FAILS'}")
    print("THE FINAL CHECK " + ("PASSES" if all(ok) else "FAILS"))
    return all(ok)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("draw", "score"))
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--class", dest="name", default="reserve", choices=("reserve", "tuning"))
    parser.add_argument("--seed")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    out = args.out or args.run / "final"
    if args.command == "score":
        return 0 if score(args.run, out, "held" if args.name == "reserve" else "development") else 1
    if not args.seed or not args.plan:
        parser.error("draw needs --seed and --plan")
    if (out / "key.json").exists():
        parser.error(f"{out / 'key.json'} exists: the sample is drawn once")
    draw(args.run, args.plan, args.name, args.seed, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
