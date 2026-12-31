"""docket.services.minutes_reread: the stored Birmingham minutes votes read again from the city's minutes.

The minutes reader gives one vote for each printed tally
(`docket.analysis.minutes_parser`, plan `birmingham-votes-end-at-their-own-tally`,
M1). The votes stored before that hold what the reading before it gave: a
block that ran past its own tally, or the line after an empty `Nays:` line
taken for the nays. `detect` names the stored votes whose counts are not the
tally their own stored text prints, from the database alone; `compare_texts`
compares the two readings on saved minutes texts and needs no database (M2).
`fetch` keeps the minutes of the named or detected meetings in the cache, and
`plan_reread` pairs each stored vote of a meeting with the votes its minutes
print and says what would be written; neither writes a row (M3). The plan also
says which links of a corrected vote are kept and which are hidden, and
`apply_reread` writes a meeting in at most five statements (M4). A meeting
whose stored votes are word for word another day's meeting's is not read until
the operator names which of the two holds the wrong minutes, and `plan_removal`
and `apply_removal` remove that meeting's votes (M5).

Every row here is stored under a city of this file's own and deleted after.
The minutes texts are built here; no test makes a network request. The
service's names are imported inside each test, so the file collects before the
service exists. Runs in the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import json
from dataclasses import replace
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

_FILLER_PAVING = "".join(
    f"Section {i}. The Mayor is authorized to execute the paving agreement as presented.\n" for i in range(1, 27)
)
assert len(_FILLER_PAVING) >= 1700

# Built for the plan of the re-read (M3). A roll call with one member absent,
# and two meetings whose tallies name the eight present.
ROLL = (
    "Present on Roll Call: Council President Abbott\n"
    "Councilmembers Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Tyson\n"
    "Absent: Scales\n\n"
)
NEXT8 = NEXT.replace(NINE, EIGHT)
ROLL_A = ROLL + PRE + f"Ayes: {EIGHT} Nays:\nNone\n" + DECL + NEXT8
ROLL_D = ROLL + PRE + f"Ayes: {EIGHT}\nNays: None\n" + DECL + NEXT8
# A merged block whose first vote's own passage holds two headings, and one whose passage holds none.
SEVERAL = "RESOLUTION NO. 10-13\nBE IT RESOLVED that the first claim be paid.\n" + FORM_A
NO_HEADING = (
    "Councilmember Hoyt moved to suspend the rules, and upon the roll being called the vote was as follows:\n"
    f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
)
# The same number on two heading lines is one heading number.
SAME_TWICE = "RESOLUTION NO. 1953-13\nBE IT RESOLVED that the claim be paid as amended.\n" + FORM_A
# Form G with a second heading in the passage of the vote the merged block swallowed.
SWALLOWED_SEVERAL = (
    PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL
    + "RESOLUTION NO. 20-13\nBE IT RESOLVED that the second claim be paid.\n"
    + PRE.replace("1953", "1952") + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL + NEXT
)
# Form A after more text than a vote's window holds, as minutes are: the window of the second vote
# begins at its preamble under the rule and at its label under the first reading, so the texts differ.
LONG_A = _FILLER_PAVING + FORM_A
LONG_G = _FILLER_PAVING + FORM_G
# One passage three times over, each after more text than a window holds: the first two votes share a stored text.
REPEATED = (_FILLER_PAVING + PRE + f"Ayes: {NINE}\nNays: None\n" + DECL) * 3
# Form C of the plan: a repeated empty label on the Nays line, then the next vote; the first reading merged them.
FORM_C = PRE + f"Ayes: {NINE}\nAyes: Nays: None\n" + DECL + NEXT
# A roll call that lists nobody absent, which the reader gives as the absent member `None`.
ROLL_NONE_A = ROLL.replace("Absent: Scales", "Absent: None") + FORM_A
# A word that is no member's name among the ayes of the vote a merged block begins with.
WITH_A_WORD = PRE + "Ayes: Abbott, Austin, William, William Nays:\nNone\n" + DECL + NEXT


def _own(text: str, clip: str) -> str:
    """A built text as one meeting's own minutes: the same votes, and a last line no other meeting's text holds.

    Two meetings of different days seeded from one text hold each other's votes word for word, and the
    re-read reads neither (M5); a test whose meetings are to be read gives each its own text with this.
    """
    return f"{text}Minute book entry {clip}.\n"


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


def _seed(s: dict, clip: str, text: str, *, on: date, reading: str = "first", without=()) -> list[int]:
    """A meeting's votes stored through `raw_votes_from_parse`, as ingest stores them: `votes_as_first_read`
    for a meeting as production holds it (the default), or the tally rule's.

    A member row is stored only for a name on the roster, as production's rows are; `without` names
    positions and members to store no row for.
    """
    from docket.adapters.granicus import raw_votes_from_parse

    result = parse_minutes(text)
    if reading == "first":
        result = replace(result, votes=votes_as_first_read(text))
    ids = []
    with db_cursor() as cur:
        meeting_id = _meeting(cur, s["city_id"], clip, on)
        for raw in raw_votes_from_parse(result, clip):
            cur.execute(
                """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                                      needs_review, raw_text, match_context, resolution_number)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s, %s) RETURNING id""",
                (meeting_id, raw.external_id, raw.source, raw.result, raw.yeas, raw.nays, raw.abstentions,
                 raw.confidence, raw.raw_text, raw.match_context, raw.resolution_number),
            )
            vote_id = cur.fetchone()["id"]
            ids.append(vote_id)
            for member in raw.member_votes:
                member_id = s["members"].get(member["member"])
                if member_id is None or member["vote"] in without or member["member"] in without:
                    continue
                cur.execute(
                    "INSERT INTO member_votes (vote_id, council_member_id, member_name, position) "
                    "VALUES (%s, %s, %s, %s)",
                    (vote_id, member_id, member["member"], member["vote"]),
                )
    return ids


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


def _checksum(table: str) -> str:
    with db_cursor() as cur:
        cur.execute(f"SELECT md5(COALESCE(string_agg(t::text, '|' ORDER BY t.id), '')) AS h FROM {table} t")
        return cur.fetchone()["h"]


@pytest.fixture
def seeded():
    """Two cities of this file's own, the first with a council of nine, and no vote."""
    _delete_cities()
    s: dict = {"members": {}}
    with db_cursor() as cur:
        s["city_id"] = _city(cur, SLUG)
        s["other_city_id"] = _city(cur, OTHER_SLUG)
        for surname in NINE.split(", "):
            cur.execute(
                "INSERT INTO council_members (municipality_id, name, active) VALUES (%s, %s, TRUE) RETURNING id",
                (s["city_id"], f"Pat {surname}"),
            )
            s["members"][surname] = cur.fetchone()["id"]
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


# --- the fetch (M3) -------------------------------------------------------------

SKIP_NO_TEXT = "no PDF with text came back (the city served none, or the request failed)"


def _url(clip: str) -> str:
    return f"http://city.invalid/minutes/{clip}"


class _FakeAdapter:
    """Stands where the city's adapter does: records each request and answers from a dict."""

    def __init__(self, texts: dict):
        self.texts = texts
        self.calls: list[str] = []

    def fetch_minutes_text(self, meeting):
        self.calls.append(meeting.minutes_url)
        return self.texts.get(meeting.minutes_url)


def _fake_adapter(monkeypatch, fake) -> list:
    from docket.services import vote_number_recovery as recovery

    built: list = []

    def get_adapter(adapter_class, slug, config):
        built.append((adapter_class, slug, config))
        return fake

    monkeypatch.setattr(recovery, "get_adapter", get_adapter)
    return built


def test_fetch_asks_only_for_meetings_not_cached(seeded, tmp_path, monkeypatch):
    from docket.services.minutes_reread import fetch

    # Stored out of the order of their dates: the meetings are read in date order.
    _first_read(seeded, "7103", FORM_G, on=date(2013, 10, 15))
    _first_read(seeded, "7101", FORM_A, on=date(2013, 10, 1))
    _first_read(seeded, "7102", FORM_H, on=date(2013, 10, 8))
    # An ordinary meeting is not detected, and another city's is not this city's.
    _first_read(seeded, "7104", FORM_D, on=date(2013, 10, 22))
    _first_read(seeded, "7105", FORM_A, on=date(2013, 10, 29), city="other_city_id")
    cache = _cache(tmp_path, "cache", {"7101": FORM_A})
    fake = _FakeAdapter({_url("7102"): FORM_H})
    built = _fake_adapter(monkeypatch, fake)

    rows = fetch(SLUG, cache, delay=0.5)
    assert rows == [
        {"clip": "7101", "meeting_date": date(2013, 10, 1), "status": "cached", "reason": None},
        {"clip": "7102", "meeting_date": date(2013, 10, 8), "status": "fetched", "reason": None},
        {"clip": "7103", "meeting_date": date(2013, 10, 15), "status": "skipped", "reason": SKIP_NO_TEXT},
    ]
    assert fake.calls == [_url("7102"), _url("7103")]
    assert (cache / "minutes-7102.txt").read_bytes() == FORM_H.encode("utf-8")
    assert (cache / "minutes-7103.skip").exists()
    # The city's own adapter, and never less than two seconds between requests.
    assert [(adapter_class, slug) for adapter_class, slug, _ in built] == [("GranicusAdapter", SLUG)]
    assert built[0][2]["delay"] == 2.0

    # A second run asks for nothing; a meeting recorded as skipped is asked for again only on request.
    fake.calls.clear()
    assert [row["status"] for row in fetch(SLUG, cache)] == ["cached", "cached", "skipped"]
    assert fake.calls == []
    fetch(SLUG, cache, retry_skipped=True, delay=3.5)
    assert fake.calls == [_url("7103")]
    assert built[-1][2]["delay"] == 3.5


def test_fetch_of_named_clips_only(seeded, tmp_path, monkeypatch):
    from docket.services.minutes_reread import fetch

    _first_read(seeded, "7111", FORM_A, on=date(2013, 10, 1))
    _first_read(seeded, "7114", FORM_D, on=date(2013, 10, 22))
    _first_read(seeded, "7112", FORM_H, on=date(2013, 10, 8))
    _first_read(seeded, "7115", FORM_A, on=date(2013, 10, 29), city="other_city_id")
    cache = tmp_path / "cache"
    fake = _FakeAdapter({_url("7112"): FORM_H, _url("7114"): FORM_D})
    _fake_adapter(monkeypatch, fake)

    # The named meetings in date order, detected or not; a detected meeting not named is not asked for.
    rows = fetch(SLUG, cache, ["7114", "7112"])
    assert [(row["clip"], row["status"]) for row in rows] == [("7112", "fetched"), ("7114", "fetched")]
    assert fake.calls == [_url("7112"), _url("7114")]
    assert not (cache / "minutes-7111.txt").exists()

    # A clip the city holds no meeting for is refused before anything is asked.
    fake.calls.clear()
    (cache / "minutes-7112.txt").unlink()
    with pytest.raises(ValueError, match="7999"):
        fetch(SLUG, cache, ["7112", "7999"])
    with pytest.raises(ValueError, match="7115"):
        fetch(SLUG, cache, ["7115"])
    with pytest.raises(ValueError, match="no_such_city"):
        fetch("no_such_city", cache, ["7112"])
    assert fake.calls == []


# --- the plan of the re-read (M3) -------------------------------------------------


def _counts(**given) -> dict:
    counts = dict.fromkeys((
        "meetings", "minutes_read", "not_fetched", "not_read", "no_minutes_link",
        "shares_its_minutes", "named_as_not_its_minutes",
        "stored_votes", "unchanged", "tally_corrected", "count_corrected", "text_corrected", "new",
        "left_alone", "no_nays_of_its_own", "already_stored", "not_found",
        "not_stored", "meetings_not_written",
        "number_kept", "number_changed", "number_set_to_null", "number_set_from_null", "number_withheld",
        "links_kept", "links_to_deactivate", "links_manual", "links_inactive",
    ), 0)
    assert set(given) <= set(counts)
    counts.update(given)
    return counts


def _tally(vote) -> tuple:
    return len(vote.ayes), len(vote.nays), len(vote.abstentions), vote.result


def _meeting_of(plan: dict, clip: str) -> dict:
    return next(meeting for meeting in plan["meetings"] if meeting["clip"] == clip)


def _entry(plan: dict, vote_id: int) -> dict:
    return next(vote for meeting in plan["meetings"] for vote in meeting["votes"] if vote["id"] == vote_id)


def _kinds_of(plan: dict, clip: str) -> list:
    return [(vote["id"], vote["kind"], vote["after_id"]) for vote in _meeting_of(plan, clip)["votes"]]


def _member_rows(s: dict, names: str, position: str) -> list[dict]:
    return [{"member_name": name, "position": position, "council_member_id": s["members"][name]}
            for name in names.split(", ")]


def _number(plan: dict, vote_id: int) -> tuple:
    entry = _entry(plan, vote_id)
    return (entry["number_old"], entry["number_new"], entry["number_change"], entry["number_note"],
            entry["headings"])


def _set_number(vote_id: int, number) -> None:
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET resolution_number = %s WHERE id = %s", (number, vote_id))


def _lines(plan: dict) -> list[str]:
    from scripts.reread_minutes_votes import reread_listing

    return reread_listing(plan)


NOT_STORED = "not stored, outside any stored block"
# What the line of a tally-corrected vote ends with in a meeting that holds no agenda item (M4).
NO_LINKS = "; links kept 0, to deactivate 0; next match none"


def test_plan_pairs_a_merged_row_with_its_first_tally_and_keeps_its_id(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    first, new = votes_as_first_read(ROLL_A), parse_minutes(ROLL_A).votes
    assert len(first[0].ayes) > 8 and [_tally(vote) for vote in new] == [(8, 0, 0, "passed")] * 2
    assert parse_minutes(ROLL_A).attendance[-1].absent == ["Scales"]
    merged, after = _seed(seeded, "7201", ROLL_A, on=date(2013, 10, 8))
    word, _ = _seed(seeded, "7202", WITH_A_WORD, on=date(2013, 10, 15))
    assert parse_minutes(ROLL_NONE_A).attendance[-1].absent == ["None"]
    nobody, _ = _seed(seeded, "7203", ROLL_NONE_A, on=date(2013, 10, 22))
    cache = _cache(tmp_path, "cache", {"7201": ROLL_A, "7202": WITH_A_WORD, "7203": ROLL_NONE_A})

    plan = plan_reread(SLUG, cache)
    assert plan["slug"] == SLUG
    assert [(m["clip"], m["meeting_date"], m["state"], m["write"], m["stored_votes"]) for m in plan["meetings"]] == [
        ("7201", date(2013, 10, 8), "minutes read", True, 2),
        ("7202", date(2013, 10, 15), "minutes read", True, 2),
        ("7203", date(2013, 10, 22), "minutes read", True, 2),
    ]
    # The stored row is the vote at its block's first tally, and keeps its id.
    assert _kinds_of(plan, "7201") == [(merged, "tally corrected", None), (after, "text corrected", None)]
    entry = _entry(plan, merged)
    assert entry["stored"] == (len(first[0].ayes), 0, 0, "passed") and entry["read"] == (8, 0, 0, "passed")
    assert (entry["clip"], entry["meeting_date"], entry["reason"], entry["spanned"]) == (
        "7201", date(2013, 10, 8), None, 2)
    # What is written is what ingest would store for the vote; the text the plan read is kept beside it.
    assert entry["stored_text"] == first[0].raw_text != entry["raw_text"]
    assert entry["raw_text"] == new[0].raw_text and entry["match_context"] == new[0].context[-200:]
    assert (entry["ayes"], entry["nays"], entry["abstentions"]) == (EIGHT.split(", "), [], [])
    assert _number(plan, merged) == ("1954-13", "1953-13", "changed", None, ["1953-13"])
    # A row for each name read, and one for the member the roll call lists as absent.
    assert entry["members"] == _member_rows(seeded, EIGHT, "yea") + _member_rows(seeded, "Scales", "absent")
    assert entry["unresolved"] == [] and entry["absent_unresolved"] == []
    assert entry["tally_text"] == f"Ayes: {EIGHT} Nays:\nNone\n"
    assert entry["motion"] == (ROLL + PRE)[-400:]

    # A word that is no member's name is counted, named once, and given no row.
    entry = _entry(plan, word)
    assert entry["read"] == (4, 0, 0, "passed") and entry["ayes"] == ["Abbott", "Austin", "William", "William"]
    assert entry["members"] == _member_rows(seeded, "Abbott, Austin", "yea")
    assert entry["unresolved"] == ["William"] and entry["absent_unresolved"] == []
    # The absent member `None` of a roll call with nobody absent gets no row and is kept apart.
    entry = _entry(plan, nobody)
    assert entry["members"] == _member_rows(seeded, NINE, "yea")
    assert entry["unresolved"] == [] and entry["absent_unresolved"] == ["None"]
    assert plan["counts"] == _counts(
        meetings=3, minutes_read=3, stored_votes=6, tally_corrected=3, text_corrected=3, number_changed=3)
    # (No item is stored for these meetings: each corrected vote has no link and no next match.)
    assert _lines(plan)[8:] == [
        "2013-10-08 clip 7201: minutes read",
        (f"vote {merged}: tally corrected {len(first[0].ayes)}-0-0 passed -> 8-0-0 passed; "
         f"number 1954-13 -> 1953-13{NO_LINKS}"),
        f"vote {after}: text corrected",
        "2013-10-15 clip 7202: minutes read",
        (f"vote {word}: tally corrected {len(votes_as_first_read(WITH_A_WORD)[0].ayes)}-0-0 passed -> 4-0-0 passed; "
         f"number 1954-13 -> 1953-13{NO_LINKS}; not on the roster: William"),
        f"vote {word + 1}: text corrected",
        "2013-10-22 clip 7203: minutes read",
        f"vote {nobody}: tally corrected 36-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13{NO_LINKS}",
        f"vote {nobody + 1}: text corrected",
    ]


def test_plan_calls_a_swallowed_tally_stored_nowhere_a_new_vote(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    # After more text than a window holds, as minutes are: no two votes of the meeting share a stored text.
    parsed = parse_minutes(LONG_G).votes
    assert len({vote.raw_text for vote in parsed + votes_as_first_read(LONG_G)}) == 5
    assert [_tally(vote) for vote in parsed] == [(9, 0, 0, "passed"), (2, 1, 0, "passed"), (9, 0, 0, "passed")]
    merged, after = _seed(seeded, "7211", LONG_G, on=date(2013, 10, 8))
    cache = _cache(tmp_path, "cache", {"7211": LONG_G})

    plan = plan_reread(SLUG, cache)
    # In the order of the minutes: the vote the block swallowed stands between the two stored ones.
    assert _kinds_of(plan, "7211") == [
        (merged, "tally corrected", None), (None, "new", merged), (after, "text corrected", None)]
    new = _meeting_of(plan, "7211")["votes"][1]
    assert new["stored"] is None and new["stored_text"] is None and new["read"] == (2, 1, 0, "passed")
    assert new["raw_text"] == parsed[1].raw_text and new["match_context"] == parsed[1].context[-200:]
    assert (new["number_old"], new["number_new"], new["number_change"], new["number_note"], new["headings"]) == (
        None, "1952-13", None, None, ["1952-13"])
    assert new["members"] == _member_rows(seeded, "Abbott, Austin", "yea") + _member_rows(seeded, "Hoyt", "nay")
    assert new["unresolved"] == []
    assert new["tally_text"] == "Ayes: Abbott, Austin Nays:\nHoyt\n"
    # How many labels the stored block held: its own, the swallowed vote's and the next vote's.
    assert _entry(plan, merged)["spanned"] == 3 and new["spanned"] == 3
    assert plan["counts"] == _counts(
        meetings=1, minutes_read=1, stored_votes=2, tally_corrected=1, text_corrected=1, new=1, number_changed=1)

    # A member is resolved on the meeting's day: one whose term had ended is named and gets no row.
    with db_cursor() as cur:
        cur.execute("UPDATE council_members SET term_end = %s WHERE id = %s",
                    (date(2013, 1, 1), seeded["members"]["Hoyt"]))
    new = _meeting_of(plan_reread(SLUG, cache), "7211")["votes"][1]
    assert new["members"] == _member_rows(seeded, "Abbott, Austin", "yea")
    assert new["unresolved"] == ["Hoyt"] and new["read"] == (2, 1, 0, "passed")


def test_plan_calls_a_row_whose_window_moved_text_corrected(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    first, new = votes_as_first_read(LONG_A)[1], parse_minutes(LONG_A).votes[1]
    assert first.read_by == "bare" and (first.ayes, first.nays) == (new.ayes, new.nays)
    assert first.raw_text != new.raw_text and first.context[-200:] != new.context[-200:]
    _, after = _seed(seeded, "7221", LONG_A, on=date(2013, 10, 8))
    # An ordinary meeting whose stored texts differ from the minutes' in white space alone.
    spaced = [
        _row(seeded, "7222", n, _tally(vote)[:3], vote.raw_text.replace("\n", "  \n"), vote.context[-200:],
             on=date(2013, 10, 15))
        for n, vote in enumerate(parse_minutes(FORM_D).votes, 1)
    ]
    cache = _cache(tmp_path, "cache", {"7221": LONG_A, "7222": FORM_D})

    plan = plan_reread(SLUG, cache, ["7221", "7222"])
    entry = _entry(plan, after)
    assert entry["kind"] == "text corrected" and entry["spanned"] == 1
    assert entry["stored"] == entry["read"] == (9, 0, 0, "passed")
    assert entry["stored_text"] == first.raw_text
    assert entry["raw_text"] == new.raw_text and entry["match_context"] == new.context[-200:]
    # Its counts, members and number do not change, and are not planned.
    assert entry["members"] is None
    assert _number(plan, after) == ("1954-13", None, None, None, None)
    for vote_id in spaced:
        entry = _entry(plan, vote_id)
        assert (entry["kind"], entry["raw_text"], entry["match_context"]) == ("unchanged", None, None)
    assert plan["counts"] == _counts(
        meetings=2, minutes_read=2, stored_votes=4, unchanged=2, tally_corrected=1, text_corrected=1,
        number_changed=1)


def test_plan_leaves_an_ordinary_meeting_unchanged(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread, planned_writes

    ids = _seed(seeded, "7231", FORM_D, on=date(2013, 10, 8))
    # The same text stored from a video and by another reader: neither is a first-writer minutes vote.
    ordinary = parse_minutes(FORM_D).votes[0]
    _stored(seeded, "7231", ordinary, 3, on=date(2013, 10, 8), source="video_ocr")
    _stored(seeded, "7231", ordinary, 4, on=date(2013, 10, 8), reader="mobile_minutes_v1")
    # Two votes of one meeting that share a stored text, stored out of the order their numbers give.
    repeated = parse_minutes(REPEATED).votes
    assert repeated[0].raw_text == repeated[1].raw_text != repeated[2].raw_text
    second = _stored(seeded, "7232", repeated[1], 2, on=date(2013, 10, 15))
    first = _stored(seeded, "7232", repeated[0], 1, on=date(2013, 10, 15))
    third = _stored(seeded, "7232", repeated[2], 3, on=date(2013, 10, 15))
    assert second < first
    cache = _cache(tmp_path, "cache", {"7231": FORM_D, "7232": REPEATED})

    plan = plan_reread(SLUG, cache, ["7231"])
    assert _kinds_of(plan, "7231") == [(ids[0], "unchanged", None), (ids[1], "unchanged", None)]
    for vote_id in ids:
        entry = _entry(plan, vote_id)
        assert (entry["raw_text"], entry["match_context"], entry["members"], entry["number_change"]) == (
            None, None, None, None)
        assert entry["stored"] == entry["read"] == (9, 0, 0, "passed")
    assert plan["counts"] == _counts(meetings=1, minutes_read=1, stored_votes=2, unchanged=2)
    assert planned_writes(plan) == []
    # An unchanged vote has no line of its own.
    assert _lines(plan)[8:] == ["2013-10-08 clip 7231: minutes read"]
    # Rows that share a text are paired with the votes in order: by the number their external id ends in.
    assert _kinds_of(plan_reread(SLUG, cache, ["7232"]), "7232") == [
        (first, "unchanged", None), (second, "unchanged", None), (third, "unchanged", None)]

    # With no clip named only the detected meetings are read, and this one is not detected.
    plan = plan_reread(SLUG, cache)
    assert plan["meetings"] == [] and plan["counts"] == _counts()
    with pytest.raises(ValueError, match="7999"):
        plan_reread(SLUG, cache, ["7231", "7999"])
    with pytest.raises(ValueError, match="no_such_city"):
        plan_reread("no_such_city", cache)


def test_plan_leaves_alone_a_row_not_found_and_a_row_with_no_nays_of_its_own(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread, planned_writes
    from scripts.reread_minutes_votes import reread_passages

    no_nays, after = _seed(seeded, "7241", FORM_F, on=date(2013, 10, 8))
    stray = _row(seeded, "7241", 3, (1, 0, 0), "words no vote of these minutes holds\nAyes: Abbott\nNays: None\n",
                 "words no vote of these minutes holds", on=date(2013, 10, 8))
    # One vote stored twice: as the rule reads it, and as the first reading did.
    rule_second, first_second = parse_minutes(LONG_A).votes[1], votes_as_first_read(LONG_A)[1]
    assert rule_second.tally_start == first_second.tally_start and rule_second.raw_text != first_second.raw_text
    kept = _stored(seeded, "7242", rule_second, 1, on=date(2013, 10, 15))
    twin = _stored(seeded, "7242", first_second, 2, on=date(2013, 10, 15))
    cache = _cache(tmp_path, "cache", {"7241": FORM_F, "7242": LONG_A})

    plan = plan_reread(SLUG, cache, ["7241", "7242"])
    entry = _entry(plan, no_nays)
    assert (entry["kind"], entry["reason"], entry["read"]) == ("left alone", "no Nays line of its own", None)
    assert (entry["raw_text"], entry["match_context"], entry["members"], entry["number_change"]) == (
        None, None, None, None)
    assert _entry(plan, after)["kind"] == "text corrected"
    entry = _entry(plan, stray)
    assert (entry["kind"], entry["reason"], entry["read"]) == ("left alone", "not found in the minutes", None)
    assert _entry(plan, kept)["kind"] == "unchanged"
    entry = _entry(plan, twin)
    assert (entry["kind"], entry["reason"]) == ("left alone", f"already stored as vote {kept}")
    assert entry["raw_text"] is None and entry["members"] is None
    # The row not found comes last: it has no place in the minutes.
    assert _kinds_of(plan, "7241") == [
        (no_nays, "left alone", None), (after, "text corrected", None), (stray, "left alone", None)]
    assert plan["counts"] == _counts(
        meetings=2, minutes_read=2, stored_votes=5, unchanged=1, text_corrected=1,
        left_alone=3, no_nays_of_its_own=1, already_stored=1, not_found=1,
        not_stored=1, meetings_not_written=1)
    lines = _lines(plan)
    assert lines[3] == (
        "left alone=3 (no Nays line of its own=1, already stored as another vote=1, not found in the minutes=1)")
    assert lines[8:] == [
        "2013-10-08 clip 7241: not written, a stored vote was not found",
        f"vote {no_nays}: left alone, no Nays line of its own",
        f"vote {after}: text corrected",
        f"vote {stray}: left alone, not found in the minutes",
        "2013-10-15 clip 7242: minutes read",
        f"{NOT_STORED}: before every stored vote, 9-0-0 passed",
        f"vote {twin}: left alone, already stored as vote {kept}",
    ]
    # A vote left alone is not written, and is among the passages a person reads.
    assert planned_writes(plan) == []
    assert [(p["id"], p["kind"], p["reason"]) for p in map(json.loads, reread_passages(plan))] == [
        (no_nays, "left alone", "no Nays line of its own"),
        (stray, "left alone", "not found in the minutes"),
        (twin, "left alone", f"already stored as vote {kept}"),
    ]


def test_plan_number_is_the_one_heading_and_null_for_several(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    for text in (FORM_A, SEVERAL, NO_HEADING, SAME_TWICE, SWALLOWED_SEVERAL):
        assert votes_as_first_read(text)[0].resolution_number == "1954-13"
    changed, _ = _seed(seeded, "7251", FORM_A, on=date(2013, 10, 1))
    several, _ = _seed(seeded, "7252", SEVERAL, on=date(2013, 10, 2))
    none, _ = _seed(seeded, "7253", NO_HEADING, on=date(2013, 10, 3))
    kept, _ = _seed(seeded, "7254", SAME_TWICE, on=date(2013, 10, 4))
    from_null, _ = _seed(seeded, "7255", _own(FORM_A, "7255"), on=date(2013, 10, 5))
    swallowed, _ = _seed(seeded, "7256", SWALLOWED_SEVERAL, on=date(2013, 10, 6))
    null_kept, _ = _seed(seeded, "7257", _own(NO_HEADING, "7257"), on=date(2013, 10, 7))
    assert len(votes_as_first_read(FORM_C)[0].ayes) > 9
    repeated, _ = _seed(seeded, "7258", FORM_C, on=date(2013, 10, 8))
    _set_number(kept, "1953-13")
    _set_number(from_null, None)
    _set_number(null_kept, None)
    texts = {"7251": FORM_A, "7252": SEVERAL, "7253": NO_HEADING, "7254": SAME_TWICE,
             "7255": _own(FORM_A, "7255"), "7256": SWALLOWED_SEVERAL, "7257": _own(NO_HEADING, "7257"),
             "7258": FORM_C}
    cache = _cache(tmp_path, "cache", texts)

    plan = plan_reread(SLUG, cache)
    assert _number(plan, changed) == ("1954-13", "1953-13", "changed", None, ["1953-13"])
    # Of several headings none is known to be the vote's own.
    assert _number(plan, several) == (
        "1954-13", None, "set to NULL", "2 headings in its passage", ["10-13", "1953-13"])
    assert _number(plan, none) == ("1954-13", None, "set to NULL", "no heading in its passage", [])
    # The same number on two heading lines is one.
    assert _number(plan, kept) == ("1953-13", "1953-13", "kept", None, ["1953-13"])
    assert _number(plan, from_null) == (None, "1953-13", "set from NULL", None, ["1953-13"])
    assert _number(plan, null_kept) == (None, None, "kept", "no heading in its passage", [])
    assert _number(plan, swallowed) == ("1954-13", "1953-13", "changed", None, ["1953-13"])
    # A repeated label belongs to the vote's own tally: the passage is cut at the vote's own label.
    assert _number(plan, repeated) == ("1954-13", "1953-13", "changed", None, ["1953-13"])
    assert _entry(plan, repeated)["tally_text"] == f"Ayes: {NINE}\nAyes: Nays: None\n"
    new = _meeting_of(plan, "7256")["votes"][1]
    assert (new["kind"], new["number_new"], new["number_note"], new["headings"]) == (
        "new", None, "2 headings in its passage", ["20-13", "1952-13"])
    assert plan["counts"] == _counts(
        meetings=8, minutes_read=8, stored_votes=16, tally_corrected=8, text_corrected=8, new=1,
        number_kept=2, number_changed=3, number_set_to_null=2, number_set_from_null=1)
    lines = _lines(plan)
    assert lines[6] == ("numbers of tally-corrected votes: kept=2 changed=3 set to NULL=2 set from NULL=1 "
                        "withheld by a written ruling=0")
    numbers = {line.split(":")[0]: line.split("; ")[1] for line in lines[8:] if "; number" in line}
    assert numbers == {
        f"vote {changed}": "number 1954-13 -> 1953-13",
        f"vote {several}": "number 1954-13 -> NULL (2 headings in its passage)",
        f"vote {none}": "number 1954-13 -> NULL (no heading in its passage)",
        f"vote {kept}": "number 1953-13 -> 1953-13",
        f"vote {from_null}": "number NULL -> 1953-13",
        f"vote {swallowed}": "number 1954-13 -> 1953-13",
        f"new vote after vote {swallowed}": "number NULL (2 headings in its passage)",
        f"vote {null_kept}": "number NULL -> NULL (no heading in its passage)",
        f"vote {repeated}": "number 1954-13 -> 1953-13",
    }


def test_plan_holds_back_a_withheld_vote(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    merged, _ = _seed(seeded, "7261", FORM_A, on=date(2013, 10, 1))
    null_merged, _ = _seed(seeded, "7262", _own(FORM_A, "7262"), on=date(2013, 10, 2))
    sentence, _ = _seed(seeded, "7263", FORM_H, on=date(2013, 10, 3))
    _set_number(null_merged, None)
    cache = _cache(tmp_path, "cache", {"7261": FORM_A, "7262": _own(FORM_A, "7262"), "7263": FORM_H})
    withheld = {merged: "a motion to close the nominations", null_merged: "the same", sentence: "no effect",
                999999999: "names no vote"}

    plan = plan_reread(SLUG, cache, None, withheld)
    held = "withheld by a written ruling"
    # Its one heading is read and not given, whatever the vote holds.
    assert _number(plan, merged) == ("1954-13", None, "withheld", held, ["1953-13"])
    assert _number(plan, null_merged) == (None, None, "withheld", held, ["1953-13"])
    # A vote of one tally keeps its number: the ruling changes nothing the re-read writes.
    assert _entry(plan, sentence)["kind"] == "count corrected"
    assert _number(plan, sentence) == ("1953-13", None, None, None, None)
    assert plan["counts"] == _counts(
        meetings=3, minutes_read=3, stored_votes=6, unchanged=1, tally_corrected=2, count_corrected=1,
        text_corrected=2, number_withheld=2)
    lines = _lines(plan)
    assert (f"vote {merged}: tally corrected 36-0-0 passed -> 9-0-0 passed; "
            f"number 1954-13 -> NULL, {held}{NO_LINKS}") in lines
    assert (f"vote {null_merged}: tally corrected 36-0-0 passed -> 9-0-0 passed; "
            f"number NULL -> NULL, {held}{NO_LINKS}") in lines

    # Without the ruling the heading is the vote's number.
    plan = plan_reread(SLUG, cache)
    assert _number(plan, merged) == ("1954-13", "1953-13", "changed", None, ["1953-13"])
    assert _number(plan, null_merged) == (None, "1953-13", "set from NULL", None, ["1953-13"])
    assert plan["counts"]["number_withheld"] == 0


def test_minutes_not_fetched_and_skipped_are_listed(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread, planned_writes

    _seed(seeded, "7271", _own(FORM_A, "7271"), on=date(2013, 10, 1))
    _seed(seeded, "7272", _own(FORM_A, "7272"), on=date(2013, 10, 2))
    _seed(seeded, "7273", _own(FORM_A, "7273"), on=date(2013, 10, 3))
    merged, after = _seed(seeded, "7274", _own(FORM_A, "7274"), on=date(2013, 10, 4))
    # A skip file outranks a text left beside it, as in the recovery.
    cache = _cache(tmp_path, "cache", {"7272": _own(FORM_A, "7272"), "7274": _own(FORM_A, "7274")})
    (cache / "minutes-7271.skip").write_text("no minutes link\n")
    (cache / "minutes-7272.skip").write_text(SKIP_NO_TEXT + "\n")

    plan = plan_reread(SLUG, cache)
    assert [(m["clip"], m["state"], m["write"], m["stored_votes"], len(m["votes"])) for m in plan["meetings"]] == [
        ("7271", "no minutes link", False, 0, 0),
        ("7272", "minutes not read", False, 0, 0),
        ("7273", "minutes not fetched", False, 0, 0),
        ("7274", "minutes read", True, 2, 2),
    ]
    assert plan["counts"] == _counts(
        meetings=4, minutes_read=1, not_fetched=1, not_read=1, no_minutes_link=1,
        stored_votes=2, tally_corrected=1, text_corrected=1, number_changed=1)
    assert [vote["id"] for vote in planned_writes(plan)] == [merged, after]
    lines = _lines(plan)
    assert lines[:2] == [f"city={SLUG} meetings=4",
                         "minutes read=1 not fetched=1 not read=1 no minutes link=1 "
                         "shares its minutes=0 named as not its minutes=0"]
    assert [line for line in lines[7:] if " clip " in line] == [
        "2013-10-01 clip 7271: no minutes link",
        "2013-10-02 clip 7272: minutes not read",
        "2013-10-03 clip 7273: minutes not fetched",
        "2013-10-04 clip 7274: minutes read",
    ]


def test_plan_calls_a_one_tally_row_with_the_clerks_sentence_as_nays_count_corrected(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    word_text = PRE + "Ayes: Abbott, Austin, William\nNays:\n" + DECL + NEXT
    assert [_tally(vote) for vote in votes_as_first_read(FORM_H)] == [(9, 2, 0, "passed"), (9, 0, 0, "passed")]
    assert _tally(votes_as_first_read(FORM_I)[0]) == (8, 1, 0, "passed")
    assert _tally(votes_as_first_read(FORM_J)[0]) == (9, 0, 2, "passed")
    assert _tally(votes_as_first_read(word_text)[0]) == (3, 2, 0, "passed")
    new = parse_minutes(FORM_H).votes
    sentence, after = _seed(seeded, "7281", FORM_H, on=date(2013, 10, 1))
    # A row that holds the minutes' own text and other counts.
    ordinary = parse_minutes(FORM_D).votes[0]
    miscounted = _row(seeded, "7282", 1, (7, 0, 0), ordinary.raw_text, ordinary.context[-200:],
                      on=date(2013, 10, 2))
    abstained, _ = _seed(seeded, "7283", FORM_I, on=date(2013, 10, 3))
    empty_abstained, _ = _seed(seeded, "7284", FORM_J, on=date(2013, 10, 4))
    word, _ = _seed(seeded, "7285", word_text, on=date(2013, 10, 5))
    cache = _cache(tmp_path, "cache", {
        "7281": FORM_H, "7282": FORM_D, "7283": FORM_I, "7284": FORM_J, "7285": word_text})

    plan = plan_reread(SLUG, cache)
    entry = _entry(plan, sentence)
    assert (entry["kind"], entry["spanned"]) == ("count corrected", 1)
    assert entry["stored"] == (9, 2, 0, "passed") and entry["read"] == (9, 0, 0, "passed")
    assert entry["raw_text"] == new[0].raw_text and entry["match_context"] == new[0].context[-200:]
    assert entry["stored_text"] == votes_as_first_read(FORM_H)[0].raw_text != entry["raw_text"]
    assert entry["members"] == _member_rows(seeded, NINE, "yea")
    # Its number is not looked at: the vote keeps its own passage.
    assert _number(plan, sentence) == ("1953-13", None, None, None, None)
    assert _entry(plan, after)["kind"] == "unchanged"
    entry = _entry(plan, miscounted)
    assert (entry["kind"], entry["stored"], entry["read"]) == (
        "count corrected", (7, 0, 0, "passed"), (9, 0, 0, "passed"))
    assert entry["raw_text"] == ordinary.raw_text and entry["members"] == _member_rows(seeded, NINE, "yea")
    # A nay that is an abstention, and an abstention that is the clerk's sentence.
    entry = _entry(plan, abstained)
    assert (entry["kind"], entry["stored"], entry["read"]) == (
        "count corrected", (8, 1, 0, "passed"), (8, 0, 1, "passed"))
    assert entry["members"] == _member_rows(seeded, EIGHT, "yea") + _member_rows(seeded, "Scales", "abstain")
    entry = _entry(plan, empty_abstained)
    assert (entry["kind"], entry["stored"], entry["read"]) == (
        "count corrected", (9, 0, 2, "passed"), (9, 0, 0, "passed"))
    assert _entry(plan, word)["unresolved"] == ["William"]
    # (The second vote of clip 7282's minutes has no stored row.)
    assert plan["counts"] == _counts(
        meetings=5, minutes_read=5, stored_votes=9, unchanged=4, count_corrected=5, not_stored=1)
    lines = _lines(plan)
    assert f"vote {sentence}: count corrected 9-2-0 passed -> 9-0-0 passed" in lines
    assert f"vote {abstained}: count corrected 8-1-0 passed -> 8-0-1 passed" in lines
    assert f"vote {word}: count corrected 3-2-0 passed -> 3-0-0 passed; not on the roster: William" in lines


def test_plan_compares_counts_and_not_member_rows(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    assert [vote.raw_text for vote in votes_as_first_read(ROLL_D)] == [
        vote.raw_text for vote in parse_minutes(ROLL_D).votes]
    # Stored as production holds many such rows: no absent row, and no row for one of the names read.
    ids = _seed(seeded, "7291", ROLL_D, on=date(2013, 10, 8), without=("absent", "Tyson"))
    with db_cursor() as cur:
        cur.execute("SELECT position, count(*) AS n FROM member_votes WHERE vote_id = %s GROUP BY position",
                    (ids[0],))
        assert [(row["position"], row["n"]) for row in cur.fetchall()] == [("yea", 7)]
        cur.execute("SELECT yeas FROM votes WHERE id = %s", (ids[0],))
        assert cur.fetchone()["yeas"] == 8
    cache = _cache(tmp_path, "cache", {"7291": ROLL_D})

    plan = plan_reread(SLUG, cache, ["7291"])
    assert _kinds_of(plan, "7291") == [(ids[0], "unchanged", None), (ids[1], "unchanged", None)]
    assert all(vote["members"] is None for vote in _meeting_of(plan, "7291")["votes"])
    assert plan["counts"] == _counts(meetings=1, minutes_read=1, stored_votes=2, unchanged=2)


def test_plan_lists_a_vote_outside_any_stored_block_and_does_not_plan_it(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread, planned_writes
    from scripts.reread_minutes_votes import reread_passages

    ordinary = parse_minutes(FORM_D).votes
    first_only = _stored(seeded, "7301", ordinary[0], 1, on=date(2013, 10, 1))
    second_only = _stored(seeded, "7302", ordinary[1], 1, on=date(2013, 10, 2))
    # A merged block with a vote the old reader never stored before it and another after it.
    around = (PRE.replace("1953", "1950") + f"Ayes: {NINE}\nNays: None\n" + DECL + FORM_G
              + PRE.replace("1953", "1955") + f"Ayes: {NINE}\nNays: None\n" + DECL)
    assert [(vote.read_by, len(vote.ayes)) for vote in votes_as_first_read(around)] == [
        ("block", 9), ("block", 54), ("block", 9), ("bare", 9)]
    before, merged, later, after = _seed(seeded, "7303", around, on=date(2013, 10, 3))
    with db_cursor() as cur:
        cur.execute("DELETE FROM votes WHERE id IN (%s, %s)", (before, later))
    cache = _cache(tmp_path, "cache", {"7301": FORM_D, "7302": FORM_D, "7303": around})

    plan = plan_reread(SLUG, cache, ["7301", "7302", "7303"])
    assert _kinds_of(plan, "7301") == [(first_only, "unchanged", None), (None, NOT_STORED, first_only)]
    assert _kinds_of(plan, "7302") == [(None, NOT_STORED, None), (second_only, "unchanged", None)]
    # Only a vote inside the stored block of a tally-corrected row is new.
    assert _kinds_of(plan, "7303") == [
        (None, NOT_STORED, None), (merged, "tally corrected", None), (None, "new", merged),
        (after, "text corrected", None), (None, NOT_STORED, after)]
    listed = _meeting_of(plan, "7301")["votes"][1]
    assert listed["read"] == (9, 0, 0, "passed") and listed["stored"] is None
    assert (listed["raw_text"], listed["match_context"], listed["members"]) == (None, None, None)
    assert [m["state"] for m in plan["meetings"]] == ["minutes read"] * 3
    assert plan["counts"] == _counts(
        meetings=3, minutes_read=3, stored_votes=4, unchanged=2, tally_corrected=1, text_corrected=1, new=1,
        not_stored=4, number_changed=1)
    # Nothing is planned for a vote outside any stored block.
    assert [(vote["id"], vote["kind"]) for vote in planned_writes(plan)] == [
        (merged, "tally corrected"), (None, "new"), (after, "text corrected")]
    lines = _lines(plan)
    assert lines[2] == "stored votes=4 unchanged=2 tally corrected=1 count corrected=0 text corrected=1 new votes=1"
    assert lines[4] == f"{NOT_STORED}=4"
    assert lines[8:12] == [
        "2013-10-01 clip 7301: minutes read",
        f"{NOT_STORED}: after vote {first_only}, 9-0-0 passed",
        "2013-10-02 clip 7302: minutes read",
        f"{NOT_STORED}: before every stored vote, 9-0-0 passed",
    ]
    assert lines[-1] == f"{NOT_STORED}: after vote {after}, 9-0-0 passed"
    # And no passage is saved for it.
    assert [(p["id"], p["kind"]) for p in map(json.loads, reread_passages(plan))] == [
        (merged, "tally corrected"), (None, "new")]


def test_plan_does_not_write_a_meeting_with_a_stored_vote_not_found(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread, planned_writes

    merged, after = _seed(seeded, "7311", FORM_G, on=date(2013, 10, 1))
    stray = _row(seeded, "7311", 3, (1, 0, 0), "words no vote of these minutes holds\nAyes: Abbott\nNays: None\n",
                 "words no vote of these minutes holds", on=date(2013, 10, 1))
    fine, fine_after = _seed(seeded, "7312", FORM_A, on=date(2013, 10, 2))
    cache = _cache(tmp_path, "cache", {"7311": FORM_G, "7312": FORM_A})

    plan = plan_reread(SLUG, cache)
    meeting = _meeting_of(plan, "7311")
    assert (meeting["state"], meeting["write"]) == ("not written, a stored vote was not found", False)
    # Its votes are still listed, each as it would read.
    assert _kinds_of(plan, "7311") == [
        (merged, "tally corrected", None), (None, "new", merged), (after, "text corrected", None),
        (stray, "left alone", None)]
    assert (_meeting_of(plan, "7312")["state"], _meeting_of(plan, "7312")["write"]) == ("minutes read", True)
    # No vote of the meeting is among the writes.
    assert [(vote["id"], vote["kind"], vote["clip"]) for vote in planned_writes(plan)] == [
        (fine, "tally corrected", "7312"), (fine_after, "text corrected", "7312")]
    assert plan["counts"] == _counts(
        meetings=2, minutes_read=2, stored_votes=5, tally_corrected=2, text_corrected=2, new=1,
        left_alone=1, not_found=1, meetings_not_written=1, number_changed=2)
    assert _lines(plan)[5] == "meetings not written, a stored vote was not found=1"


def test_dry_run_prints_the_listing_and_writes_nothing(seeded, tmp_path, monkeypatch, capsys):
    main = _script_main()
    merged, bare = _seed(seeded, "7321", FORM_G, on=date(2013, 10, 1))
    sentence, _ = _seed(seeded, "7322", FORM_H, on=date(2013, 10, 8))
    _seed(seeded, "7323", FORM_A, on=date(2013, 10, 15))
    _seed(seeded, "7324", _own(FORM_A, "7324"), on=date(2013, 10, 22))
    with db_cursor() as cur:
        cur.execute("UPDATE meetings SET minutes_url = NULL WHERE external_id = '7323' AND municipality_id = %s",
                    (seeded["city_id"],))
    cache = tmp_path / "cache"
    fake = _FakeAdapter({_url("7321"): FORM_G, _url("7322"): FORM_H})
    built = _fake_adapter(monkeypatch, fake)
    tables = ("votes", "member_votes", "vote_agenda_items", "meetings", "council_members")
    before = {table: _checksum(table) for table in tables}

    # fetch: one line for each meeting, then the totals.
    assert main(["fetch", "--city", SLUG, "--cache", str(cache)]) == 0
    assert capsys.readouterr().out == (
        "2013-10-01 clip 7321 fetched\n"
        "2013-10-08 clip 7322 fetched\n"
        "2013-10-15 clip 7323 skipped: no minutes link\n"
        f"2013-10-22 clip 7324 skipped: {SKIP_NO_TEXT}\n"
        "skipped for no PDF with text=1; --retry-skipped asks the city for these again\n"
        "meetings=4 fetched=2 cached=0 skipped=2\n"
    )
    assert fake.calls == [_url("7321"), _url("7322"), _url("7324")]
    assert main(["fetch", "--city", SLUG, "--cache", str(cache), "--clip", "7322", "--clip", "7321"]) == 0
    assert capsys.readouterr().out == (
        "2013-10-01 clip 7321 cached\n"
        "2013-10-08 clip 7322 cached\n"
        "meetings=2 fetched=0 cached=2 skipped=0\n"
    )
    assert main(["fetch", "--city", SLUG, "--cache", str(cache), "--clip", "7324", "--retry-skipped",
                 "--delay", "3.5"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "meetings=1 fetched=0 cached=0 skipped=1"
    assert fake.calls == [_url("7321"), _url("7322"), _url("7324"), _url("7324")]
    assert built[-1][2]["delay"] == 3.5

    out_file, passages_file = tmp_path / "dry-run.txt", tmp_path / "passages.jsonl"
    assert main(["dry-run", "--city", SLUG, "--cache", str(cache), "--out", str(out_file),
                 "--passages", str(passages_file)]) == 0
    listing = (
        f"city={SLUG} meetings=4\n"
        "minutes read=2 not fetched=0 not read=1 no minutes link=1 "
        "shares its minutes=0 named as not its minutes=0\n"
        "stored votes=4 unchanged=1 tally corrected=1 count corrected=1 text corrected=1 new votes=1\n"
        "left alone=0 (no Nays line of its own=0, already stored as another vote=0, not found in the minutes=0)\n"
        "not stored, outside any stored block=0\n"
        "meetings not written, a stored vote was not found=0\n"
        "numbers of tally-corrected votes: kept=0 changed=1 set to NULL=0 set from NULL=0 "
        "withheld by a written ruling=0\n"
        "links of tally-corrected votes: kept=0 to deactivate=0 manual=0 inactive=0\n"
        "2013-10-01 clip 7321: minutes read\n"
        f"vote {merged}: tally corrected 54-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13{NO_LINKS}\n"
        f"new vote after vote {merged}: 2-1-0 passed; number 1952-13; next match none\n"
        f"vote {bare}: text corrected\n"
        "2013-10-08 clip 7322: minutes read\n"
        f"vote {sentence}: count corrected 9-2-0 passed -> 9-0-0 passed\n"
        "2013-10-15 clip 7323: no minutes link\n"
        "2013-10-22 clip 7324: minutes not read\n"
    )
    assert capsys.readouterr().out == listing + "nothing written\n"
    assert out_file.read_text() == listing

    # One object for each vote printed but the text-corrected one.
    passages = [json.loads(line) for line in passages_file.read_text().splitlines()]
    assert [(p["id"], p["kind"]) for p in passages] == [
        (merged, "tally corrected"), (None, "new"), (sentence, "count corrected")]
    assert passages[0] == {
        "id": merged, "after_id": None, "clip": "7321", "meeting_date": "2013-10-01",
        "kind": "tally corrected", "reason": None,
        "stored": {"ayes": 54, "nays": 0, "abstentions": 0, "result": "passed"},
        "read": {"ayes": 9, "nays": 0, "abstentions": 0, "result": "passed"},
        "ayes": NINE.split(", "), "nays": [], "abstentions": [],
        "tally_text": f"Ayes: {NINE} Nays:\nNone\n", "motion": PRE[-400:],
        "headings": ["1953-13"], "number_old": "1954-13", "number_new": "1953-13", "number_note": None,
        "spanned": 3, "unresolved": [], "absent_unresolved": [], "links": [], "next_match": "none",
    }
    assert (passages[1]["after_id"], passages[1]["stored"], passages[1]["nays"], passages[1]["number_new"]) == (
        merged, None, ["Hoyt"], "1952-13")
    assert passages[2]["stored"] == {"ayes": 9, "nays": 2, "abstentions": 0, "result": "passed"}
    assert (passages[2]["number_old"], passages[2]["number_new"], passages[2]["headings"]) == ("1953-13", None, None)
    # A new vote has no link to look at and a next match; a count-corrected vote has neither.
    assert (passages[1]["links"], passages[1]["next_match"]) == (None, "none")
    assert (passages[2]["links"], passages[2]["next_match"]) == (None, None)

    # A named clip and a written ruling; without --out and --passages nothing is saved.
    out_file.unlink()
    passages_file.unlink()
    rulings = tmp_path / "withheld.md"
    rulings.write_text(f"# Rulings\n\n- vote {merged} | withhold | a motion to close the nominations\n")
    assert main(["dry-run", "--city", SLUG, "--cache", str(cache), "--clip", "7321",
                 "--withhold", str(rulings)]) == 0
    assert capsys.readouterr().out == (
        f"city={SLUG} meetings=1\n"
        "minutes read=1 not fetched=0 not read=0 no minutes link=0 "
        "shares its minutes=0 named as not its minutes=0\n"
        "stored votes=2 unchanged=0 tally corrected=1 count corrected=0 text corrected=1 new votes=1\n"
        "left alone=0 (no Nays line of its own=0, already stored as another vote=0, not found in the minutes=0)\n"
        "not stored, outside any stored block=0\n"
        "meetings not written, a stored vote was not found=0\n"
        "numbers of tally-corrected votes: kept=0 changed=0 set to NULL=0 set from NULL=0 "
        "withheld by a written ruling=1\n"
        "links of tally-corrected votes: kept=0 to deactivate=0 manual=0 inactive=0\n"
        "2013-10-01 clip 7321: minutes read\n"
        f"vote {merged}: tally corrected 54-0-0 passed -> 9-0-0 passed; "
        f"number 1954-13 -> NULL, withheld by a written ruling{NO_LINKS}\n"
        f"new vote after vote {merged}: 2-1-0 passed; number 1952-13; next match none\n"
        f"vote {bare}: text corrected\n"
        "nothing written\n"
    )
    assert not out_file.exists() and not passages_file.exists()

    # Nothing was written to the database by any of it.
    assert {table: _checksum(table) for table in tables} == before

    # A rulings file that does not parse exits 2 before the database is read; so do an unknown clip
    # and an unknown city, and a missing --cache.
    rulings.write_text("- vote 12 | keep | not a ruling of this kind\n")
    assert main(["dry-run", "--city", "no_such_city", "--cache", str(cache), "--withhold", str(rulings)]) == 2
    err = capsys.readouterr().err
    assert "is not a ruling" in err and "no_such_city" not in err
    assert main(["dry-run", "--city", SLUG, "--cache", str(cache), "--clip", "7999"]) == 2
    assert "7999" in capsys.readouterr().err
    assert main(["fetch", "--city", "no_such_city", "--cache", str(cache)]) == 2
    assert "no_such_city" in capsys.readouterr().err
    with pytest.raises(SystemExit) as refused:
        main(["dry-run", "--city", SLUG])
    assert refused.value.code == 2
    assert "the following arguments are required: --cache" in capsys.readouterr().err


# --- the links of a corrected vote, and the write (M4) ----------------------------

FORM_B = PRE + f"Ayes:\nNays: {NINE}\n" + DECL + NEXT
LONG_B = _FILLER_PAVING + FORM_B
CONSENT_PRE = (
    "The resolutions and ordinances introduced as consent agenda matters were read by the City Clerk,\n"
    "whereupon Councilmember Hoyt moved their adoption, and upon the roll being\n"
    "called the vote was as follows:\n"
)
# A merged block that begins with the consent vote: the corrected vote is still a consent vote.
CONSENT_FIRST = _FILLER_PAVING + CONSENT_PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
# A merged block that ran on into the consent vote: the stored row holds the consent phrase, the corrected vote none.
CONSENT_LATER = (
    _FILLER_PAVING + PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + _filler("drainage")
    + CONSENT_PRE + f"Ayes: {NINE}\nNays: None\n" + DECL
)
# A merged block that swallowed two votes stored nowhere, the vote the bare pattern stored, and a vote of one
# tally whose empty Nays line took the clerk's sentence: three corrected votes and two new ones.
FIVE = (
    _FILLER_PAVING + PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL
    + PRE.replace("1953", "1952") + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL
    + PRE.replace("1953", "1951") + "Ayes: Abbott Nays:\nAustin, Hoyt\n" + DECL
    + NEXT + _filler("drainage")
    + PRE.replace("1953", "1955") + f"Ayes: {NINE}\nNays:\n" + DECL + _filler("lighting")
)
# A merged block whose first vote's two headings stand before its stored window: the re-read gives it no
# number, and the recovery of numbers then finds it in the minutes.
HEADINGS_BEFORE_THE_WINDOW = (
    "RESOLUTION NO. 10-13\nBE IT RESOLVED that the first claim be paid.\nRESOLUTION NO. 1953-13\n"
    + _FILLER_PAVING + PRE.split("\n", 1)[1] + f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
)

AVONDALE = "Rezoning of the Avondale parcel"
SIDEWALK = "Sidewalk repairs on Fifth Avenue"
ENGINES = "Purchase of two fire engines"
WAREHOUSE = "Lease of the Ensley warehouse"


def _meeting_id(s: dict, clip: str) -> int:
    with db_cursor() as cur:
        cur.execute("SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s", (s["city_id"], clip))
        return cur.fetchone()["id"]


def _item(s: dict, clip: str, number: str, title: str, *, amends: str | None = None, consent: bool = False) -> int:
    """An agenda item of the meeting; `amends` puts a resolution number in its description, not its title."""
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO agenda_items (meeting_id, external_id, item_number, title, description, is_consent)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            (_meeting_id(s, clip), f"x-{number}", number, title,
             f"Amends Resolution No. {amends}." if amends else None, consent),
        )
        return cur.fetchone()["id"]


def _as_pdf_rows(s: dict, clip: str) -> None:
    """Give each row of the meeting that has no description its title as one, the shape of a row
    from the agenda PDF. A row with no leading marker and no description is a heading, which the
    matcher's tiers, and so a `next match`, never name; a test that reads what the tiers answer
    over rows seeded with no description calls this first."""
    with db_cursor() as cur:
        cur.execute("UPDATE agenda_items SET description = title WHERE meeting_id = %s AND description IS NULL",
                    (_meeting_id(s, clip),))


def _link(vote_id: int, item_id: int, *, kind: str = "explicit", method: str = "text_similarity",
          active: bool = True, manual: bool = False) -> None:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                              match_confidence, provisional, is_active, is_manual)
               VALUES (%s, %s, %s, %s, 0.9, FALSE, %s, %s)""",
            (vote_id, item_id, kind, method, active, manual),
        )


def _links_of(vote_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM vote_agenda_items WHERE vote_id = %s ORDER BY agenda_item_id", (vote_id,))
        return [dict(row) for row in cur.fetchall()]


def _active(vote_id: int) -> dict:
    return {link["agenda_item_id"]: link["is_active"] for link in _links_of(vote_id)}


def _vote_row(vote_id: int) -> dict:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM votes WHERE id = %s", (vote_id,))
        return dict(cur.fetchone())


def _votes_of(s: dict, clip: str) -> list[dict]:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM votes WHERE meeting_id = %s ORDER BY id", (_meeting_id(s, clip),))
        return [dict(row) for row in cur.fetchall()]


def _member_votes(vote_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM member_votes WHERE vote_id = %s ORDER BY id", (vote_id,))
        return [dict(row) for row in cur.fetchall()]


def _members_of(vote_id: int) -> list[dict]:
    return [{key: row[key] for key in ("member_name", "position", "council_member_id")}
            for row in _member_votes(vote_id)]


def _verdicts(entry: dict) -> dict:
    return {link["item_id"]: link["verdict"] for link in entry["links"]}


def _link_counts(plan: dict) -> tuple:
    counts = plan["counts"]
    return (counts["links_kept"], counts["links_to_deactivate"], counts["links_manual"], counts["links_inactive"])


def _line_of(plan: dict, vote_id: int) -> str:
    return next(line for line in _lines(plan) if line.startswith(f"vote {vote_id}: "))


def _recorded(monkeypatch) -> list[str]:
    """Every statement the re-read service runs from here on, in order, white space collapsed."""
    from contextlib import contextmanager

    import psycopg2.extras

    from docket.db import db
    from docket.services import minutes_reread as reread

    statements: list[str] = []

    class _RecordingRows(psycopg2.extras.RealDictCursor):
        def execute(self, query, vars=None):
            statements.append(" ".join((query if isinstance(query, str) else query.decode()).split()))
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

    monkeypatch.setattr(reread, "db", recording_db)
    return statements


def _writes(statements: list[str]) -> list[str]:
    return [q for q in statements if not q.upper().startswith("SELECT")]


def test_plan_links_of_a_corrected_substantive_vote(seeded, tmp_path):
    from docket.analysis.vote_matcher import _classify_vote
    from docket.services.minutes_reread import plan_reread

    ayes = len(votes_as_first_read(LONG_A)[0].ayes)
    # The merged row holds the number of the last vote of its block, and a link that number made.
    merged, after = _seed(seeded, "7401", LONG_A, on=date(2013, 10, 1))
    own = _item(seeded, "7401", "1", AVONDALE, amends="1953-13")
    last = _item(seeded, "7401", "2", SIDEWALK, amends="1954-13")
    _link(merged, own)
    _link(merged, last, method="resolution_number")
    _link(after, last, method="resolution_number")
    # The same row with only that link: the item its own number names is where the next matching puts it.
    lone, _ = _seed(seeded, "7402", _own(LONG_A, "7402"), on=date(2013, 10, 2))
    lone_own = _item(seeded, "7402", "1", AVONDALE, amends="1953-13")
    lone_last = _item(seeded, "7402", "2", SIDEWALK, amends="1954-13")
    _link(lone, lone_last, method="resolution_number")
    # And in a meeting none of whose items the corrected vote names.
    nowhere, _ = _seed(seeded, "7403", _own(LONG_A, "7403"), on=date(2013, 10, 3))
    nowhere_last = _item(seeded, "7403", "2", SIDEWALK, amends="1954-13")
    _link(nowhere, nowhere_last, method="resolution_number")
    # A block that ran on into the consent vote was linked as a consent vote; the corrected vote is none.
    first, new = votes_as_first_read(CONSENT_LATER)[0], parse_minutes(CONSENT_LATER).votes[0]
    assert _classify_vote({"raw_text": first.raw_text, "match_context": first.context[-200:]}) == "consent_block"
    assert _classify_vote({"raw_text": new.raw_text, "match_context": new.context[-200:]}) == "substantive"
    ran_on, consent_vote = _seed(seeded, "7404", CONSENT_LATER, on=date(2013, 10, 4))
    named = _item(seeded, "7404", "1", ENGINES, consent=True)
    implicit = _item(seeded, "7404", "2", WAREHOUSE, consent=True)
    _as_pdf_rows(seeded, "7404")
    for vote_id in (ran_on, consent_vote):
        _link(vote_id, named, kind="consent_named", method="consent_block_named")
        _link(vote_id, implicit, kind="consent_implicit", method="consent_block_default")
    cache = _cache(tmp_path, "cache", {"7401": LONG_A, "7402": _own(LONG_A, "7402"), "7403": _own(LONG_A, "7403"),
                                       "7404": CONSENT_LATER})

    plan = plan_reread(SLUG, cache)
    entry = _entry(plan, merged)
    assert entry["kind"] == "tally corrected"
    # The link to the item the first answering tier names from the corrected vote is kept, the other hidden.
    assert entry["links"] == [
        {"item_id": own, "item_number": "1", "title": AVONDALE, "match_method": "text_similarity",
         "association_type": "explicit", "is_active": True, "is_manual": False, "verdict": "kept"},
        {"item_id": last, "item_number": "2", "title": SIDEWALK, "match_method": "resolution_number",
         "association_type": "explicit", "is_active": True, "is_manual": False, "verdict": "to deactivate"},
    ]
    # A vote left with an active link is not taken up by the next matching.
    assert entry["next_match"] is None
    assert _line_of(plan, merged) == (
        f"vote {merged}: tally corrected {ayes}-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13; "
        f"links kept 1, to deactivate 1 (item {last} by resolution_number)")
    # A text-corrected vote's links are not looked at.
    entry = _entry(plan, after)
    assert (entry["kind"], entry["links"], entry["next_match"]) == ("text corrected", None, None)
    assert _line_of(plan, after) == f"vote {after}: text corrected"

    entry = _entry(plan, lone)
    assert _verdicts(entry) == {lone_last: "to deactivate"}
    assert entry["next_match"] == {"item_id": lone_own, "item_number": "1", "title": AVONDALE,
                                   "method": "resolution_number", "stays_hidden": False}
    assert _line_of(plan, lone).endswith(
        f"; links kept 0, to deactivate 1 (item {lone_last} by resolution_number); "
        f"next match item {lone_own} by resolution_number")

    entry = _entry(plan, nowhere)
    assert _verdicts(entry) == {nowhere_last: "to deactivate"} and entry["next_match"] == "none"
    assert _line_of(plan, nowhere).endswith(
        f"; links kept 0, to deactivate 1 (item {nowhere_last} by resolution_number); next match none")

    entry = _entry(plan, ran_on)
    assert _verdicts(entry) == {named: "to deactivate", implicit: "to deactivate"}
    assert entry["next_match"] == "none"
    assert _line_of(plan, ran_on).endswith(
        f"; links kept 0, to deactivate 2 (item {named} by consent_block_named, "
        f"item {implicit} by consent_block_default); next match none")
    assert _entry(plan, consent_vote)["links"] is None

    assert _link_counts(plan) == (1, 5, 0, 0)
    assert _lines(plan)[7] == "links of tally-corrected votes: kept=1 to deactivate=5 manual=0 inactive=0"

    # The tiers are asked with the surnames of the council on the meeting's day, as the matcher asks them:
    # a member's name is no proper noun of the vote, so the structured-fact tier passes and the title's
    # words answer; the name of somebody not on the council that day is one.
    # The meeting is of 2024: the two text tiers are not asked of a meeting held before it (M9).
    remarks, _ = _seed(seeded, "7405", _own(LONG_A, "7405"), on=date(2024, 10, 5))
    item = _item(seeded, "7405", "1", "Remarks of Councilmember Tyson")
    _as_pdf_rows(seeded, "7405")
    (cache / "minutes-7405.txt").write_bytes(_own(LONG_A, "7405").encode("utf-8"))

    def method() -> str:
        return _entry(plan_reread(SLUG, cache, ["7405"]), remarks)["next_match"]["method"]

    def tyson(**columns) -> None:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE council_members SET active = %s, term_start = %s, term_end = %s WHERE id = %s",
                (columns.get("active", True), columns.get("term_start"), columns.get("term_end"),
                 seeded["members"]["Tyson"]))

    assert _entry(plan_reread(SLUG, cache, ["7405"]), remarks)["next_match"]["item_id"] == item
    assert method() == "text_similarity"
    tyson(active=False)
    assert method() == "structured_fact"
    tyson(term_end=date(2024, 1, 1))
    assert method() == "structured_fact"
    tyson(term_start=date(2025, 1, 1))
    assert method() == "structured_fact"
    tyson(term_start=date(2024, 1, 1), term_end=date(2025, 1, 1))
    assert method() == "text_similarity"


def test_plan_links_asks_the_tiers_as_the_matcher_does_of_a_clip_and_of_another_meeting(seeded, tmp_path, monkeypatch):
    """The dry run's `next match` is the matcher's own (`first_tier_match`, through `_next_match` of the
    recovery), so it is told whether the vote's meeting is a clip, a meeting whose id is all digits,
    where the item-number tier is not asked (plan `birmingham-vote-links-stop-the-damage`, M3). And a
    row with no marker and no description, a heading, is named by no tier."""
    from docket.services import minutes_reread as reread

    in_a_clip, _ = _seed(seeded, "7431", LONG_A, on=date(2013, 10, 1))
    elsewhere, _ = _seed(seeded, "event-7432", _own(LONG_A, "event-7432"), on=date(2013, 10, 2))
    for clip in ("7431", "event-7432"):
        _item(seeded, clip, "1", AVONDALE, amends="1953-13")
    cache = _cache(tmp_path, "cache", {"7431": LONG_A, "event-7432": _own(LONG_A, "event-7432")})
    told: dict[int, bool] = {}
    next_match = reread._next_match

    def recording(vote, items, surnames, item_id, other_items, **kwargs):
        told[vote["id"]] = kwargs["archived"]
        return next_match(vote, items, surnames, item_id, other_items, **kwargs)

    monkeypatch.setattr(reread, "_next_match", recording)
    plan = reread.plan_reread(SLUG, cache)

    assert (told[in_a_clip], told[elsewhere]) == (True, False)
    assert _entry(plan, in_a_clip)["next_match"]["method"] == "resolution_number"

    # The one row of the clip made a heading: the number its description held names nothing.
    with db_cursor() as cur:
        cur.execute("UPDATE agenda_items SET description = NULL WHERE meeting_id = %s", (_meeting_id(seeded, "7431"),))
    assert _entry(reread.plan_reread(SLUG, cache, ["7431"]), in_a_clip)["next_match"] == "none"


def test_plan_links_of_a_corrected_consent_vote_keep_consent_links(seeded, tmp_path):
    from docket.analysis.vote_matcher import _classify_vote
    from docket.services.minutes_reread import plan_reread

    new = parse_minutes(CONSENT_FIRST).votes[0]
    assert _classify_vote({"raw_text": new.raw_text, "match_context": new.context[-200:]}) == "consent_block"
    ayes = len(votes_as_first_read(CONSENT_FIRST)[0].ayes)
    merged, _ = _seed(seeded, "7411", CONSENT_FIRST, on=date(2013, 10, 1))
    named = _item(seeded, "7411", "1", ENGINES, consent=True)
    implicit = _item(seeded, "7411", "2", WAREHOUSE, consent=True)
    explicit = _item(seeded, "7411", "3", SIDEWALK, amends="1954-13")
    _link(merged, named, kind="consent_named", method="consent_block_named")
    _link(merged, implicit, kind="consent_implicit", method="consent_block_default")
    _link(merged, explicit, method=None)
    # A corrected consent vote with no link is the consent matcher's, which is not predicted further.
    unlinked, _ = _seed(seeded, "7412", _own(CONSENT_FIRST, "7412"), on=date(2013, 10, 2))
    _item(seeded, "7412", "1", ENGINES, consent=True)
    cache = _cache(tmp_path, "cache", {"7411": CONSENT_FIRST, "7412": _own(CONSENT_FIRST, "7412")})

    plan = plan_reread(SLUG, cache)
    entry = _entry(plan, merged)
    # The consent links are the ones the matcher would make again; a link of another kind is hidden.
    assert _verdicts(entry) == {named: "kept", implicit: "kept", explicit: "to deactivate"}
    assert entry["next_match"] is None
    assert _line_of(plan, merged) == (
        f"vote {merged}: tally corrected {ayes}-0-0 passed -> 9-0-0 passed; "
        "number 1954-13 -> NULL (no heading in its passage); "
        f"links kept 2, to deactivate 1 (item {explicit} by no method)")
    entry = _entry(plan, unlinked)
    assert entry["links"] == [] and entry["next_match"] == "consent block"
    assert _line_of(plan, unlinked).endswith("; links kept 0, to deactivate 0; next match consent block")
    assert _link_counts(plan) == (2, 1, 0, 0)


def test_plan_keeps_manual_and_inactive_links(seeded, tmp_path):
    from docket.services.minutes_reread import plan_reread

    merged, _ = _seed(seeded, "7421", LONG_A, on=date(2013, 10, 1))
    own = _item(seeded, "7421", "1", AVONDALE, amends="1953-13")
    last = _item(seeded, "7421", "2", SIDEWALK, amends="1954-13")
    by_hand = _item(seeded, "7421", "3", ENGINES)
    _link(merged, own, method="resolution_number", active=False)
    _link(merged, last, method="resolution_number")
    _link(merged, by_hand, manual=True)
    # A row whose every link is hidden or a hidden manual one: nothing is active after the write.
    hidden, _ = _seed(seeded, "7422", _own(LONG_A, "7422"), on=date(2013, 10, 2))
    hidden_own = _item(seeded, "7422", "1", AVONDALE, amends="1953-13")
    hidden_by_hand = _item(seeded, "7422", "3", ENGINES)
    _link(hidden, hidden_own, method="resolution_number", active=False)
    _link(hidden, hidden_by_hand, manual=True, active=False)
    cache = _cache(tmp_path, "cache", {"7421": LONG_A, "7422": _own(LONG_A, "7422")})

    plan = plan_reread(SLUG, cache)
    entry = _entry(plan, merged)
    # A manual link and an inactive link are named and not touched, whatever the matcher would do.
    assert _verdicts(entry) == {own: "inactive", last: "to deactivate", by_hand: "manual"}
    # The manual link is active, so the vote is not left for the next matching.
    assert entry["next_match"] is None
    assert _line_of(plan, merged).endswith(
        f"; links kept 0, to deactivate 1 (item {last} by resolution_number), manual 1, inactive 1")
    entry = _entry(plan, hidden)
    assert _verdicts(entry) == {hidden_own: "inactive", hidden_by_hand: "manual"}
    # The matcher never sets a link active again: the item it names next is the hidden link's.
    assert entry["next_match"] == {"item_id": hidden_own, "item_number": "1", "title": AVONDALE,
                                   "method": "resolution_number", "stays_hidden": True}
    assert _line_of(plan, hidden).endswith(
        f"; links kept 0, to deactivate 0, manual 1, inactive 1; "
        f"next match item {hidden_own} by resolution_number, a link that stays hidden")
    assert _link_counts(plan) == (0, 1, 2, 2)
    assert _lines(plan)[7] == "links of tally-corrected votes: kept=0 to deactivate=1 manual=2 inactive=2"


def _video_row(s: dict, clip: str, external_id: str, at: float) -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO votes (meeting_id, external_id, source, result, yeas, nays, abstentions, confidence,
                                  needs_review, video_timestamp)
               VALUES (%s, %s, 'video_ocr', 'passed', 9, 0, 0, 'high', FALSE, %s) RETURNING id""",
            (_meeting_id(s, clip), external_id, at),
        )
        return cur.fetchone()["id"]


_NOT_WRITTEN_COLUMNS = ("id", "meeting_id", "external_id", "source", "confidence", "created_at", "minutes_reader",
                        "needs_review", "header_result", "review_reason", "video_timestamp", "source_page",
                        "caption", "motion_text", "declared_text")


def test_apply_corrects_in_place_adds_new_votes_and_keeps_ids(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread, planned_writes

    parsed = parse_minutes(LONG_G).votes
    merged, after = _seed(seeded, "7431", LONG_G, on=date(2013, 10, 1))
    # Votes of another source in the meeting: the highest number any of them holds is not used again.
    _video_row(seeded, "7431", "7431-vote-7", 10.0)
    # Not a number of this meeting's: letters after the digits, another clip's prefix, another city's meeting.
    _video_row(seeded, "7431", "7431-vote-9x", 20.0)
    _video_row(seeded, "7431", "8431-vote-50", 30.0)
    ordinary = parse_minutes(FORM_D).votes[0]
    _row(seeded, "7431", 40, (9, 0, 0), ordinary.raw_text, ordinary.context[-200:], city="other_city_id")
    assert _tally(votes_as_first_read(LONG_B)[0]) == (35, 0, 0, "passed")
    no_ayes, no_ayes_after = _seed(seeded, "7432", LONG_B, on=date(2013, 10, 2))
    cache = _cache(tmp_path, "cache", {"7431": LONG_G, "7432": LONG_B})
    before = {vote_id: _vote_row(vote_id) for vote_id in (merged, after, no_ayes, no_ayes_after)}
    save = tmp_path / "saved.json"

    plan = plan_reread(SLUG, cache)
    with pytest.raises(ValueError, match=OTHER_SLUG):
        apply_reread(OTHER_SLUG, plan, save)
    assert not save.exists()
    result = apply_reread(SLUG, plan, save)

    rows = _votes_of(seeded, "7431")
    added = [row for row in rows if row["id"] not in (merged, after) and row["source"] == "minutes_text"]
    assert len(added) == 1 and len(rows) == 6
    added = added[0]
    assert result["nothing_to_do"] is False and result["save_path"] == save and save.exists()
    assert result["counts"] == {"meetings_written": 2, "corrected": 4, "added": 1, "links_deactivated": 0}
    assert result["meetings"] == [
        {"meeting_id": _meeting_id(seeded, "7431"), "clip": "7431", "corrected": 2, "added": 1,
         "links_deactivated": 0,
         "inserted": [{"id": added["id"], "after_id": merged, "external_id": "7431-vote-8"}]},
        {"meeting_id": _meeting_id(seeded, "7432"), "clip": "7432", "corrected": 2, "added": 0,
         "links_deactivated": 0, "inserted": []},
    ]

    # The merged row is the vote at its block's first tally, under the id it had.
    row = _vote_row(merged)
    assert (row["yeas"], row["nays"], row["abstentions"], row["result"]) == (9, 0, 0, "passed")
    assert row["raw_text"] == parsed[0].raw_text and row["match_context"] == parsed[0].context[-200:]
    assert row["resolution_number"] == "1953-13" and before[merged]["resolution_number"] == "1954-13"
    assert {key: row[key] for key in _NOT_WRITTEN_COLUMNS} == {key: before[merged][key] for key in _NOT_WRITTEN_COLUMNS}
    # A text-corrected row takes the text and the context and nothing else.
    row = _vote_row(after)
    assert row["raw_text"] == parsed[2].raw_text != before[after]["raw_text"]
    assert row["match_context"] == parsed[2].context[-200:] != before[after]["match_context"]
    assert {key: row[key] for key in row if key not in ("raw_text", "match_context")} == {
        key: before[after][key] for key in row if key not in ("raw_text", "match_context")}
    # The vote the block swallowed is an ordinary first-writer minutes vote, numbered one above the highest
    # `<clip>-vote-<n>` of the meeting, of any source.
    assert {key: added[key] for key in (
        "meeting_id", "external_id", "result", "yeas", "nays", "abstentions", "source", "confidence",
        "resolution_number", "raw_text", "match_context", "minutes_reader", "needs_review")} == {
        "meeting_id": _meeting_id(seeded, "7431"), "external_id": "7431-vote-8", "result": "passed",
        "yeas": 2, "nays": 1, "abstentions": 0, "source": "minutes_text", "confidence": "high",
        "resolution_number": "1952-13", "raw_text": parsed[1].raw_text,
        "match_context": parsed[1].context[-200:], "minutes_reader": None, "needs_review": False}
    assert _members_of(added["id"]) == (
        _member_rows(seeded, "Abbott, Austin", "yea") + _member_rows(seeded, "Hoyt", "nay"))
    # A vote of no ayes and nine nays fails by the count.
    row = _vote_row(no_ayes)
    assert (row["yeas"], row["nays"], row["abstentions"], row["result"]) == (0, 9, 0, "failed")
    assert row["resolution_number"] == "1953-13"
    assert _members_of(no_ayes) == _member_rows(seeded, NINE, "nay")

    # A second run finds every stored vote unchanged, in the order of the minutes, and writes nothing.
    again = plan_reread(SLUG, cache, ["7431", "7432"])
    assert _kinds_of(again, "7431") == [
        (merged, "unchanged", None), (added["id"], "unchanged", None), (after, "unchanged", None)]
    assert _kinds_of(again, "7432") == [(no_ayes, "unchanged", None), (no_ayes_after, "unchanged", None)]
    assert planned_writes(again) == []
    second = tmp_path / "second.json"
    result = apply_reread(SLUG, again, second)
    assert result["nothing_to_do"] is True and result["save_path"] is None and result["meetings"] == []
    assert result["counts"] == {"meetings_written": 0, "corrected": 0, "added": 0, "links_deactivated": 0}
    assert not second.exists()
    assert plan_reread(SLUG, cache)["counts"]["meetings"] == 0


def test_apply_replaces_member_votes_and_resolves_members(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread

    merged, after = _seed(seeded, "7441", ROLL_A, on=date(2013, 10, 1))
    abstained, _ = _seed(seeded, "7442", FORM_I, on=date(2013, 10, 2))
    cache = _cache(tmp_path, "cache", {"7441": ROLL_A, "7442": FORM_I})
    # As production holds a merged row: a member the block names twice has two rows.
    assert len(_member_votes(merged)) > 9
    assert _members_of(abstained) == _member_rows(seeded, EIGHT, "yea") + _member_rows(seeded, "Scales", "nay")
    untouched = _member_votes(after)

    apply_reread(SLUG, plan_reread(SLUG, cache), tmp_path / "saved.json")
    # One row for each name read, each with its member, and one for the member the roll call lists absent.
    assert _members_of(merged) == _member_rows(seeded, EIGHT, "yea") + _member_rows(seeded, "Scales", "absent")
    # A count-corrected vote's rows are written again too: the nay that was an abstention.
    assert _members_of(abstained) == (
        _member_rows(seeded, EIGHT, "yea") + _member_rows(seeded, "Scales", "abstain"))
    row = _vote_row(abstained)
    assert (row["yeas"], row["nays"], row["abstentions"]) == (8, 0, 1)
    # A text-corrected vote's rows are the rows it had.
    assert _member_votes(after) == untouched


def test_apply_deactivates_and_never_deletes_a_link(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread

    merged, after = _seed(seeded, "7451", LONG_A, on=date(2013, 10, 1))
    own = _item(seeded, "7451", "1", AVONDALE, amends="1953-13")
    last = _item(seeded, "7451", "2", SIDEWALK, amends="1954-13")
    by_hand = _item(seeded, "7451", "3", ENGINES)
    hidden = _item(seeded, "7451", "4", WAREHOUSE)
    _link(merged, own)
    _link(merged, last, method="resolution_number")
    _link(merged, by_hand, manual=True)
    _link(merged, hidden, active=False)
    _link(after, last, method="resolution_number")
    since_by_hand = _item(seeded, "7451", "5", "Repairs to the Legion Field scoreboard")
    since_hidden = _item(seeded, "7451", "6", "Mowing of the Oak Hill cemetery")
    _link(merged, since_by_hand)
    _link(merged, since_hidden)
    cache = _cache(tmp_path, "cache", {"7451": LONG_A})

    plan = plan_reread(SLUG, cache)
    assert _verdicts(_entry(plan, merged)) == {
        own: "kept", last: "to deactivate", by_hand: "manual", hidden: "inactive",
        since_by_hand: "to deactivate", since_hidden: "to deactivate"}
    # Since the plan was read another hand has made one of the links manual and hidden another.
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_manual = TRUE WHERE vote_id = %s AND agenda_item_id = %s",
                    (merged, since_by_hand))
        cur.execute("UPDATE vote_agenda_items SET is_active = FALSE WHERE vote_id = %s AND agenda_item_id = %s",
                    (merged, since_hidden))
    before = {link["agenda_item_id"]: link for link in _links_of(merged)}
    after_before = _links_of(after)
    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    assert result["counts"]["links_deactivated"] == 1 and result["meetings"][0]["links_deactivated"] == 1

    now = {link["agenda_item_id"]: link for link in _links_of(merged)}
    # No link is deleted and none is written.
    assert set(now) == set(before)
    assert now[last]["is_active"] is False and now[last]["updated_at"] > before[last]["updated_at"]
    for column in ("id", "match_method", "is_manual", "association_type", "match_confidence", "provisional",
                   "excerpt_context", "created_at"):
        assert now[last][column] == before[last][column]
    # The statement hides a link only while it is active and not manual.
    for item in (own, by_hand, hidden, since_by_hand, since_hidden):
        assert now[item] == before[item]
    assert now[since_by_hand]["is_active"] is True
    # A text-corrected vote keeps every link.
    assert _links_of(after) == after_before


def test_apply_writes_at_most_five_statements_a_meeting(seeded, tmp_path, monkeypatch):
    from docket.services.minutes_reread import apply_reread, plan_reread

    assert [_tally(vote) for vote in parse_minutes(FIVE).votes] == [
        (9, 0, 0, "passed"), (2, 1, 0, "passed"), (1, 2, 0, "failed"), (9, 0, 0, "passed"), (9, 0, 0, "passed")]
    merged, sentence, bare = _seed(seeded, "7461", FIVE, on=date(2013, 10, 1))
    item = _item(seeded, "7461", "2", SIDEWALK, amends="1954-13")
    _link(merged, item, method="resolution_number")
    lone, _ = _seed(seeded, "7462", FORM_H, on=date(2013, 10, 2))
    cache = _cache(tmp_path, "cache", {"7461": FIVE, "7462": FORM_H})

    plan = plan_reread(SLUG, cache, ["7461"])
    assert [(vote["id"], vote["kind"]) for vote in _meeting_of(plan, "7461")["votes"]] == [
        (merged, "tally corrected"), (None, "new"), (None, "new"), (bare, "text corrected"),
        (sentence, "count corrected")]
    statements = _recorded(monkeypatch)
    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    assert result["counts"] == {"meetings_written": 1, "corrected": 3, "added": 2, "links_deactivated": 1}
    writes = _writes(statements)
    # Three corrected votes and two new ones, their member rows and a link: five statements.
    heads = [
        "UPDATE votes v SET yeas = CASE WHEN x.counted THEN x.yeas ELSE v.yeas END, "
        "nays = CASE WHEN x.counted THEN x.nays ELSE v.nays END, "
        "abstentions = CASE WHEN x.counted THEN x.abstentions ELSE v.abstentions END, "
        "result = CASE WHEN x.counted THEN x.result ELSE v.result END, "
        "resolution_number = CASE WHEN x.numbered THEN x.number ELSE v.resolution_number END, "
        "raw_text = x.raw_text, match_context = x.match_context FROM (VALUES (",
        "DELETE FROM member_votes WHERE vote_id = ANY(",
        "INSERT INTO votes (",
        "INSERT INTO member_votes (",
        "UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'reread', updated_at = NOW() FROM (VALUES (",
    ]
    assert len(writes) == 5 and [write.startswith(head) for write, head in zip(writes, heads)] == [True] * 5
    # The rows to change are read once for the save file, in three statements, before the first write.
    assert len(statements) == 8 and statements[3:] == writes
    assert [inserted["external_id"] for inserted in result["meetings"][0]["inserted"]] == [
        "7461-vote-4", "7461-vote-5"]
    assert [row["external_id"] for row in _votes_of(seeded, "7461")] == [
        "7461-vote-1", "7461-vote-2", "7461-vote-3", "7461-vote-4", "7461-vote-5"]
    assert [(row["yeas"], row["nays"]) for row in _votes_of(seeded, "7461")[3:]] == [(2, 1), (1, 2)]

    # A statement with nothing to write is not issued: a meeting with one count-corrected vote takes three.
    del statements[:]
    result = apply_reread(SLUG, plan_reread(SLUG, cache, ["7462"]), tmp_path / "saved-2.json")
    assert result["counts"] == {"meetings_written": 1, "corrected": 1, "added": 0, "links_deactivated": 0}
    assert [write.split(" ")[0:3] for write in _writes(statements)] == [
        ["UPDATE", "votes", "v"], ["DELETE", "FROM", "member_votes"], ["INSERT", "INTO", "member_votes"]]
    assert _vote_row(lone)["nays"] == 0


def test_apply_leaves_a_row_changed_since_the_plan_was_read(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread

    parsed = parse_minutes(LONG_G).votes
    merged, after = _seed(seeded, "7471", LONG_G, on=date(2013, 10, 1))
    item = _item(seeded, "7471", "2", SIDEWALK, amends="1954-13")
    _link(merged, item, method="resolution_number")
    # Rows that are no longer a first-writer minutes vote of their meeting when the write comes.
    other_reader, counted_since = _seed(seeded, "7472", _own(LONG_A, "7472"), on=date(2013, 10, 2))
    other_source, _ = _seed(seeded, "7473", _own(LONG_A, "7473"), on=date(2013, 10, 3))
    moved, _ = _seed(seeded, "7474", _own(LONG_A, "7474"), on=date(2013, 10, 4))
    # A meeting whose every row another hand changed.
    both = _seed(seeded, "7475", _own(LONG_A, "7475"), on=date(2013, 10, 5))
    # A meeting with a stored vote not found in its minutes: none of it is written.
    not_written, _ = _seed(seeded, "7476", _own(LONG_A, "7476"), on=date(2013, 10, 6))
    _row(seeded, "7476", 9, (9, 0, 0), "A vote of some other minutes.\nAyes: Abbott\nNays: None\n", "other minutes",
         on=date(2013, 10, 6))
    # A vote left alone in a meeting that is written.
    long_f = _FILLER_PAVING + FORM_F
    no_nays, no_nays_after = _seed(seeded, "7477", long_f, on=date(2013, 10, 7))
    texts = {"7471": LONG_G, "7477": long_f,
             **{clip: _own(LONG_A, clip) for clip in ("7472", "7473", "7474", "7475", "7476")}}
    cache = _cache(tmp_path, "cache", texts)

    plan = plan_reread(SLUG, cache, sorted(texts))
    assert [vote["kind"] for vote in _meeting_of(plan, "7471")["votes"]] == [
        "tally corrected", "new", "text corrected"]
    assert _verdicts(_entry(plan, merged)) == {item: "to deactivate"}
    assert (_meeting_of(plan, "7476")["write"], _entry(plan, not_written)["kind"]) == (False, "tally corrected")
    assert [(vote["kind"], vote["reason"]) for vote in _meeting_of(plan, "7477")["votes"]] == [
        ("left alone", "no Nays line of its own"), ("text corrected", None)]
    # Another hand changes rows after the plan was read.
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET raw_text = raw_text || ' (edited)' WHERE id = ANY(%s)", ([merged, *both],))
        cur.execute("UPDATE votes SET minutes_reader = 'another reader' WHERE id = %s", (other_reader,))
        cur.execute("UPDATE votes SET yeas = 7 WHERE id = %s", (counted_since,))
        cur.execute("UPDATE votes SET source = 'manual' WHERE id = %s", (other_source,))
        cur.execute("UPDATE votes SET meeting_id = %s WHERE id = %s", (_meeting_id(seeded, "7475"), moved))
    left = (merged, *both, other_reader, other_source, moved, not_written, not_written + 1, no_nays)
    rows = {vote_id: (_vote_row(vote_id), _member_votes(vote_id), _links_of(vote_id)) for vote_id in left}
    votes_before = len(_votes_of(seeded, "7471")) + len(_votes_of(seeded, "7476"))

    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    # Each keeps its counts, its text, its member rows and its links.
    for vote_id in left:
        assert (_vote_row(vote_id), _member_votes(vote_id), _links_of(vote_id)) == rows[vote_id], vote_id
    assert rows[merged][0]["yeas"] == 54 and rows[merged][2][0]["is_active"] is True
    # The vote a block swallowed is not added when the block's row was not written.
    assert len(_votes_of(seeded, "7471")) + len(_votes_of(seeded, "7476")) == votes_before
    # The other vote of the meeting is written.
    assert _vote_row(after)["raw_text"] == parsed[2].raw_text
    # A text-corrected row takes its text and keeps the count another hand gave it.
    row = _vote_row(counted_since)
    assert row["raw_text"] == parse_minutes(_own(LONG_A, "7472")).votes[1].raw_text and row["yeas"] == 7
    assert _vote_row(no_nays_after)["raw_text"] == parse_minutes(long_f).votes[0].raw_text
    # A meeting in which no row was changed is listed with nothing corrected and not counted as written;
    # a meeting not to be written is not listed.
    assert [(done["clip"], done["corrected"], done["added"], done["links_deactivated"], done["inserted"])
            for done in result["meetings"]] == [
        ("7471", 1, 0, 0, []), ("7472", 1, 0, 0, []), ("7473", 1, 0, 0, []), ("7474", 1, 0, 0, []),
        ("7475", 0, 0, 0, []), ("7477", 1, 0, 0, [])]
    assert result["counts"] == {"meetings_written": 5, "corrected": 5, "added": 0, "links_deactivated": 0}
    # The rows of a meeting not written are not in the save file.
    saved = json.loads((tmp_path / "saved.json").read_text())
    assert [meeting["clip"] for meeting in saved["meetings"]] == ["7471", "7472", "7473", "7474", "7475", "7477"]


def test_apply_saves_the_rows_first_refuses_a_save_file_that_exists_and_prints_each_inserted_id(
        seeded, tmp_path, capsys):
    main = _script_main()
    merged, after = _seed(seeded, "7481", LONG_G, on=date(2013, 10, 1))
    item = _item(seeded, "7481", "2", SIDEWALK, amends="1954-13")
    _link(merged, item, method="resolution_number")
    cache = _cache(tmp_path, "cache", {"7481": LONG_G})
    tables = ("votes", "member_votes", "vote_agenda_items")
    before = {table: _checksum(table) for table in tables}
    rows = {"votes": [_vote_row(merged), _vote_row(after)],
            "member_votes": _member_votes(merged) + _member_votes(after),
            "vote_agenda_items": _links_of(merged)}
    save, out_file = tmp_path / "saved.json", tmp_path / "apply.txt"

    # Without --save nothing is read.
    with pytest.raises(SystemExit) as refused:
        main(["apply", "--city", SLUG, "--cache", str(cache)])
    assert refused.value.code == 2
    assert "the following arguments are required: --save" in capsys.readouterr().err
    # A save file that exists is never written over: exit 1, and no row is changed.
    save.write_text("the rows of an earlier run\n")
    assert main(["apply", "--city", SLUG, "--cache", str(cache), "--save", str(save)]) == 1
    captured = capsys.readouterr()
    assert str(save) in captured.err and "nothing written" not in captured.out
    assert save.read_text() == "the rows of an earlier run\n"
    assert {table: _checksum(table) for table in tables} == before
    save.unlink()

    assert main(["apply", "--city", SLUG, "--cache", str(cache), "--save", str(save), "--out", str(out_file)]) == 0
    added = next(row for row in _votes_of(seeded, "7481") if row["id"] not in (merged, after))
    out = capsys.readouterr().out
    listing = (
        f"city={SLUG} meetings=1\n"
        "minutes read=1 not fetched=0 not read=0 no minutes link=0 "
        "shares its minutes=0 named as not its minutes=0\n"
        "stored votes=2 unchanged=0 tally corrected=1 count corrected=0 text corrected=1 new votes=1\n"
        "left alone=0 (no Nays line of its own=0, already stored as another vote=0, not found in the minutes=0)\n"
        "not stored, outside any stored block=0\n"
        "meetings not written, a stored vote was not found=0\n"
        "numbers of tally-corrected votes: kept=0 changed=1 set to NULL=0 set from NULL=0 "
        "withheld by a written ruling=0\n"
        "links of tally-corrected votes: kept=0 to deactivate=1 manual=0 inactive=0\n"
        "2013-10-01 clip 7481: minutes read\n"
        f"vote {merged}: tally corrected 54-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13; "
        f"links kept 0, to deactivate 1 (item {item} by resolution_number); next match none\n"
        f"new vote after vote {merged}: 2-1-0 passed; number 1952-13; next match none\n"
        f"vote {after}: text corrected\n"
        f"rows saved to {save}\n"
        f"inserted vote {added['id']} after vote {merged} clip 7481 external_id 7481-vote-3\n"
        "clip 7481: corrected=2 added=1 links deactivated=1\n"
        "meetings written=1 votes corrected=2 votes added=1 links deactivated=1\n"
    )
    assert out == listing
    # --out keeps the listing and the lines of the write, the inserted ids among them.
    assert out_file.read_text() == listing

    # The save file holds every row the write changed, as it was before the write.
    saved = json.loads(save.read_text())
    assert saved["slug"] == SLUG and [meeting["clip"] for meeting in saved["meetings"]] == ["7481"]
    meeting = saved["meetings"][0]
    assert meeting["meeting_id"] == _meeting_id(seeded, "7481")
    for table in tables:
        assert meeting[table] == json.loads(json.dumps(rows[table], default=str))
    assert meeting["votes"][0]["yeas"] == 54 and _vote_row(merged)["yeas"] == 9

    # A second run has nothing to do, writes no save file, and leaves the first one as it is.
    kept = save.read_text()
    second = tmp_path / "second.json"
    assert main(["apply", "--city", SLUG, "--cache", str(cache), "--save", str(second)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "nothing to do"
    assert not second.exists() and save.read_text() == kept
    # With nothing to do an existing save file is no refusal either.
    assert main(["apply", "--city", SLUG, "--cache", str(cache), "--clip", "7481", "--save", str(save)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "nothing to do"
    assert save.read_text() == kept


def test_apply_writes_a_member_row_only_for_a_name_on_the_roster(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread

    word, _ = _seed(seeded, "7491", WITH_A_WORD, on=date(2013, 10, 1))
    cache = _cache(tmp_path, "cache", {"7491": WITH_A_WORD})
    plan = plan_reread(SLUG, cache)
    # The name is on the dry run's line.
    assert _line_of(plan, word).endswith("; next match none; not on the roster: William")

    apply_reread(SLUG, plan, tmp_path / "saved.json")
    # The count holds every name read; a row is written only for a member.
    row = _vote_row(word)
    assert (row["yeas"], row["nays"], row["abstentions"]) == (4, 0, 0)
    assert _members_of(word) == _member_rows(seeded, "Abbott, Austin", "yea")
    assert all(member["council_member_id"] is not None for member in _member_votes(word))


def test_a_count_corrected_vote_keeps_its_number_and_every_link(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread

    new = parse_minutes(FORM_H).votes[0]
    sentence, _ = _seed(seeded, "7501", FORM_H, on=date(2013, 10, 1))
    # A number no heading of its passage prints, and links no tier would make again.
    _set_number(sentence, "77-13")
    linked = _item(seeded, "7501", "1", ENGINES)
    hidden = _item(seeded, "7501", "2", WAREHOUSE)
    _link(sentence, linked, method="resolution_number")
    _link(sentence, hidden, active=False)
    cache = _cache(tmp_path, "cache", {"7501": FORM_H})
    links = _links_of(sentence)

    plan = plan_reread(SLUG, cache)
    entry = _entry(plan, sentence)
    # Neither its number nor its links are looked at.
    assert (entry["kind"], entry["links"], entry["next_match"]) == ("count corrected", None, None)
    assert _number(plan, sentence) == ("77-13", None, None, None, None)
    assert _line_of(plan, sentence) == f"vote {sentence}: count corrected 9-2-0 passed -> 9-0-0 passed"
    assert _link_counts(plan) == (0, 0, 0, 0)

    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    assert result["counts"] == {"meetings_written": 1, "corrected": 1, "added": 0, "links_deactivated": 0}
    row = _vote_row(sentence)
    assert (row["yeas"], row["nays"], row["abstentions"], row["result"]) == (9, 0, 0, "passed")
    assert row["raw_text"] == new.raw_text and row["match_context"] == new.context[-200:]
    assert row["resolution_number"] == "77-13"
    assert _links_of(sentence) == links
    assert _members_of(sentence) == _member_rows(seeded, NINE, "yea")


def test_the_real_matcher_takes_up_a_new_and_a_corrected_vote_after_apply(seeded, tmp_path):
    from docket.analysis.vote_matcher import match_votes_for_meeting
    from docket.services.minutes_reread import apply_reread, plan_reread

    merged, after = _seed(seeded, "7511", LONG_G, on=date(2013, 10, 1))
    own = _item(seeded, "7511", "1", AVONDALE, amends="1953-13")
    swallowed = _item(seeded, "7511", "2", ENGINES, amends="1952-13")
    last = _item(seeded, "7511", "3", SIDEWALK, amends="1954-13")
    _link(merged, last, method="resolution_number")
    # A corrected vote whose own item it holds a hidden link to.
    hidden, _ = _seed(seeded, "7512", LONG_A, on=date(2013, 10, 2))
    hidden_own = _item(seeded, "7512", "1", AVONDALE, amends="1953-13")
    _link(hidden, hidden_own, method="resolution_number", active=False)
    cache = _cache(tmp_path, "cache", {"7511": LONG_G, "7512": LONG_A})

    plan = plan_reread(SLUG, cache)
    new = _meeting_of(plan, "7511")["votes"][1]
    assert new["kind"] == "new" and new["links"] is None
    # What the dry run says the next matching will do with each vote left with no active link.
    assert (_entry(plan, merged)["next_match"]["item_id"], _entry(plan, merged)["next_match"]["method"]) == (
        own, "resolution_number")
    assert new["next_match"] == {"item_id": swallowed, "item_number": "2", "title": ENGINES,
                                 "method": "resolution_number", "stays_hidden": False}
    assert _entry(plan, hidden)["next_match"]["stays_hidden"] is True
    assert f"new vote after vote {merged}: 2-1-0 passed; number 1952-13; " \
           f"next match item {swallowed} by resolution_number" in _lines(plan)

    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    added = result["meetings"][0]["inserted"][0]["id"]
    assert _active(merged) == {last: False} and _links_of(added) == []

    # The worker's daily matching, as it is.
    match_votes_for_meeting(_meeting_id(seeded, "7511"))
    match_votes_for_meeting(_meeting_id(seeded, "7512"))
    # The corrected vote and the new vote are linked from their own text, as the dry run said.
    assert _active(merged) == {own: True, last: False}
    assert [(link["agenda_item_id"], link["match_method"], link["association_type"], link["is_active"])
            for link in _links_of(added)] == [(swallowed, "resolution_number", "explicit", True)]
    assert _active(after) == {last: True}
    # A hidden link stays hidden, the one the matcher chose again included.
    assert _active(hidden) == {hidden_own: False}


def test_the_runbooks_lines_first_run_second_run_and_a_run_resumed(seeded, tmp_path, capsys):
    from scripts.recover_vote_numbers import main as recover

    main = _script_main()
    assert [vote.resolution_number for vote in parse_minutes(HEADINGS_BEFORE_THE_WINDOW).votes] == [
        "1953-13", "1954-13"]
    first, _ = _seed(seeded, "7521", HEADINGS_BEFORE_THE_WINDOW, on=date(2013, 10, 1))
    # Holding no number, the merged row is one the recovery of numbers reads; it cannot find it.
    _set_number(first, None)
    second, _ = _seed(seeded, "7522", LONG_G, on=date(2013, 10, 8))
    third, _ = _seed(seeded, "7523", FORM_H, on=date(2013, 10, 15))
    cache = _cache(tmp_path, "cache", {"7521": HEADINGS_BEFORE_THE_WINDOW, "7522": LONG_G, "7523": FORM_H})
    rulings = tmp_path / "withheld.md"
    rulings.write_text(f"# Rulings\n\n- vote {second} | withhold | a motion to close the nominations\n")
    common = ["--city", SLUG, "--cache", str(cache), "--withhold", str(rulings)]
    tables = ("votes", "member_votes", "vote_agenda_items")
    before = {table: _checksum(table) for table in tables}

    assert recover(["dry-run", "--city", SLUG, "--cache", str(cache)]) == 0
    assert f"vote {first} 2013-10-01 clip 7521: vote not found in the text" in capsys.readouterr().out.splitlines()

    # The dry run writes nothing.
    assert main(["dry-run", *common, "--out", str(tmp_path / "dry-run.txt")]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"city={SLUG} meetings=3" and lines[-1] == "nothing written"
    assert (f"vote {first}: tally corrected 36-0-0 passed -> 9-0-0 passed; "
            "number NULL -> NULL (2 headings in its passage); links kept 0, to deactivate 0; next match none") in lines
    assert {table: _checksum(table) for table in tables} == before

    # A first run on one meeting writes that meeting.
    one = tmp_path / "saved-7521.json"
    assert main(["apply", *common, "--clip", "7521", "--save", str(one)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"city={SLUG} meetings=1"
    assert lines[-3:] == [f"rows saved to {one}", "clip 7521: corrected=2 added=0 links deactivated=0",
                          "meetings written=1 votes corrected=2 votes added=0 links deactivated=0"]
    assert _vote_row(first)["yeas"] == 9 and _vote_row(first)["resolution_number"] is None
    assert _vote_row(second)["yeas"] == 54

    # The run resumed with no clip named writes only what is left.
    rest = tmp_path / "saved-rest.json"
    assert main(["apply", *common, "--save", str(rest)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"city={SLUG} meetings=2" and lines[8] == "2013-10-08 clip 7522: minutes read"
    assert (f"vote {second}: tally corrected 54-0-0 passed -> 9-0-0 passed; "
            "number 1954-13 -> NULL, withheld by a written ruling; links kept 0, to deactivate 0; "
            "next match none") in lines
    added = next(row for row in _votes_of(seeded, "7522") if row["external_id"] == "7522-vote-3")
    # The rows are saved once, and each meeting's lines follow as it is written.
    assert lines[-5:] == [
        f"rows saved to {rest}",
        f"inserted vote {added['id']} after vote {second} clip 7522 external_id 7522-vote-3",
        "clip 7522: corrected=2 added=1 links deactivated=0",
        "clip 7523: corrected=1 added=0 links deactivated=0",
        "meetings written=2 votes corrected=3 votes added=1 links deactivated=0"]
    # The ruling holds the number back in the write as in the listing.
    assert _vote_row(second)["yeas"] == 9 and _vote_row(second)["resolution_number"] is None
    assert _vote_row(third)["nays"] == 0
    assert [meeting["clip"] for meeting in json.loads(rest.read_text())["meetings"]] == ["7522", "7523"]

    # A second run has nothing to do and writes no save file.
    none = tmp_path / "saved-none.json"
    after = {table: _checksum(table) for table in tables}
    assert main(["apply", *common, "--save", str(none)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"city={SLUG} meetings=0" and lines[-1] == "nothing to do"
    assert not none.exists() and {table: _checksum(table) for table in tables} == after

    # No stored vote's tally is now another's.
    assert main(["detect", "--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines()[1] == (
        "stored tally is not its own text's=0 (no Nays line of its own=0)")

    # And the recovery of numbers, on the same cache, finds the corrected vote in its minutes.
    assert recover(["dry-run", "--city", SLUG, "--cache", str(cache)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "vote not found in the text=0" in lines
    assert (f"vote {first} 2013-10-01 clip 7521: more than one heading in the passage "
            "(2 headings, the last 1953-13)") in lines


# --- another meeting's minutes, their removal (M5) --------------------------------

# An ordinary meeting after more text than a window holds: both readings read it the same.
LONG_D = _FILLER_PAVING + FORM_D
# An empty Nays line before the clerk's sentence, after more text than a window holds.
LONG_H = _filler("drainage") + FORM_H

_TABLES = ("votes", "member_votes", "vote_agenda_items")


def _counts_m5(shares: int = 0, named: int = 0, **given) -> dict:
    """The plan's totals with the two of M5: meetings that share their minutes, and meetings named."""
    return {**_counts(**given), "shares_its_minutes": shares, "named_as_not_its_minutes": named}


def _states(plan: dict) -> list[tuple]:
    return [(m["clip"], m["state"], m["write"], m["stored_votes"], len(m["votes"])) for m in plan["meetings"]]


def _checksums() -> dict:
    return {table: _checksum(table) for table in _TABLES}


def _copy(s: dict, clip: str, n: int, vote, *, on: date, **kwargs) -> int:
    """One vote stored word for word as the first reading read it, in a meeting of the day given."""
    return _stored(s, clip, vote, n, on=on, **kwargs)


def _shares(clip: str, on: str, shared: int, of: int) -> str:
    return f"shares its minutes with clip {clip} ({on}), {shared} of {of} votes word for word"


def _removal_line(vote_id: int, twin_id: int | None, clip: str, on: str, links: str = "0 (active 0, manual 0)") -> str:
    held = (f"vote {vote_id} = vote {twin_id} of clip {clip} ({on})" if twin_id is not None
            else f"vote {vote_id}: no vote of another meeting holds its text")
    return f"{held}; member rows {len(_member_votes(vote_id))}; links {links}"


def test_a_meeting_that_shares_its_minutes_is_refused_until_one_is_named(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread, planned_writes

    wrong = _seed(seeded, "7601", LONG_A, on=date(2019, 10, 22))
    right = _seed(seeded, "7602", LONG_A, on=date(2019, 1, 22))
    # Not twins: another city's meeting, a video's vote and another reader's votes that hold the same texts.
    _first_read(seeded, "7603", LONG_A, on=date(2019, 3, 5), city="other_city_id")
    _copy(seeded, "7604", 1, votes_as_first_read(LONG_A)[0], on=date(2019, 4, 2), source="video_ocr")
    _first_read(seeded, "7605", LONG_A, on=date(2019, 5, 7), reader="mobile_minutes_v1")
    cache = _cache(tmp_path, "cache", {"7601": LONG_A, "7602": LONG_A})
    before = _checksums()

    # Two meetings of different days whose stored votes are word for word each other's: neither is read.
    plan = plan_reread(SLUG, cache)
    assert _states(plan) == [
        ("7602", _shares("7601", "2019-10-22", 2, 2), False, 0, 0),
        ("7601", _shares("7602", "2019-01-22", 2, 2), False, 0, 0),
    ]
    assert _meeting_of(plan, "7602")["twins"] == [
        {"clip": "7601", "meeting_date": date(2019, 10, 22), "shared": 2, "of": 2, "same_day": False}]
    assert plan["counts"] == _counts_m5(meetings=2, shares=2)
    assert planned_writes(plan) == []
    assert _lines(plan)[1] == (
        "minutes read=0 not fetched=0 not read=0 no minutes link=0 shares its minutes=2 named as not its minutes=0")
    assert _lines(plan)[8:] == [
        "2019-01-22 clip 7602: " + _shares("7601", "2019-10-22", 2, 2),
        "2019-10-22 clip 7601: " + _shares("7602", "2019-01-22", 2, 2),
    ]
    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    assert result["nothing_to_do"] is True and not (tmp_path / "saved.json").exists()
    assert _checksums() == before

    # The operator names the one that holds the wrong minutes: it is never read, and the other is read as any.
    plan = plan_reread(SLUG, cache, not_its_minutes={"7601"})
    assert _states(plan) == [
        ("7602", "minutes read", True, 2, 2),
        ("7601", "named as not its minutes", False, 0, 0),
    ]
    assert _kinds_of(plan, "7602") == [(right[0], "tally corrected", None), (right[1], "text corrected", None)]
    assert plan["counts"] == _counts_m5(
        meetings=2, named=1, minutes_read=1, stored_votes=2, tally_corrected=1, text_corrected=1, number_changed=1)
    assert [vote["id"] for vote in planned_writes(plan)] == right
    # Whichever of the two is named.
    plan = plan_reread(SLUG, cache, not_its_minutes={"7602"})
    assert _states(plan) == [
        ("7602", "named as not its minutes", False, 0, 0),
        ("7601", "minutes read", True, 2, 2),
    ]
    assert [vote["id"] for vote in planned_writes(plan)] == wrong
    plan = plan_reread(SLUG, cache, not_its_minutes={"7601", "7602"})
    assert [state for _, state, *_ in _states(plan)] == ["named as not its minutes"] * 2
    assert plan["counts"] == _counts_m5(meetings=2, named=2)
    # A meeting that holds the same texts only as a video's vote or another reader's shares none of its own.
    plan = plan_reread(SLUG, cache, ["7604", "7605"])
    assert _states(plan) == [("7604", "minutes not fetched", False, 0, 0), ("7605", "minutes not fetched", False, 0, 0)]
    assert [meeting["twins"] for meeting in plan["meetings"]] == [[], []]
    # A clip named that the city holds no meeting for is refused, as one named with --clip is.
    with pytest.raises(ValueError, match="7999"):
        plan_reread(SLUG, cache, not_its_minutes={"7999"})
    with pytest.raises(ValueError, match="7603"):
        plan_reread(SLUG, cache, not_its_minutes={"7603"})

    # A part of the votes shared, with more than one meeting, and a text another meeting holds twice.
    merged, after = votes_as_first_read(LONG_G)
    _seed(seeded, "7606", LONG_G, on=date(2019, 6, 4))
    _first_read(seeded, "7607", LONG_H, on=date(2019, 7, 2))
    _copy(seeded, "7607", 3, after, on=date(2019, 7, 2))
    _copy(seeded, "7607", 4, after, on=date(2019, 7, 2))
    # Stored after clip 7607 and held on an earlier day: the meetings shared with are named in date order.
    _copy(seeded, "7608", 1, merged, on=date(2019, 6, 11))
    # The cache holds none of the three: a meeting that shares its minutes is refused before the cache is looked at.
    plan = plan_reread(SLUG, cache, ["7606", "7607", "7608"])
    assert _states(plan) == [
        ("7606", (_shares("7608", "2019-06-11", 1, 2) + " and clip 7607 (2019-07-02), 1 of 2 votes word for word"),
         False, 0, 0),
        ("7608", _shares("7606", "2019-06-04", 1, 1), False, 0, 0),
        ("7607", _shares("7606", "2019-06-04", 2, 4), False, 0, 0),
    ]
    assert plan["counts"] == _counts_m5(meetings=3, shares=3)
    # Naming one of the two it shares with does not free it from the other.
    plan = plan_reread(SLUG, cache, ["7606", "7607"], not_its_minutes={"7608"})
    assert _states(plan) == [
        ("7606", _shares("7607", "2019-07-02", 1, 2), False, 0, 0),
        ("7607", _shares("7606", "2019-06-04", 2, 4), False, 0, 0),
    ]


def test_the_named_meeting_is_listed_and_not_written_and_its_twin_is_reread(seeded, tmp_path, capsys):
    main = _script_main()
    wrong = _seed(seeded, "7611", LONG_A, on=date(2019, 10, 22))
    twin = _seed(seeded, "7612", LONG_A, on=date(2019, 1, 22))
    # A pair of ordinary meetings: neither holds a vote detect names.
    _seed(seeded, "7613", LONG_D, on=date(2019, 11, 5), reading="new")
    _seed(seeded, "7614", LONG_D, on=date(2019, 2, 5), reading="new")
    cache = _cache(tmp_path, "cache", {"7611": LONG_A, "7612": LONG_A, "7613": LONG_D, "7614": LONG_D})
    common = ["--city", SLUG, "--cache", str(cache)]
    before = _checksums()

    def head(meetings: int, read: int, shares: int, named: int, stored: int, unchanged: int, corrected: int) -> list:
        return [
            f"city={SLUG} meetings={meetings}",
            f"minutes read={read} not fetched=0 not read=0 no minutes link=0 "
            f"shares its minutes={shares} named as not its minutes={named}",
            f"stored votes={stored} unchanged={unchanged} tally corrected={corrected} count corrected=0 "
            f"text corrected={corrected} new votes=0",
            "left alone=0 (no Nays line of its own=0, already stored as another vote=0, not found in the minutes=0)",
            "not stored, outside any stored block=0",
            "meetings not written, a stored vote was not found=0",
            f"numbers of tally-corrected votes: kept=0 changed={corrected} set to NULL=0 set from NULL=0 "
            "withheld by a written ruling=0",
            "links of tally-corrected votes: kept=0 to deactivate=0 manual=0 inactive=0",
        ]

    reread = [
        "2019-01-22 clip 7612: minutes read",
        f"vote {twin[0]}: tally corrected 36-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13{NO_LINKS}",
        f"vote {twin[1]}: text corrected",
    ]

    def run(*flags: str) -> list[str]:
        assert main(["dry-run", *common, *flags]) == 0
        return capsys.readouterr().out.splitlines()

    # With none named, the detected pair is refused and the ordinary pair is not read at all.
    assert run() == head(2, 0, 2, 0, 0, 0, 0) + [
        "2019-01-22 clip 7612: " + _shares("7611", "2019-10-22", 2, 2),
        "2019-10-22 clip 7611: " + _shares("7612", "2019-01-22", 2, 2),
        "nothing written",
    ]
    # The named meeting is listed and never read; its twin is read as any meeting.
    assert run("--not-its-minutes", "7611") == head(2, 1, 0, 1, 2, 0, 1) + reread + [
        "2019-10-22 clip 7611: named as not its minutes",
        "nothing written",
    ]
    # A named meeting detect does not name is listed too, and so is its twin, in date order.
    assert run("--not-its-minutes", "7611", "--not-its-minutes", "7613") == head(4, 2, 0, 2, 4, 2, 1) + reread + [
        "2019-02-05 clip 7614: minutes read",
        "2019-10-22 clip 7611: named as not its minutes",
        "2019-11-05 clip 7613: named as not its minutes",
        "nothing written",
    ]
    # With --clip only the meetings named with it are read: no twin is added, and a named one is still not read.
    assert run("--clip", "7614", "--not-its-minutes", "7613") == head(1, 1, 0, 0, 2, 2, 0) + [
        "2019-02-05 clip 7614: minutes read", "nothing written"]
    assert run("--clip", "7613", "--not-its-minutes", "7613") == head(1, 0, 0, 1, 0, 0, 0) + [
        "2019-11-05 clip 7613: named as not its minutes", "nothing written"]
    assert run("--clip", "7614") == head(1, 0, 1, 0, 0, 0, 0) + [
        "2019-02-05 clip 7614: " + _shares("7613", "2019-11-05", 2, 2), "nothing written"]
    # A named meeting is not read whatever the cache holds for it.
    (cache / "minutes-7611.txt").unlink()
    assert run("--not-its-minutes", "7611")[-2] == "2019-10-22 clip 7611: named as not its minutes"
    (cache / "minutes-7611.skip").write_text("no minutes link\n")
    assert run("--not-its-minutes", "7611")[-2] == "2019-10-22 clip 7611: named as not its minutes"
    assert _checksums() == before

    # The write: the twin is corrected and the named meeting's rows stay as they are.
    kept = [_vote_row(vote_id) for vote_id in wrong] + [row for vote_id in wrong for row in _member_votes(vote_id)]
    save = tmp_path / "saved.json"
    assert main(["apply", *common, "--not-its-minutes", "7611", "--save", str(save)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[:8] == head(2, 1, 0, 1, 2, 0, 1)
    assert lines[-4:] == [
        "2019-10-22 clip 7611: named as not its minutes",
        f"rows saved to {save}",
        "clip 7612: corrected=2 added=0 links deactivated=0",
        "meetings written=1 votes corrected=2 votes added=0 links deactivated=0",
    ]
    assert _vote_row(twin[0])["yeas"] == 9
    assert [_vote_row(vote_id) for vote_id in wrong] + [
        row for vote_id in wrong for row in _member_votes(vote_id)] == kept
    assert [meeting["clip"] for meeting in json.loads(save.read_text())["meetings"]] == ["7612"]


def test_remove_lists_and_writes_nothing_without_apply(seeded, tmp_path, capsys):
    from docket.services.minutes_reread import plan_removal

    main = _script_main()
    wrong = _seed(seeded, "7621", LONG_A, on=date(2019, 10, 22))
    twin = _seed(seeded, "7622", LONG_A, on=date(2019, 1, 22))
    first, second = _item(seeded, "7621", "1", AVONDALE), _item(seeded, "7621", "2", SIDEWALK)
    _link(wrong[0], first, method="resolution_number")
    _link(wrong[0], second, active=False)
    # A row the roster gave no member rows, so the two votes' counts of rows differ.
    with db_cursor() as cur:
        cur.execute("DELETE FROM member_votes WHERE vote_id = %s AND member_name <> 'Abbott'", (wrong[1],))
    assert len(_member_votes(wrong[0])) > 1 and len(_member_votes(wrong[1])) == 1
    before = _checksums()

    plan = plan_removal(SLUG, "7621")
    assert plan == {
        "slug": SLUG, "clip": "7621", "meeting_id": _meeting_id(seeded, "7621"), "meeting_date": date(2019, 10, 22),
        "twin": {"clip": "7622", "meeting_date": date(2019, 1, 22)},
        "refused": [],
        "votes": [
            {"id": wrong[0], "twin": {"id": twin[0], "clip": "7622", "meeting_date": date(2019, 1, 22)},
             "member_rows": len(_member_votes(wrong[0])), "links": 2, "links_active": 1, "links_manual": 0},
            {"id": wrong[1], "twin": {"id": twin[1], "clip": "7622", "meeting_date": date(2019, 1, 22)},
             "member_rows": 1, "links": 0, "links_active": 0, "links_manual": 0},
        ],
    }

    assert main(["remove", "--city", SLUG, "--clip", "7621"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        _removal_line(wrong[0], twin[0], "7622", "2019-01-22", "2 (active 1, manual 0)"),
        _removal_line(wrong[1], twin[1], "7622", "2019-01-22"),
        "votes=2 all word for word those of clip 7622",
        "nothing written",
    ]
    assert _checksums() == before
    # --save alone writes nothing either: only --apply removes.
    assert main(["remove", "--city", SLUG, "--clip", "7621", "--save", str(tmp_path / "saved.json")]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "nothing written"
    assert not (tmp_path / "saved.json").exists() and _checksums() == before

    # A clip the city holds no meeting for, and an unknown city, exit 2.
    _first_read(seeded, "7623", LONG_A, on=date(2019, 3, 5), city="other_city_id")
    for flags, named in ((["--city", SLUG, "--clip", "7999"], "7999"), (["--city", SLUG, "--clip", "7623"], "7623"),
                         (["--city", "no_such_city", "--clip", "7621"], "no_such_city")):
        assert main(["remove", *flags]) == 2
        captured = capsys.readouterr()
        assert named in captured.err and captured.out == ""
    with pytest.raises(SystemExit) as refused:
        main(["remove", "--city", SLUG])
    assert refused.value.code == 2 and "--clip" in capsys.readouterr().err


def test_remove_refuses_a_meeting_whose_votes_are_not_all_another_meetings(seeded, tmp_path, capsys):
    from docket.services.minutes_reread import (
        RemovalRefused,
        apply_removal,
        plan_removal,
    )

    main = _script_main()
    # One of its two votes is no other meeting's.
    partly = _seed(seeded, "7631", LONG_A, on=date(2019, 10, 22))
    only = _copy(seeded, "7632", 1, votes_as_first_read(LONG_A)[0], on=date(2019, 1, 22))
    # Each of its votes is another meeting's, and not one meeting's.
    merged, after = votes_as_first_read(LONG_G)
    spread = _seed(seeded, "7633", LONG_G, on=date(2019, 10, 29))
    _copy(seeded, "7630", 1, merged, on=date(2019, 3, 12))
    one = _copy(seeded, "7635", 1, merged, on=date(2019, 2, 12))
    other = _copy(seeded, "7634", 1, after, on=date(2019, 2, 5))
    # Its texts are held by another city's meeting, by a video's vote and by another reader's: none is a twin.
    alone = _seed(seeded, "7636", LONG_B, on=date(2019, 11, 5))
    _first_read(seeded, "7637", LONG_B, on=date(2019, 3, 5), city="other_city_id")
    _copy(seeded, "7638", 1, votes_as_first_read(LONG_B)[0], on=date(2019, 4, 2), source="video_ocr")
    _first_read(seeded, "7639", LONG_B, on=date(2019, 5, 7), reader="mobile_minutes_v1")
    before = _checksums()

    plan = plan_removal(SLUG, "7631")
    assert plan["refused"] == [f"not word for word a vote of another meeting: vote {partly[1]}"]
    assert plan["twin"] is None and [vote["twin"] for vote in plan["votes"]] == [
        {"id": only, "clip": "7632", "meeting_date": date(2019, 1, 22)}, None]
    assert main(["remove", "--city", SLUG, "--clip", "7631"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        _removal_line(partly[0], only, "7632", "2019-01-22"),
        _removal_line(partly[1], None, "", ""),
        "votes=2",
        f"refused: not word for word a vote of another meeting: vote {partly[1]}",
        "nothing written",
    ]
    # The meeting that holds only the shared vote is, by the same rule, all another meeting's.
    assert plan_removal(SLUG, "7632")["refused"] == []

    # The other meetings are named in the order of their dates, and a vote two of them hold is listed
    # with the earlier one's.
    plan = plan_removal(SLUG, "7633")
    assert plan["refused"] == ["word for word votes of more than one other meeting: clip 7634, clip 7635, clip 7630"]
    assert plan["twin"] is None
    assert main(["remove", "--city", SLUG, "--clip", "7633"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        _removal_line(spread[0], one, "7635", "2019-02-12"),
        _removal_line(spread[1], other, "7634", "2019-02-05"),
        "votes=2",
        "refused: word for word votes of more than one other meeting: clip 7634, clip 7635, clip 7630",
        "nothing written",
    ]

    assert plan_removal(SLUG, "7636")["refused"] == [
        f"not word for word a vote of another meeting: vote {alone[0]}, vote {alone[1]}"]

    # Refused, --apply writes nothing: no row and no save file.
    save = tmp_path / "removed.json"
    for clip in ("7631", "7633", "7636"):
        assert main(["remove", "--city", SLUG, "--clip", clip, "--apply", "--save", str(save)]) == 1
        lines = capsys.readouterr().out.splitlines()
        assert lines[-1] == "nothing written" and lines[-2].startswith("refused: ")
        with pytest.raises(RemovalRefused, match="word for word"):
            apply_removal(SLUG, clip, save)
    assert not save.exists() and _checksums() == before


def test_remove_refuses_a_manual_link(seeded, tmp_path, capsys, monkeypatch):
    from docket.services import minutes_reread as reread
    from docket.services.minutes_reread import (
        RemovalRefused,
        apply_removal,
        plan_removal,
    )

    main = _script_main()
    wrong = _seed(seeded, "7641", LONG_A, on=date(2019, 10, 22))
    twin = _seed(seeded, "7642", LONG_A, on=date(2019, 1, 22))
    item, plain = _item(seeded, "7641", "1", AVONDALE), _item(seeded, "7641", "2", SIDEWALK)
    # A link a person made, hidden or not, is not removed by a command.
    _link(wrong[1], item, manual=True, active=False)
    _link(wrong[1], plain)
    # A manual link of the other meeting's vote is nothing of this meeting's.
    _link(twin[0], _item(seeded, "7642", "1", AVONDALE), manual=True)
    before = _checksums()

    plan = plan_removal(SLUG, "7641")
    assert plan["refused"] == [f"a manual link: vote {wrong[1]}"]
    assert plan["twin"] == {"clip": "7642", "meeting_date": date(2019, 1, 22)}
    save = tmp_path / "removed.json"
    assert main(["remove", "--city", SLUG, "--clip", "7641", "--apply", "--save", str(save)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        _removal_line(wrong[0], twin[0], "7642", "2019-01-22"),
        _removal_line(wrong[1], twin[1], "7642", "2019-01-22", "2 (active 1, manual 1)"),
        "votes=2 all word for word those of clip 7642",
        f"refused: a manual link: vote {wrong[1]}",
        "nothing written",
    ]
    with pytest.raises(RemovalRefused, match="a manual link"):
        apply_removal(SLUG, "7641", save)
    assert not save.exists() and _checksums() == before

    # The same meeting once the link is no person's.
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_manual = FALSE WHERE vote_id = %s", (wrong[1],))
    assert plan_removal(SLUG, "7641")["refused"] == []
    assert main(["remove", "--city", SLUG, "--clip", "7641"]) == 0
    assert capsys.readouterr().out.splitlines()[-2:] == [
        "votes=2 all word for word those of clip 7642", "nothing written"]

    # A link a person makes after the listing was read: the write refuses for itself, and that is exit 1 too.
    def refuse(*args):
        raise RemovalRefused(f"a manual link: vote {wrong[1]}")

    monkeypatch.setattr(reread, "apply_removal", refuse)
    assert main(["remove", "--city", SLUG, "--clip", "7641", "--apply", "--save", str(save)]) == 1
    captured = capsys.readouterr()
    assert captured.err.strip() == f"a manual link: vote {wrong[1]}" and "removed=" not in captured.out
    assert not save.exists() and len(_votes_of(seeded, "7641")) == 2


def test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing(
        seeded, tmp_path, monkeypatch, capsys):
    from docket.services import minutes_reread as reread

    main = _script_main()
    wrong = _seed(seeded, "7681", LONG_A, on=date(2019, 10, 22))
    twin = _seed(seeded, "7682", LONG_A, on=date(2019, 1, 22))
    _link(wrong[0], _item(seeded, "7681", "1", AVONDALE), method="resolution_number")
    _link(twin[0], _item(seeded, "7682", "1", AVONDALE), method="resolution_number")
    rows = {"votes": [_vote_row(vote_id) for vote_id in wrong],
            "member_votes": [row for vote_id in wrong for row in _member_votes(vote_id)],
            "vote_agenda_items": _links_of(wrong[0])}
    assert rows["member_votes"] and rows["vote_agenda_items"]
    twins_rows = ([_vote_row(vote_id) for vote_id in twin], [_member_votes(vote_id) for vote_id in twin],
                  _links_of(twin[0]))
    before = _checksums()
    remove = ["remove", "--city", SLUG, "--clip", "7681"]
    save = tmp_path / "removed.json"

    # --apply wants --save.
    with pytest.raises(SystemExit) as refused:
        main([*remove, "--apply"])
    assert refused.value.code == 2 and "--save" in capsys.readouterr().err
    # A save file that exists is never written over: exit 1, and no row is removed.
    save.write_text("the rows of an earlier run\n")
    assert main([*remove, "--apply", "--save", str(save)]) == 1
    captured = capsys.readouterr()
    assert str(save) in captured.err and "removed=" not in captured.out
    assert save.read_text() == "the rows of an earlier run\n" and _checksums() == before
    save.unlink()

    statements = _recorded(monkeypatch)
    assert main([*remove, "--apply", "--save", str(save)]) == 0
    assert capsys.readouterr().out.splitlines()[-3:] == [
        "votes=2 all word for word those of clip 7682",
        f"rows saved to {save}",
        "removed=2",
    ]
    # One statement writes: the votes deleted by id and meeting. Their member rows and links go by cascade.
    writes = _writes(statements)
    assert len(writes) == 1 and writes[0].startswith("DELETE FROM votes WHERE id = ANY(")
    assert _votes_of(seeded, "7681") == []
    assert [_member_votes(vote_id) for vote_id in wrong] == [[], []] and _links_of(wrong[0]) == []
    # The save file holds every row removed, as it was.
    saved = json.loads(save.read_text())
    assert saved["slug"] == SLUG and [meeting["clip"] for meeting in saved["meetings"]] == ["7681"]
    assert saved["meetings"][0]["meeting_id"] == _meeting_id(seeded, "7681")
    for table in _TABLES:
        assert saved["meetings"][0][table] == json.loads(json.dumps(rows[table], default=str))
    # The other meeting's rows are as they were.
    assert ([_vote_row(vote_id) for vote_id in twin], [_member_votes(vote_id) for vote_id in twin],
            _links_of(twin[0])) == twins_rows

    # A second run finds no vote to remove, and writes no save file.
    second = tmp_path / "second.json"
    after = _checksums()
    assert main([*remove, "--apply", "--save", str(second)]) == 0
    assert capsys.readouterr().out.splitlines() == ["votes=0, no first-writer minutes vote to remove", "removed=0"]
    assert main(remove) == 0
    assert capsys.readouterr().out.splitlines() == [
        "votes=0, no first-writer minutes vote to remove", "nothing written"]
    assert not second.exists() and _checksums() == after

    # A vote moved to another meeting after the rows were read is not removed: the delete names the meeting too.
    moved = _seed(seeded, "7683", LONG_G, on=date(2019, 10, 29))
    _seed(seeded, "7684", LONG_G, on=date(2019, 1, 29))
    elsewhere = _meeting_id(seeded, "7682")
    save_rows = reread._save_rows

    def save_then_move(*args):
        save_rows(*args)
        with db_cursor() as cur:
            cur.execute("UPDATE votes SET meeting_id = %s WHERE id = %s", (elsewhere, moved[1]))

    monkeypatch.setattr(reread, "_save_rows", save_then_move)
    assert main(["remove", "--city", SLUG, "--clip", "7683", "--apply", "--save", str(tmp_path / "third.json")]) == 0
    # The last line is the number of votes that went, not the number listed.
    assert capsys.readouterr().out.splitlines()[-3:] == [
        "votes=2 all word for word those of clip 7684", f"rows saved to {tmp_path / 'third.json'}", "removed=1"]
    assert _votes_of(seeded, "7683") == [] and _vote_row(moved[1])["meeting_id"] == elsewhere


def test_remove_leaves_votes_scanned_true_and_other_sources_votes(seeded, tmp_path):
    from docket.services.minutes_reread import apply_removal, plan_removal

    on = date(2019, 10, 22)
    wrong = _seed(seeded, "7691", LONG_A, on=on)
    _seed(seeded, "7692", LONG_A, on=date(2019, 1, 22))
    merged = votes_as_first_read(LONG_A)[0]
    # In the meeting to be emptied: a video's vote and another reader's, each holding a text the other meeting holds.
    video = _copy(seeded, "7691", 7, merged, on=on, source="video_ocr")
    reader = _copy(seeded, "7691", 8, merged, on=on, reader="mobile_minutes_v1")
    item = _item(seeded, "7691", "1", AVONDALE)
    _link(video, item)
    meeting_id = _meeting_id(seeded, "7691")
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO processing_status (meeting_id, votes_scanned, votes_matched) VALUES (%s, TRUE, TRUE)",
            (meeting_id,))

    def kept() -> tuple:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM processing_status WHERE meeting_id = %s", (meeting_id,))
            status = dict(cur.fetchone())
            cur.execute("SELECT * FROM meetings WHERE id = %s", (meeting_id,))
            meeting = dict(cur.fetchone())
            cur.execute("SELECT * FROM agenda_items WHERE meeting_id = %s", (meeting_id,))
            items = [dict(row) for row in cur.fetchall()]
        return status, meeting, items, _vote_row(video), _vote_row(reader), _links_of(video)

    before = kept()
    assert before[0]["votes_scanned"] is True and before[1]["minutes_url"]
    # Only the first writer's minutes votes are listed, and the others neither refuse the removal nor go with it.
    assert [vote["id"] for vote in plan_removal(SLUG, "7691")["votes"]] == wrong
    assert apply_removal(SLUG, "7691", tmp_path / "removed.json") == 2
    assert [row["id"] for row in _votes_of(seeded, "7691")] == [video, reader]
    # Ingest reads a meeting's minutes once: the flag stays, so the wrong file is not read again.
    assert kept() == before
    saved = json.loads((tmp_path / "removed.json").read_text())["meetings"][0]
    assert [row["id"] for row in saved["votes"]] == wrong


def test_two_clips_of_one_day_that_share_votes_are_both_read(seeded, tmp_path):
    from docket.services.minutes_reread import apply_reread, plan_reread

    day = date(2014, 9, 23)
    first = _seed(seeded, "7651", LONG_A, on=day)
    second = _seed(seeded, "7652", LONG_A, on=day)
    cache = _cache(tmp_path, "cache", {"7651": LONG_A, "7652": LONG_A, "7653": LONG_A})

    # Two clips of one meeting day hold that day's minutes, both of them: each is read as any meeting.
    plan = plan_reread(SLUG, cache)
    assert _states(plan) == [("7651", "minutes read", True, 2, 2), ("7652", "minutes read", True, 2, 2)]
    assert _meeting_of(plan, "7651")["twins"] == [
        {"clip": "7652", "meeting_date": day, "shared": 2, "of": 2, "same_day": True}]
    assert plan["counts"] == _counts_m5(
        meetings=2, minutes_read=2, stored_votes=4, tally_corrected=2, text_corrected=2, number_changed=2)

    def lines_of(ids: list[int]) -> list[str]:
        return [f"vote {ids[0]}: tally corrected 36-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13{NO_LINKS}",
                f"vote {ids[1]}: text corrected"]

    # The line says which clip, and how many votes are shared.
    assert _lines(plan)[8:] == [
        "2014-09-23 clip 7651: minutes read, same day as clip 7652, 2 of 2 votes word for word",
        *lines_of(first),
        "2014-09-23 clip 7652: minutes read, same day as clip 7651, 2 of 2 votes word for word",
        *lines_of(second),
    ]

    # A meeting of another day that holds the same votes: each of the three is refused, until that one is named.
    third = _seed(seeded, "7653", LONG_A, on=date(2014, 9, 30))
    plan = plan_reread(SLUG, cache)
    assert _states(plan) == [
        ("7651", _shares("7653", "2014-09-30", 2, 2), False, 0, 0),
        ("7652", _shares("7653", "2014-09-30", 2, 2), False, 0, 0),
        ("7653", _shares("7651", "2014-09-23", 2, 2) + " and clip 7652 (2014-09-23), 2 of 2 votes word for word",
         False, 0, 0),
    ]
    assert _lines(plan)[8] == ("2014-09-23 clip 7651: " + _shares("7653", "2014-09-30", 2, 2)
                               + ", same day as clip 7652, 2 of 2 votes word for word")
    plan = plan_reread(SLUG, cache, not_its_minutes={"7653"})
    assert _states(plan) == [("7651", "minutes read", True, 2, 2), ("7652", "minutes read", True, 2, 2),
                             ("7653", "named as not its minutes", False, 0, 0)]

    result = apply_reread(SLUG, plan, tmp_path / "saved.json")
    assert result["counts"] == {"meetings_written": 2, "corrected": 4, "added": 0, "links_deactivated": 0}
    assert [_vote_row(ids[0])["yeas"] for ids in (first, second, third)] == [9, 9, 36]


def test_fetch_leaves_out_a_named_clip_and_takes_its_twin(seeded, tmp_path, monkeypatch, capsys):
    from docket.services.minutes_reread import fetch

    main = _script_main()
    # A pair detect does not name, and a meeting it names.
    _seed(seeded, "7661", LONG_D, on=date(2019, 10, 22), reading="new")
    _seed(seeded, "7662", LONG_D, on=date(2019, 1, 22), reading="new")
    _first_read(seeded, "7663", FORM_H, on=date(2019, 3, 5))
    fake = _FakeAdapter({_url("7661"): LONG_D, _url("7662"): LONG_D, _url("7663"): FORM_H})
    _fake_adapter(monkeypatch, fake)

    def fetched(name: str, *args, **kwargs) -> list:
        fake.calls.clear()
        rows = fetch(SLUG, tmp_path / name, *args, **kwargs)
        assert fake.calls == [_url(row["clip"]) for row in rows]
        return [(row["clip"], row["status"]) for row in rows]

    # With none named, only the detected meeting is asked for.
    assert fetched("a") == [("7663", "fetched")]
    # The named clip is not asked for; its twin is, beside the detected meeting, in date order.
    assert fetched("b", not_its_minutes={"7661"}) == [("7662", "fetched"), ("7663", "fetched")]
    assert not (tmp_path / "b" / "minutes-7661.txt").exists()
    # With --clip: a clip named both ways is left out, and no twin is added.
    assert fetched("c", ["7661", "7663"], not_its_minutes={"7661"}) == [("7663", "fetched")]
    assert fetched("d", ["7663"], not_its_minutes={"7661"}) == [("7663", "fetched")]
    # A named clip the city holds no meeting for is refused before anything is asked.
    fake.calls.clear()
    with pytest.raises(ValueError, match="7999"):
        fetch(SLUG, tmp_path / "e", not_its_minutes={"7999"})
    assert fake.calls == []

    assert main(["fetch", "--city", SLUG, "--cache", str(tmp_path / "f"), "--not-its-minutes", "7661"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "2019-01-22 clip 7662 fetched",
        "2019-03-05 clip 7663 fetched",
        "meetings=2 fetched=2 cached=0 skipped=0",
    ]
    assert _url("7661") not in fake.calls


def test_the_wrong_meeting_is_removed_first_and_its_twin_is_then_reread(seeded, tmp_path, capsys):
    main = _script_main()
    # Two pairs, each a meeting that holds another day's minutes and the meeting whose minutes they are.
    _seed(seeded, "7671", LONG_A, on=date(2019, 10, 22))
    twin = _seed(seeded, "7672", LONG_A, on=date(2019, 1, 22))
    late = _seed(seeded, "7673", LONG_G, on=date(2019, 10, 29))
    late_twin = _seed(seeded, "7674", LONG_G, on=date(2019, 1, 29))
    cache = _cache(tmp_path, "cache", {"7671": LONG_A, "7672": LONG_A, "7673": LONG_G, "7674": LONG_G})
    common = ["--city", SLUG, "--cache", str(cache)]

    def out() -> list[str]:
        return capsys.readouterr().out.splitlines()

    # The order the runbook gives. The removal as a dry run, then with --apply.
    assert main(["remove", "--city", SLUG, "--clip", "7671"]) == 0
    assert out()[-2:] == ["votes=2 all word for word those of clip 7672", "nothing written"]
    removed = tmp_path / "removed-7671.json"
    assert main(["remove", "--city", SLUG, "--clip", "7671", "--apply", "--save", str(removed)]) == 0
    assert out()[-2:] == [f"rows saved to {removed}", "removed=2"]
    assert _votes_of(seeded, "7671") == []
    # The other meeting now shares its votes with none, and is read with the wrong one named or not.
    assert main(["dry-run", *common, "--clip", "7672"]) == 0
    listing = out()
    assert listing[8:] == [
        "2019-01-22 clip 7672: minutes read",
        f"vote {twin[0]}: tally corrected 36-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13{NO_LINKS}",
        f"vote {twin[1]}: text corrected",
        "nothing written",
    ]
    assert main(["dry-run", *common, "--clip", "7672", "--not-its-minutes", "7671"]) == 0
    assert out() == listing
    assert main(["apply", *common, "--clip", "7672", "--not-its-minutes", "7671",
                 "--save", str(tmp_path / "saved-7672.json")]) == 0
    assert out()[-1] == "meetings written=1 votes corrected=2 votes added=0 links deactivated=0"
    assert _vote_row(twin[0])["yeas"] == 9

    # The other order. The re-read of the other meeting changes the text of its merged vote...
    before = [_vote_row(vote_id) for vote_id in late]
    assert main(["apply", *common, "--clip", "7674", "--not-its-minutes", "7673",
                 "--save", str(tmp_path / "saved-7674.json")]) == 0
    assert out()[-1] == "meetings written=1 votes corrected=2 votes added=1 links deactivated=0"
    assert _vote_row(late_twin[0])["yeas"] == 9
    # ...and the removal, which wants every vote word for word the other meeting's, is then refused.
    refused = tmp_path / "removed-7673.json"
    assert main(["remove", "--city", SLUG, "--clip", "7673", "--apply", "--save", str(refused)]) == 1
    assert out()[-3:] == [
        "votes=2",
        f"refused: not word for word a vote of another meeting: vote {late[0]}, vote {late[1]}",
        "nothing written",
    ]
    assert not refused.exists() and [_vote_row(vote_id) for vote_id in late] == before


def test_apply_writes_reread_on_a_link_it_hides(seeded, tmp_path):
    """Plan `birmingham-vote-links-stop-the-damage`, M4: the link the re-read hides says so
    (`reread`); a link it keeps, a manual link and a link hidden before are given no reason."""
    from docket.services.minutes_reread import apply_reread, plan_reread

    merged, after = _seed(seeded, "7457", LONG_A, on=date(2013, 10, 1))
    own = _item(seeded, "7457", "1", AVONDALE, amends="1953-13")
    last = _item(seeded, "7457", "2", SIDEWALK, amends="1954-13")
    by_hand = _item(seeded, "7457", "3", ENGINES)
    hidden = _item(seeded, "7457", "4", WAREHOUSE)
    _link(merged, own)
    _link(merged, last, method="resolution_number")
    _link(merged, by_hand, manual=True)
    _link(merged, hidden, active=False)
    _link(after, last, method="resolution_number")
    cache = _cache(tmp_path, "cache", {"7457": LONG_A})

    plan = plan_reread(SLUG, cache)
    assert _verdicts(_entry(plan, merged)) == {
        own: "kept", last: "to deactivate", by_hand: "manual", hidden: "inactive"}
    assert {link["deactivated_reason"] for link in _links_of(merged) + _links_of(after)} == {None}

    result = apply_reread(SLUG, plan, tmp_path / "saved.json")

    assert result["counts"]["links_deactivated"] == 1
    assert {link["agenda_item_id"]: (link["is_active"], link["deactivated_reason"]) for link in _links_of(merged)} == {
        own: (True, None), last: (False, "reread"), by_hand: (True, None), hidden: (False, None)}
    assert [(link["is_active"], link["deactivated_reason"]) for link in _links_of(after)] == [(True, None)]


def test_plan_links_of_a_meeting_before_2024_foretell_no_link_by_the_text_tiers(seeded, tmp_path):
    """For a meeting held before 2024-01-01 the matcher asks neither the shared-facts tier nor the
    title's-words tier (plan `birmingham-vote-links-stop-the-damage`, M9), and the dry run's
    `next match`, which is the matcher's own, says `none` where it would have named an item by
    one of them. On the first day of 2024 it names the item as before."""
    from docket.services.minutes_reread import plan_reread

    votes, items = {}, {}
    texts = {clip: _own(LONG_A, clip) for clip in ("7441", "7442")}
    for clip, on in (("7441", date(2023, 12, 31)), ("7442", date(2024, 1, 1))):
        votes[clip], _ = _seed(seeded, clip, texts[clip], on=on)
        items[clip] = _item(seeded, clip, "1", "Remarks of Councilmember Tyson")
        _as_pdf_rows(seeded, clip)
    cache = _cache(tmp_path, "cache", texts)

    plan = plan_reread(SLUG, cache)

    assert _entry(plan, votes["7441"])["next_match"] == "none"
    assert _line_of(plan, votes["7441"]).endswith("; next match none")
    after = _entry(plan, votes["7442"])["next_match"]
    assert (after["item_id"], after["method"]) == (items["7442"], "text_similarity")


def test_plan_links_of_a_meeting_before_2024_keep_a_link_the_text_tiers_name(seeded, tmp_path):
    """The link rule of the re-read is not the daily matching and is asked as it was: a link of a
    tally-corrected vote is kept when the first of all four tiers to answer, on the corrected
    vote, names its item, in a meeting of any year. So the cut on the two text tiers hides no
    link of a meeting before 2024 that the re-read kept before it; only the `next match` of a
    vote left with no link is asked with the meeting's date."""
    from docket.services.minutes_reread import plan_reread

    text = _own(LONG_A, "7443")
    kept, _ = _seed(seeded, "7443", text, on=date(2013, 10, 6))
    named = _item(seeded, "7443", "1", "Remarks of Councilmember Tyson")
    other = _item(seeded, "7443", "2", SIDEWALK)
    _as_pdf_rows(seeded, "7443")
    _link(kept, named)
    _link(kept, other)
    cache = _cache(tmp_path, "cache", {"7443": text})

    plan = plan_reread(SLUG, cache)

    entry = _entry(plan, kept)
    assert entry["kind"] == "tally corrected"
    assert _verdicts(entry) == {named: "kept", other: "to deactivate"}
    assert entry["next_match"] is None


# --- the number tier is paused for a city before 2024 (plan birmingham-item-text-2008-2023, M1) ---


def test_plan_links_of_a_paused_citys_meeting_before_2024_keep_a_link_the_number_names(
        seeded, tmp_path, monkeypatch):
    """The link rule of the re-read is not the daily matching: it is asked without the meeting's
    date, so the pause of the number tier (a meeting before 2024-01-01 of a city the pause
    names) hides no link of a tally-corrected vote that the number names. The `next match` of a
    vote left with no link foretells the daily matching and is asked with the date and the
    city: where only the number would have named an item it says `none`."""
    from docket.analysis import vote_matcher
    from docket.services.minutes_reread import plan_reread

    texts = {clip: _own(LONG_A, clip) for clip in ("7446", "7447")}
    kept, _ = _seed(seeded, "7446", texts["7446"], on=date(2013, 10, 6))
    named = _item(seeded, "7446", "1", AVONDALE, amends="1953-13")
    other = _item(seeded, "7446", "2", SIDEWALK)
    _link(kept, named, method="resolution_number")
    _link(kept, other)
    waiting, _ = _seed(seeded, "7447", texts["7447"], on=date(2013, 10, 13))
    cited = _item(seeded, "7447", "1", AVONDALE, amends="1953-13")
    cache = _cache(tmp_path, "cache", texts)

    def read() -> tuple:
        plan = plan_reread(SLUG, cache)
        match = _entry(plan, waiting)["next_match"]
        return (_verdicts(_entry(plan, kept)), _entry(plan, kept)["next_match"],
                match if isinstance(match, str) else (match["item_id"], match["method"]),
                _line_of(plan, waiting).rsplit("; ", 1)[1])

    # The city is not one the pause names: the number names the item on both asks.
    assert read() == ({named: "kept", other: "to deactivate"}, None, (cited, "resolution_number"),
                      f"next match item {cited} by resolution_number")

    # The pause names Birmingham; these rows are under a city of this file's own, so the set the
    # matcher reads is given that city's slug. The attribute must exist to be replaced.
    assert "birmingham" in vote_matcher.NUMBER_TIER_PAUSED_CITIES
    monkeypatch.setattr(vote_matcher, "NUMBER_TIER_PAUSED_CITIES", frozenset({SLUG}))

    assert read() == ({named: "kept", other: "to deactivate"}, None, "none", "next match none")
