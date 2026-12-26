"""docket.services.vote_numbers: the correction of stored minutes votes' numbers.

A stored Birmingham vote's `resolution_number` was read by the rule the parser
had before plan `birmingham-items-match-city-documents`, M2: the last number
cited before the tally. `plan_corrections` reads what the own-number rule gives
for every stored vote and counts what would change; `apply_corrections` writes
it in one statement. Every row here is stored under a city of this file's own
and deleted after. The service's names are imported inside each test, so the
file collects before the service exists. Runs in the services tier
(DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date

import psycopg2.extensions
import pytest

from docket.db import db, db_cursor

SLUG = "test_vote_numbers"
OTHER_SLUG = "test_vote_numbers_other"

PREVIOUS = (
    "RESOLUTION NO. 1969-25\n"
    "that the Mayor is authorized to execute an agreement.\n"
    "Ayes: Alexander, Tate, Woods\n"
    "Nays: None\n"
)
TALLY = "Ayes: Alexander, Smitherman, Williams\nNays: None\n"
AMENDS = "BE IT RESOLVED that Resolution No. 970-25, adopted June 17, 2025, be amended.\n"


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE)
           ON CONFLICT (slug) DO UPDATE SET active = FALSE RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, external_id: str) -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x') RETURNING id""",
        (city_id, external_id, date(2025, 12, 2)),
    )
    return cur.fetchone()["id"]


def _vote(cur, meeting_id: int, number, raw_text, *, source="minutes_text", reader=None,
          match_context=None) -> int:
    cur.execute(
        """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions, confidence,
                              needs_review, resolution_number, raw_text, minutes_reader, video_timestamp,
                              match_context)
           VALUES (%s, %s, 'passed', 3, 0, 0, 'high', FALSE, %s, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, source, number, raw_text, reader, 10.0 if source == "video_ocr" else None,
         match_context),
    )
    return cur.fetchone()["id"]


def _item(cur, meeting_id: int, number: str, title: str, description=None) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, description, is_consent)
           VALUES (%s, %s, %s, %s, %s, FALSE) RETURNING id""",
        (meeting_id, f"x-{number}", number, title, description),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id: int, item_id: int, *, method="resolution_number", active=True) -> None:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional, is_active)
           VALUES (%s, %s, 'explicit', %s, 0.9, FALSE, %s)""",
        (vote_id, item_id, method, active),
    )


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug IN (%s, %s))",
            (SLUG, OTHER_SLUG),
        )
        cur.execute("DELETE FROM municipalities WHERE slug IN (%s, %s)", (SLUG, OTHER_SLUG))


@pytest.fixture
def seeded():
    """One city with a vote of every kind the plan counts, and a second city."""
    _delete_cities()
    s: dict = {}
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        mid = _meeting(cur, city, "1931")
        s["meeting_id"] = mid
        # Kept: the stored number is the vote's own heading.
        s["kept"] = _vote(cur, mid, "100-25", PREVIOUS + "RESOLUTION NO. 100-25\nbody\n" + TALLY)
        # Kept: no heading and no stored number.
        s["kept_null"] = _vote(cur, mid, None, PREVIOUS + "a motion to suspend the rules\n" + TALLY)
        # Changed: vote 1378's shape, holding the number it amends.
        s["changed"] = _vote(cur, mid, "970-25", PREVIOUS + "RESOLUTION NO. 1970-25\n" + AMENDS + TALLY)
        # Changed, and linked by its old number to an item the new tier would not choose.
        s["changed_other"] = _vote(
            cur, mid, "1969-25", PREVIOUS + "RESOLUTION NO. 300-25\n" + AMENDS + TALLY)
        # Set to NULL, whole passage read: the number is the motion before's.
        s["null_whole"] = _vote(cur, mid, "1969-25", PREVIOUS + "a motion with no heading\n" + TALLY)
        # Left alone: only the vote's own tally in the stored text, so the text cannot
        # show that the passage has no heading (plan `birmingham-votes-carry-printed-numbers`, M1).
        s["null_window"] = _vote(cur, mid, "970-25", AMENDS + TALLY)
        # Set from NULL.
        s["from_null"] = _vote(cur, mid, None, PREVIOUS + "ORDINANCE NO. 2091-G\nbody\n" + TALLY)
        # No tally in the stored text: left alone, whatever it holds.
        s["no_tally"] = _vote(cur, mid, "5-25", "RESOLUTION NO. 6-25\nno roll was called")
        s["no_text"] = _vote(cur, mid, "7-25", None)
        # Not this correction's rows: a minutes reader's vote and a video vote.
        s["reader"] = _vote(cur, mid, "970-25", AMENDS + TALLY, reader="mobile")
        s["video"] = _vote(cur, mid, "970-25", AMENDS + TALLY, source="video_ocr")

        s["item_amends"] = _item(cur, mid, "1", "A Resolution", "amending Resolution No. 970-25")
        s["item_previous"] = _item(cur, mid, "2", "A Resolution citing Resolution No. 1969-25")
        s["item_plain"] = _item(cur, mid, "3", "A Resolution about paving")
        # The changed vote's link is found again through the number its passage cites.
        _link(cur, s["changed"], s["item_amends"])
        # This one was made through the previous motion's number: not found again.
        _link(cur, s["null_whole"], s["item_previous"])
        # Made through the previous motion's number; the tier now finds another item for it.
        _link(cur, s["changed_other"], s["item_previous"])
        # Not counted: a kept vote's link, another method, an inactive link.
        _link(cur, s["kept"], s["item_plain"])
        _link(cur, s["from_null"], s["item_plain"], method="text_similarity")
        _link(cur, s["null_window"], s["item_plain"], active=False)

        other = _city(cur, OTHER_SLUG)
        other_mid = _meeting(cur, other, "77")
        s["other_city"] = _vote(cur, other_mid, "970-25", AMENDS + TALLY)
    yield s
    _delete_cities()


def own_number_of(text: str):
    from docket.analysis.vote_resolution_extractor import own_number

    return own_number(text)


def _numbers(ids) -> dict:
    with db_cursor() as cur:
        cur.execute("SELECT id, resolution_number FROM votes WHERE id = ANY(%s)", (list(ids),))
        return {r["id"]: r["resolution_number"] for r in cur.fetchall()}


def _links_checksum() -> str:
    with db_cursor() as cur:
        cur.execute("SELECT md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) AS h FROM vote_agenda_items v")
        return cur.fetchone()["h"]


def test_plan_lists_each_vote_whose_number_would_change(seeded):
    from docket.services.vote_numbers import plan_corrections

    plan = plan_corrections(SLUG)
    assert plan["slug"] == SLUG
    assert plan["changes"] == [
        {"id": seeded["changed"], "old": "970-25", "new": "1970-25"},
        {"id": seeded["changed_other"], "old": "1969-25", "new": "300-25"},
        {"id": seeded["null_whole"], "old": "1969-25", "new": None},
        {"id": seeded["from_null"], "old": None, "new": "2091-G"},
    ]


def test_plan_counts(seeded):
    from docket.services.vote_numbers import plan_corrections

    counts = plan_corrections(SLUG)["counts"]
    assert counts == {
        "votes_read": 9,
        "unchanged": 2,
        "changed": 2,
        "set_null_whole_passage": 1,
        "set_null_heading_after": 0,
        "set_from_null": 1,
        "no_tally": 2,
        "window_cannot_tell_null": 0,
        "window_cannot_tell_numbered": 1,
        "links_still_found": 1,
        "links_not_found": 2,
    }


def test_plan_splits_the_links_made_by_number(seeded):
    from docket.services.vote_numbers import plan_corrections

    links = plan_corrections(SLUG)["links"]
    assert links["still_found"] == [{"vote_id": seeded["changed"], "item_id": seeded["item_amends"]}]
    assert links["not_found"] == [
        {"vote_id": seeded["changed_other"], "item_id": seeded["item_previous"]},
        {"vote_id": seeded["null_whole"], "item_id": seeded["item_previous"]},
    ]


def test_plan_writes_nothing(seeded):
    from docket.services.vote_numbers import plan_corrections

    before = _numbers(seeded.values())
    plan_corrections(SLUG)
    assert _numbers(seeded.values()) == before


def test_plan_of_an_unknown_city_is_refused(seeded):
    from docket.services.vote_numbers import plan_corrections

    with pytest.raises(ValueError, match="no_such_city"):
        plan_corrections("no_such_city")


def test_apply_writes_the_planned_numbers_and_nothing_else(seeded):
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    links_before = _links_checksum()
    assert apply_corrections(SLUG, plan_corrections(SLUG)) == 4
    vote_keys = [k for k in seeded if not k.startswith(("item_", "meeting_"))]
    assert {k: _numbers([seeded[k]])[seeded[k]] for k in vote_keys} == {
        "kept": "100-25",
        "kept_null": None,
        "changed": "1970-25",
        "changed_other": "300-25",
        "null_whole": None,
        "null_window": "970-25",
        "from_null": "2091-G",
        "no_tally": "5-25",
        "no_text": "7-25",
        "reader": "970-25",
        "video": "970-25",
        "other_city": "970-25",
    }
    # No link is changed, not even one the new rule would not make again.
    assert _links_checksum() == links_before


class _Recording(psycopg2.extensions.cursor):
    statements: list[str] = []

    def execute(self, query, vars=None):
        _Recording.statements.append(query if isinstance(query, str) else query.decode())
        return super().execute(query, vars)


def test_apply_is_one_statement(seeded, monkeypatch):
    from docket.services import vote_numbers

    plan = vote_numbers.plan_corrections(SLUG)

    @contextmanager
    def recording_db():
        with db() as conn:
            conn.cursor_factory = _Recording
            yield conn

    _Recording.statements = []
    monkeypatch.setattr(vote_numbers, "db", recording_db)
    assert vote_numbers.apply_corrections(SLUG, plan) == 4
    assert len(_Recording.statements) == 1
    statement = " ".join(_Recording.statements[0].split())
    assert statement.startswith("UPDATE votes v SET resolution_number = x.new FROM (VALUES ")
    assert "v.resolution_number IS NOT DISTINCT FROM x.old" in statement


def test_second_apply_changes_nothing(seeded):
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    plan = plan_corrections(SLUG)
    assert apply_corrections(SLUG, plan) == 4
    # The same plan again: the guard finds no row still holding its old number.
    assert apply_corrections(SLUG, plan) == 0
    # A plan made now has nothing in it, and applying it issues no statement.
    again = plan_corrections(SLUG)
    assert again["changes"] == []
    assert again["counts"]["unchanged"] == 6
    assert again["counts"]["window_cannot_tell_numbered"] == 1
    assert apply_corrections(SLUG, again) == 0


def test_guard_leaves_a_row_another_hand_changed_since_the_plan(seeded):
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    plan = plan_corrections(SLUG)
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET resolution_number = '1971-25' WHERE id = %s", (seeded["changed"],))
        cur.execute("UPDATE votes SET resolution_number = '8-25' WHERE id = %s", (seeded["from_null"],))
    assert apply_corrections(SLUG, plan) == 2
    numbers = _numbers([seeded["changed"], seeded["from_null"], seeded["null_whole"], seeded["null_window"]])
    assert numbers == {
        seeded["changed"]: "1971-25",
        seeded["from_null"]: "8-25",
        seeded["null_whole"]: None,
        seeded["null_window"]: "970-25",
    }


def test_a_recovered_number_is_left_alone_by_the_correction(seeded):
    """A number read from the whole minutes: the stored text is one tally and no heading."""
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    with db_cursor() as cur:
        recovered = _vote(cur, seeded["meeting_id"], "1970-25", "the last lines of a long resolution\n" + TALLY)
        still_null = _vote(cur, seeded["meeting_id"], None, "the last lines of another\n" + TALLY)
    plan = plan_corrections(SLUG)
    assert recovered not in [c["id"] for c in plan["changes"]]
    assert still_null not in [c["id"] for c in plan["changes"]]
    assert plan["counts"]["window_cannot_tell_numbered"] == 2
    assert plan["counts"]["window_cannot_tell_null"] == 1
    assert plan["counts"]["unchanged"] == 2
    apply_corrections(SLUG, plan)
    assert _numbers([recovered, still_null]) == {recovered: "1970-25", still_null: None}


# --- the vote's own tally, by the context stored with it (M7) -----------------
#
# A stored text runs 200 characters past the vote's block, and a block the
# parser read across two tallies runs further: either way the text can hold
# the tally of a later vote. Ingest stores the last characters before the
# vote's block as `match_context`, so the vote's own tally is the first one
# after it (plan `birmingham-votes-carry-printed-numbers`, M7).

CONTEXT = "Whereupon Councilmember Abbott moved its adoption, and the vote was as follows:\n"
OWN_TALLY = "Ayes: Abbott, Austin, Duncan\nNays: None\n"
LATER_TALLY = "Whereupon Councilmember Hoyt moved its adoption\nAyes: Abbott, Austin, Hoyt\nNays: None"

# A tally, the vote's heading, the context, the vote's tally, the next vote's tally.
HEADING_THEN_NEXT_TALLY = PREVIOUS + "RESOLUTION NO. 289-09\nbody\n" + CONTEXT + OWN_TALLY + LATER_TALLY
# The vote's heading, the context, the vote's tally, the next vote's heading and tally.
TWO_VOTES = (
    PREVIOUS + "RESOLUTION NO. 222-19\nbody\n" + CONTEXT + OWN_TALLY
    + "RESOLUTION NO. 223-109\ncongratulating Mrs. Dale Cooper\n" + LATER_TALLY
)
# The stored text begins inside the vote's passage; a heading and a tally follow the vote's own.
HEADING_AFTER = (
    "the last lines of a long ordinance\n" + CONTEXT + OWN_TALLY + "ORDINANCE NO. 19-9\nbody\n" + LATER_TALLY
)


@pytest.fixture
def bare():
    """The city and one meeting, with no vote."""
    _delete_cities()
    with db_cursor() as cur:
        meeting_id = _meeting(cur, _city(cur, SLUG), "1932")
    yield {"meeting_id": meeting_id}
    _delete_cities()


def _stored(bare, number, raw_text, context=CONTEXT) -> int:
    with db_cursor() as cur:
        return _vote(cur, bare["meeting_id"], number, raw_text, match_context=context)


def _moved(counts: dict) -> dict:
    """The counts that are not zero, less the two link counts."""
    return {k: v for k, v in counts.items() if v and not k.startswith("links_")}


def test_a_tally_after_the_votes_own_does_not_hide_its_heading(bare):
    """The next vote's tally stands in the stored text, after the vote's own.

    Before M7 the last tally of the text passed for the vote's own: the
    passage between the last two tallies holds no heading, the vote held NULL,
    and it was counted unchanged.
    """
    from docket.services.vote_numbers import plan_corrections

    assert own_number_of(HEADING_THEN_NEXT_TALLY) is None  # the premise: the rule before
    vote = _stored(bare, None, HEADING_THEN_NEXT_TALLY)
    plan = plan_corrections(SLUG)
    assert plan["changes"] == [{"id": vote, "old": None, "new": "289-09"}]
    assert _moved(plan["counts"]) == {"votes_read": 1, "set_from_null": 1}


def test_the_next_votes_heading_is_changed_for_the_votes_own(bare):
    """The vote holds the heading of the vote after it; its own heading is before its own tally."""
    from docket.services.vote_numbers import plan_corrections

    assert own_number_of(TWO_VOTES) == "223-109"  # the premise: the rule before left it
    vote = _stored(bare, "223-109", TWO_VOTES)
    plan = plan_corrections(SLUG)
    assert plan["changes"] == [{"id": vote, "old": "223-109", "new": "222-19"}]
    assert _moved(plan["counts"]) == {"votes_read": 1, "changed": 1}


def test_a_number_that_is_a_heading_after_the_vote_is_set_to_null(bare, capsys):
    """The stored text cannot show the vote's heading, and shows where its number came from: a heading after it."""
    from docket.services.vote_numbers import plan_corrections

    vote = _stored(bare, "19-9", HEADING_AFTER)
    plan = plan_corrections(SLUG)
    assert plan["changes"] == [{"id": vote, "old": "19-9", "new": None}]
    assert _moved(plan["counts"]) == {"votes_read": 1, "set_null_heading_after": 1}

    assert _script_main()(["--city", SLUG]) == 0
    out = capsys.readouterr().out
    assert "\nset to NULL=1 (whole passage read=0, a heading after the vote=1)\n" in out
    assert ("\nown tally only and no heading in the stored text, left alone=0 "
            "(holding NULL=0, holding a number=0)\n") in out
    assert f"vote {vote}  19-9 -> NULL" in out


def test_a_later_votes_number_is_set_to_null_as_whole_passage_read_when_a_tally_stands_before(bare):
    """With a tally before the vote's own the whole own passage is in the text, and it has no heading."""
    from docket.services.vote_numbers import plan_corrections

    vote = _stored(bare, "19-9", PREVIOUS + HEADING_AFTER)
    plan = plan_corrections(SLUG)
    assert plan["changes"] == [{"id": vote, "old": "19-9", "new": None}]
    assert _moved(plan["counts"]) == {"votes_read": 1, "set_null_whole_passage": 1}


def test_a_number_not_among_the_headings_after_the_vote_is_left_alone(bare):
    """A number read from the whole minutes: no heading after the vote prints it, so nothing here gainsays it.

    Before M7 the heading after the vote passed for the vote's own and the
    number was changed for it.
    """
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    recovered = _stored(bare, "1970-25", HEADING_AFTER)
    holds_null = _stored(bare, None, HEADING_AFTER)
    # Not on a heading line: a number the text after the vote only cites.
    cited = _stored(bare, "19-9", HEADING_AFTER.replace("ORDINANCE NO. 19-9\n", "to amend Ordinance No. 19-9\n"))
    plan = plan_corrections(SLUG)
    assert plan["changes"] == []
    assert _moved(plan["counts"]) == {
        "votes_read": 3, "window_cannot_tell_null": 1, "window_cannot_tell_numbered": 2}
    assert apply_corrections(SLUG, plan) == 0
    assert _numbers([recovered, holds_null, cited]) == {recovered: "1970-25", holds_null: None, cited: "19-9"}


def test_a_vote_with_no_stored_context_is_read_as_before(bare):
    """No context, an empty one, or one the text does not hold: the last tally is taken for the vote's own."""
    from docket.services.vote_numbers import plan_corrections

    none = _stored(bare, "223-109", TWO_VOTES, context=None)
    empty = _stored(bare, "223-109", TWO_VOTES, context="")
    absent = _stored(bare, "223-109", TWO_VOTES, context="words the stored text does not hold")
    after = _stored(bare, "19-9", HEADING_AFTER, context=None)
    # One tally, and the number held on a heading line after it: with no context to place the
    # vote's own tally, nothing is read as coming after it, and the vote is left alone.
    one_tally = _stored(bare, "19-9", "the last lines\n" + OWN_TALLY + "ORDINANCE NO. 19-9\nbody", context=None)
    plan = plan_corrections(SLUG)
    assert plan["changes"] == []
    assert _moved(plan["counts"]) == {"votes_read": 5, "unchanged": 4, "window_cannot_tell_numbered": 1}
    assert {none, empty, absent, after, one_tally}.isdisjoint(c["id"] for c in plan["changes"])


def test_after_the_apply_the_correction_changes_nothing_and_the_vote_is_a_recovery_candidate(bare, capsys):
    """The runbook's second step: the listing, the apply, the listing again."""
    from docket.services import vote_number_recovery

    from_null = _stored(bare, None, HEADING_THEN_NEXT_TALLY)
    changed = _stored(bare, "223-109", TWO_VOTES)
    to_null = _stored(bare, "19-9", HEADING_AFTER)
    main = _script_main()

    assert main(["--city", SLUG]) == 0
    out = capsys.readouterr().out
    assert "\nchanged=1\n" in out
    assert "\nset to NULL=1 (whole passage read=0, a heading after the vote=1)\n" in out
    assert "\nset from NULL=1\n" in out
    assert out.endswith("nothing written\n")

    assert main(["--city", SLUG, "--apply"]) == 0
    assert capsys.readouterr().out.endswith("updated=3\n")
    assert _numbers([from_null, changed, to_null]) == {from_null: "289-09", changed: "222-19", to_null: None}

    assert main(["--city", SLUG]) == 0
    out = capsys.readouterr().out
    assert "\nunchanged=2\n" in out
    assert "\nchanged=0\n" in out
    assert "\nset to NULL=0 (whole passage read=0, a heading after the vote=0)\n" in out
    assert "\nset from NULL=0\n" in out
    assert ("\nown tally only and no heading in the stored text, left alone=1 "
            "(holding NULL=1, holding a number=0)\n") in out
    assert main(["--city", SLUG, "--apply"]) == 0
    assert capsys.readouterr().out.endswith("updated=0\n")

    # The vote set to NULL is now one the recovery reads from the minutes.
    with db_cursor() as cur:
        cur.execute("SELECT id FROM municipalities WHERE slug = %s", (SLUG,))
        candidates, left_out = vote_number_recovery._candidates(cur, cur.fetchone()["id"], None)
    assert ([c["id"] for c in candidates], left_out) == ([to_null], 0)


def test_apply_refuses_a_plan_made_for_another_city(seeded):
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    plan = plan_corrections(SLUG)
    with pytest.raises(ValueError):
        apply_corrections(OTHER_SLUG, plan)
    assert _numbers([seeded["changed"]])[seeded["changed"]] == "970-25"


def test_apply_does_not_reach_a_vote_of_another_city(seeded):
    """A plan that names a vote of another city, by a hand edit, changes nothing there."""
    from docket.services.vote_numbers import apply_corrections

    plan = {"slug": SLUG, "changes": [{"id": seeded["other_city"], "old": "970-25", "new": None},
                                      {"id": seeded["reader"], "old": "970-25", "new": None},
                                      {"id": seeded["video"], "old": "970-25", "new": None}]}
    assert apply_corrections(SLUG, plan) == 0
    assert set(_numbers([seeded["other_city"], seeded["reader"], seeded["video"]]).values()) == {"970-25"}


# --- scripts/correct_vote_resolution_numbers.py ------------------------------


def _script_main():
    from scripts.correct_vote_resolution_numbers import main

    return main


def test_script_prints_the_plan_and_writes_nothing(seeded, capsys):
    before = _numbers(seeded.values())
    assert _script_main()(["--city", SLUG]) == 0
    out = capsys.readouterr().out
    assert _numbers(seeded.values()) == before
    assert "votes read=9" in out
    assert "unchanged=2" in out
    assert "\nchanged=2\n" in out
    assert "\nset to NULL=1 (whole passage read=1, a heading after the vote=0)\n" in out
    assert "set from NULL=1" in out
    assert "no tally=2" in out
    assert ("\nown tally only and no heading in the stored text, left alone=1 "
            "(holding NULL=0, holding a number=1)\n") in out
    assert f"vote {seeded['null_window']} " not in out
    assert "(found again=1, not found again=2)" in out
    assert f"vote {seeded['changed']}  970-25 -> 1970-25" in out
    assert f"vote {seeded['null_whole']}  1969-25 -> NULL" in out
    assert f"vote {seeded['from_null']}  NULL -> 2091-G" in out
    assert f"link not found again: vote {seeded['null_whole']} item {seeded['item_previous']}" in out
    assert "nothing written" in out
    assert "updated=" not in out


def test_script_apply_writes_and_prints_the_row_count(seeded, capsys):
    assert _script_main()(["--city", SLUG, "--apply"]) == 0
    out = capsys.readouterr().out
    assert "updated=4" in out
    assert _numbers([seeded["changed"]])[seeded["changed"]] == "1970-25"


def test_script_saves_the_listing(seeded, capsys, tmp_path):
    out_file = tmp_path / "vote-numbers.txt"
    assert _script_main()(["--city", SLUG, "--out", str(out_file)]) == 0
    printed = capsys.readouterr().out
    saved = out_file.read_text()
    assert f"vote {seeded['changed']}  970-25 -> 1970-25" in saved
    assert "votes read=9" in saved
    assert saved.strip() in printed


def test_script_refuses_an_unknown_city(seeded, capsys):
    assert _script_main()(["--city", "no_such_city"]) == 2
    assert "no_such_city" in capsys.readouterr().err


# --- written rulings that hold a vote's number back (plan `birmingham-votes-end-at-their-own-tally`, M5) ---

_TOTALS = [
    f"city={SLUG} votes read=9",
    "unchanged=2",
    "changed=2",
    "set to NULL=1 (whole passage read=1, a heading after the vote=0)",
    "set from NULL=1",
    "no tally=2",
    "own tally only and no heading in the stored text, left alone=1 (holding NULL=0, holding a number=1)",
    "active resolution_number links of a changed vote=3 (found again=1, not found again=2)",
]


def _rulings(tmp_path, *vote_ids: int):
    path = tmp_path / "withheld.md"
    path.write_text("# Rulings\n\nProse.\n\n" + "".join(
        f"- vote {vote_id} | withhold | the motion is not on the instrument\n" for vote_id in vote_ids))
    return path


def test_the_correction_gives_no_number_to_a_withheld_vote(seeded, capsys, tmp_path, monkeypatch):
    from docket.services import vote_numbers
    from docket.services.vote_number_recovery import _VOTE_LINE_RE

    s = seeded
    # Two votes that hold no number: one whose own heading the correction would give it, one with no heading.
    withheld = {s["from_null"]: "a reason", s["kept_null"]: "another"}
    plan = vote_numbers.plan_corrections(SLUG, withheld)
    # Neither is changed, and neither is counted among the votes the rule read: they are listed apart, in id order.
    assert plan["withheld"] == [
        {"id": s["kept_null"], "old": None, "heading": None},
        {"id": s["from_null"], "old": None, "heading": "2091-G"},
    ]
    assert [change["id"] for change in plan["changes"]] == [s["changed"], s["changed_other"], s["null_whole"]]
    assert plan["counts"] == {
        "votes_read": 9, "unchanged": 1, "changed": 2, "set_null_whole_passage": 1, "set_null_heading_after": 0,
        "set_from_null": 0, "no_tally": 2, "window_cannot_tell_null": 0, "window_cannot_tell_numbered": 1,
        "links_still_found": 1, "links_not_found": 2,
    }
    # A ruling on a vote that is not this correction's is no vote read.
    assert vote_numbers.plan_corrections(SLUG, {s["reader"]: "r", s["other_city"]: "r", 0: "r"})["withheld"] == []

    rulings = _rulings(tmp_path, s["from_null"], s["kept_null"])
    assert _script_main()(["--city", SLUG, "--withhold", str(rulings), "--out", str(tmp_path / "saved.txt")]) == 0
    lines = capsys.readouterr().out.splitlines()
    # The count stands after `set from NULL=`, and each withheld vote has a line no vote line's reader takes.
    assert lines[:9] == [
        f"city={SLUG} votes read=9", "unchanged=1", "changed=2",
        "set to NULL=1 (whole passage read=1, a heading after the vote=0)",
        "set from NULL=0",
        "withheld by a written ruling=2",
        "no tally=2",
        "own tally only and no heading in the stored text, left alone=1 (holding NULL=0, holding a number=1)",
        "active resolution_number links of a changed vote=3 (found again=1, not found again=2)",
    ]
    held = [f"withheld: vote {s['kept_null']} holds NULL, its own heading NULL",
            f"withheld: vote {s['from_null']} holds NULL, its own heading 2091-G"]
    assert lines[9:] == [
        f"vote {s['changed']}  970-25 -> 1970-25",
        f"vote {s['changed_other']}  1969-25 -> 300-25",
        f"vote {s['null_whole']}  1969-25 -> NULL",
        *held,
        f"link not found again: vote {s['changed_other']} item {s['item_previous']}",
        f"link not found again: vote {s['null_whole']} item {s['item_previous']}",
        "nothing written",
    ]
    assert not any(_VOTE_LINE_RE.match(line) for line in held)
    assert (tmp_path / "saved.txt").read_text().splitlines() == lines[:-1]

    # The write gives it none either.
    assert _script_main()(["--city", SLUG, "--withhold", str(rulings), "--apply"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "updated=3"
    assert _numbers([s["from_null"], s["kept_null"], s["changed"]]) == {
        s["from_null"]: None, s["kept_null"]: None, s["changed"]: "1970-25"}

    # A rulings file that does not parse exits 2 before the database is read.
    rulings.write_text(f"- vote {s['from_null']} | hold it | no\n")
    monkeypatch.setattr(vote_numbers, "plan_corrections", lambda *args, **kwargs: pytest.fail("the database was read"))
    assert _script_main()(["--city", SLUG, "--withhold", str(rulings)]) == 2
    captured = capsys.readouterr()
    assert "is not a ruling" in captured.err and captured.out == ""


def test_the_correction_sets_a_withheld_votes_number_to_null_whatever_its_heading(seeded, capsys, tmp_path):
    from docket.services.vote_numbers import apply_corrections, plan_corrections

    s = seeded
    # Each holds a number: one its own heading prints, one whose heading prints another, one whose stored
    # text cannot rule on its heading, and one with no tally in its stored text.
    ids = [s["kept"], s["changed"], s["null_window"], s["no_tally"]]
    plan = plan_corrections(SLUG, dict.fromkeys(ids, "the motion is not on the instrument"))
    assert plan["withheld"] == [
        {"id": s["kept"], "old": "100-25", "heading": "100-25"},
        {"id": s["changed"], "old": "970-25", "heading": "1970-25"},
        {"id": s["null_window"], "old": "970-25", "heading": None},
        {"id": s["no_tally"], "old": "5-25", "heading": None},
    ]
    # Each is among the changes as old -> NULL, in id order with the others, and counted in no other total.
    assert plan["changes"] == [
        {"id": s["kept"], "old": "100-25", "new": None},
        {"id": s["changed"], "old": "970-25", "new": None},
        {"id": s["changed_other"], "old": "1969-25", "new": "300-25"},
        {"id": s["null_whole"], "old": "1969-25", "new": None},
        {"id": s["null_window"], "old": "970-25", "new": None},
        {"id": s["from_null"], "old": None, "new": "2091-G"},
        {"id": s["no_tally"], "old": "5-25", "new": None},
    ]
    assert plan["counts"] == {
        "votes_read": 9, "unchanged": 1, "changed": 1, "set_null_whole_passage": 1, "set_null_heading_after": 0,
        "set_from_null": 1, "no_tally": 1, "window_cannot_tell_null": 0, "window_cannot_tell_numbered": 0,
        # The active number links of a withheld vote are counted with those of the other changed votes: the
        # tier still finds the item through the number the vote's passage cites, and not the kept vote's.
        "links_still_found": 1, "links_not_found": 3,
    }
    assert {"vote_id": s["kept"], "item_id": s["item_plain"]} in plan["links"]["not_found"]
    assert plan["links"]["still_found"] == [{"vote_id": s["changed"], "item_id": s["item_amends"]}]

    rulings = _rulings(tmp_path, *ids)
    assert _script_main()(["--city", SLUG, "--withhold", str(rulings)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[5] == "withheld by a written ruling=4"
    # Its ordinary vote line, which the saved listing's reader takes, and its line apart.
    assert f"vote {s['kept']}  100-25 -> NULL" in lines and f"vote {s['changed']}  970-25 -> NULL" in lines
    assert [line for line in lines if line.startswith("withheld: ")] == [
        f"withheld: vote {s['kept']} holds 100-25, its own heading 100-25",
        f"withheld: vote {s['changed']} holds 970-25, its own heading 1970-25",
        f"withheld: vote {s['null_window']} holds 970-25, its own heading NULL",
        f"withheld: vote {s['no_tally']} holds 5-25, its own heading NULL",
    ]

    # The number tier is asked with no number for a withheld vote: the link its old number made is not found
    # again, although an item of the meeting holds that number.
    links = plan_corrections(SLUG, {s["changed_other"]: "a reason"})["links"]
    assert {"vote_id": s["changed_other"], "item_id": s["item_previous"]} in links["not_found"]
    assert links["still_found"] == [{"vote_id": s["changed"], "item_id": s["item_amends"]}]

    assert apply_corrections(SLUG, plan) == 7
    assert _numbers(ids) == dict.fromkeys(ids)
    # A second plan with the same rulings has nothing to change for them: a withheld vote that holds NULL is left.
    again = plan_corrections(SLUG, dict.fromkeys(ids, "the motion is not on the instrument"))
    assert again["changes"] == [] and [vote["old"] for vote in again["withheld"]] == [None] * 4


def test_the_correction_without_withhold_prints_as_before(seeded, capsys, tmp_path):
    from docket.services.vote_numbers import plan_corrections

    s = seeded
    votes = [
        f"vote {s['changed']}  970-25 -> 1970-25",
        f"vote {s['changed_other']}  1969-25 -> 300-25",
        f"vote {s['null_whole']}  1969-25 -> NULL",
        f"vote {s['from_null']}  NULL -> 2091-G",
        f"link not found again: vote {s['changed_other']} item {s['item_previous']}",
        f"link not found again: vote {s['null_whole']} item {s['item_previous']}",
        "nothing written",
    ]
    # Without the flag: the eight totals lines and the vote lines of the output as it was, and no line more.
    assert _script_main()(["--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines() == _TOTALS + votes
    plan = plan_corrections(SLUG)
    assert plan["withheld"] == [] and plan == plan_corrections(SLUG, None) == plan_corrections(SLUG, {})

    # With the flag and a file that holds no ruling: the one line more, and nothing else differs.
    assert _script_main()(["--city", SLUG, "--withhold", str(_rulings(tmp_path))]) == 0
    assert capsys.readouterr().out.splitlines() == (
        _TOTALS[:5] + ["withheld by a written ruling=0"] + _TOTALS[5:] + votes)
