"""Tests for partials/_card_shell.html — the shared compact-scan chrome.

Confirms the structural contract: every variant's chrome includes a
position-relative <article>, a single .card-link <a> inside the
headline <h3>, and the ::after-target pattern requires no nested
interactive elements that would steal focus.

Uses BeautifulSoup for structural assertions; pure-render test, no DB.
"""
from __future__ import annotations

import datetime

import pytest
from bs4 import BeautifulSoup
from flask import Flask, render_template

from docket.web.filters import register as register_filters


@pytest.fixture(scope="module")
def app():
    flask_app = Flask("test_card_shell", template_folder="src/docket/web/templates")
    register_filters(flask_app)
    # Stub the meeting_detail + item_detail routes so url_for resolves
    # inside the shell. After the Phase 4 flip, card-link href points
    # at item_detail; meeting_detail kept registered for legacy callers.
    flask_app.add_url_rule(
        "/c/<slug>/meetings/<int:meeting_id>",
        endpoint="public.meeting_detail",
        view_func=lambda slug, meeting_id: "",
    )
    flask_app.add_url_rule(
        "/c/<slug>/items/<int:item_id>",
        endpoint="public.item_detail",
        view_func=lambda slug, item_id: "",
    )
    # `_card_shell.html` calls `is_upcoming(item)` (PR #68); production
    # wires this in `create_app()`. These shell-structure tests cover
    # completed items only, so a constant False matches every input.
    flask_app.jinja_env.globals["is_upcoming"] = lambda _: False
    return flask_app


def _render_shell(app, item, municipality=None, **kwargs):
    """Render _card_shell.html stand-alone with a minimal stub item."""
    municipality = municipality or {"slug": "birmingham", "id": 1}
    with app.test_request_context():
        return render_template(
            "partials/_card_shell.html",
            item=item,
            municipality=municipality,
            show_meeting_context=True,
            **kwargs,
        )


def _stub_item(**overrides):
    """Minimal item dict the shell needs to render — keep this small."""
    base = {
        "id": 100,
        "meeting_id": 10,
        "item_number": "28",
        "title": "Test agenda item",
        "headline": "City settles workers' comp claim",
        "why_it_matters": "Outcome confidential per legal agreement.",
        "meeting_date": datetime.date(2026, 4, 28),
        "badges": [
            {
                "kind": "process",
                "slug": "legal_settlement",
                "confidence": 1.0,
                "name": "Legal & Settlements",
                "icon": "⚖",
                "description": "Council resolutions authorizing the city to settle...",
                "accent_color": "#5a7a99",
            }
        ],
        "extracted_facts": None,
        "dollars_amount": None,
        "processing_status": "completed",
        "data_quality": "ok",
        "ai_rewrite_version": 3,
    }
    base.update(overrides)
    return base


class TestCardShellStructure:
    def test_article_has_smart_brevity_card_class(self, app):
        html = _render_shell(app, _stub_item())
        soup = BeautifulSoup(html, "html.parser")
        article = soup.find("article", class_="smart-brevity-card")
        assert article is not None, "Must render an <article class='smart-brevity-card'>"

    def test_headline_is_inside_an_anchor_with_card_link_class(self, app):
        html = _render_shell(app, _stub_item())
        soup = BeautifulSoup(html, "html.parser")
        headline_h3 = soup.find("h3", class_="card-headline")
        assert headline_h3, "Must render <h3 class='card-headline'>"
        link = headline_h3.find("a", class_="card-link")
        assert link, "Headline must contain <a class='card-link'>"
        assert link.get("href"), "card-link must have an href"
        # Phase 4 of the item-as-anchor nav refactor: the item is the
        # destination URL itself, so `#item-N` anchors are no longer
        # appended to a meeting_detail URL. The href is /items/<id>.
        assert "/items/100" in link["href"], (
            f"Expected /items/100 in href; got {link['href']!r}"
        )

    def test_only_one_anchor_in_the_card(self, app):
        """The pseudo-element click-surface trick depends on a single
        focusable interactive element inside the article. Nested links
        steal focus and break AT navigation.
        """
        html = _render_shell(app, _stub_item())
        soup = BeautifulSoup(html, "html.parser")
        article = soup.find("article", class_="smart-brevity-card")
        anchors = article.find_all("a")
        assert len(anchors) == 1, (
            f"Expected exactly 1 <a> in the card chrome; got {len(anchors)}: "
            f"{[a.get('href') for a in anchors]}"
        )

    def test_left_edge_accent_color_is_set_as_inline_style(self, app):
        """accent_color is set as a CSS custom property on the article."""
        html = _render_shell(app, _stub_item())
        soup = BeautifulSoup(html, "html.parser")
        article = soup.find("article", class_="smart-brevity-card")
        style = article.get("style") or ""
        assert "--accent-color" in style, (
            "Article must set --accent-color CSS custom property"
        )
        assert "#5a7a99" in style, (
            "accent_color from the primary badge must propagate into the style"
        )

    def test_no_badges_falls_back_to_gray_accent(self, app):
        item = _stub_item(badges=[])
        html = _render_shell(app, item)
        soup = BeautifulSoup(html, "html.parser")
        article = soup.find("article", class_="smart-brevity-card")
        style = article.get("style") or ""
        # Gray fallback for un-badged cards (pending variant lands here).
        assert "#c8cbc0" in style.lower()


class TestCardShellWithoutModelLines:
    """Rows the item pipeline may now store (plan
    `item-summaries-say-only-the-text`, M1): a headline with no
    why_it_matters, and neither."""

    def test_headline_without_why_renders_no_why_paragraph(self, app):
        item = _stub_item(why_it_matters=None)
        soup = BeautifulSoup(_render_shell(app, item), "html.parser")
        assert soup.find("p", class_="why") is None
        link = soup.find("a", class_="card-link")
        assert link.get_text(strip=True) == "City settles workers' comp claim"

    def test_with_why_renders_the_paragraph(self, app):
        soup = BeautifulSoup(_render_shell(app, _stub_item()), "html.parser")
        why = soup.find("p", class_="why")
        assert why is not None
        assert why.get_text(strip=True) == "Outcome confidential per legal agreement."

    def test_no_headline_renders_whole_long_title_in_the_link(self, app):
        title = ("A Resolution " + "authorizing the Mayor to execute an agreement " * 5).strip()
        title = (title + " x" * 100)[:200]
        assert len(title) == 200
        item = _stub_item(headline=None, why_it_matters=None, title=title)
        soup = BeautifulSoup(_render_shell(app, item), "html.parser")
        link = soup.find("a", class_="card-link")
        assert link.get_text(strip=True) == title
        assert soup.find("p", class_="why") is None
