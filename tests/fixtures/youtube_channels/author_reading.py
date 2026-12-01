"""The plan author's reading of saved channel listings under the plan's rules (2026-11-30).

Usage:
    proto2.py mobile <listing>... [--rows <date|id|text file>]
    proto2.py birmingham <listing>...
    proto2.py titles <file of slug|title|count>

A listing line is ``<video id>|<seconds or NA>|<title>``. Run with a venv whose
``docket`` is a checkout at the plan's base commit: it imports today's
``parse_title`` and ``classify_title`` to compare against.
"""
import collections
import re
import sys
from datetime import date

from docket.adapters import _helpers as H
from docket.services import youtube_meetings as ym

TODAY = date(2026, 11, 30)
OLD_SESSION = H._session_kind

# --- rule P: the pre-council reading -------------------------------------------
PRE = re.compile(r"\bpre[\s-]*(?:city\s+)?(?:council|conference|meeting)\b", re.I)
COUNCIL_MEETING = re.compile(r"\bcouncil\s+meeting\b", re.I)


def new_session(t):
    if "work session" in t:
        return "work_session"
    if PRE.search(t) and not COUNCIL_MEETING.search(PRE.sub("|", t)):
        return "work_session"
    return OLD_SESSION(t)


def old_classify(title):
    H._session_kind = OLD_SESSION
    return H.classify_title(title)


def new_classify(title):
    H._session_kind = new_session
    try:
        return H.classify_title(title)
    finally:
        H._session_kind = OLD_SESSION


# --- rule D: the date token ------------------------------------------------------
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
WORD = re.compile(
    r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?"
    r"|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s*,?\s*(\d{1,2})(?:st|nd|rd|th)?\s*[,.]*\s*(\d{4})\b",
    re.I,
)
SPACED = re.compile(r"(?<![\d./])(\d{1,2}) (\d{1,2}) (\d{4}|\d{2})(?!\d)")
WEEKDAY_TAIL = re.compile(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\s*,?\s*$", re.I)


def _ymd(y, m, d):
    y = 2000 + int(y) if len(y) == 2 else int(y)
    return date(y, int(m), int(d))


def find_date(t):
    # The first match that is a real date, the patterns in this order; an
    # impossible date (month 13) is passed over, not the end of the search.
    for shape, rx in (("dotted", ym._DATE_TOKEN), ("spelled", WORD), ("spaced", SPACED)):
        for m in rx.finditer(t):
            try:
                if shape == "spelled":
                    d = date(int(m.group(3)), MONTHS.index(m.group(1)[:3].lower()) + 1, int(m.group(2)))
                else:
                    d = _ymd(m.group(3), m.group(1), m.group(2))
            except ValueError:
                continue
            return m.start(), m.end(), d, shape
    return None


def clean(t):
    f = find_date(t)
    if f:
        head = t[: f[0]]
        if f[3] == "spelled":
            head = WEEKDAY_TAIL.sub("", head)
        t = head + " " + t[f[1]:]
    return ym._tidy(ym._PART.sub(" ", t))


def parse(t):
    f = find_date(t)
    if not f:
        return None
    if f[2] < ym._EARLIEST or f[2] > TODAY:
        return None
    rest = t[: f[0]] + " " + t[f[1]:]
    if not ym._MEETING_WORDS.search(rest) or ym._REJECT_WORDS.search(rest):
        return None
    return f[2], clean(t), f[3]


def load(files):
    out = []
    for f in files:
        for line in open(f, encoding="utf-8"):
            vid, dur, t = line.rstrip("\n").split("|", 2)
            out.append((vid, None if dur in ("NA", "None", "") else int(float(dur)), t))
    return out


def main():
    args = sys.argv[1:]
    mode = args.pop(0)
    rows_file = None
    if "--rows" in args:
        i = args.index("--rows")
        rows_file = args[i + 1]
        del args[i: i + 2]
    if mode == "titles":
        ch = collections.Counter()
        ex = []
        n_titles = 0
        for line in open(args[0], encoding="utf-8"):
            slug, rest = line.rstrip("\n").split("|", 1)
            title, n = rest.rsplit("|", 1)
            n_titles += 1
            a, b = old_classify(title), new_classify(title)
            if a != b:
                ch[slug] += int(n)
                ex.append((slug, title, a, b))
        print(n_titles, "distinct stored titles; rows whose classification changes, by city:", dict(ch) or "none")
        for e in ex[:20]:
            print("  ", e)
        return
    vids = load(args)
    shape = collections.Counter()
    oldn = newn = 0
    changed = collections.Counter()
    clschg = []
    groups = {}
    for vid, dur, t in vids:
        o = ym.parse_title(t, today=TODAY)
        p = parse(t)
        oldn += o is not None
        newn += p is not None
        if o is not None and p is not None and (o.meeting_date != p[0] or o.clean_title != p[1]):
            changed["differs"] += 1
        if o is not None and p is None:
            changed["lost"] += 1
        if p is None:
            continue
        shape[p[2]] += 1
        a, b = old_classify(p[1]), new_classify(p[1])
        if a != b:
            clschg.append((p[1], a.session_kind, b.session_kind))
        if dur is not None and dur >= 300:
            groups.setdefault((p[0], ym.body_key(p[1]), b.session_kind == "special"), []).append((vid, dur, t, p[1], b))
    kinds = lambda gs: dict(sorted(collections.Counter(
        f"{g[0][4].meeting_type}/{g[0][4].session_kind}" for g in gs.values()).items()))
    print(f"{mode}: {len(vids)} lines; readable today: {oldn}; readable under the plan: {newn}; by shape: {dict(shape)};"
          f" of today's readable: {dict(changed) or 'none differ'}")
    print(" titles whose class changes:", len(clschg), dict(collections.Counter(f"{a}->{b}" for _, a, b in clschg)))
    print(" groups (300 s or longer):", len(groups), kinds(groups))
    if mode == "mobile":
        since = date(2021, 11, 1)
        g2 = {k: v for k, v in groups.items() if k[0] >= since}
        print(" groups dated on or after 2021-11-01:", len(g2), kinds(g2))
        per = collections.defaultdict(collections.Counter)
        for (d, _, _), g in g2.items():
            per[d][(g[0][4].meeting_type, g[0][4].session_kind)] += 1
        for c in [("council", "regular"), ("council", "work_session"), ("council", "special")]:
            print("  ", c, "days:", sum(1 for d in per if per[d][c]),
                  "; days with two groups:", sorted(str(d) for d in per if per[d][c] > 1))
        if rows_file:
            rows = collections.Counter(date.fromisoformat(l.split("|")[0]) for l in open(rows_file))
            for c in [("council", "regular"), ("council", "work_session"), ("council", "special")]:
                print("  ", c, "days without a meeting on docket.pub:",
                      sorted(str(d) for d in per if per[d][c] and not rows[d]))
        for (d, k, s), g in sorted(g2.items()):
            if g[0][4] == H.Classification("council", "regular", None) and per[d][("council", "regular")] > 1:
                print("    two-group day", d, [x[2] for x in g])
        print(" titles holding 'pre' still read regular:",
              sorted({x[3] for g in groups.values() for x in g if x[4].session_kind == "regular" and re.search(r"\bpre", x[3], re.I)}))
        ex = ["City of Mobile City Council Meeting November 24, 2026", "Mobile City Pre-Council Meeting, November 24, 2026",
              "City of Mobile Planning Commission Meeting Nov 19 , 2026", "City of Mobile City Council Meeting Oct 27, 2026",
              "Mobile Pre-City Council Meeting December 16, 2025", "City of Mobile City Council Pre Meeting Feb 22, 2022",
              "City of Mobile, AL City Council Meeting  - Tuesday, April 14, 2020",
              "Mobile City Pre-Council Meeting, January, 23, 2024", "City Council Pre-Council meeting May 3. 2022",
              "City of Mobile City Council Pre-Meeting Dec15, 2020",
              "City of Mobile, AL City Council Meeting Dec 30, 2025 Live Stream",
              "The Mobile City Council Pre- Conference Meeting, November 8, 2022", "Mobile City Council meeting 1/5/2021",
              "City of Mobile City Council Meeting Part 2 March 8, 2022", "Finance Committee Meeting, November 17, 2026",
              "Gulf Coast Aerospace and Defense Summit 2027", "Mobile City Council Public Safety Committee Meeting",
              "City of Mobile Finance Committee Meeting 8-31-21", "City Council Meeting Pre-Council Meeting April 27, 2022",
              "Resolution 13.45.22 City Council Meeting November 24, 2026"]
    else:
        new = [t for _, _, t in vids if ym.parse_title(t, today=TODAY) is None and parse(t) is not None]
        print(" newly readable:", len(new), dict(collections.Counter(parse(t)[2] for t in new)),
              "; dated on or after 2026-10-31:", [t for t in new if parse(t)[0] >= date(2026, 10, 31)])
        for t in new:
            if parse(t)[2] == "spaced":
                print("    NEW spaced", repr(t))
        ex = ["Birmingham City Council Meeting 11.24.26", "January 7th, 2020 City Council Meeting",
              "July 28th 2020 City Council Meeting", "City Council Meeting August 27th, 2019",
              "Committee of the Whole, January 19, 2022", "Birmingham City Council Meeting 1 14 25",
              "3 17 20 Council Meeting Part 1", "Birmingham City Council Meeting: 09 01 20",
              "City Council Meeting Highlights 2 5 19", "D4 Patton Park Cleanup 04 12 25", "12 14 18Week Ahead Preview",
              "Budget and Finance Committee 01 13 25",
              "Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W.",
              "Regular City Council Meeting- Night Meeting 5:00 Pre- Council"]
    print(" examples:")
    for t in ex:
        p = parse(t)
        k = new_classify(p[1] if p else t)
        if p is None:
            print(f"   {t!r} -> no date; classify_title: {k.meeting_type}/{k.session_kind}/{k.body_name!r}")
        else:
            print(f"   {t!r} -> {p[0]} | {p[1]!r} | {k.meeting_type}/{k.session_kind}/{k.body_name!r}")


main()
