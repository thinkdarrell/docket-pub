"""List the waiting minutes votes of Birmingham meetings before 2024, ids only.

Plan `birmingham-item-text-2008-2023`, M0; the second file statement P3 of
the plan speaks of. For the directing session to run read-only on production:

    PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python \\
        docs/research/2026-12-30-item-text-2008-2023/m0-scripts/waiting_votes_listing.py \\
        > "$RUN/out/p3-waiting-votes-listing.tsv"

The database is `--database-url`, or `DATABASE_URL`. The script only SELECTs,
and it makes the session read-only itself (`set_session(readonly=True)`, and
`SET TRANSACTION READ ONLY` as the transaction's first statement) whether or
not `PGOPTIONS` is set; the first line it prints is what the server answers
for `transaction_read_only`, and it stops if that is not `on`.

A waiting vote is one the daily matcher reads (`_match_substantive` and
`_match_consent_block` of `docket.analysis.vote_matcher`): source
`minutes_text`, no `minutes_reader`, no `no_item_reason`, no active link.

It prints no text of any vote or item. One tab-separated line per vote:

    vote_id  meeting_id  clip  meeting_date  class  consent_phrase  hidden_links
    hidden_reasons  meeting_items  consent_rows  consent_rows_not_heading  minutes_adopted

`class` is what `_classify_vote` answers (`consent_block` or `substantive`);
`consent_phrase` is `t` when the vote's `raw_text` and `match_context`
together hold one of `CONSENT_BLOCK_PHRASES` (the same test, stated apart);
`hidden_links` counts the vote's links that are not active and
`hidden_reasons` their `deactivated_reason`s (`none` for NULL), as
`reason:count` joined by commas; `meeting_items` counts the meeting's
`agenda_items` rows, `consent_rows` those with `is_consent` true, and
`consent_rows_not_heading` those of them `candidate_items` keeps, which are
the rows the consent path links a consent-block vote to. Lines that begin
with `#` are the header and, at the end, one summary line per year.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter, defaultdict

import psycopg2
import psycopg2.extras

from docket.analysis.minutes_parser import CONSENT_BLOCK_PHRASES
from docket.analysis.vote_matcher import _classify_vote, candidate_items

_VOTES = """
    SELECT v.id, v.meeting_id, m.external_id AS clip, m.meeting_date,
           (m.minutes_adopted_at IS NOT NULL) AS adopted, v.raw_text, v.match_context
      FROM votes v
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01'
       AND v.source = 'minutes_text' AND v.minutes_reader IS NULL AND v.no_item_reason IS NULL
       AND NOT EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)
     ORDER BY m.meeting_date, v.meeting_id, v.id
"""
_ITEMS = """
    SELECT id, meeting_id, title, COALESCE(description, '') AS description, is_consent
      FROM agenda_items WHERE meeting_id = ANY(%s)
"""
_HIDDEN = """
    SELECT vote_id, COALESCE(deactivated_reason, 'none') AS reason, count(*) AS n
      FROM vote_agenda_items WHERE vote_id = ANY(%s) AND NOT is_active GROUP BY 1, 2
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL"))
    args = parser.parse_args()
    if not args.database_url:
        print("no database: give --database-url or set DATABASE_URL", file=sys.stderr)
        return 2

    conn = psycopg2.connect(args.database_url)
    conn.set_session(readonly=True)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SHOW transaction_read_only")
            read_only = cur.fetchone()["transaction_read_only"]
            print(f"# transaction_read_only={read_only}")
            if read_only != "on":
                print("the transaction is not read-only; nothing read", file=sys.stderr)
                return 1
            cur.execute(_VOTES)
            votes = cur.fetchall()
            meeting_ids = sorted({v["meeting_id"] for v in votes})
            cur.execute(_ITEMS, (meeting_ids,))
            rows: dict[int, list] = defaultdict(list)
            for row in cur.fetchall():
                rows[row["meeting_id"]].append(row)
            cur.execute(_HIDDEN, ([v["id"] for v in votes],))
            hidden: dict[int, dict[str, int]] = defaultdict(dict)
            for link in cur.fetchall():
                hidden[link["vote_id"]][link["reason"]] = link["n"]
    finally:
        conn.rollback()
        conn.close()

    of_meeting = {}
    for meeting_id in meeting_ids:
        consent = [r for r in rows[meeting_id] if r["is_consent"]]
        of_meeting[meeting_id] = (len(rows[meeting_id]), len(consent), len(candidate_items(consent)))

    print("# vote_id\tmeeting_id\tclip\tmeeting_date\tclass\tconsent_phrase\thidden_links\thidden_reasons"
          "\tmeeting_items\tconsent_rows\tconsent_rows_not_heading\tminutes_adopted")
    by_year: dict[int, Counter] = defaultdict(Counter)
    for vote in votes:
        kind = _classify_vote(vote)
        text = ((vote["raw_text"] or "") + " " + (vote["match_context"] or "")).lower()
        phrase = any(p in text for p in CONSENT_BLOCK_PHRASES)
        reasons = hidden.get(vote["id"], {})
        items, consent, not_heading = of_meeting[vote["meeting_id"]]
        print("\t".join(str(x) for x in (
            vote["id"], vote["meeting_id"], vote["clip"], vote["meeting_date"], kind, "t" if phrase else "f",
            sum(reasons.values()), ",".join(f"{r}:{n}" for r, n in sorted(reasons.items())) or "-",
            items, consent, not_heading, "t" if vote["adopted"] else "f")))
        tally = by_year[vote["meeting_date"].year]
        tally["waiting"] += 1
        if kind == "consent_block":
            tally["consent_block"] += 1
            tally["consent_block, meeting holds no item"] += items == 0
            tally["consent_block, meeting holds a consent row that is not a heading"] += not_heading > 0
            tally["consent_block, holds a hidden link"] += bool(reasons)
    for year in sorted(by_year):
        tally = by_year[year]
        print(f"# {year}: waiting {tally['waiting']}; consent_block {tally['consent_block']}; "
              f"of them, meeting holds no item {tally['consent_block, meeting holds no item']}; "
              f"meeting holds a consent row that is not a heading "
              f"{tally['consent_block, meeting holds a consent row that is not a heading']}; "
              f"holds a hidden link {tally['consent_block, holds a hidden link']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
