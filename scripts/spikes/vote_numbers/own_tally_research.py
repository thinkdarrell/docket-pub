"""Authoring research for plan `birmingham-votes-carry-printed-numbers`, revision of 2026-12-25.

Reads a city's first-writer minutes votes (read-only: it runs no write) and
the minutes texts a `recover_vote_numbers.py fetch` left in a cache, and
prints what the rules the revision adds would do, before any of them is code:

  1. where the vote's own tally lies in each stored text, by the stored context;
  2. what the stored-vote correction would change under the own-tally rule;
  3. what the recovery would give under the one-heading rule;
  4. how many numbered votes show more than one distinct heading.

The functions here are the prototype of `own_text`, `after_own_tally` and
`heading_numbers`; the plan's M6 and M7 write them in
`docket.analysis.vote_resolution_extractor`, and this file is not imported by
anything. Run with DATABASE_URL set and, against production,
PGOPTIONS='-c default_transaction_read_only=on':

    venv/bin/python scripts/spikes/vote_numbers/own_tally_research.py birmingham CACHE_DIR OLD_NUMBERS_FILE
"""
import collections
import os
import sys
from pathlib import Path

import psycopg2
import psycopg2.extras

from docket.analysis.minutes_parser import _contains_consent_phrase, parse_minutes
from docket.analysis.vote_resolution_extractor import (
    _HEADING_RE, _TALLY_RE, own_number, own_passage, tally_count)
from docket.services.vote_number_recovery import _find_vote, read_old_numbers


def _own_tallies(raw, context):
    """The tallies of `raw` at or after the end of the last occurrence of `context`, or None."""
    if not raw or not context:
        return None
    at = raw.rfind(context)
    if at < 0:
        return None
    return [m for m in _TALLY_RE.finditer(raw) if m.start() >= at + len(context)]


def own_text(raw, context):
    tallies = _own_tallies(raw, context)
    if not tallies or len(tallies) < 2:
        return raw or ""
    return raw[:tallies[1].start()]


def after_own_tally(raw, context):
    tallies = _own_tallies(raw, context)
    if not tallies:
        return ""
    return raw[tallies[0].start():]


def heading_numbers(passage):
    numbers = []
    for match in _HEADING_RE.finditer(passage or ""):
        if match.group("num") not in numbers:
            numbers.append(match.group("num"))
    return numbers


def main(slug, cache, old_file):
    cache = Path(cache)
    old = read_old_numbers(Path(old_file))
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SHOW transaction_read_only")
    print("transaction_read_only:", cur.fetchone()["transaction_read_only"])
    cur.execute(
        """SELECT v.id, v.external_id, v.resolution_number, v.raw_text, v.match_context,
                  v.meeting_id, m.meeting_date, m.external_id AS clip
             FROM votes v JOIN meetings m ON m.id = v.meeting_id
             JOIN municipalities mu ON mu.id = m.municipality_id
            WHERE mu.slug = %s AND v.source = 'minutes_text' AND v.minutes_reader IS NULL
            ORDER BY v.id""", (slug,))
    rows = cur.fetchall()
    print("votes read:", len(rows))

    placed = collections.Counter()
    counts = collections.Counter()
    lines, candidates, several = [], [], []
    for vote in rows:
        raw, context = vote["raw_text"] or "", vote["match_context"]
        tallies = _own_tallies(raw, context)
        placed["context not stored or not in the text" if tallies is None
               else "no tally after the context" if not tallies
               else "own tally is the last" if len(tallies) == 1
               else "a tally after the vote's own"] += 1
        text = own_text(raw, context)
        held, new = vote["resolution_number"], own_number(text)
        if held is not None:
            numbers = heading_numbers(own_passage(text))
            if len(numbers) > 1:
                several.append((vote["id"], _contains_consent_phrase(raw)))
        if tally_count(text) == 0:
            counts["no tally"] += 1
        elif tally_count(text) == 1 and new is None:
            if held is not None and held in heading_numbers(after_own_tally(raw, context)):
                counts["set to NULL, a heading after the vote"] += 1
                lines.append(f"vote {vote['id']}  {held} -> NULL  (a heading after the vote)")
            else:
                counts["left alone, holding " + ("NULL" if held is None else "a number")] += 1
                if held is None:
                    candidates.append(vote)
        elif new == held:
            counts["unchanged"] += 1
        else:
            kind = ("set from NULL" if held is None
                    else "set to NULL, whole passage read" if new is None else "changed")
            counts[kind] += 1
            lines.append(f"vote {vote['id']}  {held or 'NULL'} -> {new or 'NULL'}  ({kind})")
    print("1. the vote's own tally, by the stored context:")
    for key, n in sorted(placed.items()):
        print(f"   {key}={n}")
    print("2. the correction under the own-tally rule:")
    for key, n in sorted(counts.items()):
        print(f"   {key}={n}")
    for line in lines:
        print("   " + line)

    listed = [vote for vote in candidates if vote["id"] in old["numbers"]]
    print(f"3. recovery candidates={len(listed)} not in the old-numbers file={len(candidates) - len(listed)}")
    outcomes = collections.Counter()
    minutes, differs, withheld_multi = {}, [], []
    for vote in listed:
        path = cache / f"minutes-{vote['clip']}.txt"
        if not path.exists():
            outcomes["minutes not fetched"] += 1
            continue
        if vote["clip"] not in minutes:
            text = path.read_bytes().decode("utf-8")
            minutes[vote["clip"]] = (text, parse_minutes(text).votes)
        text, parsed = minutes[vote["clip"]]
        hit = _find_vote(parsed, vote)
        if hit is None:
            outcomes["vote not found in the text"] += 1
            continue
        end = text.find(hit.raw_text) + len(own_text(hit.raw_text, hit.context))
        numbers = heading_numbers(own_passage(text[:end]))
        if not numbers:
            outcomes["no heading in the passage"] += 1
        elif len(numbers) > 1:
            outcomes["more than one heading in the passage"] += 1
            withheld_multi.append(vote["id"])
        else:
            outcomes["recovered"] += 1
            if numbers[0] != hit.resolution_number:
                differs.append(vote["id"])
    for key, n in sorted(outcomes.items()):
        print(f"   {key}={n}")
    print("   more than one heading, ids:", withheld_multi)
    print("   recovered where the parser's number differs, ids:", differs)
    print(f"4. numbered votes whose own passage, as stored, shows more than one distinct heading={len(several)} "
          f"(with a consent phrase={sum(1 for _, consent in several if consent)})")


if __name__ == "__main__":
    main(*sys.argv[1:4])
