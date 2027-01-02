"""Write one reading of one row into the reader's own file (plan `birmingham-vote-rulings`, M2).

    put.py G --reader A --batch b1 --rows ROWS --list
                                   the rows of the batch, and which are read
    put.py G --reader A --batch b1 --rows ROWS <n> <answer> <role> '<minutes quotation>' '<agenda quotation>' ['<note>']
                                   the reading of row n (again: it replaces the first)

G is `--run RUN --year 2023 --split development --log FILE` (common.py). ROWS are the numbers of
the reader's batch, as `3,5,9-12`. The reader is A, B or C and the batch name is the one the
session that started the reader gave; the file is RUN/readings/<year>/<split>/<reader>-<batch>.tsv,
with the columns `n key id clip meeting_date index answer role minutes_quote agenda_quote note`, and
put.py writes it and no other file (`id` stays empty: put.py knows no vote id).

Refused, with nothing written and the reason said: a row that is not of ROWS; a number of ROWS that
is not in the sheet, or on which the sheet and the table beside it disagree; a file that already
holds a row not of ROWS (another reader's file); an answer the row's question does not allow (for
`Asks: which item`: `none`, or a printed number the sheet lists for the meeting, or, where the
sheet lists no items for it, a whole number; for `Asks: item N`: `yes` or `no`); a role outside
the nine values of `votes.vote_role`; a quotation that is empty or over 200 characters, white space
made single; a minutes quotation that does not stand in the clip's minutes text, white space made
single; an agenda quotation that does not stand in the clip's agenda text, when the answer is an
item, `yes` or `no`, or when the answer is `none` and the quotation is not the word `none`. The
agenda quotation may instead stand in the stored items (RUN/cache/agendas-from-items/<clip>.txt,
the meeting's items as the copy has them: an addendum item whose words are not in the agenda PDF,
or a clip with no cached agenda), and then the note holds `item not in agenda text` (conventions,
item 9); without it the reading is refused and the message says so.

Of the table beside the sheet it reads the columns n, key, clip and index and nothing else
(`common.Given.table_keys`); it prints no cell of the table and writes none but the key, clip and
index of the row read, which the sheet prints too.
"""
import re
import sys

from common import READERS, READING_COLUMNS, ROLES, Given, flat, parser, row_numbers, shared, stop

LONGEST = 200
STORED_NOTE = "item not in agenda text"   # in the note of a reading whose agenda quotation is from the stored items


def main(argv):
    p = parser(__doc__)
    p.add_argument("--reader", required=True, choices=READERS)
    p.add_argument("--batch", required=True)
    p.add_argument("--rows", required=True)
    p.add_argument("--list", action="store_true")
    p.add_argument("reading", nargs="*")
    argv = shared(argv)
    args = p.parse_args(argv)
    given = Given(args, argv)
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z_.-]*", args.batch):
        stop("--batch %r: letters, digits, _ . and -" % args.batch)
    out = given.run / "readings" / str(given.year) / given.split / ("%s-%s.tsv" % (args.reader, args.batch))
    batch = row_numbers(args.rows)
    for n in batch:
        if n not in given.rows:
            stop("row %d of --rows is not in the sheet" % n)
    keys = given.table_keys()
    for n in batch:
        row = given.rows[n]
        if keys.get(n) != (row.key, row.clip, row.index):
            stop("the sheet and the table beside it disagree on row %d" % n)
    read = {}
    if out.exists():
        lines = out.read_text(encoding="utf-8").split("\n")
        if tuple(lines[0].split("\t")) != READING_COLUMNS:
            stop("%s is not a reading file" % out)
        for line in lines[1:]:
            if line:
                cells = line.split("\t")
                if len(cells) != len(READING_COLUMNS) or not cells[0].isdigit() or int(cells[0]) not in batch:
                    stop("%s holds a row that is not of this batch" % out)
                read[int(cells[0])] = cells
    if args.list:
        for n in batch:
            row = given.rows[n]
            print("%d\tclip %s\tindex %d\t%s\t%s" % (n, row.clip, row.index,
                  "asks about item %s" % row.asks if row.asks else "which item",
                  "read: %s %s" % (read[n][6], read[n][7]) if n in read else "NOT READ"))
        print("rows=%d read=%d" % (len(batch), len(read)))
        return 0
    if len(args.reading) not in (5, 6):
        p.error("<n> <answer> <role> '<minutes quotation>' '<agenda quotation>' ['<note>'], or --list")
    if not args.reading[0].isdigit() or int(args.reading[0]) not in batch:
        stop("row %s is not of this batch" % args.reading[0])
    n, answer, role = int(args.reading[0]), args.reading[1].strip(), args.reading[2].strip()
    minutes_quote, agenda_quote = flat(args.reading[3]), flat(args.reading[4])
    note = flat(args.reading[5]) if len(args.reading) == 6 else ""
    row = given.rows[n]
    if row.asks:
        if answer not in ("yes", "no"):
            stop("row %d asks about item %s: yes or no, not %r" % (n, row.asks, answer))
    elif answer in ("yes", "no"):
        stop("row %d asks which item: a printed number or none, not %r" % (n, answer))
    elif answer != "none":
        listed = given.listed_numbers(row.clip)
        if listed is None:
            if not re.fullmatch(r"\d+", answer):
                stop("row %d: the sheet lists no items for clip %s, so the answer is the whole number the agenda's "
                     "text prints after ITEM, or none, not %r" % (n, row.clip, answer))
        elif answer not in listed:
            stop("row %d: %r is not a printed number the sheet lists for clip %s; a matter the sheet's items do "
                 "not hold is none, with `off agenda` in the note" % (n, answer, row.clip))
    if role not in ROLES:
        stop("the role is one of %s, not %r" % (" ".join(ROLES), role))
    if not minutes_quote or len(minutes_quote) > LONGEST:
        stop("the minutes quotation is empty or over %d characters (%d)" % (LONGEST, len(minutes_quote)))
    if not agenda_quote or len(agenda_quote) > LONGEST:
        stop("the agenda quotation is empty or over %d characters (%d)" % (LONGEST, len(agenda_quote)))
    if minutes_quote not in flat(given.minutes(row.clip)):
        stop("the minutes quotation does not stand in minutes-%s.txt as typed" % row.clip)
    if answer != "none" or agenda_quote != "none":
        (_label, agenda), (_stored_label, stored) = given.agenda_sources(row.clip)
        in_agenda = agenda is not None and agenda_quote in flat(agenda)
        in_stored = stored is not None and agenda_quote in flat(stored)
        if not in_agenda and not in_stored:
            if agenda is None:
                stop("the agenda quotation does not stand in agendas-from-items/%s.txt as typed (agendas/%s.txt is not "
                     "cached)" % (row.clip, row.clip))
            stop("the agenda quotation does not stand in agendas/%s.txt as typed%s"
                 % (row.clip, "" if stored is None else ", nor in agendas-from-items/%s.txt" % row.clip))
        if not in_agenda and STORED_NOTE not in note:
            stop("the agenda quotation stands in agendas-from-items/%s.txt (the stored items) and not in the agenda's "
                 "text (agendas/%s.txt%s): the note says `%s` (conventions, item 9)"
                 % (row.clip, row.clip, ", not cached" if agenda is None else "", STORED_NOTE))
    read[n] = [str(n), row.key, "", row.clip, row.meeting_date, str(row.index), answer, role,
               minutes_quote, agenda_quote, note]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("\t".join(READING_COLUMNS) + "\n")
        for k in batch:
            if k in read:
                f.write("\t".join(read[k]) + "\n")
    print("written: row %d (%d of %d read)" % (n, len(read), len(batch)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
