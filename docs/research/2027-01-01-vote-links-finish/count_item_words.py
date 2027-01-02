"""Count in how many of Birmingham's agenda items each word and each dollar amount stands, and write the ones many items
share as `src/docket/analysis/item_words.py` (plan `birmingham-vote-rulings`, the second rules milestone).

    PGOPTIONS='-c default_transaction_read_only=on' DATABASE_URL=$(cat RUN/copy/database-url) \\
        venv/bin/python docs/research/2027-01-01-vote-links-finish/count_item_words.py > src/docket/analysis/item_words.py

What is counted: the items of the city's development meetings alone (`meeting-classes.tsv`, split `development`; nothing of a
held meeting is read), headings apart and the rows of one printed number as one item, each by its matter
(`docket.analysis.vote_item_match`: its text less its marker, the agenda's notes on it and the section after it). A word is
counted once an item, without a plural's `s` (`_base`); a word with a digit is not listed. `COMMON_WORDS` are those that
stand in `--words` items or more (150), `COMMON_AMOUNTS` the dollar amounts with cents that stand in `--amounts` or more (20).
A word that stands in so many items tells no item from another: it is the city's own way of writing a family of documents. The
module is written to standard output and the counts to standard error; the same database gives the same file.
"""

import argparse
import csv
import os
import sys
import textwrap
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
CLASSES = Path(__file__).with_name("meeting-classes.tsv")
SCRIPT = "docs/research/2027-01-01-vote-links-finish/count_item_words.py"


def count(meetings):
    """The items counted, and of each word and of each amount the count of items that hold it. `meetings`: lists of item rows."""
    from docket.analysis.vote_item_match import _amounts, _base, _items, _words

    items, words, amounts = 0, Counter(), Counter()
    for rows in meetings:
        for item in _items(rows):
            items += 1
            words.update({_base(word) for word in _words(item.matter)})
            amounts.update(_amounts(item.matter))
    return items, words, amounts


def module_text(items, words, amounts, words_floor, amounts_floor):
    """The module `item_words.py`, whole."""
    def block(name, values):
        body = textwrap.wrap(" ".join(sorted(values)), 110)
        return f'{name} = frozenset("""\n' + "\n".join(body) + '\n""".split())\n'

    common = [word for word, n in words.items() if n >= words_floor and not any(c.isdigit() for c in word)]
    return (f'"""The words and the dollar amounts that many of Birmingham\'s agenda items share. Written by\n{SCRIPT};\nnot edited '
            f'by hand.\n\nOf {items:,} items of development meetings, `COMMON_WORDS` stand in {words_floor} or more each, small letters, without a '
            f"plural's `s`;\n`COMMON_AMOUNTS` in {amounts_floor} or more. `docket.analysis.vote_item_match` reads an item's own names and its own "
            'amounts as\nthose that are not here.\n"""\n\n'
            + block("COMMON_WORDS", common) + "\n" + block("COMMON_AMOUNTS", [a for a, n in amounts.items() if n >= amounts_floor]))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--words", type=int, default=150)
    parser.add_argument("--amounts", type=int, default=20)
    parser.add_argument("--city", default="birmingham")
    args = parser.parse_args(argv)
    import psycopg2
    import psycopg2.extras

    from docket.services.vote_passage_rematch import items_of

    with open(CLASSES, newline="", encoding="utf-8") as handle:
        clips = [row["clip"] for row in csv.DictReader(handle, delimiter="\t") if row["split"] == "development"]
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SELECT m.id FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id "
                        "WHERE mu.slug = %s AND m.external_id = ANY(%s) ORDER BY m.id", (args.city, clips))
            meetings = items_of(cur, [row["id"] for row in cur.fetchall()])
    finally:
        conn.close()
    items, words, amounts = count(meetings.values())
    sys.stdout.write(module_text(items, words, amounts, args.words, args.amounts))
    print(f"meetings={len(meetings)} items={items} words={len(words)} amounts={len(amounts)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
