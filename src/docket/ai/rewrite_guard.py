"""Checks made in code on an item and on what Stage 2 wrote about it.

A pure module: the standard library only, no database, no network. It
holds the rule for an item whose only text is its title; the checks of a
written line against the item's text join it later (plan
`item-summaries-say-only-the-text`).
"""

from __future__ import annotations

# A title shorter than this, with no description and no raw text, is a
# label and not a caption: nothing about consequences can be written
# from it. A longer title with no description is the city's whole
# caption and is treated as the item's text.
TITLE_ONLY_MAX_CHARS = 100


def has_no_description(item) -> bool:
    """True when the item's description and raw text are both empty
    after stripping white space, whatever the title's length."""
    description = (getattr(item, "description", None) or "").strip()
    raw_text = (getattr(item, "raw_text", None) or "").strip()
    return not description and not raw_text


def is_title_only(item) -> bool:
    """True when the item has no description and its title, stripped, is
    under ``TITLE_ONLY_MAX_CHARS`` characters."""
    title = (getattr(item, "title", None) or "").strip()
    return has_no_description(item) and len(title) < TITLE_ONLY_MAX_CHARS
