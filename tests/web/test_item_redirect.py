"""A retired agenda item's address answers 301 to the row that survived it.

When rows that are one agenda item are merged (`docket.services.item_merge`),
the retired row is deleted and `agenda_item_redirects` says which row
survived. `/al/<slug>/items/<retired id>/` then answers 301, a permanent
redirect, to the survivor's page in the same city, so a saved link still
works; any other id that names no row answers 404 as before.

Pattern: `client` from tests/web/conftest.py; rows stored under two cities of
this file's own and deleted after. The redirect rows are written by the test,
not by the merge, so this file pins the route alone. Runs in the web tier
against the throwaway database. Plan `birmingham-items-match-city-documents`, M6.
"""

from __future__ import annotations

from datetime import date

import pytest

from docket.db import db_cursor

SLUG = "test_item_redirect"
OTHER_SLUG = "test_item_redirect_other"
SLUGS = (SLUG, OTHER_SLUG)
GONE = 2_000_000_000  # ids no row has


def _delete_seeded() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = ANY(%s))",
            (list(SLUGS),),
        )
        cur.execute("DELETE FROM municipalities WHERE slug = ANY(%s)", (list(SLUGS),))


def _item(cur, slug: str, clip: str, *, hidden: bool = False) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, TRUE)
           ON CONFLICT (slug) DO UPDATE SET active = TRUE RETURNING id""",
        (slug, slug),
    )
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url, is_hidden)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
        (cur.fetchone()["id"], clip, date(2025, 12, 2), hidden),
    )
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, processing_status)
           VALUES (%s, 'chapter-1', '5', 'CONSENT ITEM 5.\nA Resolution authorizing the Mayor to execute an agreement.',
                   'completed') RETURNING id""",
        (cur.fetchone()["id"],),
    )
    return cur.fetchone()["id"]


def _retire(cur, retired: int, survivor: int) -> None:
    cur.execute(
        "INSERT INTO agenda_item_redirects (retired_id, survivor_id, retired_row, kept_back) VALUES (%s, %s, '{}', '{}')",
        (retired, survivor),
    )


@pytest.fixture
def seeded():
    """A survivor in each of two cities and one in a hidden meeting, each with a retired id that leads to it."""
    _delete_seeded()
    s = {"retired": GONE + 1, "retired_elsewhere": GONE + 2, "retired_hidden": GONE + 3}
    with db_cursor() as cur:
        s["survivor"] = _item(cur, SLUG, "1931")
        s["elsewhere"] = _item(cur, OTHER_SLUG, "1931")
        s["hidden"] = _item(cur, SLUG, "1932", hidden=True)
        _retire(cur, s["retired"], s["survivor"])
        _retire(cur, s["retired_elsewhere"], s["elsewhere"])
        _retire(cur, s["retired_hidden"], s["hidden"])
    yield s
    _delete_seeded()


def test_a_retired_id_answers_301_to_the_survivors_address(client, seeded):
    response = client.get(f"/al/{SLUG}/items/{seeded['retired']}/")
    assert response.status_code == 301
    assert response.headers["Location"].endswith(f"/al/{SLUG}/items/{seeded['survivor']}/")


def test_the_survivors_own_address_is_its_page(client, seeded):
    response = client.get(f"/al/{SLUG}/items/{seeded['survivor']}/")
    assert response.status_code == 200
    assert "Location" not in response.headers


def test_an_id_that_was_never_stored_answers_404(client, seeded):
    assert client.get(f"/al/{SLUG}/items/{GONE + 9}/").status_code == 404


def test_a_retired_id_whose_survivor_is_in_another_city_answers_404(client, seeded):
    assert client.get(f"/al/{SLUG}/items/{seeded['retired_elsewhere']}/").status_code == 404
    # Under its own city the same id redirects.
    response = client.get(f"/al/{OTHER_SLUG}/items/{seeded['retired_elsewhere']}/")
    assert response.status_code == 301
    assert response.headers["Location"].endswith(f"/al/{OTHER_SLUG}/items/{seeded['elsewhere']}/")


def test_a_retired_id_whose_survivor_is_in_a_hidden_meeting_answers_404(client, seeded):
    assert client.get(f"/al/{SLUG}/items/{seeded['retired_hidden']}/").status_code == 404


def test_a_retired_id_under_a_city_that_does_not_exist_answers_404(client, seeded):
    assert client.get(f"/al/no_such_city/items/{seeded['retired']}/").status_code == 404
