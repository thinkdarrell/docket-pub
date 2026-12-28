"""M7 of plan `birmingham-vote-linking-pilot`: does a mended string reach a written title?

No database. Four stored titles that hold mis-decoded signs are matched to one
agenda item with `match_rows`, and `new_values` gives what the apply (and the
daily adapter) would write. For each, the title to be written is split into
what was kept of the stored title and the agenda's title, and the script says
whether the part kept is the stored title's own characters and whether it
still holds a sign the mend would read.

    PYTHONPATH=src venv/bin/python docs/research/2026-12-28-vote-linking-pilot/m7-scripts/02-mend-and-writes.py
"""
from types import SimpleNamespace

from docket.analysis import agenda_match as am


def misdecoded(text):
    return text.encode("utf-8").decode("cp1252")


PDF_TITLE = ("\u201cAn Ordinance to amend Title 2 \u2013 the city\u2019s code, \u00a7 15, for the fiscal year\u201d "
             "and more text that the player cut off here")
PARSED = SimpleNamespace(item_number="7", title=PDF_TITLE, body="BODY", is_consent=False, sponsor=None)
STORED_OPENING = "\u201cAn Ordinance to amend Title 2 \u2013 the city\u2019s code, \u00a7 15, for the fis"
CASES = {
    "signs after the point of agreement only": "ITEM 7.\n" + misdecoded(STORED_OPENING),
    "a note with a sign, then a mis-decoded opening mark": "ITEM 7.\n" + misdecoded("WITHDRAWN \u2013 " + STORED_OPENING),
    "a note with a sign, no opening mark stored": (
        "ITEM 7.\n" + misdecoded("REVISED \u00a7 ") + "An Ordinance to amend Title 2 - the citys code, 15, for the fiscal"),
    "a bare marker followed by a mis-decoded dash": "ITEM 7. " + misdecoded("\u2013"),
}
for name, stored in CASES.items():
    match = am.match_rows([{"title": stored, "description": None, "item_number": 3}], [PARSED]).rows[0]
    values = am.new_values(match.row, match.parsed, match.outcome, lambda title, body, consent: {})
    if values is None:
        print(f"{name} | {match.outcome} | nothing written")
        continue
    title = values["title"]
    assert title.endswith(PDF_TITLE)
    kept = title[: len(title) - len(PDF_TITLE)]
    print(f"{name} | {match.outcome}"
          f" | the part kept is the stored title's own characters={stored.startswith(kept.rstrip(chr(10)))}"
          f" | kept={kept!r}"
          f" | the part kept still holds a sign the mend would read={am.mend_misdecoded(kept) != kept}")
