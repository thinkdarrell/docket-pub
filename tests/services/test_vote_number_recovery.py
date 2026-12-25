"""docket.services.vote_number_recovery: a vote's number read from the minutes themselves.

The correction of stored votes (`docket.services.vote_numbers`) reads the
excerpt stored with a vote, which begins 1,500 characters before the tally; a
heading further back is not in it. The recovery reads the whole minutes text
from a cache directory, finds the stored vote in it by its excerpt, and takes
the number the parser reads from the whole passage (plan
`birmingham-votes-carry-printed-numbers`, M1).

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
          source="minutes_text", reader=None) -> int:
    cur.execute(
        """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                              needs_review, resolution_number, raw_text, minutes_reader, video_timestamp)
           VALUES (%s, %s, %s, 'passed', 3, 0, 0, 'high', FALSE, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, external_id, source, number, raw_text, reader,
         10.0 if source == "video_ocr" else None),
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
        cur.execute("DELETE FROM municipalities WHERE slug IN (%s, %s)", (SLUG, OTHER_SLUG))


def _update(sql: str, params: tuple) -> None:
    with db_cursor() as cur:
        cur.execute(sql, params)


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
    from docket.services.vote_number_recovery import apply_recovery, plan_recovery

    cache = seeded["cache"]
    with db_cursor() as cur:
        not_fetched = _vote(cur, _meeting(cur, seeded["city_id"], "9003"), "9003-vote-1", BARE)
        not_served = _vote(cur, _meeting(cur, seeded["city_id"], "9004"), "9004-vote-1", BARE)
        no_link = _vote(cur, _meeting(cur, seeded["city_id"], "9005", minutes_url=None), "9005-vote-1", BARE)
    (cache / "minutes-9004.skip").write_text("no PDF text from the city\n")
    (cache / "minutes-9005.skip").write_text("no minutes link\n")

    plan = plan_recovery(SLUG, cache)
    votes = _by_id(plan)
    assert votes[not_fetched]["outcome"] == "minutes not fetched"
    assert votes[not_served]["outcome"] == "minutes not served"
    assert votes[no_link]["outcome"] == "no minutes link"
    counts = plan["counts"]
    assert (counts["not_fetched"], counts["not_served"], counts["no_minutes_link"]) == (1, 1, 1)
    assert counts["candidates"] == 5 and counts["meetings"] == 4
    assert apply_recovery(SLUG, plan) == 1
    assert {_number(v) for v in (not_fetched, not_served, no_link)} == {None}

    saved = cache / "passages.jsonl"
    assert _script_main()(["dry-run", "--city", SLUG, "--cache", str(cache), "--passages", str(saved)]) == 0
    out = capsys.readouterr().out
    # A passage is saved only for a vote that was found in the minutes (the second holds its number by now).
    assert [json.loads(row)["id"] for row in saved.read_text().splitlines()] == [seeded["third"]]
    assert "\nminutes not served=1\nno minutes link=1\nminutes not fetched=1\n" in out
    assert f"vote {not_fetched} 2025-12-02 clip 9003: minutes not fetched\n" in out
    assert f"vote {not_served} 2025-12-02 clip 9004: minutes not served\n" in out
    assert f"vote {no_link} 2025-12-02 clip 9005: no minutes link\n" in out


def test_a_skip_file_outranks_a_text_left_beside_it(seeded):
    from docket.services.vote_number_recovery import plan_recovery

    (seeded["cache"] / f"minutes-{CLIP}.skip").write_text("no PDF text from the city\n")
    assert {v["outcome"] for v in plan_recovery(SLUG, seeded["cache"])["votes"]} == {"minutes not served"}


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
    cache = seeded["cache"]
    with db_cursor() as cur:
        for clip, on, url in (("9003", date(2025, 1, 7), "default"), ("9004", date(2025, 2, 4), "default"),
                              ("9005", date(2025, 3, 4), "default"), ("9006", date(2025, 4, 1), None),
                              ("9008", date(2024, 12, 3), "default")):
            _vote(cur, _meeting(cur, seeded["city_id"], clip, on=on, minutes_url=url), f"{clip}-vote-1", BARE)
    (cache / "minutes-9003.txt").write_text("cached before\n")
    (cache / "minutes-9004.skip").write_text("no PDF text from the city\n")
    fake = _FakeAdapter({_url("9005"): "Minutes of March 4\r\nAyes: A\n"})
    built = _fake_adapter(monkeypatch, fake)

    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(cache), "--delay", "0"]) == 0
    out = capsys.readouterr().out
    assert out == (
        "2024-12-03 clip 9008 skipped: no PDF text from the city\n"
        "2025-01-07 clip 9003 cached\n"
        "2025-02-04 clip 9004 skipped: no PDF text from the city\n"
        "2025-03-04 clip 9005 fetched\n"
        "2025-04-01 clip 9006 skipped: no minutes link\n"
        f"2025-12-02 clip {CLIP} cached\n"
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
    assert (cache / "minutes-9008.skip").read_text().strip() == "no PDF text from the city"
    assert (cache / "minutes-9006.skip").read_text().strip() == "no minutes link"
    assert (cache / "minutes-9003.txt").read_text() == "cached before\n"

    # A second run asks for nothing.
    fake.calls.clear()
    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(cache)]) == 0
    assert capsys.readouterr().out.endswith("meetings=6 fetched=0 cached=3 skipped=3\n")
    assert fake.calls == []

    # --retry-skipped asks the skipped ones again, and not the one with no link.
    fake.texts[_url("9004")] = "Minutes of February 4\n"
    assert _script_main()(["fetch", "--city", SLUG, "--cache", str(cache), "--retry-skipped",
                           "--delay", "3.5"]) == 0
    out = capsys.readouterr().out
    assert "2025-02-04 clip 9004 fetched\n" in out
    assert "2025-04-01 clip 9006 skipped: no minutes link\n" in out
    assert out.endswith("meetings=6 fetched=1 cached=3 skipped=2\n")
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
    old = _old_file(tmp_path, [
        f"vote {seeded['second']}  970-25 -> NULL",
        f"vote {seeded['third']}  55-25 -> NULL",
    ])
    out_file, passages_file = tmp_path / "recovery-dry-run.txt", tmp_path / "recovery-passages.jsonl"

    before = _votes_checksum()
    assert main(["dry-run", "--city", SLUG, "--cache", cache, "--old-numbers", str(old),
                 "--out", str(out_file), "--passages", str(passages_file)]) == 0
    out = capsys.readouterr().out
    line = "a motion to carry out what Resolution No. 55-25 directed, which motion prevailed"
    assert out == (
        f"city={SLUG} candidates=2 not in the old-numbers file=0\n"
        "meetings=1\n"
        "recovered=1 (same as the old number=0, differs from the old number=1, no old number=0)\n"
        "no heading in the passage=1\n"
        "vote not found in the text=0\n"
        "minutes not served=0\n"
        "no minutes link=0\n"
        "minutes not fetched=0\n"
        "unlinked votes the number tier would newly link=0\n"
        f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25 (old 970-25)\n"
        f"vote {seeded['third']} 2025-12-02 clip {CLIP}: no heading in the passage (old 55-25; its line: {line})\n"
        "nothing written\n"
    )
    assert _votes_checksum() == before
    # The saved listing is what was printed, less the last line.
    assert out_file.read_text() + "nothing written\n" == out
    passages = [json.loads(row) for row in passages_file.read_text().splitlines()]
    assert [(p["id"], p["outcome"], p["number"], p["old"]) for p in passages] == [
        (seeded["second"], "recovered", "1970-25", "970-25"),
        (seeded["third"], "no heading in the passage", None, "55-25"),
    ]
    assert set(passages[0]) == {"id", "outcome", "number", "old", "clip", "meeting_date",
                                "passage_head", "passage_tail"}
    assert (passages[0]["clip"], passages[0]["meeting_date"]) == (CLIP, "2025-12-02")
    assert passages[0]["passage_head"].lstrip().startswith("RESOLUTION NO. 1970-25")
    assert passages[0]["passage_tail"].rstrip().endswith("be amended")

    assert main(["apply", "--city", SLUG, "--cache", cache, "--old-numbers", str(old)]) == 0
    out = capsys.readouterr().out
    assert "recovered=1 (same as the old number=0, differs from the old number=1, no old number=0)\n" in out
    assert f"vote {seeded['second']} 2025-12-02 clip {CLIP}: recovered 1970-25 (old 970-25)\n" in out
    assert out.endswith("\nupdated=1\n")
    assert "nothing written" not in out
    assert (_number(seeded["second"]), _number(seeded["third"])) == ("1970-25", None)

    # The older correction, run after the recovery, leaves the recovered number alone.
    assert correct_main(["--city", SLUG]) == 0
    out = capsys.readouterr().out
    assert "\nchanged=0\n" in out
    assert "\nset to NULL=0 (whole passage read)\n" in out
    assert "\nset from NULL=0\n" in out
    assert ("\nown tally only and no heading in the stored text, left alone=2 "
            "(holding NULL=1, holding a number=1)\n") in out
    assert out.endswith("nothing written\n")
    assert correct_main(["--city", SLUG, "--apply"]) == 0
    assert capsys.readouterr().out.endswith("updated=0\n")
    assert _number(seeded["second"]) == "1970-25"

    assert main(["apply", "--city", SLUG, "--cache", cache, "--old-numbers", str(old)]) == 0
    assert capsys.readouterr().out.endswith("\nupdated=0\n")
    assert _number(seeded["second"]) == "1970-25"
