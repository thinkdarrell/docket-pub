"""Where words of the reader's choosing stand in the minutes, or in the agenda, of
one meeting of the final sample, and between which tallies (plan
`birmingham-vote-linking-pilot-rematch`, M8). For a reading by eye: the pattern is
the reader's, the program chooses nothing, and it opens only a meeting that has a
row in the blind table of the final sample.

    mins.py 957 'Lyric Theatre'            each place in the minutes, 200 characters around it
    mins.py 957 --tallies                  each tally's index, offset and the 300 characters before it
    mins.py 957 --at 41200 1500            1,500 characters of the minutes from offset 41200
    mins.py 957 --agenda 'Lyric Theatre'   each place in the agenda's text (agendas/957.txt)
    mins.py 957 --agenda-at 0 3000         3,000 characters of the agenda's text from offset 0
"""
import re
import sys

from common import agenda, minutes


def main(argv):
    clip = argv[0]
    if argv[1] in ("--agenda", "--agenda-at"):
        text = agenda(clip)
        print("agendas/%s.txt: %d characters" % (clip, len(text)))
        if argv[1] == "--agenda-at":
            at, n = int(argv[2]), int(argv[3])
            print("--- %d\n%s" % (at, text[at:at + n]))
            return
        hits = list(re.finditer(argv[2], text, re.I))
        print("%d places" % len(hits))
        for m in hits[:12]:
            print("--- at %d\n%s" % (m.start(), text[max(0, m.start() - 300):m.end() + 300]))
        return
    text = minutes(clip)
    ayes = [m.start() for m in re.finditer(r"Ayes\s*:", text)]
    print("minutes-%s.txt: %d characters, %d `Ayes:` labels" % (clip, len(text), len(ayes)))

    def where(at):
        before = sum(1 for o in ayes if o <= at)
        return "after tally %d, before tally %d" % (before - 1, before) if before else "before tally 0"

    if argv[1] == "--tallies":
        for i, o in enumerate(ayes):
            print("--- tally %d at %d\n%s" % (i, o, text[max(0, o - 300):o + 120]))
        return
    if argv[1] == "--at":
        at, n = int(argv[2]), int(argv[3])
        print("--- %d (%s)\n%s" % (at, where(at), text[at:at + n]))
        return
    hits = list(re.finditer(argv[1], text, re.I))
    print("%d places" % len(hits))
    for m in hits[:12]:
        print("--- at %d (%s)\n%s" % (m.start(), where(m.start()), text[max(0, m.start() - 200):m.end() + 200]))


if __name__ == "__main__":
    main(sys.argv[1:])
