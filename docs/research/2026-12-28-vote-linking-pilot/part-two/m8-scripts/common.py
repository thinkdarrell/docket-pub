"""What the reading aids of M8 share (plan `birmingham-vote-linking-pilot-rematch`, M8).

The clips a reading may open are those of the blind table of the final sample and
no other: each is of class held_out, and none is a twin. Nothing here reads the
keyed file, a proposals file or a passages file, and nothing matches a vote to an item.
"""
import csv
import re
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
BLIND = RUN / "out2" / "final-sample-blind.tsv"
SHEET = RUN / "out2" / "final-sample-blind.md"
HERE = Path(__file__).resolve().parent
TWINS = {"453", "454", "952", "953"}
COLUMNS = ("n", "vote_id", "clip", "meeting_date", "index", "asks", "item", "quote", "note")


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


def blind_rows():
    rows = list(csv.DictReader(BLIND.open(encoding="utf-8", newline=""), delimiter="\t", quoting=csv.QUOTE_NONE))
    assert tuple(rows[0].keys()) == COLUMNS, rows[0].keys()
    return rows


def sampled_clips():
    return {row["clip"] for row in blind_rows()}


def allowed(clip):
    assert clip in sampled_clips(), "not a meeting of the final sample: %s" % clip
    assert meeting_class(clip) == "held_out" and clip not in TWINS and clip != "1572", clip
    return clip


def minutes(clip):
    return (RUN / "minutes" / ("minutes-%s.txt" % allowed(clip))).read_text(encoding="utf-8")


def agenda(clip):
    return (RUN / "agendas" / ("%s.txt" % allowed(clip))).read_text(encoding="utf-8", errors="replace")


def batches():
    out = {}
    for line in (HERE / "batches.tsv").read_text(encoding="utf-8").split("\n")[1:]:
        if line:
            b, clips = line.split("\t")
            out[b] = clips.split()
    return out
