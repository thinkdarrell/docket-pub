"""Draw the consent sample: per-item `consent_differs` queue lines of development meetings, for the
blind sheet `RUN/sheets/consent-sample-development.md` (plan `birmingham-vote-rulings`, M5, first part),
and, with `--split held` and another seed, the sealed sample `RUN/sheets/consent-sample-held.md` of held
meetings (2027-01-02, for the score of the consent one-to-many path; its readings are never opened by a
rule designer).

    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_consent_sample.py RUN/rematch/m2b/queue > RUN/sheets/consent-sample-lines.jsonl

The pool is every line of every `queue-<year>.jsonl` under the directory given whose `state` is
`consent_differs`, whose clip is a meeting of the split's class by the arithmetic of `meeting_class` (decision
`0165`; `tuning` for development, `held_out` or `reserve` for held) and not one of the ten twin clips of `D263`. The draw is seeded with the string `consent-sample-1`
and takes, side by side, `proposal` first (the scarcer side) then `links`, lines in a shuffled order,
up to `--per-side` (60) of each side and `--per-meeting` (2) rows of one meeting over both sides; the
lines drawn are written in the order of the queue files (year, then file order), one JSON object a line,
unchanged, to standard output, and the counts by side and year to standard error. Nothing here reads a
database, a sheet or a reading. Run twice, it writes the same lines.
"""
import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class

SEED = "consent-sample-1"
TWIN_CLIPS = {"453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"}
SIDES = ("proposal", "links")   # the scarcer side first


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("queue_dir", type=Path)
    p.add_argument("--seed", default=SEED)
    p.add_argument("--per-side", type=int, default=60)
    p.add_argument("--per-meeting", type=int, default=2)
    p.add_argument("--split", choices=("development", "held"), default="development",
                   help="the meetings' class by the arithmetic: development (the default) or held")
    args = p.parse_args(argv)
    classes = ("tuning",) if args.split == "development" else ("held_out", "reserve")
    pool = []   # (order, line) for every line of the pool, in the order of the files
    for path in sorted(args.queue_dir.glob("queue-*.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            line = json.loads(raw)
            if line.get("state") != "consent_differs" or line.get("side") not in SIDES:
                continue
            clip = str(line["clip"])
            if clip in TWIN_CLIPS or meeting_class(clip) not in classes:
                continue
            pool.append((len(pool), raw, line))
    rng = random.Random(args.seed)
    per_meeting = Counter()
    drawn = []
    for side in SIDES:
        candidates = [entry for entry in pool if entry[2]["side"] == side]
        rng.shuffle(candidates)
        taken = 0
        for entry in candidates:
            if taken >= args.per_side:
                break
            clip = str(entry[2]["clip"])
            if per_meeting[clip] >= args.per_meeting:
                continue
            per_meeting[clip] += 1
            drawn.append(entry)
            taken += 1
    drawn.sort(key=lambda entry: entry[0])
    counts = Counter((entry[2]["side"], str(entry[2]["meeting_date"])[:4]) for entry in drawn)
    for order, raw, line in drawn:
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
