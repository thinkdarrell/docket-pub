"""Where words of the reader's choosing stand in the minutes of one tuning
meeting, and between which tallies (plan `birmingham-vote-linking-pilot-rematch`,
M6). For a reading by eye: the pattern is the reader's, the program chooses
nothing, and it reads the minutes cache only, of a meeting of class tuning only.

    mins.py 950 'Lyric Theatre'            each place, 200 characters around it
    mins.py 950 --tallies                  each tally's index, offset and the 300 characters before it
    mins.py 950 --at 41200 1500            1,500 characters of the minutes from offset 41200
"""
import re
import sys
from pathlib import Path

from docket.analysis.minutes_parser import parse_minutes
from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
TWINS = {"453", "454", "952", "953"}


def offsets(text):
    return [m.start() for m in re.finditer(r"Ayes\s*:", text)]


def main(argv):
    clip = argv[0]
    assert meeting_class(clip) == "tuning" and clip not in TWINS, "not a tuning meeting: %s" % clip
    text = (RUN / "minutes" / ("minutes-%s.txt" % clip)).read_text(encoding="utf-8")
    votes = parse_minutes(text).votes
    ayes = offsets(text)
    print("minutes-%s.txt: %d characters, %d tallies by the parser, %d `Ayes:` labels" % (clip, len(text), len(votes), len(ayes)))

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
    width = 200
    hits = list(re.finditer(argv[1], text, re.I))
    print("%d places" % len(hits))
    for m in hits[:12]:
        print("--- at %d (%s)\n%s" % (m.start(), where(m.start()), text[max(0, m.start() - width):m.end() + width]))


if __name__ == "__main__":
    main(sys.argv[1:])
