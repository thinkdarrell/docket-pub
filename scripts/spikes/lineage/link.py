"""Prototype linker of plan `birmingham-matter-linking-measured`, M2.

A measurement, not a feature: it reads the ``lineage`` schema of the
throwaway database that ``sql/load.sql`` fills from the export, writes three
tables of its own there (``lineage.fingerprints``, ``lineage.links``,
``lineage.matters``), and prints counts. It reads ``LINEAGE_DATABASE_URL``
only, and exits 2 unless that names ``docket_test_<8 hex>_lineage``.

Run from the worktree root:

    venv/bin/python -m scripts.spikes.lineage.link run
    venv/bin/python -m scripts.spikes.lineage.link report
    venv/bin/python -m scripts.spikes.lineage.link benchmarks
    venv/bin/python -m scripts.spikes.lineage.link matter 1
    venv/bin/python -m scripts.spikes.lineage.link sample [--salt S] [--only tier1]
    venv/bin/python -m scripts.spikes.lineage.link show <a> <b>

``lineage.links`` holds three kinds of row: ``link`` (a proposed link, with a
tier and a method), ``related`` (an item that only cites another; it never
joins a matter) and ``not_linked`` (a pointer that was read and made no
link, with the reason as its method and no second item).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import psycopg2
import psycopg2.extras

from docket.analysis.vote_resolution_extractor import _VOTE_RES_RE, _truncate_at_tally
from scripts.spikes.lineage import fingerprints as fp

RESEARCH = Path("docs/research/2026-12-20-item-lineage")
GRADES = RESEARCH / "grades"
AGENDA_TEXT = Path("data/lineage/agendas")

_DB_NAME_RE = re.compile(r"/docket_test_[0-9a-f]{8}_lineage(?:\?.*)?$")

# The prototype's own numbers, reported with the counts they produce.
COPY_DAYS = 21
COPY_CHARS = 200
COPY_MIN_CHARS = 20
SAME_TEXT_CHARS = 150
SAME_TEXT_MIN_CHARS = 40
TIER2_DAYS = 90
UNLINKED_DAYS = 90
RARE_WORD_MAX_ITEMS = 5
RARE_WORDS_SHARED = 3
DEFAULT_SALT = "2026-12-20"

# Every leading marker a stored title of an archived clip carries (plan
# `birmingham-matter-linking-measured`, M1, Decision Log).
_ANY_MARKER_RE = re.compile(
    r"^\s*(?:(?:CONSENT|ADDEND?UM|P)\b)?\s*(?:\([a-z]+\))?\s*ITEM\s+\d+\s*\.",
    re.IGNORECASE,
)
_CLOSING_NOTE_RE = re.compile(r"\bNOTE:\s+The following matters were withdrawn", re.IGNORECASE)
_GROUP_RE = re.compile(r"\[[^\]]*\]|\([^)]*\)")
_RARE_WORD_RE = re.compile(r"[a-z0-9]{5,}")

_MONTHS = {
    name: number
    for number, name in enumerate(
        ["january", "february", "march", "april", "may", "june", "july",
         "august", "september", "october", "november", "december"], start=1)
}
_MONTH_DAY_RE = re.compile(
    r"\b(" + "|".join(_MONTHS) + r")\s+(\d{1,2})(?:st|nd|rd|th)?\b", re.IGNORECASE
)


def connect():
    url = os.environ.get("LINEAGE_DATABASE_URL", "")
    if not _DB_NAME_RE.search(url):
        print("link: LINEAGE_DATABASE_URL must name docket_test_<8 hex>_lineage",
              file=sys.stderr)
        sys.exit(2)
    return psycopg2.connect(url)


def normalise(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def strip_marker(title: str) -> str:
    return _ANY_MARKER_RE.sub("", title or "", count=1)


def copy_key(title: str) -> str:
    return normalise(strip_marker(title))[:COPY_CHARS]


def same_text_key(title: str) -> str:
    return normalise(_GROUP_RE.sub(" ", strip_marker(title)))[:SAME_TEXT_CHARS]


def instrument_year(kind: str, number: str) -> int:
    """The two- or four-digit year a number carries, as a four-digit year.

    Birmingham writes an ordinance as year-serial (``26-50``, ``97-183``) and
    a resolution as serial-year (``1362-26``).
    """
    first, last = number.split("-")
    part = int(first if kind == "O" else last)
    if part >= 1000:
        return part
    return 2000 + part if part < 50 else 1900 + part


# ---------------------------------------------------------------- loading


class Data:
    """The export as the linker sees it."""

    def __init__(self, conn):
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM lineage.meetings")
        self.meetings = {r["id"]: r for r in cur.fetchall()}
        cur.execute("SELECT * FROM lineage.agenda_items ORDER BY id")
        self.all_items = {r["id"]: r for r in cur.fetchall()}
        for item in self.all_items.values():
            meeting = self.meetings[item["meeting_id"]]
            item["date"] = meeting["meeting_date"]
            text = fp.item_text(item["title"], item["description"])
            # The last item of an agenda read from the PDF is stored with the
            # agenda's closing note after it ("NOTE: The following matters were
            # withdrawn: ..."), which lists weed-lot cases of an earlier batch.
            # It is not the item's text; the count of items cut is reported.
            note = _CLOSING_NOTE_RE.search(text)
            item["closing_note_cut"] = bool(note)
            item["text"] = text[:note.start()].rstrip() if note else text
        cur.execute("SELECT * FROM lineage.votes ORDER BY id")
        self.votes = {r["id"]: r for r in cur.fetchall()}
        cur.execute("SELECT * FROM lineage.vote_agenda_items WHERE is_active ORDER BY id")
        self.vote_links = cur.fetchall()
        cur.execute("SELECT * FROM lineage.search_cards")
        self.cards = {r["agenda_item_id"]: r["card"] for r in cur.fetchall()}

        self.duplicates = self._find_copies()
        # Only items of council meetings are linked; a copy takes part in none.
        self.items = {
            i: item for i, item in self.all_items.items()
            if self.meetings[item["meeting_id"]]["meeting_type"] == "council"
            and i not in self.duplicates
        }
        self.by_date: dict[date, list[int]] = defaultdict(list)
        for i, item in self.items.items():
            self.by_date[item["date"]].append(i)

    def _find_copies(self) -> dict[int, int]:
        """item on an ``event-`` row -> the recorded meeting's item it copies."""
        recorded = [m for m in self.meetings.values()
                    if re.fullmatch(r"\d+", m["external_id"] or "")]
        newest = max(m["meeting_date"] for m in recorded)
        recorded_ids = {m["id"] for m in recorded}
        by_key: dict[str, list[tuple[date, int]]] = defaultdict(list)
        for i, item in self.all_items.items():
            if item["meeting_id"] in recorded_ids:
                key = copy_key(item["title"])
                if len(key) >= COPY_MIN_CHARS:
                    by_key[key].append((item["date"], i))
        copies: dict[int, int] = {}
        for i, item in self.all_items.items():
            meeting = self.meetings[item["meeting_id"]]
            if not (meeting["external_id"] or "").startswith("event-"):
                continue
            if not meeting["meeting_date"] < newest:
                continue
            key = copy_key(item["title"])
            if len(key) < COPY_MIN_CHARS:
                continue
            near = [(abs((d - item["date"]).days), other) for d, other in by_key.get(key, [])
                    if abs((d - item["date"]).days) <= COPY_DAYS]
            if near:
                copies[i] = min(near)[1]
        return copies


# ---------------------------------------------------------------- linking


def pair(a: int, b: int) -> tuple[int, int]:
    return (a, b) if a < b else (b, a)


def build(data: Data):
    """Returns (fingerprint rows, link rows). Pure of the database."""
    fprints: list[tuple] = []  # (item_id, kind, value, role, detail)
    cases: dict[int, list[str]] = {}
    insts: dict[int, list[fp.Instrument]] = {}
    codes: dict[int, list[fp.CodeSection]] = {}
    notes: dict[int, list[fp.HeldOver]] = {}
    for i, item in data.items.items():
        text = item["text"]
        cases[i] = fp.case_ids(text)
        insts[i] = fp.instruments(text)
        codes[i] = fp.code_sections(text)
        notes[i] = fp.held_over(text)
        for value in cases[i]:
            fprints.append((i, "case_id", value, None, None))
        for inst in insts[i]:
            fprints.append((i, "enacted_number", f"{inst.kind}:{inst.number}", inst.role, None))
        for code in codes[i]:
            fprints.append((i, "code_section", code.key, code.role, None))
        for note in notes[i]:
            fprints.append((i, "held_over", f"{note.from_date}>{note.to_date}", None, None))

    links: dict[tuple[int, int], dict] = {}  # proposed links, one per pair
    related: list[dict] = []
    not_linked: list[dict] = []

    def propose(a: int, b: int, tier: int, method: str, evidence: dict) -> None:
        key = pair(a, b)
        if data.items[a]["meeting_id"] == data.items[b]["meeting_id"]:
            return
        held = links.get(key)
        if held is None or tier < held["tier"]:
            links[key] = {"a": key[0], "b": key[1], "tier": tier, "method": method,
                          "evidence": evidence, "also": [] if held is None else
                          [held["method"]] + held["also"]}
        elif method != held["method"] and method not in held["also"]:
            held["also"].append(method)

    # Tier 1, case_id.
    by_case: dict[str, list[int]] = defaultdict(list)
    for i, values in cases.items():
        for value in values:
            by_case[value].append(i)
    shared: dict[tuple[int, int], list[str]] = defaultdict(list)
    for value, members in by_case.items():
        for x in range(len(members)):
            for y in range(x + 1, len(members)):
                shared[pair(members[x], members[y])].append(value)
    for (a, b), values in shared.items():
        kinds = sorted({v[:3] for v in values})
        propose(a, b, 1, "case_id", {
            "shared": sorted(values)[:12],
            "shared_count": len(values),
            "a_ids": {k: sum(1 for v in cases[a] if v.startswith(k)) for k in kinds},
            "b_ids": {k: sum(1 for v in cases[b] if v.startswith(k)) for k in kinds},
        })

    # Tier 1, enacted_number: which item was enacted under a kind and number.
    # Two resolvers, each recorded in the evidence. ``raw_text_rule`` is the
    # plan's: the last number before the first tally marker of the vote's
    # ``raw_text``. ``stored_column`` is production's own reading,
    # ``votes.resolution_number``, with the kind taken from the word that
    # precedes that number somewhere in ``raw_text``; it was added before the
    # draw because ``raw_text`` is a window that often opens inside the vote
    # before, whose tally then cuts the text ahead of this vote's heading.
    enacted: dict[tuple[str, str], dict[tuple[int, int], set[str]]] = defaultdict(dict)
    vote_items: dict[int, list[int]] = defaultdict(list)
    for row in data.vote_links:
        vote_items[row["vote_id"]].append(row["agenda_item_id"])

    def enact(kind: str, number: str, vote_id: int, resolver: str) -> None:
        for item_id in vote_items.get(vote_id, []):
            if item_id in data.items:
                enacted[(kind, number)].setdefault((item_id, vote_id), set()).add(resolver)

    def clean(number: str) -> str:
        return number.lstrip("ROro-").replace("/", "-")

    def kind_of(match) -> str:
        return "O" if match.group(0).lower().startswith("ordinance") else "R"

    for vote_id, vote in data.votes.items():
        if vote["source"] != "minutes_text" or not vote["raw_text"]:
            continue
        matches = list(_VOTE_RES_RE.finditer(_truncate_at_tally(vote["raw_text"])))
        if matches:
            enact(kind_of(matches[-1]), clean(matches[-1].group("num")), vote_id,
                  "raw_text_rule")
        if vote["resolution_number"]:
            stored = clean(vote["resolution_number"])
            kinds = {kind_of(m) for m in _VOTE_RES_RE.finditer(vote["raw_text"])
                     if clean(m.group("num")) == stored}
            if len(kinds) == 1:
                enact(kinds.pop(), stored, vote_id, "stored_column")

    hub_counts: Counter = Counter()
    for a, mentions in insts.items():
        for inst in mentions:
            if inst.role == fp.SAME_MATTER:
                hub_counts[(inst.kind, inst.number)] += 1
            earlier = [(b, v, sorted(how))
                       for (b, v), how in enacted.get((inst.kind, inst.number), {}).items()
                       if data.items[b]["date"] < data.items[a]["date"]]
            # An item is enacted under a number of its own meeting's year. A vote
            # whose passage only names an older instrument (the one it amends)
            # would otherwise make the amending item the "enacting" one.
            year = instrument_year(inst.kind, inst.number)
            found = [f for f in earlier if data.items[f[0]]["date"].year == year]
            for b in sorted({f[0] for f in earlier} - {f[0] for f in found}):
                not_linked.append({"a": a, "method": "enacted_number_year_mismatch",
                                   "evidence": {"instrument": f"{inst.kind}:{inst.number}",
                                                "role": inst.role, "candidate": b}})
            in_window = year in (2025, 2026)
            if not found:
                reason = ("enacted_number_unresolved_in_window" if in_window
                          else "enacted_number_outside_window")
                not_linked.append({"a": a, "method": reason, "role": inst.role,
                                   "evidence": {"instrument": f"{inst.kind}:{inst.number}",
                                                "role": inst.role}})
                continue
            # One row per enacted item: the vote the plan's rule found, else the first.
            per_item: dict[int, tuple[int, list[str]]] = {}
            for b, vote_id, how in sorted(found, key=lambda f: ("raw_text_rule" not in f[2], f[1])):
                held = per_item.get(b)
                if held is None:
                    per_item[b] = (vote_id, how)
                else:
                    per_item[b] = (held[0], sorted(set(held[1]) | set(how)))
            for b, (vote_id, how) in per_item.items():
                adopted = data.meetings[data.items[b]["meeting_id"]]["minutes_adopted_at"]
                late_days = None
                if adopted is not None:
                    late_days = (adopted.date() - data.items[a]["date"]).days
                evidence = {"instrument": f"{inst.kind}:{inst.number}", "role": inst.role,
                            "citing": a, "enacted": b, "vote": vote_id, "resolver": how,
                            "minutes_adopted": str(adopted.date()) if adopted else None,
                            "days_adopted_after_citing_meeting": late_days}
                if inst.role == fp.SAME_MATTER:
                    propose(a, b, 1, "enacted_number", evidence)
                else:
                    related.append({"a": pair(a, b)[0], "b": pair(a, b)[1],
                                    "method": "enacted_number_cites", "evidence": evidence})

    # Tier 1, held-over pointers.
    for a, item_notes in notes.items():
        for note in item_notes:
            candidates = [c for c in data.by_date.get(note.from_date, []) if c != a]
            a_codes = {c.key for c in codes[a] if c.role == fp.SAME_MATTER}
            by_code = [c for c in candidates
                       if a_codes & {x.key for x in codes[c] if x.role == fp.SAME_MATTER}]
            a_key = same_text_key(data.items[a]["title"])
            by_text = [c for c in candidates
                       if len(a_key) >= SAME_TEXT_MIN_CHARS
                       and same_text_key(data.items[c]["title"]) == a_key]
            base = {"from": str(note.from_date), "to": str(note.to_date),
                    "candidates_on_from_date": len(candidates)}
            if len(by_code) == 1:
                b = by_code[0]
                both = sorted(a_codes & {x.key for x in codes[b] if x.role == fp.SAME_MATTER})
                propose(a, b, 1, "held_over_code_section", dict(base, code=both))
            elif len(by_text) == 1:
                propose(a, by_text[0], 1, "held_over_same_text",
                        dict(base, same_text_chars=len(a_key)))
            elif len(by_code) > 1 or len(by_text) > 1:
                not_linked.append({"a": a, "method": "held_over_ambiguous",
                                   "evidence": dict(base, by_code=by_code, by_text=by_text)})
            else:
                not_linked.append({"a": a, "method": "held_over_unresolved", "evidence": base})

    # Tier 2, a shared amended code section within 90 days.
    by_code_key: dict[str, list[int]] = defaultdict(list)
    for i, values in codes.items():
        for code in values:
            if code.role == fp.SAME_MATTER:
                by_code_key[code.key].append(i)
    for key, members in by_code_key.items():
        for x in range(len(members)):
            for y in range(x + 1, len(members)):
                a, b = members[x], members[y]
                gap = abs((data.items[a]["date"] - data.items[b]["date"]).days)
                if gap == 0 or gap > TIER2_DAYS:
                    continue
                held = links.get(pair(a, b))
                if held is not None and held["tier"] == 1:
                    continue
                if held is not None and held["method"] == "code_section_90d":
                    held["evidence"]["code"].append(key)
                    continue
                propose(a, b, 2, "code_section_90d", {"code": [key], "days_apart": gap})

    # Tier 3, a search card's refers_to sentence.
    for a, card in data.cards.items():
        if a not in data.items:
            continue
        refers = ((card or {}).get("refers_to") or {}).get("text")
        if not refers:
            continue
        when = refers_to_date(refers, data.items[a]["date"])
        if when is None:
            not_linked.append({"a": a, "method": "refers_to_no_date",
                               "evidence": {"refers_to": refers}})
            continue
        names = card_names(card)
        qualifying = []
        for c in data.by_date.get(when, []):
            if c == a:
                continue
            other = card_names(data.cards.get(c) or {})
            text = data.items[c]["text"].lower()
            hit = sorted(n for n in names if n in other or n in text)
            if hit:
                qualifying.append((c, hit))
        base = {"refers_to": refers, "date": str(when),
                "candidates_on_date": len(data.by_date.get(when, []))}
        if len(qualifying) == 1:
            b, hit = qualifying[0]
            if pair(a, b) in links:
                links[pair(a, b)]["also"].append("card_refers_to")
            else:
                propose(a, b, 3, "card_refers_to", dict(base, names=hit))
        elif len(qualifying) > 1:
            not_linked.append({"a": a, "method": "refers_to_ambiguous",
                               "evidence": dict(base, qualifying=[q[0] for q in qualifying])})
        else:
            not_linked.append({"a": a, "method": "refers_to_no_candidate", "evidence": base})

    hubs = sorted(((n, k) for k, n in hub_counts.items() if n >= 3), reverse=True)
    return fprints, list(links.values()), related, not_linked, hubs


def card_names(card: dict) -> set[str]:
    out: set[str] = set()
    for entry in (card or {}).get("names") or []:
        for value in [entry.get("name")] + list(entry.get("variants") or []):
            if value and value.strip():
                out.add(value.strip().lower())
    return out


def refers_to_date(text: str, meeting: date) -> date | None:
    lowered = text.lower()
    if "two weeks ago" in lowered:
        return meeting - timedelta(days=14)
    if any(p in lowered for p in ("last week", "the previous week", "a week ago")):
        return meeting - timedelta(days=7)
    m = _MONTH_DAY_RE.search(text)
    if m:
        month, day = _MONTHS[m.group(1).lower()], int(m.group(2))
        for year in (meeting.year, meeting.year - 1):
            try:
                when = date(year, month, day)
            except ValueError:
                return None
            if when < meeting:
                return when
    return None


def groups(item_ids, link_rows, max_tier: int) -> list[list[int]]:
    """Connected groups of two or more items, largest first."""
    parent = {i: i for i in item_ids}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for row in link_rows:
        if row["tier"] <= max_tier:
            parent[find(row["a"])] = find(row["b"])
    members: dict[int, list[int]] = defaultdict(list)
    for i in item_ids:
        members[find(i)].append(i)
    out = [sorted(m) for m in members.values() if len(m) > 1]
    out.sort(key=lambda m: (-len(m), m[0]))
    return out


# ---------------------------------------------------------------- commands


def cmd_run() -> int:
    conn = connect()
    data = Data(conn)
    fprints, links, related, not_linked, hubs = build(data)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS lineage.fingerprints, lineage.links, lineage.matters")
    cur.execute("CREATE TABLE lineage.fingerprints (item_id int, kind text, value text, "
                "role text, detail text)")
    cur.execute("CREATE TABLE lineage.links (row_kind text, a int, b int, tier int, "
                "method text, evidence jsonb)")
    cur.execute("CREATE TABLE lineage.matters (grouping text, matter_no int, item_id int)")
    psycopg2.extras.execute_values(
        cur, "INSERT INTO lineage.fingerprints VALUES %s", fprints, page_size=2000)
    rows = [("link", r["a"], r["b"], r["tier"], r["method"],
             json.dumps(dict(r["evidence"], also=r["also"]) if r["also"] else r["evidence"]))
            for r in links]
    rows += [("related", r["a"], r["b"], None, r["method"], json.dumps(r["evidence"]))
             for r in related]
    rows += [("not_linked", r["a"], None, None, r["method"], json.dumps(r["evidence"]))
             for r in not_linked]
    rows += [("duplicate_copy", i, of, None, "duplicate_copy", json.dumps({}))
             for i, of in data.duplicates.items()]
    rows += [("hub", None, None, None, f"{k[0]}:{k[1]}", json.dumps({"items": n}))
             for n, k in hubs]
    psycopg2.extras.execute_values(
        cur, "INSERT INTO lineage.links VALUES %s", rows, page_size=2000)
    matter_rows = []
    for name, max_tier in (("tier1", 1), ("tiers1-2", 2), ("tiers1-3", 3)):
        for number, members in enumerate(groups(data.items, links, max_tier), start=1):
            matter_rows += [(name, number, i) for i in members]
    psycopg2.extras.execute_values(
        cur, "INSERT INTO lineage.matters VALUES %s", matter_rows, page_size=2000)
    conn.commit()
    print(f"run: {len(fprints)} fingerprints, {len(links)} links, {len(related)} related, "
          f"{len(not_linked)} not linked, {len(data.duplicates)} copies")
    return 0


def _fetch(cur, sql: str, args=()):
    cur.execute(sql, args)
    return cur.fetchall()


def cmd_report() -> int:
    conn = connect()
    data = Data(conn)
    cur = conn.cursor()
    council = [m for m in data.meetings.values() if m["meeting_type"] == "council"]
    council_items = [i for i in data.all_items.values()
                     if data.meetings[i["meeting_id"]]["meeting_type"] == "council"]
    council_copies = [i for i in data.duplicates
                      if data.meetings[data.all_items[i]["meeting_id"]]["meeting_type"] == "council"]
    print(f"items: {len(council_items)} in {len(council)} meetings; "
          f"{len(data.duplicates)} flagged duplicate_copy "
          f"({len(council_copies)} of them on council meetings; a copy shares the first "
          f"{COPY_CHARS} normalised characters of title with an item of a recorded meeting "
          f"within {COPY_DAYS} days)")

    cut = [i for i in council_items if i["closing_note_cut"]]
    print(f"items: {len(cut)} council items are stored with the agenda's closing note "
          f"(\"NOTE: The following matters were withdrawn\") after their own text; the "
          f"note is cut off before fingerprints are read")

    f = Counter()
    for kind, role, n in _fetch(cur, "SELECT kind, role, count(*) FROM lineage.fingerprints "
                                     "GROUP BY 1, 2"):
        f[(kind, role)] = n
    print(f"fingerprints: case_id {f[('case_id', None)]}, "
          f"enacted_number same_matter {f[('enacted_number', 'same_matter')]} "
          f"cites {f[('enacted_number', 'cites')]}, "
          f"code_section same_matter {f[('code_section', 'same_matter')]} "
          f"cites {f[('code_section', 'cites')]}, held_over {f[('held_over', None)]}")

    m = Counter()
    for kind, method, n in _fetch(cur, "SELECT row_kind, method, count(*) FROM lineage.links "
                                       "GROUP BY 1, 2"):
        m[(kind, method)] = n
    L = lambda name: m[("link", name)]  # noqa: E731
    N = lambda name: m[("not_linked", name)]  # noqa: E731
    print(f"tier 1: case_id {L('case_id')}, enacted_number {L('enacted_number')}, "
          f"held_over_code_section {L('held_over_code_section')}, "
          f"held_over_same_text {L('held_over_same_text')}")
    print(f"tier 2: code_section_90d {L('code_section_90d')}")
    print(f"tier 3: card_refers_to {L('card_refers_to')}")
    print(f"related: {m[('related', 'enacted_number_cites')]}")
    unresolved = Counter()
    for method, role, n in _fetch(cur, "SELECT method, evidence->>'role', count(*) FROM "
                                       "lineage.links WHERE row_kind = 'not_linked' AND "
                                       "method LIKE 'enacted_number%%' GROUP BY 1, 2"):
        unresolved[(method, role)] = n
    print(f"not linked: held_over_ambiguous {N('held_over_ambiguous')}, "
          f"held_over_unresolved {N('held_over_unresolved')}, "
          f"refers_to_ambiguous {N('refers_to_ambiguous')}, "
          f"refers_to_no_date {N('refers_to_no_date')}, "
          f"enacted_number_unresolved_in_window "
          f"{unresolved[('enacted_number_unresolved_in_window', 'same_matter')]}, "
          f"enacted_number_outside_window "
          f"{unresolved[('enacted_number_outside_window', 'same_matter')]}")
    print(f"not linked, beyond the plan's list: refers_to_no_candidate "
          f"{N('refers_to_no_candidate')} (a date was read and no item of that date "
          f"shares a name); mentions with role cites that resolved to no item: "
          f"in window {unresolved[('enacted_number_unresolved_in_window', 'cites')]}, "
          f"outside {unresolved[('enacted_number_outside_window', 'cites')]}")

    print(f"not linked, enacted_number_year_mismatch: {N('enacted_number_year_mismatch')} "
          f"(a vote's passage names the number and the voted item's meeting is not of the "
          f"number's year; each is also counted in the unresolved lines above)")
    parts = []
    for name, label in (("tier1", "tier 1"), ("tiers1-2", "tiers 1-2"), ("tiers1-3", "tiers 1-3")):
        sizes = [n for (n,) in _fetch(cur, "SELECT count(*) FROM lineage.matters WHERE "
                                           "grouping = %s GROUP BY matter_no", (name,))]
        parts.append(f"{label} {len(sizes)} (largest {max(sizes) if sizes else 0})")
    print("matters: " + "; ".join(parts))
    sizes = Counter(n for (n,) in _fetch(cur, "SELECT count(*) FROM lineage.matters WHERE "
                                              "grouping = 'tier1' GROUP BY matter_no"))
    print("matters, tier 1 by size: " + ", ".join(
        f"{size} items x {count}" for size, count in sorted(sizes.items())))

    hubs = _fetch(cur, "SELECT method, (evidence->>'items')::int FROM lineage.links "
                       "WHERE row_kind = 'hub' ORDER BY 2 DESC, 1")
    if not hubs:
        print("hubs: none (no number is cited with a same-matter verb by three or more items)")
    for number, n in hubs:
        print(f"hubs: {number} cited by {n} items")

    late = [d for (d,) in _fetch(cur, "SELECT (evidence->>'days_adopted_after_citing_meeting')::int "
                                      "FROM lineage.links WHERE row_kind = 'link' AND "
                                      "method = 'enacted_number'")]
    after = [d for d in late if d is not None and d > 0]
    median = statistics.median(after) if after else 0
    print(f"late: of {len(late)} enacted_number links, {len(after)} had minutes adopted "
          f"after the citing meeting, median {median} days")
    how = Counter()
    for kind, resolver in _fetch(cur, "SELECT row_kind, evidence->>'resolver' FROM lineage.links "
                                      "WHERE method IN ('enacted_number', 'enacted_number_cites')"):
        how[(kind, resolver)] += 1
    print("enacted_number by resolver: " + "; ".join(
        f"{kind} {resolver} {n}" for (kind, resolver), n in sorted(how.items())))

    weeks = sorted({m_["meeting_date"].isocalendar()[:2] for m_ in council})
    per_week: dict[str, Counter] = defaultdict(Counter)
    for kind, a, b, tier, method in _fetch(cur, "SELECT row_kind, a, b, tier, method FROM "
                                                "lineage.links WHERE row_kind IN "
                                                "('link', 'not_linked')"):
        if kind == "link":
            later = max(data.items[a]["date"], data.items[b]["date"])
            per_week[f"tier {tier}"][later.isocalendar()[:2]] += 1
        elif method in ("held_over_ambiguous", "held_over_unresolved", "refers_to_ambiguous"):
            per_week["not linked"][data.items[a]["date"].isocalendar()[:2]] += 1
    parts = []
    for label in ("tier 1", "tier 2", "tier 3", "not linked"):
        counts = [per_week[label][w] for w in weeks]
        parts.append(f"{label} median {statistics.median(counts):g} max {max(counts)}")
    print("weekly: " + "; ".join(parts) + f" (over the {len(weeks)} ISO weeks that hold a "
          f"council meeting)")
    return 0


BENCHMARKS = [
    ("1 parking fines and its sibling",
     [[58893, 58990, 59026], [58894, 58989, 59025]]),
    ("2 Kelvyn Felder ordinance", [[58824, 58874]]),
    ("3 Huffman Road rezoning", [[61883, 62781]]),
    ("4 short-term rentals", None),  # filled from the export by text
    ("5 weed lots", [[63109], [63166]]),
]


def benchmark_groups(data: Data):
    out = []
    for name, expected in BENCHMARKS:
        extra: list[int] = []
        if expected is None:
            recent = {i: item["text"].lower() for i, item in data.items.items()
                      if item["date"] >= date(2026, 11, 1)}
            chapter23 = sorted(i for i, t in recent.items()
                               if "chapter 23" in t and "short-term rentals" in t)
            companion = sorted(i for i, t in recent.items()
                               if "zoning regulations for short-term rentals" in t)
            licence = companion + sorted(i for i, t in recent.items()
                                         if "97-183" in t and "naics 531" in t)
            expected = [chapter23] + [[i] for i in licence if i not in chapter23]
        if name.startswith("3"):
            extra = [62832]
        out.append((name, expected, extra))
    return out


def cmd_benchmarks() -> int:
    conn = connect()
    data = Data(conn)
    cur = conn.cursor()
    for grouping in ("tier1", "tiers1-2", "tiers1-3"):
        matter_of = dict(_fetch(cur, "SELECT item_id, matter_no FROM lineage.matters "
                                     "WHERE grouping = %s", (grouping,)))
        print(f"== grouping {grouping}")
        for name, expected, extra in benchmark_groups(data):
            verdicts = []
            landed = {}
            for group in expected:
                for i in group:
                    landed[i] = matter_of.get(i)
            merged = False
            for x, gx in enumerate(expected):
                for gy in expected[x + 1:]:
                    mx = {landed[i] for i in gx} - {None}
                    my = {landed[i] for i in gy} - {None}
                    if mx & my:
                        merged = True
            joined = all(
                len(group) == 1 or (None not in {landed[i] for i in group}
                                    and len({landed[i] for i in group}) == 1)
                for group in expected)
            verdicts.append("MERGED SIBLINGS" if merged else
                            "joined as expected" if joined else "missed")
            print(f"benchmark {name}: {verdicts[0]}")
            for group in expected:
                for i in group:
                    item = data.all_items.get(i)
                    if item is None:
                        print(f"    item {i}: not in the export")
                        continue
                    where = f"matter {landed[i]}" if landed[i] else "in no matter"
                    print(f"    item {i} ({item['date']}): {where}")
                print("    --")
            for i in extra:
                flag = "flagged duplicate_copy of " + str(data.duplicates[i]) \
                    if i in data.duplicates else "not flagged"
                item = data.all_items.get(i)
                kind = data.meetings[item["meeting_id"]]["meeting_type"] if item else "?"
                print(f"    copy {i}: {flag}; its meeting is typed {kind}, so it is "
                      f"{'not ' if i not in data.items else ''}among the linked items")
    return 0


def cmd_matter(number: int, grouping: str = "tier1") -> int:
    conn = connect()
    data = Data(conn)
    cur = conn.cursor()
    members = [i for (i,) in _fetch(cur, "SELECT item_id FROM lineage.matters WHERE "
                                         "grouping = %s AND matter_no = %s ORDER BY item_id",
                                    (grouping, number))]
    print(f"matter {number} of grouping {grouping}: {len(members)} items")
    members.sort(key=lambda i: (data.items[i]["date"], i))
    for i in members:
        item = data.items[i]
        links = _fetch(cur, "SELECT a, b, method FROM lineage.links WHERE row_kind = 'link' "
                            "AND (a = %s OR b = %s) ORDER BY 1, 2", (i, i))
        by = Counter(method for _, _, method in links)
        print(f"  {i} {item['date']} [{', '.join(f'{k} {v}' for k, v in sorted(by.items()))}] "
              f"{strip_marker(item['title'] or '').strip()[:150]!r}")
    return 0


def _md5_order(salt: str, rows):
    def key(row):
        a, b = pair(row["a"], row["b"])
        return hashlib.md5(f"{salt}:{a}-{b}".encode()).hexdigest()
    return sorted(rows, key=key)


def _holds_verdict(path: Path) -> bool:
    if not path.exists():
        return False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and json.loads(line).get("verdict"):
            return True
    return False


def _write_grades(path: Path, rows, note: str | None) -> None:
    lines = []
    if note:
        lines.append(json.dumps({"note": note}))
    for row in rows:
        lines.append(json.dumps({
            "a": row["a"], "b": row["b"], "tier": row["tier"], "method": row["method"],
            "evidence": row["evidence"], "verdict": "", "quote_a": "", "source_a": "",
            "quote_b": "", "source_b": "", "note": ""}, ensure_ascii=False))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def unlinked_candidates(data: Data, excluded: set[tuple[int, int]]):
    """Unlinked same-subject pairs: a sampling device, not a linking rule."""
    in_items: Counter = Counter()
    words_of: dict[int, set[str]] = {}
    for i, item in data.all_items.items():
        words = set(_RARE_WORD_RE.findall(item["text"].lower()))
        words_of[i] = words
        in_items.update(words)
    by_word: dict[str, list[int]] = defaultdict(list)
    for i in data.items:
        for word in words_of[i]:
            if in_items[word] <= RARE_WORD_MAX_ITEMS:
                by_word[word].append(i)
    shared: dict[tuple[int, int], list[str]] = defaultdict(list)
    for word, members in by_word.items():
        for x in range(len(members)):
            for y in range(x + 1, len(members)):
                shared[pair(members[x], members[y])].append(word)
    out = []
    for (a, b), words in shared.items():
        if len(words) < RARE_WORDS_SHARED or (a, b) in excluded:
            continue
        gap = abs((data.items[a]["date"] - data.items[b]["date"]).days)
        if gap == 0 or gap > UNLINKED_DAYS:
            continue
        out.append({"a": a, "b": b, "tier": None, "method": "unlinked_rare_words",
                    "evidence": {"rare_words": sorted(words)[:12],
                                 "rare_word_count": len(words), "days_apart": gap}})
    return out


def cmd_sample(salt: str, only: str | None) -> int:
    conn = connect()
    data = Data(conn)
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT a, b, tier, method, evidence FROM lineage.links WHERE row_kind = 'link'")
    links = cur.fetchall()
    cur.execute("SELECT a, b FROM lineage.links WHERE row_kind = 'related'")
    related = {pair(r["a"], r["b"]) for r in cur.fetchall()}
    GRADES.mkdir(parents=True, exist_ok=True)

    draws: dict[str, tuple[list, str | None]] = {}
    tier1 = _md5_order(salt, [r for r in links if r["tier"] == 1])
    picked, seen = [], set()
    for method in ("case_id", "enacted_number", "held_over_code_section", "held_over_same_text"):
        for row in [r for r in tier1 if r["method"] == method][:20]:
            picked.append(row)
            seen.add((row["a"], row["b"]))
    for row in tier1:
        if len(picked) >= 60:
            break
        if (row["a"], row["b"]) not in seen:
            picked.append(row)
            seen.add((row["a"], row["b"]))
    draws["tier1"] = (picked, None if len(tier1) >= 50 else
                      f"tier 1 proposed {len(tier1)} links; all of them are here")
    for tier in (2, 3):
        rows = _md5_order(salt, [r for r in links if r["tier"] == tier])
        draws[f"tier{tier}"] = (rows[:60], None if len(rows) >= 50 else
                                f"tier {tier} proposed {len(rows)} links; all of them are here")
    excluded = {pair(r["a"], r["b"]) for r in links} | related
    candidates = _md5_order(salt, unlinked_candidates(data, excluded))
    draws["unlinked"] = (candidates[:60], None if len(candidates) >= 50 else
                         f"{len(candidates)} unlinked same-subject pairs exist; all are here")

    status = 0
    for name, (rows, note) in draws.items():
        if only and name != only:
            continue
        path = GRADES / f"{name}.jsonl"
        if _holds_verdict(path):
            print(f"sample: {path} holds a verdict; not overwritten")
            status = 1
            continue
        _write_grades(path, rows, note)
        methods = Counter(r["method"] for r in rows)
        print(f"sample: {path}: {len(rows)} pairs drawn with salt {salt} "
              f"({', '.join(f'{k} {v}' for k, v in sorted(methods.items()))})")
    print(f"sample: unlinked same-subject candidates: {len(candidates)}")
    return status


def agenda_passage(data: Data, item_id: int, chars: int = 1500) -> tuple[str, str]:
    """For a grader: the agenda PDF's text at this item, and the file it is in."""
    item = data.all_items[item_id]
    clip = data.meetings[item["meeting_id"]]["external_id"]
    path = AGENDA_TEXT / f"agenda-{clip}.txt"
    if not path.exists():
        return "", ""
    text = path.read_text(encoding="utf-8", errors="replace")
    flat = re.sub(r"\s+", " ", text)
    title = re.sub(r"\s+", " ", _GROUP_RE.sub(" ", strip_marker(item["title"] or ""))).strip()
    for size in (60, 40, 25):
        probe = title[:size]
        if len(probe) >= 20 and probe in flat:
            at = flat.index(probe)
            return flat[max(0, at - 80):at + chars], f"file:sources/agenda-{clip}.txt"
    return "", f"file:sources/agenda-{clip}.txt (item not located)"


def cmd_show(ids: list[int], chars: int) -> int:
    conn = connect()
    data = Data(conn)
    for i in ids:
        item = data.all_items[i]
        meeting = data.meetings[item["meeting_id"]]
        print(f"--- item {i}: {meeting['meeting_date']} clip {meeting['external_id']} "
              f"{meeting['meeting_type']} no. {item['item_number']}")
        print("TITLE: " + re.sub(r"\s+", " ", item["title"] or ""))
        if item["description"] and item["description"].strip() != (item["title"] or "").strip():
            print("DESC: " + re.sub(r"\s+", " ", item["description"])[:chars])
        passage, source = agenda_passage(data, i, chars)
        if source:
            print(f"AGENDA ({source}): {passage}")
        card = data.cards.get(i)
        if card and (card.get("refers_to") or {}).get("text"):
            print("CARD refers_to: " + card["refers_to"]["text"])
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    command, rest = argv[0], argv[1:]
    if command == "run":
        return cmd_run()
    if command == "report":
        return cmd_report()
    if command == "benchmarks":
        return cmd_benchmarks()
    if command == "matter":
        grouping = rest[1] if len(rest) > 1 else "tier1"
        return cmd_matter(int(rest[0]), grouping)
    if command == "sample":
        salt, only = DEFAULT_SALT, None
        while rest:
            flag = rest.pop(0)
            if flag == "--salt":
                salt = rest.pop(0)
            elif flag == "--only":
                only = rest.pop(0)
        return cmd_sample(salt, only)
    if command == "show":
        chars = 1500
        if "--chars" in rest:
            at = rest.index("--chars")
            chars = int(rest[at + 1])
            del rest[at:at + 2]
        return cmd_show([int(x) for x in rest], chars)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
