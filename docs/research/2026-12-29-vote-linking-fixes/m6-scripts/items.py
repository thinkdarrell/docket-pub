"""The items of one meeting as a blind sheet of proposed links lists them, for a reading by eye
(plan `birmingham-vote-linking-fixes`, M6).

It reads the blind sheet and its table and nothing else. The words to look for are the reader's
own, given on the command line; the program chooses nothing.

    items.py --run DIR --sheet FILE --class CLASS 944                 every item of clip 944, 170 characters each
    items.py --run DIR --sheet FILE --class CLASS 944 --full          every item, as the sheet prints it (300 characters of text)
    items.py --run DIR --sheet FILE --class CLASS 944 lyric theatre   the items that hold every word given, whole
"""
import sys

from common import Given, parser, sections


def main(argv):
    p = parser(__doc__)
    p.add_argument("--full", action="store_true")
    p.add_argument("clip")
    p.add_argument("words", nargs="*")
    args = p.parse_args(argv)
    given = Given(args)
    clip = given.allowed(args.clip)
    _, items = sections(given.sheet)
    if clip not in items:
        print("Items of clip %s: none listed in the sheet" % clip)
        return 0
    words = [w.lower() for w in args.words]
    lines = [line for line in items[clip].split("\n") if line.startswith("- ")]
    print("Items of clip %s: %d" % (clip, len(lines)))
    for line in lines:
        if words:
            if all(w in line.lower() for w in words):
                print(line)
        else:
            print(line if args.full else line[:170])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
