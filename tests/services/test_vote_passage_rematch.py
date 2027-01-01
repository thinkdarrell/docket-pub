"""docket.services.vote_passage_rematch and scripts/rematch_vote_passages.py: the dry run that puts
every minutes vote in one state, the queue it writes, and the guarded apply that writes only the
new links of the methods switched on (plan `birmingham-vote-rematch`, M2).

The seeded meeting is clip 980 (2016-06-21, a tuning meeting): its minutes text and item lines are
the matcher's own fixtures (`tests/fixtures/minutes/pilot/minutes-980.txt`,
`tests/fixtures/items/pilot/items-980.jsonl`), its votes are stored as the backfill of plan
`birmingham-vote-passages` stores them (`passage_columns`), and the M1 comparison of plan
`birmingham-vote-rematch` says what the matcher proposes for each of its 21 votes: the consent
agenda's vote by `consent_section` (69 items), vote 1 by `case_number`, votes 2, 11, 12, 14 and 15
by `text`, nine votes by `amount`, vote 10 procedural, 17 and 18 `no_candidate`, 19 and 20
`thin_text`. Vote 11's one pair is seeded hidden (its row is not active), so the dry run lists it
`unlinked hidden_pair` rather than plan a link the apply would never write; one pair of the
consent vote is seeded hidden too, and the apply leaves it alone and writes the other 68. Every
row is stored under a city of this file's own and deleted after. The service's
names are imported inside each test, so the file collects before the service exists. Runs in the
services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from docket.db import db_cursor

SLUG = "test_vote_passage_rematch"
ROOT = Path(__file__).resolve().parents[2]
MINUTES_980 = ROOT / "tests" / "fixtures" / "minutes" / "pilot" / "minutes-980.txt"
ITEMS_980 = ROOT / "tests" / "fixtures" / "items" / "pilot" / "items-980.jsonl"

# The fixture's item ids the matcher names (the M1 comparison, `compare-after.jsonl`, clip 980).
CONSENT_VOTE, CASE_VOTE, PROCEDURAL_VOTE = 0, 1, 10
TEXT_VOTES = {2: 31634, 11: 31642, 12: 31643, 14: 31648, 15: 31649}
AMOUNT_VOTES = {3: 31636, 4: 31639, 5: 31639, 6: 31640, 7: 31640, 8: 31641, 9: 31641, 13: 31647, 16: 31650}
CASE_ITEM = 31633
NO_CANDIDATE_VOTES, THIN_VOTES = (17, 18), (19, 20)
CONFIRMED_VOTE, CONTRADICTED_VOTE, RULED_VOTE, HIDDEN_VOTE = 3, 4, 17, 11
FIRST_CONSENT_ITEM = 31555      # the first of the consent vote's 69 items; its pair is seeded hidden
SEEDED_LINKS = 4                # the confirmed, the contradicted, and the two hidden pairs
LINE_KEYS = ("vote_id", "clip", "meeting_date", "index", "role", "unit_vote_id", "state", "method", "item_ids",
             "printed_numbers", "evidence", "reason", "candidates", "neighbours", "existing")


# --- rows -----------------------------------------------------------------------------------------


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE)
           ON CONFLICT (slug) DO UPDATE SET active = FALSE RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, clip: str, day: date) -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x') RETURNING id""",
        (city_id, clip, day),
    )
    return cur.fetchone()["id"]


def _item(cur, meeting_id: int, title: str, *, description=None, number=None, consent=False) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, title, description, item_number, is_consent)
           VALUES (%s, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, title, description, number, consent),
    )
    return cur.fetchone()["id"]


def _vote(cur, meeting_id: int, external_id: str, *, source="minutes_text", columns: dict | None = None,
          reader=None) -> int:
    columns = columns or {}
    cur.execute(
        """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                              needs_review, raw_text, minutes_reader, passage, passage_start, passage_end,
                              passage_reader, caption, motion_text, declared_text, vote_role)
           VALUES (%s, %s, %s, 'passed', 9, 0, 0, 'high', FALSE, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
           RETURNING id""",
        (meeting_id, external_id, source, columns.get("passage"), reader, columns.get("passage"),
         columns.get("passage_start"), columns.get("passage_end"), columns.get("passage_reader"),
         columns.get("caption"), columns.get("motion_text"), columns.get("declared_text"),
         columns.get("vote_role")),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id: int, item_id: int, *, method="text_similarity", manual=False, active=True,
          reason=None) -> int:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional, is_manual, is_active, deactivated_reason)
           VALUES (%s, %s, 'explicit', %s, 0.75, FALSE, %s, %s, %s) RETURNING id""",
        (vote_id, item_id, method, manual, active, reason),
    )
    return cur.fetchone()["id"]


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute("DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)",
                    (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


def _store_votes(cur, meeting_id: int, clip: str, text: str) -> list[int]:
    """The minutes text's votes, stored as the backfill stores them, in the text's order."""
    from docket.analysis.vote_passage import passage_columns

    rows = passage_columns(text)
    ids = [_vote(cur, meeting_id, f"{clip}-vote-{row['index'] + 1}", columns=row) for row in rows]
    for row, vote_id in zip(rows, ids):
        if row["unit_index"] is not None:
            cur.execute("UPDATE votes SET unit_vote_id = %s WHERE id = %s", (ids[row["unit_index"]], vote_id))
    return ids


@pytest.fixture
def seeded(tmp_path):
    """Clip 980 with its items and votes under the test's city, the states seeded, and a second year
    with the meetings the rules cannot reach. Yields the ids; the city is deleted afterwards."""
    _delete_city()
    text = MINUTES_980.read_text(encoding="utf-8")
    fixture_items = [json.loads(line) for line in ITEMS_980.read_text(encoding="utf-8").splitlines()]
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "minutes-980.txt").write_text(text, encoding="utf-8")
    s: dict = {"cache": cache, "text": text}
    with db_cursor() as cur:
        city = s["city_id"] = _city(cur, SLUG)
        m = s["meeting_id"] = _meeting(cur, city, "980", date(2016, 6, 21))
        items = s["items"] = {}           # the fixture's item id -> the stored row's id
        for item in fixture_items:
            items[item["item_id"]] = _item(cur, m, item["title"], description=item["description"],
                                           number=item["printed_number"], consent=item["is_consent"])
        s["numbers"] = {items[item["item_id"]]: item["printed_number"] for item in fixture_items}
        s["fixture_items"] = fixture_items
        votes = s["votes"] = _store_votes(cur, m, "980", text)
        # The states: a ruling, a link the matcher agrees with, a manual link it does not, a hidden pair.
        cur.execute("UPDATE votes SET no_item_reason = 'off_agenda' WHERE id = %s", (votes[RULED_VOTE],))
        s["confirmed_link"] = _link(cur, votes[CONFIRMED_VOTE], items[AMOUNT_VOTES[CONFIRMED_VOTE]])
        s["contradicted_link"] = _link(cur, votes[CONTRADICTED_VOTE], items[CASE_ITEM], manual=True)
        s["hidden_link"] = _link(cur, votes[HIDDEN_VOTE], items[TEXT_VOTES[HIDDEN_VOTE]], active=False,
                                 reason="number_ruling")
        s["hidden_consent"] = _link(cur, votes[CONSENT_VOTE], items[FIRST_CONSENT_ITEM], method="consent_block_default",
                                    active=False, reason="consent_pulled")
        # A vote the backfill has not reached, and a video vote.
        s["no_passage"] = _vote(cur, m, "980-vote-22")
        s["video"] = _vote(cur, m, None, source="video_ocr")
        # 2017: a meeting with no item, and one with an item and no cached text.
        n = s["no_items_meeting"] = _meeting(cur, city, "9001", date(2017, 1, 10))
        s["no_items_votes"] = _store_votes(cur, n, "9001", text)[:2]
        cur.execute("DELETE FROM votes WHERE meeting_id = %s AND id <> ALL(%s)", (n, s["no_items_votes"]))
        t = s["no_text_meeting"] = _meeting(cur, city, "9002", date(2017, 2, 7))
        _item(cur, t, "ITEM 1.\nA Resolution", description="A Resolution of the meeting", number="1")
        s["no_text_vote"] = _vote(cur, t, "9002-vote-1", columns={"passage_start": 0, "passage_end": 50,
                                                                    "passage_reader": "vote_passage/2",
                                                                    "vote_role": "adoption"})
    yield s
    _delete_city()


def _plan(s, **kwargs) -> dict:
    from docket.services.vote_passage_rematch import plan_rematch

    return plan_rematch(SLUG, s["cache"], **kwargs)


def _by_index(plan: dict, clip: str = "980") -> dict[int, dict]:
    return {line["index"]: line for line in plan["lines"] if line["clip"] == clip and line["index"] is not None}


# --- the items ------------------------------------------------------------------------------------


def test_items_of_reads_the_rows_as_the_pilots_item_file_does(seeded):
    from docket.services.vote_passage_rematch import items_of

    s = seeded
    with db_cursor() as cur:
        items = items_of(cur, [s["meeting_id"], s["no_items_meeting"]])
    assert set(items) == {s["meeting_id"], s["no_items_meeting"]} and items[s["no_items_meeting"]] == []
    stored = items[s["meeting_id"]]
    assert len(stored) == len(s["fixture_items"])
    by_id = {item["item_id"]: item for item in stored}
    for fixture in s["fixture_items"]:
        item = by_id[s["items"][fixture["item_id"]]]
        assert (item["printed_number"], item["marker"], item["is_consent"], item["position"]) == (
            fixture["printed_number"], fixture["marker"], fixture["is_consent"], fixture["position"])
        assert set(item) == {"item_id", "meeting_id", "printed_number", "marker", "is_consent", "title",
                             "description", "position"}


# --- the plan -------------------------------------------------------------------------------------


def test_the_plan_puts_each_vote_of_the_meeting_in_its_state(seeded):
    s = seeded
    plan = _plan(s, years=[2016])
    votes, items = s["votes"], s["items"]
    lines = _by_index(plan)

    assert plan["slug"] == SLUG and plan["methods_on"] == ["case_number", "consent_section", "text"]
    assert [m["clip"] for m in plan["meetings"]] == ["980"] and plan["meetings"][0]["state"] == "read"
    assert plan["meetings"][0]["votes"] == 22 and plan["meetings"][0]["items"] == len(items)
    assert len(lines) == 21
    # The consent agenda's vote: a new link by consent_section, 69 items, the first by position.
    consent = lines[CONSENT_VOTE]
    assert (consent["state"], consent["method"], len(consent["item_ids"])) == ("new_link", "consent_section", 69)
    assert consent["role"] == "consent_block" and consent["candidates"] == [] and consent["existing"] == []
    # The case number's vote and the text rule's votes: new links; the amount's: suggestions.
    assert (lines[CASE_VOTE]["state"], lines[CASE_VOTE]["method"], lines[CASE_VOTE]["item_ids"]) == (
        "new_link", "case_number", [items[CASE_ITEM]])
    assert lines[CASE_VOTE]["evidence"] == "ZAC201600006"
    for index, fixture_item in TEXT_VOTES.items():
        if index == HIDDEN_VOTE:
            continue
        assert (lines[index]["state"], lines[index]["method"], lines[index]["item_ids"]) == (
            "new_link", "text", [items[fixture_item]]), index
    for index, fixture_item in AMOUNT_VOTES.items():
        if index in (CONFIRMED_VOTE, CONTRADICTED_VOTE):
            continue
        assert (lines[index]["state"], lines[index]["method"], lines[index]["item_ids"]) == (
            "suggestion", "amount", [items[fixture_item]]), index
    # The procedural vote is a no-item suggestion, never a ruling.
    assert (lines[PROCEDURAL_VOTE]["state"], lines[PROCEDURAL_VOTE]["reason"]) == ("no_item_suggestion", "procedural")
    assert lines[PROCEDURAL_VOTE]["item_ids"] == [] and lines[PROCEDURAL_VOTE]["unit_vote_id"] is None
    # The ruled vote, the confirmed link, the contradicted manual link.
    assert (lines[RULED_VOTE]["state"], lines[RULED_VOTE]["reason"], lines[RULED_VOTE]["method"]) == (
        "no_item_ruled", "off_agenda", None)
    assert lines[CONFIRMED_VOTE]["state"] == "confirmed" and lines[CONFIRMED_VOTE]["method"] == "amount"
    assert lines[CONFIRMED_VOTE]["existing"] == [
        {"item_id": items[AMOUNT_VOTES[CONFIRMED_VOTE]], "method": "text_similarity", "is_manual": False}]
    assert lines[CONTRADICTED_VOTE]["state"] == "contradicted"
    assert lines[CONTRADICTED_VOTE]["item_ids"] == [items[AMOUNT_VOTES[CONTRADICTED_VOTE]]]
    assert lines[CONTRADICTED_VOTE]["existing"] == [{"item_id": items[CASE_ITEM], "method": "text_similarity",
                                                     "is_manual": True}]
    # A hidden pair is no active link; a vote whose every pair is hidden is listed, not planned.
    hidden = lines[HIDDEN_VOTE]
    assert (hidden["state"], hidden["reason"], hidden["method"], hidden["item_ids"], hidden["existing"]) == (
        "unlinked", "hidden_pair", "text", [items[TEXT_VOTES[HIDDEN_VOTE]]], [])
    assert items[FIRST_CONSENT_ITEM] in consent["item_ids"]
    # Unlinked, with the matcher's reason.
    assert lines[18]["state"] == "unlinked" and lines[18]["reason"] == "no_candidate"
    for index in THIN_VOTES:
        assert (lines[index]["state"], lines[index]["reason"]) == ("unlinked", "thin_text")
        assert lines[index]["evidence"].startswith("item ")
    # The second vote of a pair names the first as its unit; the candidates and the numbers are on the line.
    assert lines[5]["unit_vote_id"] == votes[4] and lines[4]["unit_vote_id"] is None
    assert len(lines[2]["candidates"]) == 5 and lines[2]["candidates"][0]["item_id"] == items[TEXT_VOTES[2]]
    assert set(lines[2]["candidates"][0]) == {"item_id", "printed_number", "score", "lead"}
    assert lines[2]["printed_numbers"] == [s["numbers"][items[TEXT_VOTES[2]]]]
    assert lines[2]["candidates"][0]["printed_number"] == lines[2]["printed_numbers"][0]
    # The vote with no passage.
    (no_passage,) = [line for line in plan["lines"] if line["vote_id"] == s["no_passage"]]
    assert (no_passage["state"], no_passage["reason"], no_passage["index"]) == ("unlinked", "no_passage", None)
    assert all(set(line) == set(LINE_KEYS) for line in plan["lines"])


def test_the_plan_counts_each_year_and_the_whole(seeded):
    from docket.services.vote_passage_rematch import figures_line

    s = seeded
    plan = _plan(s)
    year = plan["years"]["2016"]
    assert (year["meetings"], year["read"], year["votes"], year["linked_before"], year["video"]) == (1, 1, 22, 2, 1)
    assert year["states"] == {"no_item_ruled": 1, "confirmed": 1, "contradicted": 1, "new_link": 6,
                              "suggestion": 7, "no_item_suggestion": 1, "unlinked": 5}
    assert year["new_link_by_method"] == {"consent_section": 1, "case_number": 1, "text": 4}
    assert {m: n for m, n in year["suggestion_by_method"].items() if n} == {"amount": 7}
    assert {r: n for r, n in year["unlinked_by_reason"].items() if n} == {"no_candidate": 1, "thin_text": 2,
                                                                          "no_passage": 1, "hidden_pair": 1}
    assert (year["contradicted_manual"], year["new_rows"], year["would_link"]) == (1, 74, 36.4)
    assert figures_line("year=2016", year) == (
        "year=2016 meetings=1 read=1 votes=22 linked_before=2 no_item_ruled=1 new_link=6 (consent_section=1 "
        "case_number=1 text=4) confirmed=1 contradicted=1 (manual=1) suggestion=7 (amount=7) no_item_suggestion=1 "
        "unlinked=5 (no_candidate=1 thin_text=2 no_passage=1 hidden_pair=1) video=1 held=0 would_link=36.4%")
    # 2017: the meeting with no item and the meeting with no cached text.
    later = plan["years"]["2017"]
    assert (later["meetings"], later["read"], later["votes"], later["would_link"]) == (2, 0, 3, 0.0)
    assert {r: n for r, n in later["unlinked_by_reason"].items() if n} == {"no_items": 2, "no_cached_text": 1}
    states = {m["clip"]: m["state"] for m in plan["meetings"]}
    assert states == {"980": "read", "9001": "no items", "9002": "no cached text"}
    assert plan["counts"]["votes"] == 25 and plan["counts"]["states"]["unlinked"] == 8
    assert plan["counts"]["would_link"] == 32.0 and list(plan["years"]) == ["2016", "2017"]


def test_a_held_clip_is_listed_and_given_no_vote(seeded):
    s = seeded
    plan = _plan(s, years=[2016], hold_clips=["980"])
    assert [(m["clip"], m["state"], m["votes"], m["writes"]) for m in plan["meetings"]] == [("980", "held", 22, [])]
    assert plan["lines"] == [] and plan["years"]["2016"]["held"] == 1 and plan["years"]["2016"]["votes"] == 0
    assert plan["counts"]["states"]["new_link"] == 0


def test_a_meeting_whose_passages_are_not_the_texts_is_listed_and_skipped(seeded):
    s = seeded
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET passage_start = passage_start + 1 WHERE id = %s", (s["votes"][2],))
    plan = _plan(s, clips=["980"])
    assert plan["meetings"][0]["state"] == "passages differ" and plan["meetings"][0]["writes"] == []
    states = {(line["state"], line["reason"]) for line in plan["lines"]}
    assert states == {("unlinked", "passages_differ"), ("no_item_ruled", "off_agenda")}
    (confirmed,) = [line for line in plan["lines"] if line["vote_id"] == s["votes"][CONFIRMED_VOTE]]
    assert confirmed["state"] == "unlinked" and len(confirmed["existing"]) == 1


def test_a_database_without_the_passage_columns_gives_every_vote_no_passage(seeded, monkeypatch):
    import docket.services.vote_passage_rematch as module

    monkeypatch.setattr(module, "_has_column", lambda cur, table, column: False)
    plan = _plan(seeded, years=[2016])
    assert {(line["state"], line["reason"]) for line in plan["lines"]} == {("unlinked", "no_passage"),
                                                                           ("no_item_ruled", "off_agenda")}
    assert plan["counts"]["votes"] == 22 and plan["counts"]["states"]["new_link"] == 0


def test_the_neighbours_are_the_items_of_the_units_on_either_side(seeded):
    s, items = seeded, seeded["items"]
    lines = _by_index(_plan(seeded, years=[2016]))
    # Vote 5 is of vote 4's unit; before it stands vote 3's link; after it the amounts' votes are suggestions, the
    # procedural vote has nothing and vote 11's pair is hidden, so the next unit with items is vote 12's new link.
    assert [n["item_id"] for n in lines[5]["neighbours"]["before"]] == [items[AMOUNT_VOTES[CONFIRMED_VOTE]]]
    assert [n["item_id"] for n in lines[5]["neighbours"]["after"]] == [items[TEXT_VOTES[12]]]
    assert lines[5]["neighbours"]["after"][0]["printed_number"] == s["numbers"][items[TEXT_VOTES[12]]]
    assert lines[CONSENT_VOTE]["neighbours"]["before"] == []
    assert [n["item_id"] for n in lines[1]["neighbours"]["before"]] == lines[CONSENT_VOTE]["item_ids"]


def test_an_unknown_city_raises(seeded):
    from docket.services.vote_passage_rematch import plan_rematch

    with pytest.raises(ValueError, match="no municipality"):
        plan_rematch("no_such_city", seeded["cache"])


# --- the queue ------------------------------------------------------------------------------------


def test_the_queue_lists_the_votes_left_in_the_line_shape_the_rulings_plan_reads(seeded, tmp_path):
    from docket.services.vote_passage_rematch import write_queue

    plan = _plan(seeded)
    paths = write_queue(plan, tmp_path / "queue")
    assert [p.name for p in paths] == ["queue-2016.jsonl", "queue-2017.jsonl"]
    lines = [json.loads(line) for line in paths[0].read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 14          # 7 suggestions, 1 no-item suggestion, 5 unlinked, 1 contradicted
    assert all(tuple(line) == LINE_KEYS for line in lines)
    assert {line["state"] for line in lines} == {"suggestion", "no_item_suggestion", "unlinked", "contradicted"}
    assert [line["index"] for line in lines if line["index"] is not None] == sorted(
        line["index"] for line in lines if line["index"] is not None)
    later = [json.loads(line) for line in paths[1].read_text(encoding="utf-8").splitlines()]
    assert len(later) == 3 and {line["reason"] for line in later} == {"no_items", "no_cached_text"}
    # Written over, not appended.
    write_queue(plan, tmp_path / "queue")
    assert len(paths[0].read_text(encoding="utf-8").splitlines()) == 14


# --- the apply ------------------------------------------------------------------------------------


def _links_of(vote_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute("""SELECT agenda_item_id, association_type, match_method, match_confidence, excerpt_context,
                              provisional, is_manual, is_active, deactivated_reason
                         FROM vote_agenda_items WHERE vote_id = %s ORDER BY agenda_item_id""", (vote_id,))
        return [dict(row) for row in cur.fetchall()]


def _link_count() -> int:
    with db_cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM vote_agenda_items")
        return cur.fetchone()["n"]


def test_the_apply_writes_the_new_links_skips_the_hidden_pair_and_has_nothing_to_do_the_second_time(seeded, tmp_path):
    from docket.services.vote_passage_rematch import apply_rematch

    s, votes, items = seeded, seeded["votes"], seeded["items"]
    plan = _plan(s, years=[2016])
    before = _link_count()
    result = apply_rematch(SLUG, plan, tmp_path / "save.json", expect=6)

    assert (result["outcome"], result["planned_votes"], result["planned_rows"]) == ("written", 6, 74)
    assert (result["written_rows"], result["written_votes"], result["hidden"], result["skipped"],
            result["refused"]) == (73, 6, 1, 0, 0)
    assert _link_count() == before + 73
    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert saved["slug"] == SLUG and len(saved["rows"]) == 73
    assert (votes[CONSENT_VOTE], items[FIRST_CONSENT_ITEM]) not in {(r["vote_id"], r["agenda_item_id"])
                                                                    for r in saved["rows"]}
    assert {row["match_method"] for row in saved["rows"]} == {"passage_consent_section", "passage_case_number",
                                                               "passage_text"}
    # A text link, with the stated columns.
    (link,) = _links_of(votes[2])
    assert link == {"agenda_item_id": items[TEXT_VOTES[2]], "association_type": "explicit",
                    "match_method": "passage_text", "match_confidence": pytest.approx(0.98),
                    "excerpt_context": link["excerpt_context"], "provisional": False, "is_manual": False,
                    "is_active": True, "deactivated_reason": None}
    assert link["excerpt_context"].startswith("text: 0.957 over 0.639; ") and len(link["excerpt_context"]) <= 500
    (case,) = _links_of(votes[CASE_VOTE])
    assert (case["match_method"], case["match_confidence"]) == ("passage_case_number", pytest.approx(0.99))
    consent = _links_of(votes[CONSENT_VOTE])
    assert len(consent) == 69 and sum(c["is_active"] for c in consent) == 68
    assert {(c["association_type"], c["match_method"]) for c in consent if c["is_active"]} == {
        ("consent_named", "passage_consent_section")}
    assert all(c["match_confidence"] == pytest.approx(0.97) for c in consent if c["is_active"])
    # The hidden pairs are left as they were: the consent vote's, and the vote whose only pair is hidden.
    (pulled,) = [c for c in consent if not c["is_active"]]
    assert (pulled["agenda_item_id"], pulled["deactivated_reason"], pulled["match_method"]) == (
        items[FIRST_CONSENT_ITEM], "consent_pulled", "consent_block_default")
    (hidden,) = _links_of(votes[HIDDEN_VOTE])
    assert (hidden["is_active"], hidden["deactivated_reason"], hidden["match_method"]) == (False, "number_ruling",
                                                                                           "text_similarity")
    # Nothing else was touched: the suggestions, the ruled vote, the confirmed and contradicted links.
    assert _links_of(votes[5]) == [] and _links_of(votes[RULED_VOTE]) == []
    assert len(_links_of(votes[CONFIRMED_VOTE])) == 1 and len(_links_of(votes[CONTRADICTED_VOTE])) == 1
    # The second run, on the same plan: every planned vote has an active link now.
    again = apply_rematch(SLUG, plan, tmp_path / "save-2.json", expect=6)
    assert (again["outcome"], again["written_rows"], again["skipped"], again["save_path"]) == (
        "nothing to do", 0, 6, None)
    assert not (tmp_path / "save-2.json").exists() and _link_count() == before + 73
    # And a fresh plan finds them confirmed, and nothing to do whatever `expect` says.
    after = _plan(s, years=[2016])
    assert after["counts"]["states"]["new_link"] == 0 and after["counts"]["states"]["confirmed"] == 7
    assert after["counts"]["linked_before"] == 8 and after["counts"]["would_link"] == 36.4
    assert apply_rematch(SLUG, after, tmp_path / "save-3.json", expect=6)["outcome"] == "nothing to do"
    assert not (tmp_path / "save-3.json").exists()


def test_the_apply_refuses_a_wrong_expect_and_an_existing_save_file(seeded, tmp_path):
    from docket.services.heading_links import Refused
    from docket.services.vote_passage_rematch import apply_rematch

    plan = _plan(seeded, years=[2016])
    before = _link_count()
    with pytest.raises(Refused, match="--expect 5 where the plan has new_link=6"):
        apply_rematch(SLUG, plan, tmp_path / "save.json", expect=5)
    assert not (tmp_path / "save.json").exists()
    (tmp_path / "exists.json").write_text("{}")
    with pytest.raises(FileExistsError, match="is not written over"):
        apply_rematch(SLUG, plan, tmp_path / "exists.json", expect=6)
    assert (tmp_path / "exists.json").read_text() == "{}" and _link_count() == before


def test_the_apply_skips_a_vote_that_was_linked_or_ruled_after_the_plan(seeded, tmp_path):
    from docket.services.vote_passage_rematch import apply_rematch

    s, votes, items = seeded, seeded["votes"], seeded["items"]
    plan = _plan(s, years=[2016])
    with db_cursor() as cur:
        _link(cur, votes[12], items[TEXT_VOTES[14]])
        cur.execute("UPDATE votes SET no_item_reason = 'procedural' WHERE id = %s", (votes[14],))
    result = apply_rematch(SLUG, plan, tmp_path / "save.json", expect=6)
    assert (result["outcome"], result["written_rows"], result["written_votes"], result["hidden"],
            result["skipped"]) == ("written", 71, 4, 1, 2)
    assert len(_links_of(votes[12])) == 1 and _links_of(votes[14]) == []
    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert len(saved["rows"]) == 71 and votes[12] not in {row["vote_id"] for row in saved["rows"]}


def test_a_meeting_whose_rows_do_not_all_insert_is_rolled_back_and_refused(seeded, tmp_path):
    from docket.services.vote_passage_rematch import apply_rematch

    s, votes = seeded, seeded["votes"]
    plan = _plan(s, years=[2016])
    with db_cursor() as cur:
        cur.execute("SELECT id FROM agenda_items WHERE meeting_id = %s", (s["no_text_meeting"],))
        other_item = cur.fetchone()["id"]
    (case,) = [w for w in plan["meetings"][0]["writes"] if w["vote_id"] == votes[CASE_VOTE]]
    case["item_ids"] = [other_item]       # an item of another meeting: the statement writes no row for it
    before = _link_count()
    result = apply_rematch(SLUG, plan, tmp_path / "save.json", expect=6)
    assert (result["outcome"], result["refused"], result["written_rows"], result["save_path"]) == ("refused", 1, 0, None)
    assert result["meetings"][0]["outcome"] == ("refused: clip 980: 72 rows would be written where 73 were planned "
                                               "(1 hidden pairs left alone); the meeting is rolled back")
    assert _link_count() == before and not (tmp_path / "save.json").exists()
    assert _links_of(votes[2]) == []      # the text link of the same meeting was rolled back with it


# --- the script -----------------------------------------------------------------------------------


def _main():
    from scripts.rematch_vote_passages import main

    return main


def test_the_script_prints_the_year_lines_and_writes_the_files(seeded, tmp_path, capsys):
    s = seeded
    code = _main()(["--city", SLUG, "--cache", str(s["cache"]), "--year", "2016", "--year", "2017",
                    "--out", str(tmp_path / "plan.json"), "--queue", str(tmp_path / "queue"),
                    "--figures", str(tmp_path / "figures.txt")])
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out[0].startswith("year=2016 meetings=1 read=1 votes=22 linked_before=2 no_item_ruled=1 new_link=6 (")
    assert out[1].startswith("year=2017 meetings=2 read=0 votes=3 ")
    assert out[2].startswith("total meetings=3 read=1 votes=25 ") and out[2].endswith("would_link=32.0%")
    assert out[3:] == [f"plan: {tmp_path / 'plan.json'}", f"queue: 2 files in {tmp_path / 'queue'} (17 lines)",
                       f"figures: {tmp_path / 'figures.txt'}", "nothing written"]
    plan = json.loads((tmp_path / "plan.json").read_text(encoding="utf-8"))
    assert plan["slug"] == SLUG and len(plan["lines"]) == 25
    assert (tmp_path / "figures.txt").read_text(encoding="utf-8").splitlines() == out[:3]
    assert sorted(p.name for p in (tmp_path / "queue").iterdir()) == ["queue-2016.jsonl", "queue-2017.jsonl"]
    assert _link_count() == SEEDED_LINKS


def test_the_script_holds_clips_refuses_a_wrong_expect_applies_and_then_has_nothing_to_do(seeded, tmp_path, capsys):
    s = seeded
    hold = tmp_path / "hold.txt"
    hold.write_text("# the twins\n980\n", encoding="utf-8")
    base = ["--city", SLUG, "--cache", str(s["cache"]), "--year", "2016"]
    assert _main()([*base, "--hold-clips", str(hold)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("year=2016 meetings=1 read=0 votes=0 ") and " held=1 " in out[0]

    before = _link_count()
    assert _main()([*base, "--apply", "--save", str(tmp_path / "save.json"), "--expect", "5"]) == 3
    out = capsys.readouterr().out.splitlines()
    assert out[-1] == "refused: --expect 5 where the plan has new_link=6; nothing written"
    assert not (tmp_path / "save.json").exists() and _link_count() == before

    # The dry run's plan, saved, is what the apply writes.
    assert _main()([*base, "--out", str(tmp_path / "plan.json")]) == 0
    capsys.readouterr()
    plan_args = ["--city", SLUG, "--plan", str(tmp_path / "plan.json"), "--apply", "--expect", "6"]
    assert _main()([*plan_args, "--save", str(tmp_path / "save.json")]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("year=2016 ") and out[-1] == (
        f"written=73 votes=6 hidden=1 skipped=0 refused=0 saved={tmp_path / 'save.json'}")
    assert _link_count() == before + 73

    # The second time, from the same plan file and from a fresh dry run: nothing to do, the same `--expect`.
    assert _main()([*plan_args, "--save", str(tmp_path / "save-2.json")]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "nothing to do" and not (tmp_path / "save-2.json").exists()
    assert _main()([*base, "--apply", "--save", str(tmp_path / "save-3.json"), "--expect", "6"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[-1] == "nothing to do" and not (tmp_path / "save-3.json").exists()
    assert "new_link=0 (consent_section=0 case_number=0 text=0) confirmed=7 " in out[0]
    assert _link_count() == before + 73


def test_the_script_exits_2_for_a_bad_argument_and_1_for_an_unknown_city(seeded, tmp_path, capsys):
    s = seeded
    assert _main()(["--city", SLUG, "--cache", str(s["cache"]), "--apply"]) == 2
    assert _main()(["--city", SLUG, "--cache", str(s["cache"]), "--expect", "3"]) == 2
    assert _main()(["--city", SLUG, "--cache", str(tmp_path / "missing")]) == 2
    assert _main()(["--city", SLUG, "--cache", str(s["cache"]), "--hold-clips", str(tmp_path / "missing.txt")]) == 2
    assert _main()(["--city", SLUG, "--plan", str(tmp_path / "missing.json"), "--apply", "--save",
                    str(tmp_path / "s.json"), "--expect", "0"]) == 2
    (tmp_path / "exists.json").write_text("{}")
    assert _main()(["--city", SLUG, "--cache", str(s["cache"]), "--year", "2016", "--apply", "--save",
                    str(tmp_path / "exists.json"), "--expect", "6"]) == 2
    assert _main()(["--city", "no_such_city", "--cache", str(s["cache"])]) == 1
    assert _link_count() == SEEDED_LINKS
