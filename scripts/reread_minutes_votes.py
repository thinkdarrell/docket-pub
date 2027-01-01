"""Read the stored Birmingham minutes votes again from the city's minutes.

The minutes reader gives one vote for each printed tally. The votes stored
before that rule hold what the reading before it gave: a block that ran past
its own tally and stored two or more votes as one, or the line after an empty
``Nays:`` line stored as the nays (``docket.services.minutes_reread``). Only
``apply``, ``remove --apply`` and ``passages --apply`` write to the database, and
only ``fetch`` asks the city for anything.

``detect`` reads every first-writer minutes vote of the city and names those
whose stored counts are not the tally their own stored text prints. It
prints:

    city=<slug> votes read=<n>
    stored tally is not its own text's=<n> (no Nays line of its own=<n>)
    cannot tell, no context in the stored text=<n>
    meetings=<n>

then one line per such vote, in the order of the meetings' dates:

    vote 7580 2013-10-08 clip 688: stored 17-0-0, its own tally reads 0-9-0
    vote 41 2013-10-08 clip 688: stored 35-0-0, its own Ayes line has no Nays line of its own

The counts are ayes, nays and abstentions. The second total is part of the
first: the votes at whose own ``Ayes:`` line the rule reads no vote.
``cannot tell`` counts the votes with no stored text or no stored context, or
whose text does not hold their context; they are not listed. ``meetings`` is
the number of meetings that hold a listed vote. ``--out FILE`` also saves
what is printed. An unknown city exits 2.

``texts`` needs no database. It reads every ``minutes-<clip>.txt`` of
``--cache DIR`` with the reading as it was and with the tally rule, pairs the
votes that stand at the same ``Ayes:`` label, and prints one line for each
text where not every vote is the same, in the order of the clips' numbers,
then five totals lines:

    clip 1152: first reading=41 tally rule=43 same=38 tally differs=1 text only=1 no longer read=0 added=3
    texts=<n> first reading=<n> tally rule=<n>
    same=<n> tally differs=<n> text only=<n> no longer read=<n> added=<n>
    votes of one tally whose empty Nays line was followed by words=<n>
    other block-pattern votes of one tally read differently=<n>
    texts with an added vote and no tally that differs=<n>

``same`` is a vote equal in names, result, number, context and text; ``tally
differs`` one whose names differ; ``text only`` one whose names are equal and
whose text or number is not; ``no longer read`` one at whose label the rule
reads no vote; ``added`` a vote only the rule reads. The third totals line
counts the ``tally differs`` votes of one tally whose ``Nays:`` label stood
alone on its line, so that the line after it was read as the nays. The fourth
is the check line: the other votes of one tally the block pattern read that
are not the same, which the rule promises to be 0. The fifth counts the texts
that hold a vote the old reading never stored and no tally that differs. A
``--cache`` that is no directory exits 2.

``fetch`` asks the city for the minutes of the meetings ``detect`` names, or of
those named with ``--clip N`` (which may be repeated), one request at a time
and never less than two seconds apart, and keeps them in ``--cache DIR`` as
``minutes-<clip>.txt``, or ``minutes-<clip>.skip`` holding why there is none
(the layout of ``scripts/recover_vote_numbers.py``, whose cache it can share).
A meeting cached or skipped is not asked for again (``--retry-skipped`` asks
the skipped ones again), so a run stopped part way is resumed by running it
again. It writes nothing to the database, and prints:

    <date> clip <clip> <cached|fetched|skipped: reason>
    skipped for no PDF with text=<n>; --retry-skipped asks the city for these again
    meetings=<n> fetched=<n> cached=<n> skipped=<n>

The second line is printed only when a meeting was skipped because no PDF
with text came back. A clip the city holds no meeting for exits 2 before
anything is asked. Nothing is asked for a clip named with
``--not-its-minutes N`` (which may be repeated): its link serves another
meeting's minutes. With no ``--clip``, each meeting that holds a vote of such
a clip word for word is taken beside the detected ones.

``dry-run`` reads the cache and the database, for the same meetings, writes
nothing to either, and prints:

    city=<slug> meetings=<n>
    minutes read=<n> not fetched=<n> not read=<n> no minutes link=<n> shares its minutes=<n> named as not its minutes=<n>
    stored votes=<n> unchanged=<n> tally corrected=<n> count corrected=<n> text corrected=<n> new votes=<n>
    left alone=<n> (no Nays line of its own=<n>, already stored as another vote=<n>, not found in the minutes=<n>)
    not stored, outside any stored block=<n>
    meetings not written, a stored vote was not found=<n>
    numbers of tally-corrected votes: kept=<n> changed=<n> set to NULL=<n> set from NULL=<n> withheld by a written ruling=<n>
    links of tally-corrected votes: kept=<n> to deactivate=<n> manual=<n> inactive=<n>

then for each meeting in date order ``<date> clip <clip>: <state>``, the state
``minutes read``, ``not written, a stored vote was not found``, ``minutes not
fetched``, ``minutes not read``, ``no minutes link``, or one of the two below
for a meeting that holds another meeting's votes, and under it, in the
order of the minutes, one line for each vote that is not ``unchanged``:

    vote 7580: tally corrected 17-0-0 passed -> 0-9-0 failed; number 1954-13 -> 1953-13; links kept 0, to deactivate 1 (item 123 by resolution_number); next match none
    vote 4195: tally corrected 47-0-0 passed -> 8-0-0 passed; number 2236-18 -> NULL, withheld by a written ruling; links kept 0, to deactivate 0, manual 1
    vote 8573: tally corrected 3063-0-0 passed -> 9-0-0 passed; number 12-33 -> NULL (53 headings in its passage); links kept 53, to deactivate 0
    vote 41: tally corrected 36-0-0 passed -> 9-0-0 passed; number 12-33 -> NULL (no heading in its passage); links kept 0, to deactivate 0, inactive 1; next match item 77 by text_similarity, a link that stays hidden
    vote 42: tally corrected 36-0-0 passed -> 9-0-0 passed; number 12-33 -> 12-32; links kept 0, to deactivate 0; next match consent block
    new vote after vote 7580: 9-0-0 passed; number 1954-13; next match item 77 by resolution_number
    new vote after vote 7580: 9-0-0 passed; number NULL (2 headings in its passage); next match none
    vote 4641: count corrected 7-5-0 passed -> 7-0-0 passed
    vote 4748: count corrected 8-5-0 passed -> 8-0-0 passed; not on the roster: William
    vote 4055: text corrected
    vote 98: left alone, no Nays line of its own
    vote 99: left alone, not found in the minutes
    vote 97: left alone, already stored as vote 96
    not stored, outside any stored block: after vote 99, 9-0-0 passed
    not stored, outside any stored block: before every stored vote, 9-0-0 passed

and last ``nothing written``. (The ids are forms, not readings.) The counts
are ayes, nays and abstentions, stored and then as the minutes print them. A
stored vote is found in the minutes by its words: ``unchanged`` when its text
is a vote's of the minutes and its three counts are that vote's (member rows
are not compared); ``tally corrected`` when the block it was stored from held
more than one ``Ayes:`` label; ``count corrected`` when it is a vote of one
tally whose counts differ; ``text corrected`` when only its stored text
does. A ``tally corrected`` vote's number is the one distinct heading number
of its own passage, NULL when the passage holds none or several, and NULL
for a vote ``--withhold FILE`` names (a Markdown file of written rulings,
``- vote <id> | withhold | <reason>``; a file that does not parse exits 2
before the database is read); no other stored vote's number is looked at.
``new vote`` is a vote of the minutes that lies inside the stored block of a
``tally corrected`` vote and that no stored row holds. A vote of the minutes
no stored row holds anywhere else is listed ``not stored, outside any stored
block`` and never written. A meeting with a stored vote ``not found in the
minutes`` is listed whole and not written. ``not on the roster`` names the
names read that are no member's on the meeting's day: each is counted and
gets no member row. The totals count every meeting read, a meeting not
written included.

The links of a ``tally corrected`` vote, whose stored text spanned several
votes, are looked at with the vote as it will be stored. A manual link and an
inactive link are counted and never touched. Of the active ones, ``kept``
are those the matcher would make again: for a consent vote its consent
links, for any other vote the link to the item the first answering tier of
the matcher names. The rest are ``to deactivate``, each named with its item
and the method that made it; a link is hidden, never deleted, and none is
written. No other vote's links are looked at. ``next match`` is printed for
a ``tally corrected`` vote left with no active link and for a new vote, the
votes the worker's next daily matching takes up: ``none``, ``consent block``
(the consent matcher's, not predicted further), or the item and the method;
``a link that stays hidden`` when the vote already holds a hidden link to
that item, which the matcher never sets active again.

A meeting may hold another meeting's minutes: the city's link for it serves
another day's file, and its stored votes are then word for word the other
meeting's. Two meetings of different days that share a stored vote's text
are neither of them read, since the command cannot tell whose the minutes
are:

    2019-01-22 clip 1152: shares its minutes with clip 1219 (2019-10-22), 5 of 5 votes word for word
    2019-10-22 clip 1219: shares its minutes with clip 1152 (2019-01-22), 5 of 5 votes word for word

(a meeting that shares with several names each, joined by ``and``) until the
operator names the one that holds the wrong minutes with
``--not-its-minutes N`` (which may be repeated). That meeting is then

    2019-10-22 clip 1219: named as not its minutes

and is never read, whatever the cache holds for it, and the other is read as
any meeting. With no ``--clip``, each named clip is listed, and each meeting
that holds a vote of a named clip word for word is read beside the detected
ones. Two clips of one day that share votes hold that day's minutes, both of
them: both are read, and the line of each says so after its state:

    2014-09-23 clip 794: minutes read, same day as clip 795, 12 of 12 votes word for word

A clip named that the city holds no meeting for exits 2.

``--out FILE`` also saves the listing; ``--passages FILE``
saves one JSON object per line for each vote printed but the ``text
corrected`` and the ``not stored`` ones, for a person to read: the tally as
the minutes print it (``tally_text``), the last 400 characters of the vote's
own passage (``motion``), its heading numbers, the names read, how many
``Ayes:`` labels the stored block held (``spanned``), its links with the
verdict on each (``links``, null for a vote whose links are not looked at)
and its ``next_match``.

``apply`` reads what ``dry-run`` reads, prints the same listing, and writes.
It wants ``--save FILE`` (exit 2 without it): before its first write it saves
there, as JSON, every row it is about to change (the corrected votes' rows,
their member rows and their links), and it refuses a file that exists (exit
1, nothing written). It writes one meeting per transaction, in at most five
statements, each corrected row only while it still holds the text the
listing was read from, and prints in place of ``nothing written``:

    rows saved to <file>
    inserted vote <id> after vote <after_id> clip <clip> external_id <clip>-vote-<n>
    clip <clip>: corrected=<n> added=<n> links deactivated=<n>
    meetings written=<n> votes corrected=<n> votes added=<n> links deactivated=<n>

one ``inserted`` line for each vote added and one ``clip`` line for each
meeting, as soon as that meeting is written; ``corrected`` counts the rows
the first statement changed, and ``meetings written`` the meetings in which
it changed one. A stored vote keeps its id; a vote added takes the next
``<clip>-vote-<n>`` above every vote of the meeting. ``--out FILE`` saves the
listing and these lines, the inserted ids among them, which are what an undo
deletes. When the listing holds no corrected and no new vote, nothing is
written, no save file included, and the last line is ``nothing to do``: a
second run prints that.

``remove --clip N`` lists the first-writer minutes votes of a meeting that
holds another meeting's minutes, and writes nothing:

    vote 3688 = vote 4055 of clip 1152 (2019-01-22); member rows <n>; links <n> (active <n>, manual <n>)
    votes=<n> all word for word those of clip 1152
    nothing written

It is refused, with exit 1, unless every such vote is word for word a vote
of one other meeting of the city, and when a person made any of their links.
A vote no other meeting holds is printed ``vote <id>: no vote of another
meeting holds its text; ...``, the totals line is then ``votes=<n>``, and
each reason has a line before ``nothing written``:

    refused: not word for word a vote of another meeting: vote <id>, vote <id>
    refused: word for word votes of more than one other meeting: clip <c>, clip <c>
    refused: a manual link: vote <id>

With ``--apply --save FILE`` (``--apply`` without ``--save`` exits 2) it
saves the votes' rows, their member rows and their links to the file as JSON
(a file that exists is refused, exit 1, nothing removed), deletes the votes
in one statement, and prints in place of ``nothing written``:

    rows saved to <file>
    removed=<n>

The member rows and links go with the votes; nothing else of the meeting is
touched, and ingest does not read its minutes again. A meeting with no such
vote prints ``votes=0, no first-writer minutes vote to remove`` and then
``nothing written`` or ``removed=0``: a second run prints that. It is run
before ``apply``: the re-read changes the text of the other meeting's
votes, and the removal is then refused.

``passages`` is the backfill of each stored minutes vote's own passage (plan
`birmingham-vote-passages`, M3): for the city's archived meetings of
``--year Y`` (which may be repeated) or of ``--clip N`` (which may be
repeated; one or the other), it reads the database in one transaction
declared read-only, then the cached minutes, pairs each stored vote of a
meeting with the vote its minutes print as the pilot paired them (by its
text, by the first reading, or not found), and reads for the paired the nine
columns ``passage``, ``passage_start``, ``passage_end``, ``caption``,
``motion_text``, ``declared_text``, ``vote_role``, ``unit_vote_id`` and
``passage_reader`` (``docket.analysis.vote_passage.passage_columns``, the
reading the daily ingest stores too). It prints one line per year, then one
stop line for each measure of a year more than 2 points outside the pilot's
(paired 99.8% of the votes of the meetings read, a declaration read for
99.8% of the paired, role ``unknown`` for 0.4%), then the totals as ``all``,
the meetings not read and the roles:

    year=2010 meetings=53 read=52 votes=405 paired=404 to write=404 same=0 number=71.2% opens=58.0% motion-only=39.5% declared=99.8% unknown=0.5% median=2310 p90=6180 max=91200 bytes=1.1MB
    STOP: 2010 unknown outside the pilot's range by more than 2 points
    all meetings=53 read=52 votes=405 paired=404 to write=404 same=0 number=71.2% opens=58.0% motion-only=39.5% declared=99.8% unknown=0.5% median=2310 p90=6180 max=91200 bytes=1.1MB
    not read: no cached text=1 no minutes link=0 shares its minutes=0 reader disagrees=0; stored votes not read=8 not found=1 units whose opening vote is not paired=0
    roles: adoption=224 unanimous_consent=84 amend=11 substitute=0 defer=11 reconsider=0 consent_block=31 procedural=1 unknown=5
    nothing written

``votes`` are the stored minutes votes of the meetings read (a meeting with
no cached text, with no minutes link, or whose votes a meeting of another
day holds word for word is listed and not read); ``to write`` the paired
votes whose rows do not hold the nine values, ``same`` those that do;
``number``, ``opens``, ``motion-only``, ``declared`` and ``unknown`` are
shares of the paired (a heading or named number read; the vote opened a
document; it opened none and is not procedural; a declaration read; the
role); ``median``, ``p90`` and ``max`` are the passages' lengths in
characters and ``bytes`` the stored text, the consent block's capped. A
paired vote whose opening vote is not paired gets no unit and is counted.
``--out FILE`` saves the plan as JSON (one entry per meeting and per stored
vote, the nine values among them) and ``--figures FILE`` the lines printed.
Without ``--apply`` the last line is ``nothing written``. With ``--apply
--save FILE --expect N`` it refuses, nothing written, a save file that
exists (exit 2, before the database is read) and an ``N`` that is not the
plan's ``to write`` (exit 3); otherwise it saves the nine columns of every
row it will write to the file as JSON, then writes one meeting per
transaction in one UPDATE, each row only while its ``raw_text`` still
hashes as the plan read it and ``minutes_reader`` is still NULL, rolls a
meeting back whole when the statement changes another count of rows than
planned, and ends:

    refused clip 1152: 9 planned, 8 still as the plan read them; rolled back
    written=404 refused=9 saved=/path/saved-2010.json

(exit 3 when a meeting was refused, else 0). A second run finds ``to
write=0 same=404`` and ends ``nothing written`` with no save file. An
unknown city exits 1; a clip the city holds no archived meeting for, or
``--year`` and ``--clip`` together or neither, exits 2.

    python scripts/reread_minutes_votes.py detect --city birmingham --out detect.txt
    python scripts/reread_minutes_votes.py texts --cache DIR
    python scripts/reread_minutes_votes.py fetch --city birmingham --cache DIR
    python scripts/reread_minutes_votes.py dry-run --city birmingham --cache DIR --withhold FILE --out dry-run.txt --passages passages.jsonl
    python scripts/reread_minutes_votes.py apply --city birmingham --cache DIR --withhold FILE --save saved.json --out apply.txt
    python scripts/reread_minutes_votes.py remove --city birmingham --clip 1219
    python scripts/reread_minutes_votes.py remove --city birmingham --clip 1219 --apply --save removed.json
    python scripts/reread_minutes_votes.py passages --city birmingham --cache DIR --year 2010 --out plan-2010.json --figures figures-2010.txt
    python scripts/reread_minutes_votes.py passages --city birmingham --cache DIR --year 2010 --apply --save saved-2010.json --expect 404

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). Never on the worker. Plan
`birmingham-votes-end-at-their-own-tally`, M2 to M5; plan `birmingham-vote-passages`, M3.
"""

import argparse
import json
import sys
from pathlib import Path

from docket.services import minutes_reread as reread
from docket.services.vote_number_recovery import MIN_DELAY, SKIP_NO_TEXT, read_withheld


def _tally(counts) -> str:
    return "-".join(str(n) for n in counts)


def detect_listing(found: dict) -> list[str]:
    counts = found["counts"]
    lines = [
        f"city={found['slug']} votes read={counts['votes_read']}",
        f"stored tally is not its own text's={counts['suspect']} "
        f"(no Nays line of its own={counts['no_nays_of_its_own']})",
        f"cannot tell, no context in the stored text={counts['cannot_tell']}",
        f"meetings={counts['meetings']}",
    ]
    for vote in found["votes"]:
        reads = ("its own Ayes line has no Nays line of its own" if vote["read"] is None
                 else f"its own tally reads {_tally(vote['read'])}")
        lines.append(
            f"vote {vote['id']} {vote['meeting_date']} clip {vote['clip']}: "
            f"stored {_tally(vote['stored'])}, {reads}"
        )
    return lines


def _kinds(row: dict) -> str:
    return (f"same={row['same']} tally differs={row['tally_differs']} text only={row['text_only']} "
            f"no longer read={row['no_longer_read']} added={row['added']}")


def texts_listing(compared: dict) -> list[str]:
    counts = compared["counts"]
    lines = [
        f"clip {row['clip']}: first reading={row['first']} tally rule={row['new']} {_kinds(row)}"
        for row in compared["texts"]
        if row["same"] != row["first"] or row["added"]
    ]
    lines += [
        f"texts={counts['texts']} first reading={counts['first']} tally rule={counts['new']}",
        _kinds(counts),
        f"votes of one tally whose empty Nays line was followed by words={counts['empty_nays']}",
        f"other block-pattern votes of one tally read differently={counts['other_block']}",
        f"texts with an added vote and no tally that differs={counts['added_and_no_tally_differs']}",
    ]
    return lines


def fetch_listing(rows: list[dict]) -> list[str]:
    lines = []
    for row in rows:
        status = row["status"] if row["status"] != "skipped" else f"skipped: {row['reason']}"
        lines.append(f"{row['meeting_date']} clip {row['clip']} {status}")
    tally = {status: sum(1 for row in rows if row["status"] == status)
             for status in ("fetched", "cached", "skipped")}
    no_text = sum(1 for row in rows if row["status"] == "skipped" and row["reason"] == SKIP_NO_TEXT)
    if no_text:
        lines.append(f"skipped for no PDF with text={no_text}; --retry-skipped asks the city for these again")
    lines.append(f"meetings={len(rows)} fetched={tally['fetched']} cached={tally['cached']} skipped={tally['skipped']}")
    return lines


def _counted(counts) -> str:
    return f"{_tally(counts[:3])} {counts[3]}"


def _number_part(vote: dict) -> str:
    """`number <old> -> <new>` for a stored vote, `number <new>` for a new one, with why it is NULL."""
    new = vote["number_new"] or "NULL"
    if vote["number_note"] == reread.WITHHELD:
        new += f", {vote['number_note']}"
    elif vote["number_note"]:
        new += f" ({vote['number_note']})"
    if vote["id"] is None:
        return f"number {new}"
    return f"number {vote['number_old'] or 'NULL'} -> {new}"


def _links_part(links: list[dict]) -> str:
    """`links kept <n>, to deactivate <n> (item <id> by <method>, ...)`, and the manual and inactive ones if any."""
    def of(verdict: str) -> list[dict]:
        return [link for link in links if link["verdict"] == verdict]

    hide = of(reread.TO_DEACTIVATE)
    part = f"links kept {len(of(reread.KEPT))}, to deactivate {len(hide)}"
    if hide:
        part += " (" + ", ".join(
            f"item {link['item_id']} by {link['match_method'] or 'no method'}" for link in hide) + ")"
    for verdict in (reread.MANUAL, reread.INACTIVE):
        if of(verdict):
            part += f", {verdict} {len(of(verdict))}"
    return part


def _next_match_part(next_match) -> str:
    if isinstance(next_match, str):
        return f"next match {next_match}"
    part = f"next match item {next_match['item_id']} by {next_match['method']}"
    return part + (", a link that stays hidden" if next_match["stays_hidden"] else "")


def _vote_line(vote: dict) -> str:
    kind = vote["kind"]
    if kind == reread.NOT_STORED:
        where = "before every stored vote" if vote["after_id"] is None else f"after vote {vote['after_id']}"
        return f"{kind}: {where}, {_counted(vote['read'])}"
    if kind == reread.NEW:
        line = f"new vote after vote {vote['after_id']}: {_counted(vote['read'])}; {_number_part(vote)}"
    elif kind == reread.LEFT_ALONE:
        return f"vote {vote['id']}: {kind}, {vote['reason']}"
    elif kind == reread.TEXT_CORRECTED:
        return f"vote {vote['id']}: {kind}"
    else:
        line = f"vote {vote['id']}: {kind} {_counted(vote['stored'])} -> {_counted(vote['read'])}"
        if kind == reread.TALLY_CORRECTED:
            line += f"; {_number_part(vote)}; {_links_part(vote['links'])}"
    if vote["next_match"] is not None:
        line += f"; {_next_match_part(vote['next_match'])}"
    if vote["unresolved"]:
        line += f"; not on the roster: {', '.join(vote['unresolved'])}"
    return line


def reread_listing(plan: dict) -> list[str]:
    counts = plan["counts"]
    lines = [
        f"city={plan['slug']} meetings={counts['meetings']}",
        f"minutes read={counts['minutes_read']} not fetched={counts['not_fetched']} "
        f"not read={counts['not_read']} no minutes link={counts['no_minutes_link']} "
        f"shares its minutes={counts['shares_its_minutes']} "
        f"named as not its minutes={counts['named_as_not_its_minutes']}",
        f"stored votes={counts['stored_votes']} unchanged={counts['unchanged']} "
        f"tally corrected={counts['tally_corrected']} count corrected={counts['count_corrected']} "
        f"text corrected={counts['text_corrected']} new votes={counts['new']}",
        f"left alone={counts['left_alone']} (no Nays line of its own={counts['no_nays_of_its_own']}, "
        f"already stored as another vote={counts['already_stored']}, "
        f"not found in the minutes={counts['not_found']})",
        f"not stored, outside any stored block={counts['not_stored']}",
        f"meetings not written, a stored vote was not found={counts['meetings_not_written']}",
        f"numbers of tally-corrected votes: kept={counts['number_kept']} changed={counts['number_changed']} "
        f"set to NULL={counts['number_set_to_null']} set from NULL={counts['number_set_from_null']} "
        f"withheld by a written ruling={counts['number_withheld']}",
        f"links of tally-corrected votes: kept={counts['links_kept']} "
        f"to deactivate={counts['links_to_deactivate']} manual={counts['links_manual']} "
        f"inactive={counts['links_inactive']}",
    ]
    for meeting in plan["meetings"]:
        same_day = "".join(
            f", same day as clip {twin['clip']}, {twin['shared']} of {twin['of']} votes word for word"
            for twin in meeting["twins"] if twin["same_day"])
        lines.append(f"{meeting['meeting_date']} clip {meeting['clip']}: {meeting['state']}{same_day}")
        lines += [_vote_line(vote) for vote in meeting["votes"] if vote["kind"] != reread.UNCHANGED]
    return lines


def _four(counts) -> dict | None:
    if counts is None:
        return None
    return dict(zip(("ayes", "nays", "abstentions", "result"), counts))


def reread_passages(plan: dict) -> list[str]:
    """One JSON object for each vote a person reads: corrected in its tally or counts, new, or left alone."""
    kinds = (reread.TALLY_CORRECTED, reread.COUNT_CORRECTED, reread.NEW, reread.LEFT_ALONE)
    return [
        json.dumps({
            "id": vote["id"],
            "after_id": vote["after_id"],
            "clip": vote["clip"],
            "meeting_date": str(vote["meeting_date"]),
            "kind": vote["kind"],
            "reason": vote["reason"],
            "stored": _four(vote["stored"]),
            "read": _four(vote["read"]),
            "ayes": vote["ayes"],
            "nays": vote["nays"],
            "abstentions": vote["abstentions"],
            "tally_text": vote["tally_text"],
            "motion": vote["motion"],
            "headings": vote["headings"],
            "number_old": vote["number_old"],
            "number_new": vote["number_new"],
            "number_note": vote["number_note"],
            "spanned": vote["spanned"],
            "unresolved": vote["unresolved"],
            "absent_unresolved": vote["absent_unresolved"],
            "links": vote["links"],
            "next_match": vote["next_match"],
        })
        for meeting in plan["meetings"] for vote in meeting["votes"] if vote["kind"] in kinds
    ]


def removal_listing(plan: dict) -> list[str]:
    lines = []
    for vote in plan["votes"]:
        twin = vote["twin"]
        held = (f"vote {vote['id']} = vote {twin['id']} of clip {twin['clip']} ({twin['meeting_date']})" if twin
                else f"vote {vote['id']}: no vote of another meeting holds its text")
        lines.append(f"{held}; member rows {vote['member_rows']}; links {vote['links']} "
                     f"(active {vote['links_active']}, manual {vote['links_manual']})")
    if not plan["votes"]:
        lines.append("votes=0, no first-writer minutes vote to remove")
    elif plan["twin"]:
        lines.append(f"votes={len(plan['votes'])} all word for word those of clip {plan['twin']['clip']}")
    else:
        lines.append(f"votes={len(plan['votes'])}")
    lines += [f"refused: {reason}" for reason in plan["refused"]]
    return lines


def _share(value) -> str:
    return "n/a" if value is None else f"{value:.1f}%"


def _size(count: int) -> str:
    return f"{count / 1_000_000:.1f}MB" if count >= 100_000 else f"{count / 1_000:.0f}KB"


def _passage_line(head: str, counts: dict) -> str:
    shares = counts["shares"]
    lengths = " ".join(f"{key}={'n/a' if counts[key] is None else counts[key]}" for key in ("median", "p90", "max"))
    return (f"{head} meetings={counts['meetings']} read={counts['read']} votes={counts['votes']} "
            f"paired={counts['paired']} to write={counts['to_write']} same={counts['same']} "
            f"number={_share(shares['number'])} opens={_share(shares['opens'])} "
            f"motion-only={_share(shares['motion_only'])} declared={_share(shares['declared'])} "
            f"unknown={_share(shares['unknown'])} {lengths} bytes={_size(counts['bytes'])}")


def passage_figures(plan: dict) -> list[str]:
    """The per-year lines, the stop lines, the totals, what was not read, and the roles."""
    lines = [_passage_line(f"year={year}", counts) for year, counts in plan["years"].items()]
    lines += [f"STOP: {year} {measure} outside the pilot's range by more than {reread.STOP_POINTS:g} points"
              for year, counts in plan["years"].items() for measure in counts["stop"]]
    counts = plan["counts"]
    lines.append(_passage_line("all", counts))
    lines.append(f"not read: no cached text={counts['no_cached_text']} no minutes link={counts['no_minutes_link']} "
                 f"shares its minutes={counts['shares_its_minutes']} reader disagrees={counts['reader_disagrees']}; "
                 f"stored votes not read={counts['votes_not_read']} not found={counts['not_found']} "
                 f"units whose opening vote is not paired={counts['units_unpaired']}")
    lines.append("roles: " + " ".join(f"{role}={count}" for role, count in counts["roles"].items()))
    return lines


def _detect(args) -> int:
    text = "\n".join(detect_listing(reread.detect(args.city)))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")
    return 0


def _texts(args) -> int:
    print("\n".join(texts_listing(reread.compare_texts(args.cache))))
    return 0


def _fetch(args) -> int:
    rows = reread.fetch(args.city, args.cache, args.clip, not_its_minutes=set(args.not_its_minutes or ()),
                        delay=args.delay, retry_skipped=args.retry_skipped)
    print("\n".join(fetch_listing(rows)))
    return 0


def _dry_run(args) -> int:
    # The rulings are read first: a file that does not parse stops the run before the database is read.
    withheld = read_withheld(args.withhold) if args.withhold is not None else None
    plan = reread.plan_reread(args.city, args.cache, args.clip, withheld, set(args.not_its_minutes or ()))
    text = "\n".join(reread_listing(plan))
    print(text)
    if args.out is not None:
        args.out.write_text(text + "\n")
    if args.passages is not None:
        args.passages.write_text("".join(row + "\n" for row in reread_passages(plan)))
    print("nothing written")
    return 0


def _apply(args) -> int:
    withheld = read_withheld(args.withhold) if args.withhold is not None else None
    plan = reread.plan_reread(args.city, args.cache, args.clip, withheld, set(args.not_its_minutes or ()))
    lines: list[str] = []

    def say(line: str) -> None:
        print(line)
        lines.append(line)

    def written(meeting: dict) -> None:
        # Printed as soon as the meeting is written: the inserted ids are what an undo deletes.
        if not lines or not lines[-1].startswith(("inserted vote ", "clip ")):
            say(f"rows saved to {args.save}")
        for vote in meeting["inserted"]:
            say(f"inserted vote {vote['id']} after vote {vote['after_id']} clip {meeting['clip']} "
                f"external_id {vote['external_id']}")
        say(f"clip {meeting['clip']}: corrected={meeting['corrected']} added={meeting['added']} "
            f"links deactivated={meeting['links_deactivated']}")

    for line in reread_listing(plan):
        say(line)
    try:
        result = reread.apply_reread(args.city, plan, args.save, report=written)
        if result["nothing_to_do"]:
            say("nothing to do")
        else:
            counts = result["counts"]
            say(f"meetings written={counts['meetings_written']} votes corrected={counts['corrected']} "
                f"votes added={counts['added']} links deactivated={counts['links_deactivated']}")
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        # Kept whatever happens: a run stopped part way has printed the ids it inserted.
        if args.out is not None:
            args.out.write_text("".join(line + "\n" for line in lines))
    return 0


def _remove(args) -> int:
    plan = reread.plan_removal(args.city, args.clip)
    print("\n".join(removal_listing(plan)))
    if plan["refused"]:
        print("nothing written")
        return 1
    if not args.apply:
        print("nothing written")
        return 0
    try:
        removed = reread.apply_removal(args.city, args.clip, args.save)
    except (FileExistsError, reread.RemovalRefused) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if plan["votes"]:
        print(f"rows saved to {args.save}")
    print(f"removed={removed}")
    return 0


def _passages(args) -> int:
    if args.save is not None and args.save.exists():
        print(f"{args.save} exists and is not written over; name a save file that does not exist", file=sys.stderr)
        return 2
    try:
        plan = reread.plan_passages(args.city, args.cache, clips=args.clip, years=args.year)
    except reread.UnknownCity as exc:
        print(str(exc), file=sys.stderr)
        return 1
    lines: list[str] = []

    def say(line: str) -> None:
        print(line)
        lines.append(line)

    for line in passage_figures(plan):
        say(line)
    if args.out is not None:
        with open(args.out, "w") as handle:
            json.dump(plan, handle, default=str, indent=1)
            handle.write("\n")
    try:
        if not args.apply:
            say("nothing written")
            return 0
        try:
            result = reread.apply_passages(args.city, plan, args.save, expect=args.expect)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 3
        for meeting in result["meetings"]:
            if meeting["refused"]:
                say(f"refused clip {meeting['clip']}: {meeting['planned']} planned, {meeting['changed']} still as the "
                    "plan read them; rolled back")
        if result["nothing_to_do"]:
            say("nothing written")
            return 0
        counts = result["counts"]
        say(f"written={counts['written']} refused={counts['refused']} saved={result['save_path']}")
        return 3 if counts["refused"] else 0
    finally:
        # Kept whatever happens: the figures and the last line, as printed.
        if args.figures is not None:
            args.figures.write_text("".join(line + "\n" for line in lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    detect = commands.add_parser(
        "detect", help="name the stored votes whose tally is not their own stored text's; writes nothing")
    detect.add_argument("--city", required=True, help="municipality slug")
    detect.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    texts = commands.add_parser(
        "texts", help="compare the reading as it was with the tally rule on saved minutes texts; no database")
    texts.add_argument("--cache", required=True, type=Path, metavar="DIR",
                       help="the directory the minutes texts are kept in")

    def reading(name: str, help_text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--city", required=True, help="municipality slug")
        sub.add_argument("--cache", required=True, type=Path, metavar="DIR",
                         help="the directory the minutes texts are kept in")
        sub.add_argument("--clip", action="append", default=None, metavar="N",
                         help="read this meeting; may be repeated (default: the meetings detect names)")
        sub.add_argument("--not-its-minutes", action="append", default=None, metavar="N",
                         help="this clip's link serves another meeting's minutes: never read it; may be repeated")
        return sub

    fetch = reading("fetch", "ask the city for the minutes that are not in the cache; writes no row")
    fetch.add_argument("--delay", type=float, default=MIN_DELAY, metavar="SECONDS",
                       help="seconds between requests (default and least: 2.0)")
    fetch.add_argument("--retry-skipped", action="store_true",
                       help="ask again for the meetings recorded as skipped")
    dry_run = reading("dry-run", "print each stored vote against the votes the minutes print; writes nothing")
    dry_run.add_argument("--withhold", type=Path, default=None, metavar="FILE",
                         help="written rulings that hold a vote's number back")
    dry_run.add_argument("--out", type=Path, default=None, metavar="FILE", help="also save the listing to this file")
    dry_run.add_argument("--passages", type=Path, default=None, metavar="FILE",
                         help="save one JSON object per corrected, new or left-alone vote, for a person to read")
    apply = reading("apply", "write what dry-run lists: the rows saved first, one meeting per transaction")
    apply.add_argument("--withhold", type=Path, default=None, metavar="FILE",
                       help="written rulings that hold a vote's number back")
    apply.add_argument("--save", required=True, type=Path, metavar="FILE",
                       help="save here, before the first write, every row about to change; must not exist")
    apply.add_argument("--out", type=Path, default=None, metavar="FILE",
                       help="also save the listing and the lines of the write to this file")
    remove = commands.add_parser(
        "remove", help="list a meeting's votes that are word for word another meeting's; --apply removes them")
    remove.add_argument("--city", required=True, help="municipality slug")
    remove.add_argument("--clip", required=True, metavar="N", help="the meeting that holds another meeting's minutes")
    remove.add_argument("--apply", action="store_true",
                        help="remove the votes (default: list them and write nothing)")
    remove.add_argument("--save", type=Path, default=None, metavar="FILE",
                        help="with --apply: save here, before the removal, every row removed; must not exist")
    passages = commands.add_parser(
        "passages", help="read each stored minutes vote's own passage, motion, declaration, role and unit from the "
                         "cached minutes and print the figures per year; --apply writes the nine columns")
    passages.add_argument("--city", required=True, help="municipality slug")
    passages.add_argument("--cache", required=True, type=Path, metavar="DIR",
                          help="the directory the minutes texts are kept in")
    passages.add_argument("--year", action="append", type=int, default=None, metavar="Y",
                          help="the meetings of this year; may be repeated (or --clip)")
    passages.add_argument("--clip", action="append", default=None, metavar="N",
                          help="this meeting; may be repeated (or --year)")
    passages.add_argument("--out", type=Path, default=None, metavar="FILE", help="save the plan as JSON to this file")
    passages.add_argument("--figures", type=Path, default=None, metavar="FILE",
                          help="save the lines printed to this file")
    passages.add_argument("--apply", action="store_true",
                          help="write the nine columns of every paired vote not yet holding them (default: print and write nothing)")
    passages.add_argument("--save", type=Path, default=None, metavar="FILE",
                          help="with --apply: save here, before the first write, the nine columns of every row about to change; must not exist")
    passages.add_argument("--expect", type=int, default=None, metavar="N",
                          help="with --apply: the dry run's `to write` count; any other count is refused")
    args = parser.parse_args(argv)
    if args.command == "remove" and args.apply and args.save is None:
        parser.error("remove --apply wants --save FILE")
    if args.command == "passages":
        if bool(args.year) == bool(args.clip):
            parser.error("passages wants --year Y (may be repeated) or --clip N (may be repeated), not both and not neither")
        if args.apply and (args.save is None or args.expect is None):
            parser.error("passages --apply wants --save FILE and --expect N")
        if not args.apply and (args.save is not None or args.expect is not None):
            parser.error("--save and --expect go with --apply")

    run = {"detect": _detect, "texts": _texts, "fetch": _fetch, "dry-run": _dry_run,
           "apply": _apply, "remove": _remove, "passages": _passages}[args.command]
    try:
        return run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
