"""The part a vote played for its item, printed on the item page and the meeting page
(plan `birmingham-vote-rematch`, M3).

A Birmingham minutes vote read by the passage reader carries `votes.vote_role`
(`adoption`, `unanimous_consent`, `amend`, `substitute`, `defer`, `reconsider`,
`consent_block`, `procedural`, `unknown`). The item page prints the role's label
(`role_label` in `docket.models.vote`) before the result of the prevailing vote and of
each history row, and, when the prevailing vote's role says it was not the adoption
(every role but `adoption` and `consent_block`, and nothing for NULL or `unknown`), the
sentence "This was not the vote that adopted the item." under the banner. The meeting
page prints the label in the vote's block beside the motion's words. A vote with no
role prints nothing extra.

The meetings are seeded under external ids that begin `m3-role-test-` and removed after.
"""

from __future__ import annotations

import re

import psycopg2.extras
import pytest

from docket.db import db

PREFIX = "m3-role-test-"
MINUTES_URL = "https://bhamal.granicus.com/MinutesViewer.php?view_id=2&clip_id=900101"
SENTENCE = "This was not the vote that adopted the item."

DEFER_MOTION = (
    "THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED: Councilmember Williams made a "
    "motion, which motion was seconded by Councilmember Tate, that the ordinance be deferred."
)
DEFER_DECLARED = "the motion to defer the ordinance one (1) week, adopted"
ADOPT_MOTION = (
    "Whereupon Councilmember Woods made a motion that said ordinance be adopted, which motion "
    "was seconded by Councilmember O'Quinn, and upon the roll being called, the vote was as follows:"
)
ADOPT_DECLARED = "said ordinance adopted"
CONSENT_MOTION = "Councilmember Woods made a motion that the consent agenda be adopted."
UC_MOTION = "Councilmember Smitherman made a motion that unanimous consent be granted."


def _cleanup() -> None:
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM meetings WHERE external_id LIKE %s", (PREFIX + "%",))
        conn.commit()


def _meeting(cur, ext, meeting_date) -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                 minutes_url)
           SELECT id, %s, %s, %s, 'council', %s FROM municipalities WHERE slug = 'birmingham'
           RETURNING id""",
        (PREFIX + ext, "M3 ROLE TEST " + ext, meeting_date, MINUTES_URL),
    )
    return cur.fetchone()["id"]


def _item(cur, meeting_id, number, title, *, is_consent=False) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, is_consent,
                                     processing_status)
           VALUES (%s, %s, %s, %s, %s, 'completed') RETURNING id""",
        (meeting_id, PREFIX + "item-" + number, number, title, is_consent),
    )
    return cur.fetchone()["id"]


def _vote(cur, meeting_id, *, role, motion=None, declared=None, yeas=8, nays=0, page=None,
          unit=None, source="minutes_text") -> int:
    cur.execute(
        """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions, confidence,
                              needs_review, vote_role, motion_text, declared_text, source_page,
                              unit_vote_id)
           VALUES (%s, %s, 'passed', %s, %s, 0, 'high', FALSE, %s, %s, %s, %s, %s)
           RETURNING id""",
        (meeting_id, source, yeas, nays, role, motion, declared, page, unit),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id, item_id, association_type="explicit") -> None:
    cur.execute(
        """INSERT INTO vote_agenda_items
            (vote_id, agenda_item_id, association_type, match_method, match_confidence,
             provisional, is_manual, is_active)
           VALUES (%s, %s, %s, 'structured_fact', 0.9, FALSE, FALSE, TRUE)""",
        (vote_id, item_id, association_type),
    )


@pytest.fixture
def seeded():
    """Two Birmingham meetings a week apart.

    The first (`first`, 2024-02-13) holds the item `deferred_then_adopted`, whose motion to
    defer (`deferral`) is linked to it, and the item `deferred_alone`, with only its own
    deferral (`deferral_alone`). The second (`second`, 2024-02-20) holds the adoption of
    the first item (`adoption`, linked to `deferred_then_adopted`, so it prevails as the
    more recent vote), a consent agenda vote (`consent`) linked to the consent item
    `on_consent`, a unanimous-consent vote (`uc`) linked to `by_uc`, a vote of role
    `unknown` (`unknown`) linked to `unknown_item`, and a vote with no role at all
    (`plain`) linked to `plain_item`. `deferral` and `adoption` carry the words the
    minutes of clip 1742 and a later meeting would give them.
    """
    _cleanup()
    ids: dict[str, int] = {}
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            first = ids["first"] = _meeting(cur, "first", "2024-02-13")
            second = ids["second"] = _meeting(cur, "second", "2024-02-20")

            ids["deferred_then_adopted"] = _item(
                cur, first, "17", "An Ordinance approving a Redevelopment Agreement with NorthStar")
            ids["deferred_alone"] = _item(
                cur, first, "18", "An Ordinance approving a Redevelopment Agreement with The Movement")
            ids["on_consent"] = _item(cur, second, "C-1", "A Resolution on the consent agenda",
                                      is_consent=True)
            ids["by_uc"] = _item(cur, second, "52", "An Ordinance taken by unanimous consent")
            ids["unknown_item"] = _item(cur, second, "53", "An Ordinance of an unread motion")
            ids["plain_item"] = _item(cur, second, "54", "A Resolution no reader read")

            ids["deferral"] = _vote(cur, first, role="defer", motion=DEFER_MOTION,
                                    declared=DEFER_DECLARED, yeas=7, nays=1, page=3)
            _link(cur, ids["deferral"], ids["deferred_then_adopted"])
            ids["deferral_alone"] = _vote(cur, first, role="defer", motion=DEFER_MOTION,
                                          declared=DEFER_DECLARED, yeas=7, nays=1, page=4)
            _link(cur, ids["deferral_alone"], ids["deferred_alone"])

            ids["uc"] = _vote(cur, second, role="unanimous_consent", motion=UC_MOTION,
                              declared="the motion to give unanimous consent adopted", page=2)
            ids["adoption"] = _vote(cur, second, role="adoption", motion=ADOPT_MOTION,
                                    declared=ADOPT_DECLARED, page=2, unit=ids["uc"])
            _link(cur, ids["adoption"], ids["deferred_then_adopted"])
            _link(cur, ids["uc"], ids["by_uc"])
            ids["consent"] = _vote(cur, second, role="consent_block", motion=CONSENT_MOTION,
                                   declared="the consent agenda adopted", page=5)
            _link(cur, ids["consent"], ids["on_consent"], "consent_named")
            ids["unknown"] = _vote(cur, second, role="unknown", motion="A motion the reader has no kind for.",
                                   page=6)
            _link(cur, ids["unknown"], ids["unknown_item"])
            ids["plain"] = _vote(cur, second, role=None, page=None)
            _link(cur, ids["plain"], ids["plain_item"])
        conn.commit()
    yield ids
    _cleanup()


def _page(client, path: str) -> str:
    resp = client.get(path)
    assert resp.status_code == 200, path
    return resp.get_data(as_text=True)


def _vote_result(client, item_id: int) -> str:
    html = _page(client, f"/al/birmingham/items/{item_id}/")
    start = html.index('<section class="item-vote-result">')
    return html[start: html.index("</section>", start)]


def _banner_and_history(section: str) -> tuple[str, str]:
    cut = section.find('<details class="vote-history">')
    return (section, "") if cut == -1 else (section[:cut], section[cut:])


def _block(html: str, vote_id: int) -> str:
    """The meeting page's block of one vote: from its id to the next vote's, or the section's end."""
    start = html.index(f'id="vote-{vote_id}"')
    rest = html[start:]
    ends = [i for i in (rest.find('id="vote-', 1), rest.find("</section>")) if i != -1]
    return rest[: min(ends)]


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


# ── The item page ─────────────────────────────────────────────────────────


def test_the_adoption_prevails_over_the_earlier_deferral_and_each_prints_its_role(client, seeded):
    section = _vote_result(client, seeded["deferred_then_adopted"])
    banner, history = _banner_and_history(section)

    # The banner is the adoption: no role line, the declaration, and no sentence.
    assert "vote-block-role" not in banner
    assert ('<span class="vote-block-result vote-block-result--declared">said ordinance adopted</span>'
            in banner)
    assert SENTENCE not in section

    # The history row is the deferral, its role printed before its result.
    assert "View vote history (1)" in history
    assert re.search(
        r'<span class="vote-history-role t-meta">Motion to defer</span>\s*'
        r'<span class="vote-history-result t-mono vote-block-result--declared">\s*'
        r'the motion to defer the ordinance one \(1\) week, adopted\s*</span>', history)
    assert "Feb 13, 2024" in _text(history)


def test_a_prevailing_deferral_prints_its_role_before_the_result_and_the_sentence(client, seeded):
    section = _vote_result(client, seeded["deferred_alone"])
    banner, history = _banner_and_history(section)
    assert history == ""

    assert '<div class="vote-block-role t-meta">Motion to defer</div>' in banner
    assert banner.index('<div class="vote-block-role t-meta">Motion to defer</div>') < banner.index(
        '<span class="vote-block-result vote-block-result--declared">')
    assert "the motion to defer the ordinance one (1) week, adopted" in banner
    assert "7–1" in banner
    assert f'<p class="vote-not-adoption t-meta">{SENTENCE}</p>' in banner
    # The sentence is under the banner, after the result and its source link.
    assert banner.index(SENTENCE) > banner.index("Read minutes, page 4")
    # The role's words stay out of the result and its colour: the motion to defer carried,
    # its declaration says neither failed nor tabled, so the block is a pass, as vote_tone
    # reads the result and the declaration alone.
    assert '<div class="vote-block is-pass">' in banner


def test_a_consent_agenda_vote_prints_its_role_and_no_sentence(client, seeded):
    section = _vote_result(client, seeded["on_consent"])
    assert '<div class="vote-block-role t-meta">Consent agenda vote</div>' in section
    assert SENTENCE not in section


def test_a_unanimous_consent_vote_that_prevails_was_not_the_adoption(client, seeded):
    section = _vote_result(client, seeded["by_uc"])
    assert '<div class="vote-block-role t-meta">Motion for unanimous consent</div>' in section
    assert f'<p class="vote-not-adoption t-meta">{SENTENCE}</p>' in section


def test_a_vote_of_role_unknown_prints_nothing_extra(client, seeded):
    section = _vote_result(client, seeded["unknown_item"])
    assert "vote-block-role" not in section
    assert "vote-history-role" not in section
    assert SENTENCE not in section
    assert "unknown" not in _text(section).lower()


def test_a_vote_with_no_role_prints_nothing_extra(client, seeded):
    section = _vote_result(client, seeded["plain_item"])
    assert "vote-block-role" not in section
    assert "vote-history-role" not in section
    assert SENTENCE not in section
    assert '<span class="vote-block-result">passed</span>' in section


# ── The meeting page ──────────────────────────────────────────────────────


def test_the_meeting_page_prints_the_role_line_beside_the_motion(client, seeded):
    html = _page(client, f"/al/birmingham/meetings/{seeded['first']}/")
    block = _block(html, seeded["deferral"])
    assert re.search(
        r'<div class="vote-block-role t-meta" style="padding: 0 10px;">Motion to defer</div>\s*'
        r'<div class="vote-block-motion t-meta" style="padding: 0 10px;">' + re.escape(DEFER_MOTION),
        block)
    # The role is printed once, and the head still prints the declaration alone.
    assert block.count("Motion to defer") == 1
    assert ('<span class="vote-block-result vote-block-result--declared">'
            + DEFER_DECLARED + "</span>") in block


def test_the_meeting_page_prints_each_roles_label_and_none_for_an_adoption_or_no_role(client, seeded):
    html = _page(client, f"/al/birmingham/meetings/{seeded['second']}/")
    labels = {
        "adoption": None,
        "uc": "Motion for unanimous consent",
        "consent": "Consent agenda vote",
        "unknown": None,
        "plain": None,
    }
    for key, label in labels.items():
        block = _block(html, seeded[key])
        if label is None:
            assert "vote-block-role" not in block, key
        else:
            assert f'<div class="vote-block-role t-meta" style="padding: 0 10px;">{label}</div>' in block, key
    assert SENTENCE not in html


def test_the_role_label_and_the_adoption_rule_are_template_globals():
    from docket.models.vote import not_the_adoption, role_label
    from docket.web import create_app

    app = create_app()
    assert app.jinja_env.globals["role_label"] is role_label
    assert app.jinja_env.globals["not_the_adoption"] is not_the_adoption
