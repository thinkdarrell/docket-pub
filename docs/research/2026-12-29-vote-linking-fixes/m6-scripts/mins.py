"""Where words of the reader's choosing stand in the minutes, or in the agenda, of one meeting of
the sample, and between which tallies (plan `birmingham-vote-linking-fixes`, M6). For a reading by
eye: the pattern is the reader's, the program chooses nothing, and it opens only a meeting that
has a row in the blind table beside the sheet; any other is refused.

    mins.py --run DIR --sheet FILE --class CLASS 957 'Lyric Theatre'          each place in the minutes, 200 characters around it
    mins.py --run DIR --sheet FILE --class CLASS 957 --tallies                each tally's index, offset and the 300 characters before it
    mins.py --run DIR --sheet FILE --class CLASS 957 --at 41200 1500          1,500 characters of the minutes from offset 41200
    mins.py --run DIR --sheet FILE --class CLASS 957 --key-lines 41200 60000  between two offsets, the lines with a heading, a motion,
                                                                              a tally, an amount or a case number, each with its offset
    mins.py --run DIR --sheet FILE --class CLASS 957 --agenda 'Lyric Theatre' each place in the agenda's text (agendas/957.txt)
    mins.py --run DIR --sheet FILE --class CLASS 957 --agenda-at 0 3000       3,000 characters of the agenda's text from offset 0
"""
import re
import sys

from common import Given, parser

KEEP = re.compile(r"The following|THE FOLLOWING|RESOLUTION NO|ORDINANCE NO|made a |moved|motion|Ayes:|Nays:|declared|"
                  r"Case No|\$[\d,]+\.\d\d|unanimous consent|ITEM|Item No|NOTE:", re.I)


def main(argv):
    p = parser(__doc__)
    p.add_argument("clip")
    p.add_argument("pattern", nargs="?")
    p.add_argument("--tallies", action="store_true")
    p.add_argument("--at", nargs=2, type=int, metavar=("OFFSET", "CHARACTERS"))
    p.add_argument("--key-lines", nargs=2, type=int, metavar=("FROM", "TO"))
    p.add_argument("--agenda", metavar="PATTERN")
    p.add_argument("--agenda-at", nargs=2, type=int, metavar=("OFFSET", "CHARACTERS"))
    args = p.parse_args(argv)
    given = Given(args)
    clip = args.clip
    if args.agenda is not None or args.agenda_at:
        text = given.agenda(clip)
        print("agendas/%s.txt: %d characters" % (clip, len(text)))
        if args.agenda_at:
            at, n = args.agenda_at
            print("--- %d\n%s" % (at, text[at:at + n]))
            return 0
        hits = list(re.finditer(args.agenda, text, re.I))
        print("%d places" % len(hits))
        for m in hits[:12]:
            print("--- at %d\n%s" % (m.start(), text[max(0, m.start() - 300):m.end() + 300]))
        return 0
    text = given.minutes(clip)
    ayes = [m.start() for m in re.finditer(r"Ayes\s*:", text)]
    print("minutes-%s.txt: %d characters, %d `Ayes:` labels" % (clip, len(text), len(ayes)))

    def where(at):
        before = sum(1 for o in ayes if o <= at)
        return "after tally %d, before tally %d" % (before - 1, before) if before else "before tally 0"

    if args.tallies:
        for i, o in enumerate(ayes):
            print("--- tally %d at %d\n%s" % (i, o, text[max(0, o - 300):o + 120]))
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
    hits = list(re.finditer(args.pattern, text, re.I))
    print("%d places" % len(hits))
    for m in hits[:12]:
        print("--- at %d (%s)\n%s" % (m.start(), where(m.start()), text[max(0, m.start() - 200):m.end() + 200]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
