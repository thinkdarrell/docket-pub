"""Make the stored rows that are one agenda item into one row, and say where a retired address leads.

The clerk sometimes places two or more markers on the video for one agenda
item (the item is opened, set aside, taken up again), and each marker became
a stored row. `find_groups` finds such rows, `merge_group` moves what hangs
off all but one of them onto the survivor and deletes the rest, and
`get_redirect` says which row survived a retired one, so the route can answer
301 for a saved link.

Which rows are one item, by a rule on stored data alone. Among the items of a
city's archived council meetings (an all-digit `external_id`, type `council`),
rows of one meeting whose titles begin with a marker of the same number
(`docket.analysis.agenda_match.leading_marker`) are one item when their
descriptions are both present and equal, or both absent and the text after
the marker's line is the same once reduced to lower-case letters and digits.
(A one-line title has no line after the marker's; what follows the marker on
that line is its text.) Rows of one number that do not agree are listed as
`same number, different text` and never merged. A row with no marker is never
grouped.

Which row survives. The only withdrawn row of the group, a row being withdrawn
when its status is `withdrawn` or its title is one
`docket.ai.wave0.is_withdrawn_or_deferred` accepts; otherwise the row with the
earliest video time; otherwise the lowest id. Withdrawal is the item's
outcome; otherwise the video link should open where the council first takes
the item up.

`merge_group` is one transaction and each statement names its ids. The
survivor's own title, text, status, AI lines, video time and chapter id are
not changed. The retired row and every dependent that could not be moved,
because the survivor already had its like, are saved in
`agenda_item_redirects` (migration 052), so nothing is lost and a row can be
restored by hand. The statements on the hearing tables are
`docket.services.hearings.move_item_link`'s, which owns those tables.

Plan `birmingham-items-match-city-documents`, M6. Tests:
tests/services/test_item_merge.py.
"""

from __future__ import annotations

from datetime import date

from psycopg2.extras import Json, RealDictCursor

from docket.ai.wave0 import is_withdrawn_or_deferred
from docket.analysis.agenda_match import leading_marker
from docket.db import db
from docket.services import hearings

# Why a row survives its group.
WITHDRAWN_ROW = "the only withdrawn row"
EARLIEST_TIME = "the earliest video time"
LOWEST_ID = "the lowest id"

# Tables whose rows name an agenda item only, so a row is moved by naming the survivor.
_REPOINTED = ("agenda_item_badges_audit", "processing_status_audit", "transcript_segments", "minutes_discrepancies")

# Tables where the survivor may already hold the like of a retired row's dependent.
KEPT_BACK_TABLES = (
    "vote_agenda_items", "agenda_item_badges", "ai_batch_items", "agenda_item_search_cards",
    "public_hearing_items", "coverage_subject_links",
)
MOVED_TABLES = (
    "vote_agenda_items", "agenda_item_badges", *_REPOINTED, "ai_batch_items", "agenda_item_search_cards",
    "public_hearing_items", "coverage_subject_links", "meeting_events", "agenda_item_redirects",
)


def _letters_and_digits(text: str) -> str:
    return "".join(char.lower() for char in text if char.isalnum())


def _agreement_key(row: dict, marker) -> tuple[str, str]:
    """What two rows of one number must share to be one item."""
    description = row["description"] or ""
    if description.strip():
        return ("description", description)
    first_line, line_break, rest = row["title"].partition("\n")
    return ("text", _letters_and_digits(rest if line_break else first_line[marker.end:]))


def _is_withdrawn(row: dict) -> bool:
    return row["processing_status"] == "withdrawn" or is_withdrawn_or_deferred(row["title"])


def _survivor(rows: list[dict]) -> tuple[int, str]:
    withdrawn = [row for row in rows if _is_withdrawn(row)]
    if len(withdrawn) == 1:
        return withdrawn[0]["id"], WITHDRAWN_ROW
    timed = [row for row in rows if row["video_timestamp_seconds"] is not None]
    if timed:
        return min(timed, key=lambda row: (row["video_timestamp_seconds"], row["id"]))["id"], EARLIEST_TIME
    return min(row["id"] for row in rows), LOWEST_ID


def find_groups(slug: str, since: date, until: date) -> dict:
    """The rows that are one agenda item, in the city's archived council meetings dated `since` to `until`.

    Returns `{"slug", "since", "until", "groups", "differing", "totals"}`,
    read in a read-only transaction. A group is `{"meeting_id", "clip",
    "date", "number", "ids", "survivor_id", "retired_ids", "reason"}`: two or
    more rows that agree, the one that survives and why. `differing` lists
    each number of a meeting whose rows do not all agree, as `{"meeting_id",
    "clip", "date", "number", "ids"}` where `ids` holds one list per set of
    rows that agree. Both are newest meeting first and then by number. The
    totals are `groups`, `rows_to_retire` and `numbers_differing`. An unknown
    city raises ValueError.
    """
    with db() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
        city = cur.fetchone()
        if city is None:
            raise ValueError(f"no municipality with slug {slug!r}")
        cur.execute(
            """SELECT ai.id, ai.meeting_id, ai.title, ai.description,
                      ai.processing_status::text AS processing_status, ai.video_timestamp_seconds,
                      mt.external_id AS clip, mt.meeting_date
                 FROM agenda_items ai
                 JOIN meetings mt ON mt.id = ai.meeting_id
                WHERE mt.municipality_id = %s
                  AND mt.external_id ~ '^[0-9]+$'
                  AND mt.meeting_type = 'council'
                  AND mt.meeting_date >= %s
                  AND mt.meeting_date <= %s
                ORDER BY mt.meeting_date DESC, mt.id DESC, ai.id""",
            (city["id"], since, until),
        )
        rows = [dict(row) for row in cur.fetchall()]

    # Rows of one meeting and one marker number, the meetings in the order read.
    by_number: dict[int, dict[str, dict[tuple, list[dict]]]] = {}
    for row in rows:
        marker = leading_marker(row["title"])
        if marker is None:
            continue
        sets = by_number.setdefault(row["meeting_id"], {}).setdefault(marker.number, {})
        sets.setdefault(_agreement_key(row, marker), []).append(row)

    groups: list[dict] = []
    differing: list[dict] = []
    for meeting_id, numbers in by_number.items():
        for number in sorted(numbers, key=int):
            sets = list(numbers[number].values())
            first = sets[0][0]
            where = {"meeting_id": meeting_id, "clip": first["clip"], "date": first["meeting_date"], "number": number}
            for agreeing in sets:
                if len(agreeing) < 2:
                    continue
                ids = [row["id"] for row in agreeing]
                survivor_id, reason = _survivor(agreeing)
                groups.append({
                    **where, "ids": ids, "survivor_id": survivor_id,
                    "retired_ids": [item_id for item_id in ids if item_id != survivor_id], "reason": reason,
                })
            if len(sets) > 1:
                differing.append({**where, "ids": [[row["id"] for row in agreeing] for agreeing in sets]})

    return {
        "slug": slug,
        "since": since,
        "until": until,
        "groups": groups,
        "differing": differing,
        "totals": {
            "groups": len(groups),
            "rows_to_retire": sum(len(group["retired_ids"]) for group in groups),
            "numbers_differing": len(differing),
        },
    }


def _link_rank(link: dict) -> tuple:
    """Of two links to one vote the survivor keeps the manual one, else the active one, else the more confident."""
    return (link["is_manual"], link["is_active"], link["match_confidence"])


def _retire(cur, meeting_id: int, survivor_id: int, retired_id: int, moved: dict, kept_count: dict) -> None:
    """Move what hangs off `retired_id` to `survivor_id`, save the rest, and delete the row."""
    ids = {"retired": retired_id, "survivor": survivor_id, "meeting": meeting_id}
    kept: dict[str, list] = {table: [] for table in KEPT_BACK_TABLES}

    cur.execute("SELECT to_jsonb(a) - 'search_vector' AS row FROM agenda_items a WHERE a.id = %(retired)s", ids)
    retired_row = cur.fetchone()["row"]

    # Vote links. Where both rows are linked to one vote, one link stays on the survivor.
    cur.execute(
        """SELECT to_jsonb(r) AS retired, to_jsonb(s) AS survivor
             FROM vote_agenda_items r
             JOIN vote_agenda_items s ON s.vote_id = r.vote_id AND s.agenda_item_id = %(survivor)s
            WHERE r.agenda_item_id = %(retired)s
            ORDER BY r.id""",
        ids,
    )
    for pair in cur.fetchall():
        loser = pair["survivor"] if _link_rank(pair["retired"]) > _link_rank(pair["survivor"]) else pair["retired"]
        cur.execute("DELETE FROM vote_agenda_items WHERE id = %s", (loser["id"],))
        kept["vote_agenda_items"].append(loser)
    cur.execute("UPDATE vote_agenda_items SET agenda_item_id = %(survivor)s WHERE agenda_item_id = %(retired)s", ids)
    moved["vote_agenda_items"] += cur.rowcount

    # Badges: one of each slug on an item.
    cur.execute(
        """DELETE FROM agenda_item_badges b
            WHERE b.agenda_item_id = %(retired)s
              AND EXISTS (SELECT 1 FROM agenda_item_badges s
                           WHERE s.agenda_item_id = %(survivor)s AND s.badge_slug = b.badge_slug)
        RETURNING to_jsonb(b) AS row""",
        ids,
    )
    kept["agenda_item_badges"] = [row["row"] for row in cur.fetchall()]
    cur.execute("UPDATE agenda_item_badges SET agenda_item_id = %(survivor)s WHERE agenda_item_id = %(retired)s", ids)
    moved["agenda_item_badges"] += cur.rowcount

    for table in _REPOINTED:
        cur.execute(f"UPDATE {table} SET agenda_item_id = %(survivor)s WHERE agenda_item_id = %(retired)s", ids)
        moved[table] += cur.rowcount

    # Batch items: an item is in a batch once.
    cur.execute(
        """DELETE FROM ai_batch_items b
            WHERE b.agenda_item_id = %(retired)s
              AND EXISTS (SELECT 1 FROM ai_batch_items s
                           WHERE s.agenda_item_id = %(survivor)s AND s.batch_id = b.batch_id)
        RETURNING to_jsonb(b) AS row""",
        ids,
    )
    kept["ai_batch_items"] = [row["row"] for row in cur.fetchall()]
    cur.execute("UPDATE ai_batch_items SET agenda_item_id = %(survivor)s WHERE agenda_item_id = %(retired)s", ids)
    moved["ai_batch_items"] += cur.rowcount

    # The search card: an item has one.
    cur.execute(
        """DELETE FROM agenda_item_search_cards c
            WHERE c.agenda_item_id = %(retired)s
              AND EXISTS (SELECT 1 FROM agenda_item_search_cards s WHERE s.agenda_item_id = %(survivor)s)
        RETURNING to_jsonb(c) AS row""",
        ids,
    )
    kept["agenda_item_search_cards"] = [row["row"] for row in cur.fetchall()]
    cur.execute(
        "UPDATE agenda_item_search_cards SET agenda_item_id = %(survivor)s WHERE agenda_item_id = %(retired)s", ids)
    moved["agenda_item_search_cards"] += cur.rowcount

    # The hearing link: an item has one, and the hearing tables have their own owner.
    hearing = hearings.move_item_link(cur, retired_id, survivor_id)
    moved["public_hearing_items"] += hearing["moved"]
    kept["public_hearing_items"] = hearing["kept_back"]

    # Coverage links hold the item's id with no foreign key.
    cur.execute(
        """DELETE FROM coverage_subject_links l
            WHERE l.subject_type = 'agenda_item' AND l.subject_id = %(retired)s
              AND EXISTS (SELECT 1 FROM coverage_subject_links s
                           WHERE s.subject_type = 'agenda_item' AND s.subject_id = %(survivor)s
                             AND s.coverage_id = l.coverage_id)
        RETURNING to_jsonb(l) AS row""",
        ids,
    )
    kept["coverage_subject_links"] = [row["row"] for row in cur.fetchall()]
    cur.execute(
        """UPDATE coverage_subject_links SET subject_id = %(survivor)s
            WHERE subject_type = 'agenda_item' AND subject_id = %(retired)s""",
        ids,
    )
    moved["coverage_subject_links"] += cur.rowcount

    # So do a meeting's events, in an array; an event that named both rows names the survivor once.
    cur.execute(
        """UPDATE meeting_events
              SET agenda_item_refs = CASE WHEN agenda_item_refs @> ARRAY[%(survivor)s]
                                          THEN array_remove(agenda_item_refs, %(retired)s)
                                          ELSE array_replace(agenda_item_refs, %(retired)s, %(survivor)s) END
            WHERE meeting_id = %(meeting)s AND agenda_item_refs @> ARRAY[%(retired)s]""",
        ids,
    )
    moved["meeting_events"] += cur.rowcount

    # An address that led to the retired row now leads to the survivor; unmoved, it would go with the row.
    cur.execute("UPDATE agenda_item_redirects SET survivor_id = %(survivor)s WHERE survivor_id = %(retired)s", ids)
    moved["agenda_item_redirects"] += cur.rowcount

    cur.execute(
        "INSERT INTO agenda_item_redirects (retired_id, survivor_id, retired_row, kept_back) VALUES (%s, %s, %s, %s)",
        (retired_id, survivor_id, Json(retired_row), Json(kept)),
    )
    cur.execute("DELETE FROM agenda_items WHERE id = %(retired)s", ids)
    for table, rows in kept.items():
        kept_count[table] += len(rows)


def merge_group(survivor_id: int, retired_ids: list[int]) -> dict:
    """Merge the rows `retired_ids` into `survivor_id`, in one transaction.

    Returns `{"survivor_id", "retired", "moved", "kept_back"}`: the ids
    retired by this call, and per table the count of dependent rows moved to
    the survivor and of those saved in the redirect record because the
    survivor already had their like. A retired id that names no row is passed
    over, so a second merge of the same group changes nothing. Raises
    ValueError, writing nothing, when the survivor is among the rows to
    retire, when it names no row, or when a row to retire is in another
    meeting.
    """
    retired_ids = list(dict.fromkeys(retired_ids))
    if survivor_id in retired_ids:
        raise ValueError(f"the survivor {survivor_id} is among the rows to retire")
    moved = dict.fromkeys(MOVED_TABLES, 0)
    kept_back = dict.fromkeys(KEPT_BACK_TABLES, 0)
    retired: list[int] = []

    with db() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT id, meeting_id FROM agenda_items WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
            ([survivor_id, *retired_ids],),
        )
        meeting_of = {row["id"]: row["meeting_id"] for row in cur.fetchall()}
        if survivor_id not in meeting_of:
            raise ValueError(f"no agenda item {survivor_id} to merge into")
        meeting_id = meeting_of[survivor_id]
        for retired_id in retired_ids:
            if meeting_of.get(retired_id, meeting_id) != meeting_id:
                raise ValueError(f"agenda item {retired_id} is in another meeting than {survivor_id}")
        for retired_id in retired_ids:
            if retired_id not in meeting_of:
                continue
            _retire(cur, meeting_id, survivor_id, retired_id, moved, kept_back)
            retired.append(retired_id)
        if retired:
            # The row trigger recomputes the search vector, which reads the item's search card.
            cur.execute("UPDATE agenda_items SET title = title WHERE id = %s", (survivor_id,))

    return {"survivor_id": survivor_id, "retired": retired, "moved": moved, "kept_back": kept_back}


def get_redirect(item_id: int) -> int | None:
    """The row that survived the retired item `item_id`, or None when no row was retired under that id."""
    with db() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT survivor_id FROM agenda_item_redirects WHERE retired_id = %s", (item_id,))
        row = cur.fetchone()
    return row["survivor_id"] if row else None
