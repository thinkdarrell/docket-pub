"""The rows of a sample put in batches by meeting, twice (plan `birmingham-vote-linking-fixes`, M6;
the protocol of the plan's M7, which M9 uses unchanged).

    batches.py --run DIR --sheet FILE --class CLASS [--size 35]

Set A takes the meetings by ascending clip id, set B by the md5 of the clip id, so that no two
readers share a batch's make-up. A meeting is never split: meetings are added to a batch while it
holds fewer than `--size` rows. It reads two columns of the blind table, `n` and `clip`, and prints
for each batch its rows as `put.py --rows` takes them; it names no clip and writes nothing.
"""
import hashlib
import sys

from common import Given, parser, shared


def batches(order, rows_of, size):
    out, batch = [], []
    for clip in order:
        if batch and len(batch) >= size:
            out.append(batch)
            batch = []
        batch = batch + [(clip, n) for n in rows_of[clip]]
    if batch:
        out.append(batch)
    return out


def main(argv):
    p = parser(__doc__)
    p.add_argument("--size", type=int, default=35)
    argv = shared(argv)
    args = p.parse_args(argv)
    given = Given(args, argv)
    rows_of = {}
    for row in given.rows:
        rows_of.setdefault(row["clip"], []).append(int(row["n"]))
    orders = (("A", sorted(rows_of, key=int)),
              ("B", sorted(rows_of, key=lambda clip: hashlib.md5(clip.encode()).hexdigest())))
    print("rows=%d meetings=%d size=%d" % (len(given.rows), len(rows_of), args.size))
    for name, order in orders:
        made = batches(order, rows_of, args.size)
        assert sorted(n for batch in made for _clip, n in batch) == sorted(int(row["n"]) for row in given.rows)
        for i, batch in enumerate(made, start=1):
            print("%s-%d rows=%d meetings=%d --rows %s" % (
                name, i, len(batch), len({clip for clip, _n in batch}), ",".join(str(n) for n in sorted(n for _clip, n in batch))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
