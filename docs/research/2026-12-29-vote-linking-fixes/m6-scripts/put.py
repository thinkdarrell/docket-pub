"""Write one reading of one row into the reader's own file (plan `birmingham-vote-linking-fixes`, M6).

    put.py --run DIR --sheet FILE --class CLASS --rows ROWS --out FILE --list
                                   the rows of the batch, and which are read
    put.py --run DIR --sheet FILE --class CLASS --rows ROWS --out FILE <n> <item> <quote> [<note>]
                                   the reading of row n (again: it replaces the first)

ROWS are the numbers of the reader's batch, as `3,5,9-12`. A reader writes `--out FILE` and no other
file: a table of the nine columns of the blind table, holding the rows read so far, which
`scripts/vote_pilot.py merge-readings` takes. Refused, with nothing written: a row that is not of
ROWS; a number of ROWS that is not in the sample; an output file that is the sheet, its table or
the keyed file, or that already holds a row that is not of ROWS (another reader's file); an item
that is not a printed number or `none` (on a row that asks about one item, `yes` or `no`); a
quotation that is empty, over 200 characters, or does not stand in the minutes of the row's
meeting, white space made single; a tab in the quotation or the note. It reads the blind table and
the minutes only.
"""
import re
import sys

from common import COLUMNS, Given, flat, parser, row_numbers, shared, stop

LONGEST = 200


def main(argv):
    p = parser(__doc__)
    p.add_argument("--rows", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--list", action="store_true")
    p.add_argument("reading", nargs="*")
    argv = shared(argv)
    args = p.parse_args(argv)
    given = Given(args, argv)
    from pathlib import Path

    out = Path(args.out)
    keyed = given.sheet.with_name(given.sheet.name[:-len("-blind.md")] + ".tsv")
    if out.resolve() in (given.sheet.resolve(), given.table.resolve(), keyed.resolve()):
        stop("the output file is a file of the sample")
    batch = row_numbers(args.rows)
    by_n = {int(row["n"]): row for row in given.rows}
    for n in batch:
        if n not in by_n:
            stop("row %d of --rows is not in the sample" % n)
    read = {}
    if out.exists():
        lines = out.read_text(encoding="utf-8").split("\n")
        if tuple(lines[0].split("\t")) != COLUMNS:
            stop("%s is not a reading file" % out)
        for line in lines[1:]:
            if line:
                cells = line.split("\t")
                if len(cells) != len(COLUMNS) or not cells[0].isdigit() or int(cells[0]) not in batch:
                    stop("%s holds a row that is not of this batch" % out)
                read[int(cells[0])] = cells
    if args.list:
        for n in batch:
            row = by_n[n]
            print("%d\tclip %s\tindex %s\t%s\t%s" % (n, row["clip"], row["index"],
                  "asks about item %s" % row["asks"] if row["asks"] else "which item",
                  "read: " + read[n][6] if n in read else "NOT READ"))
        print("rows=%d read=%d" % (len(batch), len(read)))
        return 0
    if len(args.reading) not in (3, 4):
        p.error("<n> <item> <quote> [<note>], or --list")
    if not args.reading[0].isdigit() or int(args.reading[0]) not in batch:
        stop("row %s is not of this batch" % args.reading[0])
    n, item, quote = int(args.reading[0]), args.reading[1].strip(), flat(args.reading[2])
    note = flat(args.reading[3]) if len(args.reading) == 4 else ""
    row = by_n[n]
    if "\t" in args.reading[2] or (len(args.reading) == 4 and "\t" in args.reading[3]):
        stop("a tab in the quotation or the note")
    if row["asks"]:
        if item not in ("yes", "no"):
            stop("row %d asks about one item: yes or no" % n)
    elif item in ("yes", "no") or not (item == "none" or re.fullmatch(r"[0-9A-Za-z.\-]+", item)):
        stop("row %d asks which item: a printed number or none, not %r" % (n, item))
    if not quote or len(quote) > LONGEST:
        stop("the quotation is empty or over %d characters (%d)" % (LONGEST, len(quote)))
    if quote not in flat(given.minutes(row["clip"])):
        stop("the quotation does not stand in minutes-%s.txt as typed" % row["clip"])
    read[n] = [row["n"], row["vote_id"], row["clip"], row["meeting_date"], row["index"], row["asks"], item, quote, note]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for k in batch:
            if k in read:
                f.write("\t".join(read[k]) + "\n")
    print("written: row %d (%d of %d read)" % (n, len(read), len(batch)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
