"""Rows of a blind sheet of proposed links, for a reading by eye (plan
`birmingham-vote-linking-fixes`, M6).

It reads the blind sheet and its table and nothing else: no keyed file, no proposals file, no
code of the matcher. It matches nothing.

    view.py --run DIR --sheet FILE --class CLASS 3 5 18        rows 3, 5 and 18, as the sheet prints them
    view.py --run DIR --sheet FILE --class CLASS --rows-of 944 the numbers of the rows of clip 944
"""
import sys

from common import Given, parser, sections, stop


def main(argv):
    p = parser(__doc__)
    p.add_argument("--rows-of", metavar="CLIP")
    p.add_argument("rows", nargs="*", type=int)
    args = p.parse_args(argv)
    given = Given(args)
    rows, _ = sections(given.sheet)
    if args.rows_of:
        clip = given.allowed(args.rows_of)
        print(" ".join(str(n) for n, (of, _) in sorted(rows.items()) if of == clip))
        return 0
    for n in args.rows:
        if n not in rows:
            stop("row %d is not in the sheet" % n)
        print("## " + rows[n][1].rstrip() + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
