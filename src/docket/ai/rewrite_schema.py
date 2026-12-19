"""Stage 2 ItemRewrite Pydantic schema with procedural_consistency validator.

Spec: section 3.3, decisions #5, #50, #87.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ItemRewrite(BaseModel):
    is_substantive: bool
    # Prompt v4 raised caps from 60→80 / 200→280 (2026-05-11). Dense
    # items (vendor + amount + purpose) frequently needed every char;
    # the tighter cap was being exceeded on ~16% of items in the FINAL-3
    # verification cron. Cards have layout breathing room for these
    # lengths (max two-line headline / three-line why_it_matters).
    # A line over its cap is sent back to the model once and is never cut
    # (`docket.ai.rewrite.settle_rewrite`). These two are the only strings
    # with a cap: nothing reads a rationale after validation.
    headline: str | None = Field(None, max_length=80)
    why_it_matters: str | None = Field(None, max_length=280)
    significance_rationale: str = ""
    significance_score: float | None = Field(None, ge=0.0, le=10.0)
    consent_placement_rationale: str = ""
    consent_placement_score: float | None = Field(None, ge=0.0, le=10.0)
    suggested_badge_slugs: list[str] = Field(default_factory=list)
    confidence: Literal['high', 'medium', 'low']
    # Set by code and never by the model (`settle_rewrite` removes the key
    # from a model's answer): the reason this substantive item is stored
    # with no headline and no why_it_matters, after its lines failed a
    # check twice. A reader then sees the city's own title.
    text_fallback: str | None = None

    @model_validator(mode='after')
    def procedural_consistency(self):
        if not self.is_substantive:
            assert self.headline is None, "procedural items must have null headline"
            assert self.why_it_matters is None, "procedural items must have null why_it_matters"
            assert self.significance_score is None
            assert self.consent_placement_score is None
            assert self.suggested_badge_slugs == []
            assert self.text_fallback is None, "procedural items have no text_fallback"
        elif self.text_fallback is not None:
            assert self.headline is None, "a text_fallback item has a null headline"
            assert self.why_it_matters is None, \
                "a text_fallback item has a null why_it_matters"
            assert self.significance_score is not None
            assert self.consent_placement_score is not None
        else:
            # Density validation (decision #87): headline must be >= 10 chars
            assert self.headline and len(self.headline.strip()) >= 10, \
                "substantive items must have a headline >= 10 chars"
            # A substantive item may have no why_it_matters: an item whose
            # only text is a short title, or one whose text gives no
            # consequence. A rule that every substantive item has one is a
            # standing instruction to invent one. When present it is not
            # blank.
            assert self.why_it_matters is None or len(self.why_it_matters.strip()) > 0, \
                "a substantive item's why_it_matters is null or non-empty"
            assert self.significance_score is not None
            assert self.consent_placement_score is not None
        return self
