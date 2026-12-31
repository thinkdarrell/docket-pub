"""docket.services.vote_number_recovery: a vote's number read from the minutes themselves.

The correction of stored votes (`docket.services.vote_numbers`) reads the
excerpt stored with a vote, which begins 1,500 characters before the tally; a
heading further back is not in it. The recovery reads the whole minutes text
from a cache directory, finds the stored vote in it by its excerpt, and takes
the number of the one heading its passage holds (plan
`birmingham-votes-carry-printed-numbers`, M1 and M6).

Every row here is stored under a city of this file's own and deleted after.
The minutes texts are built here and written to a temporary cache directory;
no test makes a network request (the adapter is replaced by an object that
records its calls). The service's names are imported inside each test, so the
file collects before the service exists. Runs in the services tier
(DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import date

import psycopg2.extensions
import pytest

from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_resolution_extractor import own_number, tally_count
from docket.db import db, db_cursor

SLUG = "test_vote_number_recovery"
OTHER_SLUG = "test_vote_number_recovery_other"
CLIP = "9001"


def _body(subject: str, lines: int = 26) -> str:
    """At least 1,700 characters of ordinary sentences on lines of ordinary length."""
    text = "".join(
        f"Section {i}. The Mayor is authorized to execute the {subject} agreement as presented.\n"
        for i in range(1, lines + 1)
    )
    assert len(text) >= 1700
    return text


FIRST = (
    "RESOLUTION NO. 1969-25\n"
    "that the Mayor is authorized to execute an agreement.\n"
    "Ayes: Alexander, Tate, Woods\n"
    "Nays: None\n"
)
SECOND = (
    "RESOLUTION NO. 1970-25\n"
    + _body("paving")
    + "that Resolution No. 970-25, adopted by the Council on June 17, 2025, be amended\n"
    + "Ayes: Alexander, Smitherman, Williams\n"
    + "Nays: None\n"
)
THIRD = (
    _body("drainage")
    + "a motion to carry out what Resolution No. 55-25 directed, which motion prevailed\n"
    + "Ayes: Abbott, Tate, Williams\n"
    + "Nays: None\n"
)
MINUTES = FIRST + SECOND + THIRD

BARE = "a motion to suspend the rules\nAyes: Alexander, Tate, Woods\nNays: None"


# --- rows ---------------------------------------------------------------------


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter',
                   '{"base_url": "http://city.invalid", "view_id": 1, "delay": 0.5}'::jsonb, FALSE)
           ON CONFLICT (slug) DO UPDATE SET active = FALSE RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, clip: str, *, on=date(2025, 12, 2), minutes_url="default") -> int:
    if minutes_url == "default":
        minutes_url = f"http://city.invalid/minutes/{clip}"
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                 source_url, minutes_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
        (city_id, clip, on, minutes_url),
    )
    return cur.fetchone()["id"]


def _vote(cur, meeting_id: int, external_id, raw_text, *, number=None,
          source="minutes_text", reader=None, match_context=None) -> int:
    cur.execute(
        """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                              needs_review, resolution_number, raw_text, minutes_reader, video_timestamp,
                              match_context)
           VALUES (%s, %s, %s, 'passed', 3, 0, 0, 'high', FALSE, %s, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, external_id, source, number, raw_text, reader,
         10.0 if source == "video_ocr" else None, match_context),
    )
    return cur.fetchone()["id"]


def _item(cur, meeting_id: int, number: str, title: str) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, is_consent)
           VALUES (%s, %s, %s, %s, FALSE) RETURNING id""",
        (meeting_id, f"x-{number}", number, title),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id: int, item_id: int) -> None:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional, is_active)
           VALUES (%s, %s, 'explicit', 'text_similarity', 0.9, FALSE, TRUE)""",
        (vote_id, item_id),
    )


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug IN (%s, %s))",
            (SLUG, OTHER_SLUG),
        )
        cur.execute(
            "DELETE FROM council_members WHERE municipality_id IN "
            "(SELECT id FROM municipalities WHERE slug IN (%s, %s))",
            (SLUG, OTHER_SLUG),
        )
        cur.execute("DELETE FROM municipalities WHERE slug IN (%s, %s)", (SLUG, OTHER_SLUG))


def _update(sql: str, params: tuple) -> None:
    with db_cursor() as cur:
        cur.execute(sql, params)


def _as_pdf_rows(meeting_id: int, *, but: tuple[int, ...] = ()) -> None:
    """Give each row of the meeting its title as its description, the shape of a row from the
    agenda PDF. `_item` seeds no description, and a row with no leading marker and no description
    is a heading, which the matcher links nothing to and the listing's `next match` (the matcher's
    own tiers) never names; a test that runs the matcher on the rows, or reads a `next match`,
    calls this first. `but` names rows left as they are, for a test that pins a row's stored
    description as empty."""
    _update("UPDATE agenda_items SET description = title WHERE meeting_id = %s AND NOT (id = ANY(%s))",
            (meeting_id, list(but)))


def _number(vote_id: int):
    with db_cursor() as cur:
        cur.execute("SELECT resolution_number FROM votes WHERE id = %s", (vote_id,))
        return cur.fetchone()["resolution_number"]


def _votes_checksum() -> str:
    with db_cursor() as cur:
        cur.execute("SELECT md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) AS h FROM votes v")
        return cur.fetchone()["h"]


@pytest.fixture
def seeded(tmp_path):
    """One meeting whose three votes are stored as ingest would have stored them, all NULL.

    The minutes text is in the cache directory. The first vote's stored text
    shows its heading; the second's heading lies before its stored text; the
    third's passage has no heading.
    """
    parsed = parse_minutes(MINUTES).votes
    # The fixture's own premises.
    assert len(parsed) == 3
    assert own_number(parsed[0].raw_text) == "1969-25"
    for vote in parsed[1:]:
        assert tally_count(vote.raw_text) == 1
        assert own_number(vote.raw_text) is None
    assert parsed[1].resolution_number == "1970-25"
    assert parsed[2].resolution_number is None

    _delete_cities()
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / f"minutes-{CLIP}.txt").write_bytes(MINUTES.encode("utf-8"))
    s: dict = {"cache": cache, "raw": [v.raw_text for v in parsed]}
    with db_cursor() as cur:
        s["city_id"] = _city(cur, SLUG)
        s["meeting_id"] = _meeting(cur, s["city_id"], CLIP)
        for key, i in (("first", 0), ("second", 1), ("third", 2)):
            s[key] = _vote(cur, s["meeting_id"], f"{CLIP}-vote-{i + 1}", parsed[i].raw_text)
        s["other_city_id"] = _city(cur, OTHER_SLUG)
    yield s
    _delete_cities()


def _old_file(tmp_path, lines: list[str]):
    path = tmp_path / "vote-numbers.txt"
    path.write_text("city=x votes read=3\nunchanged=0\n" + "\n".join(lines) + "\n")
    return path


def _by_id(plan: dict) -> dict:
    return {v["id"]: v for v in plan["votes"]}


def _script_main():
    from scripts.recover_vote_numbers import main

    return main


# --- the plan -----------------------------------------------------------------


def test_a_heading_before_the_stored_window_is_recovered_from_the_minutes(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    plan = plan_recovery(SLUG, seeded["cache"])
    assert plan["slug"] == SLUG
    vote = _by_id(plan)[seeded["second"]]
    assert vote["outcome"] == "recovered"
    assert vote["number"] == "1970-25"
    assert vote["old"] is None
    assert vote["clip"] == CLIP
    assert vote["meeting_date"] == date(2025, 12, 2)
    # The passage a person reads begins at the heading and ends before the tally.
    assert vote["passage_head"].lstrip().startswith("RESOLUTION NO. 1970-25")
    assert len(vote["passage_head"]) == 800 and len(vote["passage_tail"]) == 800
    assert vote["passage_tail"].rstrip().endswith("June 17, 2025, be amended")
    assert "Ayes:" not in vote["passage_head"] + vote["passage_tail"]


def test_a_passage_with_no_heading_stays_null(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    plan = plan_recovery(SLUG, seeded["cache"])
    vote = _by_id(plan)[seeded["third"]]
    assert vote["outcome"] == "no heading in the passage"
    assert vote["number"] is None
    assert plan["counts"]["no_heading"] == 1
    assert apply_recovery(SLUG, plan) == 1
    assert _number(seeded["third"]) is None
    assert _number(seeded["second"]) == "1970-25"


def test_the_first_vote_is_not_a_candidate_when_its_window_shows_its_heading(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    plan = plan_recovery(SLUG, seeded["cache"])
    assert [v["id"] for v in plan["votes"]] == [seeded["second"], seeded["third"]]
    assert plan["counts"]["candidates"] == 2
    assert plan["counts"]["meetings"] == 1
    apply_recovery(SLUG, plan)
    # It is the correction's to set, not the recovery's.
    assert _number(seeded["first"]) is None


def test_a_vote_that_holds_a_number_is_not_a_candidate(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    _update("UPDATE votes SET resolution_number = '8-25' WHERE id = %s", (seeded["second"],))
    assert [v["id"] for v in plan_recovery(SLUG, seeded["cache"])["votes"]] == [seeded["third"]]


def test_a_vote_with_a_tally_before_its_own_in_its_window_is_not_a_candidate(seeded):
    """Its whole passage is in the stored text, so NULL stands and the minutes are not read for it."""
    from docket.services.vote_number_recovery import plan_recovery

    with db_cursor() as cur:
        _vote(cur, seeded["meeting_id"], f"{CLIP}-vote-7", FIRST + BARE)
    assert [v["id"] for v in plan_recovery(SLUG, seeded["cache"])["votes"]] == [seeded["second"], seeded["third"]]


def test_a_vote_is_found_by_its_excerpt_when_its_position_names_another(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    _update("UPDATE votes SET external_id = %s WHERE id = %s", (f"{CLIP}-vote-9", seeded["third"]))
    _update("UPDATE votes SET external_id = %s WHERE id = %s", (f"{CLIP}-vote-3", seeded["second"]))
    votes = _by_id(plan_recovery(SLUG, seeded["cache"]))
    assert (votes[seeded["second"]]["outcome"], votes[seeded["second"]]["number"]) == ("recovered", "1970-25")
    # A position past the last parsed vote is no match either, and the excerpt still finds it.
    assert votes[seeded["third"]]["outcome"] == "no heading in the passage"


def test_a_vote_with_no_position_in_its_id_is_found_by_its_excerpt(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    _update("UPDATE votes SET external_id = NULL WHERE id = %s", (seeded["second"],))
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[seeded["second"]]
    assert (vote["outcome"], vote["number"]) == ("recovered", "1970-25")


def test_an_excerpt_two_votes_share_is_found_only_by_its_position(seeded, tmp_path):
    """Three repeats of one motion: the first two parsed votes have the same excerpt."""
    from docket.services.vote_number_recovery import plan_recovery

    block = "RESOLUTION NO. 12-25\n" + _body("lighting") + "Ayes: Alexander, Tate, Woods\nNays: None\n"
    text = block * 3
    parsed = parse_minutes(text).votes
    assert parsed[0].raw_text == parsed[1].raw_text != parsed[2].raw_text
    assert own_number(parsed[0].raw_text) is None and parsed[1].resolution_number == "12-25"
    (seeded["cache"] / "minutes-9010.txt").write_bytes(text.encode("utf-8"))
    with db_cursor() as cur:
        mid = _meeting(cur, seeded["city_id"], "9010")
        by_position = _vote(cur, mid, "9010-vote-2", parsed[0].raw_text)
        elsewhere = _vote(cur, mid, "9010-vote-3", parsed[0].raw_text)
    votes = _by_id(plan_recovery(SLUG, seeded["cache"]))
    assert (votes[by_position]["outcome"], votes[by_position]["number"]) == ("recovered", "12-25")
    assert votes[elsewhere]["outcome"] == "vote not found in the text"
    assert votes[elsewhere]["number"] is None


def test_an_excerpt_that_differs_only_in_whitespace_is_found(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    spaced = seeded["raw"][1].replace("\n", "\r\n").replace(" is ", "  is ", 1)
    assert spaced != seeded["raw"][1]
    _update("UPDATE votes SET raw_text = %s WHERE id = %s", (spaced, seeded["second"]))
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[seeded["second"]]
    assert (vote["outcome"], vote["number"]) == ("recovered", "1970-25")

    # And by its excerpt alone, when the position names another vote.
    _update("UPDATE votes SET external_id = %s WHERE id = %s", (f"{CLIP}-vote-1", seeded["second"]))
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[seeded["second"]]
    assert (vote["outcome"], vote["number"]) == ("recovered", "1970-25")


def test_a_vote_whose_excerpt_is_not_in_the_minutes_is_not_found(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    altered = seeded["raw"][1].replace("paving", "repaving", 1)
    assert altered != seeded["raw"][1]
    _update("UPDATE votes SET raw_text = %s WHERE id = %s", (altered, seeded["second"]))
    plan = plan_recovery(SLUG, seeded["cache"])
    vote = _by_id(plan)[seeded["second"]]
    assert vote["outcome"] == "vote not found in the text"
    assert vote["number"] is None
    assert plan["counts"]["not_found"] == 1 and plan["counts"]["recovered"] == 0
    assert apply_recovery(SLUG, plan) == 0
    assert _number(seeded["second"]) is None


def test_minutes_not_fetched_skipped_and_without_a_link_are_told_apart(seeded, capsys):
    from docket.services.vote_number_recovery import SKIP_NO_TEXT, apply_recovery, plan_recovery

    cache = seeded["cache"]
    with db_cursor() as cur:
        not_fetched = _vote(cur, _meeting(cur, seeded["city_id"], "9003"), "9003-vote-1", BARE)
        not_read = _vote(cur, _meeting(cur, seeded["city_id"], "9004"), "9004-vote-1", BARE)
        no_link = _vote(cur, _meeting(cur, seeded["city_id"], "9005", minutes_url=None), "9005-vote-1", BARE)
    (cache / "minutes-9004.skip").write_text(SKIP_NO_TEXT + "\n")
    (cache / "minutes-9005.skip").write_text("no minutes link\n")

    plan = plan_recovery(SLUG, cache)
    votes = _by_id(plan)
    assert votes[not_fetched]["outcome"] == "minutes not fetched"
    assert votes[not_read]["outcome"] == "minutes not read"
    assert votes[no_link]["outcome"] == "no minutes link"
    counts = plan["counts"]
    assert (counts["not_fetched"], counts["not_read"], counts["no_minutes_link"]) == (1, 1, 1)
    assert counts["candidates"] == 5 and counts["meetings"] == 4
    assert apply_recovery(SLUG, plan) == 1
    assert {_number(v) for v in (not_fetched, not_read, no_link)} == {None}

    saved = cache / "passages.jsonl"
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(cache), "--passages", str(saved)]) == 0
    out = capsys.readouterr().out
    # A passage is saved only for a vote that was found in the minutes (the second holds its number by now).
    assert [json.loads(row)["id"] for row in saved.read_text().splitlines()] == [seeded["third"]]
    assert "\nminutes not read=1\nno minutes link=1\nminutes not fetched=1\n" in out
    assert f"vote {not_fetched} 2025-12-02 clip 9003: minutes not fetched\n" in out
    assert f"vote {not_read} 2025-12-02 clip 9004: minutes not read\n" in out
    assert f"vote {no_link} 2025-12-02 clip 9005: no minutes link\n" in out


def test_a_skip_file_outranks_a_text_left_beside_it(seeded):
    from docket.services.vote_number_recovery import SKIP_NO_TEXT, plan_recovery

    (seeded["cache"] / f"minutes-{CLIP}.skip").write_text(SKIP_NO_TEXT + "\n")
    assert {v["outcome"] for v in plan_recovery(SLUG, seeded["cache"])["votes"]} == {"minutes not read"}


def test_the_old_numbers_file_limits_the_candidates_and_supplies_the_old_number(seeded, tmp_path, capsys):
    from docket.services.vote_number_recovery import plan_recovery, read_old_numbers

    path = _old_file(tmp_path, [
        f"vote {seeded['second']}  970-25 -> NULL",
        f"vote {seeded['first']}  5-25 -> 1969-25",
        "vote 999999  1-25 -> NULL",
        f"link not found again: vote {seeded['first']} item 41",
        "link not found again: vote 999999 item 42",
    ])
    old = read_old_numbers(path)
    assert old["numbers"] == {seeded["second"]: "970-25", 999999: "1-25"}
    assert old["all_numbers"][seeded["first"]] == ("5-25", "1969-25")
    assert old["all_numbers"][seeded["second"]] == ("970-25", None)
    assert old["links"] == [(seeded["first"], 41), (999999, 42)]

    plan = plan_recovery(SLUG, seeded["cache"], old)
    assert [v["id"] for v in plan["votes"]] == [seeded["second"]]
    assert plan["votes"][0]["old"] == "970-25"
    counts = plan["counts"]
    assert counts["candidates"] == 1
    assert counts["not_in_old_numbers_file"] == 1
    assert (counts["recovered"], counts["recovered_same_as_old"],
            counts["recovered_differs_from_old"], counts["recovered_no_old"]) == (1, 0, 1, 0)

    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"]),
                           "--old-numbers", str(path)]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"city={SLUG} candidates=1 not in the old-numbers file=1\nmeetings=1\n")
    assert "recovered=1 (same as the old number=0, differs from the old number=1, no old number=0)\n" in out
    assert f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25 (old 970-25)\n" in out
    assert f"vote {seeded['third']} " not in out


def test_a_recovered_number_that_is_the_old_number_is_counted_as_the_same(seeded, tmp_path):
    from docket.services.vote_number_recovery import plan_recovery, read_old_numbers

    old = read_old_numbers(_old_file(tmp_path, [f"vote {seeded['second']}  1970-25 -> NULL"]))
    counts = plan_recovery(SLUG, seeded["cache"], old)["counts"]
    assert (counts["recovered"], counts["recovered_same_as_old"],
            counts["recovered_differs_from_old"], counts["recovered_no_old"]) == (1, 1, 0, 0)


def test_without_an_old_numbers_file_every_candidate_is_read(seeded, capsys):
    from docket.services.vote_number_recovery import plan_recovery

    counts = plan_recovery(SLUG, seeded["cache"])["counts"]
    assert counts["not_in_old_numbers_file"] == 0
    assert (counts["recovered"], counts["recovered_no_old"]) == (1, 1)
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"])]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"city={SLUG} candidates=2\nmeetings=1\n")
    assert "recovered=1 (same as the old number=0, differs from the old number=0, no old number=1)\n" in out
    assert f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25\n" in out
    assert f"vote {seeded['third']} 2025-12-02 clip {CLIP}: no heading in the passage\n" in out


def test_the_old_numbers_line_is_printed_for_a_vote_with_no_heading(seeded, tmp_path, capsys):
    from docket.services.vote_number_recovery import plan_recovery, read_old_numbers

    path = _old_file(tmp_path, [f"vote {seeded['third']}  55-25 -> NULL"])
    vote = plan_recovery(SLUG, seeded["cache"], read_old_numbers(path))["votes"][0]
    line = "a motion to carry out what Resolution No. 55-25 directed, which motion prevailed"
    assert (vote["outcome"], vote["old"], vote["old_line"]) == ("no heading in the passage", "55-25", line)
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"]),
                           "--old-numbers", str(path)]) == 0
    out = capsys.readouterr().out
    assert (f"vote {seeded['third']} 2025-12-02 clip {CLIP}: no heading in the passage "
            f"(old 55-25; its line: {line})\n") in out

    # An old number the passage does not hold.
    path = _old_file(tmp_path, [f"vote {seeded['third']}  77-25 -> NULL"])
    vote = plan_recovery(SLUG, seeded["cache"], read_old_numbers(path))["votes"][0]
    assert vote["old_line"] is None
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"]),
                           "--old-numbers", str(path)]) == 0
    out = capsys.readouterr().out
    assert (f"vote {seeded['third']} 2025-12-02 clip {CLIP}: no heading in the passage "
            "(old 77-25; not in the passage)\n") in out


def test_the_old_numbers_line_is_the_last_that_holds_it_and_is_cut_at_160(seeded, tmp_path):
    from docket.services.vote_number_recovery import plan_recovery, read_old_numbers

    long_line = "  whereas Resolution No. 55-25 " + "was adopted and " * 12 + "stands"
    assert len(long_line.strip()) > 160
    text = (FIRST + _body("drainage") + "first, Resolution No. 55-25 is cited here\n" + long_line + "\n"
            + "and the motion prevailed\nAyes: Abbott, Tate, Williams\nNays: None\n")
    parsed = parse_minutes(text).votes
    assert tally_count(parsed[1].raw_text) == 1 and parsed[1].resolution_number is None
    (seeded["cache"] / "minutes-9011.txt").write_bytes(text.encode("utf-8"))
    with db_cursor() as cur:
        vote_id = _vote(cur, _meeting(cur, seeded["city_id"], "9011"), "9011-vote-2", parsed[1].raw_text)
    old = read_old_numbers(_old_file(tmp_path, [f"vote {vote_id}  55-25 -> NULL"]))
    vote = plan_recovery(SLUG, seeded["cache"], old)["votes"][0]
    assert vote["old_line"] == long_line.strip()[:160]


def test_a_passage_shorter_than_1600_is_the_head_and_the_tail_is_empty(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    filler = "x" * 1500 + "\n"
    text = FIRST + "RESOLUTION NO. 31-25\n" + filler + "a short motion\nAyes: Abbott, Tate, Williams\nNays: None\n"
    parsed = parse_minutes(text).votes
    # The window begins inside the filler line, after the first tally and the heading.
    assert tally_count(parsed[1].raw_text) == 1 and own_number(parsed[1].raw_text) is None
    (seeded["cache"] / "minutes-9013.txt").write_bytes(text.encode("utf-8"))
    with db_cursor() as cur:
        vote_id = _vote(cur, _meeting(cur, seeded["city_id"], "9013"), "9013-vote-2", parsed[1].raw_text)
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[vote_id]
    assert (vote["outcome"], vote["number"]) == ("recovered", "31-25")
    assert vote["passage_head"] == "\nRESOLUTION NO. 31-25\n" + filler + "a short motion\n"
    assert vote["passage_tail"] == ""


def test_plan_writes_nothing(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    before = _votes_checksum()
    assert plan_recovery(SLUG, seeded["cache"])["counts"]["recovered"] == 1
    assert _votes_checksum() == before


def test_plan_of_an_unknown_city_is_refused(seeded, capsys):
    from docket.services.vote_number_recovery import plan_recovery

    with pytest.raises(ValueError, match="no_such_city"):
        plan_recovery("no_such_city", seeded["cache"])
    for command in ("dry-run", "apply", "fetch"):
        assert _script_main()([command, "--city", "no_such_city", "--cache", str(seeded["cache"])]) == 2
        assert "no_such_city" in capsys.readouterr().err


# --- the apply ----------------------------------------------------------------


class _Recording(psycopg2.extensions.cursor):
    statements: list[str] = []

    def execute(self, query, vars=None):
        _Recording.statements.append(query if isinstance(query, str) else query.decode())
        return super().execute(query, vars)


def test_apply_is_one_statement_guarded_on_null(seeded, monkeypatch):
    from docket.services import vote_number_recovery as recovery

    text = "RESOLUTION NO. 44-25\n" + _body("sewer") + "Ayes: Alexander, Tate, Woods\nNays: None\n"
    parsed = parse_minutes(text).votes
    (seeded["cache"] / "minutes-9014.txt").write_bytes(text.encode("utf-8"))
    with db_cursor() as cur:
        another = _vote(cur, _meeting(cur, seeded["city_id"], "9014"), "9014-vote-1", parsed[0].raw_text)
    plan = recovery.plan_recovery(SLUG, seeded["cache"])
    assert plan["counts"]["recovered"] == 2
    # Another hand numbers the second vote after the plan was made.
    _update("UPDATE votes SET resolution_number = '8-25' WHERE id = %s", (seeded["second"],))

    @contextmanager
    def recording_db():
        with db() as conn:
            conn.cursor_factory = _Recording
            yield conn

    _Recording.statements = []
    monkeypatch.setattr(recovery, "db", recording_db)
    assert recovery.apply_recovery(SLUG, plan) == 1
    assert len(_Recording.statements) == 1
    statement = " ".join(_Recording.statements[0].split())
    assert statement.startswith("UPDATE votes v SET resolution_number = x.new FROM (VALUES ")
    assert "v.resolution_number IS NULL" in statement
    assert _number(seeded["second"]) == "8-25"
    assert _number(another) == "44-25"


def test_apply_writes_no_link_and_no_other_vote(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    with db_cursor() as cur:
        item = _item(cur, seeded["meeting_id"], "1", "A Resolution about paving")
        _link(cur, seeded["first"], item)
        cur.execute("SELECT md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) AS h FROM vote_agenda_items v")
        links_before = cur.fetchone()["h"]
    assert apply_recovery(SLUG, plan_recovery(SLUG, seeded["cache"])) == 1
    with db_cursor() as cur:
        cur.execute("SELECT md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) AS h FROM vote_agenda_items v")
        assert cur.fetchone()["h"] == links_before
    assert (_number(seeded["first"]), _number(seeded["second"]), _number(seeded["third"])) == (None, "1970-25", None)


def test_second_apply_changes_nothing(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    plan = plan_recovery(SLUG, seeded["cache"])
    assert apply_recovery(SLUG, plan) == 1
    assert apply_recovery(SLUG, plan) == 0
    # A plan made now no longer lists the recovered vote, and applying it writes nothing.
    again = plan_recovery(SLUG, seeded["cache"])
    assert [v["id"] for v in again["votes"]] == [seeded["third"]]
    assert apply_recovery(SLUG, again) == 0
    assert _number(seeded["second"]) == "1970-25"


def test_apply_refuses_a_plan_made_for_another_city(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    plan = plan_recovery(SLUG, seeded["cache"])
    with pytest.raises(ValueError):
        apply_recovery(OTHER_SLUG, plan)
    assert _number(seeded["second"]) is None


def test_a_reader_vote_and_a_video_vote_are_never_candidates(seeded):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    raw = seeded["raw"][1]
    with db_cursor() as cur:
        reader = _vote(cur, seeded["meeting_id"], "r-1", raw, reader="mobile")
        video = _vote(cur, seeded["meeting_id"], "v-1", raw, source="video_ocr")
        other_meeting = _meeting(cur, seeded["other_city_id"], CLIP)
        other_city = _vote(cur, other_meeting, f"{CLIP}-vote-2", raw)
    plan = plan_recovery(SLUG, seeded["cache"])
    assert [v["id"] for v in plan["votes"]] == [seeded["second"], seeded["third"]]

    # A plan that names them, by a hand edit, writes none of them.
    forged = {"slug": SLUG, "votes": [
        {"id": vote_id, "outcome": "recovered", "number": "1970-25"} for vote_id in (reader, video, other_city)
    ]}
    assert apply_recovery(SLUG, forged) == 0
    assert {_number(v) for v in (reader, video, other_city)} == {None}


def test_apply_writes_only_the_recovered_outcome(seeded):
    """A plan entry with another outcome is not written, whatever number a hand put on it."""
    from docket.services.vote_number_recovery import apply_recovery

    forged = {"slug": SLUG, "votes": [
        {"id": seeded["third"], "outcome": "no heading in the passage", "number": "55-25"},
    ]}
    assert apply_recovery(SLUG, forged) == 0
    assert _number(seeded["third"]) is None


# --- the number tier ----------------------------------------------------------


def test_the_number_tier_would_newly_link_is_printed(seeded, capsys):
    from docket.services.vote_number_recovery import plan_recovery

    with db_cursor() as cur:
        item = _item(cur, seeded["meeting_id"], "4", "A Resolution amending Resolution No. 1970-25")
    plan = plan_recovery(SLUG, seeded["cache"])
    assert _by_id(plan)[seeded["second"]]["would_link_item"] == item
    assert _by_id(plan)[seeded["third"]]["would_link_item"] is None
    assert plan["counts"]["would_link"] == 1
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"])]) == 0
    out = capsys.readouterr().out
    assert "\nunlinked votes the number tier would newly link=1\n" in out
    assert f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25 -> would link item {item}\n" in out


def test_the_number_tier_is_not_asked_about_a_vote_that_has_an_active_link(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    with db_cursor() as cur:
        _item(cur, seeded["meeting_id"], "4", "A Resolution amending Resolution No. 1970-25")
        other = _item(cur, seeded["meeting_id"], "5", "A Resolution about paving")
        _link(cur, seeded["second"], other)
    plan = plan_recovery(SLUG, seeded["cache"])
    assert _by_id(plan)[seeded["second"]]["would_link_item"] is None
    assert plan["counts"]["would_link"] == 0

    # An inactive link is no link: the tier is asked again.
    _update("UPDATE vote_agenda_items SET is_active = FALSE WHERE vote_id = %s", (seeded["second"],))
    assert plan_recovery(SLUG, seeded["cache"])["counts"]["would_link"] == 1


def test_a_link_the_tier_already_makes_through_a_cited_number_is_not_new(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    with db_cursor() as cur:
        # The tier finds this item today through the number the passage cites (970-25).
        both = _item(cur, seeded["meeting_id"], "4", "Resolution No. 1970-25, amending Resolution No. 970-25")
    plan = plan_recovery(SLUG, seeded["cache"])
    assert _by_id(plan)[seeded["second"]]["would_link_item"] is None

    # When the cited number names another item, the recovered number's item is new.
    _update("UPDATE agenda_items SET title = 'A Resolution amending Resolution No. 1970-25' WHERE id = %s", (both,))
    with db_cursor() as cur:
        _item(cur, seeded["meeting_id"], "5", "A Resolution citing Resolution No. 970-25")
    assert _by_id(plan_recovery(SLUG, seeded["cache"]))[seeded["second"]]["would_link_item"] == both


# --- the fetch ----------------------------------------------------------------


class _FakeAdapter:
    def __init__(self, texts: dict, *, raise_on: str | None = None):
        self.texts = texts
        self.raise_on = raise_on
        self.calls: list[str] = []
        self.meetings: list = []

    def fetch_minutes_text(self, meeting):
        self.calls.append(meeting.minutes_url)
        self.meetings.append(meeting)
        if meeting.minutes_url == self.raise_on:
            raise RuntimeError("the connection dropped")
        return self.texts.get(meeting.minutes_url)


def _fake_adapter(monkeypatch, fake) -> list:
    from docket.services import vote_number_recovery as recovery

    built: list = []

    def get_adapter(adapter_class, slug, config):
        built.append((adapter_class, slug, config))
        return fake

    monkeypatch.setattr(recovery, "get_adapter", get_adapter)
    return built


def _url(clip: str) -> str:
    return f"http://city.invalid/minutes/{clip}"


def test_fetch_asks_only_for_what_is_missing(seeded, monkeypatch, capsys):
    from docket.services.vote_number_recovery import SKIP_NO_TEXT

    no_text = "no PDF with text came back (the city served none, or the request failed)"
    assert SKIP_NO_TEXT == no_text
    cache = seeded["cache"]
    with db_cursor() as cur:
        for clip, on, url in (("9003", date(2025, 1, 7), "default"), ("9004", date(2025, 2, 4), "default"),
                              ("9005", date(2025, 3, 4), "default"), ("9006", date(2025, 4, 1), None),
                              ("9008", date(2024, 12, 3), "default")):
            _vote(cur, _meeting(cur, seeded["city_id"], clip, on=on, minutes_url=url), f"{clip}-vote-1", BARE)
    (cache / "minutes-9003.txt").write_text("cached before\n")
    (cache / "minutes-9004.skip").write_text(no_text + "\n")
    fake = _FakeAdapter({_url("9005"): "Minutes of March 4\r\nAyes: A\n"})
    built = _fake_adapter(monkeypatch, fake)

    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(cache), "--delay", "0"]) == 0
    out = capsys.readouterr().out
    assert out == (
        f"2024-12-03 clip 9008 skipped: {no_text}\n"
        "2025-01-07 clip 9003 cached\n"
        f"2025-02-04 clip 9004 skipped: {no_text}\n"
        "2025-03-04 clip 9005 fetched\n"
        "2025-04-01 clip 9006 skipped: no minutes link\n"
        f"2025-12-02 clip {CLIP} cached\n"
        "skipped for no PDF with text=2; --retry-skipped asks the city for these again\n"
        "meetings=6 fetched=1 cached=2 skipped=3\n"
    )
    # The cached clip, the skipped clip and the one with no link were not asked for.
    assert fake.calls == [_url("9008"), _url("9005")]
    # The adapter was built once, from the city's row, and never with a delay under the floor.
    assert len(built) == 1
    assert built[0][:2] == ("GranicusAdapter", SLUG)
    assert built[0][2]["base_url"] == "http://city.invalid"
    assert built[0][2]["delay"] >= 2.0
    # What the adapter was handed is the meeting.
    assert (fake.meetings[1].external_id, fake.meetings[1].meeting_date) == ("9005", date(2025, 3, 4))
    # The text is kept as the adapter returned it; a refusal and a missing link are written down.
    assert (cache / "minutes-9005.txt").read_bytes() == b"Minutes of March 4\r\nAyes: A\n"
    assert (cache / "minutes-9008.skip").read_text() == no_text + "\n"
    assert (cache / "minutes-9006.skip").read_text().strip() == "no minutes link"
    assert (cache / "minutes-9003.txt").read_text() == "cached before\n"

    # A second run asks for nothing.
    fake.calls.clear()
    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(cache)]) == 0
    assert capsys.readouterr().out.endswith(
        "skipped for no PDF with text=2; --retry-skipped asks the city for these again\n"
        "meetings=6 fetched=0 cached=3 skipped=3\n")
    assert fake.calls == []

    # --retry-skipped asks the skipped ones again, and not the one with no link.
    fake.texts[_url("9004")] = "Minutes of February 4\n"
    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(cache), "--retry-skipped",
                           "--delay", "3.5"]) == 0
    out = capsys.readouterr().out
    assert "2025-02-04 clip 9004 fetched\n" in out
    assert "2025-04-01 clip 9006 skipped: no minutes link\n" in out
    assert out.endswith(
        "skipped for no PDF with text=1; --retry-skipped asks the city for these again\n"
        "meetings=6 fetched=1 cached=3 skipped=2\n")
    assert fake.calls == [_url("9008"), _url("9004")]
    assert built[-1][2]["delay"] == 3.5
    # A meeting fetched after it was skipped is no longer recorded as skipped.
    assert not (cache / "minutes-9004.skip").exists()
    assert (cache / "minutes-9004.txt").read_text() == "Minutes of February 4\n"


def test_fetch_makes_the_cache_directory(seeded, monkeypatch, tmp_path):
    from docket.services.vote_number_recovery import fetch_minutes

    fake = _FakeAdapter({_url(CLIP): MINUTES})
    _fake_adapter(monkeypatch, fake)
    cache = tmp_path / "not" / "there"
    rows = fetch_minutes(SLUG, cache)
    assert rows == [{"clip": CLIP, "meeting_date": date(2025, 12, 2), "status": "fetched", "reason": None}]
    assert (cache / f"minutes-{CLIP}.txt").read_bytes() == MINUTES.encode("utf-8")


def test_fetch_also_asks_for_the_meetings_of_the_listed_links(seeded, monkeypatch, tmp_path):
    from docket.services.vote_number_recovery import fetch_minutes, read_old_numbers

    with db_cursor() as cur:
        linked = _vote(cur, _meeting(cur, seeded["city_id"], "9007", on=date(2025, 6, 3)), "9007-vote-1",
                       BARE, number="12-25")
        unlisted = _meeting(cur, seeded["city_id"], "9009", on=date(2025, 7, 1))
        _vote(cur, unlisted, "9009-vote-1", BARE)
        other_meeting = _meeting(cur, seeded["other_city_id"], "9020", on=date(2025, 8, 5))
        other_city = _vote(cur, other_meeting, "9020-vote-1", BARE, number="13-25")
    fake = _FakeAdapter({})
    _fake_adapter(monkeypatch, fake)
    old = read_old_numbers(_old_file(tmp_path, [
        f"vote {seeded['second']}  970-25 -> NULL",
        f"link not found again: vote {linked} item 41",
        f"link not found again: vote {other_city} item 42",
    ]))
    rows = fetch_minutes(SLUG, seeded["cache"], old)
    # The candidate's meeting (cached) and the linked vote's; not a NULL vote the file does not name,
    # and not another city's meeting.
    assert [(r["clip"], r["status"]) for r in rows] == [("9007", "skipped"), (CLIP, "cached")]
    assert fake.calls == [_url("9007")]

    # Without the file the links are not read and every candidate's meeting is.
    fake.calls.clear()
    rows = fetch_minutes(SLUG, seeded["cache"])
    assert [r["clip"] for r in rows] == ["9009", CLIP]


def test_fetch_resumed_part_way_asks_for_the_rest(seeded, monkeypatch):
    from docket.services.vote_number_recovery import fetch_minutes

    cache = seeded["cache"]
    (cache / f"minutes-{CLIP}.txt").unlink()
    with db_cursor() as cur:
        _vote(cur, _meeting(cur, seeded["city_id"], "9003", on=date(2025, 1, 7)), "9003-vote-1", BARE)
    texts = {_url("9003"): "Minutes of January 7\n", _url(CLIP): MINUTES}
    fake = _FakeAdapter(texts, raise_on=_url(CLIP))
    _fake_adapter(monkeypatch, fake)
    with pytest.raises(RuntimeError):
        fetch_minutes(SLUG, cache)
    assert fake.calls == [_url("9003"), _url(CLIP)]
    assert (cache / "minutes-9003.txt").exists()
    assert not (cache / f"minutes-{CLIP}.txt").exists()
    assert not (cache / f"minutes-{CLIP}.skip").exists()

    resumed = _FakeAdapter(texts)
    _fake_adapter(monkeypatch, resumed)
    rows = fetch_minutes(SLUG, cache)
    assert resumed.calls == [_url(CLIP)]
    assert [(r["clip"], r["status"]) for r in rows] == [("9003", "cached"), (CLIP, "fetched")]


def test_a_city_whose_adapter_reads_no_minutes_is_refused(seeded, monkeypatch, capsys):
    from docket.services.vote_number_recovery import fetch_minutes

    class _NoMinutes:
        pass

    _fake_adapter(monkeypatch, _NoMinutes())
    (seeded["cache"] / f"minutes-{CLIP}.txt").unlink()
    with pytest.raises(ValueError, match="fetch_minutes_text"):
        fetch_minutes(SLUG, seeded["cache"])
    assert list(seeded["cache"].iterdir()) == []
    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(seeded["cache"])]) == 2
    assert "fetch_minutes_text" in capsys.readouterr().err


# --- the runbook's sequence ---------------------------------------------------


def test_the_runbooks_lines_first_run_and_second_run(seeded, tmp_path, capsys):
    from scripts.correct_vote_resolution_numbers import main as correct_main

    main = _script_main()
    cache = str(seeded["cache"])
    # Production after the correction of 2026-12-22: a vote whose window shows its heading holds it.
    _update("UPDATE votes SET resolution_number = '1969-25' WHERE id = %s", (seeded["first"],))
    # A second vote the minutes give a number, which a written ruling holds back.
    held = _one_heading_vote(seeded, "9014", "44-25")
    old = _old_file(tmp_path, [
        f"vote {seeded['second']}  970-25 -> NULL",
        f"vote {seeded['third']}  55-25 -> NULL",
        f"vote {held}  4-25 -> NULL",
    ])
    withhold = _withheld_file(tmp_path, [f"- vote {held} | withhold | the motion is an appeal of the Chair's ruling"])
    out_file, passages_file = tmp_path / "recovery-dry-run.txt", tmp_path / "recovery-passages.jsonl"

    before = _votes_checksum()
    assert main(["dry-run", "--city", SLUG, "--cache", cache, "--old-numbers", str(old),
                 "--withhold", str(withhold), "--out", str(out_file), "--passages", str(passages_file)]) == 0
    out = capsys.readouterr().out
    line = "a motion to carry out what Resolution No. 55-25 directed, which motion prevailed"
    assert out == (
        f"city={SLUG} candidates=3 not in the old-numbers file=0\n"
        "meetings=2\n"
        "recovered=1 (same as the old number=0, differs from the old number=1, no old number=0)\n"
        "more than one heading in the passage=0\n"
        "withheld by a written ruling=1 rulings that name a vote not otherwise recovered=0\n"
        "no heading in the passage=1\n"
        "vote not found in the text=0\n"
        "minutes not read=0\n"
        "no minutes link=0\n"
        "minutes not fetched=0\n"
        "unlinked votes the number tier would newly link=0\n"
        f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25 (old 970-25)\n"
        f"vote {seeded['third']} 2025-12-02 clip {CLIP}: no heading in the passage (old 55-25; its line: {line})\n"
        f"vote {held} 2025-12-02 clip 9014: withheld by a written ruling (old 4-25; its heading 44-25)\n"
        "nothing written\n"
    )
    assert _votes_checksum() == before
    # The saved listing is what was printed, less the last line.
    assert out_file.read_text() + "nothing written\n" == out
    passages = [json.loads(row) for row in passages_file.read_text().splitlines()]
    assert [(p["id"], p["outcome"], p["number"], p["old"]) for p in passages] == [
        (seeded["second"], "recovered", "1970-25", "970-25"),
        (seeded["third"], "no heading in the passage", None, "55-25"),
        (held, "withheld by a written ruling", None, "4-25"),
    ]
    assert set(passages[0]) == PASSAGE_KEYS
    assert (passages[0]["clip"], passages[0]["meeting_date"]) == (CLIP, "2025-12-02")
    assert passages[0]["passage_head"].lstrip().startswith("RESOLUTION NO. 1970-25")
    assert passages[0]["passage_tail"].rstrip().endswith("be amended")

    assert main(["apply", "--city", SLUG, "--cache", cache, "--old-numbers", str(old),
                 "--withhold", str(withhold)]) == 0
    out = capsys.readouterr().out
    assert "recovered=1 (same as the old number=0, differs from the old number=1, no old number=0)\n" in out
    assert f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25 (old 970-25)\n" in out
    # The recovered votes less the one held back.
    assert out.endswith("\nupdated=1\n")
    assert "nothing written" not in out
    assert (_number(seeded["second"]), _number(seeded["third"]), _number(held)) == ("1970-25", None, None)

    # The older correction, run after the recovery, leaves the recovered number alone.
    assert correct_main(["--city", SLUG]) == 0
    out = capsys.readouterr().out
    assert "\nchanged=0\n" in out
    assert "\nset to NULL=0 (whole passage read=0, a heading after the vote=0)\n" in out
    assert "\nset from NULL=0\n" in out
    assert ("\nown tally only and no heading in the stored text, left alone=3 "
            "(holding NULL=2, holding a number=1)\n") in out
    assert out.endswith("nothing written\n")
    assert correct_main(["--city", SLUG, "--apply"]) == 0
    assert capsys.readouterr().out.endswith("updated=0\n")
    assert _number(seeded["second"]) == "1970-25"

    assert main(["apply", "--city", SLUG, "--cache", cache, "--old-numbers", str(old),
                 "--withhold", str(withhold)]) == 0
    out = capsys.readouterr().out
    assert "\nrecovered=0 (" in out
    assert "\nwithheld by a written ruling=1 rulings that name a vote not otherwise recovered=0\n" in out
    assert out.endswith("\nupdated=0\n")
    assert (_number(seeded["second"]), _number(held)) == ("1970-25", None)


# --- one heading, the vote's own tally, a vote held back, an honest skip (M6) -----

PASSAGE_KEYS = {
    "id", "outcome", "number", "old", "clip", "meeting_date", "passage_head", "passage_tail",
    "headings", "heading_line", "after_heading", "motion", "passage_length", "heading_to_tally",
}
TALLY_OF_THREE = "Ayes: Alexander, Tate, Woods\nNays: None\n"


def _stored(s: dict, clip: str, text: str, i: int, *, context=True) -> int:
    """The i-th parsed vote of `text`, stored as ingest stores it; the text goes into the cache."""
    parsed = parse_minutes(text).votes[i]
    path = s["cache"] / f"minutes-{clip}.txt"
    if not path.exists():
        path.write_bytes(text.encode("utf-8"))
    with db_cursor() as cur:
        cur.execute("SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s",
                    (s["city_id"], clip))
        row = cur.fetchone()
        meeting_id = row["id"] if row else _meeting(cur, s["city_id"], clip)
        return _vote(cur, meeting_id, f"{clip}-vote-{i + 1}", parsed.raw_text,
                     match_context=parsed.context[-200:] if context else None)


def _one_heading_vote(s: dict, clip: str, number: str) -> int:
    """A meeting of one vote whose heading lies before its stored text."""
    text = f"RESOLUTION NO. {number}\n" + _body("sewer") + TALLY_OF_THREE
    parsed = parse_minutes(text).votes
    assert len(parsed) == 1 and own_number(parsed[0].raw_text) is None
    return _stored(s, clip, text, 0)


def _withheld_file(tmp_path, lines: list[str]):
    path = tmp_path / "withheld.md"
    path.write_text(
        "# The votes held back\n\nWhat this file is, in prose. A line that begins with a dash but is no ruling:\n\n"
        "- a list line of prose\n\n" + "\n".join(lines) + "\n\nMore prose after the list.\n"
    )
    return path


TWO_HEADINGS = (
    FIRST
    + "ORDINANCE NO. 10-112\n" + _body("zoning")
    + "   RESOLUTION NO. 1197-10\n" + _body("notice")
    + "Whereupon Councilmember Abbott made a motion that the ordinance be adopted\n"
    + TALLY_OF_THREE
)


def test_a_passage_with_two_different_headings_stores_nothing(seeded, tmp_path, capsys):
    """The rule before M6 gave such a vote `recovered` with the last heading, the parser's number."""
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    parsed = parse_minutes(TWO_HEADINGS).votes
    assert parsed[1].resolution_number == "1197-10"
    assert tally_count(parsed[1].raw_text) == 1 and own_number(parsed[1].raw_text) is None
    vote_id = _stored(seeded, "9016", TWO_HEADINGS, 1)

    plan = plan_recovery(SLUG, seeded["cache"])
    vote = _by_id(plan)[vote_id]
    assert vote["outcome"] == "more than one heading in the passage"
    assert vote["number"] is None
    assert vote["headings"] == ["10-112", "1197-10"]
    assert vote["would_link_item"] is None
    counts = plan["counts"]
    assert (counts["several_headings"], counts["recovered"], counts["recovered_no_old"]) == (1, 1, 1)
    # The seeded second vote is written; this one stays NULL.
    assert apply_recovery(SLUG, plan) == 1
    assert _number(vote_id) is None

    _update("UPDATE votes SET resolution_number = NULL WHERE id = %s", (seeded["second"],))
    main = _script_main()
    assert main(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"])]) == 0
    out = capsys.readouterr().out
    assert "\nrecovered=1 (same as the old number=0, differs from the old number=0, no old number=1)\n" \
           "more than one heading in the passage=1\nwithheld by a written ruling=0\n" \
           "no heading in the passage=1\n" in out
    assert (f"vote {vote_id} 2025-12-02 clip 9016: more than one heading in the passage "
            "(2 headings, the last 1197-10)\n") in out
    old = _old_file(tmp_path, [f"vote {vote_id}  10-112 -> NULL"])
    assert main(["apply", "--city", SLUG, "--cache", str(seeded["cache"]), "--old-numbers", str(old)]) == 0
    out = capsys.readouterr().out
    assert (f"vote {vote_id} 2025-12-02 clip 9016: more than one heading in the passage "
            "(old 10-112; 2 headings, the last 1197-10)\n") in out
    assert out.endswith("\nupdated=0\n")
    assert _number(vote_id) is None
    # A plan that names it with the last heading, by a hand edit, does not write it either.
    forged = {"slug": SLUG, "votes": [
        {"id": vote_id, "outcome": "more than one heading in the passage", "number": "1197-10"}]}
    assert apply_recovery(SLUG, forged) == 0
    assert _number(vote_id) is None


def test_the_same_heading_printed_twice_is_one_heading(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    text = (FIRST + "ORDINANCE NO. 10-112\n" + _body("zoning") + "ORDINANCE NO. 10-112\n" + _body("notice")
            + TALLY_OF_THREE)
    vote_id = _stored(seeded, "9017", text, 1)
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[vote_id]
    assert (vote["outcome"], vote["number"], vote["headings"]) == ("recovered", "10-112", ["10-112"])


def test_one_heading_is_the_passages_and_not_the_last_of_the_minutes(seeded):
    """A heading before the tally before the vote's own is another vote's."""
    from docket.services.vote_number_recovery import plan_recovery

    # The seeded third vote follows two headed votes and has no heading of its own.
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[seeded["third"]]
    assert (vote["outcome"], vote["headings"], vote["heading_line"]) == ("no heading in the passage", [], None)


NEXT_TALLY_INSIDE = (
    "RESOLUTION NO. 289-09\n" + _body("headstart")
    + "and upon the roll being called the motion prevailed\n"
    + "Ayes: Abbott, Austin, Duncan\nNays: None\n"
    + "Whereupon Councilmember Duncan moved its adoption\n"
    + "Ayes: Abbott, Austin, Hoyt\nNays: None\n"
    + _body("library")
)


def test_a_vote_whose_stored_text_holds_the_next_votes_tally_is_read_by_its_own(seeded):
    from docket.analysis.vote_resolution_extractor import own_text
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    parsed = parse_minutes(NEXT_TALLY_INSIDE).votes
    first = parsed[0]
    # The premises: the stored text holds the next vote's tally, and the stored context places the vote's own.
    assert tally_count(first.raw_text) == 2
    assert first.resolution_number == "289-09"
    assert tally_count(own_text(first.raw_text, first.context[-200:])) == 1
    assert own_number(own_text(first.raw_text, first.context[-200:])) is None

    # Stored without a context it holds two tallies and is not a candidate: the rule before M6.
    without = _stored(seeded, "9018", NEXT_TALLY_INSIDE, 0, context=False)
    assert without not in _by_id(plan_recovery(SLUG, seeded["cache"]))
    _update("DELETE FROM votes WHERE id = %s", (without,))

    with_context = _stored(seeded, "9018", NEXT_TALLY_INSIDE, 0)
    plan = plan_recovery(SLUG, seeded["cache"])
    vote = _by_id(plan)[with_context]
    assert (vote["outcome"], vote["number"]) == ("recovered", "289-09")
    # Its passage ends at its own tally, not at the next vote's.
    shown = vote["passage_head"] + vote["passage_tail"]
    assert shown.endswith("and upon the roll being called the motion prevailed\n")
    assert "moved its adoption" not in shown and "Ayes:" not in shown
    assert vote["motion"].endswith("the motion prevailed\n")
    assert apply_recovery(SLUG, plan) == 2
    assert _number(with_context) == "289-09"


def test_a_heading_after_the_votes_own_tally_is_not_its_heading(seeded):
    """A stored text that runs on over a later heading and tally: only the vote's own passage is read."""
    from docket.services.vote_number_recovery import plan_recovery

    text = (
        FIRST + _body("paving") + "a motion to receive the report, which motion prevailed\n"
        + "Ayes: Abbott, Austin, Duncan\nNays: None\n"
        + "RESOLUTION NO. 290-09\nWhereupon Councilmember Duncan moved its adoption\n"
        + "Ayes: Abbott, Austin, Hoyt\nNays: None\n" + _body("library")
    )
    parsed = parse_minutes(text).votes
    assert tally_count(parsed[1].raw_text) == 2 and "RESOLUTION NO. 290-09" in parsed[1].raw_text
    vote_id = _stored(seeded, "9019", text, 1)
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[vote_id]
    assert (vote["outcome"], vote["number"], vote["headings"]) == ("no heading in the passage", None, [])
    assert "290-09" not in vote["passage_head"] + vote["passage_tail"]


SPANNED = (
    "RESOLUTION NO. 222-19\n" + _body("paving")
    + "which motion was seconded, and upon the roll being called the vote was as follows:\n"
    + "Ayes: Abbott, Austin, Duncan Nays: None\n"
    + "RESOLUTION NO. 223-109\ncongratulating Mrs. Dale Cooper\n"
    + "Whereupon Councilmember Hoyt moved its adoption, and the vote was as follows:\n"
    + "Ayes: Abbott, Austin, Hoyt\nNays: None\n"
    + _body("library")
)


def _stored_as_first_read(s: dict, clip: str, text: str, i: int) -> int:
    """As `_stored`, with the i-th vote of the reading before the tally rule: a row as production holds it."""
    from docket.analysis.minutes_parser import votes_as_first_read

    first = votes_as_first_read(text)[i]
    path = s["cache"] / f"minutes-{clip}.txt"
    if not path.exists():
        path.write_bytes(text.encode("utf-8"))
    with db_cursor() as cur:
        cur.execute("SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s",
                    (s["city_id"], clip))
        row = cur.fetchone()
        meeting_id = row["id"] if row else _meeting(cur, s["city_id"], clip)
        return _vote(cur, meeting_id, f"{clip}-vote-{i + 1}", first.raw_text,
                     match_context=first.context[-200:])


def test_a_block_the_parser_reads_across_two_tallies_is_read_at_its_first_tally(seeded):
    """`Nays:` on the `Ayes:` line: the first reading's block ran on to the next vote and took its number.

    The parser now ends the vote at its own tally, so a row stored with the
    first reading's text is no vote of the minutes as they are read today:
    the recovery does not find it until the re-read of plan
    `birmingham-votes-end-at-their-own-tally` has corrected its text, which is
    why the re-read runs before the recovery.
    """
    from docket.analysis.minutes_parser import votes_as_first_read
    from docket.services.vote_number_recovery import plan_recovery

    first = votes_as_first_read(SPANNED)
    assert first[0].resolution_number == "223-109"
    assert tally_count(first[0].raw_text) == 2 and "RESOLUTION NO. 223-109" in first[0].raw_text
    parsed = parse_minutes(SPANNED).votes
    assert parsed[0].resolution_number == "222-19"
    assert [len(v.ayes) for v in parsed] == [3, 3]
    vote_id = _stored_as_first_read(seeded, "9021", SPANNED, 0)
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[vote_id]
    assert (vote["outcome"], vote["number"]) == ("vote not found in the text", None)


def test_a_shared_excerpt_is_read_at_the_hits_own_place(seeded):
    """Two parsed votes with one excerpt and different headings: the number is the one above the hit."""
    from docket.services.vote_number_recovery import list_links, plan_recovery

    def block(number: str) -> str:
        return f"RESOLUTION NO. {number}\n" + _body("lighting") + TALLY_OF_THREE

    text = block("12-25") + block("13-25") + block("13-25") + block("14-25")
    parsed = parse_minutes(text).votes
    assert parsed[0].raw_text == parsed[1].raw_text
    assert (parsed[0].resolution_number, parsed[1].resolution_number) == ("12-25", "13-25")
    later = _stored(seeded, "9015", text, 1)
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[later]
    assert (vote["outcome"], vote["number"]) == ("recovered", "13-25")
    assert vote["passage_head"].lstrip().startswith("RESOLUTION NO. 13-25")
    # The earlier of the two is read at its own place too.
    _update("UPDATE votes SET external_id = '9015-vote-1' WHERE id = %s", (later,))
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[later]
    assert (vote["outcome"], vote["number"]) == ("recovered", "12-25")
    # The link listing shows the same passage.
    _update("UPDATE votes SET external_id = '9015-vote-2' WHERE id = %s", (later,))
    with db_cursor() as cur:
        cur.execute("SELECT meeting_id FROM votes WHERE id = %s", (later,))
        item = _item(cur, cur.fetchone()["meeting_id"], "4", "A Resolution about lighting")
    old = {"numbers": {}, "all_numbers": {}, "links": [(later, item)]}
    record = list_links(SLUG, old["links"], seeded["cache"], old)[0]
    assert record["passage_source"] == "minutes"
    assert record["passage_head"].lstrip().startswith("RESOLUTION NO. 13-25")


def test_a_withheld_vote_is_listed_and_not_written(seeded, tmp_path, capsys):
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery, read_withheld

    held = _one_heading_vote(seeded, "9014", "44-25")
    path = _withheld_file(tmp_path, [
        f"- vote {held} | withhold | the motion is \"moved for an appeal of the Chair's decision\" | not the resolution",
    ])
    withheld = read_withheld(path)
    assert withheld == {held: "the motion is \"moved for an appeal of the Chair's decision\" | not the resolution"}

    plan = plan_recovery(SLUG, seeded["cache"], None, withheld)
    vote = _by_id(plan)[held]
    assert (vote["outcome"], vote["number"]) == ("withheld by a written ruling", None)
    # Its heading stays in the entry for a person to read.
    assert (vote["headings"], vote["heading_line"]) == (["44-25"], "RESOLUTION NO. 44-25")
    assert vote["would_link_item"] is None
    counts = plan["counts"]
    assert (counts["withheld"], counts["withheld_not_recovered"], counts["recovered"]) == (1, 0, 1)
    # Without the ruling it is recovered.
    assert plan_recovery(SLUG, seeded["cache"])["counts"]["recovered"] == 2
    assert _by_id(plan_recovery(SLUG, seeded["cache"]))[held]["number"] == "44-25"
    # The number tier is not asked about a vote that is held back.
    with db_cursor() as cur:
        cur.execute("SELECT meeting_id FROM votes WHERE id = %s", (held,))
        _item(cur, cur.fetchone()["meeting_id"], "4", "A Resolution amending Resolution No. 44-25")
    assert plan_recovery(SLUG, seeded["cache"])["counts"]["would_link"] == 1
    assert plan_recovery(SLUG, seeded["cache"], None, withheld)["counts"]["would_link"] == 0

    main = _script_main()
    saved = tmp_path / "passages.jsonl"
    assert main(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"]), "--withhold", str(path),
                 "--passages", str(saved)]) == 0
    out = capsys.readouterr().out
    assert "\nrecovered=1 (same as the old number=0, differs from the old number=0, no old number=1)\n" in out
    assert "\nwithheld by a written ruling=1 rulings that name a vote not otherwise recovered=0\n" in out
    assert f"vote {held} 2025-12-02 clip 9014: withheld by a written ruling (its heading 44-25)\n" in out
    assert out.endswith("nothing written\n")
    assert [(json.loads(row)["id"], json.loads(row)["outcome"]) for row in saved.read_text().splitlines()] == [
        (seeded["second"], "recovered"), (seeded["third"], "no heading in the passage"),
        (held, "withheld by a written ruling"),
    ]

    assert main(["apply", "--city", SLUG, "--cache", str(seeded["cache"]), "--withhold", str(path)]) == 0
    assert capsys.readouterr().out.endswith("\nupdated=1\n")
    assert (_number(held), _number(seeded["second"])) == (None, "1970-25")
    # A plan that names it with its heading's number, by a hand edit, does not write it either.
    forged = {"slug": SLUG, "votes": [{"id": held, "outcome": "withheld by a written ruling", "number": "44-25"}]}
    assert apply_recovery(SLUG, forged) == 0
    assert _number(held) is None


def test_a_withhold_ruling_that_names_no_recovered_vote_is_counted(seeded, tmp_path, capsys):
    from docket.services.vote_number_recovery import plan_recovery, read_withheld

    path = _withheld_file(tmp_path, [
        f"- vote {seeded['third']} | withhold | it has no heading",
        "- vote 999999 | withhold | no such vote",
    ])
    plan = plan_recovery(SLUG, seeded["cache"], None, read_withheld(path))
    assert (plan["counts"]["withheld"], plan["counts"]["withheld_not_recovered"]) == (0, 2)
    # A ruling changes only a vote that would be recovered.
    assert _by_id(plan)[seeded["third"]]["outcome"] == "no heading in the passage"
    assert _by_id(plan)[seeded["second"]]["outcome"] == "recovered"
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"]), "--withhold", str(path)]) == 0
    out = capsys.readouterr().out
    assert "\nwithheld by a written ruling=0 rulings that name a vote not otherwise recovered=2\n" in out
    # Without the flag the second half of the line is not printed.
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"])]) == 0
    assert "\nwithheld by a written ruling=0\n" in capsys.readouterr().out


@pytest.mark.parametrize("bad", [
    "- vote 41 | withhold |",
    "- vote 41 | withhold | ",
    "- vote 41 | keep | the motion is on the resolution",
    "- vote 41 item 77 | withhold | the motion is an appeal",
    "- vote forty | withhold | the motion is an appeal",
    "- vote 41 | Withhold | the motion is an appeal",
    "- vote 41 withhold the motion is an appeal",
    "- vote 41 | withhold | the motion is an appeal\n- vote 41 | withhold | named again",
])
def test_withhold_rulings_that_do_not_parse_are_refused(seeded, tmp_path, capsys, monkeypatch, bad):
    from docket.services import vote_number_recovery as recovery

    path = _withheld_file(tmp_path, ["- vote 40 | withhold | the motion is a point of order", bad])
    # Six lines come before the list and one good ruling; the bad line is the last of what `bad` holds.
    line = 8 + bad.count("\n")
    with pytest.raises(ValueError, match=rf"line {line}\b"):
        recovery.read_withheld(path)

    def no_database():
        raise AssertionError("the database was opened for a withhold file that does not parse")

    monkeypatch.setattr(recovery, "db", no_database)
    cache, old = str(seeded["cache"]), str(_old_file(tmp_path, []))
    for argv in (["dry-run", "--city", SLUG, "--cache", cache],
                 ["apply", "--city", SLUG, "--cache", cache],
                 ["links", "--city", SLUG, "--cache", cache, "--old-numbers", old,
                  "--out", str(tmp_path / "links.jsonl")]):
        assert _script_main()(argv + ["--withhold", str(path)]) == 2
        captured = capsys.readouterr()
        assert f"line {line}" in captured.err
        assert captured.out == ""
    assert _number(seeded["second"]) is None


def test_withhold_rulings_are_read_from_the_list_lines(tmp_path):
    from docket.services.vote_number_recovery import read_withheld

    path = _withheld_file(tmp_path, [
        "- vote 11154 | withhold | the motion is an appeal of the Chair's decision   ",
        "- vote 9485 | withhold | cannot tell: the export does not show the motion",
    ])
    assert read_withheld(path) == {
        11154: "the motion is an appeal of the Chair's decision",
        9485: "cannot tell: the export does not show the motion",
    }
    assert read_withheld(_withheld_file(tmp_path, [])) == {}


def test_the_link_listing_holds_back_a_withheld_vote(linked, tmp_path, capsys):
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    s = linked
    with db_cursor() as cur:
        amended = _item(cur, s["meeting_id"], "4", "A Resolution amending Resolution No. 1970-25")
        _number_link(cur, s["second"], amended)
    path = _old_file(tmp_path, [
        f"vote {s['second']}  970-25 -> NULL",
        f"link not found again: vote {s['second']} item {amended}",
    ])
    old = read_old_numbers(path)
    assert list_links(SLUG, old["links"], s["cache"], old)[0]["recovered"] == "1970-25"
    record = list_links(SLUG, old["links"], s["cache"], old, {s["second"]: "the motion is an appeal"})[0]
    assert (record["recovered"], record["found_again"]) == (None, False)

    withhold = _withheld_file(tmp_path, [f"- vote {s['second']} | withhold | the motion is an appeal"])
    assert _script_main()(["links", "--city", SLUG, "--cache", str(s["cache"]), "--old-numbers", str(path),
                           "--withhold", str(withhold), "--out", str(tmp_path / "links.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "\nfound again with the number held or recovered=0\n" in out
    assert f"1. vote {s['second']} item {amended} 2025-12-02 clip {CLIP}: old 970-25 now NULL; active; " in out


def test_passages_carry_the_heading_and_the_motion(seeded, tmp_path, capsys):
    from docket.services.vote_number_recovery import plan_recovery

    passage = "\n" + SECOND[:SECOND.index("Ayes:")]
    plan = plan_recovery(SLUG, seeded["cache"])
    second, third = _by_id(plan)[seeded["second"]], _by_id(plan)[seeded["third"]]
    assert second["headings"] == ["1970-25"]
    assert second["heading_line"] == "RESOLUTION NO. 1970-25"
    after = passage[len("\nRESOLUTION NO. 1970-25"):]
    assert second["after_heading"] == after[:300] and len(second["after_heading"]) == 300
    assert second["motion"] == passage[-400:] and len(second["motion"]) == 400
    assert second["motion"].endswith("June 17, 2025, be amended\n")
    assert second["passage_length"] == len(passage)
    assert second["heading_to_tally"] == len(passage) - 1
    third_passage = "\n" + THIRD[:THIRD.index("Ayes:")]
    assert (third["headings"], third["heading_line"], third["after_heading"], third["heading_to_tally"]) == (
        [], None, None, None)
    assert third["motion"] == third_passage[-400:]
    assert third["passage_length"] == len(third_passage)

    # Of several headings the line kept is the last, and the distance is from it.
    vote_id = _stored(seeded, "9016", TWO_HEADINGS, 1)
    vote = _by_id(plan_recovery(SLUG, seeded["cache"]))[vote_id]
    # The line is kept without the spaces the clerk indents it by; the distance is from the line's start.
    assert vote["heading_line"] == "RESOLUTION NO. 1197-10"
    tail = ("   RESOLUTION NO. 1197-10\n" + _body("notice")
            + "Whereupon Councilmember Abbott made a motion that the ordinance be adopted\n")
    assert vote["heading_to_tally"] == len(tail)
    assert vote["after_heading"] == tail[len("   RESOLUTION NO. 1197-10"):][:300]
    assert vote["motion"] == tail[-400:]

    # A vote that was not found in the minutes has none of them.
    with db_cursor() as cur:
        missing = _vote(cur, _meeting(cur, seeded["city_id"], "9003"), "9003-vote-1", BARE)
    entry = _by_id(plan_recovery(SLUG, seeded["cache"]))[missing]
    assert {entry[key] for key in ("headings", "heading_line", "after_heading", "motion",
                                   "passage_length", "heading_to_tally")} == {None}

    saved = tmp_path / "passages.jsonl"
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"]),
                           "--passages", str(saved)]) == 0
    capsys.readouterr()
    objects = {o["id"]: o for o in (json.loads(row) for row in saved.read_text().splitlines())}
    # Recovered, no heading and several headings are saved; a vote not found is not.
    assert set(objects) == {seeded["second"], seeded["third"], vote_id}
    for saved_object in objects.values():
        assert set(saved_object) == PASSAGE_KEYS
    assert objects[seeded["second"]]["motion"] == second["motion"]
    assert objects[seeded["second"]]["heading_to_tally"] == len(passage) - 1
    assert (objects[vote_id]["outcome"], objects[vote_id]["number"], objects[vote_id]["headings"]) == (
        "more than one heading in the passage", None, ["10-112", "1197-10"])


def test_no_pdf_text_is_not_called_minutes_the_city_does_not_serve(seeded, monkeypatch, capsys):
    from docket.services.vote_number_recovery import fetch_minutes

    cache = seeded["cache"]
    no_text = "no PDF with text came back (the city served none, or the request failed)"
    with db_cursor() as cur:
        failed = _vote(cur, _meeting(cur, seeded["city_id"], "9003", on=date(2025, 1, 7)), "9003-vote-1", BARE)
        earlier = _vote(cur, _meeting(cur, seeded["city_id"], "9004", on=date(2025, 2, 4)), "9004-vote-1", BARE)
    # A skip file an earlier version of the fetch wrote reads the same.
    (cache / "minutes-9004.skip").write_text("no PDF text from the city\n")
    fake = _FakeAdapter({})
    _fake_adapter(monkeypatch, fake)

    main = _script_main()
    assert main(["fetch", "--city", SLUG, "--cache", str(cache)]) == 0
    assert capsys.readouterr().out == (
        f"2025-01-07 clip 9003 skipped: {no_text}\n"
        f"2025-02-04 clip 9004 skipped: {no_text}\n"
        f"2025-12-02 clip {CLIP} cached\n"
        "skipped for no PDF with text=2; --retry-skipped asks the city for these again\n"
        "meetings=3 fetched=0 cached=1 skipped=2\n"
    )
    assert fake.calls == [_url("9003")]
    assert (cache / "minutes-9003.skip").read_text() == no_text + "\n"
    rows = fetch_minutes(SLUG, cache)
    assert [(r["clip"], r["status"], r["reason"]) for r in rows] == [
        ("9003", "skipped", no_text), ("9004", "skipped", no_text), (CLIP, "cached", None)]

    assert main(["dry-run", "--city", SLUG, "--cache", str(cache)]) == 0
    out = capsys.readouterr().out
    assert "\nvote not found in the text=0\nminutes not read=2\nno minutes link=0\n" in out
    assert f"vote {failed} 2025-01-07 clip 9003: minutes not read\n" in out
    assert f"vote {earlier} 2025-02-04 clip 9004: minutes not read\n" in out
    assert "not served" not in out and "from the city" not in out

    # With nothing skipped for want of a text the line is not printed; a missing link is not such a skip.
    (cache / "minutes-9003.skip").unlink()
    (cache / "minutes-9004.skip").write_text("no minutes link\n")
    fake.texts[_url("9003")] = "Minutes of January 7\n"
    assert main(["fetch", "--city", SLUG, "--cache", str(cache)]) == 0
    out = capsys.readouterr().out
    assert "--retry-skipped" not in out
    assert out.endswith("2025-02-04 clip 9004 skipped: no minutes link\n"
                        f"2025-12-02 clip {CLIP} cached\n"
                        "meetings=3 fetched=1 cached=1 skipped=1\n")


def test_the_fetch_lets_the_downloaders_error_line_be_seen(seeded, monkeypatch, capsys):
    """The script sets logging up, so `download_minutes_pdf`'s `logger.error` reaches the terminal."""
    import logging

    captured: list = []
    monkeypatch.setattr(logging, "basicConfig", lambda **kwargs: captured.append(kwargs))
    _fake_adapter(monkeypatch, _FakeAdapter({}))
    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(seeded["cache"])]) == 0
    assert captured == [{"level": logging.WARNING}]


# --- the links the number tier would not make again (M2) ------------------------

LINK_CLIP = "9002"
TALLY = "\nAyes: Alexander, Tate, Woods\nNays: None"
QUIET_TALLY = "\nAyes: Alexander, Tate, Smitherman\nNays: None"
X_TEXT = "ITEM 7\na motion about paving Elm Street" + TALLY
Y_TEXT = "ITEM 9\na motion about a sewer easement" + TALLY
HOSPITAL_TEXT = "a motion honoring Carol Woods Hospital and its staff" + QUIET_TALLY
CREEK_TEXT = "a motion to fund drainage culverts along the creek" + QUIET_TALLY
RULES_TEXT = "a motion to suspend the rules" + QUIET_TALLY
CONSENT_TEXT = "all items on the consent agenda were adopted" + QUIET_TALLY

RECORD_KEYS = {
    "vote_id", "item_id", "vote_found", "meeting_date", "clip", "link", "old", "old_in_file", "now",
    "recovered", "found_again", "next_match", "passage_head", "passage_tail", "passage_source",
    "item", "other_items", "other_votes",
}


def _number_link(cur, vote_id: int, item_id: int, *, method="resolution_number", manual=False,
                 active=True, association="explicit") -> None:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional, is_manual, is_active)
           VALUES (%s, %s, %s, %s, 0.9, FALSE, %s, %s)""",
        (vote_id, item_id, association, method, manual, active),
    )


def _link_row(vote_id: int, item_id: int):
    with db_cursor() as cur:
        cur.execute(
            """SELECT is_active, match_method, is_manual, association_type, match_confidence,
                      provisional, excerpt_context, created_at, updated_at
                 FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s""",
            (vote_id, item_id),
        )
        return cur.fetchone()


def _active_links(vote_id: int) -> list[tuple[int, str]]:
    with db_cursor() as cur:
        cur.execute(
            """SELECT agenda_item_id, match_method FROM vote_agenda_items
                WHERE vote_id = %s AND is_active ORDER BY agenda_item_id""",
            (vote_id,),
        )
        return [(row["agenda_item_id"], row["match_method"]) for row in cur.fetchall()]


def _links_checksum(but: tuple[tuple[int, int], ...] = ()) -> str:
    """Every row of `vote_agenda_items`, less the pairs given."""
    sql = "SELECT md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) AS h FROM vote_agenda_items v"
    with db_cursor() as cur:
        if but:
            cur.execute(sql + " WHERE (v.vote_id, v.agenda_item_id) NOT IN %s", (tuple(tuple(p) for p in but),))
        else:
            cur.execute(sql)
        return cur.fetchone()["h"]


@pytest.fixture
def linked(seeded):
    """A second meeting, not in the cache: five items, and two votes each linked by the number method.

    Vote X is linked to item A and reads `ITEM 7`, which is item B's number;
    vote Y is linked to item C and reads `ITEM 9`, which is item C's own.
    """
    s = seeded
    with db_cursor() as cur:
        s["links_meeting"] = _meeting(cur, s["city_id"], LINK_CLIP, on=date(2025, 12, 9))
        s["A"] = _item(cur, s["links_meeting"], "3", "A Resolution amending Resolution No. 1969-25")
        s["B"] = _item(cur, s["links_meeting"], "7", "A Resolution about paving Elm Street")
        s["C"] = _item(cur, s["links_meeting"], "9", "A Resolution about a sewer easement")
        s["D"] = _item(cur, s["links_meeting"], "12", "A Resolution honoring Carol Woods Hospital")
        s["E"] = _item(cur, s["links_meeting"], "13", "A Resolution about drainage culverts along the creek")
        s["X"] = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-1", X_TEXT)
        s["Y"] = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-2", Y_TEXT)
        _number_link(cur, s["X"], s["A"])
        _number_link(cur, s["Y"], s["C"])
    return s


def _linked_vote(s: dict, text: str, item_key: str, *, number=None, n=5) -> int:
    """One more vote of the links meeting, linked to an item by the number method."""
    with db_cursor() as cur:
        vote_id = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-{n}", text, number=number)
        _number_link(cur, vote_id, s[item_key])
    return vote_id


def _links_file(tmp_path, s: dict, extra: list[str] | None = None):
    return _old_file(tmp_path, [
        f"vote {s['X']}  1969-25 -> NULL",
        f"vote {s['Y']}  44-25 -> NULL",
        f"link not found again: vote {s['X']} item {s['A']}",
        f"link not found again: vote {s['Y']} item {s['C']}",
    ] + (extra or []))


def _rulings_file(tmp_path, lines: list[str]):
    path = tmp_path / "rulings.md"
    path.write_text(
        "# The rulings\n\nWhat this file is, in prose. A line that begins with a dash but is no ruling:\n\n"
        "- a list line of prose\n\n" + "\n".join(lines) + "\n\nMore prose after the list.\n"
    )
    return path


def _member(cur, city_id: int, name: str, *, active=True, start=None, end=None) -> None:
    cur.execute(
        "INSERT INTO council_members (municipality_id, name, active, term_start, term_end) "
        "VALUES (%s, %s, %s, %s, %s)",
        (city_id, name, active, start, end),
    )


def test_the_listing_says_what_the_next_match_would_be(linked, tmp_path, capsys):
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    s = linked
    # Every row but item A, whose stored description this test pins as empty, is a row of the agenda PDF.
    _as_pdf_rows(s["links_meeting"], but=(s["A"],))
    path = _links_file(tmp_path, s)
    old = read_old_numbers(path)
    records = list_links(SLUG, old["links"], s["cache"], old)
    assert [(r["vote_id"], r["item_id"]) for r in records] == [(s["X"], s["A"]), (s["Y"], s["C"])]
    x, y = records
    assert set(x) == RECORD_KEYS
    # The meeting is a clip, where the item-number tier is not asked: the words of the title answer.
    assert x["next_match"] == {"item_id": s["B"], "item_number": "7",
                               "title": "A Resolution about paving Elm Street",
                               "method": "text_similarity", "same_item": False}
    assert y["next_match"] == {"item_id": s["C"], "item_number": "9",
                               "title": "A Resolution about a sewer easement",
                               "method": "text_similarity", "same_item": True}
    assert (x["vote_found"], x["meeting_date"], x["clip"]) == (True, date(2025, 12, 9), LINK_CLIP)
    assert x["link"] == {"is_active": True, "match_method": "resolution_number",
                         "is_manual": False, "association_type": "explicit"}
    assert (x["old"], x["old_in_file"], x["now"], x["recovered"], x["found_again"]) == (
        "1969-25", True, None, None, False)
    assert (y["old"], y["now"], y["found_again"]) == ("44-25", None, False)
    assert x["item"] == {"item_number": "3", "title": "A Resolution amending Resolution No. 1969-25",
                         "description": ""}
    assert (x["other_items"], x["other_votes"]) == ([], [])

    out_file = tmp_path / "links.jsonl"
    assert _script_main()(["links", "--city", SLUG, "--cache", str(s["cache"]), "--old-numbers", str(path),
                           "--out", str(out_file)]) == 0
    assert capsys.readouterr().out == (
        "links in the old-numbers file=2\n"
        "still active=2 inactive=0 no such link=0\n"
        "found again with the number held or recovered=0\n"
        "next match: same item=1 another item=1 none=0 consent block=0\n"
        "passage from the minutes=0 from the stored window=2\n"
        f"1. vote {s['X']} item {s['A']} 2025-12-09 clip {LINK_CLIP}: old 1969-25 now NULL; active; "
        f"found again no; next match item {s['B']} by text_similarity\n"
        f"2. vote {s['Y']} item {s['C']} 2025-12-09 clip {LINK_CLIP}: old 44-25 now NULL; active; "
        f"found again no; next match item {s['C']} by text_similarity (same item)\n"
    )
    objects = [json.loads(row) for row in out_file.read_text().splitlines()]
    assert [o["k"] for o in objects] == [1, 2]
    assert set(objects[0]) == RECORD_KEYS | {"k"}
    assert objects[0]["meeting_date"] == "2025-12-09"
    assert objects[0]["next_match"]["item_id"] == s["B"]
    assert objects[1]["next_match"]["same_item"] is True
    assert objects[0]["item"]["title"] == "A Resolution amending Resolution No. 1969-25"


def test_the_listing_gives_the_item_and_the_other_links_around_it(linked, tmp_path):
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    s = linked
    long_description = "The paving of Elm Street. " * 60
    assert len(long_description) > 1000
    _update("UPDATE agenda_items SET description = %s WHERE id = %s", (long_description, s["A"]))
    with db_cursor() as cur:
        also = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-3", RULES_TEXT)
        _number_link(cur, also, s["A"])
        hidden = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-4", RULES_TEXT)
        _number_link(cur, hidden, s["A"], active=False)
        video = _vote(cur, s["links_meeting"], "v-9", RULES_TEXT, source="video_ocr")
        _number_link(cur, video, s["A"], method="timestamp", association="positional")
        # X has a second active link, and a third that is hidden.
        _number_link(cur, s["X"], s["E"], method="text_similarity")
        _number_link(cur, s["X"], s["D"], method="text_similarity", active=False)
    old = read_old_numbers(_links_file(tmp_path, s))
    x = list_links(SLUG, [(s["X"], s["A"])], s["cache"], old)[0]
    assert x["item"]["description"] == long_description[:1000]
    assert x["other_items"] == [s["E"]]
    # The other minutes votes filed under the item: not the hidden link, not the video vote, not X itself.
    assert x["other_votes"] == [also]
    # The matcher takes up only a vote with no active link, so with another active link nothing follows.
    assert x["next_match"] is None


def test_the_next_match_follows_the_matchers_tiers_in_their_order(linked, tmp_path, capsys):
    from docket.analysis.vote_matcher import match_votes_for_meeting
    from docket.services.vote_number_recovery import deactivate_links, list_links

    s = linked
    _as_pdf_rows(s["links_meeting"])
    hospital = _linked_vote(s, HOSPITAL_TEXT, "A", n=5)
    creek = _linked_vote(s, CREEK_TEXT, "A", n=6)
    rules = _linked_vote(s, RULES_TEXT, "A", n=7)
    consent = _linked_vote(s, CONSENT_TEXT, "A", n=8)
    # It holds a number item A cites and its words are item B's title: the number tier comes first.
    numbered = _linked_vote(s, X_TEXT, "B", number="1969-25", n=9)
    pairs = [(s["X"], s["A"]), (s["Y"], s["C"]), (hospital, s["A"]), (creek, s["A"]), (rules, s["A"]),
             (consent, s["A"]), (numbered, s["B"])]
    old = {"numbers": {}, "all_numbers": {}, "links": pairs}

    def said() -> list:
        return [
            r["next_match"] if not isinstance(r["next_match"], dict)
            else (r["next_match"]["item_id"], r["next_match"]["method"], r["next_match"]["same_item"])
            for r in list_links(SLUG, pairs, s["cache"], old)
        ]

    # X and Y read `ITEM 7` and `ITEM 9`; the meeting is a clip, where the item-number tier is not
    # asked, and the words of each title answer.
    expected = [
        (s["B"], "text_similarity", False),
        (s["C"], "text_similarity", True),
        (s["D"], "structured_fact", False),
        (s["E"], "text_similarity", False),
        None,
        "consent block",
        (s["A"], "resolution_number", False),
    ]
    assert said() == expected

    # A member of the council seated on the day takes `Carol Woods Hospital` out of the shared facts,
    # as the matcher's own statement does; a member not seated that day, or of another city, does not.
    with db_cursor() as cur:
        _member(cur, s["city_id"], "Darrell Woods", active=False)
        _member(cur, s["city_id"], "Earl Woods", end=date(2025, 12, 8))
        _member(cur, s["city_id"], "Fay Woods", start=date(2025, 12, 10))
        _member(cur, s["other_city_id"], "Gail Woods")
    assert said() == expected
    with db_cursor() as cur:
        _member(cur, s["city_id"], "Valerie Woods", start=date(2025, 12, 9), end=date(2025, 12, 9))
    expected[2] = (s["D"], "text_similarity", False)
    assert said() == expected

    assert _script_main()(["links", "--city", SLUG, "--cache", str(s["cache"]),
                           "--old-numbers", str(_old_file(tmp_path, [
                               f"link not found again: vote {v} item {i}" for v, i in pairs])),
                           "--out", str(tmp_path / "links.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "\nnext match: same item=1 another item=4 none=1 consent block=1\n" in out
    assert f"5. vote {rules} item {s['A']} 2025-12-09 clip {LINK_CLIP}: old unknown now NULL; active; " \
           "found again no; next match none\n" in out
    assert f"6. vote {consent} item {s['A']} 2025-12-09 clip {LINK_CLIP}: old unknown now NULL; active; " \
           "found again no; next match consent block\n" in out
    assert f"7. vote {numbered} item {s['B']} 2025-12-09 clip {LINK_CLIP}: old unknown now 1969-25; active; " \
           f"found again no; next match item {s['A']} by resolution_number\n" in out

    # The matcher itself, once every one of the links is hidden, does what the listing said.
    assert deactivate_links(SLUG, pairs, apply=True)["deactivated"] == 7
    match_votes_for_meeting(s["links_meeting"])
    assert _active_links(s["X"]) == [(s["B"], "text_similarity")]
    assert _active_links(s["Y"]) == []
    assert _active_links(hospital) == [(s["D"], "text_similarity")]
    assert _active_links(creek) == [(s["E"], "text_similarity")]
    assert _active_links(rules) == []
    assert _active_links(consent) == []
    assert _active_links(numbered) == [(s["A"], "resolution_number")]


NINE_ELM_TEXT = "ITEM 9\na motion about paving Elm Street" + TALLY


def test_the_next_match_leaves_out_headings_and_the_item_number_tier_of_a_clip(linked, tmp_path):
    """The listing asks the matcher's one owner of the tier order (`first_tier_match`), so it leaves
    out what the matcher leaves out (plan `birmingham-vote-links-stop-the-damage`, M3).

    The vote reads `ITEM 9`, item C's number, and its words are item B's title. A row with no marker
    and no description is a heading and is named by no tier; in a clip (a meeting whose id is all
    digits) the item-number tier is not asked. The matcher's own run, at the end, does what each
    listing said.
    """
    from docket.analysis.vote_matcher import match_votes_for_meeting
    from docket.services.vote_number_recovery import deactivate_links, list_links

    s = linked
    vote = _linked_vote(s, NINE_ELM_TEXT, "A", n=5)
    pairs = [(vote, s["A"])]
    old = {"numbers": {}, "all_numbers": {}, "links": pairs}

    def said():
        match = list_links(SLUG, pairs, s["cache"], old)[0]["next_match"]
        return match if match is None else (match["item_id"], match["method"])

    def set_clip(clip: str) -> None:
        _update("UPDATE meetings SET external_id = %s WHERE id = %s", (clip, s["links_meeting"]))

    def matched() -> list:
        """What the matcher does with the vote left with no link at all; the link it writes is taken away."""
        _update("DELETE FROM vote_agenda_items WHERE vote_id = %s AND is_active", (vote,))
        match_votes_for_meeting(s["links_meeting"])
        return _active_links(vote)

    # As the fixture seeds them the rows are headings, and nothing can be named.
    as_headings = said()
    assert as_headings is None
    # The rows of an agenda PDF, in a clip: `ITEM 9` is not asked about, and the words name item B.
    _as_pdf_rows(s["links_meeting"])
    in_a_clip = said()
    assert in_a_clip == (s["B"], "text_similarity")
    # The same rows in a meeting that is not a clip: the item-number tier answers first, with item C.
    set_clip("event-77")
    not_a_clip = said()
    assert not_a_clip == (s["C"], "item_number")
    # There too a heading is left out: with item C a heading the number names nothing and the words answer.
    _update("UPDATE agenda_items SET description = NULL WHERE id = %s", (s["C"],))
    number_names_a_heading = said()
    assert number_names_a_heading == (s["B"], "text_similarity")

    # The matcher itself, in each of the four states, once the link is hidden.
    assert deactivate_links(SLUG, pairs, apply=True)["deactivated"] == 1
    assert matched() == [number_names_a_heading]
    _as_pdf_rows(s["links_meeting"])
    assert matched() == [not_a_clip]
    set_clip(LINK_CLIP)
    assert matched() == [in_a_clip]
    _update("UPDATE agenda_items SET description = NULL WHERE meeting_id = %s", (s["links_meeting"],))
    assert matched() == []


def test_the_listing_reads_the_passage_from_the_minutes_when_cached_and_the_window_otherwise(linked, tmp_path):
    from docket.services.vote_number_recovery import list_links

    s = linked
    with db_cursor() as cur:
        paving = _item(cur, s["meeting_id"], "4", "A Resolution about paving")
        _number_link(cur, s["second"], paving)
        # Stored texts whose own passage is empty: one that begins at its tally, and a long one with no tally.
        at_tally = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-3", "Ayes: Abbott, Tate\nNays: None")
        no_tally = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-4", "y" * 400 + "z" * 1600)
        _number_link(cur, at_tally, s["A"])
        _number_link(cur, no_tally, s["A"])
    pairs = [(s["second"], paving), (s["X"], s["A"]), (at_tally, s["A"]), (no_tally, s["A"])]
    old = {"numbers": {}, "all_numbers": {}, "links": pairs}

    cached, window, tally_only, long_text = list_links(SLUG, pairs, s["cache"], old)
    assert cached["passage_source"] == "minutes"
    assert cached["passage_head"].lstrip().startswith("RESOLUTION NO. 1970-25")
    assert len(cached["passage_head"]) == 800 and len(cached["passage_tail"]) == 800
    assert cached["passage_tail"].rstrip().endswith("June 17, 2025, be amended")
    assert window["passage_source"] == "stored window"
    assert (window["passage_head"], window["passage_tail"]) == ("ITEM 7\na motion about paving Elm Street\n", "")
    assert tally_only["passage_source"] == "stored window"
    assert (tally_only["passage_head"], tally_only["passage_tail"]) == ("Ayes: Abbott, Tate\nNays: None", "")
    assert long_text["passage_source"] == "stored window"
    assert long_text["passage_head"] + long_text["passage_tail"] == "z" * 1600

    # Cached minutes that do not hold the vote, and minutes recorded as not read: the stored window.
    altered = s["raw"][1].replace("paving", "repaving", 1)
    _update("UPDATE votes SET raw_text = %s WHERE id = %s", (altered, s["second"]))
    not_found = list_links(SLUG, pairs[:1], s["cache"], old)[0]
    assert not_found["passage_source"] == "stored window"
    shown = not_found["passage_head"] + not_found["passage_tail"]
    assert shown.rstrip().endswith("June 17, 2025, be amended")
    assert "RESOLUTION NO. 1970-25" not in shown
    _update("UPDATE votes SET raw_text = %s WHERE id = %s", (s["raw"][1], s["second"]))
    assert list_links(SLUG, pairs[:1], s["cache"], old)[0]["passage_source"] == "minutes"
    (s["cache"] / f"minutes-{CLIP}.skip").write_text("no PDF with text came back\n")
    assert list_links(SLUG, pairs[:1], s["cache"], old)[0]["passage_source"] == "stored window"


def test_a_link_found_again_with_the_recovered_number_is_marked(linked, tmp_path, capsys):
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    s = linked
    _as_pdf_rows(s["links_meeting"])
    with db_cursor() as cur:
        amended = _item(cur, s["meeting_id"], "4", "A Resolution amending Resolution No. 1970-25")
        _number_link(cur, s["second"], amended)
    # A vote that holds the number its item cites is found again with the number it holds.
    holder = _linked_vote(s, RULES_TEXT, "A", number="1969-25", n=5)
    path = _old_file(tmp_path, [
        f"vote {s['second']}  970-25 -> NULL",
        f"vote {holder}  5-25 -> 1969-25",
        f"link not found again: vote {s['second']} item {amended}",
        f"link not found again: vote {holder} item {s['A']}",
        f"link not found again: vote {s['X']} item {s['A']}",
    ])
    old = read_old_numbers(path)
    first, second, third = list_links(SLUG, old["links"], s["cache"], old)
    assert (first["old"], first["now"], first["recovered"], first["found_again"]) == ("970-25", None, "1970-25", True)
    assert (second["old"], second["now"], second["recovered"], second["found_again"]) == (
        "5-25", "1969-25", None, True)
    assert (third["old"], third["old_in_file"], third["found_again"]) == (None, False, False)

    assert _script_main()(["links", "--city", SLUG, "--cache", str(s["cache"]), "--old-numbers", str(path),
                           "--out", str(tmp_path / "links.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "\nfound again with the number held or recovered=2\n" in out
    assert "\npassage from the minutes=1 from the stored window=2\n" in out
    assert (f"1. vote {s['second']} item {amended} 2025-12-02 clip {CLIP}: old 970-25 now NULL recovered 1970-25; "
            "active; found again yes; next match ") in out
    assert (f"2. vote {holder} item {s['A']} 2025-12-09 clip {LINK_CLIP}: old 5-25 now 1969-25; "
            f"active; found again yes; next match item {s['A']} by resolution_number (same item)\n") in out

    # Found again means this item: the number tier finding another item is no.
    _update("UPDATE agenda_items SET title = 'A Resolution about a park' WHERE id = %s", (amended,))
    with db_cursor() as cur:
        _item(cur, s["meeting_id"], "5", "A Resolution amending Resolution No. 1970-25")
    assert list_links(SLUG, old["links"][:1], s["cache"], old)[0]["found_again"] is False


def test_the_listing_says_how_each_link_stands(linked, tmp_path, capsys):
    s = linked
    _as_pdf_rows(s["links_meeting"])
    _update("UPDATE vote_agenda_items SET is_active = FALSE WHERE vote_id = %s", (s["Y"],))
    with db_cursor() as cur:
        other_meeting = _meeting(cur, s["other_city_id"], "9030")
        other_vote = _vote(cur, other_meeting, "9030-vote-1", X_TEXT)
        other_item = _item(cur, other_meeting, "7", "A Resolution about paving Elm Street")
        _number_link(cur, other_vote, other_item)
    path = _links_file(tmp_path, s, [
        f"link not found again: vote {s['X']} item {s['B']}",
        "link not found again: vote 99999991 item 99999992",
        f"link not found again: vote {other_vote} item {other_item}",
    ])
    assert _script_main()(["links", "--city", SLUG, "--cache", str(s["cache"]), "--old-numbers", str(path),
                           "--out", str(tmp_path / "links.jsonl")]) == 0
    out = capsys.readouterr().out
    assert out.startswith(
        "links in the old-numbers file=5\n"
        "still active=1 inactive=1 no such link=3\n"
    )
    assert "\nnext match: same item=1 another item=1 none=3 consent block=0\n" in out
    assert "\npassage from the minutes=0 from the stored window=3\n" in out
    assert f"2. vote {s['Y']} item {s['C']} 2025-12-09 clip {LINK_CLIP}: old 44-25 now NULL; inactive; " in out
    # X is still filed under item A, so the matcher would not take it up.
    assert (f"3. vote {s['X']} item {s['B']} 2025-12-09 clip {LINK_CLIP}: old 1969-25 now NULL; no such link; "
            "found again no; next match none\n") in out
    # A vote that does not exist, and a vote of another city, are not read.
    assert ("4. vote 99999991 item 99999992 unknown clip unknown: old unknown now unknown; no such link; "
            "found again no; next match none\n") in out
    assert (f"5. vote {other_vote} item {other_item} unknown clip unknown: old unknown now unknown; "
            "no such link; found again no; next match none\n") in out
    objects = [json.loads(row) for row in (tmp_path / "links.jsonl").read_text().splitlines()]
    assert objects[3]["vote_found"] is False and objects[3]["link"] is None and objects[3]["item"] is None
    assert objects[3]["passage_source"] is None
    assert objects[1]["link"]["is_active"] is False


def test_the_listing_writes_nothing(linked, tmp_path, capsys):
    s = linked
    path = _links_file(tmp_path, s)
    votes_before, links_before = _votes_checksum(), _links_checksum()
    assert _script_main()(["links", "--city", SLUG, "--cache", str(s["cache"]), "--old-numbers", str(path),
                           "--out", str(tmp_path / "links.jsonl")]) == 0
    assert "nothing written" not in capsys.readouterr().out
    assert (_votes_checksum(), _links_checksum()) == (votes_before, links_before)
    assert sorted(p.name for p in s["cache"].iterdir()) == [f"minutes-{CLIP}.txt"]


def test_links_and_deactivate_of_an_unknown_city_are_refused(linked, tmp_path, capsys):
    s = linked
    path = _links_file(tmp_path, s)
    assert _script_main()(["links", "--city", "no_such_city", "--cache", str(s["cache"]),
                           "--old-numbers", str(path), "--out", str(tmp_path / "links.jsonl")]) == 2
    assert "no_such_city" in capsys.readouterr().err
    rulings = _rulings_file(tmp_path, [f"- vote {s['X']} item {s['A']} | deactivate | another matter"])
    assert _script_main()(["deactivate", "--city", "no_such_city", "--rulings", str(rulings), "--apply"]) == 2
    assert "no_such_city" in capsys.readouterr().err
    assert _link_row(s["X"], s["A"])["is_active"] is True
    # With no ruling to deactivate the city is still looked up.
    kept = _rulings_file(tmp_path, [f"- vote {s['X']} item {s['A']} | keep | the same matter"])
    assert _script_main()(["deactivate", "--city", "no_such_city", "--rulings", str(kept)]) == 2
    capsys.readouterr()


# --- the rulings and the deactivation -----------------------------------------


def test_rulings_are_read_from_the_list_lines(tmp_path):
    from docket.services.vote_number_recovery import read_rulings

    path = _rulings_file(tmp_path, [
        "- vote 41 item 77 | keep | the passage names the same contractor | and amount",
        "- vote 42 item 78 | deactivate | a motion on the minutes; next match none",
    ])
    assert read_rulings(path) == [
        {"vote_id": 41, "item_id": 77, "ruling": "keep",
         "reason": "the passage names the same contractor | and amount"},
        {"vote_id": 42, "item_id": 78, "ruling": "deactivate",
         "reason": "a motion on the minutes; next match none"},
    ]


@pytest.mark.parametrize("bad", [
    "- vote 41 item 77 | remove | another matter",
    "- vote 41 item 77 | keep |",
    "- vote 41 item 77 | keep | ",
    "- vote 41 item 77 keep the same matter",
    "- vote forty item 77 | keep | the same matter",
    "- vote 41 item 77 | Keep | the same matter",
    "- vote 41 item 77 | deactivate | another matter\n- vote 41 item 77 | keep | the same matter",
])
def test_rulings_that_do_not_parse_are_refused(tmp_path, capsys, monkeypatch, bad):
    from docket.services import vote_number_recovery as recovery

    path = _rulings_file(tmp_path, ["- vote 40 item 76 | keep | the same matter", bad])
    # Six lines come before the list and one good ruling; the bad line is the last of what `bad` holds.
    line = 8 + bad.count("\n")
    with pytest.raises(ValueError, match=rf"line {line}\b"):
        recovery.read_rulings(path)

    def no_database():
        raise AssertionError("the database was opened for a rulings file that does not parse")

    monkeypatch.setattr(recovery, "db", no_database)
    assert _script_main()(["deactivate", "--city", SLUG, "--rulings", str(path), "--apply"]) == 2
    captured = capsys.readouterr()
    assert f"line {line}" in captured.err
    assert captured.out == ""


def _six_links(s: dict) -> dict:
    """One link of each state the deactivation reports, on the links meeting."""
    with db_cursor() as cur:
        manual = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-3", RULES_TEXT)
        _number_link(cur, manual, s["A"], manual=True)
        by_title = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-4", RULES_TEXT)
        _number_link(cur, by_title, s["A"], method="text_similarity")
        inactive = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-5", RULES_TEXT)
        _number_link(cur, inactive, s["A"], active=False)
        reader = _vote(cur, s["links_meeting"], "r-1", RULES_TEXT, reader="mobile")
        _number_link(cur, reader, s["A"])
        video = _vote(cur, s["links_meeting"], "v-1", RULES_TEXT, source="video_ocr")
        _number_link(cur, video, s["A"])
        other_meeting = _meeting(cur, s["other_city_id"], "9030")
        other_city = _vote(cur, other_meeting, "9030-vote-1", X_TEXT)
        other_item = _item(cur, other_meeting, "7", "A Resolution about paving Elm Street")
        _number_link(cur, other_city, other_item)
    return {"manual": (manual, s["A"]), "by_title": (by_title, s["A"]), "inactive": (inactive, s["A"]),
            "reader": (reader, s["A"]), "video": (video, s["A"]), "other_city": (other_city, other_item),
            "none": (s["X"], s["B"]), "live": (s["X"], s["A"])}


def test_deactivate_dry_run_reports_each_state_and_writes_nothing(linked, tmp_path, capsys):
    from docket.services.vote_number_recovery import deactivate_links

    s = linked
    six = _six_links(s)
    order = ["none", "reader", "video", "other_city", "manual", "by_title", "inactive", "live"]
    before = _links_checksum()
    result = deactivate_links(SLUG, [six[name] for name in order])
    assert result["deactivated"] == 0
    left_alone = f"not a first-writer minutes vote of {SLUG}, left alone"
    assert result["states"] == [
        {"vote_id": six[name][0], "item_id": six[name][1], "state": state}
        for name, state in zip(order, [
            "no such link", left_alone, left_alone, left_alone, "manual, left alone",
            "not a resolution_number link, left alone", "already inactive", "would deactivate",
        ])
    ]
    assert _links_checksum() == before

    rulings = _rulings_file(tmp_path, [
        f"- vote {six[name][0]} item {six[name][1]} | deactivate | another matter; next match none"
        for name in order
    ] + [f"- vote {s['Y']} item {s['C']} | keep | the same matter"])
    assert _script_main()(["deactivate", "--city", SLUG, "--rulings", str(rulings)]) == 0
    assert capsys.readouterr().out == (
        "rulings=9 keep=1 deactivate=8\n"
        f"vote {six['none'][0]} item {six['none'][1]}: no such link\n"
        f"vote {six['reader'][0]} item {six['reader'][1]}: {left_alone}\n"
        f"vote {six['video'][0]} item {six['video'][1]}: {left_alone}\n"
        f"vote {six['other_city'][0]} item {six['other_city'][1]}: {left_alone}\n"
        f"vote {six['manual'][0]} item {six['manual'][1]}: manual, left alone\n"
        f"vote {six['by_title'][0]} item {six['by_title'][1]}: not a resolution_number link, left alone\n"
        f"vote {six['inactive'][0]} item {six['inactive'][1]}: already inactive\n"
        f"vote {six['live'][0]} item {six['live'][1]}: would deactivate\n"
        "would deactivate=1\n"
        "nothing written\n"
    )
    assert _links_checksum() == before

    # A hidden link is reported as hidden whatever else it is: the matcher rewrites a hidden link's method.
    _update("UPDATE vote_agenda_items SET is_active = FALSE WHERE vote_id IN (%s, %s)",
            (six["manual"][0], six["by_title"][0]))
    states = deactivate_links(SLUG, [six["manual"], six["by_title"]])["states"]
    assert [row["state"] for row in states] == ["already inactive", "already inactive"]


def test_deactivate_is_one_statement_and_touches_only_the_ruled_links(linked, monkeypatch):
    from docket.services import vote_number_recovery as recovery

    s = linked
    six = _six_links(s)
    with db_cursor() as cur:
        # Links the statement must not reach: X's other number link, and another vote's number link to item A.
        _number_link(cur, s["X"], s["E"])
        bystander = _vote(cur, s["links_meeting"], f"{LINK_CLIP}-vote-8", RULES_TEXT)
        _number_link(cur, bystander, s["A"])
    ruled = ((s["X"], s["A"]), (s["Y"], s["C"]))
    others_before = _links_checksum(but=ruled)
    rows_before = [_link_row(*pair) for pair in ruled]

    class _RecordingRows(psycopg2.extras.RealDictCursor):
        def execute(self, query, vars=None):
            _Recording.statements.append(query if isinstance(query, str) else query.decode())
            return super().execute(query, vars)

    class _Connection:
        """The service names its own cursor class; every cursor it opens here records."""

        def __init__(self, conn):
            self.conn = conn

        def cursor(self, *args, **kwargs):
            return self.conn.cursor(cursor_factory=_RecordingRows)

    @contextmanager
    def recording_db():
        with db() as conn:
            yield _Connection(conn)

    _Recording.statements = []
    monkeypatch.setattr(recovery, "db", recording_db)
    result = recovery.deactivate_links(SLUG, list(ruled) + [six["none"]], apply=True)
    assert result["deactivated"] == 2
    assert [row["state"] for row in result["states"]] == ["would deactivate", "would deactivate", "no such link"]
    writes = [" ".join(q.split()) for q in _Recording.statements if not q.lstrip().upper().startswith("SELECT")]
    assert len(writes) == 1
    assert writes[0].startswith(
        "UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'number_ruling', updated_at = NOW() FROM (VALUES ")
    assert _links_checksum(but=ruled) == others_before
    assert _link_row(s["X"], s["E"])["is_active"] is True
    assert _link_row(bystander, s["A"])["is_active"] is True
    for pair, before in zip(ruled, rows_before):
        after = _link_row(*pair)
        assert after["is_active"] is False
        assert after["updated_at"] > before["updated_at"]
        # No other column is written, and no row is deleted.
        for column in ("match_method", "is_manual", "association_type", "match_confidence", "provisional",
                       "excerpt_context", "created_at"):
            assert after[column] == before[column]

    assert len(_Recording.statements) == 3  # the city, how the links stand, and the one write
    # With no pair no statement is run on the links, with the writing flag or without.
    _Recording.statements = []
    assert recovery.deactivate_links(SLUG, [], apply=True) == {"states": [], "deactivated": 0}
    assert recovery.deactivate_links(SLUG, []) == {"states": [], "deactivated": 0}
    assert len(_Recording.statements) == 2
    assert [q for q in _Recording.statements if "vote_agenda_items" in q] == []
    # Without the writing flag no statement but a SELECT is run.
    _Recording.statements = []
    recovery.deactivate_links(SLUG, [six["manual"]])
    assert len(_Recording.statements) == 2
    assert [q for q in _Recording.statements if not q.lstrip().upper().startswith("SELECT")] == []


def test_deactivate_leaves_a_manual_link_and_another_methods_link(linked):
    from docket.services.vote_number_recovery import deactivate_links

    s = linked
    six = _six_links(s)
    before = _links_checksum()
    names = ["manual", "by_title", "inactive", "reader", "video", "none"]
    result = deactivate_links(SLUG, [six[name] for name in names], apply=True)
    assert result["deactivated"] == 0
    # The hidden link is not written again either: its row, updated_at included, is as it was.
    assert _links_checksum() == before
    assert _link_row(*six["manual"])["is_active"] is True
    assert _link_row(*six["by_title"])["is_active"] is True
    assert _link_row(*six["reader"])["is_active"] is True
    assert _link_row(*six["video"])["is_active"] is True


def test_deactivate_does_not_reach_another_citys_link(linked):
    from docket.services.vote_number_recovery import deactivate_links

    s = linked
    six = _six_links(s)
    before = _links_checksum()
    result = deactivate_links(SLUG, [six["other_city"]], apply=True)
    assert result["deactivated"] == 0
    assert _link_row(*six["other_city"])["is_active"] is True
    assert _links_checksum() == before
    # Under its own city's name it is that city's to deactivate.
    assert deactivate_links(OTHER_SLUG, [six["other_city"]], apply=True)["deactivated"] == 1
    assert _link_row(*six["other_city"])["is_active"] is False


def test_the_matchers_next_run_after_a_deactivation(linked, tmp_path, capsys):
    from docket.analysis.vote_matcher import match_votes_for_meeting
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    s = linked
    _as_pdf_rows(s["links_meeting"])
    old = read_old_numbers(_links_file(tmp_path, s))
    x, y = list_links(SLUG, old["links"], s["cache"], old)
    rulings = _rulings_file(tmp_path, [
        f"- vote {s['X']} item {s['A']} | deactivate | a motion about paving; next match item {s['B']} "
        "by item_number (reads right)",
        f"- vote {s['Y']} item {s['C']} | deactivate | another matter; next match the same item, stays hidden",
    ])
    assert _script_main()(["deactivate", "--city", SLUG, "--rulings", str(rulings), "--apply"]) == 0
    assert capsys.readouterr().out.endswith("\ndeactivated=2\n")

    match_votes_for_meeting(s["links_meeting"])

    # X is filed under item B by the words of its title (the meeting is a clip, where the item-number
    # tier is not asked), and its link to A stays hidden: what the listing said.
    assert (x["next_match"]["item_id"], x["next_match"]["method"], x["next_match"]["same_item"]) == (
        s["B"], "text_similarity", False)
    assert _active_links(s["X"]) == [(s["B"], "text_similarity")]
    assert _link_row(s["X"], s["A"])["is_active"] is False
    # The matcher chose item C again for Y, and a link it chooses again stays hidden: Y is unfiled.
    assert (y["next_match"]["item_id"], y["next_match"]["same_item"]) == (s["C"], True)
    assert _active_links(s["Y"]) == []
    assert _link_row(s["Y"], s["C"])["is_active"] is False


WILL_HOLD_CLIP = "9031"
WILL_HOLD = (
    "RESOLUTION NO. 77-25\n" + _body("sewer")
    + "ITEM 7\nWhereupon Councilmember Abbott moved its adoption\n" + TALLY_OF_THREE
)


def _vote_that_will_hold_a_number(s: dict, tmp_path) -> dict:
    """A vote holding NULL whose minutes give it `77-25`, linked by number to item C.

    Item A's title holds `77-25`; the vote's stored text reads `ITEM 7`, which
    is item B's number. Returns the ids and the saved listing that names the link.
    """
    parsed = parse_minutes(WILL_HOLD).votes
    assert len(parsed) == 1 and own_number(parsed[0].raw_text) is None and "ITEM 7" in parsed[0].raw_text
    vote = _stored(s, WILL_HOLD_CLIP, WILL_HOLD, 0)
    with db_cursor() as cur:
        cur.execute("SELECT meeting_id FROM votes WHERE id = %s", (vote,))
        meeting = cur.fetchone()["meeting_id"]
        ids = {
            "vote": vote,
            "meeting": meeting,
            "A": _item(cur, meeting, "3", "A Resolution amending Resolution No. 77-25"),
            "B": _item(cur, meeting, "7", "A Resolution about paving Elm Street"),
            "C": _item(cur, meeting, "9", "A Resolution about a library roof"),
        }
        _number_link(cur, vote, ids["C"])
    ids["old"] = _old_file(tmp_path, [
        f"vote {vote}  9-25 -> NULL",
        f"link not found again: vote {vote} item {ids['C']}",
    ])
    return ids


def test_the_next_match_is_asked_with_the_number_the_vote_will_hold(seeded, tmp_path, capsys):
    """The recovery is applied before the links are hidden, so the matcher's number tier meets the recovered number.

    Before M7 the tiers were asked with the number stored now, NULL, and the
    listing said `item <B> by item_number` with or without a withhold file.
    Since plan `birmingham-vote-links-stop-the-damage`, M3, the item-number
    tier is not asked in a clip, and with no number the listing says `none`.
    """
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    ids = _vote_that_will_hold_a_number(seeded, tmp_path)
    _as_pdf_rows(ids["meeting"])
    old = read_old_numbers(ids["old"])
    record = list_links(SLUG, old["links"], seeded["cache"], old)[0]
    assert (record["now"], record["recovered"], record["found_again"]) == (None, "77-25", False)
    assert record["next_match"] == {"item_id": ids["A"], "item_number": "3",
                                    "title": "A Resolution amending Resolution No. 77-25",
                                    "method": "resolution_number", "same_item": False}

    command = ["links", "--city", SLUG, "--cache", str(seeded["cache"]), "--old-numbers", str(ids["old"]),
               "--out", str(tmp_path / "links.jsonl")]
    assert _script_main()(command) == 0
    assert capsys.readouterr().out.endswith(
        f"1. vote {ids['vote']} item {ids['C']} 2025-12-02 clip {WILL_HOLD_CLIP}: old 9-25 now NULL "
        f"recovered 77-25; active; found again no; next match item {ids['A']} by resolution_number\n")

    # A vote held back will hold what it holds now, and the tiers are asked with that.
    withhold = _withheld_file(tmp_path, [f"- vote {ids['vote']} | withhold | the motion is an appeal"])
    assert _script_main()(command + ["--withhold", str(withhold)]) == 0
    assert capsys.readouterr().out.endswith(
        f"1. vote {ids['vote']} item {ids['C']} 2025-12-02 clip {WILL_HOLD_CLIP}: old 9-25 now NULL; "
        "active; found again no; next match none\n")

    # A number the vote already holds is kept where nothing is recovered, and a recovered one goes before it.
    _update("UPDATE votes SET resolution_number = '77-25' WHERE id = %s", (ids["vote"],))
    held = list_links(SLUG, old["links"], seeded["cache"], old)[0]
    assert (held["now"], held["recovered"], held["next_match"]["item_id"]) == ("77-25", None, ids["A"])


def test_the_matchers_run_after_the_apply_and_the_deactivation_is_what_the_listing_said(seeded, tmp_path, capsys):
    from docket.analysis.vote_matcher import match_votes_for_meeting
    from docket.services.vote_number_recovery import list_links, read_old_numbers

    ids = _vote_that_will_hold_a_number(seeded, tmp_path)
    _as_pdf_rows(ids["meeting"])
    old = read_old_numbers(ids["old"])
    said = list_links(SLUG, old["links"], seeded["cache"], old)[0]["next_match"]
    main = _script_main()

    assert main(["apply", "--city", SLUG, "--cache", str(seeded["cache"]), "--old-numbers", str(ids["old"])]) == 0
    assert capsys.readouterr().out.endswith("\nupdated=1\n")
    assert _number(ids["vote"]) == "77-25"
    rulings = _rulings_file(tmp_path, [
        f"- vote {ids['vote']} item {ids['C']} | deactivate | another matter; next match item {ids['A']} "
        "by resolution_number (reads right)",
    ])
    assert main(["deactivate", "--city", SLUG, "--rulings", str(rulings), "--apply"]) == 0
    assert capsys.readouterr().out.endswith("\ndeactivated=1\n")

    match_votes_for_meeting(ids["meeting"])

    assert _active_links(ids["vote"]) == [(ids["A"], "resolution_number")]
    assert _link_row(ids["vote"], ids["C"])["is_active"] is False
    # What the listing said before either write.
    assert (said["item_id"], said["method"], said["same_item"]) == (ids["A"], "resolution_number", False)


def test_expect_counts_links_without_a_ruling(linked, tmp_path, capsys):
    s = linked
    expect = _links_file(tmp_path, s, [f"link not found again: vote {s['X']} item {s['E']}"])
    rulings = _rulings_file(tmp_path, [
        f"- vote {s['X']} item {s['A']} | keep | the same matter",
        f"- vote {s['Y']} item {s['B']} | keep | the same matter",
        f"- vote {s['Y']} item {s['D']} | deactivate | another matter; next match none",
    ])
    assert _script_main()(["deactivate", "--city", SLUG, "--rulings", str(rulings),
                           "--expect", str(expect)]) == 0
    assert capsys.readouterr().out == (
        "rulings=3 keep=2 deactivate=1\n"
        "links in the old-numbers file with no ruling=2\n"
        "rulings for a link the file does not name=2\n"
        f"vote {s['Y']} item {s['D']}: no such link\n"
        "would deactivate=0\n"
        "nothing written\n"
    )
    # Without --expect the two lines are not printed.
    assert _script_main()(["deactivate", "--city", SLUG, "--rulings", str(rulings)]) == 0
    assert "old-numbers file" not in capsys.readouterr().out


def test_the_runbooks_deactivation_first_run_and_second_run(linked, tmp_path, capsys):
    s = linked
    main = _script_main()
    expect = _links_file(tmp_path, s)
    rulings = _rulings_file(tmp_path, [
        f"- vote {s['X']} item {s['A']} | deactivate | a motion about paving; next match item {s['B']} "
        "by item_number (reads right)",
        f"- vote {s['Y']} item {s['C']} | deactivate | another matter; next match the same item, stays hidden",
    ])
    command = ["deactivate", "--city", SLUG, "--rulings", str(rulings), "--expect", str(expect)]

    before = _links_checksum()
    assert main(command) == 0
    assert capsys.readouterr().out == (
        "rulings=2 keep=0 deactivate=2\n"
        "links in the old-numbers file with no ruling=0\n"
        "rulings for a link the file does not name=0\n"
        f"vote {s['X']} item {s['A']}: would deactivate\n"
        f"vote {s['Y']} item {s['C']}: would deactivate\n"
        "would deactivate=2\n"
        "nothing written\n"
    )
    assert _links_checksum() == before

    assert main(command + ["--apply"]) == 0
    out = capsys.readouterr().out
    assert out.endswith("\nwould deactivate=2\ndeactivated=2\n")
    assert "nothing written" not in out
    assert _link_row(s["X"], s["A"])["is_active"] is False
    assert _link_row(s["Y"], s["C"])["is_active"] is False

    after_first = _links_checksum()
    assert main(command + ["--apply"]) == 0
    assert capsys.readouterr().out == (
        "rulings=2 keep=0 deactivate=2\n"
        "links in the old-numbers file with no ruling=0\n"
        "rulings for a link the file does not name=0\n"
        f"vote {s['X']} item {s['A']}: already inactive\n"
        f"vote {s['Y']} item {s['C']}: already inactive\n"
        "would deactivate=0\n"
        "deactivated=0\n"
    )
    assert _links_checksum() == after_first


def _reason(vote_id: int, item_id: int) -> tuple:
    """(is_active, deactivated_reason) of the pair's link."""
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active, deactivated_reason FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
            (vote_id, item_id),
        )
        row = cur.fetchone()
        return (row["is_active"], row["deactivated_reason"])


def test_a_deactivation_by_ruling_writes_its_reason(linked):
    """Plan `birmingham-vote-links-stop-the-damage`, M4: the link a ruling hides says so
    (`number_ruling`); a link the statement leaves alone is given no reason, a link hidden
    before among them, and the listing without the writing flag writes none."""
    from docket.services.vote_number_recovery import deactivate_links

    s = linked
    six = _six_links(s)
    left_alone = ["manual", "by_title", "inactive", "reader", "video", "other_city"]
    pairs = [six["live"]] + [six[name] for name in left_alone]

    assert deactivate_links(SLUG, pairs)["deactivated"] == 0
    assert _reason(*six["live"]) == (True, None)

    assert deactivate_links(SLUG, pairs, apply=True)["deactivated"] == 1
    assert _reason(*six["live"]) == (False, "number_ruling")
    assert {name: _reason(*six[name]) for name in left_alone} == {
        "manual": (True, None), "by_title": (True, None), "inactive": (False, None),
        "reader": (True, None), "video": (True, None), "other_city": (True, None)}


def test_the_next_match_of_a_meeting_before_2024_is_the_number_tiers_alone(linked, tmp_path):
    """For a meeting held before 2024-01-01 the matcher asks neither the shared-facts tier nor the
    title's-words tier, and the listing, which asks the matcher's one owner of the tier order with
    the meeting's date, foretells none of their links (plan `birmingham-vote-links-stop-the-damage`,
    M9). The matcher's own run does what each listing said."""
    from docket.analysis.vote_matcher import match_votes_for_meeting
    from docket.services.vote_number_recovery import _next_match, list_links

    # The date is the caller's to give: a call without it is refused, not answered by every tier.
    with pytest.raises(TypeError):
        _next_match({"id": 1, "resolution_number": None, "match_context": None, "raw_text": "a motion"},
                    [], set(), 1, [], archived=True)

    s = linked
    words = _linked_vote(s, "a motion about paving Elm Street" + QUIET_TALLY, "A", n=5)
    facts = _linked_vote(s, HOSPITAL_TEXT, "A", n=6)
    number = _linked_vote(s, RULES_TEXT, "B", number="1969-25", n=7)
    pairs = [(words, s["A"]), (facts, s["A"]), (number, s["B"])]
    old = {"numbers": {}, "all_numbers": {}, "links": pairs}
    _as_pdf_rows(s["links_meeting"])

    def said() -> list:
        matches = [record["next_match"] for record in list_links(SLUG, pairs, s["cache"], old)]
        return [match if match is None else (match["item_id"], match["method"]) for match in matches]

    def held_on(day: date) -> None:
        _update("UPDATE meetings SET meeting_date = %s WHERE id = %s", (day, s["links_meeting"]))

    def matched() -> list:
        """What the matcher does with each vote left with no link at all; the links it writes are taken away."""
        _update("DELETE FROM vote_agenda_items WHERE vote_id = ANY(%s)", ([words, facts, number],))
        match_votes_for_meeting(s["links_meeting"])
        filed = [(_active_links(vote) or [None])[0] for vote in (words, facts, number)]
        return filed

    as_before = [(s["B"], "text_similarity"), (s["D"], "structured_fact"), (s["A"], "resolution_number")]
    number_alone = [None, None, (s["A"], "resolution_number")]
    held_on(date(2024, 1, 1))
    on_the_first_day = said()
    held_on(date(2023, 12, 31))
    the_day_before = said()
    held_on(date(2010, 3, 2))
    in_2010 = said()
    assert (on_the_first_day, the_day_before, in_2010) == (as_before, number_alone, number_alone)

    # The matcher, on each side of the cut.
    assert matched() == number_alone
    held_on(date(2024, 1, 1))
    assert matched() == as_before


# --- the number tier is paused for a city before 2024 (plan birmingham-item-text-2008-2023, M1) ---


def _pause_this_city(monkeypatch) -> None:
    """The pause names Birmingham; these rows are under a city of this file's own, so the set
    the matcher reads is given that city's slug. The attribute must exist to be replaced."""
    from docket.analysis import vote_matcher

    assert "birmingham" in vote_matcher.NUMBER_TIER_PAUSED_CITIES
    monkeypatch.setattr(vote_matcher, "NUMBER_TIER_PAUSED_CITIES", frozenset({SLUG}))


def test_would_link_counts_no_vote_of_a_paused_citys_meeting_before_2024(seeded, capsys, monkeypatch):
    """`would_link` foretells the daily matching: a recovered number on an unlinked vote is tried
    by the number tier at the next run. Where that tier is paused (a meeting before 2024-01-01
    of a city the pause names) the run will not try it, and the forecast counts no such vote;
    the same vote in a meeting of 2024 is counted as before."""
    from docket.services.vote_number_recovery import plan_recovery

    _pause_this_city(monkeypatch)
    with db_cursor() as cur:
        item = _item(cur, seeded["meeting_id"], "4", "A Resolution amending Resolution No. 1970-25")

    for day in (date(2012, 6, 5), date(2023, 12, 31)):
        _update("UPDATE meetings SET meeting_date = %s WHERE id = %s", (day, seeded["meeting_id"]))
        plan = plan_recovery(SLUG, seeded["cache"])
        # The number is still recovered; only the forecast of a link is withheld.
        assert (_by_id(plan)[seeded["second"]]["outcome"], _by_id(plan)[seeded["second"]]["number"]) == (
            "recovered", "1970-25"), day
        assert _by_id(plan)[seeded["second"]]["would_link_item"] is None, day
        assert plan["counts"]["would_link"] == 0, day
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(seeded["cache"])]) == 0
    out = capsys.readouterr().out
    assert "\nunlinked votes the number tier would newly link=0\n" in out
    assert f"vote {seeded['second']} 2023-12-31 clip {CLIP}: recovered 1970-25\n" in out
    assert "would link item" not in out

    _update("UPDATE meetings SET meeting_date = %s WHERE id = %s", (date(2024, 1, 1), seeded["meeting_id"]))
    plan = plan_recovery(SLUG, seeded["cache"])
    assert _by_id(plan)[seeded["second"]]["would_link_item"] == item
    assert plan["counts"]["would_link"] == 1


def test_would_link_counts_a_vote_of_a_meeting_before_2024_of_a_city_not_paused(seeded):
    """The pause names its cities: under the set as it stands this file's city is not one, and
    a meeting of 2012 is forecast as before."""
    from docket.services.vote_number_recovery import plan_recovery

    with db_cursor() as cur:
        item = _item(cur, seeded["meeting_id"], "4", "A Resolution amending Resolution No. 1970-25")
    _update("UPDATE meetings SET meeting_date = %s WHERE id = %s", (date(2012, 6, 5), seeded["meeting_id"]))
    plan = plan_recovery(SLUG, seeded["cache"])
    assert _by_id(plan)[seeded["second"]]["would_link_item"] == item
    assert plan["counts"]["would_link"] == 1


def test_found_again_is_still_asked_of_a_standing_link_of_a_paused_citys_meeting_before_2024(
        linked, tmp_path, monkeypatch):
    """`found_again` is not a forecast: it asks whether the number a standing link was made by
    still names the link's item, and is asked of the number tier itself in a meeting of any
    year. The `next_match` beside it does foretell the daily matching, so for a meeting before
    2024-01-01 of a paused city it is None where the number alone would have named the item."""
    from docket.services.vote_number_recovery import _next_match, list_links

    # The city is the caller's to give, as the date is.
    with pytest.raises(TypeError):
        _next_match({"id": 1, "resolution_number": None, "match_context": None, "raw_text": "a motion"},
                    [], set(), 1, [], archived=True, meeting_date=date(2012, 6, 5))

    _pause_this_city(monkeypatch)
    s = linked
    _as_pdf_rows(s["links_meeting"])
    holder = _linked_vote(s, RULES_TEXT, "A", number="1969-25", n=5)
    pairs = [(holder, s["A"])]
    old = {"numbers": {}, "all_numbers": {}, "links": pairs}

    def said(day: date) -> tuple:
        _update("UPDATE meetings SET meeting_date = %s WHERE id = %s", (day, s["links_meeting"]))
        record = list_links(SLUG, pairs, s["cache"], old)[0]
        match = record["next_match"]
        return record["found_again"], match if match is None else (match["item_id"], match["method"])

    assert said(date(2012, 6, 5)) == (True, None)
    assert said(date(2023, 12, 31)) == (True, None)
    assert said(date(2024, 1, 1)) == (True, (s["A"], "resolution_number"))
