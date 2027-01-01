"""docket.adapters.granicus.raw_votes_from_parse: each vote ingest stores carries what the reader of a
vote's own passage read (plan `birmingham-vote-passages`, M2).

The fixture is clip 478 (2010-08-24), a whole minutes text of the pilot's tuning meetings: seven votes,
two unanimous-consent pairs (a roll call on the motion for unanimous consent, then one on the
resolution itself) and the consent agenda's block. `tests/unit/test_vote_passage.py` pins the
reader's reading of it; this file pins that `raw_votes_from_parse` carries that reading, vote by vote,
and what it does when the reader's list is not the parse's. No database, no network.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import replace
from pathlib import Path

from docket.adapters.granicus import raw_votes_from_parse
from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_passage import READER_VERSION, passage_columns

FIXTURE = Path(__file__).parent.parent / "fixtures" / "minutes" / "pilot" / "minutes-478.txt"
SHA256 = "6040746f85abd3b6b1692eedbed7f1ea99d3e59241a927fe2e27abf62062350e"

# The nine fields `RawVote` carries from the reader, the keys of `passage_columns` less `index`.
FIELDS = ("passage", "passage_start", "passage_end", "caption", "motion_text", "declared_text",
          "vote_role", "unit_index", "passage_reader")
UC_RESOLUTION = "the motion to give unanimous consent for adoption of said resolution adopted"


def _text() -> str:
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA256
    return raw.decode("utf-8")


def test_each_vote_carries_the_readers_columns_for_its_place():
    text = _text()
    raws = raw_votes_from_parse(parse_minutes(text), "478")
    assert [raw.external_id for raw in raws] == [f"478-vote-{n}" for n in range(1, 8)]
    # The second roll call of each unanimous-consent pair is a bare motion on the resolution the first
    # introduced: its unit is the first's place in the list, from 0.
    assert [(raw.vote_role, raw.unit_index) for raw in raws] == [
        ("unanimous_consent", None), ("adoption", 0), ("consent_block", None), ("adoption", None),
        ("adoption", None), ("unanimous_consent", None), ("adoption", 5)]
    # Every one of the nine fields is the reader's value for the vote at the same place.
    for raw, columns in zip(raws, passage_columns(text), strict=True):
        assert {field: getattr(raw, field) for field in FIELDS} == {field: columns[field] for field in FIELDS}
    assert {raw.passage_reader for raw in raws} == {READER_VERSION} == {"vote_passage/2"}


def test_the_passage_is_the_votes_own_and_the_consent_block_is_stored_capped():
    text = _text()
    first, second, block, *_ = raw_votes_from_parse(parse_minutes(text), "478")
    assert first.passage.startswith("The following resolution was introduced")
    assert first.caption.startswith("RESOLUTION NO. 1264-10")
    assert "unanimous consent be granted to adopt said resolution" in first.motion_text
    assert first.declared_text == UC_RESOLUTION
    # The passage begins where its offset says, in the minutes text the city's PDF gave, and ends
    # at its own `Ayes:` label.
    assert text[first.passage_start:].startswith(first.passage[:80])
    assert text[first.passage_end:].startswith("Ayes:")
    # The second roll call's passage holds only its own motion; it introduces and captions nothing.
    assert second.passage.lstrip().startswith(
        "Whereupon Councilmember Royal made a motion that said resolution be adopted")
    assert (second.caption, second.declared_text) == (None, "said resolution adopted")
    assert first.passage_end < second.passage_start < second.passage_end < block.passage_start
    # The consent agenda's block is stored as its first and last 3,000 characters; its offsets stay whole.
    assert " [... " in block.passage and " characters ...] " in block.passage
    assert len(block.passage) < 7000 < block.passage_end - block.passage_start
    # The 1,500-character window, the counts and the members are what they were.
    assert all(raw.raw_text and raw.yeas is not None and raw.member_votes for raw in (first, second, block))


def test_the_reader_is_asked_once_for_a_meeting(monkeypatch):
    from docket.adapters import granicus

    asked: list[int] = []
    reader = granicus.passage_columns

    def counted(text: str) -> list[dict]:
        asked.append(len(text))
        return reader(text)

    monkeypatch.setattr(granicus, "passage_columns", counted)
    text = _text()
    raws = raw_votes_from_parse(parse_minutes(text), "478")
    assert len(raws) == 7 and asked == [len(text)]


def test_a_reader_list_of_another_length_fills_nothing_and_logs_one_warning(caplog):
    text = _text()
    result = parse_minutes(text)
    # Six parsed votes handed in; the reader reads seven from the text.
    short = replace(result, votes=result.votes[:-1])
    with caplog.at_level(logging.WARNING, logger="docket.adapters.granicus"):
        raws = raw_votes_from_parse(short, "478")
    # Every vote is kept, with what ingest stored before: the counts, the window, the members.
    assert [raw.external_id for raw in raws] == [f"478-vote-{n}" for n in range(1, 7)]
    assert all(raw.raw_text and raw.yeas is not None and raw.result == "passed" for raw in raws)
    # And the nine fields are None on every one of them.
    assert {getattr(raw, field) for raw in raws for field in FIELDS} == {None}
    warnings = [record for record in caplog.records if record.levelno == logging.WARNING]
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert "478" in message and "7" in message and "6" in message
