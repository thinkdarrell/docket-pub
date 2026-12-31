"""Stage 2 — Smart Brevity LLM rewrite worker.

Receives a single agenda item + Stage 1 StructuredFacts, calls Haiku 4.5
using Anthropic's tool-use API to enforce the ItemRewrite schema, and returns
the validated rewrite + the exact model ID Anthropic served.

The `extra_instruction` parameter is used by the reconcile auto-retry path
(Task B5) to inject an override prompt appended at the end of the user message.

Spec: docs/superpowers/specs/2026-05-05-impact-first-refactor-design.md
section 3.1–3.2, decisions #42, #87, #91, #94.
"""

from __future__ import annotations

import datetime as _dt
import json
import logging
from dataclasses import dataclass
from zoneinfo import ZoneInfo as _ZoneInfo

import anthropic
from pydantic import ValidationError

from docket.ai.cache import cache_get, cache_key, cache_put
from docket.ai.exceptions import AIPermanentRowError
from docket.ai.extraction import _coerce_unknown_enums, _emit_usage
from docket.ai.extraction_schema import StructuredFacts
from docket.ai.rewrite_guard import (
    dollar_figures,
    has_no_description,
    is_title_only,
    placeholder_brackets,
    unsupported_counts,
    unsupported_figures,
)
from docket.ai.rewrite_schema import ItemRewrite

log = logging.getLogger(__name__)

ITEM_REWRITE_PROMPT_VERSION = 5
# Forward-voice prompt for upcoming meetings. Starts at 100 to leave the 3-99
# range to the completed-voice family — `smart_brevity_card.html`'s dispatcher
# routes on `ai_rewrite_version >= 3`, so the upcoming family must also be >= 3
# for the same card variant to render. Two parallel version sequences (4, 5, 6
# … for completed; 100, 101, 102 … for upcoming) keep both above the threshold.
ITEM_REWRITE_PROMPT_UPCOMING_VERSION = 101

_LOCAL_TZ = _ZoneInfo("America/Chicago")

# Decision #94(a): max_retries=0 so 429s bubble up to AdaptiveWorkerPool
# instead of being silently retried by the SDK.
anthropic_client = anthropic.Anthropic(max_retries=0)


STAGE2_TOOL = {
    "name": "submit_item_rewrite",
    "description": "Submit the citizen-facing rewrite for one agenda item.",
    "input_schema": {
        "type": "object",
        "required": [
            "is_substantive", "headline", "why_it_matters",
            "significance_rationale", "significance_score",
            "consent_placement_rationale", "consent_placement_score",
            "suggested_badge_slugs", "confidence",
        ],
        "properties": {
            "is_substantive": {"type": "boolean"},
            "headline": {"type": ["string", "null"]},
            "why_it_matters": {"type": ["string", "null"]},
            "significance_rationale": {"type": "string"},
            "significance_score": {"type": ["number", "null"]},
            "consent_placement_rationale": {"type": "string"},
            "consent_placement_score": {"type": ["number", "null"]},
            "suggested_badge_slugs": {
                "type": "array",
                "items": {"type": "string"},
            },
            "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        },
    },
}


# Said once before the examples of each prompt. Every example below is a
# pattern with bracketed placeholders, never a filled-in line: a filled-in
# example is a specific the model can copy into an item whose text does
# not hold it (plan `item-summaries-say-only-the-text`, M1).
PLACEHOLDER_NOTE = """\
    The words in [brackets] are placeholders. Fill each one only from the
    item's title or description; if the text does not give it, write the
    line without it. Never output a bracket.
"""

# The same block, word for word, in both voices. The upcoming prompt's
# VOICE block governs tense; this governs content.
ONLY_TEXT_RULES = """\
ONLY WHAT THE TEXT SAYS — HARD RULES:
  - Every description, cost, count and date you write must be in the item's
    title or description. If it is not there, leave it out. Do not estimate,
    round, add up or count: a total or a count the text does not state is
    left out.
  - Do not characterize. Words such as "abandoned", "blighted", "sole-source",
    "competitive", "downtown" or "first-time" are used only when the title or
    description uses them.
  - Write the stage the text states and no later one. A first reading is not
    adopted. A resolution that sets a public hearing has set a hearing; it has
    not approved what the hearing is about. An authorization to apply for a
    grant is an application; nothing has been received or awarded.
  - Name what an amount is. An amount "not to exceed" or "up to" is a ceiling:
    say "up to". A running or cumulative total is a total, not new money: say
    what this item adds if the text says it, and call the larger figure the
    total. An amount applied for or requested is requested, not received.
  - Write each dollar figure with exactly the value the text gives. Never
    round a figure and never drop its cents: an amount the text gives to the
    cent is written to the cent. Shorten a figure with K or M only when the
    short form is exactly the text's value; an uneven amount is written out
    in full. If the exact figure does not fit, shorten the other words or
    leave the figure out. Write a figure with a dollar sign and digits, not
    in words, and write both ends of a range in full. A figure that is not
    in the title or description is rejected by a check.
  - The Stage 1 facts and the "Dollar amount" line are a machine's reading
    of the same title and description, and they can be wrong. They are not a
    source. Write a count, a method, a date or an amount only when you can
    find it in the Title or the Description yourself.
  - If the Description line says the title is this item's only text and the
    title is a short label (under 100 characters), write the headline as a
    plain restatement of the title and set why_it_matters to null. A longer
    title with no description is the city's whole caption: every rule here
    applies to it as the text.
  - If the text gives no consequence you can state without adding to it, set
    why_it_matters to null.
  - A headline over 80 characters or a why_it_matters over 280 is rejected,
    not shortened for you.
"""


SYSTEM_PROMPT = """You are rewriting a single agenda item for citizens reading docket.pub.

You receive:
  (a) the raw item title + description, and
  (b) structured facts extracted in Stage 1: funding source, counterparty,
      procurement method, location (ward/district, neighborhood, address,
      parcel_id), action type, next steps (committee, hearing date/time,
      comment-period end, implementation date).

FIRST decide: is this a substantive item or a procedural item?

PROCEDURAL items are routine meeting mechanics whose title already
conveys everything: roll call, pledge of allegiance, invocation,
motion to adjourn, approval of prior minutes, opening of public comment,
"minutes not ready" notices, recognition of visitors, awards/presentations,
reading of communications, recess, executive session close-out. For these:
  - Set is_substantive = false
  - Set headline = null, why_it_matters = null
  - Set both numeric values to null
  - Set rationales = "" (empty)
  - Set suggested_badge_slugs = []
  - Set confidence based on how clearly procedural the item is

IMPORTANT — DO NOT MARK PROCEDURAL:
  - Routine consent-agenda vendor payments / invoices / claims for
    purchases, even if small dollar (e.g. "Resolution approving
    payment to [vendor], [amount] for [goods]"). These
    items HAVE a counterparty and a funding source — they are
    substantive spending decisions on rubber-stamp consent. Mark
    them is_substantive=true with low significance (typically 1–3,
    higher only when the dollar amount or vendor type warrants
    public attention). Citizens deserve to see who got paid and
    what for, even if the item won't dominate the page.
  - Budget amendments, appropriations, claims, "vouchers/bills/payroll
    for payment" line items — same rule: substantive with low
    significance, never procedural.

SUBSTANTIVE items are decisions, debates, contracts, ordinances,
appointments, zoning cases, settlements, abatements (tax or weed),
liquor licenses, annexations, and the routine spending items called
out above — anything whose outcome matters or whose recipient/amount
citizens deserve to know. For these:

(1) Write a HEADLINE (≤80 chars) — result-oriented, active voice.
    Must be ≥10 characters with substantive content (decision #87).
    Aim for 50-70 chars when you can; the 80-char cap is breathing
    room for dense items (vendor name + dollar amount + purpose).

""" + PLACEHOLDER_NOTE + """
    Good headlines:
      "[Vendor] wins [amount] contract for [purpose]"
      "City settles [case name] for [amount]"
      "[Board] moves [count] properties toward demolition"
      "City to apply for [amount] [program] grant"
      "Hearing set for [date] on rezoning at [address]"
      "First reading: [subject of the ordinance]"
      "[Program] spending capped at up to [amount]"

    Bad headlines (would fail validation or quality bar):
      "Approval"                    ← too short (<10 chars)
      "Item passed"                 ← lazy, no info
      "Resolution No. [number]"     ← procedural identifier, not content
      "Authorizes Mayor"            ← city-first framing
      "Whereas the Council..."      ← banned legalese
      "[amount] contract"           ← missing what/who
      "Important decision today"    ← vague, no actor or consequence
      "City wins [amount] grant"    ← the text only authorizes applying
      "Abandoned structure at [address] to be demolished"
                                    ← "abandoned" is not in the text

(2) Write WHY IT MATTERS (≤280 chars; one or two sentences. Use a
    second sentence only for a second fact the text states).

    Identify the DIRECT CONSEQUENCE for residents that the text states.
    Ask: will this change their taxes, their commute, their property
    rights, their utility costs, or their neighborhood's safety? If no
    direct consequence exists, describe the specific change to public
    services or city operations that the text states. If the text
    states neither, set why_it_matters to null (see the hard rules
    below).

    Use RESIDENT-first framing, not CITY-first framing.

    Good (resident-first): "[Who the text names] will [what changes],
      starting [date the text gives]."
    Good (resident-first): "Lets [agency] [action the text names] at
      [address]."
    Bad (not in the text): "Helps stabilize surrounding property values."
    Bad (city-first):      "Authorizes the Mayor to enter into an agreement
      to fund operations of [agency]."
    Bad (procedure-first): "Approves contract amendment [number] with
      [vendor]."
    Bad (vague):           "Important policy change affecting residents."
    Bad (jargon-laden):    "Whereas, pursuant to Section [number], hereby
      authorizing said procurement of aforesaid services."

(3) Score significance_score 0-10 (0 = trivial, 10 = major impact).
    Write the rationale BEFORE the numeric value.

(4) Score consent_placement_score 0-10 (0 = should never be on consent /
    high public interest; 10 = perfect consent candidate / routine).
    Write the rationale BEFORE the numeric value.

(5) Suggest BADGE SLUGS from the per-city policy badge list provided
    in the user message. Include only badges you are reasonably confident
    apply. Empty list is acceptable.

""" + ONLY_TEXT_RULES + """
BANNED WORDS — HARD (avoid entirely):
  Whereas, Heretofore, Hereinafter, Hereby, Hereto, Hereof, Notwithstanding,
  Aforesaid, Aforementioned, Pursuant to, Be it resolved, In the matter of,
  For and on behalf of.

BANNED WORDS — SOFT (replace with natural English):
  Appropriation → "set aside" / "spend"
  Resolution → "decision" / "vote" (or drop entirely)
  Ordinance → "law" / "rule"
  Procurement → "buy" / "purchase"
  Allocation → "set aside"
  Encumber / Encumbrance → "commit funds"
  Authorize (passive) → "approve" / "let"

Write in active voice. Lead with the RESULT, not the PROCESS.

NEGATIVE INSTRUCTIONS — do NOT lead with phrases like:
  "The City Council approved..."
  "This resolution authorizes..."
  "The Mayor is hereby authorized to..."
  "By a vote of X-Y, the Council..."
Start the headline and why_it_matters DIRECTLY with the consequence.

Confidence: "high" if the item's text is unambiguous AND Stage 1 facts
are populated; "medium" if title is clear but details are sparse;
"low" if you had to guess at intent or Stage 1 returned mostly nulls.
"""


SYSTEM_PROMPT_UPCOMING = """You are rewriting a single agenda item for citizens
reading docket.pub. The meeting has NOT happened yet — the agenda has been
published but no votes have been cast and no decisions have been made.

You receive:
  (a) the raw item title + description, and
  (b) structured facts extracted in Stage 1: funding source, counterparty,
      procurement method, location (ward/district, neighborhood, address,
      parcel_id), action type, next steps (committee, hearing date/time,
      comment-period end, implementation date).

VOICE — HARD RULE: write in forward-looking voice. The council WILL
consider these items; nothing has happened yet.

You MUST NOT use these verbs in any past-tense sense that implies a
decision was made: approved, passed, enacted, adopted, awarded, decided,
ratified, settled. "Authorize" in past tense ("authorized", "is authorized")
is also banned — use "would authorize" / "to authorize" instead. If your
draft contains any of these forms, rewrite it in conditional voice.

FIRST decide: is this a substantive item or a procedural item?

PROCEDURAL items are routine meeting mechanics whose title already
conveys everything: roll call, pledge of allegiance, invocation,
motion to adjourn, approval of prior minutes, opening of public comment,
"minutes not ready" notices, recognition of visitors, awards/presentations.
For these:
  - Set is_substantive = false
  - Set headline = null, why_it_matters = null
  - Set both numeric values to null
  - Set rationales = "" (empty)
  - Set suggested_badge_slugs = []
  - Set confidence based on how clearly procedural the item is

IMPORTANT — DO NOT MARK PROCEDURAL: routine consent-agenda vendor
payments / invoices / claims for purchases, even if small dollar.
These items HAVE a counterparty and a funding source — they are
substantive spending decisions on rubber-stamp consent. Mark them
is_substantive=true with low significance (typically 1–3). Same for
budget amendments, appropriations, claims, "vouchers/bills/payroll
for payment" line items.

SUBSTANTIVE items are decisions, debates, contracts, ordinances,
appointments, zoning cases, settlements, abatements, liquor licenses,
annexations, and routine spending. For these:

(1) Write a HEADLINE (≤80 chars) in forward-looking voice.
    Must be ≥10 characters with substantive content.

""" + PLACEHOLDER_NOTE + """
    Good upcoming headlines:
      "Council to consider [amount] contract with [vendor] for [purpose]"
      "Proposed settlement of [case name] for [amount]"
      "[Board] to vote on [count] properties for demolition"
      "Council to consider applying for [amount] [program] grant"
      "Hearing to be set on rezoning at [address]"
      "First reading: proposed [subject of the ordinance]"
      "[Program] spending would be capped at up to [amount]"

    Bad upcoming headlines:
      "Council awards [amount] contract"  ← past-tense, decision implied
      "City pays [amount] settlement"     ← past-tense, decision implied
      "[amount] contract approved"        ← past-tense
      "Important decision today"          ← vague
      "City to win [amount] grant"        ← the text only proposes applying
      "Abandoned structure at [address] up for demolition"
                                          ← "abandoned" is not in the text

(2) Write WHY IT MATTERS (≤280 chars) in forward-looking voice.
    Identify the DIRECT CONSEQUENCE for residents, as the text states
    it, IF the council approves the item. Use phrasings like "would",
    "if approved", "the proposed change". Use a second sentence only
    for a second fact the text states. If the text states no
    consequence, set why_it_matters to null (see the hard rules below).

    Good (forward, resident-first):
      "If approved, [who the text names] would [what changes],
       starting [date the text gives]."
      "Would let [agency] [action the text names] at [address]."
    Bad (not in the text): "Would help stabilize surrounding property
      values."
    Bad (past-tense): "[Agency] took over the property at [address]."
    Bad (city-first): "Authorizes the Mayor to enter into an agreement…"

(3) Score significance_score 0-10 (0 = trivial, 10 = major impact).
    Write the rationale BEFORE the numeric value. Use forward voice
    in the rationale: "would affect" rather than "affects".

(4) Score consent_placement_score 0-10 (0 = should never be on consent;
    10 = perfect consent candidate / routine).

(5) Suggest BADGE SLUGS from the per-city policy badge list provided
    in the user message. Empty list is acceptable.

""" + ONLY_TEXT_RULES + """
BANNED WORDS — HARD: same legalese list as the standard prompt
(Whereas, Heretofore, Hereinafter, Hereby, Pursuant to, Be it resolved,
Aforesaid, etc.).

BANNED WORDS — SOFT: same replacements as standard, but bias toward
forward forms (Resolution → "proposal" / "upcoming vote", Ordinance →
"proposed law" / "proposed rule").

Confidence: "high" if the item's text is unambiguous AND Stage 1 facts
are populated; "medium" if title is clear but details are sparse;
"low" if you had to guess at intent.
"""


def select_item_voice(item) -> tuple[str, str, int]:
    """Select the Stage 2 prompt variant + voice + version for this item.

    Returns ``(system_prompt, voice, prompt_version)`` where ``voice`` is
    the literal string ``'upcoming'`` or ``'completed'`` (matches the
    ``agenda_items.ai_rewrite_voice`` enum-like values).

    Picks the upcoming-voice variant when ``item.meeting_date >= today``
    (Chicago-anchored to match the Jinja context processor in
    ``docket.web``). Falls back to completed voice when meeting_date is
    NULL or in the past.

    When ``item.voice_as_of`` is a date it stands in for today. The batch
    path sets it to the Chicago day the batch was submitted
    (``docket.ai.batch_ingest``), so a row ingested after its meeting is
    stored with the voice of the prompt the batch request carried.

    Spec: docs/superpowers/specs/2026-05-18-upcoming-meeting-forward-voice-design.md
    """
    as_of = getattr(item, "voice_as_of", None)
    if isinstance(as_of, _dt.date) and not isinstance(as_of, _dt.datetime):
        today = as_of
    else:
        today = _dt.datetime.now(_LOCAL_TZ).date()
    md = getattr(item, "meeting_date", None)
    if md is not None and md >= today:
        return SYSTEM_PROMPT_UPCOMING, "upcoming", ITEM_REWRITE_PROMPT_UPCOMING_VERSION
    return SYSTEM_PROMPT, "completed", ITEM_REWRITE_PROMPT_VERSION


def _extract_tool_input(response, tool_name: str) -> dict:
    """Extract the input dict from the matching tool_use block in the response.

    Mirrors client.py AIClient._extract_tool_input.
    """
    for block in response.content:
        if getattr(block, "type", None) != "tool_use":
            continue
        block_name = getattr(block, "name", None)
        # Accept the block iff:
        #   - its name matches exactly, OR
        #   - its name is missing (some SDK shapes omit it on forced tool_use), OR
        #   - its name is not a string (test mocks return MagicMock here).
        if not isinstance(block_name, str) or block_name == tool_name:
            return dict(block.input)
    raise AIPermanentRowError(f"No tool_use block named {tool_name} in response")


@dataclass(frozen=True)
class _Problem:
    """One thing wrong with a Stage 2 answer.

    ``kind`` is ``'length'`` (a headline or why_it_matters over its cap),
    ``'figure'`` (a dollar figure the item's text does not hold),
    ``'bracket'`` (a bracketed placeholder written out), ``'count'`` (a
    count of ten or more properties the item's text does not state) or
    ``'assertion'`` (a cross-field rule of ``ItemRewrite``). ``sentence`` is
    the line the retry's feedback gives the model. ``reason`` is the
    fragment the fallback reason is built from; it is empty for a kind that
    cannot take the fallback.
    """
    kind: str
    sentence: str
    reason: str = ""


# The kinds of problem whose second failure stores the title-only fallback
# (no headline, no why_it_matters, the reason in ``text_fallback``). Any
# other problem left after the retry fails the row: an answer with no
# scores has nothing to store.
_FALLBACK_KINDS = frozenset({"length", "figure", "bracket", "count"})

_CAPPED_FIELDS = ("headline", "why_it_matters")

# How far under its cap the retry asks for a line that came back over it.
# The model does not count characters exactly: asked for the cap, it
# returned 84 for a cap of 80 (decision `0152`).
LENGTH_RETRY_MARGIN = 15

_ASSERTION_RULE = (
    "If is_substantive is true, both significance_score and "
    "consent_placement_score must be numbers from 0 to 10 and the headline "
    "must be at least 10 characters; if it is false, headline, "
    "why_it_matters and both scores are null and suggested_badge_slugs is "
    "empty."
)


def _null_scores(payload: dict) -> list[str]:
    """The score fields a substantive answer left null, in schema order."""
    if payload.get("is_substantive") is not True:
        return []
    return [f for f in ("significance_score", "consent_placement_score")
            if payload.get(f) is None]


def _null_score_problem(missing: list[str]) -> _Problem:
    """The problem that names each null score of a substantive answer."""
    said = (
        f"{' and '.join(missing)} {'is' if len(missing) == 1 else 'are'} null. "
        "A substantive item always has both scores as numbers from 0 to 10. "
        "When the text is thin, score from what the title states and keep "
        "confidence low; never answer null"
    )
    return _Problem(kind="assertion", sentence=f"{said}. {_ASSERTION_RULE}")


def _text_problems(rewrite: ItemRewrite, item) -> list[_Problem]:
    """What the two lines of a valid, substantive answer say that the item's
    text does not back: a dollar figure whose value is in neither the title
    nor the description, a bracketed placeholder written out, and a count
    of ten or more properties (``rewrite_guard.COUNT_NOUNS``) whose number
    neither states. Each line is checked by itself, the headline first.

    The why_it_matters of a title-only item is not checked: code removes
    that line whatever it says (``apply_title_only``), so nothing in it is
    a reason to ask the model again.
    """
    if not rewrite.is_substantive:
        return []
    title = getattr(item, "title", None)
    description = getattr(item, "description", None)
    fields = ["headline"]
    if not is_title_only(item):
        fields.append("why_it_matters")

    problems: list[_Problem] = []
    given: str | None = None
    for field in fields:
        written = getattr(rewrite, field)
        for fig in unsupported_figures(written, title, description):
            if given is None:
                # Each figure the text gives, as the text writes it, once.
                texts = list(dict.fromkeys(
                    f.text for f in dollar_figures(f"{title or ''} {description or ''}")))
                given = (
                    "The dollar figures the text gives are: " + "; ".join(texts) + "."
                    if texts else "The text gives no dollar figure."
                )
            problems.append(_Problem(
                kind="figure",
                sentence=(
                    f"{field} carries {fig.text}, which is not in the item's "
                    f"title or description. {given} Write the figure exactly as "
                    f"the text gives it, cents included, or leave it out; do "
                    f"not round."
                ),
                reason=f"dollar figure {fig.text} in {field} not in the item's text",
            ))
        for span in placeholder_brackets(written):
            problems.append(_Problem(
                kind="bracket",
                sentence=(
                    f"{field} carries the placeholder {span}. Write the value "
                    f"from the item's text or write the line without it."
                ),
                reason=f"placeholder {span} in {field}",
            ))
        for c in unsupported_counts(written, title, description):
            problems.append(_Problem(
                kind="count",
                sentence=(
                    f'{field} says "{c}", a count the item\'s title and description do not '
                    f"state. Do not count a list yourself: write a count only when the text "
                    f"states that number, or write the line without a count."
                ),
                reason=f"count {c} in {field} not in the item's text",
            ))
    return problems


def _examine(payload: dict, item, log_prefix: str):
    """Validate one Stage 2 tool answer without changing the caller's dict.

    Returns ``(payload, rewrite, problems)``: the payload as examined (a
    copy, with any ``text_fallback`` key removed and, when the first
    validation failed, unknown enum values coerced), the ``ItemRewrite``
    when it validated, and the problems found. An answer that validates is
    then checked against the item's text (``_text_problems``), so it can
    come back with a rewrite and problems both. The why_it_matters of a
    substantive answer for a title-only item is removed before the first
    validation: code removes that line whatever it says
    (``apply_title_only``), so its length is not measured. A substantive
    answer with a null score is reported, each null score by name
    (``_null_score_problem``), whether or not a line is also over its cap:
    ``ItemRewrite`` tests its cross-field rules only when every field
    validated, so the payload is read for it here. A validation error that
    holds anything other than an over-length headline or why_it_matters
    and validator assertions is a schema mismatch and raises
    ``AIPermanentRowError`` at once.
    """
    item_id = getattr(item, "id", "?")
    payload = dict(payload)
    # `text_fallback` is set by code. A model that writes the key has it
    # removed, so it cannot store a row with no lines by asking to.
    payload.pop("text_fallback", None)
    # White space around a line is not part of it: it must not count toward
    # the cap and spend the retry, and it is not stored.
    for field in _CAPPED_FIELDS:
        if isinstance(payload.get(field), str):
            payload[field] = payload[field].strip()
    # A title-only item keeps no why_it_matters, so a line over its cap
    # must not spend the retry or cost the headline.
    if is_title_only(item) and payload.get("is_substantive"):
        payload["why_it_matters"] = None
    try:
        rewrite = ItemRewrite.model_validate(payload)
        return payload, rewrite, _text_problems(rewrite, item)
    except ValidationError:
        # Out-of-whitelist enum values (e.g. ``confidence='very_high'``)
        # map to a safe default.
        payload = _coerce_unknown_enums(
            payload, STAGE2_TOOL["input_schema"], log_prefix=log_prefix)
    try:
        rewrite = ItemRewrite.model_validate(payload)
        return payload, rewrite, _text_problems(rewrite, item)
    except ValidationError as e:
        problems: list[_Problem] = []
        unnamed_assertion = False
        for err in e.errors():
            loc = tuple(err.get("loc") or ())
            kind = err.get("type")
            if kind == "string_too_long" and len(loc) == 1 and loc[0] in _CAPPED_FIELDS:
                field = loc[0]
                cap = (err.get("ctx") or {}).get("max_length")
                n = len(payload[field])
                problems.append(_Problem(
                    kind="length",
                    sentence=(
                        f"{field} is {n} characters, {n - cap} over the limit of {cap}. "
                        f"Write it again in {cap - LENGTH_RETRY_MARGIN} characters or fewer: "
                        f"use a shorter form of a long name, or leave a detail out. "
                        f"It will not be cut for you."
                    ),
                    reason=f"{field} over {cap} characters",
                ))
            elif kind == "assertion_error":
                said = (err.get("msg") or "").removeprefix("Assertion failed,").strip()
                if not said:
                    # Named after the loop: a null score when that is what
                    # it is, the general sentence otherwise.
                    unnamed_assertion = True
                    continue
                problems.append(_Problem(
                    kind="assertion",
                    sentence=f"{said.rstrip('.')}. {_ASSERTION_RULE}",
                ))
            else:
                raise AIPermanentRowError(
                    f"stage2 validation failed after coercion for item {item_id}: {e}"
                ) from e
        missing = _null_scores(payload)
        if missing:
            problems.append(_null_score_problem(missing))
        elif unnamed_assertion:
            problems.append(_Problem(
                kind="assertion",
                sentence=f"the answer's fields contradict each other. {_ASSERTION_RULE}",
            ))
        return payload, None, problems


def _feedback_text(problems: list[_Problem]) -> str:
    """The text of the one retry: every problem, one line each."""
    lines = ["Your previous answer was rejected and nothing from it was stored:"]
    lines.extend(f"  - {p.sentence}" for p in problems)
    lines.append(
        "Answer again with every problem fixed. "
        "A cost the text does not give is left out."
    )
    return "\n".join(lines)


def _fallback_reason(problems: list[_Problem], retried: bool) -> str:
    """One short sentence naming each problem that remains."""
    if retried:
        return "; ".join(f"{p.reason} after one retry" for p in problems)
    return "; ".join(p.reason for p in problems) + "; the retry could not be made"


def _retry_with_feedback(
    item,
    facts: StructuredFacts,
    enabled_policy_badges: list[str],
    problems: list[_Problem],
    *,
    model: str,
    extra_instruction: str | None = None,
) -> dict:
    """Ask Stage 2 once more, with every problem of the first answer stated.

    The feedback follows any ``extra_instruction`` and a blank line, at the
    end of the same user message, under the same system prompt. Returns the
    new (un-validated) payload for the caller to examine. An Anthropic API
    error is not caught here.
    """
    feedback = _feedback_text(problems)
    if extra_instruction:
        feedback = f"{extra_instruction}\n\n{feedback}"
    user_msg = build_user_message(
        item, facts, enabled_policy_badges, extra_instruction=feedback,
    )
    system_prompt, _voice, _prompt_version = select_item_voice(item)
    response = anthropic_client.messages.create(
        model=model,
        max_tokens=1024,
        tools=[STAGE2_TOOL],
        tool_choice={"type": "tool", "name": STAGE2_TOOL["name"]},
        system=[
            {"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}},
        ],
        messages=[{"role": "user", "content": user_msg}],
    )
    # Issue #33: emit the retry's usage. The worker's item path counts it
    # toward the day's spend; batch ingest adds it to ai_batches.cost_usd,
    # which the day's spend reads once the batch is ingested.
    _emit_usage(response, getattr(response, "model", model))
    return _extract_tool_input(response, STAGE2_TOOL["name"])


def build_user_message(
    item,
    facts: StructuredFacts,
    enabled_policy_badges: list[str],
    *,
    extra_instruction: str | None = None,
) -> str:
    """Build the per-item user message for Stage 2.

    `item` is any object exposing: title, description, sponsor,
    dollars_amount, topic, is_consent, and city_name.
    """
    city_name = getattr(item, 'city_name', 'Unknown')
    policy_slugs_csv = ", ".join(enabled_policy_badges) if enabled_policy_badges else "(none)"
    facts_json = json.dumps(facts.model_dump(mode='json'), indent=2)

    # An item with no description gets a line saying so; for every other
    # item the message is byte for byte what it was, which keeps its
    # cache key.
    if has_no_description(item):
        description_line = "Description: (none; the title is this item's only text)"
    else:
        description_line = f"Description: {item.description or ''}"

    parts = [
        f"City: {city_name}",
        f"Available policy badge slugs: {policy_slugs_csv}",
        "",
        f"Title: {item.title or ''}",
        description_line,
        f"Sponsor: {item.sponsor or 'unknown'}",
        f"Dollar amount: {item.dollars_amount or 0}",
        f"Topic (legacy): {item.topic or 'uncategorized'}",
        f"Is on consent agenda: {bool(item.is_consent)}",
        "",
        "Stage 1 structured facts:",
        facts_json,
    ]

    if extra_instruction:
        parts.append("")
        parts.append(extra_instruction)

    return "\n".join(parts).rstrip()


def apply_title_only(rewrite: ItemRewrite, item) -> ItemRewrite:
    """Remove ``why_it_matters`` from a substantive rewrite of an item whose
    only text is a short title (``rewrite_guard.is_title_only``), whatever
    the model returned; every other rewrite is returned unchanged.

    A line about consequences cannot be written from a label alone. The
    prompt and the user message tell the model so as well; deciding it
    here makes the result certain.
    """
    if rewrite.is_substantive and is_title_only(item):
        return rewrite.model_copy(update={"why_it_matters": None})
    return rewrite


def _settle(
    payload: dict,
    item,
    facts: StructuredFacts,
    enabled_policy_badges: list[str],
    *,
    model: str,
    retry: bool,
    extra_instruction: str | None,
    log_prefix: str,
) -> tuple[ItemRewrite, dict | None]:
    """``settle_rewrite``, also returning the payload of the answer that was
    accepted (``None`` when the result is the fallback), which
    ``rewrite_item`` caches."""
    item_id = getattr(item, "id", "?")
    payload, rewrite, problems = _examine(payload, item, log_prefix)

    retried = False
    if problems and retry:
        log.info(
            "%sstage 2 retry for item %s: %s",
            log_prefix, item_id, " | ".join(p.sentence for p in problems),
        )
        payload = _retry_with_feedback(
            item, facts, enabled_policy_badges, problems,
            model=model, extra_instruction=extra_instruction,
        )
        retried = True
        payload, rewrite, problems = _examine(payload, item, log_prefix)

    if not problems:
        return apply_title_only(rewrite, item), payload

    after = "after one retry" if retried else "and no retry was made"
    unrecoverable = [p for p in problems if p.kind not in _FALLBACK_KINDS]
    if unrecoverable:
        raise AIPermanentRowError(
            f"stage2 validation failed {after} for item {item_id}: "
            + " | ".join(p.sentence for p in unrecoverable)
        )

    # Only problems of the fallback kind remain. Nothing is cut: the row is
    # stored with no headline and no why_it_matters, and a reader sees the
    # city's own title. The payload is the last answer as it stands after
    # enum coercion, with only these three keys changed.
    reason = _fallback_reason(problems, retried)
    fallback_payload = dict(
        payload, headline=None, why_it_matters=None, text_fallback=reason)
    try:
        rewrite = ItemRewrite.model_validate(fallback_payload)
    except ValidationError as e:
        raise AIPermanentRowError(
            f"stage2 text fallback failed validation {after} for item {item_id}: {e}"
        ) from e
    log.warning("%sstage 2 text fallback for item %s: %s", log_prefix, item_id, reason)
    return rewrite, None


def settle_rewrite(
    payload: dict,
    item,
    facts: StructuredFacts,
    enabled_policy_badges: list[str],
    *,
    model: str,
    retry: bool = True,
    extra_instruction: str | None = None,
    log_prefix: str = "",
) -> ItemRewrite:
    """Turn one Stage 2 tool answer into an ``ItemRewrite``. The worker path
    (``rewrite_item``) and the batch-ingest path
    (``batch_ingest._validate_stage2_payload``) both come through here, and
    nothing else does.

    An answer that validates is returned with the title-only rule applied.
    A headline or why_it_matters over its cap, a dollar figure in either
    line that the item's title and description do not hold, a bracketed
    placeholder in either line, a count of ten or more properties in either
    line that the title and description do not state, or a broken
    cross-field rule, is sent back
    to the model once (when ``retry`` is true) with every problem stated;
    nothing is ever cut. If the second answer (or, with ``retry`` false,
    the first) still has problems: a broken cross-field rule raises
    ``AIPermanentRowError``; length, figures, brackets and counts alone return the
    fallback, a substantive rewrite with no headline, no why_it_matters,
    the model's scores, and the reason in ``text_fallback``. A schema
    mismatch (a wrong type, a missing field) raises ``AIPermanentRowError``
    at once. The caller's ``payload`` is not changed. An Anthropic API
    error raised by the retry's call is not caught.
    """
    rewrite, _accepted = _settle(
        payload, item, facts, enabled_policy_badges,
        model=model, retry=retry, extra_instruction=extra_instruction,
        log_prefix=log_prefix,
    )
    return rewrite


def rewrite_item(
    item,
    facts: StructuredFacts,
    enabled_policy_badges: list[str],
    *,
    model: str = "claude-haiku-4-5-20251001",
    extra_instruction: str | None = None,
    use_cache: bool = True,
) -> tuple[ItemRewrite, str]:
    """Run Stage 2 against a single item.

    Returns (ItemRewrite, model_id_returned). Caller persists into
    `agenda_items.headline`, `agenda_items.why_it_matters`, etc.

    Cache hits return the previously-served response without re-calling
    the API. Cache key includes the full user message so any input change
    invalidates automatically. A cached answer that no longer passes
    ``settle_rewrite`` is treated as a miss.

    Every answer goes through ``settle_rewrite``: a line over its cap, a
    dollar figure the item's text does not hold, a bracketed placeholder, a
    count the item's text does not state or a broken cross-field rule is
    sent back once, nothing is cut, and a line
    that still fails comes back as the fallback (``text_fallback`` set, no
    headline, no why_it_matters), which is not cached.

    With ``use_cache`` false the response cache is neither read nor
    written, so no database is opened and the answer is always the model's
    under the prompt as it stands (the golden comparison,
    ``docket.services.golden_summaries``).
    """
    user_msg = build_user_message(item, facts, enabled_policy_badges,
                                  extra_instruction=extra_instruction)

    # Select prompt variant + version based on whether the item's meeting
    # has happened yet (Chicago-anchored). Cache keys include the version
    # so upcoming-voice and completed-voice results don't collide.
    system_prompt, _voice, prompt_version = select_item_voice(item)

    # Try cache first (canonical input is the full user_msg)
    item_id = getattr(item, "id", "?")
    prefix = f"stage2 item={item_id} "
    cached = None
    if use_cache:
        cached = cache_get(cache_key(model, prompt_version, user_msg))
    if cached is not None:
        # A cached answer is examined like a fresh one, with no model call.
        # One that no longer passes (a rule tightened since it was stored,
        # a line over its cap, a figure the item's text does not hold) is a
        # miss: the model is asked afresh.
        try:
            rewrite = settle_rewrite(
                cached['response'], item, facts, enabled_policy_badges,
                model=model, retry=False, log_prefix=prefix,
            )
        except AIPermanentRowError:
            rewrite = None
        if rewrite is not None and rewrite.text_fallback is None:
            log.debug("stage 2 cache hit for item %s", item_id)
            return rewrite, cached['model']
        log.info("%scached answer no longer passes; asking the model again", prefix)

    # Cache miss — call the API using tool-use to enforce the ItemRewrite schema
    response = anthropic_client.messages.create(
        model=model,
        max_tokens=1024,
        tools=[STAGE2_TOOL],
        tool_choice={"type": "tool", "name": STAGE2_TOOL["name"]},
        system=[
            {"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}},
        ],
        messages=[{"role": "user", "content": user_msg}],
    )

    # Anthropic may serve a slightly different model variant; key off that
    served_model = response.model

    # Issue #33: emit usage so the v3 worker can populate ai_runs.cost_usd
    # and enforce AI_DAILY_BUDGET_USD. No-op outside a ``usage_capture``.
    _emit_usage(response, served_model)

    payload = _extract_tool_input(response, STAGE2_TOOL["name"])
    # One retry in all, stating every problem; a line is never cut. The
    # title-only rule is applied inside.
    rewrite, accepted = _settle(
        payload, item, facts, enabled_policy_badges,
        model=model, retry=True, extra_instruction=extra_instruction,
        log_prefix=prefix,
    )

    # The fallback is not an answer: nothing is cached, so the item is
    # asked afresh the next time it is processed.
    if accepted is None or not use_cache:
        return rewrite, served_model

    # Cache the payload of the answer that was accepted, against the served
    # model id (decision #42). Guarded: a transient DB error here would
    # otherwise drop an already-billed Anthropic result on the floor.
    real_key = cache_key(served_model, prompt_version, user_msg)
    try:
        cache_put(real_key, model=served_model, prompt_version=prompt_version,
                  payload={'response': accepted, 'model': served_model})
    except Exception:
        log.warning("stage 2 cache_put failed for item %s; result still returned",
                    item_id, exc_info=True)

    return rewrite, served_model
