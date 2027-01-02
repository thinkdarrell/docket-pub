"""Draw a sample of the consent votes' items to be read one by one, from the queue files of a rematch dry run: per-item
lines (`consent_differs`), each a question about one item of one consent vote (plan `birmingham-vote-rulings`).

The consent sample (M5, first part): the items the stored links and the proposals differ on, for the blind sheet
`RUN/sheets/consent-sample-development.md` and, with `--split held` and another seed, the sealed
`RUN/sheets/consent-sample-held.md` (2027-01-02; its readings are never opened by a rule designer).

    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_consent_sample.py RUN/rematch/m2b/queue > RUN/sheets/consent-sample-lines.jsonl

The pool is every line of every `queue-<year>.jsonl` under the directory given whose `state` is
`consent_differs`, whose clip is a meeting of the split's class by the arithmetic of `meeting_class` (decision
`0165`; `tuning` for development, `held_out` or `reserve` for held) and not one of the ten twin clips of `D263`, the
items by `consent_stretch` left out. The draw is seeded with the string `consent-sample-1`
and takes, side by side, `proposal` first (the scarcer side) then `links`, lines in a shuffled order,
up to `--per-side` (60) of each side and `--per-meeting` (2) rows of one meeting over both sides; the
lines drawn are written in the order of the queue files (year, then file order), one JSON object a line,
unchanged, to standard output, and the counts by side and year to standard error.

The stretch sample (the second rules milestone): the items the method `consent_stretch` proposes, alone.

    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_consent_sample.py RUN/rematch/rules2/queue --stretch --class held_out --seed SEED --rows 120 --least 3 --chances RUN/sheets/stretch-sample-held-drawn.tsv > RUN/sheets/stretch-sample-held-lines.jsonl
    venv/bin/python scripts/vote_rulings.py sheet --run RUN --year stretch-sample --split held --queue RUN/sheets/stretch-sample-held-lines.jsonl --city birmingham
    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_consent_sample.py --weights RUN --split held --chances RUN/sheets/stretch-sample-held-drawn.tsv

With `--stretch` the pool is the lines whose method is `consent_stretch`, of the meetings of `--class` (by default the
classes of `--split`), the twins and, for a sealed class, the spent meetings left out, since `score` counts neither. A
stratum is a year of a class. `--rows` lines are shared over the strata, `--least` to each or all it has, the rest in
proportion to what it holds (`allocate` of `docket.services.vote_rulings_score`), and within a stratum they are
`random.Random("<seed>/<class>/<year>")`'s sample of its lines in order of vote and item, so each line of a stratum has
the same chance, drawn over pool. `--chances` takes one line a row drawn: vote id, item asked about, class, year, lines
drawn of the stratum, lines in its pool. Meetings are not capped, since a cap would spoil the chances. `--weights`, run once the sheet stands,
writes `RUN/sheets/stretch-sample-<split>-weights.tsv`, each row number of the sheet and its chance, which `score` reads;
it exits 1 when a row of the sheet was not drawn or a drawn line is not on the sheet.

Nothing here reads a database or a reading, and of a sealed class only counts are printed. Run twice, each writes the same
lines.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_rulings_score import allocate

SEED = "consent-sample-1"
TWIN_CLIPS = {"453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"}
SIDES = ("proposal", "links")   # the scarcer side first
STRETCH = "consent_stretch"
CLASSES_OF = {"development": ("tuning",), "held": ("held_out", "reserve")}
CLASSES = Path(__file__).with_name("meeting-classes.tsv")
CHANCE_COLUMNS = ("vote_id", "asks", "class", "year", "drawn", "pool")


def item_lines(queue_dir):
    """(raw line, line) of each per-item line of the queue files, in their order, the twins left out."""
    for path in sorted(queue_dir.glob("queue-*.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = json.loads(raw) if raw.strip() else {}
            if line.get("state") == "consent_differs" and line.get("side") in SIDES and str(line["clip"]) not in TWIN_CLIPS:
                yield raw, line


def draw_differing(lines, seed, per_side, per_meeting_limit):
    """The consent sample of (raw, line) pairs: the pool, and what is drawn of it, in the pool's order."""
    pool = [(order, raw, line) for order, (raw, line) in enumerate(pair for pair in lines if pair[1].get("method") != STRETCH)]
    rng = random.Random(seed)
    per_meeting = Counter()
    drawn = []
    for side in SIDES:
        candidates = [entry for entry in pool if entry[2]["side"] == side]
        rng.shuffle(candidates)
        taken = 0
        for entry in candidates:
            if taken >= per_side:
                break
            clip = str(entry[2]["clip"])
            if per_meeting[clip] >= per_meeting_limit:
                continue
            per_meeting[clip] += 1
            drawn.append(entry)
            taken += 1
    return pool, sorted(drawn, key=lambda entry: entry[0]), per_meeting


def draw_stretch(lines, seed, rows, least):
    """The stretch sample of (raw, line) pairs: the raw lines drawn, in the order given, and the chances' rows."""
    strata = defaultdict(list)
    order = {}
    for raw, line in lines:
        key = line["vote_id"], str(line["asks"])
        order[key] = len(order), raw
        strata[meeting_class(str(line["clip"])), str(line["meeting_date"])[:4]].append(key)
    drawn, chances = [], []
    floors = sum(min(least, len(keys)) for keys in strata.values())
    if rows < floors:
        raise ValueError(f"--rows is at least {floors}: {least} of each of {len(strata)} strata, or all it has")
    shares = allocate({"/".join(stratum): len(keys) for stratum, keys in sorted(strata.items())}, rows, least)
    for (name, year), keys in sorted(strata.items()):
        taken = random.Random(f"{seed}/{name}/{year}").sample(sorted(keys), shares[f"{name}/{year}"])
        drawn += taken
        chances += [(*key, name, year, len(taken), len(keys)) for key in sorted(taken)]
    return [order[key][1] for key in sorted(drawn, key=lambda key: order[key][0])], chances


def weight_lines(table, chances):
    """`<row number>\t<chance>` of each row of the sheet's keyed table, and how many rows or drawn lines have no partner."""
    chance = {(row["vote_id"], row["asks"]): Fraction(int(row["drawn"]), int(row["pool"])) for row in chances}
    rows = {(row["id"], row["asks"]): int(row["n"]) for row in table}
    return ([f"{rows[key]}\t{float(chance[key]):.10f}" for key in sorted(rows.keys() & chance.keys(), key=rows.__getitem__)],
            len(rows.keys() ^ chance.keys()))


def _table(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("queue_dir", type=Path, nargs="?")
    p.add_argument("--seed")
    p.add_argument("--per-side", type=int, default=60)
    p.add_argument("--per-meeting", type=int, default=2)
    p.add_argument("--split", choices=tuple(CLASSES_OF), default="development",
                   help="the meetings' class by the arithmetic: development (the default) or held")
    p.add_argument("--stretch", action="store_true", help="draw the items by consent_stretch alone")
    p.add_argument("--class", dest="name", choices=("held_out", "reserve", "tuning"), help="with --stretch: one class")
    p.add_argument("--rows", type=int, default=60)
    p.add_argument("--least", type=int, default=3)
    p.add_argument("--chances", type=Path, help="with --stretch: where each drawn row's chance is written, or read by --weights")
    p.add_argument("--weights", type=Path, metavar="RUN", help="write the weights of the sheet that stands under RUN")
    args = p.parse_args(argv)
    if args.weights:
        if not args.chances:
            p.error("--weights needs --chances")
        sheets = args.weights / "sheets"
        lines, alone = weight_lines(_table(sheets / f"stretch-sample-{args.split}-rows.tsv"), _table(args.chances))
        (sheets / f"stretch-sample-{args.split}-weights.tsv").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
        print(f"weights={len(lines)} rows or drawn lines with no partner={alone}", file=sys.stderr)
        return 1 if alone else 0
    if args.queue_dir is None:
        p.error("the directory of the queue files is needed")
    classes = (args.name,) if args.name else CLASSES_OF[args.split]
    lines = [(raw, line) for raw, line in item_lines(args.queue_dir) if meeting_class(str(line["clip"])) in classes]
    if args.stretch:
        if not (args.seed and args.chances):
            p.error("--stretch needs --seed and --chances")
        spent = {row["clip"] for row in _table(CLASSES) if row["spent"] != "no" and row["class"] != "tuning"}
        lines = [(raw, line) for raw, line in lines if line.get("method") == STRETCH and str(line["clip"]) not in spent]
        drawn, chances = draw_stretch(lines, args.seed, args.rows, args.least)
        args.chances.write_text("".join("\t".join(map(str, row)) + "\n" for row in (CHANCE_COLUMNS, *chances)), encoding="utf-8")
        for raw in drawn:
            print(raw)
        held, taken = (Counter() for _ in range(2))
        for _vote, _asks, name, year, n, of in chances:
            taken[name, year], held[name, year] = n, of
        print(f"pool: {len(lines)} lines; drawn: {len(drawn)}", file=sys.stderr)
        for name in sorted({name for name, _year in taken}):
            print(f"{name}: " + " ".join(f"{year}={n} of {held[name, year]}" for (of, year), n in sorted(taken.items()) if of == name),
                  file=sys.stderr)
        return 0
    pool, drawn, per_meeting = draw_differing(lines, args.seed or SEED, args.per_side, args.per_meeting)
    counts = Counter((entry[2]["side"], str(entry[2]["meeting_date"])[:4]) for entry in drawn)
    for _order, raw, _line in drawn:
        print(raw)
    print("pool: %d lines (%s)" % (len(pool), ", ".join("%s %d" % (side, sum(1 for e in pool if e[2]["side"] == side)) for side in SIDES)), file=sys.stderr)
    for side in SIDES:
        by_year = {year: n for (s, year), n in sorted(counts.items()) if s == side}
        print("drawn %s: %d in %d meetings; by year %s" % (
            side, sum(by_year.values()), len({str(e[2]["clip"]) for e in drawn if e[2]["side"] == side}),
            " ".join("%s=%d" % kv for kv in by_year.items())), file=sys.stderr)
    print("meetings: %d, most rows of one meeting: %d" % (len(per_meeting), max(per_meeting.values(), default=0)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
