"""The Stage 2 prompts say only what an item's text says, and the
title-only rule (plan `item-summaries-say-only-the-text`, M1).

Pure tests: no database, no model call.
"""

from __future__ import annotations

import re

import pytest

from docket.ai.rewrite import SYSTEM_PROMPT, SYSTEM_PROMPT_UPCOMING

PROMPTS = [
    pytest.param(SYSTEM_PROMPT, id="completed"),
    pytest.param(SYSTEM_PROMPT_UPCOMING, id="upcoming"),
]

# The invented specifics the old examples carried, which turned up in
# stored summaries of items whose text held none of them.
INVENTED = [
    "Sole-source:", "abandoned house", "use-of-force claim",
    "~3,400 households", "summer 2027",
    "Acme", "Flock", "Hidden Lake", "123 Main", "Highway 280", "3,400",
]

RULE_PHRASES = [
    "leave it out", "first reading", "public hearing", "apply for",
    "ceiling", "cumulative", "requested", "only text", "placeholders",
    "never round", "cents", "not a source",
]


@pytest.mark.parametrize("prompt", PROMPTS)
@pytest.mark.parametrize("invented", INVENTED)
def test_prompt_holds_no_invented_specific(prompt, invented):
    assert invented not in prompt


@pytest.mark.parametrize("prompt", PROMPTS)
def test_prompt_holds_no_dollar_figure(prompt):
    """Every example is a placeholder: no dollar sign before a digit."""
    assert re.search(r"\$\s?\d", prompt) is None


@pytest.mark.parametrize("prompt", PROMPTS)
@pytest.mark.parametrize("phrase", RULE_PHRASES)
def test_prompt_states_the_rule(prompt, phrase):
    # The rule block is wrapped at about 75 columns, so a phrase may sit
    # across a line break; the text is read with white space collapsed.
    assert phrase in " ".join(prompt.lower().split())


@pytest.mark.parametrize("prompt", PROMPTS)
def test_prompt_keeps_both_length_caps_and_the_null_rule(prompt):
    text = " ".join(prompt.lower().split())
    assert "set why_it_matters to null" in text
    assert "rejected, not shortened for you" in text
    assert "never output a bracket" in text


def _item(**kw):
    base = {"title": "T" * 99, "description": None}
    base.update(kw)
    return type("Item", (), base)()


class TestIsTitleOnly:
    def test_short_title_without_description(self):
        from docket.ai.rewrite_guard import is_title_only
        assert is_title_only(_item(title="T" * 99)) is True

    def test_title_at_the_limit_is_the_items_text(self):
        from docket.ai.rewrite_guard import TITLE_ONLY_MAX_CHARS, is_title_only
        assert TITLE_ONLY_MAX_CHARS == 100
        assert is_title_only(_item(title="T" * 100)) is False

    def test_title_is_measured_stripped(self):
        from docket.ai.rewrite_guard import is_title_only
        assert is_title_only(_item(title="  " + "T" * 99 + "  ")) is True

    def test_description_of_spaces_only_is_no_description(self):
        from docket.ai.rewrite_guard import has_no_description, is_title_only
        item = _item(description="   \n ")
        assert has_no_description(item) is True
        assert is_title_only(item) is True

    def test_a_description_is_text(self):
        from docket.ai.rewrite_guard import has_no_description, is_title_only
        item = _item(description="Submitted by the Mayor.")
        assert has_no_description(item) is False
        assert is_title_only(item) is False

    def test_raw_text_is_text(self):
        from docket.ai.rewrite_guard import has_no_description, is_title_only
        item = _item(raw_text="The body of the minutes entry.")
        assert has_no_description(item) is False
        assert is_title_only(item) is False

    def test_raw_text_of_spaces_only_is_no_text(self):
        from docket.ai.rewrite_guard import is_title_only
        assert is_title_only(_item(raw_text="  ")) is True

    def test_long_title_has_no_description_but_is_not_title_only(self):
        from docket.ai.rewrite_guard import has_no_description, is_title_only
        item = _item(title="T" * 300)
        assert has_no_description(item) is True
        assert is_title_only(item) is False

    def test_missing_title_is_title_only(self):
        from docket.ai.rewrite_guard import is_title_only
        assert is_title_only(_item(title=None)) is True
