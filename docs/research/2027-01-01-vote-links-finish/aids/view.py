"""Rows of a blind sheet, for a reading by eye (plan `birmingham-vote-rulings`, M2).

    view.py --run RUN --year 2023 --split development --log FILE 3 5 18   rows 3, 5 and 18 as the sheet prints
                                                                          them, each under its meeting's heading
    view.py --run RUN --year 2023 --split development --log FILE --rows-of 957
                                                                          the numbers of the rows of clip 957

It reads the sheet and nothing else: not the table beside it, not the minutes, no queue file, no
code of the matcher. It matches nothing. One call prints at most `--most` characters (24,000
unless given), whole rows only and always the first asked for: the rows that would not fit are
named on a last line, `NOT SHOWN ...`, to be asked for in another call. (The fixes plan's
rehearsal: a call of twelve rows printed more than a reader's session shows, and the rest went
unread into a file.) The sheet's format is `common.py`'s docstring.
"""
import sys

from common import Given, parser, shared, stop

MOST = 24000


def main(argv):
    p = parser(__doc__)
    p.add_argument("--rows-of", metavar="CLIP")
    p.add_argument("--most", type=int, default=MOST, metavar="CHARACTERS")
    p.add_argument("rows", nargs="*", type=int)
    argv = shared(argv)
    args = p.parse_intermixed_args(argv)
    given = Given(args, argv)
    if args.rows_of:
        clip = given.allowed(args.rows_of)
        print(" ".join(str(n) for n in sorted(given.rows) if given.rows[n].clip == clip))
        return 0
    if not args.rows:
        p.error("row numbers, or --rows-of CLIP")
    for n in args.rows:
        if n not in given.rows:
            stop("row %d is not in the sheet" % n)
    printed, left = 0, []
    for n in args.rows:
        row = given.rows[n]
        block = "## Clip %s (%s)\n%s" % (row.clip, row.meeting_date, row.text)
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
