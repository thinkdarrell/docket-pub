"""The vote-linking pilot's files, read from its local copy. Writes to no database.

The pilot (plan `birmingham-vote-linking-pilot`) works on a copy of three years of
Birmingham's rows on the operator's machine (`scripts/pilot_snapshot.py`). This script
reads the database `DATABASE_URL` names through `docket.services.vote_pilot`, whose every
transaction is declared read-only, and writes files. Take the address from the copy's own
command first, so that nothing falls back to another database:

    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1

    python scripts/vote_pilot.py items --city SLUG --since DATE --until DATE --cache DIR --out-dir DIR

Writes the agenda items of the city's archived meetings of the window that are not headings
(a heading is a row with no leading item marker and no description), one JSON object a
line, to `items-tuning.jsonl` for the meetings whose class is `tuning` and to
`items-held.jsonl` for the `held_out` and `reserve` meetings, in the output directory. No
session of the pilot opens the held file until part two's rules are frozen. Each object
holds `item_id`, `meeting_id`, `clip`, `meeting_date`, `class`, `printed_number` (the number
of the title's leading marker, or `item_number` for a row with no marker), `marker`,
`is_consent`, `section` (the section heading of the agenda the item stands under, read from
the cached agenda text `--cache DIR/<clip>.txt`), `title`, `description` and `position` (the
item's place in its meeting in the order of its printed number, then its id). A second run
writes the same files. It prints, for each year,

    <year>: items=<n> headings left out=<n> with full text=<n> (<x>%) with a section=<n> (<x>%) consent=<n>
    <year>: section <heading>=<n>                     (one line per section heading seen)
    <year>: no section=<n>
    <year>: meetings with no agenda text=<n>

and then

    wrote: <file> items=<n>                           (the two files)

`items` counts the items that are not headings, and the two shares are of that number. An
item has full text when its description holds a character that is not white space. A
meeting with no agenda text is one that holds such an item and has no file in the cache.
Exit 0; 2 for an unknown city, with nothing written.

    python scripts/vote_pilot.py read --cache DIR [--clip N ...]

Needs no database. Reads the cached minutes text `DIR/minutes-<clip>.txt` of each clip named,
or every such file, with the reader of a vote's own passage
(`docket.analysis.vote_passage.read_passages`), and prints totals only, no vote's reading:

    texts=<n> votes=<n>
    declared=<n> declared result=<n> differs from the count=<n>
    opens a document=<n> with a number=<n> motion=<n> caption=<n>
    takes an earlier vote's unit=<n> no unit=<n>
    two or more introductions=<n> first and last heading differ=<n>
    roles: adoption=<n> amend=<n> consent_block=<n> defer=<n> procedural=<n> reconsider=<n> substitute=<n> unanimous_consent=<n> unknown=<n>
    units=<n> with more than one vote=<n>
    unanimous consent declared failed though its count passes=<n>
    a tally inside the passage that was not read=<n>
    passage chars under 600=<n> 600 to 1499=<n> 1500 to 4999=<n> 5000 and over=<n> median=<n>

`differs from the count` counts the votes whose declared result is not the one the count
gives (failed when the nays outnumber the ayes, else passed). `first and last heading
differ` counts the votes with a number whose passage's last heading line prints another.
A unit is a document some vote names as its own; `with more than one vote` counts the
units two or more votes name. Exit 0; 2 for a clip named whose text is not in the cache.

    python scripts/vote_pilot.py passages --city SLUG --since DATE --until DATE --cache DIR --out-dir DIR [--clip N ...]

Pairs every stored minutes vote of the city's archived meetings of the window (of the clips
named, when any is) with the vote its minutes print, `--cache DIR/minutes-<clip>.txt`, and
writes each paired vote's reading, one JSON object a line, to `passages-tuning.jsonl` for
the tuning meetings and `passages-held.jsonl` for the `held_out` and `reserve` meetings. No
session of the pilot opens the held file until part two's rules are frozen. A meeting with
no minutes link, with no cached text, or whose stored votes are word for word those of a
meeting of another date (`shares its minutes`) is counted and not read. A stored vote is
paired `by its text` (the vote the tally rule reads with its stored text), else `by the
first reading` (its text is a vote's of the reading before the tally rule: the rule's vote
at the same `Ayes:` label), else it is `not found`; stored votes that pair with one printed
vote are `paired twice` and not read. It prints, for each year and then for `all`,

    <year>: meetings=<n> minutes read=<n> no minutes link=<n> minutes not fetched=<n> shares its minutes=<n>
    <year>: minutes votes=<n> paired=<n> (by its text=<n>, by the first reading=<n>) not found=<n> paired twice=<n> not read=<n> | printed and not stored=<n> | video votes=<n>
    <year>: not read: no minutes link=<n> minutes not fetched=<n> shares its minutes=<n>
    <year>: declared=<n> declared result=<n> same as stored=<n> differs=<n>
    <year>: opens a document=<n> takes an earlier vote's unit=<n> no unit=<n> two or more introductions=<n>
    <year>: a unit that is a stored vote=<n> unanimous consent declared failed though its count passes=<n> a tally inside the passage that was not read=<n>
    <year>: with a number=<n> stored number the same=<n> differs=<n> stored and not read=<n> read and not stored=<n> neither=<n> | first and last heading differ=<n>
    <year>: motion=<n> caption=<n>
    <year>: roles: adoption=<n> ... unknown=<n>
    <year>: passage chars under 600=<n> 600 to 1499=<n> 1500 to 4999=<n> 5000 and over=<n> median=<n>
    <year>: bytes: stored raw_text=<n> passages=<n> (consent passages cut to 6000)
    <year>: shares: paired <x>% of the votes of minutes read, declared <x>% of the paired, unknown <x>% of the paired

`paired + not found + paired twice + not read` is `minutes votes`. Every line from
`declared` on counts the paired votes. Then, for tuning meetings only,

    result differs: vote <id> <date> clip <clip> stored <result> <yeas>-<nays> declared "<declared_text>"
    not found in the minutes: vote <id> <date> clip <clip>
    paired twice: vote <id> <date> clip <clip>
    shares its minutes: <date> clip <clip> with clip <N> votes=<n>

and of the held meetings one line of counts, `held meetings, counted and not listed: ...`,
then `wrote: <file> votes=<n>` for the two files. Exit 0; 2 for an unknown city.

    python scripts/vote_pilot.py sample-passages --passages FILE --out-dir DIR

Needs no database. Draws the sample of readings a person rules on from `FILE`, the tuning
file of `passages`, and writes `passage-sample.tsv` (one row a vote, the last five columns
empty: `proposed`, `wrong_fields`, `quote`, `operator`, `operator_note`) and
`passage-sample.md`, the sheet read beside it. The clips the plan's author read are left
out; each year gives the 30 votes with the lowest md5 of `passage-sample:<vote id>`, and
the rest gives up to 30 rare ones (a role that is not an adoption, unanimous consent or the
consent agenda's; a declared result that is not the stored one; two or more introductions).
Run twice on one file it writes the same bytes. It prints counts only. Exit 0; 2 for a
file that holds a line of a meeting that is not a tuning meeting, with nothing written.

    python scripts/vote_pilot.py sample-held --passages FILE --class reserve --cache DIR --out PREFIX

Needs no database. Draws the reader's second sample (plan `birmingham-vote-linking-pilot-rematch`)
from the lines of class `reserve` in `FILE`, the held file of `passages`; the lines of the
other held class are passed over. Each year gives the 30 votes with the lowest md5 of
`passage-sample-2:<vote id>`, and the rest gives every rare one. It writes three files, the
rows of each in the order of that md5, every stratum together, numbered from 1:

- `PREFIX-blind.tsv` and `PREFIX-blind.md`, what a reading is made from. They hold no value
  the reader read and no stratum. A row has the vote's id, clip, date and stored tally (yeas,
  nays, abstentions), the index of its tally among the tallies of the meeting's minutes
  (from 0) and the tally's offset in `--cache DIR/minutes-<clip>.txt`, each earlier tally of
  the meeting as `<index>@<offset>`, and seven empty columns for the reading: `role`,
  `result`, `number`, `opens` (`yes` or `no`), `unit` (`own`, `none`, or the index of an
  earlier tally), `quote`, `note`. The sheet shows beside each the minutes' own words: the
  1,500 characters before the tally, the tally, and the 400 after.
- `PREFIX.tsv`, the keyed file: the sixteen columns of `passage-sample.tsv` with the reader's
  values and the stratum, and a seventeenth, `unit`, the reader's unit as the blind file
  names one. It is not opened before the blind reading is committed.

Run twice on one file it writes the same bytes. It prints counts only:

    lines=<n> of class reserve=<n> of another held class, passed over=<n>
    <year>: votes=<n> meetings=<n> | rows=<n> (of the year=<n> rare=<n>) | meetings with a row=<n> | meetings with no row=<n> holding votes=<n>
    all: ...                                          (the same, summed)
    votes with no row=<n>
    wrote: <file> rows=<n>                            (the three files)

Exit 0; 2, with nothing written, for a class that is not `reserve`, for a file that holds a
line of a tuning meeting or of a meeting that shares its minutes with another (clips 453,
454, 952, 953), and for minutes that are not in the cache or are not the text the lines were
read from.

    python scripts/vote_pilot.py compare-sample --blind FILE --keyed FILE

Needs no database. Sets the blind file, read and filled, against the keyed file, and writes
into the keyed file's `proposed` `right` where the five fields of the blind reading (`role`,
`result`, `number`, `opens`, `unit`) are the reader's and `differs` where not, and into
`wrong_fields` the fields that differ. An empty cell, `none` and a dash are one; capitals
and the space around a value are no difference; a `unit` that is the row's own index is
`own`. It prints

    rows=<n> right=<n> differs=<n>
    differs by field: role=<n> declared_result=<n> number=<n> opens_document=<n> unit=<n>
    stratum <stratum>: rows=<n> right=<n> differs=<n>   (one line per stratum)
    wrote: <file> rows=<n>

Exit 0; 2, with the keyed file left as it was, for a blind file with no `role` on some row,
for two files that do not hold the same rows, and for a file whose columns are not its own.

    python scripts/vote_pilot.py rematch --passages FILE --items FILE --cache DIR --class CLASS --out FILE

Needs no database and writes no link. For the meetings of `CLASS` (`tuning`, `held_out` or
`reserve`) in the passages file, reads each meeting's minutes `--cache DIR/minutes-<clip>.txt`
again with the passage reader, sets each vote's unit against the meeting's items of the item
file (`docket.analysis.vote_item_match.propose_links`), and writes one JSON object a line for
each paired vote to `--out`: `vote_id`, `clip`, `meeting_date`, `class`, `index`, `unit`,
`unit_vote_id` (the stored vote that opened the unit), `role`, `number`, `proposal` (`link`,
`no_item` or `unlinked`), `item_ids` (many for the consent agenda's vote), `other_rows` (the
other rows of the items' merge groups), `method`, `evidence`, `reason` and `stored_item_ids`
(the vote's active links). It prints counts only, for each year and then for `all`:

    <year>: votes=<n> link=<n> no_item=<n> unlinked=<n>
    <year>: votes linked by method: consent_section=<n> amount=<n> ... text+order=<n>
    <year>: links by method: consent_section=<n> ...          (a consent vote is many links)
    <year>: no link by reason: procedural=<n> role_unknown=<n> no_unit=<n> no_items=<n> no_candidate=<n> two_or_more=<n> no_consent_items=<n> consent_unit=<n>
    <year>: against the stored active links: proposed links=<n> agree=<n> differ=<n> new=<n> | stored links=<n> with no proposal=<n>
    <year>: against the stored, <method>: links=<n> agree=<n> differ=<n> new=<n>   (each method with a link)

and `wrote: <file> votes=<n>`. `link + no_item + unlinked` is `votes`. A proposed link agrees
when the vote has an active link to a row of the proposed item, differs when it has active
links and none to that item, and is new when it has none; a stored link has no proposal when
no proposal for its vote names its row. Run with `--class held_out` or `reserve`, the file
it writes is not opened by any session before the final reading. Exit 0; 2, with nothing
written, for a class that is none of the three, a passages file with no line of the class, a
line of a meeting that shares its minutes, and minutes that are not in the cache or are not
the text the lines were read from.

    python scripts/vote_pilot.py sample-links --proposed FILE [--proposed FILE] --items FILE --cache DIR --class CLASS [--class CLASS] --key KEY --out PREFIX [--per-method 30] [--method-size METHOD=N ...] [--consent-per-vote K] [--unlinked-per-year 20] [--all-no-item] [--leave-out CLIP ...] [--year YEAR ...] [--exclude-votes FILE] [--words-shown N]

Needs no database. Draws the sample of proposals from `FILE`, the file `rematch` wrote for
`CLASS`: for each method the 30 links (one vote and one item; the consent agenda's vote gives
many) with the lowest md5 of `KEY:<vote id>:<item id>`, and for each year the 20 votes
proposed `no_item` or `unlinked` with the lowest md5 of `KEY:<vote id>:`; the lines of a clip
left out are passed over. `--proposed` and `--class` may each be given more than once, so
that one sample is drawn over the `held_out` and `reserve` files together: every line must
be of a class named, and `tuning` is never named beside a held class. `--method-size
METHOD=N` gives one method a size of its own in place of `--per-method`. `--consent-per-vote
K` draws at most K links of any one consent vote, the next link in the order taking the
place of one passed over. `--all-no-item` draws every vote proposed `no_item`, and the
`--unlinked-per-year` votes of a year are then drawn from those proposed `unlinked` alone.
`--year`, given once or more, names the years drawn from: the lines of every other year are
passed over and counted. `--exclude-votes FILE` names votes to pass over, one id a line, or
a table with a `vote_id` column (the keyed file or the blind table of an earlier sample).
It writes three files, the rows of each in the order of that md5, links and votes with none
together, numbered from 1:

- `PREFIX-blind.tsv` and `PREFIX-blind.md`, what a reading is made from. They hold no
  proposal, no method, no reason and no stratum. A row has the vote's id, clip, date and the
  index of its tally, `asks`, and three empty columns for the reading: `item`, `quote`,
  `note`. Where `asks` is empty the question is which item of the meeting, if any, the vote
  acted on, and `item` takes the item's printed number or `none`. Where `asks` holds a
  printed number the vote is the consent agenda's, the question is whether it adopted that
  item, and `item` takes `yes` or `no`. The sheet shows beside each row the minutes' own
  words (the vote's unit in full; for the consent agenda's vote the words around its tally
  and the item asked about), and after the rows, once for each meeting, its items that are
  not headings by printed number, with the first 300 characters of each one's text. With
  `--words-shown N`, words longer than twice N characters are shown as their first and
  last N, beside their length and the offset in `minutes-<clip>.txt` at which they begin,
  so that the rest is read from the minutes; the item a consent row asks about is cut the
  same way. Without it every row's words are whole.
- `PREFIX.tsv`, the keyed file, with the proposal, the method and the item of each row (its
  `stratum` is the method, the year of a vote with no link, or `no_item` under
  `--all-no-item`). It is not opened before the blind reading is committed.

Run twice on one file it writes the same bytes. It prints counts only:

    lines=<n> of clips left out=<n> of years not named=<n> of votes passed over=<n>
    <method>: links=<n> drawn=<n> short of <size>=<n>           (each method, with its own size)
    consent_section: votes=<n> with a link drawn=<n> most links drawn of one vote=<n> [(at most <K>)]
    <year>: votes with no link=<n> drawn=<n> short of <unlinked-per-year>=<n>
    <class>: meetings=<n> with a row=<n>              (each class named)
    rows=<n> links=<n> votes with no link=<n>
    wrote: <file> rows=<n>                            (the three files)

Every count of what there is to draw is of the lines left after those passed over. With
`--all-no-item` the year's line reads `<year>: votes left unlinked=<n> drawn=<n> short of
<unlinked-per-year>=<n>` and after the years stands `no_item: votes=<n> drawn=<n>`.

Exit 0; 2, with nothing written, for a class that is none of the three, `tuning` beside a
held class, a line of a class not named or of a meeting that shares its minutes, a vote on
two lines, a method that is none, a file of votes with a line that is no id, and minutes
that are not in the cache.

    python scripts/vote_pilot.py compare-links --blind FILE --keyed FILE

Needs no database. Sets the blind file, read and filled, against the keyed file and writes
the keyed file's `proposed`: for a proposed link `right` when the reading's `item` is the
proposed item's printed number (for a consent row, when it is `yes`), else `differs`; for a
vote proposed no link `right` when the reading says `none`, else `should link`. It prints

    rows=<n> right=<n> differs=<n> should link=<n>
    stratum <stratum>: rows=<n> right=<n> differs=<n> should link=<n>   (one line per stratum)
    wrote: <file> rows=<n>

Exit 0; 2, with the keyed file left as it was, for a blind file with no `item` on some row,
for two files that do not hold the same rows, and for a file whose columns are not its own.

    python scripts/vote_pilot.py merge-readings --a FILE [--a FILE ...] --b FILE [--b FILE ...] [--c FILE ...] --out FILE [--blind FILE] [--cache DIR] [--differing FILE]

Needs no database. Makes the one blind table `compare-links` takes from two independent
readings of the same rows. A reading file has the nine columns of the blind table and holds
the rows one reader read; the files of set A are given with `--a`, those of set B with
`--b`. Where A and B give a row the same answer (capitals and the space about a cell are no
difference; `none` and a dash are one) the table takes that answer with A's quotation and
both notes. Where they differ it takes the answer and the quotation of the third reading,
`--c`, and the row's note begins `readers differed: A <answer>, B <answer>`. With `--blind`,
the table as `sample-links` drew it, every row of it must be read in A and in B and no
other row, and the table written keeps its order. With `--cache DIR`, every quotation must
be at most 200 characters and stand in `DIR/minutes-<clip>.txt` of its row's meeting, white
space made single. With `--differing FILE`, the rows on which A and B differ are written
there with both answers, quotations and notes, for the third reader. It prints

    A: files=<n> rows=<n> | B: files=<n> rows=<n> | C: files=<n> rows=<n>
    rows=<n> the same=<n> differed=<n>
    which item: rows=<n> the same=<n> differed=<n>
    one item: rows=<n> the same=<n> differed=<n>     (the rows of the consent agenda's vote)
    differed: <n> <n> ...                             (the rows' numbers; when any differed)
    the third reading: with A=<n> with B=<n> with neither=<n>   (when --c is given)
    wrote: <file> rows=<n>

Exit 0; 2 when a row on which A and B differ has no third reading: the counts and the rows'
numbers are printed and the `--differing` file is written, `--out` is not. Exit 2 also,
with nothing printed or written, for a row read twice in one set, a row with no answer, a
row that asks about one item answered other than `yes` or `no` (or one that asks which item
answered so), a row that is in one of A and B and not the other, a row that is not the same
row in two files, a row of C on which A and B do not differ, a quotation that fails
`--cache`, and a file whose columns are not a reading's.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from docket.services import vote_pilot


def _share(part: int, whole: int) -> str:
    return f"{part / whole * 100:.1f}%" if whole else "0.0%"


def items_listing(years: dict) -> list[str]:
    lines = []
    for year in sorted(years):
        y = years[year]
        lines.append(
            f"{year}: items={y['items']} headings left out={y['headings']} "
            f"with full text={y['full_text']} ({_share(y['full_text'], y['items'])}) "
            f"with a section={y['with_section']} ({_share(y['with_section'], y['items'])}) consent={y['consent']}")
        lines += [f"{year}: section {heading}={y['sections'][heading]}" for heading in sorted(y["sections"])]
        lines.append(f"{year}: no section={y['items'] - y['with_section']}")
        lines.append(f"{year}: meetings with no agenda text={y['meetings_no_text']}")
    return lines


def _items(args) -> int:
    found = vote_pilot.list_items(args.city, args.since, args.until, args.cache)
    print("\n".join(items_listing(found["years"])), end="\n" if found["years"] else "")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, items in (("items-tuning.jsonl", found["tuning"]), ("items-held.jsonl", found["held"])):
        path = args.out_dir / name
        path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items))
        print(f"wrote: {path} items={len(items)}")
    return 0


def read_listing(t: dict) -> list[str]:
    chars = t["passage_chars"]
    return [
        f"texts={t['texts']} votes={t['votes']}",
        (f"declared={t['declared']} declared result={t['declared_result']} "
         f"differs from the count={t['differs_from_count']}"),
        (f"opens a document={t['opens_document']} with a number={t['with_number']} "
         f"motion={t['motion']} caption={t['caption']}"),
        f"takes an earlier vote's unit={t['earlier_unit']} no unit={t['no_unit']}",
        f"two or more introductions={t['two_introductions']} first and last heading differ={t['heading_differs']}",
        "roles: " + " ".join(f"{role}={t['roles'][role]}" for role in sorted(t["roles"])),
        f"units={t['units']} with more than one vote={t['units_with_more_votes']}",
        f"unanimous consent declared failed though its count passes={t['consent_failed_against_count']}",
        f"a tally inside the passage that was not read={t['unread_tallies']}",
        (f"passage chars under 600={chars['under_600']} 600 to 1499={chars['600_to_1499']} "
         f"1500 to 4999={chars['1500_to_4999']} 5000 and over={chars['5000_and_over']} median={chars['median']}"),
    ]


def _read(args) -> int:
    print("\n".join(read_listing(vote_pilot.read_texts(args.cache, args.clip))))
    return 0


def _counts_lines(label: str, c: dict) -> list[str]:
    paired = c["by_text"] + c["by_first_reading"]
    not_read = c["votes_no_minutes_link"] + c["votes_not_fetched"] + c["votes_shares"]
    chars = c["passage_chars"]
    return [
        (f"{label}: meetings={c['meetings']} minutes read={c['minutes_read']} no minutes link={c['no_minutes_link']} "
         f"minutes not fetched={c['not_fetched']} shares its minutes={c['shares']}"),
        (f"{label}: minutes votes={c['minutes_votes']} paired={paired} (by its text={c['by_text']}, "
         f"by the first reading={c['by_first_reading']}) not found={c['not_found']} "
         f"paired twice={c['paired_twice']} not read={not_read} | printed and not stored={c['printed_not_stored']} "
         f"| video votes={c['video_votes']}"),
        (f"{label}: not read: no minutes link={c['votes_no_minutes_link']} "
         f"minutes not fetched={c['votes_not_fetched']} shares its minutes={c['votes_shares']}"),
        (f"{label}: declared={c['declared']} declared result={c['declared_result']} "
         f"same as stored={c['same_as_stored']} differs={c['differs']}"),
        (f"{label}: opens a document={c['opens_document']} takes an earlier vote's unit={c['earlier_unit']} "
         f"no unit={c['no_unit']} two or more introductions={c['two_introductions']}"),
        (f"{label}: a unit that is a stored vote={c['unit_stored']} "
         f"unanimous consent declared failed though its count passes={c['consent_failed_against_count']} "
         f"a tally inside the passage that was not read={c['unread_tallies']}"),
        (f"{label}: with a number={c['with_number']} stored number the same={c['number_same']} "
         f"differs={c['number_differs']} stored and not read={c['stored_not_read']} "
         f"read and not stored={c['read_not_stored']} neither={c['number_neither']} "
         f"| first and last heading differ={c['heading_differs']}"),
        f"{label}: motion={c['motion']} caption={c['caption']}",
        f"{label}: roles: " + " ".join(f"{role}={c['roles'][role]}" for role in sorted(c["roles"])),
        (f"{label}: passage chars under 600={chars['under_600']} 600 to 1499={chars['600_to_1499']} "
         f"1500 to 4999={chars['1500_to_4999']} 5000 and over={chars['5000_and_over']} median={chars['median']}"),
        (f"{label}: bytes: stored raw_text={c['raw_text_bytes']} passages={c['passage_bytes']} "
         f"(consent passages cut to 6000)"),
        (f"{label}: shares: paired {_share(paired, c['minutes_votes'] - not_read)} of the votes of minutes read, "
         f"declared {_share(c['declared'], paired)} of the paired, "
         f"unknown {_share(c['roles']['unknown'], paired)} of the paired"),
    ]


def passages_listing(plan: dict) -> list[str]:
    lines = []
    for year in sorted(plan["years"]):
        lines += _counts_lines(str(year), plan["years"][year])
    lines += _counts_lines("all", plan["all"])
    for kind in (vote_pilot.RESULT_DIFFERS, vote_pilot.NOT_FOUND, vote_pilot.PAIRED_TWICE):
        for v in plan["listed"]:
            if v["kind"] != kind:
                continue
            line = f"{kind}: vote {v['vote_id']} {v['meeting_date']} clip {v['clip']}"
            if kind == vote_pilot.RESULT_DIFFERS:
                line += f" stored {v['result']} {v['yeas']}-{v['nays']} declared \"{v['declared_text']}\""
            lines.append(line)
    lines += [f"{vote_pilot.SHARES}: {m['meeting_date']} clip {m['clip']} with clip {m['with']} votes={m['votes']}"
              for m in plan["shares"]]
    held = plan["held_counts"]
    lines.append(
        f"held meetings, counted and not listed: {vote_pilot.RESULT_DIFFERS}={held[vote_pilot.RESULT_DIFFERS]} "
        f"{vote_pilot.NOT_FOUND}={held[vote_pilot.NOT_FOUND]} {vote_pilot.PAIRED_TWICE}={held[vote_pilot.PAIRED_TWICE]} "
        f"meetings that share their minutes={held['shares']}")
    return lines


def _passages(args) -> int:
    plan = vote_pilot.plan_passages(args.city, args.since, args.until, args.cache, args.clip)
    print("\n".join(passages_listing(plan)))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, lines in (("passages-tuning.jsonl", plan["tuning"]), ("passages-held.jsonl", plan["held"])):
        path = args.out_dir / name
        path.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8")
        print(f"wrote: {path} votes={len(lines)}")
    return 0


SHEET_WHOLE = 1600     # a passage shorter than this is shown whole on the sheet
SHEET_END = 800        # of a longer one, its first and its last so many characters


def _cell(value) -> str:
    if value is None:
        return ""
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return str(value)


def sample_tsv(rows: list[dict]) -> str:
    lines = ["\t".join(vote_pilot.SAMPLE_COLUMNS)]
    lines += ["\t".join(_cell(row[column]) for column in vote_pilot.SAMPLE_COLUMNS) for row in rows]
    return "".join(line + "\n" for line in lines)


def _block(text: str) -> list[str]:
    return [("    " + line).rstrip() for line in text.strip("\n").split("\n")] + [""]


def _as_read(value) -> str:
    return "none read" if value is None else f'"{value}"'


def sample_sheet(rows: list[dict]) -> str:
    out = [
        f"# The passage sample: {len(rows)} votes of the tuning meetings",
        "",
        ("One section for each row of `passage-sample.tsv`, by its `n`. Each gives what the reader "
        "(`docket.analysis.vote_passage.read_passages`) read for one stored vote, and the minutes' own words beside "
        "it: the passage (from where the vote's document is introduced, or from the end of the vote before, to its "
        "tally), the tally, and the 400 characters the minutes print after the tally, where the presiding officer's "
        "declaration stands. A row is `right` when the role, the declared result, the number (or its absence), "
        "whether the vote opens a document, and the unit are each what the minutes say."),
        "",
    ]
    for row in rows:
        p = row["passage"]
        out += [f"## {row['n']}. vote {p['vote_id']}, {p['meeting_date']}, clip {p['clip']}, stratum {row['stratum']}",
                "", f"Minutes: {p['minutes_url']}", ""]
        if p["unit_vote_id"] is None:
            unit = "none of the stored votes" if p["unit"] >= 0 else "none"
        elif row["unit_passage"] is None:
            unit = "its own"
        else:
            u = row["unit_passage"]
            unit = f"vote {u['vote_id']} (number {_cell(u['number']) or 'none'}; caption {_as_read(u['caption'])})"
        out += [
            (f"As read: role `{p['role']}`; declared result `{_cell(p['declared_result']) or 'none'}`; stored result "
            f"`{p['result']}` ({p['yeas']}-{p['nays']}); number `{_cell(p['number']) or 'none'}`; opens a document: "
            f"{_cell(p['opens_document'])}; unit: {unit}."),
            "",
        ]
        text = p["text"]
        if len(text) < SHEET_WHOLE:
            out += [f"Passage ({p['passage_chars']} characters, whole):", ""] + _block(text)
        else:
            out += [f"Passage ({p['passage_chars']} characters; its first and last {SHEET_END}):", ""]
            out += _block(text[:SHEET_END])[:-1] + ["    [...]"] + _block(text[-SHEET_END:])
        out += ["Tally:", ""] + _block(p["tally"])
        out += [f"After the tally, the minutes' next {vote_pilot.AFTER_TALLY} characters:", ""] + _block(p["after_tally"])
        out += [f"Declaration as read: {_as_read(p['declared_text'])}", "",
                f"Motion as read: {_as_read(p['motion_text'])}", "",
                f"Caption as read: {_as_read(p['caption'])}", ""]
    return "\n".join(out)


def _sample(args) -> int:
    lines = [json.loads(line) for line in args.passages.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = vote_pilot.sample_passages(lines)
    left_out = sum(1 for line in lines if line["clip"] in vote_pilot.AUTHOR_READ_CLIPS)
    print(f"lines={len(lines)} of the clips read by eye, left out={left_out} population={len(lines) - left_out}")
    for stratum in sorted({row["stratum"] for row in rows}):
        print(f"stratum {stratum}={sum(1 for row in rows if row['stratum'] == stratum)}")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, body in (("passage-sample.tsv", sample_tsv(rows)), ("passage-sample.md", sample_sheet(rows))):
        path = args.out_dir / name
        path.write_text(body, encoding="utf-8")
        print(f"wrote: {path} rows={len(rows)}")
    return 0


def _tsv(columns: tuple, rows: list[dict]) -> str:
    lines = ["\t".join(columns)] + ["\t".join(_cell(row[column]) for column in columns) for row in rows]
    return "".join(line + "\n" for line in lines)


def blind_sheet(rows: list[dict], table: str) -> str:
    out = [
        f"# The second sample of readings, read blind: {len(rows)} votes",
        "",
        (f"One section for each row of `{table}`, by its `n`. Each gives the minutes' own words about one stored "
         f"vote and nothing any program read from them: the {vote_pilot.SHEET_BEFORE} characters before the vote's "
         f"tally, the tally, and the {vote_pilot.AFTER_TALLY} characters after it, where the presiding officer's "
         "declaration stands. Where these words do not settle a row, the meeting's minutes do: the offset is the "
         "tally's place in the cached text. The reading fills, in the table: `role` (one of "
         + ", ".join(vote_pilot.ROLES) + "); `result` (`passed` or `failed`, as the presiding officer declared it; "
         "empty when nothing was declared); `number` (the resolution or ordinance number of the vote's document; "
         "empty when it has none); `opens` (`yes` when the vote's passage introduces a document, else `no`); `unit` "
         "(`own` when the vote opens its document, the index of the earlier tally whose document it acts on, or "
         "`none` when it acts on no document); `quote` (at most 200 characters of the minutes that bear the "
         "reading out); `note`."),
        "",
    ]
    for row in rows:
        out += [
            f"## {row['n']}. vote {row['vote_id']}, {row['meeting_date']}, clip {row['clip']}", "",
            f"Minutes: {row['minutes_url']}", "",
            (f"Stored tally: {row['stored_tally']}. Its tally is index {row['index']} of the meeting's, at offset "
             f"{row['tally_offset']} of `minutes-{row['clip']}.txt`."), "",
            f"Earlier tallies of the meeting, index@offset: {row['earlier_tallies'] or 'none'}", "",
            f"The minutes' {len(row['before'])} characters before the tally:", "", *_block(row["before"]),
            "The tally:", "", *_block(row["tally"]),
            f"The minutes' {len(row['after'])} characters after the tally:", "", *_block(row["after"]),
        ]
    return "\n".join(out)


def _sample_held(args) -> int:
    lines = [json.loads(line) for line in args.passages.read_text(encoding="utf-8").splitlines() if line.strip()]
    sample = vote_pilot.sample_held(lines, args.klass, args.cache)
    counts, rows = sample["counts"], len(sample["rows"])
    print(f"lines={counts['lines']} of class {args.klass}={counts['of_class']} "
          f"of another held class, passed over={counts['passed_over']}")
    keys = ("votes", "meetings", "of_the_year", "rare", "meetings_with_a_row", "meetings_with_none", "votes_of_those")
    total = {key: sum(year[key] for year in counts["years"].values()) for key in keys}
    for label, c in [*sorted(counts["years"].items()), ("all", total)]:
        print(f"{label}: votes={c['votes']} meetings={c['meetings']} | rows={c['of_the_year'] + c['rare']} "
              f"(of the year={c['of_the_year']} rare={c['rare']}) | meetings with a row={c['meetings_with_a_row']} "
              f"| meetings with no row={c['meetings_with_none']} holding votes={c['votes_of_those']}")
    print(f"votes with no row={counts['of_class'] - rows}")
    blind_table = Path(f"{args.out}-blind.tsv")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for path, body in ((Path(f"{args.out}-blind.md"), blind_sheet(sample["blind"], blind_table.name)),
                       (blind_table, _tsv(vote_pilot.BLIND_COLUMNS, sample["blind"])),
                       (Path(f"{args.out}.tsv"), _tsv(vote_pilot.HELD_COLUMNS, sample["rows"]))):
        path.write_text(body, encoding="utf-8")
        print(f"wrote: {path} rows={rows}")
    return 0


def _read_tsv(path: Path, columns: tuple, kind: str) -> list[dict]:
    table = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n") if line]
    if not table or tuple(table[0]) != columns:
        raise ValueError(f"{path} is not a {kind} file: its first line is not the {len(columns)} columns of one")
    for n, cells in enumerate(table[1:], start=1):
        if len(cells) != len(columns):
            raise ValueError(f"row {n} of {path} has {len(cells)} cells where a {kind} file has {len(columns)}")
    return [dict(zip(columns, cells)) for cells in table[1:]]


def _compare_sample(args) -> int:
    blind = _read_tsv(args.blind, vote_pilot.BLIND_COLUMNS, "blind")
    keyed = _read_tsv(args.keyed, vote_pilot.HELD_COLUMNS, "keyed")
    rows = vote_pilot.compare_sample(blind, keyed)
    right = sum(1 for row in rows if row["proposed"] == vote_pilot.RIGHT)
    print(f"rows={len(rows)} right={right} differs={len(rows) - right}")
    print("differs by field: " + " ".join(
        f"{name}={sum(1 for row in rows if name in row['wrong_fields'].split(','))}" for name, _ in vote_pilot.JUDGED))
    for stratum in sorted({row["stratum"] for row in rows}):
        of = [row["proposed"] for row in rows if row["stratum"] == stratum]
        print(f"stratum {stratum}: rows={len(of)} right={of.count(vote_pilot.RIGHT)} "
              f"differs={len(of) - of.count(vote_pilot.RIGHT)}")
    args.keyed.write_text(_tsv(vote_pilot.HELD_COLUMNS, rows), encoding="utf-8")
    print(f"wrote: {args.keyed} rows={len(rows)}")
    return 0


def _json_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def rematch_listing(found: dict) -> list[str]:
    lines = []
    for label, c in [*found["years"].items(), ("all", found["all"])]:
        totals = {how: sum(against[how] for against in c["against_stored"].values()) for how in ("agree", "differ", "new")}
        lines += [
            (f"{label}: votes={c['votes']} link={c[vote_pilot.LINK]} no_item={c[vote_pilot.NO_ITEM]} "
             f"unlinked={c[vote_pilot.UNLINKED]}"),
            f"{label}: votes linked by method: " + " ".join(f"{m}={n}" for m, n in c["votes_by_method"].items()),
            f"{label}: links by method: " + " ".join(f"{m}={n}" for m, n in c["links_by_method"].items()),
            f"{label}: no link by reason: " + " ".join(f"{r}={n}" for r, n in c["reasons"].items()),
            (f"{label}: against the stored active links: proposed links={sum(c['links_by_method'].values())} "
             f"agree={totals['agree']} differ={totals['differ']} new={totals['new']} "
             f"| stored links={c['stored_links']} with no proposal={c['stored_without']}"),
        ]
        lines += [
            (f"{label}: against the stored, {method}: links={c['links_by_method'][method]} "
             f"agree={against['agree']} differ={against['differ']} new={against['new']}")
            for method, against in c["against_stored"].items() if c["links_by_method"][method]]
    return lines


def _rematch(args) -> int:
    found = vote_pilot.rematch(_json_lines(args.passages), _json_lines(args.items), args.klass, args.cache)
    print("\n".join(rematch_listing(found)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in found["lines"]),
                        encoding="utf-8")
    print(f"wrote: {args.out} votes={len(found['lines'])}")
    return 0


def _shown(words: str, shown: int | None) -> list[str]:
    """The lines of a block of the sheet: whole, or the first and the last `shown` characters of longer words."""
    if shown is None or len(words) <= 2 * shown:
        return _block(words)
    return [*_block(words[:shown])[:-1], f"    [... {len(words) - 2 * shown} characters not shown ...]",
            *_block(words[-shown:])]


def links_sheet(sample: dict, table: str, words_shown: int | None = None) -> str:
    rows = sample["blind"]
    out = [
        f"# The sample of proposed links, read blind: {len(rows)} rows",
        "",
        (f"One section for each row of `{table}`, by its `n`, and after them the items of each meeting. A row is "
         "one stored vote and the minutes' own words about it; nothing here says what any program proposed for it. "
         "Where a row asks which item, the reading fills `item` with the printed number of the item of that "
         "meeting the vote acted on, or `none` when it acted on no item of the agenda. Where a row asks about one "
         "item, the vote is the consent agenda's, and the reading fills `item` with `yes` when that vote adopted "
         "that item and `no` when it did not (the item was pulled and voted on by itself, or was not taken up). "
         "`quote` takes at most 200 characters of the minutes that bear the reading out."),
        "",
    ]
    for row in rows:
        out += [f"## {row['n']}. vote {row['vote_id']}, {row['meeting_date']}, clip {row['clip']}", "",
                f"Its tally is index {row['index']} of the tallies of `minutes-{row['clip']}.txt`.", ""]
        cut = words_shown is not None and len(row["words"]) > 2 * words_shown
        where = "" if words_shown is None else f", from offset {row['at']} of `minutes-{row['clip']}.txt`"
        ends = f"; the first and the last {words_shown} are shown" if cut else ""
        if row["asks"]:
            asked = f"Item {row['asks']}:"
            if words_shown is not None and len(row["asked"]) > 2 * words_shown:
                asked = (f"Item {row['asks']} ({len(row['asked'])} characters; the first and the last {words_shown} "
                         "are shown):")
            around = "The minutes' words around the vote's tally:"
            if words_shown is not None:
                around = f"The minutes' words around the vote's tally ({len(row['words'])} characters{where}{ends}):"
            out += [f"Asks: did this vote, the consent agenda's, adopt item {row['asks']} of the meeting?", "",
                    asked, "", *_shown(row["asked"], words_shown),
                    around, "", *_shown(row["words"], words_shown)]
        else:
            out += [(f"Asks: which item of the meeting (see `Items of clip {row['clip']}` below), if any, did this "
                     "vote act on?"), "",
                    f"The minutes' words for the vote's unit ({len(row['words'])} characters{where}{ends}):", "",
                    *_shown(row["words"], words_shown)]
    for clip in sorted(sample["agendas"], key=int):
        out += [f"## Items of clip {clip}", ""]
        for item in sample["agendas"][clip]:
            marker = " ".join((item["marker"] or "").split())
            text = " ".join(item["text"].split())
            out += [f"- {item['printed_number']} ({marker}): {text[:vote_pilot.ITEM_SHOWN]}"]
        out += [""]
    return "\n".join(out)


def _votes_named(path: Path) -> list[int]:
    """The vote ids of a file: one a line, or the `vote_id` column of a table whose first line names its columns."""
    lines = path.read_text(encoding="utf-8").split("\n")
    header = lines[0].split("\t") if lines else []
    if "vote_id" in header:
        column = header.index("vote_id")
        cells = [(n, line.split("\t")[column] if len(line.split("\t")) > column else "")
                 for n, line in enumerate(lines[1:], start=2) if line.strip()]
    else:
        cells = [(n, line.strip()) for n, line in enumerate(lines, start=1) if line.strip()]
    for n, cell in cells:
        if not cell.isdigit():
            raise ValueError(f"{path}: line {n} is no vote id")
    return [int(cell) for _n, cell in cells]


def _sample_links(args) -> int:
    sizes = {}
    for given in args.method_size or ():
        method, _, size = given.partition("=")
        if not method or not size.isdigit():
            raise ValueError(f"--method-size {given}: METHOD=N, a method and a whole number")
        sizes[method] = int(size)
    if args.words_shown is not None and args.words_shown < 1:
        raise ValueError(f"--words-shown {args.words_shown}: a length of at least 1")
    sample = vote_pilot.sample_links(
        [line for path in args.proposed for line in _json_lines(path)], _json_lines(args.items), tuple(args.klass),
        args.cache, args.key, per_method=args.per_method, unlinked_per_year=args.unlinked_per_year,
        leave_out=tuple(args.leave_out or ()), method_sizes=sizes, consent_per_vote=args.consent_per_vote,
        all_no_item=args.all_no_item, exclude_votes=_votes_named(args.exclude_votes) if args.exclude_votes else (),
        years=tuple(args.year or ()))
    counts, rows = sample["counts"], len(sample["rows"])
    print(f"lines={counts['lines']} of clips left out={counts['left_out']} of years not named={counts['other_years']} "
          f"of votes passed over={counts['passed_over']}")
    for method, links in counts["links"].items():
        drawn, size = counts["drawn"][method], counts["sizes"][method]
        print(f"{method}: links={links} drawn={drawn} short of {size}={size - drawn}")
    cap = "" if args.consent_per_vote is None else f" (at most {args.consent_per_vote})"
    print(f"{vote_pilot.CONSENT_SECTION}: votes={counts['consent_votes']} with a link drawn={counts['consent_votes_drawn']} "
          f"most links drawn of one vote={counts['consent_most']}{cap}")
    what = "votes left unlinked" if args.all_no_item else "votes with no link"
    for year, votes in counts["unlinked"].items():
        drawn = counts["unlinked_drawn"][year]
        print(f"{year}: {what}={votes} drawn={drawn} "
              f"short of {args.unlinked_per_year}={args.unlinked_per_year - drawn}")
    if args.all_no_item:
        print(f"{vote_pilot.NO_ITEM}: votes={counts['no_item']} drawn={counts['no_item_drawn']}")
    for klass, meetings in counts["meetings"].items():
        print(f"{klass}: meetings={meetings['meetings']} with a row={meetings['with_a_row']}")
    links = sum(counts["drawn"].values())
    print(f"rows={rows} links={links} votes with no link={rows - links}")
    blind_table = Path(f"{args.out}-blind.tsv")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for path, body in ((Path(f"{args.out}-blind.md"), links_sheet(sample, blind_table.name, args.words_shown)),
                       (blind_table, _tsv(vote_pilot.BLIND_LINK_COLUMNS, sample["blind"])),
                       (Path(f"{args.out}.tsv"), _tsv(vote_pilot.LINK_COLUMNS, sample["rows"]))):
        path.write_text(body, encoding="utf-8")
        print(f"wrote: {path} rows={rows}")
    return 0


def _merge_readings(args) -> int:
    sets = [[row for path in paths or () for row in _read_tsv(path, vote_pilot.BLIND_LINK_COLUMNS, "reading")]
            for paths in (args.a, args.b, args.c)]
    blind = _read_tsv(args.blind, vote_pilot.BLIND_LINK_COLUMNS, "blind") if args.blind else None
    merged = vote_pilot.merge_readings(sets[0], sets[1], sets[2] if args.c else None, blind=blind, cache_dir=args.cache)
    counts = merged["counts"]
    print(" | ".join(f"{name}: files={len(paths or ())} rows={len(rows)}"
                     for name, paths, rows in zip("ABC", (args.a, args.b, args.c), sets)))
    print(f"rows={counts['rows']} the same={counts['same']} differed={counts['differed']}")
    for kind, of in counts["kinds"].items():
        print(f"{kind}: rows={of['rows']} the same={of['same']} differed={of['differed']}")
    if merged["differing"]:
        print("differed: " + " ".join(row["n"] for row in merged["differing"]))
    if args.c:
        third = counts["third"]
        print(f"the third reading: with A={third['with_a']} with B={third['with_b']} with neither={third['with_neither']}")
    if args.differing and merged["differing"]:
        args.differing.parent.mkdir(parents=True, exist_ok=True)
        args.differing.write_text(_tsv(vote_pilot.DIFFERING_COLUMNS, merged["differing"]), encoding="utf-8")
        print(f"wrote: {args.differing} rows={len(merged['differing'])}")
    if merged["unsettled"]:
        print(f"rows {', '.join(merged['unsettled'])} differ between A and B and have no third reading: "
              "no table is written", file=sys.stderr)
        return 2
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(_tsv(vote_pilot.BLIND_LINK_COLUMNS, merged["rows"]), encoding="utf-8")
    print(f"wrote: {args.out} rows={len(merged['rows'])}")
    return 0


def _compare_links(args) -> int:
    blind = _read_tsv(args.blind, vote_pilot.BLIND_LINK_COLUMNS, "blind")
    keyed = _read_tsv(args.keyed, vote_pilot.LINK_COLUMNS, "keyed")
    rows = vote_pilot.compare_links(blind, keyed)
    verdicts = (vote_pilot.RIGHT, vote_pilot.DIFFERS, vote_pilot.SHOULD_LINK)

    def tally(of: list[dict]) -> str:
        return f"rows={len(of)} " + " ".join(
            f"{verdict}={sum(1 for row in of if row['proposed'] == verdict)}" for verdict in verdicts)

    print(tally(rows))
    for stratum in sorted({row["stratum"] for row in rows}):
        print(f"stratum {stratum}: " + tally([row for row in rows if row["stratum"] == stratum]))
    args.keyed.write_text(_tsv(vote_pilot.LINK_COLUMNS, rows), encoding="utf-8")
    print(f"wrote: {args.keyed} rows={len(rows)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    items = commands.add_parser("items", help="write the items that are not headings, tuning and held apart")
    items.add_argument("--city", required=True)
    items.add_argument("--since", required=True, type=date.fromisoformat)
    items.add_argument("--until", required=True, type=date.fromisoformat)
    items.add_argument("--cache", required=True, type=Path, help="the directory of cached agenda texts, <clip>.txt")
    items.add_argument("--out-dir", required=True, type=Path)
    items.set_defaults(run=_items)

    read = commands.add_parser("read", help="the totals of the passage reader over cached minutes texts; no database")
    read.add_argument("--cache", required=True, type=Path, help="the directory of cached minutes texts, minutes-<clip>.txt")
    read.add_argument("--clip", action="append", help="a clip to read; may be given more than once (default: every text)")
    read.set_defaults(run=_read)

    passages = commands.add_parser("passages", help="pair the stored minutes votes with their minutes; write the readings")
    passages.add_argument("--city", required=True)
    passages.add_argument("--since", required=True, type=date.fromisoformat)
    passages.add_argument("--until", required=True, type=date.fromisoformat)
    passages.add_argument("--cache", required=True, type=Path, help="the directory of cached minutes texts, minutes-<clip>.txt")
    passages.add_argument("--out-dir", required=True, type=Path)
    passages.add_argument("--clip", action="append", help="a clip to read; may be given more than once (default: every meeting)")
    passages.set_defaults(run=_passages)

    sample = commands.add_parser("sample-passages", help="draw the sample of readings from the tuning file; no database")
    sample.add_argument("--passages", required=True, type=Path, help="passages-tuning.jsonl")
    sample.add_argument("--out-dir", required=True, type=Path)
    sample.set_defaults(run=_sample)

    held = commands.add_parser("sample-held", help="draw the second sample from the reserve lines; no database")
    held.add_argument("--passages", required=True, type=Path, help="passages-held.jsonl")
    held.add_argument("--class", required=True, dest="klass", help="reserve, and no other")
    held.add_argument("--cache", required=True, type=Path, help="the directory of cached minutes texts, minutes-<clip>.txt")
    held.add_argument("--out", required=True, type=Path, help="the prefix of the three files written")
    held.set_defaults(run=_sample_held)

    compare = commands.add_parser("compare-sample", help="set a blind reading against the keyed file; no database")
    compare.add_argument("--blind", required=True, type=Path, help="the blind file, read and filled")
    compare.add_argument("--keyed", required=True, type=Path, help="the keyed file, whose `proposed` is written")
    compare.set_defaults(run=_compare_sample)

    rematch = commands.add_parser("rematch", help="propose a link for each paired vote of a class; no database")
    rematch.add_argument("--passages", required=True, type=Path, help="a passages file")
    rematch.add_argument("--items", required=True, type=Path, help="the item file of the same meetings")
    rematch.add_argument("--cache", required=True, type=Path, help="the directory of cached minutes texts, minutes-<clip>.txt")
    rematch.add_argument("--class", required=True, dest="klass", help="tuning, held_out or reserve")
    rematch.add_argument("--out", required=True, type=Path, help="the file of proposals written")
    rematch.set_defaults(run=_rematch)

    links = commands.add_parser("sample-links", help="draw the sample of proposals, blind and keyed; no database")
    links.add_argument("--proposed", required=True, type=Path, action="append",
                       help="a file rematch wrote; may be given more than once")
    links.add_argument("--items", required=True, type=Path, help="the item file of the same meetings")
    links.add_argument("--cache", required=True, type=Path, help="the directory of cached minutes texts, minutes-<clip>.txt")
    links.add_argument("--class", required=True, dest="klass", action="append",
                       help="a class the lines may be of; held_out and reserve may be given together")
    links.add_argument("--key", required=True, help="the key of the draw")
    links.add_argument("--per-method", type=int, default=vote_pilot.LINKS_PER_METHOD)
    links.add_argument("--unlinked-per-year", type=int, default=vote_pilot.UNLINKED_PER_YEAR)
    links.add_argument("--leave-out", action="append", metavar="CLIP", help="a clip to pass over; may be given more than once")
    links.add_argument("--method-size", action="append", metavar="METHOD=N",
                       help="a size for one method in place of --per-method; may be given more than once")
    links.add_argument("--consent-per-vote", type=int, metavar="K", help="at most K links of any one consent vote")
    links.add_argument("--all-no-item", action="store_true", help="draw every vote proposed no_item")
    links.add_argument("--year", action="append", metavar="YEAR",
                       help="a year to draw from; may be given more than once (default: every year)")
    links.add_argument("--exclude-votes", type=Path, metavar="FILE", help="vote ids to pass over, one a line, or a table")
    links.add_argument("--words-shown", type=int, metavar="N",
                       help="on the sheet, the first and the last N characters of longer words (default: whole)")
    links.add_argument("--out", required=True, type=Path, help="the prefix of the three files written")
    links.set_defaults(run=_sample_links)

    compare_links = commands.add_parser("compare-links", help="set a blind reading of the proposals against the keyed file")
    compare_links.add_argument("--blind", required=True, type=Path, help="the blind file, read and filled")
    compare_links.add_argument("--keyed", required=True, type=Path, help="the keyed file, whose `proposed` is written")
    compare_links.set_defaults(run=_compare_links)

    merge = commands.add_parser("merge-readings", help="one blind table from two readings and a third; no database")
    merge.add_argument("--a", required=True, type=Path, action="append", help="a reading file of set A; may be repeated")
    merge.add_argument("--b", required=True, type=Path, action="append", help="a reading file of set B; may be repeated")
    merge.add_argument("--c", type=Path, action="append", help="a file of the third reading; may be repeated")
    merge.add_argument("--out", required=True, type=Path, help="the blind table written")
    merge.add_argument("--blind", type=Path, help="the blind table as drawn, whose rows the readings must be")
    merge.add_argument("--cache", type=Path, help="the directory of cached minutes texts, to check each quotation")
    merge.add_argument("--differing", type=Path, help="where the rows A and B differ on are written, for the third reader")
    merge.set_defaults(run=_merge_readings)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
