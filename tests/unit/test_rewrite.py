"""Tests for Stage 2 rewrite worker (`docket.ai.rewrite`)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from docket.ai.rewrite import (
    ITEM_REWRITE_PROMPT_VERSION,
    build_user_message,
    rewrite_item,
)
from docket.ai.rewrite_schema import ItemRewrite
from docket.ai.extraction_schema import NextSteps, StructuredFacts


def make_item(**kw):
    """Lightweight fixture for an item view (mirrors test_extraction.py)."""
    defaults = {
        'id': 1,
        'city_name': 'Birmingham',
        # The title holds the figure the stock headline below carries: the
        # dollar check (plan `item-summaries-say-only-the-text`, M3) refuses
        # a figure the item's text lacks.
        'title': "Award of HVAC contract to Acme Industries for $4,200,000",
        'description': "Long valid body content with full agenda item description text.",
        'sponsor': None,
        'dollars_amount': 4200000,
        'topic': 'contracts',
        'is_consent': False,
    }
    defaults.update(kw)
    return type('Item', (), defaults)()


def _title(n: int) -> str:
    """A title of exactly `n` characters that holds the stock headline's
    figure, for the tests whose item has a title and nothing else."""
    title = '$4,200,000 ' + 'T' * (n - 11)
    assert len(title) == n
    return title


def make_facts(**kw) -> StructuredFacts:
    """Minimal valid StructuredFacts for use in tests."""
    defaults = dict(
        funding_source='general_fund',
        counterparty='Acme Industries',
        procurement_method='competitive',
        location=None,
        action_type='contract_award',
        next_steps=NextSteps(),
        parcels_affected=None,
        acres_affected=None,
    )
    defaults.update(kw)
    return StructuredFacts(**defaults)


VALID_SUBSTANTIVE_RESPONSE = {
    'is_substantive': True,
    'headline': 'Council awards $4.2M HVAC contract to Acme',
    'why_it_matters': 'Better climate control in public buildings starting fall 2026.',
    'significance_rationale': 'Major capital expenditure with long-term operational impact.',
    'significance_score': 7,
    'consent_placement_rationale': 'High-dollar contract warrants full council debate.',
    'consent_placement_score': 2,
    'suggested_badge_slugs': [],
    'confidence': 'high',
}

VALID_PROCEDURAL_RESPONSE = {
    'is_substantive': False,
    'headline': None,
    'why_it_matters': None,
    'significance_rationale': '',
    'significance_score': None,
    'consent_placement_rationale': '',
    'consent_placement_score': None,
    'suggested_badge_slugs': [],
    'confidence': 'high',
}


def _mock_api_response(payload: dict, model: str = 'claude-haiku-4-5-20251001') -> MagicMock:
    """Build a mock Anthropic messages.create response shaped like a tool_use response."""
    mock_block = MagicMock()
    mock_block.type = 'tool_use'
    mock_block.name = 'submit_item_rewrite'
    mock_block.input = payload

    mock_response = MagicMock()
    mock_response.model = model
    mock_response.content = [mock_block]
    return mock_response


class TestBuildUserMessage:
    def test_includes_city_name(self):
        item = make_item()
        msg = build_user_message(item, make_facts(), [])
        assert "City: Birmingham" in msg

    def test_includes_title(self):
        item = make_item()
        msg = build_user_message(item, make_facts(), [])
        assert "Award of HVAC contract" in msg

    def test_includes_badge_slugs(self):
        item = make_item()
        msg = build_user_message(item, make_facts(), ['police-oversight', 'contracts'])
        assert "police-oversight" in msg
        assert "contracts" in msg

    def test_includes_facts_json(self):
        item = make_item()
        facts = make_facts()
        msg = build_user_message(item, facts, [])
        assert "Stage 1 structured facts:" in msg
        assert "Acme Industries" in msg  # counterparty appears in JSON

    def test_extra_instruction_appended(self):
        item = make_item()
        msg = build_user_message(item, make_facts(), [],
                                  extra_instruction="RETRY: Force is_substantive=true.")
        assert "RETRY: Force is_substantive=true." in msg

    def test_no_extra_instruction_no_trailing_blank(self):
        item = make_item()
        msg = build_user_message(item, make_facts(), [])
        assert not msg.endswith("\n")
        assert not msg.endswith(" ")

    def test_city_name_fallback_when_attribute_missing(self):
        """Items without city_name fall back to 'Unknown' gracefully."""
        item = type('Item', (), {
            'id': 99, 'title': 'Test', 'description': '', 'sponsor': None,
            'dollars_amount': 0, 'topic': None, 'is_consent': False,
        })()
        msg = build_user_message(item, make_facts(), [])
        assert "City: Unknown" in msg


class TestRewriteItemHappyPathSubstantive:
    def test_returns_itemrewrite_and_model_id(self):
        """With mocked tool_use response, rewrite_item returns a valid ItemRewrite."""
        item = make_item()
        facts = make_facts()

        mock_response = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = mock_response
            rewrite, model_id = rewrite_item(item, facts, [])

        assert isinstance(rewrite, ItemRewrite)
        assert rewrite.is_substantive is True
        assert rewrite.headline == 'Council awards $4.2M HVAC contract to Acme'
        assert rewrite.significance_score == 7
        assert model_id == 'claude-haiku-4-5-20251001'

    def test_api_call_uses_tool_use(self):
        """The API call must include tools= and tool_choice= (enforces structured output)."""
        item = make_item()
        facts = make_facts()
        mock_response = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)
        captured_calls = []

        def capture_create(**kwargs):
            captured_calls.append(kwargs)
            return mock_response

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.side_effect = capture_create
            rewrite_item(item, facts, [])

        assert captured_calls, "API was not called"
        call = captured_calls[0]
        assert 'tools' in call, "tools= must be passed to messages.create"
        assert 'tool_choice' in call, "tool_choice= must be passed to messages.create"
        assert call['tool_choice']['type'] == 'tool'
        assert call['tool_choice']['name'] == 'submit_item_rewrite'

    def test_passes_badge_slugs_to_user_message(self):
        """enabled_policy_badges appear in the user message sent to the API."""
        item = make_item()
        facts = make_facts()
        badges = ['police-oversight', 'tax-abatement']

        mock_response = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)
        captured_calls = []

        def capture_create(**kwargs):
            captured_calls.append(kwargs)
            return mock_response

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.side_effect = capture_create
            rewrite_item(item, facts, badges)

        assert captured_calls, "API was not called"
        user_content = captured_calls[0]['messages'][0]['content']
        assert 'police-oversight' in user_content

    def test_served_model_used_for_cache_put(self):
        """cache_put is called with the served model id (decision #42)."""
        item = make_item()
        facts = make_facts()

        served = 'claude-haiku-4-5-20251001-variant'
        mock_response = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE, model=served)
        captured_puts = []

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put', side_effect=lambda *a, **kw: captured_puts.append(kw)):
            mock_client.messages.create.return_value = mock_response
            _, model_id = rewrite_item(item, facts, [])

        assert model_id == served
        assert captured_puts, "cache_put was not called"
        assert captured_puts[0]['model'] == served
        assert captured_puts[0]['prompt_version'] == ITEM_REWRITE_PROMPT_VERSION


class TestRewriteItemHappyPathProcedural:
    def test_procedural_returns_valid_itemrewrite(self):
        """Procedural shape (is_substantive=false) passes Pydantic validation."""
        item = make_item(
            title="Roll Call",
            description="",
            dollars_amount=0,
            topic=None,
        )
        facts = make_facts(action_type='other', counterparty=None)
        mock_response = _mock_api_response(VALID_PROCEDURAL_RESPONSE)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = mock_response
            rewrite, model_id = rewrite_item(item, facts, [])

        assert isinstance(rewrite, ItemRewrite)
        assert rewrite.is_substantive is False
        assert rewrite.headline is None
        assert rewrite.why_it_matters is None
        assert rewrite.significance_score is None
        assert rewrite.consent_placement_score is None
        assert rewrite.suggested_badge_slugs == []


class TestRewriteItemErrorPaths:
    def test_raises_on_schema_violation(self):
        """Pydantic ValidationError if tool_use block input violates ItemRewrite constraints."""
        item = make_item()
        facts = make_facts()

        # Substantive item with headline too short (< 10 chars) — violates decision #87
        bad_payload = {
            'is_substantive': True,
            'headline': 'Approved',  # 8 chars — fails >= 10 check
            'why_it_matters': 'Some impact.',
            'significance_rationale': 'Minor.',
            'significance_score': 5,
            'consent_placement_rationale': 'Routine.',
            'consent_placement_score': 8,
            'suggested_badge_slugs': [],
            'confidence': 'medium',
        }
        mock_response = _mock_api_response(bad_payload)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = mock_response
            with pytest.raises(Exception):  # Pydantic ValidationError
                rewrite_item(item, facts, [])

    def test_procedural_with_headline_raises(self):
        """Procedural item with non-null headline violates procedural_consistency."""
        item = make_item(title="Approval of Minutes")
        facts = make_facts()

        bad_payload = {
            'is_substantive': False,
            'headline': 'Should be null',  # violates procedural constraint
            'why_it_matters': None,
            'significance_rationale': '',
            'significance_score': None,
            'consent_placement_rationale': '',
            'consent_placement_score': None,
            'suggested_badge_slugs': [],
            'confidence': 'high',
        }
        mock_response = _mock_api_response(bad_payload)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = mock_response
            with pytest.raises(Exception):  # ValidationError from procedural_consistency
                rewrite_item(item, facts, [])


class TestRewriteItemCacheBehavior:
    def test_cache_hit_skips_api_call(self):
        """On cache hit, the Anthropic API is NOT called."""
        item = make_item()
        facts = make_facts()

        cached_payload = {
            'response': VALID_SUBSTANTIVE_RESPONSE,
            'model': 'claude-haiku-4-5-20251001',
        }

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=cached_payload), \
             patch('docket.ai.rewrite.cache_put'):
            rewrite, model_id = rewrite_item(item, facts, [])
            mock_client.messages.create.assert_not_called()

        assert isinstance(rewrite, ItemRewrite)
        assert rewrite.is_substantive is True
        assert model_id == 'claude-haiku-4-5-20251001'

    def test_extra_instruction_changes_cache_key(self):
        """extra_instruction changes user_msg, which changes the cache key."""
        item = make_item()
        facts = make_facts()
        mock_response = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)

        cache_keys_seen = []

        def capture_cache_get(key):
            cache_keys_seen.append(key)
            return None

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', side_effect=capture_cache_get), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = mock_response
            rewrite_item(item, facts, [])
            rewrite_item(item, facts, [], extra_instruction="RETRY: override")

        assert len(cache_keys_seen) == 2
        assert cache_keys_seen[0] != cache_keys_seen[1], \
            "extra_instruction must produce a distinct cache key"

    def test_returns_result_even_if_cache_put_fails(self):
        """A transient DB error during cache_put must not drop an already-billed result."""
        item = make_item()
        facts = make_facts()
        mock_response = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put',
                   side_effect=RuntimeError("simulated DB hiccup")):
            mock_client.messages.create.return_value = mock_response
            rewrite, model_id = rewrite_item(item, facts, [])

        assert isinstance(rewrite, ItemRewrite)
        assert rewrite.is_substantive is True
        assert model_id == 'claude-haiku-4-5-20251001'

    def test_cached_answer_that_no_longer_passes_is_a_miss(self):
        """A cached answer whose headline is over the cap is not served and
        not cut: the model is asked afresh (plan
        `item-summaries-say-only-the-text`, M2)."""
        item = make_item()
        cached = {
            'response': dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE),
            'model': 'claude-haiku-4-5-20251001',
        }
        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=cached), \
             patch('docket.ai.rewrite.cache_put') as mock_put:
            mock_client.messages.create.return_value = _mock_api_response(
                VALID_SUBSTANTIVE_RESPONSE)
            rewrite, _ = rewrite_item(item, make_facts(), [])

        assert mock_client.messages.create.call_count == 1
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']
        assert mock_put.call_count == 1

    def test_cached_answer_that_breaks_a_rule_is_a_miss(self):
        item = make_item()
        cached = {
            'response': dict(ASSERTION_FAILING_PAYLOAD),
            'model': 'claude-haiku-4-5-20251001',
        }
        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=cached), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = _mock_api_response(
                VALID_SUBSTANTIVE_RESPONSE)
            rewrite, _ = rewrite_item(item, make_facts(), [])

        assert mock_client.messages.create.call_count == 1
        assert rewrite.significance_score == 7


# ---------------------------------------------------------------------------
# Too long is sent back once, never cut (plan
# `item-summaries-say-only-the-text`, M2). These restate the three tests
# that pinned the cut: two in this file (an over-length headline through
# `rewrite_item`, and the cutting helper called directly) and one in
# `tests/unit/test_batch_ingest.py`.
# ---------------------------------------------------------------------------

# 96 characters; the cap is 80. It holds no dollar figure, so the tests of
# length meet the length rule alone and not the dollar check (M3).
OVERLONG_HEADLINE = (
    'City awards citywide drainage and stormwater management contract '
    'to Southeastern Sealcoating Inc'
)
OVERLONG_WHY = 'Residents along the corridor will see ' + 'more work ' * 30 + '.'  # 339


def _run_rewrite(payloads, item=None, **kw):
    """Run `rewrite_item` with the stubbed client answering `payloads` in
    order; return (rewrite, client mock, cache_put mock)."""
    with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
         patch('docket.ai.rewrite.cache_get', return_value=None), \
         patch('docket.ai.rewrite.cache_put') as mock_put:
        mock_client.messages.create.side_effect = [_mock_api_response(p) for p in payloads]
        rewrite, _model = rewrite_item(item or make_item(), make_facts(), [], **kw)
    return rewrite, mock_client, mock_put


def _user_msg(mock_client, n):
    return mock_client.messages.create.call_args_list[n].kwargs['messages'][0]['content']


class TestOverLengthIsSentBackNeverCut:
    def test_overlong_headline_is_sent_back_once_and_never_cut(self):
        assert len(OVERLONG_HEADLINE) == 96
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        second = dict(VALID_SUBSTANTIVE_RESPONSE,
                      headline='City awards citywide drainage contract')
        rewrite, client, mock_put = _run_rewrite([overlong, second])

        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert 'headline is 96 characters, 16 over the limit of 80.' in retry_msg
        assert 'It will not be cut for you.' in retry_msg
        assert 'Your previous answer was rejected and nothing from it was stored:' in retry_msg
        # The first message did not hold the feedback.
        assert 'rejected' not in _user_msg(client, 0)
        # The second answer is stored whole.
        assert rewrite.headline == 'City awards citywide drainage contract'
        assert rewrite.text_fallback is None
        # The cache holds the answer that was accepted, not the first one.
        assert mock_put.call_count == 1
        assert mock_put.call_args.kwargs['payload']['response']['headline'] == \
            'City awards citywide drainage contract'

    def test_two_overlong_headlines_take_the_fallback(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        again = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE + ' again')
        rewrite, client, mock_put = _run_rewrite([overlong, again])

        assert client.messages.create.call_count == 2
        assert rewrite.is_substantive is True
        assert rewrite.headline is None
        assert rewrite.why_it_matters is None
        assert rewrite.significance_score == 7
        assert rewrite.consent_placement_score == 2
        assert rewrite.text_fallback == 'headline over 80 characters after one retry'
        mock_put.assert_not_called()

    def test_overlong_why_it_matters_is_sent_back_once(self):
        assert len(OVERLONG_WHY) > 280
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, why_it_matters=OVERLONG_WHY)
        rewrite, client, _put = _run_rewrite([overlong, VALID_SUBSTANTIVE_RESPONSE])

        assert client.messages.create.call_count == 2
        assert (f'why_it_matters is {len(OVERLONG_WHY)} characters, '
                f'{len(OVERLONG_WHY) - 280} over the limit of 280.') in _user_msg(client, 1)
        assert rewrite.why_it_matters == VALID_SUBSTANTIVE_RESPONSE['why_it_matters']
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']

    def test_two_overlong_why_it_matters_take_the_fallback(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, why_it_matters=OVERLONG_WHY)
        rewrite, client, mock_put = _run_rewrite([overlong, overlong])

        assert client.messages.create.call_count == 2
        assert rewrite.headline is None
        assert rewrite.why_it_matters is None
        assert rewrite.significance_score == 7
        assert rewrite.text_fallback == 'why_it_matters over 280 characters after one retry'
        mock_put.assert_not_called()

    def test_both_lines_overlong_twice_names_both_in_the_reason(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE,
                        why_it_matters=OVERLONG_WHY)
        rewrite, client, _put = _run_rewrite([overlong, overlong])
        retry_msg = _user_msg(client, 1)
        assert 'headline is 96 characters' in retry_msg
        assert f'why_it_matters is {len(OVERLONG_WHY)} characters' in retry_msg
        assert rewrite.text_fallback == (
            'headline over 80 characters after one retry; '
            'why_it_matters over 280 characters after one retry'
        )

    @pytest.mark.parametrize("second", ["good", "overlong"])
    def test_no_returned_string_is_a_prefix_of_the_overlong_one(self, second):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE,
                        why_it_matters=OVERLONG_WHY)
        answers = [overlong, VALID_SUBSTANTIVE_RESPONSE if second == "good" else overlong]
        rewrite, _client, _put = _run_rewrite(answers)
        for value in (rewrite.headline, rewrite.why_it_matters):
            if value is None:
                continue
            assert not OVERLONG_HEADLINE.startswith(value.rstrip())
            assert not OVERLONG_WHY.startswith(value.rstrip())

    def test_second_answer_with_null_scores_fails_the_row(self):
        from docket.ai.exceptions import AIPermanentRowError
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        with pytest.raises(AIPermanentRowError, match="after one retry"):
            _run_rewrite([overlong, ASSERTION_FAILING_PAYLOAD])

    def test_overlong_second_answer_with_null_scores_fails_the_row(self):
        """A too-long line hides the cross-field rules from the first
        validation; the null scores are read from the payload all the same
        (plan `item-retries-name-the-fault`, M1) and a row with no scores
        has nothing to store."""
        from docket.ai.exceptions import AIPermanentRowError
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        no_scores = dict(ASSERTION_FAILING_PAYLOAD, headline=OVERLONG_HEADLINE)
        with pytest.raises(AIPermanentRowError):
            _run_rewrite([overlong, no_scores])

    def test_unknown_enum_in_second_answer_does_not_fail_the_fallback(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        again = dict(overlong, confidence='very_high')
        rewrite, _client, _put = _run_rewrite([overlong, again])
        assert rewrite.text_fallback == 'headline over 80 characters after one retry'
        assert rewrite.confidence in ('high', 'medium', 'low')

    def test_feedback_follows_the_extra_instruction(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        _rewrite, client, _put = _run_rewrite(
            [overlong, VALID_SUBSTANTIVE_RESPONSE],
            extra_instruction="RETRY: Force is_substantive=true.")
        retry_msg = _user_msg(client, 1)
        assert _user_msg(client, 0).endswith("RETRY: Force is_substantive=true.")
        assert ("RETRY: Force is_substantive=true.\n\n"
                "Your previous answer was rejected") in retry_msg
        assert retry_msg.endswith(
            "Answer again with every problem fixed. "
            "A cost the text does not give is left out.")

    def test_model_cannot_set_text_fallback(self):
        payload = dict(VALID_SUBSTANTIVE_RESPONSE, text_fallback='the model wrote this')
        rewrite, client, _put = _run_rewrite([payload])
        assert client.messages.create.call_count == 1
        assert rewrite.text_fallback is None
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']

    def test_retry_is_logged_with_the_item_id(self, caplog):
        import logging
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        with caplog.at_level(logging.INFO, logger='docket.ai.rewrite'):
            _run_rewrite([overlong, overlong], item=make_item(id=7731))
        infos = [r for r in caplog.records
                 if r.levelno == logging.INFO and '7731' in r.getMessage()]
        assert len(infos) == 1
        assert 'headline is 96 characters' in infos[0].getMessage()
        warnings = [r for r in caplog.records
                    if r.levelno == logging.WARNING and '7731' in r.getMessage()]
        assert any('headline over 80 characters' in r.getMessage() for r in warnings)


class TestSettleRewrite:
    def _settle(self, payload, **kw):
        from docket.ai.rewrite import settle_rewrite
        return settle_rewrite(payload, kw.pop('item', make_item()), make_facts(), [],
                              model='claude-haiku-4-5-20251001', **kw)

    def test_without_retry_an_overlong_line_takes_the_fallback_at_once(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        with patch('docket.ai.rewrite.anthropic_client') as mock_client:
            rewrite = self._settle(overlong, retry=False)
            mock_client.messages.create.assert_not_called()
        assert rewrite.headline is None
        assert rewrite.text_fallback == \
            'headline over 80 characters; the retry could not be made'

    def test_without_retry_a_broken_rule_fails_the_row(self):
        from docket.ai.exceptions import AIPermanentRowError
        with patch('docket.ai.rewrite.anthropic_client') as mock_client:
            with pytest.raises(AIPermanentRowError):
                self._settle(dict(ASSERTION_FAILING_PAYLOAD), retry=False)
            mock_client.messages.create.assert_not_called()

    def test_a_schema_mismatch_fails_at_once_with_no_retry_call(self):
        from docket.ai.exceptions import AIPermanentRowError
        bad = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE,
                   significance_score='not a number')
        with patch('docket.ai.rewrite.anthropic_client') as mock_client:
            with pytest.raises(AIPermanentRowError):
                self._settle(bad)
            mock_client.messages.create.assert_not_called()

    def test_the_callers_payload_is_not_changed(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE,
                        confidence='very_high')
        before = dict(overlong)
        with patch('docket.ai.rewrite.anthropic_client'):
            self._settle(overlong, retry=False)
        assert overlong == before

    def test_applies_the_title_only_rule(self):
        rewrite = self._settle(dict(VALID_SUBSTANTIVE_RESPONSE),
                               item=make_item(title=_title(99), description=None))
        assert rewrite.why_it_matters is None
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']


def test_the_helper_that_cut_is_gone():
    """Nothing cuts a model's line (plan `item-summaries-say-only-the-text`,
    M2); the helper that did is deleted, not left unused."""
    from docket.ai import batch_ingest, extraction, rewrite
    for mod in (extraction, rewrite, batch_ingest):
        assert [name for name in dir(mod) if 'truncat' in name.lower()] == []


# ---------------------------------------------------------------------------
# Stage 2 assertion-error retry path
# Issue #26: Haiku occasionally returns is_substantive=True with null
# scores (violates procedural_consistency validator). The retry path
# re-prompts Haiku once with the bad payload + error as feedback.
# ---------------------------------------------------------------------------


# A payload that passes the JSON schema but fails the procedural_consistency
# @model_validator (substantive items must have non-null scores).
ASSERTION_FAILING_PAYLOAD = {
    'is_substantive': True,
    'headline': 'Council approves new HVAC contract',
    'why_it_matters': 'Better climate control in public buildings.',
    'significance_rationale': 'Capital project with operational impact.',
    'significance_score': None,  # null score on substantive item → assert fires
    'consent_placement_rationale': 'Routine high-dollar contract.',
    'consent_placement_score': None,
    'suggested_badge_slugs': [],
    'confidence': 'medium',
}


class TestRewriteItemAssertionRetry:
    """Stage 2 assertion-error retry — issue #26."""

    def test_retries_assertion_error_then_succeeds(self):
        """Bad payload (null scores on substantive) → re-prompts Haiku → valid."""
        item = make_item()
        facts = make_facts()
        bad_resp = _mock_api_response(ASSERTION_FAILING_PAYLOAD)
        good_resp = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.side_effect = [bad_resp, good_resp]
            rewrite, _ = rewrite_item(item, facts, [])

        assert mock_client.messages.create.call_count == 2, \
            "expected exactly one retry after the initial assertion failure"
        assert isinstance(rewrite, ItemRewrite)
        assert rewrite.significance_score == 7

    def test_raises_when_retry_also_fails(self):
        """Two consecutive assertion-failing responses → AIPermanentRowError."""
        from docket.ai.exceptions import AIPermanentRowError
        item = make_item()
        facts = make_facts()
        bad_resp = _mock_api_response(ASSERTION_FAILING_PAYLOAD)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.side_effect = [bad_resp, bad_resp]
            with pytest.raises(AIPermanentRowError, match="after one retry"):
                rewrite_item(item, facts, [])

        assert mock_client.messages.create.call_count == 2, \
            "retry should fire exactly once, not loop"

    def test_retry_feedback_states_the_broken_rule(self):
        """The retry's feedback states the rule the answer broke, in its
        own words, so the model can correct itself."""
        item = make_item()
        facts = make_facts()
        bad_resp = _mock_api_response(ASSERTION_FAILING_PAYLOAD)
        good_resp = _mock_api_response(VALID_SUBSTANTIVE_RESPONSE)

        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.side_effect = [bad_resp, good_resp]
            rewrite_item(item, facts, [])

        # The retry call's user message should mention the failure
        retry_call = mock_client.messages.create.call_args_list[1]
        retry_user_msg = retry_call.kwargs['messages'][0]['content']
        assert 'your previous answer was rejected' in retry_user_msg.lower()
        assert 'significance_score' in retry_user_msg
        assert 'at least 10 characters' in retry_user_msg


# --- title-only items (plan `item-summaries-say-only-the-text`, M1) ---------

TITLE_ONLY_LINE = "Description: (none; the title is this item's only text)"


class TestTitleOnlyItems:
    """An item whose only text is a short title gets a headline and no
    why_it_matters, whatever the model returned."""

    def _run(self, item, payload=None):
        mock_response = _mock_api_response(payload or VALID_SUBSTANTIVE_RESPONSE)
        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=None), \
             patch('docket.ai.rewrite.cache_put'):
            mock_client.messages.create.return_value = mock_response
            rewrite, _model = rewrite_item(item, make_facts(), [])
            user_msg = mock_client.messages.create.call_args.kwargs['messages'][0]['content']
        return rewrite, user_msg

    def test_short_title_alone_loses_why_it_matters(self):
        item = make_item(title=_title(99), description=None)
        rewrite, user_msg = self._run(item)
        assert rewrite.is_substantive is True
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']
        assert rewrite.why_it_matters is None
        assert TITLE_ONLY_LINE in user_msg

    def test_title_of_100_characters_keeps_why_it_matters(self):
        item = make_item(title=_title(100), description=None)
        rewrite, user_msg = self._run(item)
        assert rewrite.why_it_matters == VALID_SUBSTANTIVE_RESPONSE['why_it_matters']
        assert TITLE_ONLY_LINE in user_msg

    def test_empty_description_is_no_description(self):
        item = make_item(title=_title(99), description="   ")
        rewrite, user_msg = self._run(item)
        assert rewrite.why_it_matters is None
        assert TITLE_ONLY_LINE in user_msg

    def test_item_with_description_keeps_why_it_matters(self):
        item = make_item(title=_title(20))
        rewrite, user_msg = self._run(item)
        assert rewrite.why_it_matters == VALID_SUBSTANTIVE_RESPONSE['why_it_matters']
        assert TITLE_ONLY_LINE not in user_msg

    def test_cache_hit_on_title_only_item_loses_why_it_matters(self):
        item = make_item(title=_title(99), description=None)
        cached = {'response': VALID_SUBSTANTIVE_RESPONSE, 'model': 'claude-haiku-4-5-20251001'}
        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=cached), \
             patch('docket.ai.rewrite.cache_put'):
            rewrite, _model = rewrite_item(item, make_facts(), [])
            mock_client.messages.create.assert_not_called()
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']
        assert rewrite.why_it_matters is None

    def test_procedural_answer_on_title_only_item_is_unchanged(self):
        item = make_item(title="Roll call", description=None)
        rewrite, _msg = self._run(item, VALID_PROCEDURAL_RESPONSE)
        assert rewrite.is_substantive is False
        assert rewrite.headline is None

    def test_model_null_why_it_matters_is_accepted(self):
        """A substantive answer may leave why_it_matters null for any item."""
        item = make_item()
        payload = dict(VALID_SUBSTANTIVE_RESPONSE, why_it_matters=None)
        rewrite, _msg = self._run(item, payload)
        assert rewrite.is_substantive is True
        assert rewrite.why_it_matters is None

    def test_apply_title_only_leaves_other_fields(self):
        from docket.ai.rewrite import apply_title_only
        rewrite = ItemRewrite.model_validate(VALID_SUBSTANTIVE_RESPONSE)
        out = apply_title_only(rewrite, make_item(title=_title(99), description=None))
        assert out.why_it_matters is None
        assert out.model_dump(exclude={'why_it_matters'}) == \
            rewrite.model_dump(exclude={'why_it_matters'})
        same = apply_title_only(rewrite, make_item())
        assert same.why_it_matters == rewrite.why_it_matters


def test_user_message_with_description_is_byte_for_byte_unchanged():
    """Only an item with no description gets the new line, so every other
    item keeps its cache key."""
    item = make_item()
    facts = make_facts()
    expected = "\n".join([
        "City: Birmingham",
        "Available policy badge slugs: (none)",
        "",
        "Title: Award of HVAC contract to Acme Industries for $4,200,000",
        "Description: Long valid body content with full agenda item description text.",
        "Sponsor: unknown",
        "Dollar amount: 4200000",
        "Topic (legacy): contracts",
        "Is on consent agenda: False",
        "",
        "Stage 1 structured facts:",
        json.dumps(facts.model_dump(mode='json'), indent=2),
    ])
    assert build_user_message(item, facts, []) == expected


def test_user_message_without_description_says_title_is_only_text():
    for title in ("T" * 99, "T" * 100, "T" * 300):
        msg = build_user_message(make_item(title=title, description=None), make_facts(), [])
        assert TITLE_ONLY_LINE in msg.split("\n")
        assert "Description: \n" not in msg


def test_retry_feedback_does_not_require_why_it_matters():
    """A substantive item may have no why_it_matters, so the retry must
    not tell the model the field is required."""
    with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
         patch('docket.ai.rewrite.cache_get', return_value=None), \
         patch('docket.ai.rewrite.cache_put'):
        mock_client.messages.create.side_effect = [
            _mock_api_response(ASSERTION_FAILING_PAYLOAD),
            _mock_api_response(VALID_SUBSTANTIVE_RESPONSE),
        ]
        rewrite_item(make_item(), make_facts(), [])
        retry_msg = mock_client.messages.create.call_args_list[1].kwargs['messages'][0]['content']
    assert 'rejected' in retry_msg
    assert "why_it_matters must" not in retry_msg
    assert "why_it_matters is required" not in retry_msg


# ---------------------------------------------------------------------------
# Plan `item-summaries-say-only-the-text`, M3: every dollar figure of the two
# lines is checked in code against the item's title and description, and a
# line holding a bracketed placeholder is refused. Either is one more reason
# for the single retry; a second failure stores the title-only fallback.
# ---------------------------------------------------------------------------

FIGURE_ITEM_KW = dict(
    title='A Resolution amending the agreement with Acme Industries',
    description=('Amending the agreement to an amount not to exceed '
                 '$1,314,000.00, an increase of $300,000. (Submitted by the Mayor)'),
)
UNSUPPORTED_HEADLINE = 'Acme agreement grows by $1.3M for park work'
SUPPORTED_HEADLINE = 'Acme agreement rises $300,000, up to $1,314,000'
PLAIN_WHY = 'Park work under the agreement can go on.'


def _answer(**kw):
    return dict(VALID_SUBSTANTIVE_RESPONSE, **{'why_it_matters': PLAIN_WHY, **kw})


class TestDollarFiguresAreChecked:
    def test_unsupported_headline_figure_is_sent_back_once(self):
        rewrite, client, mock_put = _run_rewrite(
            [_answer(headline=UNSUPPORTED_HEADLINE), _answer(headline=SUPPORTED_HEADLINE)],
            item=make_item(**FIGURE_ITEM_KW))

        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert 'Your previous answer was rejected and nothing from it was stored:' in retry_msg
        assert (
            "  - headline carries $1.3M, which is not in the item's title or "
            "description. The dollar figures the text gives are: $1,314,000.00; "
            "$300,000. Write the figure exactly as the text gives it, cents "
            "included, or leave it out; do not round."
        ) in retry_msg
        assert 'rejected' not in _user_msg(client, 0)
        # The supported second answer is stored whole and is what is cached.
        assert rewrite.headline == SUPPORTED_HEADLINE
        assert rewrite.why_it_matters == PLAIN_WHY
        assert rewrite.text_fallback is None
        assert mock_put.call_count == 1
        assert mock_put.call_args.kwargs['payload']['response']['headline'] == \
            SUPPORTED_HEADLINE

    def test_second_unsupported_answer_takes_the_fallback(self):
        rewrite, client, mock_put = _run_rewrite(
            [_answer(headline=UNSUPPORTED_HEADLINE),
             _answer(headline='Acme agreement grows by $1.31M')],
            item=make_item(**FIGURE_ITEM_KW))

        assert client.messages.create.call_count == 2
        assert rewrite.is_substantive is True
        assert rewrite.headline is None
        assert rewrite.why_it_matters is None
        assert rewrite.significance_score == 7
        assert rewrite.consent_placement_score == 2
        assert rewrite.text_fallback == (
            "dollar figure $1.31M in headline not in the item's text after one retry")
        mock_put.assert_not_called()

    def test_figure_in_why_it_matters_alone_is_caught(self):
        bad_why = 'Adds $1.3M to the agreement for park work.'
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme agreement amended', why_it_matters=bad_why),
             _answer(headline='Acme agreement amended', why_it_matters=bad_why)],
            item=make_item(**FIGURE_ITEM_KW))

        assert client.messages.create.call_count == 2
        assert "  - why_it_matters carries $1.3M, which is not in" in _user_msg(client, 1)
        assert 'headline carries' not in _user_msg(client, 1)
        assert rewrite.headline is None and rewrite.why_it_matters is None
        assert rewrite.text_fallback == (
            "dollar figure $1.3M in why_it_matters not in the item's text after one retry")

    def test_each_line_is_checked_and_each_figure_named(self):
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme gets $5 and $300,000',
                     why_it_matters='Adds 7 dollars and $1,314,000.'),
             _answer(headline='Acme gets $5 and $300,000',
                     why_it_matters='Adds 7 dollars and $1,314,000.')],
            item=make_item(**FIGURE_ITEM_KW))

        retry_msg = _user_msg(client, 1)
        assert '  - headline carries $5, which' in retry_msg
        assert '  - why_it_matters carries 7 dollars, which' in retry_msg
        assert 'carries $300,000' not in retry_msg
        assert 'carries $1,314,000' not in retry_msg
        assert rewrite.text_fallback == (
            "dollar figure $5 in headline not in the item's text after one retry; "
            "dollar figure 7 dollars in why_it_matters not in the item's text "
            "after one retry")

    def test_supported_figures_pass_on_the_first_call(self):
        rewrite, client, mock_put = _run_rewrite(
            [_answer(headline=SUPPORTED_HEADLINE,
                     why_it_matters='The ceiling rises to $1.314M.')],
            item=make_item(**FIGURE_ITEM_KW))

        assert client.messages.create.call_count == 1
        assert rewrite.headline == SUPPORTED_HEADLINE
        assert rewrite.why_it_matters == 'The ceiling rises to $1.314M.'
        assert mock_put.call_count == 1

    def test_a_figure_in_the_title_supports_the_line(self):
        item = make_item(title='Payment of $2,372.21 to Acme', description='body')
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme paid $2,372.21 for repairs')], item=item)
        assert client.messages.create.call_count == 1
        assert rewrite.headline == 'Acme paid $2,372.21 for repairs'

    def test_text_with_no_figure_is_said_to_have_none(self):
        item = make_item(title='Award of HVAC contract to Acme Industries')
        _rewrite, client, _put = _run_rewrite(
            [dict(VALID_SUBSTANTIVE_RESPONSE), _answer(headline='Acme wins HVAC contract')],
            item=item)

        assert client.messages.create.call_count == 2
        assert (
            "  - headline carries $4.2M, which is not in the item's title or "
            "description. The text gives no dollar figure. Write the figure "
            "exactly as the text gives it, cents included, or leave it out; "
            "do not round."
        ) in _user_msg(client, 1)

    def test_the_figures_the_text_gives_are_listed_once_each(self):
        item = make_item(title='Payment of $500 and $500 and $20', description=None)
        _rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme is paid $600 today'), _answer(headline='Acme is paid $500')],
            item=item)
        assert 'The dollar figures the text gives are: $500; $20. Write' in _user_msg(client, 1)

    def test_a_bare_dollar_sign_is_sent_back(self):
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme agreement grows by $ unknown'),
             _answer(headline='Acme agreement grows by $ unknown')],
            item=make_item(**FIGURE_ITEM_KW))
        assert '  - headline carries $, which is not in' in _user_msg(client, 1)
        assert rewrite.text_fallback == (
            "dollar figure $ in headline not in the item's text after one retry")

    def test_length_first_then_a_figure_takes_the_fallback_for_the_figure(self):
        rewrite, client, _put = _run_rewrite(
            [_answer(headline=OVERLONG_HEADLINE), _answer(headline=UNSUPPORTED_HEADLINE)],
            item=make_item(**FIGURE_ITEM_KW))
        assert client.messages.create.call_count == 2
        assert rewrite.headline is None
        assert rewrite.text_fallback == (
            "dollar figure $1.3M in headline not in the item's text after one retry")

    def test_an_answer_that_needed_enum_coercion_is_checked_too(self):
        rewrite, client, _put = _run_rewrite(
            [_answer(headline=UNSUPPORTED_HEADLINE, confidence='very_high'),
             _answer(headline=UNSUPPORTED_HEADLINE, confidence='very_high')],
            item=make_item(**FIGURE_ITEM_KW))
        assert client.messages.create.call_count == 2
        assert '  - headline carries $1.3M, which' in _user_msg(client, 1)
        assert rewrite.text_fallback == (
            "dollar figure $1.3M in headline not in the item's text after one retry")

    def test_second_answer_with_null_scores_still_fails_the_row(self):
        from docket.ai.exceptions import AIPermanentRowError
        with pytest.raises(AIPermanentRowError):
            _run_rewrite(
                [_answer(headline=UNSUPPORTED_HEADLINE), dict(ASSERTION_FAILING_PAYLOAD)],
                item=make_item(**FIGURE_ITEM_KW))

    def test_a_procedural_answer_is_not_checked(self):
        rewrite, client, _put = _run_rewrite(
            [dict(VALID_PROCEDURAL_RESPONSE)], item=make_item(**FIGURE_ITEM_KW))
        assert client.messages.create.call_count == 1
        assert rewrite.is_substantive is False

    def test_why_it_matters_of_a_title_only_item_is_not_checked(self):
        """Code removes that line whatever it says, so a figure in it is no
        reason to ask the model again."""
        item = make_item(title='Payment of $500 to Acme Industries', description=None)
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme is paid $500',
                     why_it_matters='Costs each household $12 and [amount].')],
            item=item)
        assert client.messages.create.call_count == 1
        assert rewrite.headline == 'Acme is paid $500'
        assert rewrite.why_it_matters is None

    def test_headline_of_a_title_only_item_is_checked(self):
        item = make_item(title='Payment of $500 to Acme Industries', description=None)
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme is paid $600'), _answer(headline='Acme is paid $600')],
            item=item)
        assert client.messages.create.call_count == 2
        assert rewrite.text_fallback == (
            "dollar figure $600 in headline not in the item's text after one retry")

    def test_cached_answer_with_an_unsupported_figure_is_a_miss(self):
        cached = {'response': _answer(headline=UNSUPPORTED_HEADLINE),
                  'model': 'claude-haiku-4-5-20251001'}
        with patch('docket.ai.rewrite.anthropic_client') as mock_client, \
             patch('docket.ai.rewrite.cache_get', return_value=cached), \
             patch('docket.ai.rewrite.cache_put') as mock_put:
            mock_client.messages.create.return_value = _mock_api_response(
                _answer(headline=SUPPORTED_HEADLINE))
            rewrite, _ = rewrite_item(make_item(**FIGURE_ITEM_KW), make_facts(), [])

        assert mock_client.messages.create.call_count == 1
        assert rewrite.headline == SUPPORTED_HEADLINE
        assert mock_put.call_count == 1

    def test_without_retry_an_unsupported_figure_takes_the_fallback_at_once(self):
        from docket.ai.rewrite import settle_rewrite
        with patch('docket.ai.rewrite.anthropic_client') as mock_client:
            rewrite = settle_rewrite(
                _answer(headline=UNSUPPORTED_HEADLINE), make_item(**FIGURE_ITEM_KW),
                make_facts(), [], model='claude-haiku-4-5-20251001', retry=False)
            mock_client.messages.create.assert_not_called()
        assert rewrite.headline is None
        assert rewrite.text_fallback == (
            "dollar figure $1.3M in headline not in the item's text; "
            "the retry could not be made")


class TestPlaceholderBracketsAreRefused:
    def test_bracket_in_headline_is_sent_back_then_takes_the_fallback(self):
        rewrite, client, mock_put = _run_rewrite(
            [_answer(headline='Acme wins [amount] contract'),
             _answer(headline='Acme wins contract for [purpose]')],
            item=make_item(**FIGURE_ITEM_KW))

        assert client.messages.create.call_count == 2
        assert (
            "  - headline carries the placeholder [amount]. Write the value "
            "from the item's text or write the line without it."
        ) in _user_msg(client, 1)
        assert rewrite.headline is None and rewrite.why_it_matters is None
        assert rewrite.significance_score == 7
        assert rewrite.text_fallback == 'placeholder [purpose] in headline after one retry'
        mock_put.assert_not_called()

    def test_second_answer_without_a_bracket_is_stored_whole(self):
        rewrite, client, mock_put = _run_rewrite(
            [_answer(headline='Acme wins [amount] contract'),
             _answer(headline='Acme wins park contract')],
            item=make_item(**FIGURE_ITEM_KW))
        assert client.messages.create.call_count == 2
        assert rewrite.headline == 'Acme wins park contract'
        assert rewrite.text_fallback is None
        assert mock_put.call_count == 1

    def test_bracket_in_why_it_matters_is_caught(self):
        bad_why = 'Lets [agency] go on with the work at [address].'
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme agreement amended', why_it_matters=bad_why),
             _answer(headline='Acme agreement amended', why_it_matters=bad_why)],
            item=make_item(**FIGURE_ITEM_KW))
        retry_msg = _user_msg(client, 1)
        assert '  - why_it_matters carries the placeholder [agency].' in retry_msg
        assert '  - why_it_matters carries the placeholder [address].' in retry_msg
        assert rewrite.text_fallback == (
            'placeholder [agency] in why_it_matters after one retry; '
            'placeholder [address] in why_it_matters after one retry')

    def test_a_figure_and_a_bracket_are_both_stated(self):
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='[Vendor] agreement grows by $1.3M'),
             _answer(headline='[Vendor] agreement grows by $1.3M')],
            item=make_item(**FIGURE_ITEM_KW))
        retry_msg = _user_msg(client, 1)
        assert '  - headline carries $1.3M, which' in retry_msg
        assert '  - headline carries the placeholder [Vendor].' in retry_msg
        assert rewrite.text_fallback == (
            "dollar figure $1.3M in headline not in the item's text after one retry; "
            "placeholder [Vendor] in headline after one retry")


class TestWhiteSpaceAroundALineDoesNotCount:
    """White space around a line is not part of it (the review of
    2026-12-19): a headline that fits must not spend the retry, or end as
    the fallback, for two trailing spaces."""

    def test_a_headline_that_fits_with_trailing_space_is_stored_stripped(self):
        fits = 'Acme Paving wins street contract for work on several city streets, council says'
        assert len(fits) == 79
        padded = dict(VALID_SUBSTANTIVE_RESPONSE, headline=fits + '  \n')
        rewrite, client, _put = _run_rewrite([padded])

        assert client.messages.create.call_count == 1
        assert rewrite.headline == fits
        assert rewrite.text_fallback is None

    def test_an_overlong_line_is_measured_without_its_white_space(self):
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE + '   ')
        second = dict(VALID_SUBSTANTIVE_RESPONSE,
                      headline='City awards citywide drainage contract')
        _rewrite, client, _put = _run_rewrite([overlong, second])

        assert 'headline is 96 characters, 16 over the limit of 80.' in _user_msg(client, 1)


# The count check (plan `item-counts-come-from-the-text`, M1): a count of
# ten or more properties that the item's text does not state.
COUNT_ITEM_KW = dict(
    title='Nuisance abatement resolution',
    description=(
        'A Resolution authorizing the abatement of the nuisances existing on '
        'the following properties: EEN2026-05471 29-30-1-02-11.000 R; 3028 33RD '
        'ST SW; LOT 28 BLK 56 EEN2026-05472 13-26-3-00-129.000 RR; 1736 27TH ST'
    ),
    dollars_amount=None,
)
COUNT_HEADLINE = '97 properties face nuisance abatement'
NO_COUNT_HEADLINE = 'City to abate nuisances on a list of properties'
COUNT_WHY = 'Owners are told to clear the listed lots.'
COUNT_SENTENCE = (
    '  - headline says "97 properties", a count the item\'s title and '
    'description do not state. Do not count a list yourself: write a count '
    'only when the text states that number, or write the line without a count.'
)


def _count_answer(**kw):
    return dict(VALID_SUBSTANTIVE_RESPONSE,
                **{'headline': NO_COUNT_HEADLINE, 'why_it_matters': COUNT_WHY, **kw})


class TestCountsComeFromTheText:
    def test_unsupported_headline_count_is_sent_back_once(self):
        rewrite, client, mock_put = _run_rewrite(
            [_count_answer(headline=COUNT_HEADLINE), _count_answer()],
            item=make_item(**COUNT_ITEM_KW))

        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert 'Your previous answer was rejected and nothing from it was stored:' in retry_msg
        assert COUNT_SENTENCE in retry_msg
        assert 'rejected' not in _user_msg(client, 0)
        # The second answer, with no count, is stored whole and is cached.
        assert rewrite.headline == NO_COUNT_HEADLINE
        assert rewrite.why_it_matters == COUNT_WHY
        assert rewrite.text_fallback is None
        assert mock_put.call_count == 1
        assert mock_put.call_args.kwargs['payload']['response']['headline'] == \
            NO_COUNT_HEADLINE

    def test_second_answer_with_the_count_takes_the_fallback(self):
        rewrite, client, mock_put = _run_rewrite(
            [_count_answer(headline='104 properties face nuisance abatement'),
             _count_answer(headline=COUNT_HEADLINE)],
            item=make_item(**COUNT_ITEM_KW))

        assert client.messages.create.call_count == 2
        assert rewrite.is_substantive is True
        assert rewrite.headline is None
        assert rewrite.why_it_matters is None
        assert rewrite.significance_score == 7
        assert rewrite.consent_placement_score == 2
        assert rewrite.text_fallback == (
            "count 97 properties in headline not in the item's text after one retry")
        mock_put.assert_not_called()

    def test_a_count_the_title_states_passes_on_the_first_call(self):
        item = make_item(**dict(
            COUNT_ITEM_KW, title='Weed abatement hearing on 291 properties'))
        rewrite, client, _put = _run_rewrite(
            [_count_answer(headline='Weed abatement hearing set for 291 properties')],
            item=item)
        assert client.messages.create.call_count == 1
        assert rewrite.headline == 'Weed abatement hearing set for 291 properties'
        assert rewrite.text_fallback is None

    def test_a_count_in_why_it_matters_alone_is_caught(self):
        bad_why = 'Owners of 129 blighted parcels are told to clear them.'
        rewrite, client, _put = _run_rewrite(
            [_count_answer(why_it_matters=bad_why), _count_answer(why_it_matters=bad_why)],
            item=make_item(**COUNT_ITEM_KW))

        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert '  - why_it_matters says "129 blighted parcels", a count' in retry_msg
        assert 'headline says' not in retry_msg
        assert rewrite.headline is None and rewrite.why_it_matters is None
        assert rewrite.text_fallback == (
            "count 129 blighted parcels in why_it_matters not in the item's text "
            "after one retry")

    def test_a_count_under_ten_passes(self):
        rewrite, client, _put = _run_rewrite(
            [_count_answer(headline='9 properties face nuisance abatement')],
            item=make_item(**COUNT_ITEM_KW))
        assert client.messages.create.call_count == 1
        assert rewrite.headline == '9 properties face nuisance abatement'
        assert rewrite.text_fallback is None

    def test_without_retry_a_count_takes_the_fallback_at_once(self):
        """The batch path's settle when its live retry could not be made."""
        from docket.ai.rewrite import settle_rewrite
        with patch('docket.ai.rewrite.anthropic_client') as mock_client:
            rewrite = settle_rewrite(
                _count_answer(headline=COUNT_HEADLINE), make_item(**COUNT_ITEM_KW),
                make_facts(), [], model='claude-haiku-4-5-20251001', retry=False)
            mock_client.messages.create.assert_not_called()
        assert rewrite.headline is None
        assert rewrite.text_fallback == (
            "count 97 properties in headline not in the item's text; "
            "the retry could not be made")

    def test_a_count_in_why_it_matters_of_a_title_only_item_is_not_checked(self):
        item = make_item(title='Nuisance abatement resolution', description=None)
        rewrite, client, _put = _run_rewrite(
            [_count_answer(why_it_matters='97 properties are to be cleared.')],
            item=item)
        assert client.messages.create.call_count == 1
        assert rewrite.headline == NO_COUNT_HEADLINE
        assert rewrite.why_it_matters is None


class TestTitleOnlyWhyIsNotMeasured:
    """Code removes a title-only item's why_it_matters whatever it says, so
    its length is no reason to ask the model again (`D234` (a))."""

    TITLE_ONLY_KW = dict(title='Payment of $500 to Acme Industries', description=None)

    def test_an_overlong_why_it_matters_is_accepted_on_the_first_call(self):
        long_why = 'W' * 300
        rewrite, client, mock_put = _run_rewrite(
            [_answer(headline='Acme is paid $500', why_it_matters=long_why)],
            item=make_item(**self.TITLE_ONLY_KW))

        assert client.messages.create.call_count == 1
        assert rewrite.is_substantive is True
        assert rewrite.headline == 'Acme is paid $500'
        assert rewrite.why_it_matters is None
        assert rewrite.text_fallback is None
        assert mock_put.call_count == 1

    def test_an_overlong_headline_is_still_sent_back(self):
        rewrite, client, _put = _run_rewrite(
            [_answer(headline='Acme is paid $500 ' + 'x' * 80, why_it_matters='W' * 300),
             _answer(headline='Acme is paid $500', why_it_matters='W' * 300)],
            item=make_item(**self.TITLE_ONLY_KW))
        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert 'headline is 98 characters, 18 over the limit of 80.' in retry_msg
        assert 'why_it_matters is' not in retry_msg
        assert rewrite.headline == 'Acme is paid $500'

    def test_a_procedural_answer_with_a_why_it_matters_is_still_refused(self):
        """The line is removed only from a substantive answer: a
        non-substantive one that sets it breaks a cross-field rule."""
        from docket.ai.exceptions import AIPermanentRowError
        bad = dict(VALID_PROCEDURAL_RESPONSE, why_it_matters='Something.')
        with pytest.raises(AIPermanentRowError):
            _run_rewrite([bad, bad], item=make_item(title='Roll call', description=None))


# ---------------------------------------------------------------------------
# Plan `item-retries-name-the-fault`, M1: the one retry says how far over its
# cap a line is and gives a target under the cap, and tells a substantive
# answer which score it left null, also when a line of the same answer is
# too long.
# ---------------------------------------------------------------------------

HEADLINE_LENGTH_SENTENCE = (
    'headline is 96 characters, 16 over the limit of 80. Write it again in '
    '65 characters or fewer: use a shorter form of a long name, or leave a '
    'detail out. It will not be cut for you.'
)
NULL_SCORE_ADVICE = (
    'A substantive item always has both scores as numbers from 0 to 10. '
    'When the text is thin, score from what the title states and keep '
    'confidence low; never answer null.'
)


def _assertion_rule() -> str:
    from docket.ai.rewrite import _ASSERTION_RULE
    return _ASSERTION_RULE


class TestTheRetryNamesTheFault:
    def test_an_overlong_headline_is_told_its_overage_and_a_target(self):
        assert len(OVERLONG_HEADLINE) == 96
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE)
        _rewrite, client, _put = _run_rewrite([overlong, VALID_SUBSTANTIVE_RESPONSE])

        assert f'  - {HEADLINE_LENGTH_SENTENCE}\n' in _user_msg(client, 1)

    def test_an_overlong_why_it_matters_is_told_its_overage_and_a_target(self):
        assert len(OVERLONG_WHY) == 339
        item = make_item()
        assert item.description  # not title-only: the line is measured
        overlong = dict(VALID_SUBSTANTIVE_RESPONSE, why_it_matters=OVERLONG_WHY)
        _rewrite, client, _put = _run_rewrite(
            [overlong, VALID_SUBSTANTIVE_RESPONSE], item=item)

        assert (
            '  - why_it_matters is 339 characters, 59 over the limit of 280. '
            'Write it again in 265 characters or fewer: use a shorter form of '
            'a long name, or leave a detail out. It will not be cut for you.\n'
        ) in _user_msg(client, 1)

    def test_a_null_score_is_named(self):
        one_null = dict(VALID_SUBSTANTIVE_RESPONSE,
                        significance_score=None, consent_placement_score=5)
        rewrite, client, _put = _run_rewrite([one_null, VALID_SUBSTANTIVE_RESPONSE])

        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert (f'  - significance_score is null. {NULL_SCORE_ADVICE} '
                f'{_assertion_rule()}\n') in retry_msg
        assert 'contradict each other' not in retry_msg
        assert rewrite.significance_score == 7

    def test_two_null_scores_are_both_named(self):
        _rewrite, client, _put = _run_rewrite(
            [dict(ASSERTION_FAILING_PAYLOAD), VALID_SUBSTANTIVE_RESPONSE])

        retry_msg = _user_msg(client, 1)
        assert ('  - significance_score and consent_placement_score are null. '
                f'{NULL_SCORE_ADVICE} {_assertion_rule()}\n') in retry_msg
        assert 'contradict each other' not in retry_msg

    def test_a_null_score_is_named_when_a_line_is_also_too_long(self):
        both = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE,
                    consent_placement_score=None)
        rewrite, client, _put = _run_rewrite([both, VALID_SUBSTANTIVE_RESPONSE])

        assert client.messages.create.call_count == 2
        retry_msg = _user_msg(client, 1)
        assert f'  - {HEADLINE_LENGTH_SENTENCE}\n' in retry_msg
        assert f'  - consent_placement_score is null. {NULL_SCORE_ADVICE}' in retry_msg
        assert rewrite.headline == VALID_SUBSTANTIVE_RESPONSE['headline']
        assert rewrite.consent_placement_score == 2
        assert rewrite.text_fallback is None

    def test_a_null_score_beside_a_long_line_twice_fails_naming_the_score(self):
        from docket.ai.exceptions import AIPermanentRowError
        both = dict(VALID_SUBSTANTIVE_RESPONSE, headline=OVERLONG_HEADLINE,
                    consent_placement_score=None)
        with pytest.raises(AIPermanentRowError) as raised:
            _run_rewrite([both, both])

        text = str(raised.value)
        assert 'stage2 validation failed after one retry' in text
        assert 'consent_placement_score is null' in text
        assert 'text fallback failed validation' not in text

    def test_an_assertion_with_a_message_is_stated_as_before(self):
        bad = dict(VALID_PROCEDURAL_RESPONSE, headline='Council approves the minutes')
        _rewrite, client, _put = _run_rewrite([bad, VALID_PROCEDURAL_RESPONSE])

        retry_msg = _user_msg(client, 1)
        assert (f'  - procedural items must have null headline. '
                f'{_assertion_rule()}\n') in retry_msg
        assert 'is null.' not in retry_msg

    def test_a_messageless_assertion_that_is_no_null_score_is_stated_as_before(self):
        bad = dict(VALID_PROCEDURAL_RESPONSE, significance_score=3)
        _rewrite, client, _put = _run_rewrite([bad, VALID_PROCEDURAL_RESPONSE])

        retry_msg = _user_msg(client, 1)
        assert (f"  - the answer's fields contradict each other. "
                f'{_assertion_rule()}\n') in retry_msg
        assert 'is null.' not in retry_msg
