"""The reading queue of a year before 2018 (plan `birmingham-vote-rulings`, Decision Log of 2027-01-02, "the unspent
years before 2018 are not read whole"): every vote the rules leave and, for the held meetings of an unspent year, a
sample of the votes the rules link, drawn so that `score` can judge those links.

    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_held_links.py queue --run RUN --plan RUN/rematch/rules1 --year 2017
    venv/bin/python scripts/vote_rulings.py sheet --run RUN --year 2017 --split held --queue RUN/rematch/rules1/read/queue-2017-held.jsonl --city birmingham
    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_held_links.py weights --run RUN --plan RUN/rematch/rules1 --year 2017

`queue` writes `<plan>/read/queue-<year>-development.jsonl` and `-held.jsonl`: the lines of `<plan>/queue/queue-<year>.jsonl`
of that split but the per-item lines of consent votes (`consent_differs`, judged by the consent samples), in the
queue's order; and, for a held file of an unspent year, `--per-class` (20) votes of each held class among the lines of
`<plan>/plan-all.json` whose state is `confirmed` or `new_link`, in clip and index order. The draw is
`random.Random("<SEED>-<year>-<class>")` over those votes sorted by vote id, twins (`D263`) and meetings with no cached
minutes left out first. `<plan>/read/drawn-<year>-held.tsv` holds each drawn vote's id and its chance (drawn over the
size of its class's pool). `weights`, run once the sheet stands, writes `RUN/sheets/<year>-held-weights.tsv`, the row
number of each drawn vote and its chance; a row not in it was certain to be read. Prints counts only. Run twice, it
writes the same files.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

SEED = "held-links-1"
TWIN_CLIPS = {"453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"}
CLASSES = Path(__file__).with_name("meeting-classes.tsv")
LINKED = ("confirmed", "new_link")


def classes(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["clip"]: row for row in csv.DictReader(handle, delimiter="\t")}


def queue(args):
    known, read = classes(args.classes), args.plan / "read"
    read.mkdir(exist_ok=True)
    kept = {"development": [], "held": []}
    consent = 0
    for raw in (args.plan / "queue" / f"queue-{args.year}.jsonl").read_text(encoding="utf-8").splitlines():
        line = json.loads(raw)
        if line["state"] == "consent_differs":
            consent += 1
            continue
        meeting = known.get(str(line["clip"]))
        if meeting:
            kept[meeting["split"]].append(raw)
    left = {split: len(lines) for split, lines in kept.items()}
    pools = {"held_out": [], "reserve": []}
    for line in json.loads((args.plan / "plan-all.json").read_text(encoding="utf-8"))["lines"]:
        clip = str(line["clip"])
        meeting = known.get(clip)
        if (meeting and meeting["year"] == str(args.year) and meeting["class"] in pools and meeting["spent"] == "no"
                and clip not in TWIN_CLIPS and line["state"] in LINKED and line["index"] is not None
                and (args.run / "cache" / "minutes" / f"minutes-{clip}.txt").is_file()):
            pools[meeting["class"]].append(line)
    drawn, chances = [], []
    for name, pool in pools.items():
        pool.sort(key=lambda line: line["vote_id"])
        take = random.Random(f"{args.seed}-{args.year}-{name}").sample(pool, min(args.per_class, len(pool)))
        drawn += take
        chances += [(line["vote_id"], len(take), len(pool)) for line in take]
    drawn.sort(key=lambda line: (int(line["clip"]), line["index"]))
    kept["held"] += [json.dumps(line, ensure_ascii=False) for line in drawn]
    for split, lines in kept.items():
        (read / f"queue-{args.year}-{split}.jsonl").write_text("".join(raw + "\n" for raw in lines), encoding="utf-8")
    (read / f"drawn-{args.year}-held.tsv").write_text(
        "vote_id\tdrawn\tpool\n" + "".join("%d\t%d\t%d\n" % row for row in sorted(chances)), encoding="utf-8")
    print(f"{args.year}: left development={left['development']} held={left['held']} consent lines apart={consent} "
          + " ".join(f"{name} pool={len(pool)} drawn={min(args.per_class, len(pool))}" for name, pool in pools.items()))


def weights(args):
    with open(args.plan / "read" / f"drawn-{args.year}-held.tsv", newline="", encoding="utf-8") as handle:
        chance = {row["vote_id"]: (int(row["drawn"]), int(row["pool"])) for row in csv.DictReader(handle, delimiter="\t")}
    with open(args.run / "sheets" / f"{args.year}-held-rows.tsv", newline="", encoding="utf-8") as handle:
        rows = [(int(row["n"]), chance[row["id"]]) for row in csv.DictReader(handle, delimiter="\t") if row["id"] in chance]
    out = args.run / "sheets" / f"{args.year}-held-weights.tsv"
    if rows:
        out.write_text("".join(f"{n}\t{drawn / pool:.10f}\n" for n, (drawn, pool) in rows), encoding="utf-8")
    missing = len(chance) - len(rows)
    print(f"{args.year}: weights={len(rows)} drawn votes not on the sheet={missing}")
    return 1 if missing else 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("queue", "weights"))
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True, help="the dry run's directory (plan-all.json, queue/)")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--per-class", type=int, default=20)
    p.add_argument("--seed", default=SEED)
    p.add_argument("--classes", type=Path, default=CLASSES)
    args = p.parse_args(argv)
    return {"queue": queue, "weights": weights}[args.step](args) or 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
