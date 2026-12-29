"""Rows of a blind sheet of proposed links, for a reading by eye (plan
`birmingham-vote-linking-fixes`, M6).

It reads the blind sheet and its table and nothing else: no keyed file, no proposals file, no
code of the matcher. It matches nothing.

    view.py --run DIR --sheet FILE --class CLASS 3 5 18        rows 3, 5 and 18, as the sheet prints them
    view.py --run DIR --sheet FILE --class CLASS --rows-of 944 the numbers of the rows of clip 944

One call prints at most `--most` characters (24,000 unless given), whole rows only and always the
first: the rows that would not fit are named on a last line, `NOT SHOWN ...`, to be asked for in
another call. (M8 of the plan: at the rehearsal a call of twelve rows printed more than a reader's
session shows, and the rest went unread into a file.)
"""
import sys

from common import Given, parser, sections, shared, stop

MOST = 24000


def main(argv):
    p = parser(__doc__)
    p.add_argument("--rows-of", metavar="CLIP")
    p.add_argument("--most", type=int, default=MOST, metavar="CHARACTERS")
    p.add_argument("rows", nargs="*", type=int)
    argv = shared(argv)
    args = p.parse_intermixed_args(argv)
    given = Given(args, argv)
    rows, _ = sections(given.sheet)
    if args.rows_of:
        clip = given.allowed(args.rows_of)
        print(" ".join(str(n) for n, (of, _) in sorted(rows.items()) if of == clip))
        return 0
    for n in args.rows:
        if n not in rows:
            stop("row %d is not in the sheet" % n)
    printed, left = 0, []
    for n in args.rows:
        block = "## " + rows[n][1].rstrip() + "\n"
        if left or (printed and printed + len(block) > args.most):
            left.append(n)
            continue
        print(block)
        printed += len(block) + 1
    if left:
        print("NOT SHOWN, over %d characters in one call; ask for them in another call: %s"
              % (args.most, " ".join(str(n) for n in left)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
