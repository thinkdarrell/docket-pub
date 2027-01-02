"""Each Birmingham minutes vote's own passage set against its meeting's agenda items, behind the operator's switch: a read-only plan that puts every vote in one state, a queue file per year of the votes the rules left, and a guarded apply that writes only the new links of the methods switched on.

The matcher is `docket.analysis.vote_item_match.propose_links`, pure and pinned by decision
`0175`: given the `VotePassage` list of a meeting's minutes, the minutes text and the meeting's
items, it proposes for each vote a link by one of its methods, no item, or unlinked with a
reason, and reports the unit's best-scoring candidates beside its decision. This service
decides what is done with a proposal. `METHODS_ON` names the methods whose links the apply
writes: `case_number` and `text`, which the operator switched on (decision `0175`), and `amount`,
switched on by decision `0186` (103 of 104 right on the sealed readings of 2027-01-02).
`consent_section`, the third the operator had switched on, is off since decision `0188`. A link by
any other method is a suggestion for the reader of plan `birmingham-vote-rulings`, and no vote is
marked "no item" on the matcher's word. `CONFIDENCE` is the measured rate each method's link is
written with.

The consent agenda's vote is one to many and has two methods (`CONSENT_METHODS`; decision `0189`):
`consent_section`, the items the agenda marks consent, and `consent_stretch`, the items it does not
mark whose documents the vote's stretch of the minutes prints. Its line names every item of both,
each beside its own method, and a method is switched on for its own items alone.

`items_of(cur, meeting_ids)` gives each meeting's rows of `agenda_items` that are not headings
in the shape `propose_links` wants, by the rule of `list_items` in
`docket.services.vote_pilot`: a heading (`docket.analysis.agenda_match.is_heading`) is left
out; `printed_number` is the number of the title's leading marker, else the row's
`item_number`; `position` counts from 1 by printed number, then id (`_place`, imported from
the pilot so that the two read alike).

`plan_rematch(slug, cache_dir, *, years, clips, hold_clips)` is the dry run. One transaction
declared read-only reads the city's archived meetings (`external_id` all digits) of the years
or clips asked, their `minutes_text` votes with no `minutes_reader`, each vote's active links
(`is_active`) with `is_manual`, each vote's `no_item_reason`, and the meetings' items; it
counts the `video_ocr` votes and proposes nothing for them. Then, with the database closed,
per meeting: a meeting whose clip is in `hold_clips` is listed `held` and its votes are given
no line (they are kept out of the apply and the queue alike); a meeting with no item that is
not a heading gives every vote `unlinked`, reason `no_items`, and reads no text; a meeting
whose minutes are not in `cache_dir` (`minutes-<clip>.txt`) gives every vote `unlinked`,
reason `no_cached_text`; otherwise the text is read with `read_passages`, and each stored
vote is paired with the passage whose `start` and `end` are the row's `passage_start` and
`passage_end`, so that what the matcher reads is what the row stores. A vote with no
`passage_reader` (the backfill of plan `birmingham-vote-passages` has not reached it, or the
database has no such column) is `unlinked`, reason `no_passage`; one read by another version
of the reader than `READER_VERSION` is `unlinked`, reason `reader_differs`; and when any vote
read by this reader pairs with no passage, the meeting is listed `passages differ` and every
vote of it is `unlinked` with that reason. The paired votes are then set against the items
by `propose_links`.

Each vote's line holds `vote_id`, `clip`, `meeting_date`, `index` (the vote's place among the
passages; None where it was not paired), `role` (`vote_role`), `unit_vote_id`, `state`,
`method` (of a consent vote, the first of its items' methods that is switched on, else the first),
`item_ids`, `printed_numbers` and `item_methods` (of `item_ids`, in their order: the printed number
of each and the method that proposes it, the line's own but for the items of a consent vote by
`consent_stretch`, which stand last), `evidence`, `reason`, `candidates`
(the unit's five best-scoring items, each `{"item_id", "printed_number", "score", "lead"}`),
`neighbours` (`{"before", "after"}`: the items, each `{"item_id", "printed_number"}`, of the
nearest unit before and after in the minutes that has items: its active links, or the link
this run would write), `existing` (the active links: `{"item_id", "method", "is_manual"}`),
and, filled for a `consent_differs` vote and for every vote with a proposal by a consent method,
and empty otherwise, `only_in_links`,
`only_in_proposal` and `in_both` (each a list of `{"item_id", "printed_number"}`, in agenda
order: the comparison of the links with the proposal item by item, rows of one printed
number read as one item, named by the linked row on the links' side and in both and by the
proposal's row on its side, where an entry also holds the item's `method` and, of an item by
`consent_stretch`, its `evidence`; a pair whose row is hidden is in none of the three). The state is
one of `STATES`: `no_item_ruled` (the vote has a
`no_item_reason`, which is the line's `reason`; nothing is proposed); `confirmed` (an active
link, and the proposal names the same items, rows of one printed number read as one item, a
pair whose row is hidden left out of the proposal, and a link to a row that is not among the
items, a heading, left out of the links; an item only `consent_stretch` proposes may be missing
from the links, so that a method switched off unsettles no vote: it is in `only_in_proposal` and
asked about in the queue, and a link to one is confirmed by it); `unconfirmed` (an active link, and the proposal is
`unlinked` or `no_item`: the matcher proposes nothing, and the line carries `existing` and the
matcher's `reason`); `consent_differs` (an active link, a proposal of other items, and the vote
is the consent agenda's (`vote_role` `consent_block`) or its links are consent links
(`association_type` beginning `consent`): the sets differ item by item, and the line carries
the three lists above); `contradicted` (an active link and a proposal of other items, neither
of the two: a one-to-one link the matcher would replace, by a method switched on or off; the
line carries the proposal and `existing`); in each of the three a manual link is included,
and `existing` says it is manual; `new_link` (no active link; a link by a method in
`METHODS_ON`, of a consent vote one of whose items' methods is there); `suggestion` (no active
link; a link by another method); `no_item_suggestion`
(no active link; `no_item`); `unlinked` (the proposal is `unlinked`, or the rules did not
reach the vote, with the reason; a vote the rules did not reach keeps its links in
`existing`). A `new_link` whose every pair
(vote, item) has a row that is not active is `unlinked`, reason `hidden_pair`, with the
method and the items still on the line: a hidden link is left as its writer left it (decision
`0162`), and a vote the apply would never write is listed for a ruling rather than planned
every run. A `new_link` some of whose pairs are hidden (a consent vote with one pulled item)
stands, and the apply leaves those pairs alone. The plan is `{"slug",
"reader", "methods_on", "meetings", "lines", "counts", "years"}`: `meetings` one
`{"meeting_id", "clip", "meeting_date", "year", "state", "votes", "items", "writes"}` per
meeting in date order, `state` one of `read`, `held`, `no items`, `no cached text`,
`passages differ`, and `writes` the rows the apply would insert for the meeting's `new_link`
votes (`vote_id`, `item_ids`, `method`, `match_method`, `association_type`, `confidence`,
`excerpt_context`, and the `passage_reader`, `passage_start`, `passage_end` the row held; one for
each method switched on, with the items that are its own, so that a consent vote may have two);
`lines` every vote's line in the meetings' order then the minutes' order; `years` the counts
of each year (a string key) and `counts` their sums: `meetings`, `read`, `votes` (the lines),
`linked_before` (votes with an active link), `video`, `held` (meetings), `states` (each of
`STATES`), `new_link_by_method`, `suggestion_by_method`, `unconfirmed_manual`,
`contradicted_manual` and `consent_differs_manual` (the votes of each state with a manual
link), `consent_differs_items` (the differing items of the `consent_differs` votes, those by
`consent_stretch` left out), `stretch_items` (the items `consent_stretch` proposes that are not
linked, of votes in every state), `unlinked_by_reason`, `new_rows` (the link rows the apply would insert)
and `would_link`, the share of `votes` that `linked_before` and `new_link` make, as a
percentage with one decimal. `figures_line(label, counts)` is the one line the script prints
for a year and for the total. An unknown city raises ValueError; nothing is written.

`write_queue(plan, queue_dir)` writes `queue-<year>.jsonl` for every year of the plan, in the
plan's order, for every vote whose state is in `QUEUE_STATES` (`suggestion`,
`no_item_suggestion`, `unlinked`, `unconfirmed`, `contradicted`, `consent_differs`): the
`LINE_KEYS` above in order and then `asks` and `side` (`QUEUE_KEYS`). A vote whose links and
proposal are compared item by item, whatever its state, gets one line per item of `only_in_links`
and of `only_in_proposal`, less the items the apply would write (an item in both is asked
about nowhere), the line the vote's with `item_ids` and `printed_numbers` that one item's,
`asks` its printed number (the reader's row asks `yes` or `no` about it), `side` `links`
or `proposal`, which says whether a `yes` confirms the existing link or proposes one, `state`
`consent_differs` whatever the vote's own is, since that is the state whose lines are so read,
and, on the proposal's side, `method`, `item_methods` and `evidence` the item's own: the lines by
`consent_stretch` are told from those by `consent_section` by their `method`. So a consent vote with no
link is asked about by its items and never which one item it is on. Every
other queued vote gets one line with `asks` and `side` None. Returns the paths; a year with
nothing left gets an empty file. The files are written over.

`apply_rematch(slug, plan, save_path, *, expect)` writes the plan's new links. With no
`new_link` in the plan the outcome is `nothing to do`, whatever `expect`. Otherwise it refuses
(`Refused`, nothing written) when `expect` is not the plan's count of `new_link` votes, and
(`FileExistsError`) when `save_path` exists. One transaction declared read-only then finds
which planned votes still stand as planned (the city's, `minutes_text`, no `minutes_reader`,
no `no_item_reason`, the same `passage_reader`, `passage_start` and `passage_end`, no active
link) and which of their pairs already have a row; with no row to insert, the outcome is
`nothing to do` and no file is written. Otherwise the rows it will insert (vote id, item id,
method; the pairs with a row left out) are written to `save_path`, opened with `"x"` and
fsynced, and then per meeting one transaction: `SELECT ... FOR UPDATE` of the meeting's
planned votes, each checked again under the lock, the pairs whose row already exists counted
`hidden` (a hidden pair is left as its writer left it, decision `0162`), one `INSERT ...
SELECT FROM unnest(...)` that repeats every condition, with `ON CONFLICT (vote_id,
agenda_item_id) DO NOTHING`, and the row count checked against the planned pairs less the
hidden ones: on a mismatch the meeting is rolled back and counted `refused`, and the other
meetings go on. A vote that gained an active link or a ruling between the plan and the lock is
counted `skipped`. The outcome is `written` when a row was written, else `refused` when a
meeting was, else `nothing to do`; in the last two the save file is removed, since it would
describe a write that was not made. The
columns written: `association_type` `consent_named` for a link by either consent method and
`explicit` otherwise, `match_method` `passage_<method>`, `match_confidence` from
`CONFIDENCE`, `excerpt_context` the method's evidence and the motion's words cut at
`EXCERPT_MAX`, `provisional` FALSE, `is_manual` FALSE, `is_active` TRUE. Returns `{"slug",
"outcome", "planned_votes", "planned_rows", "written_rows", "written_votes", "hidden",
"skipped", "refused", "meetings", "save_path"}`. A second run over the same plan finds every
planned vote linked and is `nothing to do`. A vote with an active link is written nothing, so a
consent vote that has its marked items is not given those of its stretch by switching
`consent_stretch` on (`D304`). Plan `birmingham-vote-rematch`, M2; the three
states of a link the matcher does not confirm and the queue's per-item lines are its M2b; the two
methods of a consent vote are of plan `birmingham-vote-rulings`, its second rules milestone.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from pathlib import Path

import psycopg2.extras

from docket.analysis.agenda_match import is_heading, leading_marker
from docket.analysis.vote_item_match import (
    AMOUNT,
    CASE_NUMBER,
    CONSENT_SECTION,
    CONSENT_STRETCH,
    METHODS,
    NO_ITEM,
    NO_ITEMS,
    REASONS,
    TEXT,
    Proposal,
    propose_links,
)
from docket.analysis.vote_passage import READER_VERSION, read_passages
from docket.db import db
from docket.services.heading_links import (
    NOTHING_TO_DO,
    WRITTEN,
    Refused,
    _city_id,
    _has_column,
)
from docket.services.vote_pilot import _place

# The methods whose links the apply writes; every other method's link is a suggestion.
METHODS_ON = frozenset({AMOUNT, CASE_NUMBER, TEXT})
# The measured rate of each method switched on, written as `match_confidence`: `case_number` 40 of 40 and `text` 59 of 60
# (decision `0175`); `amount` 140 of 144, its two blind readings together (decision `0186`: 37 of 40, then 103 of 104).
CONFIDENCE = {AMOUNT: 0.97, CASE_NUMBER: 0.99, TEXT: 0.98}
# The two methods that give the consent agenda's vote its items, each item its own: the marked items, and the items the
# agenda does not mark whose documents the vote's stretch prints.
CONSENT_METHODS = frozenset({CONSENT_SECTION, CONSENT_STRETCH})

NO_ITEM_RULED = "no_item_ruled"
CONFIRMED = "confirmed"
UNCONFIRMED = "unconfirmed"
CONTRADICTED = "contradicted"
CONSENT_DIFFERS = "consent_differs"
NEW_LINK = "new_link"
SUGGESTION = "suggestion"
NO_ITEM_SUGGESTION = "no_item_suggestion"
UNLINKED = "unlinked"
STATES = (NO_ITEM_RULED, CONFIRMED, UNCONFIRMED, CONTRADICTED, CONSENT_DIFFERS, NEW_LINK, SUGGESTION,
          NO_ITEM_SUGGESTION, UNLINKED)
# The three states of an active link the matcher does not confirm (M2b): no proposal, a one-to-one
# proposal of another item, and a consent vote's set that differs item by item.
NOT_CONFIRMED = (UNCONFIRMED, CONTRADICTED, CONSENT_DIFFERS)
# The states the queue lists: every vote left for a ruling, and every active link the matcher would not make.
QUEUE_STATES = (SUGGESTION, NO_ITEM_SUGGESTION, UNLINKED, *NOT_CONFIRMED)
# The consent agenda's own vote (`vote_role`), and the daily matcher's consent links (`association_type`).
CONSENT_BLOCK_ROLE = "consent_block"
CONSENT_ASSOCIATION_PREFIX = "consent"
# Which list a per-item queue line's item came from: a `yes` confirms the existing link, or proposes one.
SIDE_LINKS = "links"
SIDE_PROPOSAL = "proposal"

# The reasons of an `unlinked` vote the rules did not reach, beside the matcher's `REASONS`.
NO_PASSAGE = "no_passage"
READER_DIFFERS = "reader_differs"
PASSAGES_DIFFER = "passages_differ"
NO_CACHED_TEXT = "no_cached_text"
HIDDEN_PAIR = "hidden_pair"
STATE_REASONS = (NO_PASSAGE, READER_DIFFERS, PASSAGES_DIFFER, NO_CACHED_TEXT, HIDDEN_PAIR)

# A meeting's state in the plan.
READ = "read"
HELD = "held"
MEETING_NO_ITEMS = "no items"
MEETING_NO_TEXT = "no cached text"
MEETING_PASSAGES_DIFFER = "passages differ"

LINE_KEYS = ("vote_id", "clip", "meeting_date", "index", "role", "unit_vote_id", "state", "method", "item_ids",
             "printed_numbers", "item_methods", "evidence", "reason", "candidates", "neighbours", "existing",
             "only_in_links", "only_in_proposal", "in_both")
QUEUE_KEYS = (*LINE_KEYS, "asks", "side")
WRITE_KEYS = ("vote_id", "item_ids", "method", "match_method", "association_type", "confidence", "excerpt_context",
              "passage_reader", "passage_start", "passage_end")
MATCH_METHOD_PREFIX = "passage_"
REFUSED = "refused"
EXCERPT_MAX = 500
MINUTES_SOURCE = "minutes_text"
VIDEO_SOURCE = "video_ocr"


# --- The items, as the matcher wants them ------------------------------------------------------


def items_of(cur, meeting_ids: Sequence[int]) -> dict[int, list[dict]]:
    """Each meeting's rows of `agenda_items` that are not headings, in the shape `propose_links` takes.

    One list per meeting id given (empty for a meeting with no such row), each item `{"item_id",
    "meeting_id", "printed_number", "marker", "is_consent", "title", "description", "position"}`
    by the rule of `list_items` in `docket.services.vote_pilot`: the printed number is the
    title's leading marker's, else `item_number`; `position` counts from 1 by printed number,
    then id. Reads with the cursor given and writes nothing.
    """
    result: dict[int, list[dict]] = {meeting_id: [] for meeting_id in meeting_ids}
    if not meeting_ids:
        return result
    cur.execute(
        """SELECT id, meeting_id, item_number, title, description, is_consent
             FROM agenda_items
            WHERE meeting_id = ANY(%s)
            ORDER BY id""",
        (list(meeting_ids),),
    )
    for row in cur.fetchall():
        if is_heading(row):
            continue
        marker = leading_marker(row["title"])
        if marker is not None:
            number = marker.number
        else:
            number = None if row["item_number"] is None else str(row["item_number"])
        result.setdefault(row["meeting_id"], []).append({
            "item_id": row["id"], "meeting_id": row["meeting_id"], "printed_number": number,
            "marker": marker.marker if marker is not None else None, "is_consent": row["is_consent"],
            "title": row["title"], "description": row["description"],
        })
    for items in result.values():
        items.sort(key=_place)
        for position, item in enumerate(items, start=1):
            item["position"] = position
    return result


def _groups(items: Sequence[dict]) -> dict[int, frozenset[int]]:
    """Of each item row, the rows of its merge group: those of its meeting that print its number."""
    groups: dict[object, set[int]] = {}
    for item in items:
        number = item["printed_number"]
        groups.setdefault(("row", item["item_id"]) if number is None else number, set()).add(item["item_id"])
    return {row: frozenset(group) for group in groups.values() for row in group}


# --- The plan -------------------------------------------------------------------------------------


def _new_counts() -> dict:
    return {
        "meetings": 0, "read": 0, "votes": 0, "linked_before": 0, "video": 0, "held": 0,
        "states": {state: 0 for state in STATES},
        "new_link_by_method": {method: 0 for method in METHODS if method in METHODS_ON},
        "suggestion_by_method": {method: 0 for method in METHODS if method not in METHODS_ON},
        "unconfirmed_manual": 0, "contradicted_manual": 0, "consent_differs_manual": 0, "consent_differs_items": 0,
        "stretch_items": 0,
        "unlinked_by_reason": {reason: 0 for reason in (*REASONS, *STATE_REASONS)},
        "new_rows": 0, "would_link": None,
    }


def _count(counts: dict, line: dict) -> None:
    counts["votes"] += 1
    counts["linked_before"] += bool(line["existing"])
    counts["states"][line["state"]] += 1
    counts["stretch_items"] += sum(item["method"] == CONSENT_STRETCH for item in line["only_in_proposal"])
    if line["state"] == NEW_LINK:
        counts["new_link_by_method"][line["method"]] += 1
        counts["new_rows"] += sum(method in METHODS_ON for method in line["item_methods"])
    elif line["state"] == SUGGESTION:
        counts["suggestion_by_method"][line["method"]] += 1
    elif line["state"] in NOT_CONFIRMED:
        counts[f"{line['state']}_manual"] += any(link["is_manual"] for link in line["existing"])
        if line["state"] == CONSENT_DIFFERS:
            counts["consent_differs_items"] += len(line["only_in_links"]) + sum(
                item["method"] != CONSENT_STRETCH for item in line["only_in_proposal"])
    elif line["state"] == UNLINKED:
        counts["unlinked_by_reason"][line["reason"]] += 1


def _close(counts: dict) -> None:
    if counts["votes"]:
        linked = counts["linked_before"] + counts["states"][NEW_LINK]
        counts["would_link"] = round(100.0 * linked / counts["votes"], 1)


def _add(total: dict, counts: dict) -> None:
    for key, value in counts.items():
        if key == "would_link":
            continue
        if isinstance(value, dict):
            for name, count in value.items():
                total[key][name] += count
        else:
            total[key] += value


def figures_line(label: str, counts: dict) -> str:
    """The one line printed for a year (`label` `year=2010`) or for the whole (`total`)."""
    states = counts["states"]
    on = " ".join(f"{method}={counts['new_link_by_method'][method]}" for method in counts["new_link_by_method"])
    off = " ".join(f"{method}={n}" for method, n in counts["suggestion_by_method"].items() if n)
    reasons = " ".join(f"{reason}={n}" for reason, n in counts["unlinked_by_reason"].items() if n)
    would = "-" if counts["would_link"] is None else f"{counts['would_link']:.1f}%"
    return (f"{label} meetings={counts['meetings']} read={counts['read']} votes={counts['votes']} "
            f"linked_before={counts['linked_before']} no_item_ruled={states[NO_ITEM_RULED]} "
            f"new_link={states[NEW_LINK]} ({on}) confirmed={states[CONFIRMED]} "
            f"unconfirmed={states[UNCONFIRMED]} (manual={counts['unconfirmed_manual']}) "
            f"contradicted={states[CONTRADICTED]} (manual={counts['contradicted_manual']}) "
            f"consent_differs={states[CONSENT_DIFFERS]} (manual={counts['consent_differs_manual']} "
            f"items={counts['consent_differs_items']}) stretch_items={counts['stretch_items']} "
            f"suggestion={states[SUGGESTION]}" + (f" ({off})" if off else "") +
            f" no_item_suggestion={states[NO_ITEM_SUGGESTION]} unlinked={states[UNLINKED]}" +
            (f" ({reasons})" if reasons else "") +
            f" video={counts['video']} held={counts['held']} would_link={would}")


def _line(vote: dict, meeting: dict, *, index=None, state: str, method=None, item_ids=(), evidence=None,
          reason=None, candidates=(), numbers: dict | None = None, differs: dict | None = None, item_methods=None) -> dict:
    numbers = numbers or {}
    differs = differs or {}
    return {
        "vote_id": vote["id"], "clip": meeting["clip"], "meeting_date": meeting["meeting_date"], "index": index,
        "role": vote["vote_role"], "unit_vote_id": vote.get("unit_vote_id"), "state": state, "method": method,
        "item_ids": list(item_ids), "printed_numbers": [numbers.get(item_id) for item_id in item_ids],
        "item_methods": [method] * len(item_ids) if item_methods is None else list(item_methods),
        "evidence": evidence, "reason": reason, "candidates": [candidate._asdict() for candidate in candidates],
        "neighbours": {"before": [], "after": []},
        "existing": [{"item_id": link["agenda_item_id"], "method": link["match_method"], "is_manual": link["is_manual"]}
                     for link in vote["links"]],
        "only_in_links": differs.get("only_in_links", []), "only_in_proposal": differs.get("only_in_proposal", []),
        "in_both": differs.get("in_both", []),
    }


def _differs(proposed: dict[frozenset[int], tuple[str, str | None]], linked_rows: Sequence[dict],
             proposal_item_ids: Sequence[int], groups: dict[int, frozenset[int]], items: Sequence[dict]) -> dict:
    """The comparison of a vote's links with its proposal item by item: `only_in_links`, `only_in_proposal`
    and `in_both`, each a list of `{"item_id", "printed_number"}` in agenda order, rows of one printed
    number read as one item. An item is named by its linked row on the links' side and in both, and by
    the proposal's row on its side, where the entry also holds the `method` that proposes the item and its
    `evidence`. `proposed` gives both for each item proposed."""
    position = {item["item_id"]: item["position"] for item in items}
    numbers = {item["item_id"]: item["printed_number"] for item in items}
    linked_row: dict[frozenset[int], int] = {}
    for link in linked_rows:
        linked_row.setdefault(groups[link["agenda_item_id"]], link["agenda_item_id"])
    proposal_row = {groups[item_id]: item_id for item_id in proposal_item_ids if groups[item_id] in proposed}

    def entries(rows: Sequence[int]) -> list[dict]:
        return [{"item_id": row, "printed_number": numbers.get(row)} for row in sorted(rows, key=position.__getitem__)]

    return {
        "only_in_links": entries([row for group, row in linked_row.items() if group not in proposed]),
        "only_in_proposal": [
            {**entry, "method": proposed[groups[entry["item_id"]]][0], "evidence": proposed[groups[entry["item_id"]]][1]}
            for entry in entries([row for group, row in proposal_row.items() if group not in linked_row])],
        "in_both": entries([row for group, row in linked_row.items() if group in proposed]),
    }


def _unreached(votes: Sequence[dict], meeting: dict, reason: str) -> list[dict]:
    """Every vote's line where the rules were not reached: ruled votes as ruled, the rest `unlinked` with `reason`."""
    return [_line(vote, meeting, state=NO_ITEM_RULED, reason=vote["no_item_reason"]) if vote["no_item_reason"]
            else _line(vote, meeting, state=UNLINKED, reason=reason) for vote in votes]


def _writes_of(vote: dict, line: dict) -> list[dict]:
    """What the apply would write for a `new_link` line: one write a method switched on, with the items that are its own."""
    motion = vote.get("motion_text") or ""
    return [{
        "vote_id": vote["id"], "method": method,
        "item_ids": [item_id for item_id, its in zip(line["item_ids"], line["item_methods"]) if its == method],
        "match_method": MATCH_METHOD_PREFIX + method,
        "association_type": "consent_named" if method in CONSENT_METHODS else "explicit",
        "confidence": CONFIDENCE[method], "excerpt_context": f"{method}: {line['evidence'] or ''}; {motion}"[:EXCERPT_MAX],
        "passage_reader": vote["passage_reader"], "passage_start": vote["passage_start"],
        "passage_end": vote["passage_end"],
    } for method in dict.fromkeys(line["item_methods"]) if method in METHODS_ON]


def _neighbours(lines: list[dict], by_vote: dict[int, dict], numbers: dict) -> None:
    """Fill each line's `neighbours`: the items of the nearest unit before and after that has items."""
    def unit_of(line: dict) -> int:
        return line["unit_vote_id"] or line["vote_id"]

    def items_of_line(line: dict) -> list[dict]:
        ids = [link["item_id"] for link in line["existing"]] or [
            item_id for item_id, method in zip(line["item_ids"], line["item_methods"])
            if line["state"] == NEW_LINK and method in METHODS_ON]
        return [{"item_id": item_id, "printed_number": numbers.get(item_id)} for item_id in ids]

    settled = [items_of_line(line) for line in lines]
    for place, line in enumerate(lines):
        for side, order in (("before", range(place - 1, -1, -1)), ("after", range(place + 1, len(lines)))):
            for other in order:
                if unit_of(lines[other]) != unit_of(line) and settled[other]:
                    line["neighbours"][side] = settled[other]
                    break


def _proposed_items(proposal: Proposal) -> list[tuple[int, str, str | None]]:
    """Every item proposed for a vote, with the method that proposes it and, of an item by `consent_stretch`, its evidence:
    the proposal's own items, then those of the consent agenda's stretch."""
    return ([(item_id, proposal.method, None) for item_id in proposal.item_ids]
            + [(found.item_id, CONSENT_STRETCH, found.evidence) for found in proposal.stretch])


def _classify(meeting: dict, votes: list[dict], items: list[dict], text: str | None) -> tuple[str, list[dict]]:
    """A meeting's state and its votes' lines."""
    if not items:
        return MEETING_NO_ITEMS, _unreached(votes, meeting, NO_ITEMS)
    if text is None:
        return MEETING_NO_TEXT, _unreached(votes, meeting, NO_CACHED_TEXT)
    passages = read_passages(text)
    by_span = {(passage.start, passage.end): passage.index for passage in passages}
    paired: dict[int, dict] = {}
    for vote in votes:
        if not vote["passage_reader"] or vote["passage_reader"] != READER_VERSION:
            continue
        index = by_span.get((vote["passage_start"], vote["passage_end"]))
        if index is None or index in paired:
            return MEETING_PASSAGES_DIFFER, _unreached(votes, meeting, PASSAGES_DIFFER)
        paired[index] = vote
    index_of = {vote["id"]: index for index, vote in paired.items()}
    numbers = {item["item_id"]: item["printed_number"] for item in items}
    groups = _groups(items)
    proposals = {proposal.index: proposal for proposal in propose_links(passages, text, items)}
    lines = []
    for vote in votes:
        if vote["no_item_reason"]:
            lines.append(_line(vote, meeting, index=index_of.get(vote["id"]), state=NO_ITEM_RULED,
                               reason=vote["no_item_reason"]))
            continue
        if not vote["passage_reader"]:
            lines.append(_line(vote, meeting, state=UNLINKED, reason=NO_PASSAGE))
            continue
        if vote["passage_reader"] != READER_VERSION:
            lines.append(_line(vote, meeting, state=UNLINKED, reason=READER_DIFFERS))
            continue
        index = index_of[vote["id"]]
        proposal = proposals[index]
        items_proposed = _proposed_items(proposal)
        # The vote's method is the first switched on of its items' methods, else the first.
        methods = list(dict.fromkeys(method for _item, method, _evidence in items_proposed))
        method = next((name for name in methods if name in METHODS_ON), methods[0] if methods else None)
        reason = None if methods else proposal.reason
        # A pair hidden on purpose is no part of what the proposal asks for.
        proposed = {groups.get(item_id, frozenset({item_id})): (its, evidence) for item_id, its, evidence in items_proposed
                    if item_id not in vote["hidden"]}
        # A link to a row that is not among the items (a heading) is left aside: the matcher never proposes one.
        linked_rows = [link for link in vote["links"] if link["agenda_item_id"] in groups]
        linked = {groups[link["agenda_item_id"]] for link in linked_rows}
        # What a vote's links must hold to be confirmed: an item only `consent_stretch` proposes may be missing.
        asked = {group for group, (its, _evidence) in proposed.items() if its != CONSENT_STRETCH}
        if vote["links"]:
            if methods and asked <= linked <= set(proposed) and (linked or not proposed):
                state = CONFIRMED
            elif not methods:
                state = UNCONFIRMED
            elif (vote["vote_role"] == CONSENT_BLOCK_ROLE
                  or any((link["association_type"] or "").startswith(CONSENT_ASSOCIATION_PREFIX)
                         for link in vote["links"])):
                state = CONSENT_DIFFERS
            else:
                state = CONTRADICTED
        elif methods:
            state = NEW_LINK if method in METHODS_ON else SUGGESTION
            if state == NEW_LINK and all(item_id in vote["hidden"] for item_id, its, _evidence in items_proposed
                                         if its in METHODS_ON):
                state, reason = UNLINKED, HIDDEN_PAIR
        elif proposal.kind == NO_ITEM:
            state = NO_ITEM_SUGGESTION
        else:
            state = UNLINKED
        # A consent vote is compared item by item in every state, any other vote only where its consent links differ.
        differs = (_differs(proposed, linked_rows, [item_id for item_id, _its, _evidence in items_proposed], groups, items)
                   if state == CONSENT_DIFFERS or CONSENT_METHODS & set(methods) else None)
        found = f"{len(proposal.stretch)} items of its stretch" if proposal.stretch else None
        lines.append(_line(vote, meeting, index=index, state=state, method=method,
                           item_ids=[item_id for item_id, _its, _evidence in items_proposed],
                           item_methods=[its for _item, its, _evidence in items_proposed],
                           evidence="; ".join(filter(None, (proposal.evidence, found))) or None, reason=reason,
                           candidates=proposal.candidates, numbers=numbers, differs=differs))
    lines.sort(key=lambda line: (line["index"] is None, line["index"] if line["index"] is not None else line["vote_id"]))
    _neighbours(lines, {vote["id"]: vote for vote in votes}, numbers)
    return READ, lines


def plan_rematch(slug: str, cache_dir: Path, *, years: Sequence[int] | None = None,
                 clips: Sequence[str] | None = None, hold_clips: Sequence[str] | None = None) -> dict:
    """The dry run: every minutes vote of the city's archived meetings asked for in one state. The
    module's docstring states the states, the line and the plan. Reads in one transaction declared
    read-only and writes nothing; an unknown city raises ValueError."""
    cache_dir = Path(cache_dir)
    held = {str(clip) for clip in (hold_clips or ())}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        with_passages = _has_column(cur, "votes", "passage_reader")
        conditions, params = [], [city_id]
        if years:
            conditions.append("AND EXTRACT(YEAR FROM m.meeting_date)::int = ANY(%s)")
            params.append([int(year) for year in years])
        if clips:
            conditions.append("AND m.external_id = ANY(%s)")
            params.append([str(clip) for clip in clips])
        cur.execute(
            f"""SELECT m.id, m.external_id AS clip, m.meeting_date
                  FROM meetings m
                 WHERE m.municipality_id = %s
                   AND m.external_id ~ '^[0-9]+$'
                   AND m.meeting_date IS NOT NULL
                   {' '.join(conditions)}
                 ORDER BY m.meeting_date, m.id""",
            params,
        )
        meetings = [dict(row) for row in cur.fetchall()]
        meeting_ids = [meeting["id"] for meeting in meetings]
        passage_columns = (", v.passage_start, v.passage_end, v.unit_vote_id, v.passage_reader" if with_passages
                           else ", NULL::int AS passage_start, NULL::int AS passage_end, NULL::int AS unit_vote_id, "
                                "NULL::text AS passage_reader")
        votes_of: dict[int, list[dict]] = {meeting_id: [] for meeting_id in meeting_ids}
        video_of: dict[int, int] = {}
        links_of: dict[int, list[dict]] = {}
        hidden_of: dict[int, set[int]] = {}
        items = items_of(cur, meeting_ids)
        if meeting_ids:
            cur.execute(
                f"""SELECT v.id, v.meeting_id, v.vote_role, v.motion_text, v.no_item_reason{passage_columns}
                      FROM votes v
                     WHERE v.meeting_id = ANY(%s) AND v.source = %s AND v.minutes_reader IS NULL
                     ORDER BY v.meeting_id, v.id""",
                (meeting_ids, MINUTES_SOURCE),
            )
            for row in cur.fetchall():
                votes_of[row["meeting_id"]].append(dict(row))
            cur.execute(
                "SELECT meeting_id, count(*) AS n FROM votes WHERE meeting_id = ANY(%s) AND source = %s GROUP BY 1",
                (meeting_ids, VIDEO_SOURCE),
            )
            video_of = {row["meeting_id"]: row["n"] for row in cur.fetchall()}
            cur.execute(
                """SELECT vai.vote_id, vai.agenda_item_id, vai.match_method, vai.association_type, vai.is_manual,
                          vai.is_active
                     FROM vote_agenda_items vai
                     JOIN votes v ON v.id = vai.vote_id
                    WHERE v.meeting_id = ANY(%s)
                    ORDER BY vai.id""",
                (meeting_ids,),
            )
            for row in cur.fetchall():
                if row["is_active"]:
                    links_of.setdefault(row["vote_id"], []).append(dict(row))
                else:
                    hidden_of.setdefault(row["vote_id"], set()).add(row["agenda_item_id"])

    plan = {"slug": slug, "reader": READER_VERSION, "methods_on": sorted(METHODS_ON), "meetings": [], "lines": [],
            "counts": _new_counts(), "years": {}}
    for meeting in meetings:
        meeting["meeting_date"] = meeting["meeting_date"].isoformat()
        meeting["clip"] = str(meeting["clip"])
        year = meeting["meeting_date"][:4]
        counts = plan["years"].setdefault(year, _new_counts())
        counts["meetings"] += 1
        counts["video"] += video_of.get(meeting["id"], 0)
        votes = votes_of[meeting["id"]]
        for vote in votes:
            vote["links"] = links_of.get(vote["id"], [])
            vote["hidden"] = hidden_of.get(vote["id"], set())
        entry = {"meeting_id": meeting["id"], "clip": meeting["clip"], "meeting_date": meeting["meeting_date"],
                 "year": year, "state": HELD, "votes": len(votes), "items": len(items[meeting["id"]]), "writes": []}
        if meeting["clip"] in held:
            counts["held"] += 1
        else:
            path = cache_dir / f"minutes-{meeting['clip']}.txt"
            text = path.read_text(encoding="utf-8") if path.is_file() else None
            entry["state"], lines = _classify(meeting, votes, items[meeting["id"]], text)
            counts["read"] += entry["state"] == READ
            by_id = {vote["id"]: vote for vote in votes}
            for line in lines:
                _count(counts, line)
                if line["state"] == NEW_LINK:
                    entry["writes"].extend(_writes_of(by_id[line["vote_id"]], line))
            plan["lines"].extend(lines)
        plan["meetings"].append(entry)
    plan["years"] = dict(sorted(plan["years"].items()))
    for counts in plan["years"].values():
        _close(counts)
        _add(plan["counts"], counts)
    _close(plan["counts"])
    return plan


# --- The queue ------------------------------------------------------------------------------------


def _queue_line(line: dict, item: dict | None = None, side: str | None = None) -> dict:
    """A queue line: the vote's line and `asks`, `side`; for one item a consent vote's links and its proposal
    differ on, the line's `item_ids` and `printed_numbers` are that item's, `asks` is its printed number, `state` is
    `consent_differs` whatever the vote's is and, where the proposal names the item, `method`, `item_methods` and
    `evidence` are the item's own."""
    queued = {key: line[key] for key in LINE_KEYS}
    if item is not None:
        queued["item_ids"], queued["printed_numbers"] = [item["item_id"]], [item["printed_number"]]
        queued["state"] = CONSENT_DIFFERS
        queued["method"] = item.get("method", line["method"])
        queued["item_methods"] = [queued["method"]]
        queued["evidence"] = item.get("evidence") or line["evidence"]
    queued["asks"] = None if item is None else item["printed_number"]
    queued["side"] = side
    return {key: queued[key] for key in QUEUE_KEYS}


def _asked(line: dict) -> list[tuple[str, dict]]:
    """The items a vote is asked about one by one, each with its side: those its links and its proposal differ on, less the
    items the apply would write. None for a vote whose items are not compared."""
    return ([(SIDE_LINKS, item) for item in line["only_in_links"]]
            + [(SIDE_PROPOSAL, item) for item in line["only_in_proposal"]
               if not (line["state"] == NEW_LINK and item["method"] in METHODS_ON)])


def write_queue(plan: dict, queue_dir: Path) -> list[Path]:
    """One `queue-<year>.jsonl` per year of the plan with the lines whose state is in `QUEUE_STATES`, each
    line the `QUEUE_KEYS` in order, and one line per item for a consent vote whose links and proposal differ
    (the module docstring); written over. Returns the paths, in year order."""
    queue_dir = Path(queue_dir)
    queue_dir.mkdir(parents=True, exist_ok=True)
    by_year: dict[str, list[dict]] = {year: [] for year in plan["years"]}
    for line in plan["lines"]:
        year = by_year.setdefault(line["meeting_date"][:4], [])
        # One yes/no row per item the links and the proposal disagree on; an item in both is asked about nowhere.
        asked = _asked(line)
        if asked:
            year.extend(_queue_line(line, item, side) for side, item in asked)
        elif line["state"] in QUEUE_STATES:
            year.append(_queue_line(line))
    paths = []
    for year in sorted(by_year):
        path = queue_dir / f"queue-{year}.jsonl"
        with open(path, "w", encoding="utf-8") as handle:
            for line in by_year[year]:
                handle.write(json.dumps(line, ensure_ascii=False) + "\n")
        paths.append(path)
    return paths


# --- The apply ------------------------------------------------------------------------------------


# The planned votes as they stand; `{lock}` is ` FOR UPDATE OF v` under the per-meeting lock and empty in the read-only pass.
_STANDING_SQL = """SELECT v.id, v.no_item_reason, v.passage_reader, v.passage_start, v.passage_end,
       EXISTS (SELECT 1 FROM vote_agenda_items a WHERE a.vote_id = v.id AND a.is_active) AS linked
  FROM votes v
  JOIN meetings m ON m.id = v.meeting_id
 WHERE v.id = ANY(%s) AND m.municipality_id = %s AND v.source = %s AND v.minutes_reader IS NULL
 ORDER BY v.id{lock}"""

# Every condition again, in the statement itself; a pair whose row exists is left as it is.
_INSERT_SQL = """INSERT INTO vote_agenda_items
    (vote_id, agenda_item_id, association_type, match_method, match_confidence, excerpt_context,
     provisional, is_manual, is_active)
SELECT w.vote_id, w.agenda_item_id, w.association_type, w.match_method, w.match_confidence, w.excerpt_context,
       FALSE, FALSE, TRUE
  FROM unnest(%s::int[], %s::int[], %s::text[], %s::text[], %s::real[], %s::text[], %s::int[], %s::int[])
       AS w(vote_id, agenda_item_id, association_type, match_method, match_confidence, excerpt_context,
            passage_start, passage_end)
  JOIN votes v ON v.id = w.vote_id
  JOIN meetings m ON m.id = v.meeting_id AND m.municipality_id = %s
  JOIN agenda_items ai ON ai.id = w.agenda_item_id AND ai.meeting_id = v.meeting_id
 WHERE v.source = %s AND v.minutes_reader IS NULL AND v.no_item_reason IS NULL
   AND v.passage_reader = %s AND v.passage_start = w.passage_start AND v.passage_end = w.passage_end
   AND NOT EXISTS (SELECT 1 FROM vote_agenda_items a WHERE a.vote_id = v.id AND a.is_active)
ON CONFLICT (vote_id, agenda_item_id) DO NOTHING"""


def _standing(cur, writes: Sequence[dict], city_id: int, *, lock: bool) -> list[dict]:
    """The writes whose vote still stands as planned."""
    cur.execute(_STANDING_SQL.format(lock=" FOR UPDATE OF v" if lock else ""),
                ([write["vote_id"] for write in writes], city_id, MINUTES_SOURCE))
    rows = {row["id"]: row for row in cur.fetchall()}
    standing = []
    for write in writes:
        row = rows.get(write["vote_id"])
        if (row is not None and not row["linked"] and row["no_item_reason"] is None
                and row["passage_reader"] == write["passage_reader"] == READER_VERSION
                and row["passage_start"] == write["passage_start"] and row["passage_end"] == write["passage_end"]):
            standing.append(write)
    return standing


def _votes(writes: Sequence[dict]) -> int:
    """How many votes the writes are of: a consent vote may have two, one a method."""
    return len({write["vote_id"] for write in writes})


def _pairs(writes: Sequence[dict]) -> list[tuple[dict, int]]:
    return [(write, item_id) for write in writes for item_id in write["item_ids"]]


def _existing(cur, writes: Sequence[dict]) -> set[tuple[int, int]]:
    """The pairs (vote, item) of the writes' votes that already have a row: hidden, since the votes have no active link."""
    if not writes:
        return set()
    cur.execute("SELECT vote_id, agenda_item_id FROM vote_agenda_items WHERE vote_id = ANY(%s)",
                ([write["vote_id"] for write in writes],))
    return {(row["vote_id"], row["agenda_item_id"]) for row in cur.fetchall()}


def apply_rematch(slug: str, plan: dict, save_path: Path, *, expect: int) -> dict:
    """Write the plan's new links, guarded as the module's docstring states."""
    save_path = Path(save_path)
    planned = plan["counts"]["states"][NEW_LINK]
    result = {"slug": slug, "outcome": NOTHING_TO_DO, "planned_votes": planned, "planned_rows": plan["counts"]["new_rows"],
              "written_rows": 0, "written_votes": 0, "hidden": 0, "skipped": 0, "refused": 0, "meetings": [],
              "save_path": None}
    with_writes = [meeting for meeting in plan["meetings"] if meeting["writes"]]
    if not with_writes:
        return result
    if expect != planned:
        raise Refused(f"refused: --expect {expect} where the plan has new_link={planned}; nothing written")
    if save_path.exists():
        raise FileExistsError(f"{save_path} exists and is not written over; name a save file that does not exist")

    # Which planned votes still stand, before anything is written.
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        if not _has_column(cur, "votes", "passage_reader"):
            raise Refused("refused: this database has no column votes.passage_reader (migration 054 is not applied); "
                          "nothing written")
        city_id = _city_id(cur, slug)
        standing = {meeting["meeting_id"]: _standing(cur, meeting["writes"], city_id, lock=False)
                    for meeting in with_writes}
        existing = _existing(cur, [write for writes in standing.values() for write in writes])
    rows = [{"vote_id": write["vote_id"], "agenda_item_id": item_id, "match_method": write["match_method"]}
            for writes in standing.values() for write, item_id in _pairs(writes)
            if (write["vote_id"], item_id) not in existing]
    if not rows:
        result["skipped"] = sum(_votes(meeting["writes"]) for meeting in with_writes)
        return result
    with open(save_path, "x", encoding="utf-8") as handle:
        json.dump({"slug": slug, "expect": expect, "reader": READER_VERSION, "rows": rows}, handle, indent=1)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    result["save_path"] = save_path

    for meeting in with_writes:
        entry = {"meeting_id": meeting["meeting_id"], "clip": meeting["clip"], "planned": _votes(meeting["writes"]),
                 "written_rows": 0, "written_votes": 0, "hidden": 0, "skipped": 0, "outcome": WRITTEN}
        try:
            with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                writes = _standing(cur, meeting["writes"], city_id, lock=True)
                entry["skipped"] = _votes(meeting["writes"]) - _votes(writes)
                pairs = _pairs(writes)
                if not pairs:
                    entry["outcome"] = NOTHING_TO_DO
                else:
                    existing = _existing(cur, writes)
                    hidden = [(write, item_id) for write, item_id in pairs if (write["vote_id"], item_id) in existing]
                    cur.execute(_INSERT_SQL, (
                        [write["vote_id"] for write, _item in pairs], [item_id for _write, item_id in pairs],
                        [write["association_type"] for write, _item in pairs],
                        [write["match_method"] for write, _item in pairs],
                        [write["confidence"] for write, _item in pairs],
                        [write["excerpt_context"] for write, _item in pairs],
                        [write["passage_start"] for write, _item in pairs],
                        [write["passage_end"] for write, _item in pairs],
                        city_id, MINUTES_SOURCE, READER_VERSION,
                    ))
                    if cur.rowcount != len(pairs) - len(hidden):
                        raise Refused(f"refused: clip {meeting['clip']}: {cur.rowcount} rows would be written where "
                                      f"{len(pairs) - len(hidden)} were planned ({len(hidden)} hidden pairs left "
                                      "alone); the meeting is rolled back")
                    entry["hidden"] = len(hidden)
                    entry["written_rows"] = cur.rowcount
                    entry["written_votes"] = len({write["vote_id"] for write, item_id in pairs
                                                  if (write["vote_id"], item_id) not in existing})
        except Refused as refusal:
            entry["outcome"] = str(refusal)
            result["refused"] += 1
        result["meetings"].append(entry)
        for key in ("written_rows", "written_votes", "hidden", "skipped"):
            result[key] += entry[key]
    if result["written_rows"] == 0:
        # Nothing was written: every standing vote was linked by another writer between the read
        # and the lock, or every meeting was refused. The file would describe a write that was
        # not made.
        save_path.unlink()
        result["save_path"] = None
        result["outcome"] = REFUSED if result["refused"] else NOTHING_TO_DO
        return result
    result["outcome"] = WRITTEN
    return result
