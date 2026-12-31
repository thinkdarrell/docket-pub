"""Plan birmingham-vote-linking-fixes, M4: the figures of the consent rule, and the old years by the mended rules.

Reads files only and opens no database: the pilot's proposals ($OLD/out2), M1's ($OLD/out3), M2's
(out3/m2), M3's (out3/m3) and M4's (out3/m4, written by 03-rematch.sh), the pilot's passages files
and M1's item files, the cached minutes of the old years, the pilot's three link samples (keyed and
blind) in the repository, and the readings in 01-candidates.py. It writes, under $OLD/out3/m4/,
each sample's keyed rows with the pilot's proposal and with M4's and the blind table of the same
rows, and runs `scripts/vote_pilot.py compare-links` on each pair. Every class of the old years
may be read (the plan's Decision Log; Open question 1 at its default).

These are the years the rules were built and adjusted on. Every figure here is "adjusted on": a
record of where the matcher stands on 2010, 2016 and 2022, not a measurement of it. Run from the
worktree root, after 03-rematch.sh:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m4-scripts/04-figures.py > docs/research/2026-12-29-vote-linking-fixes/m4-figures.txt
"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "postgresql://nobody@no-database.invalid:1/none")

from docket.analysis import vote_item_match as m  # noqa: E402
from docket.analysis.vote_passage import read_passages  # noqa: E402

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
HERE = Path(__file__).resolve().parent
STAGES = {"the pilot": OLD / "out2", "M1": OLD / "out3", "M2": OLD / "out3" / "m2", "M3": OLD / "out3" / "m3",
          "M4": OLD / "out3" / "m4"}
OUT = STAGES["M4"]
PILOT = Path("docs/research/2026-12-28-vote-linking-pilot/part-two")
CLASSES = ("tuning", "held_out", "reserve")
SAMPLES = {"tuning-sample": "tuning-sample-after.tsv", "tuning-sample-2": "tuning-sample-2.tsv",
           "final-sample": "final-sample.tsv"}
LINK_COLUMNS = ("n", "stratum", "vote_id", "clip", "meeting_date", "proposal", "method", "reason", "item_id",
                "printed_number", "evidence", "proposed", "quote", "operator", "operator_note")
BLIND_COLUMNS = ("n", "vote_id", "clip", "meeting_date", "index", "asks", "item", "quote", "note")
# What the plan gives as the pilot's figures over the old years' 1,470 paired votes.
PLAN_PILOT = {"link": 986, "no_item": 11, "unlinked": 473, "consent_section": 4731, "amount": 337, "case_number": 96,
              "cited_number": 26, "text": 386, "text+order": 23, "no_candidate": 369, "two_or_more": 65, "no_items": 36}

spec = importlib.util.spec_from_file_location("candidates", HERE / "01-candidates.py")
candidates = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidates)
READ = candidates.READ

# The consent links the session read that the rule does not remove, and M3's: (clip, printed number) -> the reading.
STILL = {
    ("474", "46"): "not right (M3's reading): a stub row whose matter the minutes adopt apart as Resolution No. 1193-10; no heading names it",
    ("474", "49"): "not right: laid on the table by a motion printed between two votes, under no heading",
    ("479", "6"): "not right: Ordinance No. 10-114, introduced by itself after the consent vote, under no heading",
    ("1532", "27"): "not right (second tuning sample, row 8, `wrong`): only `read by the City Clerk`, which is no heading of disposition",
    ("1536", "81"): "not right: the ordinance the minutes defer under THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED; the "
                    "consent stretch holds its words at 0.538, over the floor, so the rule keeps it",
    ("1003", "23"): "right (M3's reading): Resolution No. 2453-16, among the consent agenda's resolutions",
    ("1520", "27"): "right (M3's reading): Resolution No. 112-22, among the consent agenda's resolutions",
    ("1531", "47"): "not read",
}


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(path: Path) -> list[dict]:
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").split("\n") if line]
    return [dict(zip(rows[0], cells)) for cells in rows[1:]]


def tsv(columns, rows: list[dict]) -> str:
    return "\n".join("\t".join(str(cell) for cell in line) for line in [columns, *([row[c] for c in columns] for row in rows)]) + "\n"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def counts(c: Counter, keys=None) -> str:
    return " ".join(f"{k}={c[k]}" for k in (keys or sorted(c))) or "none"


stage = {name: [p for c in CLASSES for p in lines(where / f"proposed-links-{c}.jsonl")] for name, where in STAGES.items()}
by_vote = {name: {p["vote_id"]: p for p in every} for name, every in stage.items()}
items = lines(OLD / "out3" / "items-tuning.jsonl") + lines(OLD / "out3" / "items-held.jsonl")
number_of = {i["item_id"]: str(i["printed_number"]) for i in items}
items_of: dict[str, list[dict]] = {}
for i in items:
    items_of.setdefault(i["clip"], []).append(i)
before, after = stage["M3"], stage["M4"]
by_clip: dict[str, list[dict]] = {}
for p in after:
    by_clip.setdefault(p["clip"], []).append(p)
clips = sorted(by_clip, key=int)
minutes = {clip: (OLD / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8") for clip in clips}
passages = {clip: read_passages(minutes[clip]) for clip in clips}

print("# Plan birmingham-vote-linking-fixes, M4: figures. Written by m4-scripts/04-figures.py; files only, no database.")
print("# The old years (2010, 2016, 2022) are the years every rule of M1 to M4 was built and adjusted on.")
print("# Every figure here is 'adjusted on': a record of where the matcher stands on them, not a measurement.")
print()
print("== the files read")
for path in [where / f"proposed-links-{c}.jsonl" for where in STAGES.values() for c in CLASSES] + \
        [OLD / "out3" / "items-tuning.jsonl", OLD / "out3" / "items-held.jsonl",
         OLD / "out2" / "passages-tuning.jsonl", OLD / "out2" / "passages-held.jsonl"] + \
        [PILOT / name for name in SAMPLES.values()] + [PILOT / f"{name}-blind.tsv" for name in SAMPLES] + \
        [Path("src/docket/analysis/vote_passage.py")]:
    print(f"{sha(path)[:16]}  {len(path.read_text(encoding='utf-8').splitlines()):>5} lines  {path}")
print(f"{sha(Path('src/docket/analysis/vote_item_match.py'))}  src/docket/analysis/vote_item_match.py (sha256, whole)")
print(f"REFUSALS={m.REFUSALS} THIN_SCORE={m.THIN_SCORE} THIN_PAIRS={m.THIN_PAIRS} TEXT_FLOOR={m.TEXT_FLOOR} TEXT_LEAD={m.TEXT_LEAD} "
      f"SERIES_SHARE={m.SERIES_SHARE} SERIES_LEAD={m.SERIES_LEAD}")
print("DISPOSITION_HEADINGS:")
for pattern in m.DISPOSITION_HEADINGS:
    print(f"  {pattern}")
fresh = {}
for clip in clips:
    proposals = m.propose_links(passages[clip], minutes[clip], items_of.get(clip, []))
    for vote in by_clip[clip]:
        fresh[vote["vote_id"]] = proposals[vote["index"]]
print("votes whose proposal by the module as it stands is not M4's rematch file's: "
      f"{sum(1 for p in after if (fresh[p['vote_id']].kind, fresh[p['vote_id']].method, list(fresh[p['vote_id']].item_ids), fresh[p['vote_id']].reason, fresh[p['vote_id']].evidence) != (p['proposal'], p['method'], p['item_ids'], p['reason'], p['evidence']))}")

# ---------------------------------------------------------------------------------------------------
print()
print("== the consent rule (M4): before is M3's rematch, after is M4's  [adjusted on]")
changed = [(b, by_vote["M4"][b["vote_id"]]) for b in before
           if (b["proposal"], b["method"], b["item_ids"], b["reason"], b["evidence"]) !=
           tuple(by_vote["M4"][b["vote_id"]][k] for k in ("proposal", "method", "item_ids", "reason", "evidence"))]
print(f"votes whose proposal differs: {len(changed)}; of them the consent agenda's vote before and after: "
      f"{sum(1 for b, a in changed if b['method'] == 'consent_section' and a['method'] == 'consent_section')}; "
      f"of them a vote that gains an item: {sum(1 for b, a in changed if set(a['item_ids']) - set(b['item_ids']))}")
consent_b = sum(len(p["item_ids"]) for p in before if p["method"] == "consent_section")
consent_a = sum(len(p["item_ids"]) for p in after if p["method"] == "consent_section")
print(f"consent links before={consent_b} after={consent_a} removed={consent_b - consent_a}; "
      f"consent votes before={sum(1 for p in before if p['method'] == 'consent_section')} "
      f"after={sum(1 for p in after if p['method'] == 'consent_section')}")


def scores_of(clip: str):
    agenda = m._items(items_of.get(clip, []))
    words = [m._words(item.text) for item in agenda]
    held = Counter(word for of in words for word in of)
    weight = {word: 1 / n for word, n in held.items()}
    return agenda, words, weight, {item.ids[0]: place for place, item in enumerate(agenda)}


def best_window(text: str, start: int, end: int, words: set, weight: dict, span: int) -> float:
    """The best score of the item's words in any window of `span` characters of text[start:end], stepping 80."""
    return max((m._scores(m._words(text[at:at + span]), [words], weight)[0]
                for at in range(start, max(start + 1, end - span // 2), 80)), default=0.0)


def under_headings(clip: str):
    """The disposing stretches of a meeting with the heading each follows: [(heading, stretch)]."""
    text, found = minutes[clip], []
    ps = passages[clip]
    bounds = [(a.declared_end, b.start) for a, b in zip(ps, ps[1:])] + [(ps[-1].declared_end, len(text))]
    for start, end in bounds:
        stretch = text[start:end]
        heads = list(m._HEADING_RE.finditer(stretch))
        for head, following in zip(heads, [*heads[1:], None]):
            if m._DISPOSITION_RE.fullmatch(head.group(0)):
                found.append((" ".join(head.group(0).split()), stretch[head.end():following.start() if following else len(stretch)]))
    assert [stretch for _h, stretch in found] == m.disposing_stretches(ps, text)
    return found


removed = []
verdicts = Counter()
print("each consent item the rule leaves out: class, clip, consent vote, item; its score in the consent vote's own stretch, the best")
print("score of any window of that stretch (is its document printed there?), its score under the heading; the heading; the reading.")
for b, a in changed:
    clip = a["clip"]
    agenda, words, weight, place = scores_of(clip)
    vote = passages[clip][a["index"]]
    own = m._scores(m._words(minutes[clip][vote.start:vote.declared_end]), words, weight)
    for item_id in [i for i in b["item_ids"] if i not in a["item_ids"]]:
        k = place[item_id]
        span = max(300, int(len(agenda[k].text) * 1.3))
        window = best_window(minutes[clip], vote.start, vote.declared_end, words[k], weight, span)
        held = [(m._scores(m._words(stretch), [words[k]], weight)[0], heading) for heading, stretch in under_headings(clip)]
        score, heading = max(held)
        verdict, quote = READ[clip, number_of[item_id]]
        verdicts[verdict] += 1
        removed.append((a["class"], clip, a["vote_id"], number_of[item_id], verdict, heading))
        print(f"  {a['class']} clip {clip} vote {a['vote_id']} item {number_of[item_id]} (id {item_id}): consent stretch {own[k]:.3f}, "
              f"best window of it {window:.3f}, under the heading {score:.3f} | {heading}")
        print(f"      read: {verdict}. {quote}")
print(f"consent items left out: {len(removed)}, of {len({row[1] for row in removed})} meetings "
      f"(" + ", ".join(f"{c}: {sum(1 for row in removed if row[0] == c)} of {len({row[1] for row in removed if row[0] == c})} meetings" for c in CLASSES) + ")")
print("by the session's reading of the minutes: " + "; ".join(f"{what}: {n}" for what, n in sorted(verdicts.items())) + "; unread: 0")
kinds = Counter("the note of the matters withdrawn" if "withdrawn" in row[5] else
                "introduced, read and deferred" if "INTRODUCED" in row[5] else
                "deferred" if "DEFERRED" in row[5] else "referred" for row in removed)
print("by the heading: " + counts(kinds))
not_right = verdicts[candidates.NOT]
right = sum(n for what, n in verdicts.items() if what != candidates.NOT)
print(f"the trade (kept at up to five right links lost for each link not right removed): links not right removed={not_right}, "
      f"right links lost={right}: {'kept' if right <= 5 * not_right and not_right else 'dropped'}")
print("the right link lost: " + "; ".join(f"clip {row[1]} item {row[3]}" for row in removed if row[4] != candidates.NOT))

print()
print("== what the rule does not reach  [adjusted on; by program but where a reading is named]")
kept_both = []
for clip in clips:
    agenda, words, weight, place = scores_of(clip)
    if not agenda:
        continue
    heads = under_headings(clip)
    if not heads:
        continue
    for p in by_clip[clip]:
        if p["method"] != "consent_section":
            continue
        vote = passages[clip][p["index"]]
        own = m._scores(m._words(minutes[clip][vote.start:vote.declared_end]), words, weight)
        for item_id in p["item_ids"]:
            k = place[item_id]
            score, heading = max((m._scores(m._words(stretch), [words[k]], weight)[0], heading) for heading, stretch in heads)
            if score >= m.TEXT_FLOOR:
                span = max(300, int(len(agenda[k].text) * 1.3))
                window = best_window(minutes[clip], vote.start, vote.declared_end, words[k], weight, span)
                kept_both.append((p["class"], clip, number_of[item_id], own[k], window, score, heading))
print(f"consent links kept whose item stands at the floor under a heading of disposition and in the consent stretch: {len(kept_both)}, "
      f"in {len({row[1] for row in kept_both})} meetings")
likely = [row for row in kept_both if row[5] >= 0.75 and row[4] < 0.5]
print(f"of them, held at 0.75 or more under the heading while no window of the consent stretch holds the item at the floor "
      f"(its document is likely not among the consent agenda's resolutions): {len(likely)}, in {len({row[1] for row in likely})} meetings; "
      "none read but clip 1536 item 81:")
for c, clip, number, own, window, score, heading in likely:
    print(f"  {c} clip {clip} item {number}: consent stretch {own:.3f}, best window of it {window:.3f}, under the heading {score:.3f} | {heading}")
print("the candidates read that stand under no heading, and the known consent misses; each is still the consent vote's:")
for (clip, number), reading in STILL.items():
    taken = [p["vote_id"] for p in by_clip[clip] if p["method"] == "consent_section" and any(number_of[i] == number for i in p["item_ids"])]
    print(f"  clip {clip} item {number}: {'the consent vote ' + str(taken[0]) + ' takes it' if taken else 'NOT taken by the consent vote'}. {reading}")

# ---------------------------------------------------------------------------------------------------
print()
print("== the old years by the mended rules, each stage beside the pilot  [adjusted on, not a measurement]")
METHOD_ORDER = ["consent_section", "amount", "case_number", "cited_number", "text", "text+order", "text+series"]
REASON_ORDER = ["no_candidate", "two_or_more", "no_items", "thin_text", "series_differs", "kind_differs", "role_unknown",
                "no_consent_items", "no_unit", "consent_unit"]
rows = {}
for name, every in stage.items():
    kinds_ = Counter(p["proposal"] for p in every)
    votes = Counter(p["method"] for p in every if p["proposal"] == "link")
    links = Counter()
    for p in every:
        if p["proposal"] == "link":
            links[p["method"]] += len(p["item_ids"])
    reasons = Counter(p["reason"] for p in every if p["proposal"] == "unlinked")
    no_item = Counter(p["reason"] for p in every if p["proposal"] == "no_item")
    rows[name] = (len(every), kinds_, votes, links, reasons, no_item)
    assert not set(votes) - set(METHOD_ORDER) and not set(reasons) - set(REASON_ORDER), (set(votes), set(reasons))
names = list(stage)
print(f"{'':34}" + "".join(f"{name:>11}" for name in names))
print(f"{'paired votes':34}" + "".join(f"{rows[name][0]:>11}" for name in names))
for kind in ("link", "no_item", "unlinked"):
    print(f"{'votes proposed ' + kind:34}" + "".join(f"{rows[name][1][kind]:>11}" for name in names))
print(f"{'links, all':34}" + "".join(f"{sum(rows[name][3].values()):>11}" for name in names))
for method in METHOD_ORDER:
    print(f"{'links by ' + method:34}" + "".join(f"{rows[name][3][method]:>11}" for name in names))
for method in METHOD_ORDER:
    print(f"{'votes linked by ' + method:34}" + "".join(f"{rows[name][2][method]:>11}" for name in names))
for reason in REASON_ORDER:
    print(f"{'unlinked: ' + reason:34}" + "".join(f"{rows[name][4][reason]:>11}" for name in names))
print(f"{'no_item: procedural':34}" + "".join(f"{rows[name][5]['procedural']:>11}" for name in names))
pilot = rows["the pilot"]
got = {"link": pilot[1]["link"], "no_item": pilot[1]["no_item"], "unlinked": pilot[1]["unlinked"],
       **{k: pilot[3][k] for k in ("consent_section", "amount", "case_number", "cited_number", "text", "text+order")},
       **{k: pilot[4][k] for k in ("no_candidate", "two_or_more", "no_items")}}
print("the pilot's column against the figures the plan gives for it: " + ("the same" if got == PLAN_PILOT else f"DIFFERS: {got}"))
m4 = rows["M4"]
print(f"M4 beside the pilot: votes proposed a link {pilot[1]['link']} -> {m4[1]['link']} of {m4[0]} "
      f"({100 * pilot[1]['link'] / pilot[0]:.1f}% -> {100 * m4[1]['link'] / m4[0]:.1f}%); unlinked {pilot[1]['unlinked']} -> {m4[1]['unlinked']}; "
      f"links {sum(pilot[3].values())} -> {sum(m4[3].values())}; consent links {pilot[3]['consent_section']} -> {m4[3]['consent_section']} "
      f"({100 * m4[3]['consent_section'] / sum(m4[3].values()):.1f}% of all links now)")
print("by class, M4: " + "; ".join(
    f"{c}: votes={sum(1 for p in after if p['class'] == c)} link={sum(1 for p in after if p['class'] == c and p['proposal'] == 'link')} "
    f"no_item={sum(1 for p in after if p['class'] == c and p['proposal'] == 'no_item')} "
    f"unlinked={sum(1 for p in after if p['class'] == c and p['proposal'] == 'unlinked')}" for c in CLASSES))
moved = Counter()
for p in stage["the pilot"]:
    a = by_vote["M4"][p["vote_id"]]
    was = p["method"] if p["proposal"] == "link" else f"{p['proposal']}:{p['reason']}"
    now = a["method"] if a["proposal"] == "link" else f"{a['proposal']}:{a['reason']}"
    if was != now:
        moved[f"{was}->{now}"] += 1
    elif p["proposal"] == "link" and p["method"] != "consent_section" and p["item_ids"] != a["item_ids"]:
        moved[f"{was}->{now} (another item)"] += 1
print("votes whose method or reason differs between the pilot and M4: " + counts(moved))

# ---------------------------------------------------------------------------------------------------
print()
print("== the pilot's three link samples, scored once more  [adjusted on: every rule was built with these rows in sight]")
blind_of = {sample: table(PILOT / f"{sample}-blind.tsv") for sample in SAMPLES}
keyed_of = {sample: table(PILOT / keyed) for sample, keyed in SAMPLES.items()}
SET_APART: set[tuple[str, str]] = set()
GONE: dict[str, list[tuple[str, dict]]] = {"the pilot": [], "M4": []}


def keyed_rows(sample: str, name: str) -> tuple[list[dict], list[dict]]:
    """The sample's rows with the proposal of stage `name`, and the blind rows beside them.

    A consent row asks of one item of the consent vote; when the vote no longer takes that item the row is
    no row `compare-links` can score (the link asked about is not proposed) and is left out of both and
    counted apart (GONE).
    """
    out, blind = [], []
    for row, read in zip(keyed_of[sample], blind_of[sample]):
        assert (row["n"], row["vote_id"]) == (read["n"], read["vote_id"])
        p = by_vote[name][int(row["vote_id"])]
        new = {**row, "proposal": p["proposal"], "method": p["method"] or "", "reason": p["reason"] or "",
               "evidence": p["evidence"] or "", "proposed": "", "quote": "", "operator": "", "operator_note": ""}
        if row["method"] == "consent_section":
            if p["method"] != "consent_section" or int(row["item_id"]) not in p["item_ids"]:
                GONE[name].append((sample, row))
                continue
        elif p["proposal"] == "link":
            if p["method"] == "consent_section":
                # Final-sample row 133 (clip 1541): the consent agenda's own vote, sampled by the pilot as a vote
                # with no link; it names no one item and is set apart, as M1 to M3 set it.
                SET_APART.add((sample, row["n"]))
                new["item_id"] = new["printed_number"] = ""
            else:
                new["item_id"] = str(p["item_ids"][0])
                new["printed_number"] = number_of[p["item_ids"][0]]
        else:
            new["item_id"] = new["printed_number"] = ""
        out.append(new)
        blind.append(read)
    return out, blind


compared = {}
for sample in SAMPLES:
    for name, label in (("the pilot", "pilot"), ("M4", "m4")):
        rows_, blind = keyed_rows(sample, name)
        path, blind_path = OUT / f"rescored-{sample}-{label}.tsv", OUT / f"rescored-{sample}-{label}-blind.tsv"
        path.write_text(tsv(LINK_COLUMNS, rows_), encoding="utf-8")
        blind_path.write_text(tsv(BLIND_COLUMNS, blind), encoding="utf-8")
        done = subprocess.run([sys.executable, "scripts/vote_pilot.py", "compare-links", "--blind", str(blind_path), "--keyed", str(path)],
                              capture_output=True, text=True, env=dict(os.environ))
        if done.returncode != 0:
            raise SystemExit(f"compare-links exit {done.returncode}: {done.stderr}")
        print(f"{sample}, {name}: " + done.stdout.splitlines()[0] + f"  [{path.name} sha256 {sha(path)[:16]}]")
        compared[(sample, name)] = {row["n"]: row for row in table(path)}
for sample, n in sorted(SET_APART):
    print(f"set apart, and in no tally below: {sample} row {n} (the consent agenda's own vote of clip 1541, as in M1's to M3's figures).")
for name in ("the pilot", "M4"):
    print(f"consent rows whose link is not proposed by {name} (left out of compare-links, counted beside it): "
          + (", ".join(f"{sample} row {row['n']} (clip {row['clip']} item {row['printed_number']}; blind reading "
                       f"`{next(b['item'] for b in blind_of[sample] if b['n'] == row['n'])}`, operator `{row['operator']}`)"
                       for sample, row in GONE[name]) or "none"))

print()
print("by `compare-links` against the blind tables (a link is `right` when it is to the item read, or `yes` for a consent row; a vote")
print("with no link is `right` when none was read, else `should link`):")
total = {name: Counter() for name in ("the pilot", "M4")}
for sample in SAMPLES:
    for name in ("the pilot", "M4"):
        c = Counter()
        for n, row in compared[(sample, name)].items():
            if (sample, n) in SET_APART:
                continue
            c[f"{'link' if row['proposal'] == 'link' else 'no link'} {row['proposed']}"] += 1
        for key, value in c.items():
            total[name][key] += value
        gone = [row for s, row in GONE[name] if s == sample]
        print(f"  {sample}, {name}: " + counts(c) + f" | consent rows no longer proposed={len(gone)}")
KEYS = ["link right", "link differs", "no link right", "no link should link"]
for name in ("the pilot", "M4"):
    c = total[name]
    links = c["link right"] + c["link differs"]
    print(f"  the three samples, {name}: " + counts(c, KEYS) + f" | links as read {c['link right']} of {links} "
          f"({100 * c['link right'] / links:.1f}%) | consent rows no longer proposed={len(GONE[name])}")
print("  by method, the three samples together, links as read of links (the pilot -> M4):")
for method in METHOD_ORDER:
    cells = []
    for name in ("the pilot", "M4"):
        got_ = [row for sample in SAMPLES for n, row in compared[(sample, name)].items()
                if (sample, n) not in SET_APART and row["proposal"] == "link" and row["method"] == method]
        cells.append(f"{sum(1 for row in got_ if row['proposed'] == 'right')} of {len(got_)}")
    print(f"    {method}: {cells[0]} -> {cells[1]}")

print()
print("by the operator's column of the pilot's keyed files (the operator ruled on the pilot's proposal for each row; where M4 proposes")
print("the same thing the ruling stands, and where it differs the row is set against its blind reading):")
overall = Counter()
for sample in SAMPLES:
    c = Counter()
    for row in keyed_of[sample]:
        n, operator = row["n"], row["operator"]
        if (sample, n) in SET_APART:
            continue
        gone = any(s == sample and r["n"] == n for s, r in GONE["M4"])
        now = None if gone else compared[(sample, "M4")][n]
        read = next(b["item"] for b in blind_of[sample] if b["n"] == n)
        if row["proposal"] == "link":
            still = (not gone) and now["proposal"] == "link" and (row["method"] == "consent_section" or now["printed_number"] == row["printed_number"])
            other = (not gone) and now["proposal"] == "link" and not still
            state = "still proposed" if still else ("now linked to another item" if other else "no longer proposed")
            c[f"link {'right' if operator == 'right' else 'not right'}: {state}"] += 1
            if operator != "right" or not still:
                print(f"    {sample} row {n} clip {row['clip']} vote {row['vote_id']}: the pilot's {row['method']} item {row['printed_number']}, "
                      f"operator `{operator}` -> {state}" + ("" if gone or still else f" ({now['method'] or now['reason']})"))
        elif operator == "should link":
            if now["proposal"] == "link":
                c["should link: now linked to the item read" if now["proposed"] == "right" else "should link: now linked to another item"] += 1
            else:
                c["should link: still no link"] += 1
        else:
            if now["proposal"] == "link":
                c["no link, right: now given a link"] += 1
                print(f"    {sample} row {n} clip {row['clip']} vote {row['vote_id']}: the pilot's {row['proposal']}:{row['reason']}, operator "
                      f"`{operator}`, blind reading `{read}` -> now {now['method']} item {now['printed_number']}")
            else:
                c["no link, right: still no link"] += 1
    print(f"  {sample}: " + "; ".join(f"{k}={v}" for k, v in sorted(c.items())))
    for key, value in c.items():
        overall[key] += value
print("  the three samples: " + "; ".join(f"{k}={v}" for k, v in sorted(overall.items())))
not_right_rows = sum(v for k, v in overall.items() if k.startswith("link not right"))
right_rows = sum(v for k, v in overall.items() if k.startswith("link right"))
should = sum(v for k, v in overall.items() if k.startswith("should link"))
print(f"  of the {not_right_rows} sampled links not right in the operator's column, no longer proposed: "
      f"{overall['link not right: no longer proposed']}; still proposed: {overall['link not right: still proposed']}")
print(f"  of the {right_rows} sampled links right in the operator's column, lost: "
      f"{overall['link right: no longer proposed'] + overall['link right: now linked to another item']}")
print(f"  of the {should} sampled votes that should have linked (final-sample row 133 apart), now linked to the item read: {overall['should link: now linked to the item read']}; "
      f"to another item: {overall['should link: now linked to another item']}; still no link: {overall['should link: still no link']}")
print("  the rows `no link, right: now given a link` are votes of clip 985, sampled when the meeting had no stored item: the pilot's tuning")
print("  readings answered such rows `none` by convention (the plan's Surprises, M1), so `compare-links` counts their links `differs`; no")
print("  blind reading names an item for them. The operator's look at them (the plan's Decision Log; a record, not a ruling) held each `Yes`.")
final = Counter()
for row in keyed_of["final-sample"]:
    n = row["n"]
    if ("final-sample", n) in SET_APART or row["proposal"] != "link":
        continue
    gone = any(s == "final-sample" and r["n"] == n for s, r in GONE["M4"])
    now = None if gone else compared[("final-sample", "M4")][n]
    still = (not gone) and now["proposal"] == "link" and (row["method"] == "consent_section" or now["printed_number"] == row["printed_number"])
    if still:
        final[(row["method"], row["operator"] == "right")] += 1
print("  the final sample's links of the pilot that M4 still proposes, right of read by the operator's column (the pilot's own figure beside it):")
for method in METHOD_ORDER[:6]:
    was = [row for row in keyed_of["final-sample"] if row["proposal"] == "link" and row["method"] == method]
    print(f"    {method}: {final[(method, True)]} of {final[(method, True)] + final[(method, False)]} "
          f"(the pilot: {sum(1 for row in was if row['operator'] == 'right')} of {len(was)})")
kept_links = sum(final.values())
print(f"    all: {sum(v for (meth, ok), v in final.items() if ok)} of {kept_links} "
      f"(the pilot: {sum(1 for row in keyed_of['final-sample'] if row['proposal'] == 'link' and row['operator'] == 'right')} of "
      f"{sum(1 for row in keyed_of['final-sample'] if row['proposal'] == 'link')}); the links M4 newly proposes on the sample's rows "
      "have no operator's ruling and are in the line of `should link` above")

# ---------------------------------------------------------------------------------------------------
print()
print("== how much of the consent links has been read")
sampled = {}
for sample in SAMPLES:
    for row in keyed_of[sample]:
        if row["method"] == "consent_section":
            sampled[(int(row["vote_id"]), int(row["item_id"]))] = (sample, row["n"], row["operator"])
now_links = {(p["vote_id"], item_id) for p in after if p["method"] == "consent_section" for item_id in p["item_ids"]}
in_sample = [key for key in sampled if key in now_links]
print(f"consent links of M4: {len(now_links)}, of {sum(1 for p in after if p['method'] == 'consent_section')} consent votes; "
      f"{100 * len(now_links) / sum(m4[3].values()):.1f}% of all {sum(m4[3].values())} proposed links")
print(f"consent links the pilot's three samples read blind: {len(sampled)} (distinct vote and item); still proposed by M4: {len(in_sample)}, "
      f"of them `right` in the operator's column {sum(1 for key in in_sample if sampled[key][2] == 'right')}")
blind_read = {(by_vote["M4"][vote_id]["clip"], number_of[item_id]) for vote_id, item_id in in_sample}
by_session = [key for key in STILL if key != ("1531", "47") and key not in blind_read]
print(f"consent links still proposed that a session read in the minutes without a blind reading (M3's and M4's), beyond those: "
      f"{len(by_session)} ({', '.join(f'clip {clip} item {number}' for clip, number in by_session)})")
print(f"so of the {len(now_links)} consent links M4 proposes, {len(in_sample)} were read blind ({100 * len(in_sample) / len(now_links):.1f}%) and "
      f"{len(by_session)} more by a session; the other {len(now_links) - len(in_sample) - len(by_session)} "
      f"({100 * (len(now_links) - len(in_sample) - len(by_session)) / len(now_links):.1f}%) have been read by nobody")
print(f"and of the {consent_b - consent_a} the rule removed, every one was read by the M4 session, which built the rule: not a blind reading")
