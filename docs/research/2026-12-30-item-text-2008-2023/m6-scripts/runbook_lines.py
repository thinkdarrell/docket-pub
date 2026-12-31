"""Plan `birmingham-item-text-2008-2023`, M6: turn the runbook's own command lines into the rehearsal.

    runbook_lines.py RUNBOOK SCRATCH WORKDIR > drive.zsh

Reads `docs/runbooks/birmingham-item-text-2008-2023.md`, takes every indented line up to "What a
session ran" and sorts it into a command line (by its first word) or a line of expected output;
a line it cannot sort is an error. It writes each command line, as the runbook has it, to a file
of its own under WORKDIR and prints a zsh script that sources those files in the runbook's order
for every year, 2023 down to 2008, with the two pauses, the vacuums and the last check where the
runbook puts them, then the undo of one meeting and of a year, then, each on a year made to stand as not yet
applied (undone, its record and applied file removed), an apply made with PGOPTIONS still set and
two killed applies (`interrupted.py`), each followed by the runbook's own lines.

What is put in place of the runbook's text, and nothing else:

    the line that reads production's address from Railway      not run (DATABASE_URL is the throwaway database's)
    export RUN=/home/thinkdarrell/docket-pub-runs/item-text     export RUN=SCRATCH
    git checkout main && git pull; the two scripts/deploy.sh    not run
    DEPLOYED=$(railway ssh ...)                                 DEPLOYED=$(git rev-parse HEAD | tr -d '[:space:]')
    Y=2023                                                      Y=<the year in hand>
    CLIP=<clip>                                                 CLIP=251

A year the seed holds (2023, 2021, 2008) is printed whole; of a year it does not hold, each
line's count of printed lines and its last line. At the end the script lists every command line
of the runbook that was not run.
"""
import re
import shlex
import sys
from pathlib import Path

COMMANDS = ("export ", "mkdir ", "set -o ", "psql ", "git ", "venv/bin/python ", "grep ", "scripts/deploy.sh ",
            "DEPLOYED=", "cat ", "ls ", "[ -e ", "Y=", "case ", "diff ", "unset ", "echo ", "jq ", "CLIP=", "MID=")
EXPECTED = ("database size ", "ALLOWED: ", "record=", "<date> ", "meetings ", "meetings=", "check city=", "year <year>",
            "record year ", "record: ", "undo record=", "nothing written")
NOT_RUN = ("export DATABASE_URL=$(railway", "git checkout main && git pull", "scripts/deploy.sh ")
SEEDED = (2023, 2021, 2008)
YEARS = list(range(2023, 2007, -1))


def sections(text: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    title = None
    for line in text.splitlines():
        if line.startswith("## What a session ran"):
            break
        if line.startswith("#"):
            title = line.lstrip("# ").strip()
            continue
        if line.startswith("    ") and line.strip():
            body = line[4:]
            if body.startswith(COMMANDS):
                found.setdefault(title, []).append(body)
            elif not body.startswith(EXPECTED):
                raise SystemExit(f"cannot sort this line of the runbook: {body!r}")
    return found


def main(argv: list[str]) -> int:
    runbook, scratch, work = Path(argv[0]), argv[1], Path(argv[2])
    here = Path(__file__).resolve().parent
    by_section = sections(runbook.read_text())
    work.mkdir(parents=True, exist_ok=True)
    every = [(title, line) for title, lines in by_section.items() for line in lines]
    ran: set[tuple[str, str]] = set()
    out: list[str] = []
    count = iter(range(1, 10**6))

    def put(line: str) -> str:
        path = work / f"line-{next(count):04d}.zsh"
        path.write_text(line + "\n")
        return shlex.quote(str(path))

    def say(text: str) -> None:
        out.append(f"print -r -- {shlex.quote(text)}")

    def run(title: str, line: str, quiet: bool = False, **swap) -> None:
        ran.add((title, line))
        shown = line
        for old, new in swap.items():
            assert old in shown, (old, shown)
            shown = shown.replace(old, new)
        out.append(f"{'quiet' if quiet else 'run'} {put(shown)}")

    def section(title: str, quiet: bool = False, only=None, **swap) -> None:
        for n, line in enumerate(by_section[title]):
            if only is not None and n not in only:
                continue
            if line.startswith(NOT_RUN):
                continue
            more = {}
            if line.startswith("export RUN="):
                more = {line: f"export RUN={scratch}"}
            elif line.startswith("DEPLOYED=$(railway"):
                more = {'railway ssh --service worker "cat /app/COMMIT_SHA"': "git rev-parse HEAD"}
            elif line.startswith("Y=2023") and "year" in swap:
                more = {"Y=2023": f"Y={swap['year']}"}
            elif line.startswith("CLIP=<clip>"):
                more = {"<clip>": swap["clip"]}
            run(title, line, quiet, **more)

    def year_lines(year: int, quiet: bool, steps=("3a", "3b", "3c", "3d", "3e", "3f")) -> None:
        for title in by_section:
            if title[:2] in steps:
                section(title, quiet and not title.startswith("3a"), year=year)

    titles = list(by_section)
    named = {key: next(t for t in titles if t.startswith(key)) for key in
             ("Where every command", "Step 1.", "Step 2.", "3a.", "3d.", "3e.", "4a.", "4b.", "Step 5.", "Step 6.",
              "One meeting", "A whole year")}
    apply_yes = by_section[named["3d."]][2]
    assert apply_yes.endswith('apply-$Y.txt"') and " --yes " in apply_yes

    say("== Where every command is run ==")
    section(named["Where every command"])
    say("== Step 1 ==")
    section(named["Step 1."])
    say("== Step 2 ==")
    section(named["Step 2."])
    for year in YEARS:
        quiet = year not in SEEDED
        say(f"== Step 3, {year}" + (" (a year the seed does not hold: each line's count and last line) ==" if quiet else " =="))
        year_lines(year, quiet)
        if year in (2023, 2011):
            say(f"== Step 4, the pause after {year}: 4a ==")
            section(named["4a."])
            say(f"== Step 4, the pause after {year}: 4b (no worker ran in between) ==")
            section(named["4b."])
        if year in (2020, 2016, 2012, 2008):
            say(f"== Step 5, after {year} ==")
            section(named["Step 5."])
    say("== Step 6 ==")
    section(named["Step 6."])
    say("== Step 2's export line again, after the applies ==")
    section(named["Step 2."], only={3})

    say("== Undo, one meeting: clip 251 of 2008 ==")
    section(named["3a."], year=2008)
    section(named["One meeting"], clip="251")
    say("== After any undo: step 3e's check ==")
    section(named["3e."], only={0})
    say("== Undo, a whole year: 2008 ==")
    section(named["A whole year"])
    say("== After any undo: step 3e's check ==")
    section(named["3e."], only={0})
    say("== The year's undo a second time (the three writing lines) ==")
    section(named["A whole year"], only={1, 2, 3, 4})
    say("== Applied again with step 3d, and the check ==")
    section(named["3d."])
    section(named["3e."], only={0})

    def not_yet_applied() -> None:
        """Set-up, not the runbook's: the year undone and its two files set aside, as a year not yet applied."""
        section(named["A whole year"], quiet=True)
        say("(set-up, not the runbook's: the year's record and applied file are removed, to stand for a year not yet applied)")
        out.append("run " + put('rm -f "$OUT/record-$Y.jsonl" "$OUT/applied-$Y.jsonl"'))

    say("== A mistake: 2023 as not yet applied, then step 3d's apply line run with PGOPTIONS still set ==")
    section(named["3a."], year=2023)
    not_yet_applied()
    section(named["3d."], only={2})
    section(named["3e."], only={0})
    say("== Then step 3d as written, and the check ==")
    section(named["3d."])
    section(named["3e."], only={0})

    for mode, what in (("before-second-meeting", "killed before the second meeting's transaction"),
                       ("after-first-commit", "killed after the first meeting's commit, before the record says so")):
        say(f"== An interruption: 2023 as not yet applied, then step 3d's apply line {what} ==")
        not_yet_applied()
        section(named["3d."], only={0, 1})
        killed = apply_yes.replace("venv/bin/python scripts/match_agenda_text.py",
                                   f"venv/bin/python {here.relative_to(Path.cwd())}/interrupted.py {mode}")
        out.append(f"run {put(killed)}")
        section(named["3d."], only={3})
        say("== Interruptions: first step 3e's check ==")
        section(named["3e."], only={0})
        say("== Then step 3d again, and the check ==")
        section(named["3d."])
        section(named["3e."], only={0})
    say("== The year's undo, dry, on the record of the second interruption ==")
    section(named["A whole year"], only={0})

    say("== Command lines of the runbook this rehearsal did not run ==")
    for title, line in every:
        if (title, line) not in ran:
            say(f"[{title}] {line}")
    say(f"command lines in the runbook={len(every)} run={len(ran)} not run={len(every) - len(ran)}")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
