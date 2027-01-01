"""docket.services.ingest._ingest_votes stores each new Birmingham minutes vote with its own passage,
caption, motion, declaration and role, and the id of the vote that opened its document (plan
`birmingham-vote-passages`, M2).

A city of this file's own, one meeting whose external id is the clip, and the votes of the
pilot's fixture `tests/fixtures/minutes/pilot/minutes-478.txt` (2010-08-24: seven votes, two
unanimous-consent pairs and the consent agenda's block) through `_ingest_votes`, with an adapter
whose `fetch_votes` returns what `raw_votes_from_parse` gives the parse, as the Granicus adapter's
does. Every row is deleted after. Runs in the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from docket.adapters.granicus import raw_votes_from_parse
from docket.analysis.minutes_parser import MinutesParseResult, parse_minutes
from docket.analysis.vote_passage import passage_columns
from docket.db import db_cursor
from docket.models.protocol import RawMeeting

SLUG = "test_ingest_vote_passages"
CLIP = "478"
ON = date(2010, 8, 24)
FIXTURE = Path(__file__).parent.parent / "fixtures" / "minutes" / "pilot" / "minutes-478.txt"
SHA256 = "6040746f85abd3b6b1692eedbed7f1ea99d3e59241a927fe2e27abf62062350e"

# The eight columns the INSERT writes from the reader, and the ninth the UPDATE after it sets.
SCALAR = ("passage", "passage_start", "passage_end", "caption", "motion_text", "declared_text",
          "vote_role", "passage_reader")
NINE = (*SCALAR, "unit_vote_id")


def _text() -> str:
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA256
    return raw.decode("utf-8")


class _Adapter:
    """`fetch_votes` as the Granicus adapter's, on a parse given instead of fetched."""

    def __init__(self, result: MinutesParseResult):
        self.result = result

    def fetch_votes(self, meeting: RawMeeting):
        return raw_votes_from_parse(self.result, meeting.external_id)


def _raw_meeting() -> RawMeeting:
    return RawMeeting(
        external_id=CLIP, municipality_slug=SLUG, title="Regular City Council Meeting", meeting_date=ON,
        meeting_type="council", agenda_url=None, minutes_url=f"http://city.invalid/minutes/{CLIP}",
        video_url=None, source_url="http://x",
    )


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute("DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)",
                    (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def seeded() -> dict:
    """A city of this file's own, inactive, with one meeting and no vote."""
    _delete_city()
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'AL', 'GranicusAdapter',
                       '{"base_url": "http://city.invalid", "view_id": 1}'::jsonb, FALSE) RETURNING id""",
            (SLUG, SLUG),
        )
        city_id = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                     source_url, minutes_url)
               VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
            (city_id, CLIP, ON, f"http://city.invalid/minutes/{CLIP}"),
        )
        meeting_id = cur.fetchone()["id"]
    yield {"city_id": city_id, "meeting_id": meeting_id}
    _delete_city()


def _rows(meeting_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute(
            """SELECT id, external_id, result, yeas, nays, raw_text, match_context, resolution_number,
                      passage, passage_start, passage_end, caption, motion_text, declared_text, vote_role,
                      unit_vote_id, passage_reader,
                      (SELECT count(*) FROM member_votes mv WHERE mv.vote_id = v.id) AS members
                 FROM votes v WHERE meeting_id = %s ORDER BY id""",
            (meeting_id,),
        )
        return cur.fetchall()


def _votes_scanned(meeting_id: int) -> bool | None:
    with db_cursor() as cur:
        cur.execute("SELECT votes_scanned FROM processing_status WHERE meeting_id = %s", (meeting_id,))
        row = cur.fetchone()
        return None if row is None else row["votes_scanned"]


def _statements(monkeypatch, *, fail_on: str | None = None) -> list[str]:
    """Every statement `_ingest_votes` runs on the connections it opens itself, in order, white space
    collapsed; when `fail_on` is given, the first statement that begins with it raises instead."""
    from contextlib import contextmanager

    import psycopg2.extensions

    from docket.db import db
    from docket.services import ingest

    statements: list[str] = []

    class _Recording(psycopg2.extensions.cursor):
        def execute(self, query, vars=None):
            flat = " ".join((query if isinstance(query, str) else query.decode()).split())
            statements.append(flat)
            if fail_on is not None and flat.startswith(fail_on):
                raise RuntimeError(f"failed on purpose: {fail_on}")
            return super().execute(query, vars)

    class _Connection:
        def __init__(self, conn):
            self._conn = conn

        def cursor(self, *args, **kwargs):
            kwargs["cursor_factory"] = _Recording
            return self._conn.cursor(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self._conn, name)

    @contextmanager
    def recording():
        with db() as conn:
            yield _Connection(conn)

    monkeypatch.setattr(ingest, "db", recording)
    return statements


def test_a_meetings_votes_are_stored_with_their_passages_roles_and_units(seeded, monkeypatch):
    from docket.services.ingest import _ingest_votes

    text = _text()
    statements = _statements(monkeypatch)
    stored = _ingest_votes(seeded["city_id"], _Adapter(parse_minutes(text)), _raw_meeting())
    rows = _rows(seeded["meeting_id"])
    assert stored == 7 and [row["external_id"] for row in rows] == [f"478-vote-{n}" for n in range(1, 8)]
    assert [row["vote_role"] for row in rows] == [
        "unanimous_consent", "adoption", "consent_block", "adoption", "adoption", "unanimous_consent", "adoption"]
    # The second roll call of each unanimous-consent pair points at the row of the first, which
    # introduced the resolution; every other vote opened its own document or the block.
    assert [row["unit_vote_id"] for row in rows] == [None, rows[0]["id"], None, None, None, None, rows[5]["id"]]
    # The eight scalar columns are the reader's, row by row; the consent block's passage is capped.
    for row, columns in zip(rows, passage_columns(text), strict=True):
        assert {key: row[key] for key in SCALAR} == {key: columns[key] for key in SCALAR}
    assert rows[0]["passage"].startswith("The following resolution was introduced")
    assert rows[0]["passage_reader"] == "vote_passage/2" and " [... " in rows[2]["passage"]
    # What ingest stored before is stored still: the window, the context, the counts, and the member
    # rows (the eight or nine who voted, and Councilmember Roberson, whom the roll call listed absent).
    assert all(row["raw_text"] and row["match_context"] and row["yeas"] == 8 for row in rows if row is not rows[2])
    assert [row["members"] for row in rows] == [9, 9, 10, 9, 9, 9, 9]
    assert _votes_scanned(seeded["meeting_id"]) is True
    # One INSERT per vote and one statement for the units, on the same connection, before the commit.
    inserts = [s for s in statements if s.startswith("INSERT INTO votes (")]
    units = [s for s in statements if s.startswith("UPDATE votes")]
    assert len(inserts) == 7 and len(units) == 1 and "unit_vote_id" in units[0]
    assert statements.index(units[0]) > statements.index(inserts[-1])


def test_a_reader_list_of_another_length_stores_every_vote_with_the_nine_columns_null(seeded, caplog):
    from docket.services.ingest import _ingest_votes

    result = parse_minutes(_text())
    # Six parsed votes handed in; the reader reads seven from the text.
    short = replace(result, votes=result.votes[:-1])
    with caplog.at_level(logging.WARNING, logger="docket.adapters.granicus"):
        stored = _ingest_votes(seeded["city_id"], _Adapter(short), _raw_meeting())
    rows = _rows(seeded["meeting_id"])
    assert stored == 6 and [row["external_id"] for row in rows] == [f"478-vote-{n}" for n in range(1, 7)]
    assert {row[key] for row in rows for key in NINE} == {None}
    assert all(row["raw_text"] and row["result"] == "passed" and row["members"] for row in rows)
    warnings = [record for record in caplog.records if record.levelno == logging.WARNING]
    assert len(warnings) == 1 and "478" in warnings[0].getMessage()


def test_the_units_are_set_in_the_transaction_of_the_inserts(seeded, monkeypatch):
    """When the statement that sets `unit_vote_id` fails, no vote of the meeting is stored and the
    meeting is not marked scanned, so the next ingest reads it again."""
    from docket.services.ingest import _ingest_votes

    _statements(monkeypatch, fail_on="UPDATE votes")
    with pytest.raises(RuntimeError, match="failed on purpose"):
        _ingest_votes(seeded["city_id"], _Adapter(parse_minutes(_text())), _raw_meeting())
    assert _rows(seeded["meeting_id"]) == []
    assert _votes_scanned(seeded["meeting_id"]) is None


def test_a_meeting_whose_every_vote_opened_its_own_document_issues_no_unit_statement(seeded, monkeypatch):
    from docket.services.ingest import _ingest_votes

    text = _text()
    columns = passage_columns(text)
    # The two ordinances of clip 478 (10-111 and 10-112), each introduced, printed and adopted on
    # its own: the stretch from the first's introduction line to the next resolution's.
    two = text[columns[3]["passage_start"]:columns[5]["passage_start"]]
    statements = _statements(monkeypatch)
    stored = _ingest_votes(seeded["city_id"], _Adapter(parse_minutes(two)), _raw_meeting())
    rows = _rows(seeded["meeting_id"])
    assert stored == 2 and [(row["vote_role"], row["unit_vote_id"]) for row in rows] == [
        ("adoption", None), ("adoption", None)]
    assert [row["caption"][:21] for row in rows] == ["ORDINANCE NO. 10-111 ", "ORDINANCE NO. 10-112 "]
    assert not [s for s in statements if s.startswith("UPDATE votes")]
