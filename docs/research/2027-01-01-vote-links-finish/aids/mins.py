"""Where words of the reader's choosing stand in the minutes, or in the agenda, of one meeting of
the sheet, and between which tallies (plan `birmingham-vote-rulings`, M2). For a reading by eye:
the pattern is the reader's, the program chooses nothing, and it opens only a meeting that has a
row in the sheet of the year and split given; any other is refused.

    mins.py G 957 'Lyric Theatre'          each place in the minutes, 200 characters around it, and between which tallies
    mins.py G 957 --tallies                each tally's index, offset and the 300 characters before it
    mins.py G 957 --at 41200 1500          1,500 characters of the minutes from offset 41200
    mins.py G 957 --key-lines 41200 60000  between two offsets, the lines with a heading, a motion, a tally,
                                           an amount or a case number, each with its offset
    mins.py G 957 --agenda 'Lyric Theatre' each place in the agenda's text (RUN/cache/agendas/957.txt) and, after
                                           it, in the stored items (RUN/cache/agendas-from-items/957.txt),
                                           each under its own label
    mins.py G 957 --agenda-at 0 3000       3,000 characters of the agenda's text from offset 0, then the same
                                           of the stored items

G is `--run RUN --year 2023 --split development --log FILE` (common.py). The stored items are the
meeting's items as the copy has them, one block per printed number (`ITEM <N>`, the title, the
description), for an item whose words are not in the agenda's text: an addendum the video player
listed, or a clip with no cached agenda (`agendas/957.txt: not cached` is printed and the stored items
searched alone); a quotation taken from them carries `item not in agenda text` in the note
(conventions, item 9). A tally's number is the
index the sheet gives a row (`Its tally is index N`): its place among the tallies the minutes
parser reads, `docket.analysis.minutes_parser.parse_minutes`, counted from 0, which the sheet
counts by. An `Ayes:` label the parser reads no tally at (one with no `Nays:` line after it) has
no number: `--tallies` shows it where it stands, marked `no tally of the index`. (The fixes plan's
rehearsal: an aid that numbered every `Ayes:` label ran one ahead of the sheet in a meeting that
prints such a label.) A space in a pattern stands for any white space, a line end included, so
that a name the minutes break over two lines is found.
"""
import re
import sys

from common import Given, parser, shared

from docket.analysis.minutes_parser import parse_minutes

KEEP = re.compile(r"The following|THE FOLLOWING|RESOLUTION NO|ORDINANCE NO|made a |moved|motion|Ayes:|Nays:|declared|"
                  r"Case No|\$[\d,]+\.\d\d|unanimous consent|ITEM|Item No|NOTE:", re.I)


def pattern_of(words):
    """The reader's pattern, a space standing for any white space."""
    return re.compile(re.sub(r" +", r"\\s+", words), re.I)


def main(argv):
    p = parser(__doc__)
    p.add_argument("clip")
    p.add_argument("pattern", nargs="?")
    p.add_argument("--tallies", action="store_true")
    p.add_argument("--at", nargs=2, type=int, metavar=("OFFSET", "CHARACTERS"))
    p.add_argument("--key-lines", nargs=2, type=int, metavar=("FROM", "TO"))
    p.add_argument("--agenda", metavar="PATTERN")
    p.add_argument("--agenda-at", nargs=2, type=int, metavar=("OFFSET", "CHARACTERS"))
    argv = shared(argv)
    args = p.parse_intermixed_args(argv)
    given = Given(args, argv)
    clip = given.allowed(args.clip)
    if args.agenda is not None or args.agenda_at:
        # The agenda's text first, then the stored items, each under its own label (conventions, item 9).
        for label, text in given.agenda_sources(clip):
            if text is None:
                print("%s: %s" % (label, "not cached" if label.startswith("agendas/") else "none"))
                continue
            print("%s: %d characters" % (label, len(text)))
            if args.agenda_at:
                at, n = args.agenda_at
                print("--- %d\n%s" % (at, text[at:at + n]))
                continue
            hits = list(pattern_of(args.agenda).finditer(text))
            print("%d places" % len(hits))
            for m in hits[:12]:
                print("--- at %d\n%s" % (m.start(), text[max(0, m.start() - 300):m.end() + 300]))
        return 0
    text = given.minutes(clip)
    ayes = [m.start() for m in re.finditer(r"Ayes\s*:", text)]
    tallies = [vote.tally_start for vote in parse_minutes(text).votes]
    unread = [o for o in ayes if o not in tallies]
    print("minutes-%s.txt: %d characters, %d tallies of the index, %d `Ayes:` labels that are no tally of the index"
          % (clip, len(text), len(tallies), len(unread)))

    def where(at):
        before = sum(1 for o in tallies if o <= at)
        if not before:
            return "before tally 0"
        if before == len(tallies):
            return "after tally %d, the last" % (before - 1)
        return "after tally %d, before tally %d" % (before - 1, before)

    if args.tallies:
        index = {o: i for i, o in enumerate(tallies)}
        for o in sorted({*tallies, *unread}):
            head = "--- tally %d at %d" % (index[o], o) if o in index else \
                "--- no tally of the index: an `Ayes:` label at %d the minutes parser reads no tally at" % o
            print("%s\n%s" % (head, text[max(0, o - 300):o + 120]))
        return 0
    if args.at:
        at, n = args.at
        print("--- %d (%s)\n%s" % (at, where(at), text[at:at + n]))
        return 0
    if args.key_lines:
        start, end = args.key_lines
        offset = start
        for line in text[start:end].split("\n"):
            if KEEP.search(line):
                print("%7d  %s" % (offset, line[:160]))
            offset += len(line) + 1
        return 0
    if args.pattern is None:
        p.error("a pattern, or one of --tallies, --at, --key-lines, --agenda, --agenda-at")
    hits = list(pattern_of(args.pattern).finditer(text))
    print("%d places" % len(hits))
    for m in hits[:12]:
        print("--- at %d (%s)\n%s" % (m.start(), where(m.start()), text[max(0, m.start() - 200):m.end() + 200]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
