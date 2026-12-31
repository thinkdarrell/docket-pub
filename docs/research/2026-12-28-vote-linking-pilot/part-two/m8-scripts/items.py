"""The items of one meeting as a blind sheet of proposed links lists them, for a
reading by eye (plan `birmingham-vote-linking-pilot-rematch`, M8; M6's aid, unchanged in what it does).

It reads the blind sheet and nothing else. The words to look for are the
reader's own, given on the command line; the program chooses nothing.

    items.py <blind.md> 944                 every item of clip 944, 170 characters each
    items.py <blind.md> 944 --full          every item, as the sheet prints it (300 characters of text)
    items.py <blind.md> 944 lyric theatre   the items that hold every word given, whole
"""
import sys

from view import sections


def main(argv):
    _, items = sections(argv[0])
    clip, words = argv[1], [w.lower() for w in argv[2:] if w != "--full"]
    full = "--full" in argv
    lines = [line for line in items[clip].split("\n") if line.startswith("- ")]
    print("Items of clip %s: %d" % (clip, len(lines)))
    for line in lines:
        low = line.lower()
        if words:
            if all(w in low for w in words):
                print(line)
        else:
            print(line if full else line[:170])


if __name__ == "__main__":
    main(sys.argv[1:])
