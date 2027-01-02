"""The no-vote diagnosis: why a Birmingham agenda item has no vote linked to it, read from the agenda's and the
minutes' own words, on the rehearsal database after a rematch dry run.

Plan `birmingham-vote-rematch`, M5. The population is every row of `agenda_items` in a Birmingham meeting that
holds minutes votes (`source` `minutes_text`, no `minutes_reader`: the votes the rematch reads), that is not a
heading (`docket.analysis.agenda_match.is_heading`), that has no active row in `vote_agenda_items`, and that no
`new_link` line of the dry run's plan file names; the meetings the plan lists `held` (the twin clips) are left out
and counted. Each such row is put in one kind. The kinds read from the agenda come first, in the order listed, and
the first that fits decides; then, among the stretches of the minutes the item's words stand in (a `text` score of
at least `TEXT_FLOOR` there), the stretch with the highest score decides the kind, ties in the order listed, with
one exception the matcher makes: a marked consent item whose words stand in the consent vote's stretch is
`consent_in_stretch` whatever else holds them (the consent method keeps such an item). The kinds:

    duplicate_row        another row of its printed number (its merge group) is linked or planned: the row is a
                         duplicate (`D278` (c)), not an item without a vote
    no_text              the row's text (its description, else its title) has fewer than three words beyond its
                         marker: nothing can be looked for
    agenda_withdrawn     the title's first line prints WITHDRAWN (or WITHDRAW), or the description prints it in
                         capitals
    agenda_tabled        the title's first line prints TABLED and not AFTER (an item taken up after being tabled
                         was voted on)
    agenda_deferred      the title's first line prints DEFERRED as a mark, not as the history `(Deferred from ...)`
    agenda_carried_over  the title's first line prints CARRIED OVER
    agenda_no_action     the title's first line prints NO ACTION
    section_<name>       the item stands under a heading of the order of business where no vote is taken:
                         communications, presentations, proclamations, nominations (to boards and agencies, and
                         the announcement of their expirations), public (requests from the public, speakers),
                         preliminary (roll call, invocation, pledge, minutes not ready, the conduct of business).
                         The heading is read from `agenda_items.section` where filled (it never is on the copy),
                         else from the cached agenda text through `docket.analysis.agenda_parser.item_sections`
                         (the agenda's own printed order of business, whose headings the parser names), else from
                         the nearest stored row above the item that is a heading (the video index's row, which
                         the clerk's player lists in the meeting's order and which places a budget ordinance
                         under ROLL CALL when the index has no business heading); what the minutes say of such
                         an item is kept beside the kind
    notice_received      the text begins `Receiving` (a communication received: an emergency purchase notice, an
                         election certification) or prints NOTICE in capitals in its first 120 characters
    hearing_held         the text begins `A public hearing` or `A public show cause hearing`: a hearing the
                         council held, not a matter it voted on
    no_minutes_text      the meeting's minutes are not in the cache, so nothing of the minutes can be read
    consent_in_stretch   a consent item (its marker prints CONSENT, or `is_consent`) whose words stand in the
                         consent agenda's vote's own stretch (its `text` score there is at least `TEXT_FLOOR`, the
                         consent method's rule): the consent vote adopted it and the link is missing, which is the
                         rulings plan's per-item reading, not a reason no vote was taken
    in_consent_stretch_unmarked
                         an item the agenda does not mark consent whose words stand in the consent vote's stretch
                         all the same: the clerk printed it among the matters the consent vote adopted (the council
                         made it part of the consent agenda at the meeting; the stored video index often lists such
                         a row between CONSIDERATION OF CONSENT AGENDA and APPROVAL OF CONSENT AGENDA), so the vote
                         was taken and the link is missing, and no method of the matcher makes it, since the
                         consent method takes marked items only
    minutes_withdrawn    the item's words stand (score at least `TEXT_FLOOR`) in the minutes under the clerk's
                         heading `The following matters were withdrawn:`
    minutes_deferred     likewise under `THE FOLLOWING MATTER(S) WERE DEFERRED:` or `... INTRODUCED, READ, AND
                         DEFERRED:`
    minutes_referred     likewise under `... REFERRED TO COMMITTEE:` (or `REFERRED:`)
    minutes_held_over    likewise under `... HELD OVER:`
    in_a_vote            the item's words stand in the text of a unit of votes that is not the consent agenda's:
                         a vote was taken and the link is missing (the line says which vote and its state in the
                         plan)
    in_minutes_elsewhere the item's words stand in a no-vote stretch of the minutes under no heading of
                         disposition (the clerk recorded something with no roll call, or printed the consent
                         matters where the reader found no consent vote); the phrase found on the best line
                         (`tabled`, `read`, `received`, `no action`, ...) and whether the reader found a consent
                         vote in the meeting are kept
    words_nowhere        no stretch of the minutes holds the item's words; whether the minutes print `ALL OTHER
                         MATTERS WENT OVER` is kept beside it

The minutes are read as the matcher reads them: `read_passages` gives the votes' passages; a unit's text is
`unit_text` (each vote's stretch from the start of its passage to the end of its declaration); a no-vote stretch is
what lies between one declaration's end and the next passage's start (and before the first and after the last),
split at the clerk's heading lines (`_HEADING_RE` of `docket.analysis.vote_item_match`); and an item's words stand
in a stretch when its `text` score there (`_scores`, the items' words weighted one over the count of the meeting's
items that hold each, `_weight`) is at least `TEXT_FLOOR`, rows of one printed number read as one item
(`_items`). Nothing here is a rule of the matcher: the functions are imported so the diagnosis reads the minutes
the way the matcher does, and the file says which functions.

Usage, from the repository root with that checkout's own venv, read-only (`PGOPTIONS` declares every transaction
read-only and the script's one transaction says so too):

    PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python docs/research/2027-01-01-vote-links-finish/no_vote_diagnosis.py \
        --database-url-file /home/user/docket-pub-runs/vote-links/copy/database-url \
        --plan /home/user/docket-pub-runs/vote-links/rematch/m2b/plan-all.json \
        --cache /home/user/docket-pub-runs/vote-links/cache \
        --out docs/research/2027-01-01-vote-links-finish/no-vote-diagnosis.md \
        --items-out /home/user/docket-pub-runs/vote-links/rematch/m5/items.jsonl

`--classes` is `meeting-classes.tsv` beside this script (the examples come from meetings whose split is
`development` only); `--examples` is how many examples a kind gets (20). The items file holds one JSON line per
diagnosed row with every feature read, so a count of the report can be checked with `jq`. Writes nothing to the
database; nothing in the daily path calls this.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import pairwise
from pathlib import Path

ROOT = Path(os.environ.get("DOCKET_ROOT") or Path(__file__).resolve().parents[3])
sys.path.insert(0, str(ROOT / "src"))

CLASSES = Path(__file__).resolve().parent / "meeting-classes.tsv"
DEVELOPMENT = "development"
MINUTES_SOURCE = "minutes_text"

KINDS = (
    "duplicate_row", "no_text", "agenda_withdrawn", "agenda_tabled", "agenda_deferred", "agenda_carried_over",
    "agenda_no_action", "section_communications", "section_presentations", "section_proclamations",
    "section_nominations", "section_public", "section_preliminary", "notice_received", "hearing_held",
    "no_minutes_text", "consent_in_stretch", "in_consent_stretch_unmarked", "minutes_withdrawn", "minutes_deferred",
    "minutes_referred", "minutes_held_over", "in_a_vote", "in_minutes_elsewhere", "words_nowhere",
)
NO_VOTE_SECTIONS = ("communications", "presentations", "proclamations", "nominations", "public", "preliminary")
SECTION_CLASSES = (
    ("consent", re.compile(r"CONSENT AGENDA|APPROVAL OF (THE )?CONSENT")),
    ("final_passage", re.compile(r"FINAL PASSAGE")),
    ("first_reading", re.compile(r"FIRST READING")),
    ("communications", re.compile(r"^COMMUNICATIONS? FROM|MAYOR S REPORT")),
    ("presentations", re.compile(r"^PRESENTATIONS?\b")),
    ("proclamations", re.compile(r"PROCLAMATION")),
    ("nominations", re.compile(r"NOMINATIONS? TO BOARDS|APPOINTMENTS? TO|ANNOUNCEMENT OF BOARDS")),
    ("public", re.compile(r"REQUESTS? FROM THE PUBLIC|^SPEAKERS")),
    ("preliminary", re.compile(r"^ROLL CALL|^INVOCATION|^PLEDGE|MINUTES NOT READY|STATEMENT OF CONDUCT|"
                               r"SUSPEND THE RULES|APPROVAL OF (CITY COUNCIL |THE )?MINUTES")),
    ("old_new_business", re.compile(r"OLD\b.*NEW BUSINESS")),
    ("executive_session", re.compile(r"EXECUTIVE SESSION|CERTIFICATION CITY ATTORNEY")),
    ("adjournment", re.compile(r"^ADJOURNMENT")),
)
AGENDA_SECTIONS = {
    "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS": "first_reading",
    "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE": "final_passage",
    "CONSIDERATION OF CONSENT AGENDA": "consent",
    "COMMUNICATIONS FROM THE CITY CLERK": "communications",
    "ADDENDUM": "addendum",
}
DISPOSITIONS = ("withdrawn", "deferred", "referred", "held_over")
MARKER_WORDS = {"item", "consent", "addendum", "addenum", "p", "ph"}
_TITLE_WITHDRAWN_RE = re.compile(r"\bWITHDRAWN?\b", re.IGNORECASE)
_DESCRIPTION_WITHDRAWN_RE = re.compile(r"\bWITHDRAWN\b")
_TABLED_RE = re.compile(r"\bTABLED\b", re.IGNORECASE)
_AFTER_RE = re.compile(r"\bAFTER\b", re.IGNORECASE)
_DEFERRED_MARK_RE = re.compile(r"(?<!\()\bDEFERRED\b(?!\s+(?:FROM|TO|\d))", re.IGNORECASE)
_CARRIED_OVER_RE = re.compile(r"\bCARRIED OVER\b", re.IGNORECASE)
_NO_ACTION_RE = re.compile(r"\bNO ACTION\b", re.IGNORECASE)
_RECEIVING_RE = re.compile(r"^\s*Receiving\b", re.IGNORECASE)
_NOTICE_RE = re.compile(r"\bNOTICE\b")
_HEARING_HELD_RE = re.compile(r"^\s*A public (?:show cause )?hearing\b", re.IGNORECASE)
_FIRST_READING_RE = re.compile(r"first reading", re.IGNORECASE)
_WENT_OVER_RE = re.compile(r"^[ \t]*ALL OTHER MATTERS WENT OVER", re.MULTILINE)
_SPACE_RE = re.compile(r"\s+")
# The clerk's phrase on the best line of a no-vote stretch under no heading of disposition, in this order.
PHRASES = (
    ("tabled", re.compile(r"\b(?:laid? (?:it |the \w+ )?on the table|tabled?)\b", re.IGNORECASE)),
    ("withdrawn", re.compile(r"\bwithdr[ae]wn?\b", re.IGNORECASE)),
    ("deferred", re.compile(r"\bdefer(?:red|ral)?\b", re.IGNORECASE)),
    ("referred", re.compile(r"\breferred\b", re.IGNORECASE)),
    ("held_over", re.compile(r"\bheld over\b|\bwent over\b|\bcarried over\b", re.IGNORECASE)),
    ("no_action", re.compile(r"\bno action\b", re.IGNORECASE)),
    ("read", re.compile(r"\bread by\b|\bwas read\b|\bwere read\b|\bfirst reading\b", re.IGNORECASE)),
    ("received", re.compile(r"\breceived\b|\bfiled\b", re.IGNORECASE)),
    ("presented", re.compile(r"\bpresent(?:ed|ation)\b|\brecogni[sz]ed\b|\bproclaim|\bproclamation", re.IGNORECASE)),
    ("appointed", re.compile(r"\bappoint|\bnominat", re.IGNORECASE)),
    ("adopted", re.compile(r"\badopted\b|\bapproved\b", re.IGNORECASE)),
)


def clean(text: str | None, limit: int) -> str:
    return _SPACE_RE.sub(" ", text or "").strip()[:limit]


def development_clips(classes: Path) -> set[str]:
    with classes.open(newline="") as handle:
        return {row["clip"] for row in csv.DictReader(handle, delimiter="\t") if row["split"] == DEVELOPMENT}


def section_class(heading: str | None) -> str | None:
    """The class of a heading row's first line (normalised to capitals and letters), or None."""
    if not heading:
        return None
    normalised = " ".join(re.sub(r"[^A-Za-z ]+", " ", heading.split("\n", 1)[0]).upper().split())
    for name, pattern in SECTION_CLASSES:
        if pattern.search(normalised):
            return name
    return "other" if normalised else None


def heading_class(heading: str) -> str:
    upper = heading.upper()
    if "WITHDRAWN" in upper:
        return "withdrawn"
    if "HELD OVER" in upper:
        return "held_over"
    if "DEFERRED" in upper:
        return "deferred"
    if "REFERRED" in upper:
        return "referred"
    if upper.lstrip().startswith("ALL OTHER MATTERS"):
        return "went_over"
    if upper.lstrip().startswith("NOTE"):
        return "note"
    return "other"


def best_line(body: str, words: set[str], weight: dict, word_re) -> tuple[str, float]:
    """The line of `body` that holds the largest weighted share of `words`, and that share."""
    whole = sum(weight.get(word, 1.0) for word in words) or 1.0
    best, best_share = "", 0.0
    for line in body.split("\n"):
        held = set(word_re.findall(line.lower())) & words
        share = sum(weight.get(word, 1.0) for word in held) / whole
        if share > best_share:
            best, best_share = line.strip(), share
    return best, best_share


def phrase_near(body: str, line: str, window: int = 3) -> tuple[str | None, str | None]:
    """The first of `PHRASES` found on `line` or within `window` lines of it in `body`, and the line that holds it."""
    lines = body.split("\n")
    stripped = [candidate.strip() for candidate in lines]
    at = stripped.index(line) if line in stripped else None
    nearby = stripped[max(0, at - window):at + window + 1] if at is not None else [line]
    for name, pattern in PHRASES:
        for candidate in ([line] + [other for other in nearby if other != line]):
            if pattern.search(candidate):
                return name, candidate
    return None, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("--database-url-file", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--classes", type=Path, default=CLASSES)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--items-out", required=True, type=Path)
    parser.add_argument("--examples", type=int, default=20)
    parser.add_argument("--city", default="birmingham")
    args = parser.parse_args(argv)

    url = args.database_url_file.read_text().strip()
    os.environ.setdefault("DATABASE_URL", url)
    import psycopg2
    import psycopg2.extras

    from docket.analysis.agenda_match import is_heading
    from docket.analysis.agenda_parser import item_sections
    from docket.analysis.vote_item_match import (
        _CONSENT_RE,
        _HEADING_RE,
        _WORD_RE,
        TEXT_FLOOR,
        _items,
        _row_text,
        _scores,
        _weight,
        _words,
    )
    from docket.analysis.vote_passage import READER_VERSION, read_passages
    from docket.services.vote_passage_rematch import _groups, items_of

    started = datetime.now(timezone.utc)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                            check=False).stdout.strip()
    dirty = subprocess.run(["git", "status", "--short", "--", "src"], cwd=ROOT, capture_output=True, text=True,
                           check=False).stdout.strip()
    development = development_clips(args.classes)

    plan = json.loads(args.plan.read_text())
    plan_state = {meeting["clip"]: meeting["state"] for meeting in plan["meetings"]}
    held = {clip for clip, state in plan_state.items() if state == "held"}
    planned: set[int] = set()
    line_by_vote: dict[int, dict] = {}
    for line in plan["lines"]:
        line_by_vote[line["vote_id"]] = line
        if line["state"] == "new_link":
            planned.update(line["item_ids"])

    conn = psycopg2.connect(url)
    try:
        with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SELECT current_database() AS db, now() AS now")
            where = cur.fetchone()
            cur.execute(
                """SELECT m.id, m.external_id AS clip, m.meeting_date
                     FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id
                    WHERE mu.slug = %s AND m.external_id ~ '^[0-9]+$' AND m.meeting_date IS NOT NULL
                      AND EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = %s
                                     AND v.minutes_reader IS NULL)
                    ORDER BY m.meeting_date, m.id""",
                (args.city, MINUTES_SOURCE),
            )
            meetings = [dict(row) for row in cur.fetchall()]
            meeting_ids = [meeting["id"] for meeting in meetings]
            cur.execute(
                """SELECT id, meeting_id, item_number, title, description, is_consent, section
                     FROM agenda_items WHERE meeting_id = ANY(%s) ORDER BY meeting_id, id""",
                (meeting_ids,),
            )
            rows_of: dict[int, list[dict]] = defaultdict(list)
            for row in cur.fetchall():
                rows_of[row["meeting_id"]].append(dict(row))
            items = items_of(cur, meeting_ids)
            cur.execute(
                """SELECT DISTINCT vai.agenda_item_id FROM vote_agenda_items vai
                     JOIN agenda_items ai ON ai.id = vai.agenda_item_id
                    WHERE vai.is_active AND ai.meeting_id = ANY(%s)""",
                (meeting_ids,),
            )
            linked = {row["agenda_item_id"] for row in cur.fetchall()}
            cur.execute(
                """SELECT id, meeting_id, vote_role, passage_start, passage_end, passage_reader, declared_text
                     FROM votes WHERE meeting_id = ANY(%s) AND source = %s AND minutes_reader IS NULL
                    ORDER BY meeting_id, id""",
                (meeting_ids, MINUTES_SOURCE),
            )
            votes_of: dict[int, list[dict]] = defaultdict(list)
            for row in cur.fetchall():
                votes_of[row["meeting_id"]].append(dict(row))
    finally:
        conn.close()

    population = Counter()
    diagnosed: list[dict] = []
    sections_seen: Counter = Counter()
    for meeting in meetings:
        clip = str(meeting["clip"])
        rows = rows_of[meeting["id"]]
        population["meetings"] += 1
        population["rows"] += len(rows)
        if clip in held:
            population["held_meetings"] += 1
            population["held_rows"] += len(rows)
            continue
        meeting_items = items[meeting["id"]]
        heading_rows = sum(1 for row in rows if is_heading(row))
        population["headings"] += heading_rows
        population["items"] += len(meeting_items)
        population["items_linked"] += sum(1 for item in meeting_items if item["item_id"] in linked)
        population["items_planned_only"] += sum(
            1 for item in meeting_items if item["item_id"] in planned and item["item_id"] not in linked)
        unlinked = [item for item in meeting_items if item["item_id"] not in linked and item["item_id"] not in planned]
        if not unlinked:
            continue
        population["unlinked"] += len(unlinked)
        year = meeting["meeting_date"].isoformat()[:4]

        # The section above each row, from the stored rows (the nearest heading row above) and the cached agenda.
        above: dict[int, str | None] = {}
        last_heading = None
        for row in rows:
            if is_heading(row):
                last_heading = row["title"]
            else:
                above[row["id"]] = row["section"] or last_heading
        agenda_path = args.cache / "agendas" / f"{clip}.txt"
        agenda_sections = item_sections(agenda_path.read_text(encoding="utf-8")) if agenda_path.is_file() else {}

        # The minutes, as the matcher reads them.
        agenda = _items(meeting_items)
        place_of = {row_id: item.place for item in agenda for row_id in item.ids}
        groups = _groups(meeting_items)
        item_words = [_words(item.text) for item in agenda]
        weight = _weight(item_words)
        minutes_path = args.cache / "minutes" / f"minutes-{clip}.txt"
        text = minutes_path.read_text(encoding="utf-8") if minutes_path.is_file() else None
        units: list[dict] = []
        substretches: list[dict] = []
        went_over = False
        if text is not None:
            went_over = bool(_WENT_OVER_RE.search(text))
            passages = read_passages(text)
            indexes = {passage.index for passage in passages}
            by_span = {(vote["passage_start"], vote["passage_end"]): vote for vote in votes_of[meeting["id"]]
                       if vote["passage_reader"] == READER_VERSION}
            members: dict[int, list] = defaultdict(list)
            for passage in passages:
                key = passage.unit if (passage.unit in indexes and passage.role != "unknown") else passage.index
                members[key].append(passage)
            openers = {passage.index: passage for passage in passages}
            for key, group in members.items():
                opener = openers[key]
                body = "\n".join(text[passage.start:passage.declared_end] for passage in group)
                vote_ids = [by_span[(passage.start, passage.end)]["id"] for passage in group
                            if (passage.start, passage.end) in by_span]
                units.append({
                    "kind": "consent" if opener.role == "consent_block" else (
                        "procedural" if opener.role == "procedural" else "vote"),
                    "role": opener.role, "vote_ids": vote_ids, "body": body,
                    "scores": _scores(_words(body), item_words, weight),
                })
            bounds = []
            if passages:
                bounds.append((0, passages[0].start))
                bounds.extend((before.declared_end, after.start) for before, after in pairwise(passages))
                bounds.append((passages[-1].declared_end, len(text)))
            else:
                bounds.append((0, len(text)))
            for start, end in bounds:
                stretch = text[start:end]
                headings = list(_HEADING_RE.finditer(stretch))
                pieces = [(None, stretch[:headings[0].start()] if headings else stretch)]
                for heading, following in zip(headings, [*headings[1:], None]):
                    pieces.append((heading.group(0).strip(),
                                   stretch[heading.end():following.start() if following else len(stretch)]))
                for heading, body in pieces:
                    if not body.strip():
                        continue
                    substretches.append({
                        "heading": heading, "class": heading_class(heading) if heading else None, "body": body,
                        "scores": _scores(_words(body), item_words, weight),
                    })

        for item in unlinked:
            row_id = item["item_id"]
            place = place_of[row_id]
            title_line = (item["title"] or "").split("\n", 1)[0]
            after_marker = title_line[len(item["marker"]):] if item["marker"] and title_line.startswith(item["marker"]) else (
                title_line.replace(item["marker"], "", 1) if item["marker"] else title_line)
            description = item["description"] or ""
            text_of_row = _row_text(item)
            content_words = {word for word in _words(text_of_row) if word not in MARKER_WORDS and not word.isdigit()}
            group_rows = groups.get(row_id, frozenset({row_id}))
            group_linked = any(other in linked or other in planned for other in group_rows if other != row_id)
            index_section = section_class(above.get(row_id))
            agenda_section = AGENDA_SECTIONS.get(agenda_sections.get(item["printed_number"]) or "")
            section = agenda_section or index_section
            section_source = "agenda" if agenda_section else ("index" if index_section else None)
            sections_seen[(section or "none", section_source or "-")] += 1
            consent = bool(item["is_consent"]) or bool(_CONSENT_RE.search(item["marker"] or ""))
            marks = {
                "withdrawn": bool(_TITLE_WITHDRAWN_RE.search(after_marker) or _DESCRIPTION_WITHDRAWN_RE.search(description)),
                "tabled": bool(_TABLED_RE.search(title_line) and not _AFTER_RE.search(title_line)),
                "deferred": bool(_DEFERRED_MARK_RE.search(after_marker)),
                "carried_over": bool(_CARRIED_OVER_RE.search(after_marker)),
                "no_action": bool(_NO_ACTION_RE.search(after_marker)),
            }
            head = text_of_row[:300]
            notice = ("receiving" if _RECEIVING_RE.search(head) else "hearing_held" if _HEARING_HELD_RE.search(head)
                      else "notice" if _NOTICE_RE.search(head[:120]) else None)
            first_reading = bool(_FIRST_READING_RE.search(text_of_row)) or section == "first_reading"
            words = item_words[place]

            consent_score = max((unit["scores"][place] for unit in units if unit["kind"] == "consent"), default=0.0)
            vote_best = max(((unit["scores"][place], number) for number, unit in enumerate(units) if unit["kind"] == "vote"),
                            default=(0.0, None))
            disposing = [(sub["scores"][place], number) for number, sub in enumerate(substretches) if sub["class"] in DISPOSITIONS]
            disposition_best = max(disposing, default=(0.0, None))
            elsewhere = [(sub["scores"][place], number) for number, sub in enumerate(substretches) if sub["class"] not in DISPOSITIONS]
            elsewhere_best = max(elsewhere, default=(0.0, None))
            # Of the stretches the words stand in, the one with the highest score; ties in this order.
            standing = [(score, -order, name) for order, (score, name) in enumerate(
                ((consent_score, "consent"), (disposition_best[0], "disposition"), (vote_best[0], "vote"),
                 (elsewhere_best[0], "elsewhere"))) if score >= TEXT_FLOOR]
            best_kind = max(standing)[2] if standing else None

            kind, placing, detail = None, "", {}
            if group_linked:
                kind, placing = "duplicate_row", f"another row of printed number {item['printed_number']} is linked"
            elif len(content_words) < 3:
                kind, placing = "no_text", f"the row's text is {clean(text_of_row, 60)!r}: nothing to look for"
            elif marks["withdrawn"]:
                kind, placing = "agenda_withdrawn", f"agenda: {clean(after_marker, 90) or 'WITHDRAWN in the description'}"
            elif marks["tabled"]:
                kind, placing = "agenda_tabled", f"agenda: {clean(title_line, 120)}"
            elif marks["deferred"]:
                kind, placing = "agenda_deferred", f"agenda: {clean(after_marker, 120)}"
            elif marks["carried_over"]:
                kind, placing = "agenda_carried_over", f"agenda: {clean(after_marker, 120)}"
            elif marks["no_action"]:
                kind, placing = "agenda_no_action", f"agenda: {clean(after_marker, 120)}"
            elif section in NO_VOTE_SECTIONS:
                kind = f"section_{section}"
                placing = f"agenda ({section_source}): under {clean(above.get(row_id) if section_source == 'index' else agenda_sections.get(item['printed_number']), 100)}"
                detail = {"minutes_best": best_kind, "minutes_best_score": round(max(standing)[0], 3) if standing else 0.0}
            elif notice == "hearing_held":
                kind, placing = "hearing_held", f"agenda: the item is a hearing held: {clean(head, 100)}"
                detail = {"minutes_best": best_kind, "minutes_best_score": round(max(standing)[0], 3) if standing else 0.0}
            elif notice:
                kind, placing = "notice_received", f"agenda: the item is a {notice} communication: {clean(head, 90)}"
                detail = {"minutes_best": best_kind, "minutes_best_score": round(max(standing)[0], 3) if standing else 0.0}
            elif text is None:
                kind, placing = "no_minutes_text", "the minutes are not in the cache"
            elif (consent and consent_score >= TEXT_FLOOR) or (best_kind == "consent" and consent_score >= TEXT_FLOOR):
                unit = max((unit for unit in units if unit["kind"] == "consent"), key=lambda unit: unit["scores"][place])
                line, _share = best_line(unit["body"], words, weight, _WORD_RE)
                kind = "consent_in_stretch" if consent else "in_consent_stretch_unmarked"
                placing = f"consent vote {unit['vote_ids'][:1]} ({consent_score:.2f}): {clean(line, 120)}"
                detail = {"consent_vote_ids": unit["vote_ids"],
                          "consent_vote_state": [line_by_vote.get(v, {}).get("state") for v in unit["vote_ids"]],
                          "index_in_consent_block": index_section == "consent",
                          "also_disposed": disposition_best[0] >= TEXT_FLOOR, "also_in_a_vote": vote_best[0] >= TEXT_FLOOR}
            elif best_kind == "disposition":
                sub = substretches[disposition_best[1]]
                line, _share = best_line(sub["body"], words, weight, _WORD_RE)
                kind, placing = f"minutes_{sub['class']}", f"{clean(sub['heading'], 60)} | {clean(line, 120)}"
                detail = {"introduced_read": "INTRODUCED" in sub["heading"].upper(),
                          "also_in_consent_stretch": consent_score >= TEXT_FLOOR}
            elif best_kind == "vote":
                unit = units[vote_best[1]]
                line, _share = best_line(unit["body"], words, weight, _WORD_RE)
                vote_id = unit["vote_ids"][0] if unit["vote_ids"] else None
                plan_line = line_by_vote.get(vote_id) or {}
                state = plan_line.get("state")
                reason = plan_line.get("reason") or plan_line.get("method")
                kind = "in_a_vote"
                placing = f"vote {vote_id} ({unit['role']}; plan {state}/{reason}; {vote_best[0]:.2f}): {clean(line, 100)}"
                detail = {"vote_id": vote_id, "vote_role": unit["role"], "vote_state": state, "vote_reason": reason,
                          "vote_existing": [link["item_id"] for link in plan_line.get("existing", [])]}
            elif best_kind == "elsewhere":
                sub = substretches[elsewhere_best[1]]
                line, _share = best_line(sub["body"], words, weight, _WORD_RE)
                phrase, phrase_line = phrase_near(sub["body"], line)
                kind = "in_minutes_elsewhere"
                placing = (f"{'under ' + clean(sub['heading'], 40) + ' | ' if sub['heading'] else ''}{clean(line, 100)}"
                           + (f" ‖ {clean(phrase_line, 80)}" if phrase_line and phrase_line != line else ""))
                detail = {"phrase": phrase, "heading_class": sub["class"], "share": round(elsewhere_best[0], 3),
                          "consent_vote_read": any(unit["kind"] == "consent" for unit in units)}
            else:
                kind = "words_nowhere"
                best = max(consent_score, vote_best[0], disposition_best[0], elsewhere_best[0])
                placing = (f"nowhere (best stretch {best:.2f}); the minutes print ALL OTHER MATTERS WENT OVER" if went_over
                           else f"nowhere (best stretch {best:.2f})")
                detail = {"went_over": went_over, "best_share": round(best, 3),
                          "consent_vote_read": any(unit["kind"] == "consent" for unit in units)}
            diagnosed.append({
                "item_id": row_id, "clip": clip, "meeting_date": meeting["meeting_date"].isoformat(), "year": year,
                "development": clip in development, "printed_number": item["printed_number"], "marker": item["marker"],
                "is_consent": bool(item["is_consent"]), "consent": consent, "section": section,
                "section_source": section_source, "index_section": index_section,
                "index_heading": clean(above.get(row_id), 80) or None, "title_line": clean(title_line, 120),
                "agenda_section": agenda_sections.get(item["printed_number"]), "first_reading": first_reading,
                "notice": notice, "marks": marks, "content_words": len(content_words), "group_rows": sorted(group_rows),
                "consent_score": round(consent_score, 3), "vote_score": round(vote_best[0], 3),
                "disposition_score": round(disposition_best[0], 3), "elsewhere_score": round(elsewhere_best[0], 3),
                "kind": kind, "placing": placing[:200], "text": clean(text_of_row, 120), "detail": detail,
                "minutes_cached": text is not None, "went_over": went_over,
            })

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    with args.items_out.open("w") as handle:
        for entry in diagnosed:
            handle.write(json.dumps(entry, default=str) + "\n")

    report = render(args, diagnosed, population, sections_seen, where, commit, dirty, started, plan)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report)
    print(f"commit {commit} src {'dirty' if dirty else 'clean'}; database {where['db']} at {where['now'].isoformat()}")
    print(f"meetings={population['meetings']} held={population['held_meetings']} rows={population['rows']} "
          f"headings={population['headings']} items={population['items']} linked={population['items_linked']} "
          f"planned_only={population['items_planned_only']} unlinked={population['unlinked']}")
    counts = Counter(entry["kind"] for entry in diagnosed)
    print("kinds: " + " ".join(f"{kind}={counts[kind]}" for kind in KINDS if counts[kind]))
    print(f"report: {args.out}")
    print(f"items: {args.items_out} ({len(diagnosed)} lines)")
    return 0


VOCABULARY = (
    # value, the rule in words, the kinds it covers
    ("withdrawn", ("the agenda's title (or its description, in capitals) prints WITHDRAWN, or the minutes list the item "
                   "under `The following matters were withdrawn:`"), ("agenda_withdrawn", "minutes_withdrawn")),
    ("deferred", ("the agenda's title prints DEFERRED or CARRIED OVER as a mark, or the minutes list the item under "
                  "`THE FOLLOWING MATTER(S) WERE DEFERRED:` or `... INTRODUCED, READ, AND DEFERRED:`"),
     ("agenda_deferred", "agenda_carried_over", "minutes_deferred")),
    ("referred", "the minutes list the item under `THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:` (or `REFERRED:`)",
     ("minutes_referred",)),
    ("held_over", "the minutes list the item under `THE FOLLOWING MATTER(S) WERE HELD OVER:`", ("minutes_held_over",)),
    ("tabled", "the agenda's title prints TABLED and not AFTER", ("agenda_tabled",)),
    ("no_action", "the agenda's title prints NO ACTION", ("agenda_no_action",)),
    ("communication", ("the item stands under COMMUNICATIONS FROM THE MAYOR or FROM THE CITY CLERK, or its text begins "
                       "`Receiving` or prints NOTICE in capitals (a communication received, not a matter voted on)"),
     ("section_communications", "notice_received")),
    ("hearing", "the item's text begins `A public hearing` or `A public show cause hearing`: a hearing held, not a matter voted on",
     ("hearing_held",)),
    ("presentation", "the item stands under PRESENTATIONS, a PROCLAMATION heading, REQUESTS FROM THE PUBLIC or SPEAKERS",
     ("section_presentations", "section_proclamations", "section_public")),
    ("nomination", "the item stands under NOMINATIONS TO BOARDS AND AGENCIES or the announcement of their expirations",
     ("section_nominations",)),
    ("preliminary", ("the item stands under ROLL CALL, INVOCATION, PLEDGE OF ALLEGIANCE, MINUTES NOT READY or the conduct "
                     "of business, with no business heading after it"), ("section_preliminary",)),
)
NOT_A_REASON = {
    "duplicate_row": "a second row of a printed number whose first row carries the link: the merge of duplicate rows "
                     "(`D278` (c)), not a vote that was not taken",
    "consent_in_stretch": "the consent agenda's vote adopted it and the link is missing: the rulings plan's per-item "
                          "reading of the consent vote (`only_in_proposal`), not a vote that was not taken",
    "in_consent_stretch_unmarked": "the clerk printed the item among the matters the consent vote adopted, though the "
                                   "agenda does not mark it consent (the council made it part of the consent agenda "
                                   "at the meeting): a vote was taken and the link is missing, and no method of the "
                                   "matcher makes it, since `consent_section` takes marked items only; a rule for "
                                   "the matcher (the index's place between the consent headings, or the words in "
                                   "the consent stretch) is a plan of its own, not a value of this column",
    "in_a_vote": "a vote's own stretch holds the item's words: a vote was taken and the link is missing (the queue's "
                 "business), not a vote that was not taken",
    "no_text": "the row holds no text beyond its marker, so no rule can read it; the agenda PDF's text must be loaded "
               "on the row first (plan `birmingham-item-text-2008-2023` reached the rows whose numbers its parser "
               "matched)",
    "no_minutes_text": "the minutes are not in the cache; nothing of the minutes can be read",
    "in_minutes_elsewhere": "the clerk recorded the item with no roll call under no heading of disposition; the phrase "
                            "on the best line is counted below, and a value would need a rule per phrase the operator "
                            "accepts",
    "words_nowhere": "no stretch of the minutes holds the item's words; a value (`went_over`, from the clerk's blanket "
                     "`ALL OTHER MATTERS WENT OVER`) would be an inference about this item from a line that does not "
                     "name it, which `docs/PRINCIPLES.md` (source or silence) leaves to the operator",
}


def render(args, diagnosed, population, sections_seen, where, commit, dirty, started, plan) -> str:
    total = len(diagnosed)
    counts = Counter(entry["kind"] for entry in diagnosed)
    by_year: dict[str, Counter] = defaultdict(Counter)
    for entry in diagnosed:
        by_year[entry["year"]][entry["kind"]] += 1
    years = sorted(by_year)
    development_total = sum(1 for entry in diagnosed if entry["development"])
    share = lambda n: f"{100.0 * n / total:.1f}%" if total else "-"

    lines: list[str] = []
    out = lines.append
    out("# The no-vote diagnosis: why a Birmingham agenda item has no vote linked to it")
    out("")
    out(f"Plan `birmingham-vote-rematch`, M5. Written by `no_vote_diagnosis.py` beside this file, at commit `{commit}` "
        f"(`src/` {'dirty' if dirty else 'clean'}), on {started.strftime('%Y-%m-%d %H:%M')} UTC, read-only on the copy "
        f"`{where['db']}` (the operator's export of 2027-01-01T21:02:38Z, whose 2026 carries the 16 links M4's rehearsal "
        f"applied; the database's clock read {where['now'].isoformat()}), after the dry run's plan `{args.plan}` "
        f"(methods on: {', '.join(plan['methods_on'])}; reader `{plan['reader']}`), with the cache `{args.cache}`. "
        f"The command is in the script's docstring; the per-row file is `{args.items_out}`, one JSON line a row, "
        f"from which every count here can be checked. Nothing was written to the database.")
    out("")
    out("## What was counted")
    out("")
    out(f"The population is every row of `agenda_items` in a Birmingham meeting that holds minutes votes (`source` "
        f"`minutes_text`, no `minutes_reader`): {population['meetings']} meetings, {population['rows']} rows. The "
        f"{population['held_meetings']} meetings the plan holds (the twin clips) are left out with their "
        f"{population['held_rows']} rows, since the plan has no lines for them and so says nothing of what it would link. "
        f"Of the rest, {population['headings']} rows are headings (`is_heading`: no leading marker and no description) "
        f"and {population['items']} are items. {population['items_linked']} items carry an active link "
        f"(`vote_agenda_items.is_active`, any vote), {population['items_planned_only']} more would get one from the plan's "
        f"`new_link` lines, and {population['unlinked']} have neither: the items diagnosed here "
        f"({development_total} of them in development meetings, the rest in held-out and reserve meetings, whose rows "
        f"are counted but never quoted). The arithmetic: {population['headings']} + {population['items']} = "
        f"{population['headings'] + population['items']} = {population['rows']} - {population['held_rows']}; "
        f"{population['items_linked']} + {population['items_planned_only']} + {population['unlinked']} = "
        f"{population['items_linked'] + population['items_planned_only'] + population['unlinked']}; the kinds below "
        f"add to {total}.")
    out("")
    out("Each item is put in one kind; the script's docstring defines each. The kinds read from the agenda come first, "
        "in the order of the table, and the first that fits decides; then, among the stretches of the minutes the item's "
        "words stand in, the one with the highest score decides, ties in the order of the table, except that a marked "
        "consent item in the consent vote's stretch is `consent_in_stretch` whatever else holds it (the consent method "
        "keeps such an item). "
        "An item's words `stand in` a stretch of the minutes when its `text` score there, by the matcher's own "
        "`_scores` and `_weight` over the meeting's items, is at least `TEXT_FLOOR` (0.5), the consent method's rule. "
        "The section is read from `agenda_items.section` where filled (it is filled for no Birmingham row on the copy), "
        "else from the cached agenda text through `item_sections` (the agenda's printed order of business; the parser's "
        "list names the three business headings, the City Clerk's communications and the addendum), else from the nearest "
        "stored heading row above the item in the video index, which lists COMMUNICATIONS FROM THE MAYOR, PRESENTATIONS, "
        "NOMINATIONS and REQUESTS FROM THE PUBLIC where the agenda text prints those headings before the first item with "
        "no item under them.")
    out("")
    out("## Counts by kind")
    out("")
    out("| kind | items | share | consent | not consent | in development meetings |")
    out("|---|---:|---:|---:|---:|---:|")
    for kind in KINDS:
        if not counts[kind]:
            continue
        entries = [entry for entry in diagnosed if entry["kind"] == kind]
        consent_n = sum(1 for entry in entries if entry["consent"])
        out(f"| `{kind}` | {counts[kind]} | {share(counts[kind])} | {consent_n} | {len(entries) - consent_n} | "
            f"{sum(1 for entry in entries if entry['development'])} |")
    out(f"| all | {total} | 100% | {sum(1 for e in diagnosed if e['consent'])} | "
        f"{sum(1 for e in diagnosed if not e['consent'])} | {development_total} |")
    out("")
    out("## Counts by year and kind")
    out("")
    shown = [kind for kind in KINDS if counts[kind]]
    out("| year | items | " + " | ".join(f"`{kind}`" for kind in shown) + " |")
    out("|---|---:|" + "---:|" * len(shown))
    for year in years:
        row = by_year[year]
        out(f"| {year} | {sum(row.values())} | " + " | ".join(str(row[kind]) for kind in shown) + " |")
    out(f"| all | {total} | " + " | ".join(str(counts[kind]) for kind in shown) + " |")
    out("")
    out("## Breakdowns inside the kinds")
    out("")
    phrases = Counter(entry["detail"].get("phrase") or "(no phrase)" for entry in diagnosed if entry["kind"] == "in_minutes_elsewhere")
    out("`in_minutes_elsewhere`, by the clerk's phrase on the best line: " +
        ", ".join(f"{name} {n}" for name, n in phrases.most_common()) + ".")
    out("")
    read = Counter(("the reader found a consent vote" if entry["detail"].get("consent_vote_read") else
                    "the reader found no consent vote in the meeting") for entry in diagnosed if entry["kind"] == "in_minutes_elsewhere")
    out("`in_minutes_elsewhere`, by whether `read_passages` found the consent agenda's vote in the meeting: " +
        ", ".join(f"{name} {n}" for name, n in read.most_common()) + "; of the consent items in the kind, " +
        str(sum(1 for entry in diagnosed if entry["kind"] == "in_minutes_elsewhere" and entry["consent"]
                and not entry["detail"].get("consent_vote_read"))) + " are in a meeting where it found none.")
    out("")
    unmarked = [entry for entry in diagnosed if entry["kind"] == "in_consent_stretch_unmarked"]
    out(f"`in_consent_stretch_unmarked` ({len(unmarked)}): the stored index lists the row between the consent headings for "
        f"{sum(1 for e in unmarked if e['detail'].get('index_in_consent_block'))} of them; by the agenda's section: " +
        ", ".join(f"{name} {n}" for name, n in Counter(str(e["agenda_section"]) for e in unmarked).most_common()) +
        f"; the words also stand under a heading of disposition for {sum(1 for e in unmarked if e['detail'].get('also_disposed'))} "
        f"and in another vote's stretch for {sum(1 for e in unmarked if e['detail'].get('also_in_a_vote'))}; by the plan's state "
        f"of the consent vote: " + ", ".join(f"{name} {n}" for name, n in Counter(str(e["detail"].get("consent_vote_state")) for e in unmarked).most_common()) + ".")
    out("")
    nowhere_sections = Counter(f"{entry['index_section']}/{entry['agenda_section'] and AGENDA_SECTIONS.get(entry['agenda_section'])}"
                               for entry in diagnosed if entry["kind"] == "words_nowhere")
    out("`words_nowhere`, by the index's section and the agenda's: " +
        ", ".join(f"{name} {n}" for name, n in nowhere_sections.most_common(8)) + "; by whether the reader found a consent vote: " +
        ", ".join(f"{name} {n}" for name, n in Counter("found" if e["detail"].get("consent_vote_read") else "none"
                                                       for e in diagnosed if e["kind"] == "words_nowhere").most_common()) + ".")
    out("")
    vote_states = Counter(f"{entry['detail'].get('vote_state')}/{entry['detail'].get('vote_reason')}" for entry in diagnosed if entry["kind"] == "in_a_vote")
    out("`in_a_vote`, by the state and reason (or method) the plan gives the vote whose stretch holds the item's words: " +
        ", ".join(f"{name} {n}" for name, n in vote_states.most_common(14)) + ".")
    out("")
    nowhere = Counter("minutes print ALL OTHER MATTERS WENT OVER" if entry["detail"].get("went_over") else "no such line"
                      for entry in diagnosed if entry["kind"] == "words_nowhere")
    out("`words_nowhere`, by whether the meeting's minutes print `ALL OTHER MATTERS WENT OVER`: " +
        ", ".join(f"{name} {n}" for name, n in nowhere.most_common()) + ".")
    out("")
    introduced = Counter(("introduced, read and deferred" if entry["detail"].get("introduced_read") else "deferred")
                         for entry in diagnosed if entry["kind"] == "minutes_deferred")
    out("`minutes_deferred`, by the heading: " + ", ".join(f"{name} {n}" for name, n in introduced.most_common()) + ".")
    out("")
    first = Counter(entry["kind"] for entry in diagnosed if entry["first_reading"])
    out(f"Items marked or placed as a first reading (`[First Reading]` in the text, or the section INTRODUCTION AND FIRST "
        f"READING): {sum(first.values())}, by kind: " + ", ".join(f"`{k}` {n}" for k, n in first.most_common()) + ".")
    out("")
    notices = Counter(entry["notice"] for entry in diagnosed if entry["kind"] == "notice_received")
    out("`notice_received`, by what the text is: " + ", ".join(f"{name} {n}" for name, n in notices.most_common()) + ".")
    out("")
    agenda_kinds = [entry for entry in diagnosed if entry["kind"].startswith("section_") or entry["kind"] in ("notice_received", "hearing_held")]
    minutes_say = Counter(entry["detail"].get("minutes_best") or "nowhere" for entry in agenda_kinds)
    out(f"What the minutes say of the {len(agenda_kinds)} items the agenda's section or form decided (the stretch their words "
        f"stand best in, a check on the rule): " + ", ".join(f"{name} {n}" for name, n in minutes_say.most_common()) +
        "; by kind and stretch: " + ", ".join(f"`{kind}` in {name} {n}" for (kind, name), n in Counter(
            (entry["kind"], entry["detail"].get("minutes_best") or "nowhere") for entry in agenda_kinds).most_common()) + ".")
    out("")
    overlap = Counter(entry["kind"] for entry in diagnosed if entry["detail"].get("also_in_consent_stretch"))
    out("Items whose words stand in the consent vote's stretch too but better under a heading of disposition: " +
        ", ".join(f"`{kind}` {n}" for kind, n in overlap.most_common()) + ".")
    out("")
    out("The section read for every diagnosed item (class, source): " +
        ", ".join(f"{section} from {source} {n}" for (section, source), n in sections_seen.most_common()) + ".")
    out("")
    consent_votes = Counter(str(entry["detail"].get("consent_vote_state")) for entry in diagnosed if entry["kind"] == "consent_in_stretch")
    out("`consent_in_stretch`, by the plan's state of the consent vote: " + ", ".join(f"{name} {n}" for name, n in consent_votes.most_common()) + ".")
    out("")
    out("## Examples by kind, from development meetings only")
    out("")
    out(f"Up to {args.examples} a kind, spread over the years (every k-th item of the kind in clip order), each as the clip, "
        f"the printed number, the first 120 characters of the item's text, and the words of the agenda or the minutes that "
        f"place it (under 200 characters). No held-out or reserve meeting is quoted.")
    for kind in KINDS:
        entries = sorted((entry for entry in diagnosed if entry["kind"] == kind and entry["development"]),
                         key=lambda entry: (int(entry["clip"]), entry["item_id"]))
        if not entries:
            continue
        out("")
        out(f"### `{kind}` ({len(entries)} in development meetings)")
        out("")
        step = max(1, len(entries) // args.examples)
        chosen = entries[::step][:args.examples]
        for entry in chosen:
            number = entry["printed_number"] if entry["printed_number"] is not None else "-"
            out(f"- clip {entry['clip']}, item {number}: {entry['text']} — {entry['placing']}")
    out("")
    out("## A proposed vocabulary for `agenda_items.no_vote_reason`")
    out("")
    out("Each value below is assigned by a rule over the agenda's or the minutes' own words, as the kinds above read them; "
        "the share is of the items diagnosed. The kinds a value covers are named so the rule can be checked against the "
        "per-row file. The values are proposed, not decided: M6 writes the CHECK from what the operator approves.")
    out("")
    out("| value | rule | kinds covered | items | share |")
    out("|---|---|---|---:|---:|")
    covered = 0
    for value, rule, kinds in VOCABULARY:
        n = sum(counts[kind] for kind in kinds)
        covered += n
        out(f"| `{value}` | {rule} | {', '.join(f'`{kind}`' for kind in kinds)} | {n} | {share(n)} |")
    out(f"| covered | | | {covered} | {share(covered)} |")
    out("")
    near = Counter(entry["detail"].get("phrase") for entry in diagnosed
                   if entry["kind"] == "in_minutes_elsewhere" and entry["detail"].get("consent_vote_read"))
    out(f"Two rules the operator may add, weaker than the ones above because they read a clerk's sentence within three lines "
        f"of the item's printed words rather than a heading over them: `tabled` for an item the minutes say was laid on the "
        f"table or tabled with no roll call ({near.get('tabled', 0)} more items), and `deferred` for one the minutes say was "
        f"deferred in a sentence under no heading ({near.get('deferred', 0)} more); with them the covered share is "
        f"{share(covered + near.get('tabled', 0) + near.get('deferred', 0))}. `carried_over` and `no_action` are in the plan's "
        f"list and in no row's words: the agenda prints neither mark on the copy, and the minutes print `no action` for "
        f"{near.get('no_action', 0)} items.")
    out("")
    out("## The items no rule covers")
    out("")
    rest = total - covered
    out(f"{rest} items ({share(rest)}) get no value from the rules above. By kind:")
    out("")
    for kind, why in NOT_A_REASON.items():
        if not counts[kind]:
            continue
        entries = [entry for entry in diagnosed if entry["kind"] == kind]
        more = ""
        if kind == "in_consent_stretch_unmarked":
            more = (f" The stored index lists {sum(1 for e in entries if e['detail'].get('index_in_consent_block'))} of them "
                    f"between CONSIDERATION OF CONSENT AGENDA and APPROVAL OF CONSENT AGENDA, the clerk's own mark that the "
                    f"item was taken up as consent.")
        elif kind == "in_minutes_elsewhere":
            none = sum(1 for e in entries if not e["detail"].get("consent_vote_read"))
            more = (f" {none} of them are in a meeting where `read_passages` found no consent agenda's vote at all, so the "
                    f"consent matters the clerk printed stand in no vote's stretch: a question for the passage reader (plan "
                    f"`birmingham-vote-passages`), not a reason no vote was taken; the other {len(entries) - none} are the "
                    f"clerk's records with no roll call, by phrase: " +
                    ", ".join(f"{name} {n}" for name, n in Counter(e["detail"].get("phrase") or "(no phrase)" for e in entries
                                                                    if e["detail"].get("consent_vote_read")).most_common()) + ".")
        elif kind == "words_nowhere":
            more = (f" The minutes print `ALL OTHER MATTERS WENT OVER` for {sum(1 for e in entries if e['detail'].get('went_over'))} "
                    f"of them; the index lists {sum(1 for e in entries if e['index_section'] == 'consent')} between the consent "
                    f"headings.")
        out(f"- `{kind}`, {counts[kind]} ({share(counts[kind])}): {why}.{more}")
    out("")
    out("## Running it again")
    out("")
    out("The command is in the script's docstring; it reads the copy in one transaction declared read-only, needs the dry "
        "run's plan file and the cache, and writes the report and the per-row file where it is told. A later plan file "
        "(after an apply, or with more years) changes the population by the links it would write; the kinds and the "
        "rules do not move.")
    out("")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
