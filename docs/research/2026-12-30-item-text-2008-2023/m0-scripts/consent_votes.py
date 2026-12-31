"""What the daily matcher's consent path would link, counted on a local copy.

Plan `birmingham-item-text-2008-2023`, M0. Read-only: the one transaction is
declared READ ONLY and only SELECTs. Prints counts, clip ids and nothing else:
no title, no description and no line of minutes is printed.

    DATABASE_URL=<a copy> venv/bin/python <this file> [--plan YEAR=FILE ...] [--undo-plan YEAR=FILE ...] [--inserted FILE ...]

For every year of the database's Birmingham meetings before 2024 it takes the
waiting votes (source `minutes_text`, no `minutes_reader`, no `no_item_reason`,
no active link: the votes `_match_consent_block` and `_match_substantive` of
`docket.analysis.vote_matcher` read) and runs the consent path's own rule on
them in memory, with the matcher's own helpers, against two states of the
meeting's rows:

  before: the rows as they stood before any apply, which is how production
          holds them. `--undo-plan YEAR=FILE` lays the `old` values of the
          plan made before the copy's apply over the stored rows; without it
          the rows as the copy holds them. The rows an apply inserted on the
          copy (the ids under `inserted` in each `--inserted FILE`, an
          `--applied` file of `scripts/match_agenda_text.py apply`) are left
          out.
  after, text only: the rows as they would stand after the agenda-text apply
          this plan makes by default, which inserts no item for a meeting
          with none. `--plan YEAR=FILE` lays the `new` values of a saved
          dry-run plan over the stored rows (for a year the copy holds as
          exported); without it the rows are taken as the copy holds them
          (for a year already applied on the copy). The inserted rows are
          left out.
  after, with inserted items: the same, and the rows `--insert-empty` gives
          a meeting: the rows the copy's apply inserted, and for a `--plan`
          year the `inserts` of the plan's planned meetings.

A link counts as written when `_upsert_link` would write it: the pair has no
link, or a link that is active and not manual. A pair whose link is hidden or
manual is refused, as in the matcher.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict

import psycopg2
import psycopg2.extras

from docket.analysis.vote_matcher import (
    _classify_vote,
    _named_callout_threshold,
    _significant_words,
    candidate_items,
)

_VOTES = """
    SELECT v.id, v.meeting_id, v.raw_text, v.match_context
      FROM votes v
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01'
       AND v.source = 'minutes_text' AND v.minutes_reader IS NULL AND v.no_item_reason IS NULL
       AND NOT EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)
     ORDER BY v.id
"""
_MEETINGS = """
    SELECT m.id, m.external_id, extract(year FROM m.meeting_date)::int AS year,
           (m.minutes_adopted_at IS NOT NULL) AS adopted, (m.minutes_url IS NOT NULL) AS has_minutes_url
      FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01'
"""
_ITEMS = """
    SELECT id, meeting_id, item_number, title, COALESCE(description, '') AS description, is_consent
      FROM agenda_items WHERE meeting_id = ANY(%s) ORDER BY id
"""
_LINKS = """
    SELECT vote_id, agenda_item_id, is_manual, is_active, deactivated_reason, match_method
      FROM vote_agenda_items WHERE vote_id = ANY(%s)
"""


def _plan_values(specs: list[str], side: str) -> tuple[dict[int, dict[int, dict]], dict[int, list[dict]]]:
    """(year -> row id -> the `old` or `new` values of each change of a saved plan's planned
    meetings, meeting id -> the plan's `inserts` as rows with ids below zero)."""
    out: dict[int, dict[int, dict]] = {}
    inserts: dict[int, list[dict]] = defaultdict(list)
    made = 0
    for spec in specs:
        year, _, path = spec.partition("=")
        values: dict[int, dict] = {}
        with open(path) as lines:
            for line in lines:
                entry = json.loads(line)
                if entry.get("kind") != "meeting" or entry.get("status") != "planned":
                    continue
                for change in entry.get("changes", []):
                    values[change["id"]] = change[side]
                for item in entry.get("inserts", []):
                    made -= 1
                    inserts[entry["meeting_id"]].append({
                        "id": made, "meeting_id": entry["meeting_id"], "item_number": item["item_number"],
                        "title": item["title"], "description": item["description"] or "",
                        "is_consent": item["is_consent"]})
        out[int(year)] = values
    return out, inserts


def _inserted_ids(paths: list[str]) -> set[int]:
    ids: set[int] = set()
    for path in paths:
        with open(path) as lines:
            for line in lines:
                ids.update(json.loads(line).get("inserted", []))
    return ids


def _overlay(rows: list[dict], values: dict[int, dict] | None) -> list[dict]:
    if not values:
        return rows
    laid = []
    for row in rows:
        new = values.get(row["id"])
        if new is not None:
            row = {**row, "title": new["title"], "description": new["description"] or "",
                   "is_consent": new["is_consent"]}
        laid.append(row)
    return laid


def _consent_links(vote: dict, consent_items: list[dict], links: dict) -> tuple[int, int, int]:
    """(named written, default written, refused) for one consent-block vote: `_match_consent_block`'s rule."""
    vote_text = ((vote.get("raw_text") or "") + " " + (vote.get("match_context") or "")).lower()
    if not vote_text.strip():
        return 0, 0, 0
    text_words = _significant_words(vote_text)
    named = default = refused = 0
    for item in consent_items:
        is_named = False
        number = item["item_number"] or ""
        if number and re.search(rf"\b(?:item|ITEM)\s+(?:no\.?\s*)?{re.escape(number)}\b", vote_text, re.IGNORECASE):
            is_named = True
        else:
            title_words = _significant_words(item["title"] or "")
            threshold = _named_callout_threshold(len(title_words))
            is_named = threshold is not None and len(title_words & text_words) >= threshold
        existing = links.get((vote["id"], item["id"]))
        if existing and (existing["is_manual"] or not existing["is_active"]):
            refused += 1
        elif is_named:
            named += 1
        else:
            default += 1
    return named, default, refused


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="append", default=[], metavar="YEAR=FILE")
    parser.add_argument("--undo-plan", action="append", default=[], metavar="YEAR=FILE")
    parser.add_argument("--inserted", action="append", default=[], metavar="FILE")
    args = parser.parse_args()
    after_values, plan_inserts = _plan_values(args.plan, "new")
    before_values, _ = _plan_values(args.undo_plan, "old")
    inserted = _inserted_ids(args.inserted)

    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SELECT current_database() AS name")
        name = cur.fetchone()["name"]
        cur.execute(_MEETINGS)
        meetings = {m["id"]: m for m in cur.fetchall()}
        cur.execute(_VOTES)
        votes = [dict(v) for v in cur.fetchall()]
        cur.execute(_ITEMS, (sorted({v["meeting_id"] for v in votes}),))
        items: dict[int, list[dict]] = defaultdict(list)
        for row in cur.fetchall():
            items[row["meeting_id"]].append(dict(row))
        cur.execute(_LINKS, ([v["id"] for v in votes],))
        links = {(l["vote_id"], l["agenda_item_id"]): l for l in cur.fetchall()}
    conn.close()

    hidden_by_vote: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for (vote_id, _), link in links.items():
        if not link["is_active"]:
            hidden_by_vote[vote_id][link["deactivated_reason"] or "none"] += 1

    print(f"database {name}; rows inserted by the copy's applies, from the --inserted files: {len(inserted)}")
    years = sorted({meetings[v["meeting_id"]]["year"] for v in votes})
    for year in years:
        of_year = [v for v in votes if meetings[v["meeting_id"]]["year"] == year]
        consent = [v for v in of_year if _classify_vote(v) == "consent_block"]
        after_src = f"plan new values ({len(after_values[year])} rows)" if year in after_values else "the copy as it stands"
        before_src = f"plan old values ({len(before_values[year])} rows)" if year in before_values else "the copy as it stands"
        print(f"\nyear {year}: waiting votes {len(of_year)}, of them consent_block {len(consent)}, "
              f"substantive {len(of_year) - len(consent)}; consent_block votes in {len({v['meeting_id'] for v in consent})} meetings")
        hidden = defaultdict(int)
        with_hidden = 0
        for v in consent:
            if hidden_by_vote.get(v["id"]):
                with_hidden += 1
                for reason, n in hidden_by_vote[v["id"]].items():
                    hidden[reason] += n
        print(f"  waiting consent_block votes holding a hidden link: {with_hidden}; "
              f"their hidden links by deactivated_reason: {dict(sorted(hidden.items()))}")
        for label, source, values, with_inserted in (
                ("before", before_src, before_values.get(year), False),
                ("after, text only", after_src, after_values.get(year), False),
                ("after, with inserted items", after_src, after_values.get(year), True)):
            with_rows = linked = named = default = refused = 0
            clips: dict[str, int] = defaultdict(int)
            adopted_meetings: set[int] = set()
            consent_rows_of: dict[int, list[dict]] = {}
            for v in consent:
                mid = v["meeting_id"]
                if mid not in consent_rows_of:
                    stored = items.get(mid, []) + (plan_inserts.get(mid, []) if year in after_values else [])
                    if not with_inserted:
                        stored = [r for r in stored if r["id"] > 0 and r["id"] not in inserted]
                    laid = _overlay(stored, values)
                    consent_rows_of[mid] = candidate_items([r for r in laid if r["is_consent"]])
                rows = consent_rows_of[mid]
                if not rows:
                    continue
                with_rows += 1
                n, d, r = _consent_links(v, rows, links)
                named += n
                default += d
                refused += r
                if n + d:
                    linked += 1
                    clips[str(meetings[mid]["external_id"])] += 1
                    if meetings[mid]["adopted"] and meetings[mid]["has_minutes_url"]:
                        adopted_meetings.add(mid)
            print(f"  {label} ({source}): votes whose meeting holds a consent row that is not a heading {with_rows}; "
                  f"votes the consent path would link {linked} in {len(clips)} meetings; links written {named + default} "
                  f"(consent_block_named {named}, consent_block_default {default}); pairs refused as hidden or manual {refused}; "
                  f"of those meetings, with minutes adopted and a minutes link (the re-parse would follow) {len(adopted_meetings)}")
            if clips:
                print(f"    clips (votes): {' '.join(f'{c}({n})' for c, n in sorted(clips.items(), key=lambda kv: int(kv[0])))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
