"""Tests for Stage 2 ItemRewrite schema with procedural_consistency validator."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from docket.ai.rewrite_schema import ItemRewrite


def base_substantive():
    return dict(
        is_substantive=True,
        headline="Council awards $4.2M HVAC contract to Acme",
        why_it_matters="Higher utility reliability for residents in Wards 4-7 starting July 2026.",
        significance_rationale="Major capital expenditure with long-term operational impact.",
        significance_score=7,
        consent_placement_rationale="High-dollar contract should not be on consent.",
        consent_placement_score=2,
        suggested_badge_slugs=[],
        confidence='high',
    )


class TestItemRewriteSubstantive:
    def test_valid_substantive(self):
        m = ItemRewrite(**base_substantive())
        assert m.is_substantive is True

    def test_headline_too_long_rejected(self):
        # Prompt v4 raised the cap from 60 to 80.
        d = base_substantive()
        d['headline'] = "x" * 81
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_why_it_matters_too_long_rejected(self):
        # Prompt v4 raised the cap from 200 to 280.
        d = base_substantive()
        d['why_it_matters'] = "x" * 281
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_headline_density_short_rejected(self):
        """Headline must be >= 10 chars (decision #87)."""
        d = base_substantive()
        d['headline'] = "Approved"  # 8 chars
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_headline_whitespace_rejected(self):
        d = base_substantive()
        d['headline'] = "          "  # whitespace only
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_why_it_matters_whitespace_rejected(self):
        d = base_substantive()
        d['why_it_matters'] = "   "
        with pytest.raises(ValidationError):
            ItemRewrite(**d)


    def test_why_it_matters_none_accepted(self):
        """A substantive item may have no why_it_matters: a rule that it
        must have one is a standing instruction to invent one (plan
        `item-summaries-say-only-the-text`, M1)."""
        d = base_substantive()
        d['why_it_matters'] = None
        m = ItemRewrite(**d)
        assert m.is_substantive is True
        assert m.why_it_matters is None

    def test_why_it_matters_empty_string_rejected(self):
        d = base_substantive()
        d['why_it_matters'] = ""
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_why_it_matters_none_still_needs_headline_and_scores(self):
        for field in ('headline', 'significance_score', 'consent_placement_score'):
            d = base_substantive()
            d['why_it_matters'] = None
            d[field] = None
            with pytest.raises(ValidationError):
                ItemRewrite(**d)


class TestItemRewriteProcedural:
    def test_valid_procedural(self):
        m = ItemRewrite(
            is_substantive=False,
            headline=None,
            why_it_matters=None,
            significance_rationale="",
            significance_score=None,
            consent_placement_rationale="",
            consent_placement_score=None,
            suggested_badge_slugs=[],
            confidence='high',
        )
        assert m.is_substantive is False

    def test_procedural_with_populated_headline_rejected(self):
        with pytest.raises(ValidationError):
            ItemRewrite(
                is_substantive=False,
                headline="Should be null",
                why_it_matters=None,
                significance_rationale="",
                significance_score=None,
                consent_placement_rationale="",
                consent_placement_score=None,
                suggested_badge_slugs=[],
                confidence='medium',
            )


class TestItemRewriteScoreTypes:
    """Scores are float so the schema accepts decimal LLM output (e.g. 7.5)
    without rejecting an already-billed Anthropic response."""

    def test_decimal_significance_score_accepted(self):
        d = base_substantive()
        d['significance_score'] = 7.5
        m = ItemRewrite(**d)
        assert m.significance_score == 7.5

    def test_decimal_consent_score_accepted(self):
        d = base_substantive()
        d['consent_placement_score'] = 2.5
        m = ItemRewrite(**d)
        assert m.consent_placement_score == 2.5

    def test_integer_score_still_accepted(self):
        """Integer values must continue to parse — most LLM output is integer-shaped."""
        d = base_substantive()
        d['significance_score'] = 7
        m = ItemRewrite(**d)
        assert m.significance_score == 7.0


def base_fallback():
    d = base_substantive()
    d.update(headline=None, why_it_matters=None,
             text_fallback="headline over 80 characters after one retry")
    return d


class TestItemRewriteTextFallback:
    """`text_fallback` is set by code, never by the model: the reason a
    substantive item is stored with no headline and no why_it_matters
    (plan `item-summaries-say-only-the-text`, M2)."""

    def test_defaults_to_none(self):
        assert ItemRewrite(**base_substantive()).text_fallback is None

    def test_valid_fallback(self):
        m = ItemRewrite(**base_fallback())
        assert m.is_substantive is True
        assert m.headline is None and m.why_it_matters is None
        assert m.significance_score == 7 and m.consent_placement_score == 2
        assert m.text_fallback == "headline over 80 characters after one retry"

    def test_fallback_with_headline_rejected(self):
        d = base_fallback()
        d['headline'] = "Council awards HVAC contract"
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_fallback_with_why_it_matters_rejected(self):
        d = base_fallback()
        d['why_it_matters'] = "Residents get a working HVAC system."
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    @pytest.mark.parametrize("field", ['significance_score', 'consent_placement_score'])
    def test_fallback_needs_both_scores(self, field):
        d = base_fallback()
        d[field] = None
        with pytest.raises(ValidationError):
            ItemRewrite(**d)

    def test_fallback_on_procedural_item_rejected(self):
        with pytest.raises(ValidationError):
            ItemRewrite(
                is_substantive=False, headline=None, why_it_matters=None,
                significance_rationale="", significance_score=None,
                consent_placement_rationale="", consent_placement_score=None,
                suggested_badge_slugs=[], confidence='high',
                text_fallback="headline over 80 characters after one retry",
            )

    def test_no_fallback_still_needs_a_headline(self):
        d = base_substantive()
        d['headline'] = None
        d['why_it_matters'] = None
        with pytest.raises(ValidationError):
            ItemRewrite(**d)


def test_rationales_have_no_length_cap():
    """Headline and why_it_matters are the only strings with a cap: nothing
    reads a rationale after validation, and nothing cuts model text."""
    d = base_substantive()
    d['significance_rationale'] = "r" * 2000
    d['consent_placement_rationale'] = "c" * 2000
    m = ItemRewrite(**d)
    assert len(m.significance_rationale) == 2000
    assert len(m.consent_placement_rationale) == 2000
