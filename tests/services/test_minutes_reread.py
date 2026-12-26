"""docket.services.minutes_reread: the stored Birmingham minutes votes read again from the city's minutes.

The minutes reader gives one vote for each printed tally
(`docket.analysis.minutes_parser`, plan `birmingham-votes-end-at-their-own-tally`,
M1). The votes stored before that hold what the reading before it gave: a
block that ran past its own tally, or the line after an empty `Nays:` line
taken for the nays. `detect` names the stored votes whose counts are not the
tally their own stored text prints, from the database alone; `compare_texts`
compares the two readings on saved minutes texts and needs no database (M2).

Every row here is stored under a city of this file's own and deleted after.
The minutes texts are built here; no test makes a network request. The
service's names are imported inside each test, so the file collects before the
service exists. Runs in the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

from datetime import date

import pytest

from docket.analysis.minutes_parser import parse_minutes, votes_as_first_read
from docket.db import db_cursor

SLUG = "test_minutes_reread"
OTHER_SLUG = "test_minutes_reread_other"

# --- the built texts (plan `birmingham-votes-end-at-their-own-tally`, Artifacts and Notes) ---

NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"
EIGHT = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Tyson"
PRE = (
    "RESOLUTION NO. 1953-13\n"
    "BE IT RESOLVED that the application for a liquor license be and is NOT approved.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its\n"
    "adoption, which motion was seconded by Councilmember Tyson, and upon the roll being\n"
    "called the vote was as follows:\n"
)
NEXT = (
    "RESOLUTION NO. 1954-13\n"
    "BE IT RESOLVED by the Council of the City of Birmingham that the claim be paid.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Scales moved its\n"
    "adoption, which motion was seconded by Councilmember Abbott, and upon the roll being\n"
    "called the vote was as follows:\n"
    f"Ayes: {NINE}\n"
    "Nays: None\n"
    "The President of the Council announced that the ayes had it.\n"
)
DECL = "The President declared the resolution adopted.\n"
FORM_A = PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
FORM_D = PRE + f"Ayes: {NINE}\nNays: None\n" + DECL + NEXT
FORM_F = PRE + f"Ayes: {NINE}\n" + DECL + NEXT
FORM_G = (PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL
          + PRE.replace("1953", "1952") + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL + NEXT)
FORM_H = PRE + f"Ayes: {NINE}\nNays:\n" + DECL + NEXT
FORM_I = PRE + f"Ayes: {EIGHT}\nNays:\nAbstained: Scales\n" + DECL + NEXT
FORM_J = PRE + f"Ayes: {NINE}\nNays: None\nAbstained:\n" + DECL + NEXT
FORM_K = NEXT.rstrip("\n").rsplit("\n", 1)[0]      # ends "Nays: None" with no line end
FORM_L = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales\nNays: Hoyt\n" + DECL + NEXT
FORM_M = PRE + f"Ayes: {NINE}\nAyes:\nNays: None\n" + DECL + NEXT
# Built for this file, each for one clause of the comparison of the two readings.
# An empty Abstained line before a line `None`: the names are the same and the block ends a line earlier.
FORM_Q = PRE + f"Ayes: {NINE}\nNays: None\nAbstained:\nNone\n" + DECL + NEXT
# A repeated label and an empty Nays line before the clerk's sentence: a block of two labels.
FORM_R = PRE + f"Ayes: {NINE}\nAyes:\nNays:\n" + DECL + NEXT
# An empty Nays line before a line `None`: both readings read it the same.
FORM_S = PRE + f"Ayes: {NINE}\nNays:\nNone\n" + DECL + NEXT
# A Nays label at the end of the Ayes line and a second one further on: the
# first reading's ayes ran to the second, so its ayes are not the rule's.
FORM_T = PRE + "Ayes: Abbott, Austin Nays:\nHoyt\nThe motion carried.\nNays: None\n" + DECL + NEXT


def _filler(subject: str, lines: int = 26) -> str:
    """At least 1,700 characters of ordinary sentences, so a window of 1,500 lies inside it."""
    text = "".join(
        f"Section {i}. The Mayor is authorized to execute the {subject} agreement as presented.\n"
        for i in range(1, lines + 1)
    )
    assert len(text) >= 1700
    return text


# More than 200 characters that two votes of one text both stand after, so
# the 200 characters stored as a vote's context stand twice in its text.
SHARED = (
    "The following resolution was introduced by the Chair of the Budget and Finance Committee,\n"
    "who moved its adoption, which motion was seconded by the Chair of the Public Safety Committee,\n"
    "and after the City Clerk had read it in full and the Council had heard from the Mayor,\n"
)
PREAMBLE = "the vote was as follows:\n"
# A merged block of the first reading whose context also stands before a
# tally the block swallowed: the vote's own tally is 9-0, the swallowed 2-1.
CONTEXT_INSIDE_THE_BLOCK = (
    _filler("paving") + SHARED + PREAMBLE + f"Ayes: {NINE} Nays:\nNone\n"
    + SHARED + PREAMBLE + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL + NEXT
)
# An ordinary vote (9-0) whose context also stands earlier in its window,
# before the vote before it (2-1).
CONTEXT_EARLIER_IN_THE_WINDOW = (
    _filler("drainage") + SHARED + PREAMBLE + "Ayes: Abbott, Austin\nNays: Hoyt\n"
    + SHARED + PREAMBLE + f"Ayes: {NINE}\nNays: None\n" + DECL
)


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


def _meeting(cur, city_id: int, clip: str, on: date) -> int:
    cur.execute(
        "SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s", (city_id, clip))
    row = cur.fetchone()
    if row:
        return row["id"]
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type,
                                 source_url, minutes_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x', %s) RETURNING id""",
        (city_id, clip, on, f"http://city.invalid/minutes/{clip}"),
    )
    return cur.fetchone()["id"]


def _row(s: dict, clip: str, n: int, counts: tuple[int, int, int], raw_text, match_context, *,
         on=date(2013, 10, 8), city="city_id", source="minutes_text", reader=None) -> int:
    """One stored vote with the counts, the text and the context given."""
    with db_cursor() as cur:
        meeting_id = _meeting(cur, s[city], clip, on)
        cur.execute(
            """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                                  needs_review, raw_text, minutes_reader, video_timestamp, match_context)
               VALUES (%s, %s, %s, 'passed', %s, %s, %s, 'high', FALSE, %s, %s, %s, %s) RETURNING id""",
            (meeting_id, f"{clip}-vote-{n}", source, *counts, raw_text, reader,
             10.0 if source == "video_ocr" else None, match_context),
        )
        return cur.fetchone()["id"]


def _stored(s: dict, clip: str, vote, n: int, **kwargs) -> int:
    """A parsed vote stored as ingest stores it: its counts, its text, the last 200 characters of its context."""
    counts = (len(vote.ayes), len(vote.nays), len(vote.abstentions))
    return _row(s, clip, n, counts, vote.raw_text, vote.context[-200:], **kwargs)


def _first_read(s: dict, clip: str, text: str, **kwargs) -> list[int]:
    """Every vote of the reading before the tally rule, stored: a meeting as production holds it."""
    return [_stored(s, clip, vote, n, **kwargs) for n, vote in enumerate(votes_as_first_read(text), 1)]


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug IN (%s, %s))",
            (SLUG, OTHER_SLUG),
        )
        cur.execute("DELETE FROM municipalities WHERE slug IN (%s, %s)", (SLUG, OTHER_SLUG))


def _checksum(table: str) -> str:
    with db_cursor() as cur:
        cur.execute(f"SELECT md5(COALESCE(string_agg(t::text, '|' ORDER BY t.id), '')) AS h FROM {table} t")
        return cur.fetchone()["h"]


@pytest.fixture
def seeded():
    """Two cities of this file's own and no vote."""
    _delete_cities()
    s: dict = {}
    with db_cursor() as cur:
        s["city_id"] = _city(cur, SLUG)
        s["other_city_id"] = _city(cur, OTHER_SLUG)
    yield s
    _delete_cities()


def _by_id(found: dict) -> dict:
    return {vote["id"]: vote for vote in found["votes"]}


def _cache(tmp_path, name: str, texts: dict[str, str]):
    cache = tmp_path / name
    cache.mkdir()
    for clip, text in texts.items():
        (cache / f"minutes-{clip}.txt").write_bytes(text.encode("utf-8"))
    return cache


def _script_main():
    from scripts.reread_minutes_votes import main

    return main


# --- detect -------------------------------------------------------------------


def test_detect_names_a_vote_whose_stored_tally_is_not_its_own_texts(seeded):
    from docket.services.minutes_reread import detect

    # The fixture's own premises: what the first reading stored for each form.
    assert [(len(v.ayes), len(v.nays), len(v.abstentions)) for v in votes_as_first_read(FORM_A)] == [
        (36, 0, 0), (9, 0, 0)]
    assert [(len(v.ayes), len(v.nays), len(v.abstentions)) for v in votes_as_first_read(FORM_H)] == [
        (9, 2, 0), (9, 0, 0)]
    assert [(len(v.ayes), len(v.nays), len(v.abstentions)) for v in votes_as_first_read(FORM_J)] == [
        (9, 0, 2), (9, 0, 0)]
    merged, after_merged = _first_read(seeded, "7001", FORM_A, on=date(2013, 10, 8))
    sentence, after_sentence = _first_read(seeded, "7002", FORM_H, on=date(2013, 10, 1))
    abstained, after_abstained = _first_read(seeded, "7003", FORM_J, on=date(2013, 10, 15))
    ordinary = _first_read(seeded, "7004", FORM_D, on=date(2013, 10, 22))

    found = detect(SLUG)
    assert found["slug"] == SLUG
    # In the order of the meetings' dates.
    assert [vote["id"] for vote in found["votes"]] == [sentence, merged, abstained]
    votes = _by_id(found)
    # A block that ran past its own tally: the ayes are not the text's.
    assert votes[merged]["stored"] == (36, 0, 0) and votes[merged]["read"] == (9, 0, 0)
    assert (votes[merged]["clip"], votes[merged]["meeting_date"]) == ("7001", date(2013, 10, 8))
    # The clerk's sentence after an empty Nays line: only the nays are not the text's.
    assert votes[sentence]["stored"] == (9, 2, 0) and votes[sentence]["read"] == (9, 0, 0)
    # The same sentence after an empty Abstained line: only the abstentions are not.
    assert votes[abstained]["stored"] == (9, 0, 2) and votes[abstained]["read"] == (9, 0, 0)
    for vote_id in (after_merged, after_sentence, after_abstained, *ordinary):
        assert vote_id not in votes
    assert found["counts"] == {
        "votes_read": 8, "suspect": 3, "no_nays_of_its_own": 0, "cannot_tell": 0, "meetings": 3,
    }


def test_detect_names_a_vote_whose_ayes_line_has_no_nays_of_its_own(seeded):
    from docket.services.minutes_reread import detect

    first = votes_as_first_read(FORM_F)
    assert [(len(v.ayes), len(v.nays)) for v in first] == [(35, 0), (9, 0)]
    # The rule reads no vote at the first label: its Ayes line has no Nays line before the next vote's.
    assert [v.tally_start for v in parse_minutes(FORM_F).votes] == [first[1].tally_start]
    no_nays, after = _first_read(seeded, "7011", FORM_F)
    # A second suspect in the same meeting, of the other kind.
    sentence = _stored(seeded, "7011", votes_as_first_read(FORM_H)[0], 3)
    # A text that holds its context and no Ayes label after it: no vote is read there either.
    no_label = _row(seeded, "7011", 4, (3, 0, 0), "a motion to suspend the rules\nwhich motion prevailed\n",
                    "a motion to suspend the rules")

    found = detect(SLUG)
    votes = _by_id(found)
    assert set(votes) == {no_nays, sentence, no_label}
    assert votes[no_nays]["stored"] == (35, 0, 0)
    assert votes[no_nays]["read"] is None
    assert votes[no_label]["read"] is None
    assert votes[sentence]["read"] == (9, 0, 0)
    assert found["counts"] == {
        "votes_read": 4, "suspect": 3, "no_nays_of_its_own": 2, "cannot_tell": 0, "meetings": 1,
    }


def test_detect_leaves_a_member_printed_twice(seeded):
    from docket.services.minutes_reread import detect

    first = votes_as_first_read(FORM_L)
    assert "Hoyt" in first[0].ayes and first[0].nays == ["Hoyt"]
    _first_read(seeded, "7021", FORM_L)
    # The same member twice among the ayes, as the clerk printed it.
    twice = "a motion to suspend the rules\nAyes: Abbott, Abbott, Austin\nNays: None\n" + DECL
    assert parse_minutes(twice).votes[0].ayes == ["Abbott", "Abbott", "Austin"]
    _first_read(seeded, "7022", twice)

    found = detect(SLUG)
    assert found["votes"] == []
    assert found["counts"] == {
        "votes_read": 3, "suspect": 0, "no_nays_of_its_own": 0, "cannot_tell": 0, "meetings": 0,
    }


def test_detect_reads_only_first_writer_minutes_votes_of_the_city(seeded):
    from docket.services.minutes_reread import detect

    merged = votes_as_first_read(FORM_A)[0]
    mine = _stored(seeded, "7031", merged, 1)
    # The same merged text stored by another reader, from a video, and under another city.
    _stored(seeded, "7031", merged, 2, reader="mobile_minutes_v1")
    _stored(seeded, "7031", merged, 3, source="video_ocr")
    theirs = _stored(seeded, "7032", merged, 1, city="other_city_id")

    found = detect(SLUG)
    assert [vote["id"] for vote in found["votes"]] == [mine]
    assert found["counts"]["votes_read"] == 1
    other = detect(OTHER_SLUG)
    assert [vote["id"] for vote in other["votes"]] == [theirs]
    assert other["slug"] == OTHER_SLUG and other["counts"]["votes_read"] == 1
    with pytest.raises(ValueError, match="no_such_city"):
        detect("no_such_city")


def test_detect_finds_the_own_tally_after_the_context_at_the_windows_end(seeded):
    from docket.services.minutes_reread import detect

    # A merged row whose stored context also stands before a tally its block swallowed.
    merged = votes_as_first_read(CONTEXT_INSIDE_THE_BLOCK)[0]
    context = merged.context[-200:]
    assert len(merged.ayes) > 9 and merged.raw_text.count(context) == 2
    ends = [merged.raw_text.find(context) + 200, merged.raw_text.rfind(context) + 200]
    assert ends[0] <= 1505 < ends[1]
    merged_id = _stored(seeded, "7041", merged, 1)

    # An ordinary row whose stored context also stands earlier in its window.
    earlier, ordinary = parse_minutes(CONTEXT_EARLIER_IN_THE_WINDOW).votes
    context = ordinary.context[-200:]
    assert (len(earlier.ayes), len(earlier.nays)) == (2, 1) and (len(ordinary.ayes), len(ordinary.nays)) == (9, 0)
    assert ordinary.raw_text.count(context) == 2
    assert ordinary.raw_text.find(context) + 200 < ordinary.raw_text.rfind(context) + 200 <= 1505
    _stored(seeded, "7042", ordinary, 2)

    # A text whose context ends nowhere within the window's length: the first occurrence is taken.
    late = _filler("library") + SHARED + f"Ayes: {NINE}\nNays: None\n" + SHARED + "Ayes: Abbott, Austin\nNays: Hoyt\n"
    assert late.find(SHARED[-200:]) + 200 > 1505
    _row(seeded, "7043", 1, (9, 0, 0), late, SHARED[-200:])

    found = detect(SLUG)
    votes = _by_id(found)
    # Read at its own tally (9-0), not at the swallowed one (2-1); the others are their own tallies.
    assert set(votes) == {merged_id}
    assert votes[merged_id]["read"] == (9, 0, 0)
    assert found["counts"]["votes_read"] == 3 and found["counts"]["cannot_tell"] == 0


def test_detect_cannot_tell_a_vote_with_no_text_or_no_context(seeded):
    from docket.services.minutes_reread import detect

    merged = votes_as_first_read(FORM_A)[0]
    context = merged.context[-200:]
    wrong = (36, 0, 0)
    _row(seeded, "7051", 1, wrong, None, context)
    _row(seeded, "7051", 2, wrong, "", context)
    _row(seeded, "7051", 3, wrong, merged.raw_text, None)
    _row(seeded, "7051", 4, wrong, merged.raw_text, "")
    _row(seeded, "7051", 5, wrong, merged.raw_text, "words the text does not hold")
    suspect = _row(seeded, "7051", 6, wrong, merged.raw_text, context)

    found = detect(SLUG)
    assert [vote["id"] for vote in found["votes"]] == [suspect]
    assert found["counts"] == {
        "votes_read": 6, "suspect": 1, "no_nays_of_its_own": 0, "cannot_tell": 5, "meetings": 1,
    }


# --- the two readings on saved texts, without a database ------------------------


def test_texts_counts_each_kind_and_the_check_line(tmp_path, monkeypatch):
    from docket.services import minutes_reread
    from docket.services.minutes_reread import compare_texts

    # No database: the comparison reads the directory and nothing else.
    def no_database(*args, **kwargs):
        raise AssertionError("compare_texts opened the database")

    monkeypatch.setattr(minutes_reread, "db", no_database)

    cache = _cache(tmp_path, "cache", {"1152": FORM_A, "20": FORM_D, "383": FORM_G, "1142": FORM_H})
    (cache / "minutes-77.skip").write_text("no minutes link\n")
    (cache / "notes.txt").write_text(FORM_A)
    compared = compare_texts(cache)
    assert compared["counts"] == {
        "texts": 4, "first": 8, "new": 9,
        "same": 3, "tally_differs": 3, "text_only": 2, "no_longer_read": 0, "added": 1,
        "empty_nays": 1, "other_block": 0, "added_and_no_tally_differs": 0,
    }
    # One row for each text, in the order of the clips' numbers.
    assert [text["clip"] for text in compared["texts"]] == ["20", "383", "1142", "1152"]
    rows = {text["clip"]: text for text in compared["texts"]}
    assert rows["20"] == {
        "clip": "20", "first": 2, "new": 2, "same": 2, "tally_differs": 0, "text_only": 0,
        "no_longer_read": 0, "added": 0, "empty_nays": 0, "other_block": 0,
    }
    assert rows["1152"] == {
        "clip": "1152", "first": 2, "new": 2, "same": 0, "tally_differs": 1, "text_only": 1,
        "no_longer_read": 0, "added": 0, "empty_nays": 0, "other_block": 0,
    }
    assert rows["383"] == {
        "clip": "383", "first": 2, "new": 3, "same": 0, "tally_differs": 1, "text_only": 1,
        "no_longer_read": 0, "added": 1, "empty_nays": 0, "other_block": 0,
    }
    assert rows["1142"] == {
        "clip": "1142", "first": 2, "new": 2, "same": 1, "tally_differs": 1, "text_only": 0,
        "no_longer_read": 0, "added": 0, "empty_nays": 1, "other_block": 0,
    }

    # The kinds the four forms above do not show.
    others = _cache(tmp_path, "others", {
        "1": FORM_F, "2": FORM_J, "3": FORM_K, "4": FORM_I, "5": FORM_M,
        "6": FORM_Q, "7": FORM_R, "8": FORM_S, "9": FORM_T, "x1": FORM_D,
    })
    compared = compare_texts(others)
    # A clip that is no number comes after those that are.
    assert [text["clip"] for text in compared["texts"]] == ["1", "2", "3", "4", "5", "6", "7", "8", "9", "x1"]
    rows = {text["clip"]: text for text in compared["texts"]}
    # F: the first label is read by the first reading and by the rule not at all.
    assert (rows["1"]["no_longer_read"], rows["1"]["text_only"], rows["1"]["tally_differs"]) == (1, 1, 0)
    # J: a block of one tally read differently, and its Nays line is not empty: the check line counts it.
    assert (rows["2"]["tally_differs"], rows["2"]["empty_nays"], rows["2"]["other_block"]) == (1, 0, 1)
    # K: a vote only the rule reads, in a text with no tally that differs.
    assert (rows["3"]["first"], rows["3"]["new"], rows["3"]["added"]) == (0, 1, 1)
    # I: the line after the empty Nays line is an abstention; the ayes are the same.
    assert (rows["4"]["tally_differs"], rows["4"]["empty_nays"], rows["4"]["other_block"]) == (1, 1, 0)
    # M: a repeated label; the names are the same and the number is not, and the block holds two labels.
    assert (rows["5"]["same"], rows["5"]["text_only"], rows["5"]["other_block"]) == (1, 1, 0)
    # Q: the names are the same, the context is the same, and the text is not: the check line counts it.
    first, new = votes_as_first_read(FORM_Q)[0], parse_minutes(FORM_Q).votes[0]
    assert first.context == new.context and first.raw_text != new.raw_text
    assert (rows["6"]["same"], rows["6"]["text_only"], rows["6"]["other_block"]) == (1, 1, 1)
    # R: the clerk's sentence was read as the nays, but the block holds two labels: neither count takes it.
    assert (rows["7"]["tally_differs"], rows["7"]["empty_nays"], rows["7"]["other_block"]) == (1, 0, 0)
    # S: an empty Nays line that both readings read the same is not of the empty-Nays kind.
    assert (rows["8"]["same"], rows["8"]["empty_nays"], rows["8"]["other_block"]) == (2, 0, 0)
    # T: the line after the first Nays label is empty, but the ayes are not the rule's: the check line counts it.
    assert (rows["9"]["tally_differs"], rows["9"]["empty_nays"], rows["9"]["other_block"]) == (1, 0, 1)
    assert compared["counts"] == {
        "texts": 10, "first": 18, "new": 18,
        "same": 10, "tally_differs": 4, "text_only": 3, "no_longer_read": 1, "added": 1,
        "empty_nays": 1, "other_block": 3, "added_and_no_tally_differs": 1,
    }


# --- the script ---------------------------------------------------------------


def test_the_script_prints_detect_and_texts_and_writes_nothing(seeded, tmp_path, capsys):
    main = _script_main()
    merged, _ = _first_read(seeded, "7061", FORM_A, on=date(2013, 10, 8))
    no_nays, _ = _first_read(seeded, "7062", FORM_F, on=date(2013, 10, 15))
    _row(seeded, "7062", 3, (9, 0, 0), None, None, on=date(2013, 10, 15))
    out_file = tmp_path / "detect.txt"
    before = {table: _checksum(table) for table in ("votes", "member_votes", "vote_agenda_items", "meetings")}

    assert main(["detect", "--city", SLUG, "--out", str(out_file)]) == 0
    out = capsys.readouterr().out
    assert out == (
        f"city={SLUG} votes read=5\n"
        "stored tally is not its own text's=2 (no Nays line of its own=1)\n"
        "cannot tell, no context in the stored text=1\n"
        "meetings=2\n"
        f"vote {merged} 2013-10-08 clip 7061: stored 36-0-0, its own tally reads 9-0-0\n"
        f"vote {no_nays} 2013-10-15 clip 7062: stored 35-0-0, its own Ayes line has no Nays line of its own\n"
    )
    assert out_file.read_text() == out
    # Without --out nothing is saved and the same is printed.
    assert main(["detect", "--city", SLUG]) == 0
    assert capsys.readouterr().out == out

    cache = _cache(tmp_path, "cache", {"1152": FORM_A, "20": FORM_D, "383": FORM_G, "1142": FORM_H})
    assert main(["texts", "--cache", str(cache)]) == 0
    assert capsys.readouterr().out == (
        "clip 383: first reading=2 tally rule=3 same=0 tally differs=1 text only=1 no longer read=0 added=1\n"
        "clip 1142: first reading=2 tally rule=2 same=1 tally differs=1 text only=0 no longer read=0 added=0\n"
        "clip 1152: first reading=2 tally rule=2 same=0 tally differs=1 text only=1 no longer read=0 added=0\n"
        "texts=4 first reading=8 tally rule=9\n"
        "same=3 tally differs=3 text only=2 no longer read=0 added=1\n"
        "votes of one tally whose empty Nays line was followed by words=1\n"
        "other block-pattern votes of one tally read differently=0\n"
        "texts with an added vote and no tally that differs=0\n"
    )
    # A text only the rule reads a vote in has its line too.
    only_added = _cache(tmp_path, "only-added", {"3": FORM_K})
    assert main(["texts", "--cache", str(only_added)]) == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        "clip 3: first reading=0 tally rule=1 same=0 tally differs=0 text only=0 no longer read=0 added=1"
    )

    assert {table: _checksum(table) for table in before} == before

    # An unknown city, a cache that is no directory, and a missing --city each exit 2.
    assert main(["detect", "--city", "no_such_city"]) == 2
    assert "no_such_city" in capsys.readouterr().err
    assert main(["texts", "--cache", str(tmp_path / "no-such-directory")]) == 2
    assert "no-such-directory" in capsys.readouterr().err
    with pytest.raises(SystemExit) as refused:
        main(["detect"])
    assert refused.value.code == 2
    assert "the following arguments are required: --city" in capsys.readouterr().err
