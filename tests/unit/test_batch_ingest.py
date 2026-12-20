"""Tests for `docket.ai.batch_ingest` — Anthropic Batches API result ingestion."""

from __future__ import annotations

import datetime
from unittest.mock import MagicMock, patch

import pytest


VALID_STAGE1_TOOL_INPUT = {
    "funding_source": "general_fund",
    "counterparty": "Acme HVAC Inc.",
    "procurement_method": "competitive",
    "location": None,
    "action_type": "contract_award",
    "next_steps": {},
    "parcels_affected": None,
    "acres_affected": None,
}


# `ai_batches.submitted_at` as the database returns it. 03:00 UTC on
# 2026-03-02 is 21:00 on 2026-03-01 in Chicago, so a test can tell the
# Chicago date from the UTC one.
_SUBMITTED_AT = datetime.datetime(2026, 3, 2, 3, 0, tzinfo=datetime.timezone.utc)


def _mock_stage1_message(tool_input: dict = None) -> MagicMock:
    """Build a Message-like object as returned by Anthropic Batches results."""
    block = MagicMock()
    block.type = "tool_use"
    block.name = "submit_extracted_facts"
    block.input = tool_input if tool_input is not None else VALID_STAGE1_TOOL_INPUT
    msg = MagicMock()
    msg.content = [block]
    return msg


def _mock_succeeded_result(custom_id: str, message) -> MagicMock:
    r = MagicMock()
    r.custom_id = custom_id
    r.result.type = "succeeded"
    r.result.message = message
    return r


def _mock_errored_result(custom_id: str, kind: str = "errored") -> MagicMock:
    r = MagicMock()
    r.custom_id = custom_id
    r.result.type = kind
    return r


# ---------------------------------------------------------------------------
# Helper-level coverage that doesn't need the DB
# ---------------------------------------------------------------------------


def test_extract_tool_input_from_message_picks_matching_block():
    from docket.ai.batch_ingest import _extract_tool_input_from_message

    msg = _mock_stage1_message({"funding_source": "general_fund"})
    out = _extract_tool_input_from_message(msg, "submit_extracted_facts")
    assert out == {"funding_source": "general_fund"}


def test_extract_tool_input_from_message_raises_when_no_block():
    from docket.ai.batch_ingest import _extract_tool_input_from_message
    from docket.ai.exceptions import AIPermanentRowError

    msg = MagicMock()
    msg.content = []  # no tool_use blocks
    with pytest.raises(AIPermanentRowError):
        _extract_tool_input_from_message(msg, "submit_extracted_facts")


def test_validate_stage1_payload_coerces_unknown_enum_then_validates():
    from docket.ai.batch_ingest import _validate_stage1_payload

    payload = dict(VALID_STAGE1_TOOL_INPUT)
    payload["funding_source"] = "grant"  # not in enum; coerce → 'unknown'
    facts = _validate_stage1_payload(payload, item_id=42)
    assert facts.funding_source == "unknown"


def test_validate_stage1_payload_raises_permanent_on_unfixable():
    from docket.ai.batch_ingest import _validate_stage1_payload
    from docket.ai.exceptions import AIPermanentRowError

    payload = dict(VALID_STAGE1_TOOL_INPUT)
    payload["acres_affected"] = "nope"  # type mismatch — coercion can't help
    with pytest.raises(AIPermanentRowError):
        _validate_stage1_payload(payload, item_id=42)


def test_validate_stage1_payload_normalizes_next_steps_string_null():
    """Regression: Haiku occasionally returns next_steps='null' (the string).
    The sync path normalizes this in _normalize_string_nulls; the batch path
    was missing the call, surfacing 29/9281 failures in Wave 2 (2026-05-14).
    After the fix, batch validation must also normalize the string to {}."""
    from docket.ai.batch_ingest import _validate_stage1_payload

    payload = dict(VALID_STAGE1_TOOL_INPUT)
    payload["next_steps"] = "null"  # the literal string, not a dict — the bug shape
    # Before the fix this raised AIPermanentRowError; after the fix it succeeds
    # because _normalize_string_nulls collapses required-object string-nulls to {}.
    facts = _validate_stage1_payload(payload, item_id=42)
    # next_steps is required-object; empty dict allowed (NextSteps has all-None defaults).
    assert facts.next_steps is not None


def test_validate_stage1_payload_normalizes_other_string_null_tokens():
    """Verify all variants from _STRING_NULL_TOKENS are handled, not just 'null'."""
    from docket.ai.batch_ingest import _validate_stage1_payload

    for token in ("null", "None", "NULL", "none"):
        payload = dict(VALID_STAGE1_TOOL_INPUT)
        payload["next_steps"] = token
        facts = _validate_stage1_payload(payload, item_id=42)
        assert facts.next_steps is not None, f"Failed to normalize {token!r}"


# ---------------------------------------------------------------------------
# Stage 2 assertion-error retry (issue #26)
# ---------------------------------------------------------------------------

_ASSERTION_FAILING_STAGE2 = {
    "is_substantive": True,
    "headline": "Council approves new HVAC contract",
    "why_it_matters": "Better climate control in public buildings.",
    "significance_rationale": "Capital project.",
    "significance_score": None,  # null score on substantive → assert fires
    "consent_placement_rationale": "High-dollar.",
    "consent_placement_score": None,
    "suggested_badge_slugs": [],
    "confidence": "medium",
}

_VALID_STAGE2 = {
    **_ASSERTION_FAILING_STAGE2,
    "significance_score": 7,
    "consent_placement_score": 2,
}


def _mock_stage2_message(payload: dict) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.name = "submit_item_rewrite"
    block.input = payload
    msg = MagicMock()
    msg.model = "claude-haiku-4-5-20251001"
    msg.content = [block]
    return msg


def _retry_ctx(**item_kw):
    """An (item, facts, enabled_policy_slugs) context for
    `_validate_stage2_payload`, built from this file's item helper."""
    from docket.ai.extraction_schema import NextSteps, StructuredFacts

    facts = StructuredFacts(
        funding_source='general_fund', counterparty='Acme', procurement_method='competitive',
        location=None, action_type='contract_award', next_steps=NextSteps(),
        parcels_affected=None, acres_affected=None,
    )
    item_kw.setdefault('title', 'HVAC contract')
    item_kw.setdefault('description', 'body')
    return (_stage2_item(**item_kw), facts, [])


def test_validate_stage2_payload_requires_retry_ctx():
    """Plan `item-summaries-say-only-the-text`, M2: every caller supplies
    the context the one retry needs; there is no path that cuts or fails a
    too-long line for want of it."""
    from docket.ai.batch_ingest import _validate_stage2_payload

    with pytest.raises(TypeError):
        _validate_stage2_payload(dict(_VALID_STAGE2), item_id=42)


def test_validate_stage2_payload_sends_overlong_headline_back_once():
    """Restates `test_validate_stage2_payload_truncates_overlong_headline`:
    a 90-character headline is not cut; the model is asked once more and the
    second answer is kept whole."""
    from docket.ai.batch_ingest import _validate_stage2_payload

    overlong = dict(_VALID_STAGE2, headline="x" * 90)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(_VALID_STAGE2)
        rewrite = _validate_stage2_payload(overlong, item_id=42, retry_ctx=_retry_ctx())
        retry_msg = mock_client.messages.create.call_args.kwargs['messages'][0]['content']

    assert mock_client.messages.create.call_count == 1
    assert 'headline is 90 characters, 10 over the limit of 80.' in retry_msg
    assert rewrite.headline == _VALID_STAGE2["headline"]
    assert rewrite.text_fallback is None


def test_validate_stage2_payload_two_overlong_headlines_take_the_fallback():
    from docket.ai.batch_ingest import _validate_stage2_payload

    overlong = dict(_VALID_STAGE2, headline="x" * 90)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(
            dict(_VALID_STAGE2, headline="y" * 91))
        rewrite = _validate_stage2_payload(overlong, item_id=42, retry_ctx=_retry_ctx())

    assert mock_client.messages.create.call_count == 1
    assert rewrite.is_substantive is True
    assert rewrite.headline is None
    assert rewrite.why_it_matters is None
    assert rewrite.significance_score == 7
    assert rewrite.consent_placement_score == 2
    assert rewrite.text_fallback == "headline over 80 characters after one retry"


def test_validate_stage2_payload_overlong_why_it_matters_takes_the_fallback():
    from docket.ai.batch_ingest import _validate_stage2_payload

    overlong = dict(_VALID_STAGE2, why_it_matters="w" * 300)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(overlong)
        rewrite = _validate_stage2_payload(overlong, item_id=42, retry_ctx=_retry_ctx())

    assert rewrite.headline is None and rewrite.why_it_matters is None
    assert rewrite.text_fallback == "why_it_matters over 280 characters after one retry"


def _api_error():
    import anthropic
    import httpx
    return anthropic.APIConnectionError(
        request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))


def test_validate_stage2_payload_api_error_on_retry_gives_fallback():
    """A rate limit or dropped connection during the live retry must not
    stop the batch: the row takes the fallback and says the retry could not
    be made."""
    import anthropic
    from docket.ai.batch_ingest import _validate_stage2_payload

    assert isinstance(_api_error(), anthropic.APIError)
    overlong = dict(_VALID_STAGE2, headline="x" * 90)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.side_effect = _api_error()
        rewrite = _validate_stage2_payload(overlong, item_id=42, retry_ctx=_retry_ctx())

    assert mock_client.messages.create.call_count == 1
    assert rewrite.headline is None and rewrite.why_it_matters is None
    assert rewrite.significance_score == 7
    assert rewrite.text_fallback.endswith("the retry could not be made")
    assert rewrite.text_fallback == \
        "headline over 80 characters; the retry could not be made"


def test_validate_stage2_payload_api_error_on_retry_with_null_scores_fails_row():
    from docket.ai.batch_ingest import _validate_stage2_payload
    from docket.ai.exceptions import AIPermanentRowError

    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.side_effect = _api_error()
        with pytest.raises(AIPermanentRowError):
            _validate_stage2_payload(
                dict(_ASSERTION_FAILING_STAGE2), item_id=42, retry_ctx=_retry_ctx())
    assert mock_client.messages.create.call_count == 1


def test_validate_stage2_payload_string_null_headline_is_still_normalised():
    """The batch path's string-null repair stands: a headline of the
    literal string 'null' on a procedural answer becomes null with no
    model call."""
    from docket.ai.batch_ingest import _validate_stage2_payload

    payload = {
        "is_substantive": False, "headline": "null", "why_it_matters": "None",
        "significance_rationale": "", "significance_score": None,
        "consent_placement_rationale": "", "consent_placement_score": None,
        "suggested_badge_slugs": [], "confidence": "high",
    }
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        rewrite = _validate_stage2_payload(payload, item_id=42, retry_ctx=_retry_ctx())
        mock_client.messages.create.assert_not_called()
    assert rewrite.is_substantive is False
    assert rewrite.headline is None


def test_validate_stage2_payload_retries_assertion_error_with_ctx():
    """retry_ctx triggers a Haiku re-call when remaining errors are
    assertion-class; a valid retry response unblocks the row."""
    from types import SimpleNamespace
    from docket.ai.batch_ingest import _validate_stage2_payload
    from docket.ai.extraction_schema import NextSteps, StructuredFacts
    from docket.ai.rewrite_schema import ItemRewrite

    item = SimpleNamespace(
        id=42, city_name='Birmingham',
        title='HVAC contract', description='body',
        sponsor=None, dollars_amount=100000, topic='contracts', is_consent=False,
    )
    facts = StructuredFacts(
        funding_source='general_fund', counterparty='Acme', procurement_method='competitive',
        location=None, action_type='contract_award', next_steps=NextSteps(),
        parcels_affected=None, acres_affected=None,
    )

    good_resp = _mock_stage2_message(_VALID_STAGE2)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = good_resp
        rewrite = _validate_stage2_payload(
            dict(_ASSERTION_FAILING_STAGE2), item_id=42,
            retry_ctx=(item, facts, []),
        )

    assert isinstance(rewrite, ItemRewrite)
    assert rewrite.significance_score == 7
    assert mock_client.messages.create.call_count == 1, \
        "exactly one retry call to Haiku is expected"


def test_validate_stage2_payload_raises_when_retry_also_fails():
    """If the retry response is also invalid, still raise AIPermanentRowError."""
    from types import SimpleNamespace
    from docket.ai.batch_ingest import _validate_stage2_payload
    from docket.ai.exceptions import AIPermanentRowError
    from docket.ai.extraction_schema import NextSteps, StructuredFacts

    item = SimpleNamespace(
        id=42, city_name='Birmingham', title='X', description='',
        sponsor=None, dollars_amount=0, topic='other', is_consent=False,
    )
    facts = StructuredFacts(
        funding_source='general_fund', counterparty=None, procurement_method='not_applicable',
        location=None, action_type='other', next_steps=NextSteps(),
        parcels_affected=None, acres_affected=None,
    )

    bad_resp = _mock_stage2_message(_ASSERTION_FAILING_STAGE2)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = bad_resp
        with pytest.raises(AIPermanentRowError, match="after one retry"):
            _validate_stage2_payload(
                dict(_ASSERTION_FAILING_STAGE2), item_id=42,
                retry_ctx=(item, facts, []),
            )


def _ingest_stage2_with_item(item, payload):
    """Run `_ingest_stage2_message` on a stubbed item view and return the
    rewrite handed to `finalize_from_rewrite`."""
    from docket.ai import batch_ingest
    from docket.ai.extraction_schema import NextSteps, StructuredFacts

    facts = StructuredFacts(
        funding_source='general_fund', counterparty=None, procurement_method='unknown',
        location=None, action_type='other', next_steps=NextSteps(),
        parcels_affected=None, acres_affected=None,
    )
    with patch.object(batch_ingest, "_load_item_view", return_value=(item, facts)), \
         patch("docket.services.badges.get_enabled_policy_slugs", return_value=[]), \
         patch.object(batch_ingest, "finalize_from_rewrite") as mock_finalize:
        returned = batch_ingest._ingest_stage2_message(item.id, _mock_stage2_message(payload))
    assert mock_finalize.call_count == 1
    # The message returns the rewrite it stored, which `ingest_batch` reads
    # to count fallbacks.
    assert returned is mock_finalize.call_args.args[2]
    return mock_finalize.call_args.args[2]


def _stage2_item(**kw):
    from types import SimpleNamespace
    base = dict(
        id=42, city_id=1, city_name='Birmingham', title='T' * 99, description=None,
        sponsor=None, dollars_amount=None, topic='other', is_consent=False,
        source_type='agenda', raw_text=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_ingest_stage2_title_only_item_loses_why_it_matters():
    """Plan `item-summaries-say-only-the-text`, M1: the batch path applies
    the title-only rule before the row is written."""
    payload = dict(_VALID_STAGE2)
    assert payload["why_it_matters"]
    rewrite = _ingest_stage2_with_item(_stage2_item(), payload)
    assert rewrite.is_substantive is True
    assert rewrite.headline == payload["headline"]
    assert rewrite.why_it_matters is None


def test_ingest_stage2_long_title_alone_keeps_why_it_matters():
    payload = dict(_VALID_STAGE2)
    rewrite = _ingest_stage2_with_item(_stage2_item(title='T' * 100), payload)
    assert rewrite.why_it_matters == payload["why_it_matters"]


def test_ingest_stage2_item_with_description_keeps_why_it_matters():
    payload = dict(_VALID_STAGE2)
    rewrite = _ingest_stage2_with_item(
        _stage2_item(description='The caption again. (Submitted by the Mayor)'), payload)
    assert rewrite.why_it_matters == payload["why_it_matters"]


def test_ingest_stage2_fallback_reaches_finalize():
    """Through `_ingest_stage2_message`: two over-length answers hand
    `finalize_from_rewrite` the fallback, and the message returns it so
    `ingest_batch` can count it."""
    from docket.ai import batch_ingest

    overlong = dict(_VALID_STAGE2, headline="x" * 90)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(overlong)
        rewrite = _ingest_stage2_with_item(
            _stage2_item(description='The caption again.'), overlong)
    assert rewrite.headline is None
    assert rewrite.text_fallback == "headline over 80 characters after one retry"
    import inspect
    assert "apply_title_only" not in inspect.getsource(batch_ingest._ingest_stage2_message)


def test_ingest_batch_counts_fallbacks():
    """`ingest_batch` returns the rows whose rewrite carried `text_fallback`
    under `fell_back`; they are also counted as succeeded."""
    from docket.ai.batch_ingest import ingest_batch
    from docket.ai.rewrite_schema import ItemRewrite

    base = dict(is_substantive=True, significance_rationale="r", significance_score=7,
                consent_placement_rationale="r", consent_placement_score=2,
                suggested_badge_slugs=[], confidence="high")
    fallback = ItemRewrite(headline=None, why_it_matters=None,
                           text_fallback="headline over 80 characters after one retry", **base)
    plain = ItemRewrite(headline="Council approves new HVAC contract",
                        why_it_matters=None, **base)

    def _msg():
        m = _mock_stage2_message(_VALID_STAGE2)
        m.usage = None
        return m

    results = [
        _mock_succeeded_result("stage2-101-v4", _msg()),
        _mock_succeeded_result("stage2-102-v4", _msg()),
        _mock_succeeded_result("stage2-103-v4", _msg()),
    ]
    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._ingest_stage2_message") as ingest_msg:
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (42, "stage2", None, _SUBMITTED_AT)
        anthropic_cls.return_value.messages.batches.results.return_value = iter(results)
        ingest_msg.side_effect = [fallback, plain, fallback]
        out = ingest_batch("msgbatch_fallbacks")

    assert out["succeeded"] == 3
    assert out["fell_back"] == 2
    assert out["errored"] == 0


def test_ingest_batch_stage1_reports_no_fallbacks():
    from docket.ai.batch_ingest import ingest_batch

    m = _mock_stage1_message()
    m.usage = None
    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._ingest_stage1_message", return_value=None):
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (42, "stage1", None, _SUBMITTED_AT)
        anthropic_cls.return_value.messages.batches.results.return_value = iter(
            [_mock_succeeded_result("stage1-101-v1", m)])
        out = ingest_batch("msgbatch_stage1")
    assert out["succeeded"] == 1
    assert out["fell_back"] == 0


def test_poll_and_ingest_reports_fallbacks(caplog):
    import logging
    from docket.ai.batch_ingest import poll_and_ingest

    cur_mock = MagicMock()
    cur_mock.fetchall.side_effect = [[], [("batch_a",), ("batch_b",)]]
    db_ctx = MagicMock()
    db_ctx.__enter__.return_value = db_ctx
    db_ctx.cursor.return_value.__enter__.return_value = cur_mock

    with patch("docket.ai.batch_ingest.db", return_value=db_ctx), \
         patch("docket.ai.batch_ingest.poll_batch"), \
         patch("docket.ai.batch_ingest.ingest_batch") as mock_ingest, \
         caplog.at_level(logging.INFO, logger="docket.ai.batch_ingest"):
        mock_ingest.side_effect = [
            {"succeeded": 5, "errored": 0, "skipped": 0, "fell_back": 2, "stage": "stage2"},
            {"succeeded": 4, "errored": 0, "skipped": 0, "fell_back": 1, "stage": "stage2"},
        ]
        summary = poll_and_ingest()

    assert summary.items_fell_back == 3
    closing = [r.getMessage() for r in caplog.records if "poll_and_ingest:" in r.getMessage()]
    assert closing and "fell_back=3" in closing[-1]


# ---------------------------------------------------------------------------
# ingest_batch / poll_and_ingest with mocked DB + Anthropic
# ---------------------------------------------------------------------------


def test_ingest_batch_returns_skipped_when_no_row():
    from docket.ai.batch_ingest import ingest_batch

    with patch("docket.ai.batch_ingest.db") as mock_db:
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = None
        out = ingest_batch("msgbatch_unknown")
    assert out == {"skipped_no_row": True}


def test_ingest_batch_short_circuits_when_already_ingested():
    """If ingested_at is set, ingest_batch returns immediately without touching Anthropic."""
    from datetime import datetime, timezone

    from docket.ai.batch_ingest import ingest_batch

    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls:
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (
            7,  # batch_pk
            "stage1",
            datetime(2026, 5, 11, 20, 0, tzinfo=timezone.utc),
            _SUBMITTED_AT,
        )
        out = ingest_batch("msgbatch_already_done")
    assert out == {"already_ingested": True}
    anthropic_cls.assert_not_called()


def test_poll_and_ingest_iterates_in_flight_then_ready_batches():
    """End-to-end orchestration: poll_batch called for in_flight rows,
    ingest_batch called for ready rows, summary fields populated."""
    from docket.ai.batch_ingest import poll_and_ingest

    # Two SELECTs: in-flight (returns one batch), ready (returns two batches).
    fetchall_returns = [
        [("batch_in_progress_001",)],
        [("batch_ended_a",), ("batch_ended_b",)],
    ]
    cur_mock = MagicMock()
    cur_mock.fetchall.side_effect = fetchall_returns

    db_ctx = MagicMock()
    db_ctx.__enter__.return_value = db_ctx
    db_ctx.cursor.return_value.__enter__.return_value = cur_mock

    with patch("docket.ai.batch_ingest.db", return_value=db_ctx) as _db, \
         patch("docket.ai.batch_ingest.poll_batch") as mock_poll, \
         patch("docket.ai.batch_ingest.ingest_batch") as mock_ingest:
        mock_ingest.side_effect = [
            {"succeeded": 10, "errored": 1, "skipped": 0, "stage": "stage1"},
            {"succeeded": 8, "errored": 0, "skipped": 0, "stage": "stage2"},
        ]
        summary = poll_and_ingest()

    mock_poll.assert_called_once_with("batch_in_progress_001")
    assert mock_ingest.call_count == 2
    assert summary.batches_polled == 1
    assert summary.batches_ingested == 2
    assert summary.items_succeeded == 18
    assert summary.items_errored == 1
    assert summary.batch_ids_ingested == ["batch_ended_a", "batch_ended_b"]


def test_poll_and_ingest_continues_when_one_batch_errors():
    """A failure in one ingest_batch must not stop the rest of the queue."""
    from docket.ai.batch_ingest import poll_and_ingest

    cur_mock = MagicMock()
    cur_mock.fetchall.side_effect = [
        [],                                       # no in-flight
        [("batch_a",), ("batch_b",)],             # two ready
    ]
    db_ctx = MagicMock()
    db_ctx.__enter__.return_value = db_ctx
    db_ctx.cursor.return_value.__enter__.return_value = cur_mock

    with patch("docket.ai.batch_ingest.db", return_value=db_ctx), \
         patch("docket.ai.batch_ingest.poll_batch"), \
         patch("docket.ai.batch_ingest.ingest_batch") as mock_ingest:
        mock_ingest.side_effect = [
            RuntimeError("simulated download failure"),
            {"succeeded": 5, "errored": 0, "skipped": 0, "stage": "stage1"},
        ]
        summary = poll_and_ingest()

    # Both batches were attempted; the bad one didn't kill the second.
    assert mock_ingest.call_count == 2
    assert summary.batches_ingested == 1
    assert summary.items_succeeded == 5


# ---------------------------------------------------------------------------
# Cost telemetry — ingest_batch must populate ai_batches.cost_usd from the
# per-message usage returned by Anthropic. Regression: prior to 2026-05-14
# the UPDATE only set ingested_at, so all batches had cost_usd=NULL.
# ---------------------------------------------------------------------------


def test_ingest_batch_writes_cost_usd_from_message_usage():
    """ingest_batch must accumulate message.usage across all successful
    results and write the calculated USD cost to ai_batches.cost_usd."""
    from docket.ai.batch_ingest import ingest_batch

    # Two successful Stage 1 messages with known usage.
    # Haiku pricing (per docket.ai.pricing): input=$1/M, output=$5/M.
    # Per-message: 1000 input + 200 output = $0.001 + $0.001 = $0.002.
    # Two messages = $0.004 total.
    def _msg_with_usage(input_t, output_t, model="claude-haiku-4-5-20251001"):
        m = _mock_stage1_message()
        m.model = model
        usage = MagicMock()
        usage.input_tokens = input_t
        usage.output_tokens = output_t
        usage.cache_creation_input_tokens = 0
        usage.cache_read_input_tokens = 0
        m.usage = usage
        return m

    results = [
        _mock_succeeded_result("stage1-101-v1", _msg_with_usage(1000, 200)),
        _mock_succeeded_result("stage1-102-v1", _msg_with_usage(1000, 200)),
    ]

    captured_sql = []

    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._ingest_stage1_message") as ingest_msg:
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        # Initial SELECT for the ai_batches row: returns (batch_pk, stage, ingested_at=None)
        cur.fetchone.return_value = (42, "stage1", None, _SUBMITTED_AT)
        # Capture every cur.execute call so we can assert on the UPDATE.
        cur.execute.side_effect = lambda *args, **kwargs: captured_sql.append(args)

        anthropic_client = MagicMock()
        anthropic_cls.return_value = anthropic_client
        anthropic_client.messages.batches.results.return_value = iter(results)

        ingest_msg.return_value = None  # both successful ingests are no-ops

        out = ingest_batch("msgbatch_cost_test")

    assert out["succeeded"] == 2
    # Find the UPDATE on ai_batches and verify cost_usd is non-zero.
    updates = [c for c in captured_sql if "UPDATE ai_batches" in c[0]]
    assert len(updates) == 1
    sql, params = updates[0]
    assert "cost_usd" in sql, "UPDATE must write cost_usd column"
    assert params[1] == 42  # batch_pk
    # Expected: 2 messages × (1000 * $1/M input + 200 * $5/M output)
    #         = 2 × ($0.001 + $0.001) = $0.004
    expected_cost = 2 * (1000 * (1.0 / 1_000_000) + 200 * (5.0 / 1_000_000))
    assert abs(params[0] - expected_cost) < 1e-9, (
        f"Expected cost ~${expected_cost:.6f}, got ${params[0]:.6f}"
    )


def test_ingest_batch_captures_anthropic_error_message_on_errored_result():
    """Pattern B from issue #34 follow-up: when Anthropic's Batches API
    returns ``result.type='errored'`` for a specific item, we want to
    capture the SDK's ``result.error`` so operators can diagnose. Before
    the fix, ``last_error_message`` was just the marker
    ``"batch result type=errored"`` — no actual reason.
    """
    from docket.ai.batch_ingest import ingest_batch

    errored = MagicMock()
    errored.custom_id = "stage1-999-v1"
    errored.result.type = "errored"
    errored.result.error = MagicMock()
    errored.result.error.type = "invalid_request_error"
    errored.result.error.message = "prompt is too long: 250000 tokens > max 200000"

    captured_mark_args: list = []

    def _capture_mark(item_id, reason):
        captured_mark_args.append((item_id, reason))

    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._mark_failed_permanent",
               side_effect=_capture_mark):
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (44, "stage1", None, _SUBMITTED_AT)

        anthropic_client = MagicMock()
        anthropic_cls.return_value = anthropic_client
        anthropic_client.messages.batches.results.return_value = iter([errored])

        ingest_batch("msgbatch_errored_with_reason")

    assert len(captured_mark_args) == 1
    item_id, reason = captured_mark_args[0]
    assert item_id == 999
    # The reason should include both the type and the SDK's message,
    # so an operator can diagnose without round-tripping back to
    # Anthropic's console.
    assert "errored" in reason
    assert "invalid_request_error" in reason
    assert "prompt is too long" in reason


def test_ingest_batch_writes_zero_cost_when_no_successful_results():
    """A batch where every result errored should still write cost_usd=0
    (not NULL) so the column reliably reflects ingest history."""
    from docket.ai.batch_ingest import ingest_batch

    errored = MagicMock()
    errored.custom_id = "stage1-999-v1"
    errored.result.type = "errored"

    captured_sql = []

    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._mark_failed_permanent"):
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (43, "stage1", None, _SUBMITTED_AT)
        cur.execute.side_effect = lambda *args, **kwargs: captured_sql.append(args)

        anthropic_client = MagicMock()
        anthropic_cls.return_value = anthropic_client
        anthropic_client.messages.batches.results.return_value = iter([errored])

        out = ingest_batch("msgbatch_all_errored")

    assert out["errored"] == 1
    assert out["succeeded"] == 0
    updates = [c for c in captured_sql if "UPDATE ai_batches" in c[0]]
    assert len(updates) == 1
    _, params = updates[0]
    assert params[0] == 0.0  # cost_usd
    assert params[1] == 43  # batch_pk


# ---------------------------------------------------------------------------
# Plan `item-summaries-say-only-the-text`, M3: the dollar check and the
# bracket check reach the batch path through the same `settle_rewrite`.
# ---------------------------------------------------------------------------

_FIGURE_TEXT = dict(
    title='A Resolution amending the agreement with Acme Industries',
    description='Amending the agreement to an amount not to exceed $1,314,000.00.',
)


def test_validate_stage2_payload_sends_unsupported_figure_back_once():
    from docket.ai.batch_ingest import _validate_stage2_payload

    first = dict(_VALID_STAGE2, headline='Acme agreement grows to $1.3M')
    second = dict(_VALID_STAGE2, headline='Acme agreement grows to $1.314M')
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(second)
        rewrite = _validate_stage2_payload(
            first, item_id=42, retry_ctx=_retry_ctx(**_FIGURE_TEXT))
        retry_msg = mock_client.messages.create.call_args.kwargs['messages'][0]['content']

    assert mock_client.messages.create.call_count == 1
    assert (
        "headline carries $1.3M, which is not in the item's title or description. "
        "The dollar figures the text gives are: $1,314,000.00."
    ) in retry_msg
    assert rewrite.headline == 'Acme agreement grows to $1.314M'
    assert rewrite.text_fallback is None


def test_validate_stage2_payload_two_unsupported_figures_take_the_fallback():
    from docket.ai.batch_ingest import _validate_stage2_payload

    bad = dict(_VALID_STAGE2, headline='Acme agreement grows to $1.3M')
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(bad)
        rewrite = _validate_stage2_payload(
            bad, item_id=42, retry_ctx=_retry_ctx(**_FIGURE_TEXT))

    assert mock_client.messages.create.call_count == 1
    assert rewrite.headline is None and rewrite.why_it_matters is None
    assert rewrite.significance_score == 7
    assert rewrite.text_fallback == (
        "dollar figure $1.3M in headline not in the item's text after one retry")


def test_validate_stage2_payload_bracket_is_sent_back_then_takes_the_fallback():
    from docket.ai.batch_ingest import _validate_stage2_payload

    bad = dict(_VALID_STAGE2, headline='Acme wins [amount] contract')
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(bad)
        rewrite = _validate_stage2_payload(
            bad, item_id=42, retry_ctx=_retry_ctx(**_FIGURE_TEXT))
        retry_msg = mock_client.messages.create.call_args.kwargs['messages'][0]['content']

    assert mock_client.messages.create.call_count == 1
    assert "headline carries the placeholder [amount]." in retry_msg
    assert rewrite.headline is None
    assert rewrite.text_fallback == 'placeholder [amount] in headline after one retry'


def test_validate_stage2_payload_api_error_on_figure_retry_gives_fallback():
    from docket.ai.batch_ingest import _validate_stage2_payload

    bad = dict(_VALID_STAGE2, headline='Acme agreement grows to $1.3M')
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.side_effect = _api_error()
        rewrite = _validate_stage2_payload(
            bad, item_id=42, retry_ctx=_retry_ctx(**_FIGURE_TEXT))

    assert rewrite.headline is None
    assert rewrite.text_fallback == (
        "dollar figure $1.3M in headline not in the item's text; "
        "the retry could not be made")


def test_ingest_stage2_unsupported_figure_reaches_finalize_as_the_fallback():
    bad = dict(_VALID_STAGE2, headline='Acme agreement grows to $1.3M')
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(bad)
        rewrite = _ingest_stage2_with_item(_stage2_item(**_FIGURE_TEXT), bad)
    assert mock_client.messages.create.call_count == 1
    assert rewrite.headline is None
    assert rewrite.text_fallback == (
        "dollar figure $1.3M in headline not in the item's text after one retry")


# ---------------------------------------------------------------------------
# Plan `item-summaries-say-only-the-text`, M4: the batch path chooses the
# voice by the meeting's date, as of the day the batch was submitted, and
# stores the voice and version of the prompt it sent.
# ---------------------------------------------------------------------------

_M4_MUNI_SLUG = 'test_batch_ingest_voice_muni'


def _m4_seed(meeting_date):
    """One city, one meeting on `meeting_date`, one extracted item with
    Stage 1 facts. Returns (meeting_id, item_id)."""
    import json
    from docket.db import db

    with db() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO municipalities (slug, name, state, adapter_class, active)
            VALUES (%s, 'Test Batch Voice', 'AL', 'granicus', TRUE)
            ON CONFLICT (slug) DO UPDATE SET active = TRUE
            RETURNING id
            """,
            [_M4_MUNI_SLUG],
        )
        muni_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO meetings (municipality_id, meeting_type, meeting_date, source_url, title)
            VALUES (%s, 'council', %s, 'http://test.batchvoice.example', 'Test Voice Meeting')
            RETURNING id
            """,
            [muni_id, meeting_date],
        )
        meeting_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO agenda_items
                (meeting_id, title, description, is_consent, processing_status, extracted_facts)
            VALUES (%s, 'A Resolution approving an agreement for HVAC service',
                    'An agreement with Acme Industries for HVAC service at City Hall.',
                    FALSE, 'extracted', %s::jsonb)
            RETURNING id
            """,
            [meeting_id, json.dumps(VALID_STAGE1_TOOL_INPUT)],
        )
        item_id = cur.fetchone()[0]
    return meeting_id, item_id


def _m4_cleanup(meeting_id, item_id):
    from docket.db import db

    with db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = %s", [item_id])
        cur.execute("DELETE FROM meetings WHERE id = %s", [meeting_id])
        cur.execute("DELETE FROM municipalities WHERE slug = %s", [_M4_MUNI_SLUG])


def _m4_stored(item_id):
    from docket.db import db

    with db() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT ai_rewrite_voice, ai_rewrite_version, processing_status::text, headline "
            "FROM agenda_items WHERE id = %s",
            [item_id],
        )
        return cur.fetchone()


def _chicago_today():
    from zoneinfo import ZoneInfo

    return datetime.datetime.now(ZoneInfo("America/Chicago")).date()


def test_load_item_view_returns_meeting_date_and_voice_as_of():
    from docket.ai.batch_ingest import _load_item_view

    meeting_id, item_id = _m4_seed(datetime.date(2026, 3, 1))
    try:
        item, facts = _load_item_view(item_id, datetime.date(2026, 2, 28))
        assert facts is not None
        assert item.meeting_date == datetime.date(2026, 3, 1)
        assert item.voice_as_of == datetime.date(2026, 2, 28)
        assert item.city_name == 'Test Batch Voice'

        item, _ = _load_item_view(item_id)
        assert item.meeting_date == datetime.date(2026, 3, 1)
        assert item.voice_as_of is None
    finally:
        _m4_cleanup(meeting_id, item_id)


def test_batch_submitted_before_the_meeting_and_ingested_after_stores_upcoming():
    """A batch submitted the day before a meeting and ingested the day after
    sent the upcoming prompt, so the row is stored with voice `upcoming` and
    the upcoming version; `recast_post_meeting_ai` then finds it."""
    from docket.ai import batch_ingest
    from docket.ai.rewrite import (
        ITEM_REWRITE_PROMPT_UPCOMING_VERSION,
        ITEM_REWRITE_PROMPT_VERSION,
    )

    today = _chicago_today()
    meeting_day = today - datetime.timedelta(days=1)
    submitted_day = today - datetime.timedelta(days=2)
    meeting_id, item_id = _m4_seed(meeting_day)
    try:
        rewrite = batch_ingest._ingest_stage2_message(
            item_id, _mock_stage2_message(dict(_VALID_STAGE2)), submitted_day)
        assert rewrite.headline == _VALID_STAGE2["headline"]
        voice, version, status, headline = _m4_stored(item_id)
        assert status == "completed"
        assert headline == _VALID_STAGE2["headline"]
        assert voice == "upcoming"
        assert version == ITEM_REWRITE_PROMPT_UPCOMING_VERSION
        assert version != ITEM_REWRITE_PROMPT_VERSION
    finally:
        _m4_cleanup(meeting_id, item_id)


def test_batch_submitted_after_the_meeting_stores_completed():
    from docket.ai import batch_ingest
    from docket.ai.rewrite import ITEM_REWRITE_PROMPT_VERSION

    today = _chicago_today()
    meeting_id, item_id = _m4_seed(today - datetime.timedelta(days=3))
    try:
        batch_ingest._ingest_stage2_message(
            item_id, _mock_stage2_message(dict(_VALID_STAGE2)),
            today - datetime.timedelta(days=2))
        voice, version, status, _ = _m4_stored(item_id)
        assert status == "completed"
        assert voice == "completed"
        assert version == ITEM_REWRITE_PROMPT_VERSION
    finally:
        _m4_cleanup(meeting_id, item_id)


def test_ingest_stage2_message_hands_voice_as_of_to_the_item_view():
    from docket.ai import batch_ingest

    day = datetime.date(2026, 3, 1)
    with patch.object(batch_ingest, "_load_item_view", return_value=(None, None)) as load:
        with pytest.raises(batch_ingest.AIPermanentRowError):
            batch_ingest._ingest_stage2_message(7, _mock_stage2_message(dict(_VALID_STAGE2)), day)
    load.assert_called_once_with(7, day)


def test_batch_retry_is_sent_in_the_voice_of_the_first_request():
    """The live retry of a batch row goes through `select_item_voice` with
    the same item view, so it carries the prompt the batch request did."""
    from docket.ai.rewrite import SYSTEM_PROMPT_UPCOMING

    today = _chicago_today()
    item = _stage2_item(
        description='The caption again.',
        meeting_date=today - datetime.timedelta(days=1),
        voice_as_of=today - datetime.timedelta(days=2),
    )
    overlong = dict(_VALID_STAGE2, headline="x" * 90)
    with patch("docket.ai.rewrite.anthropic_client") as mock_client:
        mock_client.messages.create.return_value = _mock_stage2_message(dict(_VALID_STAGE2))
        rewrite = _ingest_stage2_with_item(item, overlong)
    assert rewrite.headline == _VALID_STAGE2["headline"]
    assert mock_client.messages.create.call_count == 1
    system = mock_client.messages.create.call_args.kwargs["system"]
    assert system[0]["text"] == SYSTEM_PROMPT_UPCOMING


def test_ingest_batch_passes_the_chicago_date_of_submitted_at():
    """`ingest_batch` reads `ai_batches.submitted_at` and hands each Stage 2
    row its Chicago date: 03:00 UTC on 2026-03-02 is 2026-03-01 there."""
    from docket.ai.batch_ingest import ingest_batch
    from docket.ai.rewrite_schema import ItemRewrite

    plain = ItemRewrite(
        is_substantive=True, headline="Council approves new HVAC contract",
        why_it_matters=None, significance_rationale="r", significance_score=7,
        consent_placement_rationale="r", consent_placement_score=2,
        suggested_badge_slugs=[], confidence="high")
    msg = _mock_stage2_message(_VALID_STAGE2)
    msg.usage = None
    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._ingest_stage2_message", return_value=plain) as ingest_msg:
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (42, "stage2", None, _SUBMITTED_AT)
        anthropic_cls.return_value.messages.batches.results.return_value = iter(
            [_mock_succeeded_result("stage2-101-v4", msg)])
        out = ingest_batch("msgbatch_voice")
        select_sql = cur.execute.call_args_list[0].args[0]

    assert out["succeeded"] == 1
    assert "submitted_at" in select_sql
    ingest_msg.assert_called_once_with(101, msg, datetime.date(2026, 3, 1))


def test_ingest_batch_cost_holds_the_live_retry():
    """The live retry of a batch answer that failed a check is a full-price
    call outside the batch's own results (the review of 2026-12-19). Its
    usage is emitted by `_retry_with_feedback` through `track_usage`;
    ingest_batch must capture it into ai_batches.cost_usd."""
    from docket.ai.batch_ingest import ingest_batch
    from docket.ai.pricing import Usage, track_usage

    model = "claude-haiku-4-5-20251001"
    msg = _mock_stage2_message({})
    msg.model = model
    usage = MagicMock()
    usage.input_tokens = 1000
    usage.output_tokens = 200
    usage.cache_creation_input_tokens = 0
    usage.cache_read_input_tokens = 0
    msg.usage = usage

    def _ingest_with_a_retry(item_id, message, voice_as_of):
        # What rewrite._retry_with_feedback does after its live call.
        track_usage(model, Usage(input_tokens=3000, cache_creation_input_tokens=0,
                                 cache_read_input_tokens=0, output_tokens=400))
        return None

    captured_sql = []
    with patch("docket.ai.batch_ingest.db") as mock_db, \
         patch("docket.ai.batch_ingest.anthropic.Anthropic") as anthropic_cls, \
         patch("docket.ai.batch_ingest._ingest_stage2_message",
               side_effect=_ingest_with_a_retry):
        cur = mock_db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
        cur.fetchone.return_value = (42, "stage2", None, _SUBMITTED_AT)
        cur.execute.side_effect = lambda *args, **kwargs: captured_sql.append(args)
        anthropic_cls.return_value.messages.batches.results.return_value = iter(
            [_mock_succeeded_result("stage2-101-v5", msg)])

        out = ingest_batch("msgbatch_retry_cost")

    assert out["succeeded"] == 1
    updates = [c for c in captured_sql if "UPDATE ai_batches" in c[0]]
    assert len(updates) == 1
    expected = (1000 + 3000) * (1.0 / 1_000_000) + (200 + 400) * (5.0 / 1_000_000)
    assert abs(updates[0][1][0] - expected) < 1e-9
