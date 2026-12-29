"""The items of one meeting as a blind sheet of proposed links lists them, for a reading by eye
(plan `birmingham-vote-linking-fixes`, M6).

It reads the blind sheet and its table and nothing else. The words to look for are the reader's
own, given on the command line; the program chooses nothing.

    items.py --run DIR --sheet FILE --class CLASS 944                 every item of clip 944, 170 characters each
    items.py --run DIR --sheet FILE --class CLASS 944 --full          every item, as the sheet prints it (300 characters of text)
    items.py --run DIR --sheet FILE --class CLASS 944 lyric theatre   the items that hold every word given, whole

`--full` may stand before or after the clip. A word given is looked for at the start of a word of
the item's line, capitals or not (`wing` finds `Wing` and `wings`, not `following`). What is
searched is the line the sheet lists, which holds the first 300 characters of an item's text and
no more: for words further on in an item, search the agenda's text with `mins.py --agenda`. (M8 of
the plan: both were stumbled on at the rehearsal.)
"""
import re
import sys

from common import Given, parser, sections, shared


def main(argv):
    p = parser(__doc__)
    p.add_argument("--full", action="store_true")
    p.add_argument("clip")
    p.add_argument("words", nargs="*")
    argv = shared(argv)
    args = p.parse_intermixed_args(argv)
    given = Given(args, argv)
    clip = given.allowed(args.clip)
    _, items = sections(given.sheet)
    if clip not in items:
        print("Items of clip %s: none listed in the sheet" % clip)
        return 0
    words = [re.compile(r"(?<![0-9A-Za-z])" + re.escape(w), re.I) for w in args.words]
    lines = [line for line in items[clip].split("\n") if line.startswith("- ")]
    print("Items of clip %s: %d" % (clip, len(lines)))
    found = 0
    for line in lines:
        if words:
            if all(w.search(line) for w in words):
                print(line)
                found += 1
        else:
            print(line if args.full else line[:170])
    if words:
        print("%d of %d items hold every word, in the first 300 characters of their text as the sheet lists it; "
              "for words further on in an item: mins.py --agenda" % (found, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
