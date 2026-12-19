"""The golden set of item summaries: its file, its capture, and the
old-against-new comparison (plan `item-summaries-say-only-the-text`, M5).

`tests/fixtures/golden_summaries/cases.json` holds the faulty lines the
research of 2026-12-18 quotes, as cases without item text, and a
`controls` object. `capture` fills each case's `items`, and the controls,
from a database, read-only; `compare` runs each captured item through
Stage 1 and Stage 2 as the code stands, without the response cache, and
`render_report` writes the stored ("old") lines beside the new ones with a
count per kind of fault. The counts are aids: a `forbid` phrase is matched
anywhere in a line and `truncated` is a guess from a line's length and its
last character, so the report is written to be read (decision `0028`).

`scripts/golden_summaries.py` is the command line. Nothing here writes to
a database: `capture` opens the module's only transaction and only reads,
and `compare` opens no connection at all (both stages run with
`use_cache=False`). The database and the model modules are imported inside
the functions that use them, so loading and checking the file needs
neither.
"""

from __future__ import annotations

import copy
import datetime
import json
import pathlib
from decimal import Decimal
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from docket.ai.rewrite_guard import dollar_figures, is_title_only, unsupported_figures

DEFAULT_CASES = (pathlib.Path(__file__).resolve().parents[3]
                 / "tests" / "fixtures" / "golden_summaries" / "cases.json")

# A case's own failure type: what the comparison document says is wrong
# with the quoted line, tested by the case's `forbid` and `require_any`.
CASE_TYPES = ("unsupported_detail", "stage_misstated", "wrong_amount",
              "amount_role", "wrong_party")
# Computed for every captured item, whatever its case.
COMPUTED_TYPES = ("unsupported_dollar_figure", "over_length", "truncated",
                  "why_on_title_only")
# An item with no new headline is counted under exactly one of these.
NO_HEADLINE_TYPES = ("text_fallback", "marked_procedural", "model_error")
# A control's stored lines fail none of these.
CONTROL_CHECKS = ("unsupported_dollar_figure", "over_length", "truncated")
# Which test of the comparison document a case comes from; `production` is
# a line read from the production database and in neither test.
TESTS = ("agenda", "minutes", "production")

# The caps of `ItemRewrite` and of the columns (migration 020).
HEADLINE_MAX = 80
WHY_MAX = 280
_WHOLE_ENDINGS = ('.', '?', '!', '"', "'", '\u201d', '\u2019', ')', ']')

_CASE_FIELDS = ("id", "test", "dates", "find", "take", "failure_type", "quoted",
                "said", "forbid", "require_any", "items")
_ITEM_FIELDS = ("item_id", "meeting_date", "city_name", "title", "description",
                "sponsor", "dollars_amount", "topic", "is_consent",
                "policy_badge_slugs", "old")
_OLD_FIELDS = ("headline", "why_it_matters", "ai_rewrite_version",
               "ai_rewrite_voice", "processing_status")

_LOCAL_TZ = ZoneInfo("America/Chicago")


# ---------------------------------------------------------------------------
# The file
# ---------------------------------------------------------------------------

def _is_str_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def _check_item(item, where: str) -> None:
    if not isinstance(item, dict):
        raise ValueError(f"{where}: an item is not an object")
    for field in _ITEM_FIELDS:
        if field not in item:
            raise ValueError(f"{where}: item {item.get('item_id', '?')} lacks {field}")
    if not isinstance(item["old"], dict):
        raise ValueError(f"{where}: item {item['item_id']}: old is not an object")
    for field in _OLD_FIELDS:
        if field not in item["old"]:
            raise ValueError(f"{where}: item {item['item_id']}: old lacks {field}")


def load_cases(path) -> dict:
    """Read and validate the golden set. Raises ``ValueError`` naming the
    file, the case and the field for anything out of shape."""
    path = pathlib.Path(path)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"{path}: not JSON: {e}") from e
    if not isinstance(doc, dict):
        raise ValueError(f"{path}: the file is not a JSON object")
    for field in ("version", "source", "cases", "controls"):
        if field not in doc:
            raise ValueError(f"{path}: the file lacks {field}")
    if doc["version"] != 1:
        raise ValueError(f"{path}: version is {doc['version']!r}; this code reads version 1")
    if not isinstance(doc["cases"], list):
        raise ValueError(f"{path}: cases is not a list")

    seen: set[str] = set()
    for n, case in enumerate(doc["cases"], start=1):
        if not isinstance(case, dict):
            raise ValueError(f"{path}: case {n} is not an object")
        name = case.get("id")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{path}: case {n} lacks id")
        where = f"{path}: case {name!r}"
        if name in seen:
            raise ValueError(f"{where}: duplicate id")
        seen.add(name)
        for field in _CASE_FIELDS:
            if field not in case:
                raise ValueError(f"{where} lacks {field}")
        if case["test"] not in TESTS:
            raise ValueError(f"{where}: test is {case['test']!r}; one of {', '.join(TESTS)}")
        if case["failure_type"] not in CASE_TYPES:
            raise ValueError(
                f"{where}: unknown failure_type {case['failure_type']!r}; "
                f"one of {', '.join(CASE_TYPES)}")
        if not _is_str_list(case["dates"]) or not case["dates"]:
            raise ValueError(f"{where}: dates is not a list of ISO dates")
        for day in case["dates"]:
            try:
                datetime.date.fromisoformat(day)
            except ValueError:
                raise ValueError(f"{where}: dates holds {day!r}, not an ISO date") from None
        if not _is_str_list(case["find"]) or not case["find"]:
            raise ValueError(f"{where}: find is not a list of fragments")
        if type(case["take"]) is not int or case["take"] < 1:
            raise ValueError(f"{where}: take is not a whole number of 1 or more")
        for field in ("quoted", "said"):
            if not isinstance(case[field], str) or not case[field].strip():
                raise ValueError(f"{where}: {field} is empty")
        for field in ("forbid", "require_any"):
            if not _is_str_list(case[field]):
                raise ValueError(f"{where}: {field} is not a list of phrases")
        if not case["forbid"] and not case["require_any"]:
            raise ValueError(
                f"{where}: forbid and require_any are both empty, so no line could fail")
        if not isinstance(case["items"], list):
            raise ValueError(f"{where}: items is not a list")
        for item in case["items"]:
            _check_item(item, where)

    controls = doc["controls"]
    if not isinstance(controls, dict) or "take" not in controls or "items" not in controls:
        raise ValueError(f"{path}: controls lacks take or items")
    if type(controls["take"]) is not int or controls["take"] < 0:
        raise ValueError(f"{path}: controls: take is not a whole number")
    if not isinstance(controls["items"], list):
        raise ValueError(f"{path}: controls: items is not a list")
    for item in controls["items"]:
        _check_item(item, f"{path}: controls")
    return doc


def save_cases(path, cases: dict) -> None:
    """Write the golden set as `load_cases` reads it."""
    pathlib.Path(path).write_text(
        json.dumps(cases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def summary_line(cases: dict) -> str:
    """The line `check` prints."""
    with_items = sum(1 for c in cases["cases"] if c["items"])
    items = sum(len(c["items"]) for c in cases["cases"])
    return (f"golden summaries: {len(cases['cases'])} cases, {with_items} with captured "
            f"items, {items} items, {len(cases['controls']['items'])} controls")


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def item_view(item: dict, *, meeting_date: datetime.date | None = None):
    """A captured item as the object both stages read: the attributes the
    worker's claim query gives an item, with `meeting_date` replaced when
    one is given."""
    amount = item.get("dollars_amount")
    day = item.get("meeting_date")
    return SimpleNamespace(
        id=item.get("item_id"),
        city_name=item.get("city_name") or "Unknown",
        title=item.get("title"),
        description=item.get("description"),
        sponsor=item.get("sponsor"),
        dollars_amount=Decimal(amount) if amount is not None else None,
        topic=item.get("topic"),
        is_consent=item.get("is_consent"),
        meeting_date=meeting_date or (datetime.date.fromisoformat(day) if day else None),
        source_type="agenda",
        raw_text=None,
    )


def _has_text(value) -> bool:
    return bool(value and value.strip())


def _looks_cut(line, cap: int) -> bool:
    """A line that sits at its cap or one character under it and does not
    end as a whole sentence does. A guess: a whole line that happens to end
    there is counted too."""
    if not line:
        return False
    return len(line) in (cap - 1, cap) and not line.rstrip().endswith(_WHOLE_ENDINGS)


def computed_types(headline, why_it_matters, item: dict) -> list[str]:
    """The computed failure types the two lines fail for this item, in the
    order of ``COMPUTED_TYPES``. The dollar verdict is the pipeline's: the
    guard's reader with no tolerance, and, as in ``settle_rewrite``, the
    `why_it_matters` of a title-only item is not read for figures (code
    removes that line; ``why_on_title_only`` counts it)."""
    view = item_view(item)
    title_only = is_title_only(view)
    failed = []
    checked_why = None if title_only else why_it_matters
    if (unsupported_figures(headline, view.title, view.description)
            or unsupported_figures(checked_why, view.title, view.description)):
        failed.append("unsupported_dollar_figure")
    if len(headline or "") > HEADLINE_MAX or len(why_it_matters or "") > WHY_MAX:
        failed.append("over_length")
    if _looks_cut(headline, HEADLINE_MAX) or _looks_cut(why_it_matters, WHY_MAX):
        failed.append("truncated")
    if title_only and _has_text(why_it_matters):
        failed.append("why_on_title_only")
    return failed


def check_text(case: dict | None, headline, why_it_matters, item: dict | None = None) -> list[str]:
    """The failure types a headline and a why_it_matters fail.

    The case's own type, when any `forbid` phrase occurs in the two lines
    joined (ignoring case) or when `require_any` is not empty and none of
    its phrases occurs; with no text at all there is nothing to check and
    the case's type is not returned. With an item, the computed types as
    well. `case` is ``None`` for a control.
    """
    failed: list[str] = []
    lines = [s for s in (headline, why_it_matters) if _has_text(s)]
    if case is not None and lines:
        text = " ".join(lines).lower()
        forbidden = any(p.lower() in text for p in case["forbid"])
        required = case["require_any"]
        lacking = bool(required) and not any(p.lower() in text for p in required)
        if forbidden or lacking:
            failed.append(case["failure_type"])
    if item is not None:
        failed.extend(computed_types(headline, why_it_matters, item))
    return failed


# ---------------------------------------------------------------------------
# Capture
# ---------------------------------------------------------------------------

_CAPTURE_SQL = """
    SELECT ai.id, m.meeting_date, ai.title, ai.description, ai.sponsor,
           ai.dollars_amount, ai.topic, ai.is_consent, ai.headline,
           ai.why_it_matters, ai.ai_rewrite_version, ai.ai_rewrite_voice,
           ai.processing_status::text AS processing_status
      FROM agenda_items ai
      JOIN meetings m ON m.id = ai.meeting_id
     WHERE m.municipality_id = %s
       AND m.is_hidden = FALSE
       AND m.meeting_date = ANY(%s::date[])
     ORDER BY m.meeting_date, ai.id
"""


def holds_items(cases: dict) -> bool:
    return bool(cases["controls"]["items"]) or any(c["items"] for c in cases["cases"])


def _captured(row: dict, city_name: str, slugs: list[str]) -> dict:
    amount = row["dollars_amount"]
    return {
        "item_id": row["id"],
        "meeting_date": row["meeting_date"].isoformat(),
        "city_name": city_name,
        "title": row["title"],
        "description": row["description"],
        "sponsor": row["sponsor"],
        "dollars_amount": str(amount) if amount is not None else None,
        "topic": row["topic"],
        "is_consent": row["is_consent"],
        "policy_badge_slugs": list(slugs),
        "old": {
            "headline": row["headline"],
            "why_it_matters": row["why_it_matters"],
            "ai_rewrite_version": row["ai_rewrite_version"],
            "ai_rewrite_voice": row["ai_rewrite_voice"],
            "processing_status": row["processing_status"],
        },
    }


def capture(cases: dict, city_slug: str, *, recapture: bool = False) -> dict:
    """Fill every case's `items`, and the controls, from the database, and
    return the filled set; `cases` is not changed and nothing is written.

    One SELECT reads every item of the city's visible meetings on the
    cases' dates with its stored summary; the matching is done here. A case
    takes, in order of meeting date then item id, the first `take` items of
    its dates whose stored headline, why_it_matters and title, joined by
    spaces, hold every `find` fragment ignoring case, skipping any item an
    earlier case took; a case with no match stays empty. The controls are
    `completed` items with a stored headline that no case took and whose
    stored lines fail none of ``CONTROL_CHECKS``: of `controls.take`, the
    larger half (eight of fifteen) are the first whose title or description
    holds a dollar sign, and the rest the first that hold none.

    Raises ``ValueError`` when the set already holds items and `recapture`
    is false, and for a city slug the database does not hold.
    """
    if holds_items(cases) and not recapture:
        raise ValueError(
            "the golden set already holds captured items; --recapture replaces them "
            "(the old lines they record are then the lines stored today)")

    from docket.db import db_cursor
    from docket.services.badges import get_enabled_policy_slugs

    dates = sorted({day for case in cases["cases"] for day in case["dates"]})
    with db_cursor() as cur:
        cur.execute("SELECT id, name FROM municipalities WHERE slug = %s", [city_slug])
        city = cur.fetchone()
        if city is None:
            raise ValueError(f"no city with the slug {city_slug!r}")
        cur.execute(_CAPTURE_SQL, [city["id"], dates])
        rows = [dict(row) for row in cur.fetchall()]
    slugs = list(get_enabled_policy_slugs(city["id"]))

    filled = copy.deepcopy(cases)
    taken: set[int] = set()
    for case in filled["cases"]:
        case["items"] = []
        days = set(case["dates"])
        fragments = [f.lower() for f in case["find"]]
        for row in rows:
            if len(case["items"]) >= case["take"]:
                break
            if row["id"] in taken or row["meeting_date"].isoformat() not in days:
                continue
            haystack = " ".join(
                [row["headline"] or "", row["why_it_matters"] or "", row["title"] or ""]).lower()
            if all(f in haystack for f in fragments):
                taken.add(row["id"])
                case["items"].append(_captured(row, city["name"], slugs))

    take = filled["controls"]["take"]
    want = {True: (take + 1) // 2, False: take // 2}
    picked: dict[bool, list[dict]] = {True: [], False: []}
    for row in rows:
        if row["id"] in taken or row["processing_status"] != "completed":
            continue
        if not _has_text(row["headline"]):
            continue
        has_dollar = "$" in ((row["title"] or "") + " " + (row["description"] or ""))
        if len(picked[has_dollar]) >= want[has_dollar]:
            continue
        item = _captured(row, city["name"], slugs)
        if set(computed_types(row["headline"], row["why_it_matters"], item)) & set(CONTROL_CHECKS):
            continue
        picked[has_dollar].append(item)
    filled["controls"]["items"] = picked[True] + picked[False]
    return filled


def capture_lines(cases: dict) -> list[str]:
    """What `capture` prints for a filled set: one line per case, a line for
    each captured item whose stored lines do not fail its case's own check
    (the fragment found another item, or the check is too weak; the
    operator reads these), and the controls' count."""
    lines = []
    for case in cases["cases"]:
        if not case["items"]:
            lines.append(f"not found {case['id']}")
            continue
        lines.append(f"captured {case['id']}: {len(case['items'])} item(s)")
        for item in case["items"]:
            old = item["old"]
            if case["failure_type"] not in check_text(case, old["headline"], old["why_it_matters"]):
                lines.append(
                    f"old text passes its own check: {case['id']} item {item['item_id']}")
    lines.append(f"captured controls: {len(cases['controls']['items'])} item(s)")
    return lines


# ---------------------------------------------------------------------------
# The comparison
# ---------------------------------------------------------------------------

def run_item(item: dict, *, as_upcoming: bool = False) -> dict:
    """Run one captured item through Stage 1 and Stage 2 as the code stands,
    with `use_cache=False`, so no database is opened and no answer written
    under an older prompt is returned.

    Returns the new `headline`, `why_it_matters`, `is_substantive` and
    `text_fallback`, Stage 1's `procurement_method`, the `voice` of the
    prompt sent, `calls` (the model calls the item took, counted from the
    usage the stage modules emit: two with no retry, three with one),
    `cost_usd` (from the same usage; a model the price list lacks counts as
    zero and is named in `unpriced`), `error` (the text of an
    ``AIPermanentRowError``, else ``None``) and `call_failed` (the text of
    an Anthropic API error, else ``None``). With `as_upcoming` the item's
    meeting date is today in Chicago, so the forward prompt is used.

    The second Stage 2 call the pipeline makes when Stage 2 calls an item
    procedural against Stage 1's facts (``reconcile_stages``) is not made
    here; such an item is counted ``marked_procedural``.
    """
    import anthropic

    from docket.ai.exceptions import AIPermanentRowError
    from docket.ai.extraction import extract_facts_for_item
    from docket.ai.pricing import calculate_cost_usd, usage_capture
    from docket.ai.rewrite import rewrite_item, select_item_voice

    today = datetime.datetime.now(_LOCAL_TZ).date() if as_upcoming else None
    view = item_view(item, meeting_date=today)
    result = {
        "headline": None, "why_it_matters": None, "is_substantive": None,
        "text_fallback": None, "procurement_method": None,
        "voice": select_item_voice(view)[1],
        "calls": 0, "cost_usd": 0.0, "unpriced": [], "error": None, "call_failed": None,
    }
    with usage_capture() as emitted:
        try:
            facts, _model = extract_facts_for_item(view, use_cache=False)
            method = facts.procurement_method
            result["procurement_method"] = getattr(method, "value", method)
            rewrite, _model = rewrite_item(
                view, facts, list(item.get("policy_badge_slugs") or []), use_cache=False)
            result["headline"] = rewrite.headline
            result["why_it_matters"] = rewrite.why_it_matters
            result["is_substantive"] = rewrite.is_substantive
            result["text_fallback"] = rewrite.text_fallback
        except AIPermanentRowError as e:
            result["error"] = str(e)
        except anthropic.APIError as e:
            result["call_failed"] = f"{type(e).__name__}: {e}"
    result["calls"] = len(emitted)
    for model, usage in emitted:
        try:
            result["cost_usd"] += calculate_cost_usd(model, usage)
        except KeyError:
            if model not in result["unpriced"]:
                result["unpriced"].append(model)
    return result


def outcome(new: dict) -> str:
    """What became of one item: `headline` when there is a new headline to
    check, else exactly one of `call_failed`, `model_error`,
    `marked_procedural` and `text_fallback`."""
    if new.get("call_failed"):
        return "call_failed"
    if new.get("error"):
        return "model_error"
    if not new.get("is_substantive"):
        return "marked_procedural"
    if new.get("text_fallback") or not _has_text(new.get("headline")):
        return "text_fallback"
    return "headline"


def select_items(cases: dict, *, limit: int, case_id: str | None = None) -> list[tuple]:
    """At most `limit` captured items in file order, the cases' items and
    then the controls, as (case or ``None``, item). With `case_id`, that
    case's items alone. Raises ``ValueError`` for an id the set lacks."""
    if case_id is not None:
        chosen = [c for c in cases["cases"] if c["id"] == case_id]
        if not chosen:
            raise ValueError(f"no case with the id {case_id!r}")
        pairs = [(case, item) for case in chosen for item in case["items"]]
    else:
        pairs = [(case, item) for case in cases["cases"] for item in case["items"]]
        pairs += [(None, item) for item in cases["controls"]["items"]]
    return pairs[:limit]


def compare(cases: dict, *, limit: int, case_id: str | None = None,
            as_upcoming: bool = False, run=None) -> list[dict]:
    """Run the selected items and return one result per item: its `case`
    (``None`` for a control), its `item`, `new` (what ``run_item``
    returned), `outcome`, and the failure types its old and new lines fail.
    One item's error does not stop the run."""
    run = run or run_item
    results = []
    for case, item in select_items(cases, limit=limit, case_id=case_id):
        new = run(item, as_upcoming=as_upcoming)
        old = item["old"]
        became = outcome(new)
        results.append({
            "case": case,
            "item": item,
            "new": new,
            "outcome": became,
            "old_types": check_text(case, old["headline"], old["why_it_matters"], item),
            # With no new headline there is no text, and no type is failed.
            "new_types": check_text(case, new["headline"], new["why_it_matters"], item),
        })
    return results


def _holds_figure(headline, why_it_matters) -> bool:
    return bool(dollar_figures(headline) or dollar_figures(why_it_matters))


def tally(results: list[dict]) -> dict:
    """The counts of a comparison.

    `types`: for the cases' items, how many old and how many new lines fail
    each of a case's own types and each computed type. An item with no new
    headline is counted under no type and under exactly one of
    `no_headline`'s three. `call_failed` counts the items whose model call
    could not be made (an API error), which are in no other count.
    `controls`: for the control items, `became_procedural`,
    `text_fallback`, `model_error`, `lost_figure` (the old lines held a
    dollar figure and the new lines, which exist, hold none) and the
    computed types on the new lines. `calls`, `retried` (items that took
    more than two calls), `fell_back` and its share are over every item
    run.
    """
    cased = [r for r in results if r["case"] is not None]
    controls = [r for r in results if r["case"] is None]
    types = {name: {"old": 0, "new": 0} for name in CASE_TYPES + COMPUTED_TYPES}
    for r in cased:
        for name in r["old_types"]:
            types[name]["old"] += 1
        for name in r["new_types"]:
            types[name]["new"] += 1
    control_counts = {name: 0 for name in
                      ("became_procedural", "text_fallback", "model_error", "lost_figure")
                      + COMPUTED_TYPES}
    for r in controls:
        if r["outcome"] == "marked_procedural":
            control_counts["became_procedural"] += 1
        elif r["outcome"] in ("text_fallback", "model_error"):
            control_counts[r["outcome"]] += 1
        elif r["outcome"] == "headline":
            old, new = r["item"]["old"], r["new"]
            if (_holds_figure(old["headline"], old["why_it_matters"])
                    and not _holds_figure(new["headline"], new["why_it_matters"])):
                control_counts["lost_figure"] += 1
            for name in r["new_types"]:
                control_counts[name] += 1
    fell_back = sum(1 for r in results if r["outcome"] == "text_fallback")
    return {
        "items": len(results),
        "case_items": len(cased),
        "control_items": len(controls),
        "types": types,
        "no_headline": {name: sum(1 for r in cased if r["outcome"] == name)
                        for name in NO_HEADLINE_TYPES},
        "call_failed": sum(1 for r in results if r["outcome"] == "call_failed"),
        "controls": control_counts,
        "calls": sum(r["new"]["calls"] for r in results),
        "retried": sum(1 for r in results if r["new"]["calls"] > 2),
        "fell_back": fell_back,
        "fell_back_share": (fell_back / len(results)) if results else 0.0,
        "cost_usd": sum(r["new"]["cost_usd"] for r in results),
        "unpriced": sorted({m for r in results for m in r["new"].get("unpriced", [])}),
    }


def format_counts(counts: dict) -> str:
    """The count table and the run's totals as plain lines, which `compare`
    prints."""
    lines = [(f"golden summaries: {counts['items']} items run "
              f"({counts['case_items']} of cases, {counts['control_items']} controls)"),
             f"  {'failure type':<28}{'old':>5}{'new':>5}"]
    for name, n in counts["types"].items():
        lines.append(f"  {name:<28}{n['old']:>5}{n['new']:>5}")
    lines.append("  no new headline (items of cases):")
    for name, n in counts["no_headline"].items():
        lines.append(f"  {name:<28}{'':>5}{n:>5}")
    lines.append("  controls:")
    for name, n in counts["controls"].items():
        lines.append(f"  {name:<28}{'':>5}{n:>5}")
    lines.append(f"model calls: {counts['calls']}")
    lines.append(f"items that took a retry: {counts['retried']}")
    lines.append(f"items that took the fallback: {counts['fell_back']} of {counts['items']} "
                 f"({counts['fell_back_share']:.0%})")
    cost = f"cost: ${counts['cost_usd']:.4f}"
    if counts["unpriced"]:
        cost += f" (not priced: {', '.join(counts['unpriced'])})"
    lines.append(cost)
    if counts["call_failed"]:
        lines.append(f"items whose model call failed: {counts['call_failed']}")
    return "\n".join(lines)


def _quote(value) -> str:
    return value if _has_text(value) else "(none)"


def render_report(cases: dict, results: list[dict]) -> str:
    """The comparison as Markdown: the count table, old against new per
    failure type, then the controls' counts, then one block per item."""
    counts = tally(results)
    out = [
        "# Golden summaries: old against new",
        "",
        (f"Cases from `{cases['source']}`. {counts['items']} items run: "
         f"{counts['case_items']} of cases and {counts['control_items']} controls. "
         f"Model calls: {counts['calls']}. Items that took a retry: {counts['retried']}. "
         f"Items that took the fallback: {counts['fell_back']} of {counts['items']} "
         f"({counts['fell_back_share']:.0%}). Cost: ${counts['cost_usd']:.4f}."),
        "",
        ("The counts are aids, not verdicts: a `forbid` phrase is matched anywhere in a "
         "line, and `truncated` is a guess from a line's length and last character. "
         "Read the items below."),
        "",
        "## Counts, items of cases",
        "",
        "| Failure type | Old | New |",
        "|---|---|---|",
    ]
    for name, n in counts["types"].items():
        out.append(f"| {name} | {n['old']} | {n['new']} |")
    out += ["", "Items of cases with no new headline, each under exactly one:", "",
            "| No new headline | Items |", "|---|---|"]
    for name, n in counts["no_headline"].items():
        out.append(f"| {name} | {n} |")
    if counts["call_failed"]:
        out += ["", ("Items whose model call failed (an API error; in no other count): "
                     f"{counts['call_failed']}.")]
    out += ["", "## Counts, controls", "",
            f"{counts['control_items']} control items, whose stored lines fail no computed check.",
            "", "| Control count | Items |", "|---|---|"]
    for name, n in counts["controls"].items():
        out.append(f"| {name} | {n} |")
    out += ["", "## Items", ""]
    for r in results:
        case, item, new = r["case"], r["item"], r["new"]
        old = item["old"]
        label = case["id"] if case is not None else "control"
        out.append(f"### {label}: item {item['item_id']}, {item['meeting_date']}")
        out.append("")
        if case is not None:
            out.append(f"- The document quoted: \"{case['quoted']}\". {case['said']}")
        out.append(f"- Title: {_quote(item['title'])}")
        out.append(f"- Description: {_quote(item['description'])}")
        out.append(f"- Old headline: {_quote(old['headline'])}")
        out.append(f"- Old why it matters: {_quote(old['why_it_matters'])}")
        if r["outcome"] == "headline":
            out.append(f"- New headline: {_quote(new['headline'])}")
            out.append(f"- New why it matters: {_quote(new['why_it_matters'])}")
        else:
            reason = {
                "text_fallback": new.get("text_fallback"),
                "marked_procedural": "Stage 2 said the item is not substantive",
                "model_error": new.get("error"),
                "call_failed": new.get("call_failed"),
            }[r["outcome"]]
            out.append(f"- New headline: none ({r['outcome']}: {reason})")
        out.append(f"- New procurement_method: {new['procurement_method'] or '(none)'}; "
                   f"voice: {new.get('voice') or '(none)'}; model calls: {new['calls']}")
        out.append(f"- Old lines fail: {', '.join(r['old_types']) or 'nothing'}")
        if r["outcome"] == "headline":
            out.append(f"- New lines fail: {', '.join(r['new_types']) or 'nothing'}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"
