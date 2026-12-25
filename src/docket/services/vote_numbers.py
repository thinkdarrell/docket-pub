"""Correct the resolution number stored on a city's minutes votes.

A vote read from the minutes text before plan
`birmingham-items-match-city-documents`, M2, holds the last number cited
before its tally, which is often the number of the resolution it amends or the
number of the motion before. The vote's own number is the one on its heading
line (`docket.analysis.vote_resolution_extractor.own_number`).

`plan_corrections` reads every such vote of a city, computes the own number
from the stored `raw_text`, and returns what would change with the counts an
operator reads first; it writes nothing. `apply_corrections` writes a plan in
one statement and one transaction. No vote link is changed by either: the plan
counts the active links the matcher's number tier made for a vote whose number
changes, and says which of them the tier as it now stands would make again.

The stored `raw_text` is a window on the minutes (1,500 characters before the
vote), so a heading further back than the window is not in it. A stored text
that holds a tally before the vote's own holds the vote's whole passage, and
the rule is applied to it. A stored text that holds only the vote's own tally
and no heading line begins inside the passage and cannot show that the passage
has no heading: such a vote is left alone, whatever number it holds, and
counted apart (`window_cannot_tell_null`, `window_cannot_tell_numbered`). Its
number, when it holds one, was read from the whole minutes, by the parser at
ingest or by `docket.services.vote_number_recovery`.
"""

from __future__ import annotations

import psycopg2.extras

from docket.analysis.vote_matcher import _try_resolution_match
from docket.analysis.vote_resolution_extractor import own_number, tally_count
from docket.db import db


def _city_id(cur, slug: str) -> int:
    cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"no municipality with slug {slug!r}")
    return row["id"]


def plan_corrections(slug: str) -> dict:
    """Return the corrections the own-number rule would make to a city's stored votes.

    The votes read are the first writer's: `source = 'minutes_text'` and
    `minutes_reader IS NULL`. The result holds `slug`; `changes`, one
    `{"id", "old", "new"}` per vote whose number would change, in id order;
    `counts`; and `links`, the active `resolution_number` links of the votes in
    `changes`, as `still_found` and `not_found` lists of `{"vote_id", "item_id"}`.
    """
    counts = {
        "votes_read": 0,
        "unchanged": 0,
        "changed": 0,
        "set_null_whole_passage": 0,
        "set_from_null": 0,
        "no_tally": 0,
        "window_cannot_tell_null": 0,
        "window_cannot_tell_numbered": 0,
        "links_still_found": 0,
        "links_not_found": 0,
    }
    changes: list[dict] = []
    links: dict[str, list[dict]] = {"still_found": [], "not_found": []}
    changed_votes: dict[int, dict] = {}

    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city_id = _city_id(cur, slug)
        cur.execute(
            """SELECT v.id, v.meeting_id, v.resolution_number, v.raw_text
                 FROM votes v
                 JOIN meetings m ON m.id = v.meeting_id
                WHERE m.municipality_id = %s
                  AND v.source = 'minutes_text'
                  AND v.minutes_reader IS NULL
                ORDER BY v.id""",
            (city_id,),
        )
        for vote in cur.fetchall():
            counts["votes_read"] += 1
            tallies = tally_count(vote["raw_text"])
            if tallies == 0:
                counts["no_tally"] += 1
                continue
            old = vote["resolution_number"]
            new = own_number(vote["raw_text"])
            if tallies == 1 and new is None:
                counts["window_cannot_tell_null" if old is None else "window_cannot_tell_numbered"] += 1
                continue
            if new == old:
                counts["unchanged"] += 1
                continue
            if old is None:
                counts["set_from_null"] += 1
            elif new is None:
                counts["set_null_whole_passage"] += 1
            else:
                counts["changed"] += 1
            changes.append({"id": vote["id"], "old": old, "new": new})
            changed_votes[vote["id"]] = {**vote, "resolution_number": new}

        if changed_votes:
            cur.execute(
                """SELECT vai.vote_id, vai.agenda_item_id
                     FROM vote_agenda_items vai
                    WHERE vai.vote_id = ANY(%s)
                      AND vai.is_active
                      AND vai.match_method = 'resolution_number'
                    ORDER BY vai.vote_id, vai.agenda_item_id""",
                (list(changed_votes),),
            )
            linked = cur.fetchall()
            meeting_ids = sorted({changed_votes[link["vote_id"]]["meeting_id"] for link in linked})
            items_by_meeting: dict[int, list[dict]] = {}
            if meeting_ids:
                cur.execute(
                    """SELECT id, meeting_id, item_number, title, COALESCE(description, '') AS description
                         FROM agenda_items
                        WHERE meeting_id = ANY(%s)
                        ORDER BY id""",
                    (meeting_ids,),
                )
                for item in cur.fetchall():
                    items_by_meeting.setdefault(item["meeting_id"], []).append(item)
            for link in linked:
                vote = changed_votes[link["vote_id"]]
                found = _try_resolution_match(vote, items_by_meeting.get(vote["meeting_id"], []))
                kind = "still_found" if found and found[0] == link["agenda_item_id"] else "not_found"
                links[kind].append({"vote_id": link["vote_id"], "item_id": link["agenda_item_id"]})
                counts[f"links_{kind}"] += 1

    return {"slug": slug, "changes": changes, "counts": counts, "links": links}


def apply_corrections(slug: str, plan: dict) -> int:
    """Write a plan's numbers in one statement and return how many votes changed.

    A vote is written only while it still holds the number the plan read, so a
    row another hand changed since is left alone and a second apply of the
    same plan changes nothing; and only when it is a first-writer minutes vote
    of the city the plan was made for. No vote link is changed.
    """
    if plan.get("slug") != slug:
        raise ValueError(f"the plan was made for {plan.get('slug')!r}, not {slug!r}")
    changes = plan["changes"]
    if not changes:
        return 0
    with db() as conn, conn.cursor() as cur:
        values = ",".join(
            cur.mogrify("(%s::int, %s::text, %s::text)", (c["id"], c["old"], c["new"])).decode()
            for c in changes
        )
        cur.execute(
            f"""UPDATE votes v
                   SET resolution_number = x.new
                  FROM (VALUES {values}) AS x(id, old, new)
                 WHERE v.id = x.id
                   AND v.resolution_number IS NOT DISTINCT FROM x.old
                   AND v.source = 'minutes_text'
                   AND v.minutes_reader IS NULL
                   AND v.meeting_id IN (
                         SELECT m.id FROM meetings m
                           JOIN municipalities mu ON mu.id = m.municipality_id
                          WHERE mu.slug = %s)""",
            (slug,),
        )
        return cur.rowcount
