"""The reading aids tried on a sample built here (plan `birmingham-vote-linking-fixes`, M6).

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m6-scripts/selfcheck.py

It builds, in a temporary directory, a run directory of two made-up meetings (clips 448 and 936,
both of class tuning by the arithmetic of the clip id) and a blind sheet and table of five rows,
runs each aid on them, and prints one `ok` line for each thing an aid must do or refuse. It reads
no file of any run directory and no sample; every word it shows is written in this file.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from common import COLUMNS

from docket.services.pilot_snapshot import meeting_class

HERE = Path(__file__).resolve().parent
MINUTES_448 = ("REGULAR MEETING\nThe following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 2-10\n"
               "BE IT RESOLVED that the Mayor execute a paving agreement with Dunn Construction\nfor Montclair Road "
               "in the amount of $7,250.40.\nAyes: Abbott, Austin\nNays: None\ndeclared the resolution adopted.\n"
               "Councilmember Abbott made a motion to go into recess.\nAyes: Abbott\nNays: Austin\n")
MINUTES_936 = "REGULAR MEETING\nRESOLUTION NO. 5-16\nBE IT RESOLVED that Harriet Quimby be appointed.\nAyes: Abbott\nNays: None\n"
ROWS = [("1", "11", "448", "2010-02-16", "0", ""), ("2", "12", "448", "2010-02-16", "1", ""),
        ("3", "13", "448", "2010-02-16", "0", "7"), ("4", "21", "936", "2016-01-12", "0", ""),
        ("5", "22", "936", "2016-01-12", "0", "")]
SHEET = ("# The sample\n\n" + "".join(
    "## %s. vote %s, %s, clip %s\n\nIts tally is index %s.\n\n    words of row %s\n\n" % (n, v, day, clip, i, n)
    for n, v, clip, day, i, _asks in ROWS)
    + "## Items of clip 448\n\n- 4 (ITEM 4.): A Resolution for a paving agreement with Dunn Construction\n"
      "- 7 (CONSENT ITEM 7.): A Resolution fixing an assessment\n- 9 (): An item the agenda gave\n\n"
      "## Items of clip 936\n\n- 1 (ITEM 1.): A Resolution appointing Harriet Quimby\n")
CHECKS = []


def run(aid, *argv):
    done = subprocess.run([sys.executable, str(HERE / aid), *[str(a) for a in argv]], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


def ok(what, passed):
    CHECKS.append(passed)
    print(("ok: " if passed else "FAILED: ") + what)


def main():
    assert meeting_class("448") == meeting_class("936") == "tuning" and meeting_class("443") == "held_out"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        run_dir = tmp / "run"
        (run_dir / "minutes").mkdir(parents=True)
        (run_dir / "agendas").mkdir()
        (run_dir / "minutes" / "minutes-448.txt").write_text(MINUTES_448, encoding="utf-8")
        (run_dir / "minutes" / "minutes-936.txt").write_text(MINUTES_936, encoding="utf-8")
        (run_dir / "minutes" / "minutes-443.txt").write_text("the minutes of a meeting with no row", encoding="utf-8")
        (run_dir / "agendas" / "448.txt").write_text("ITEM 4. A Resolution for a paving agreement", encoding="utf-8")
        sheet = tmp / "sample-blind.md"
        sheet.write_text(SHEET, encoding="utf-8")
        table = tmp / "sample-blind.tsv"
        table.write_text("".join("\t".join(cells) + "\n" for cells in [COLUMNS, *[(*row, "", "", "") for row in ROWS]]),
                         encoding="utf-8")
        (tmp / "sample.tsv").write_text("the keyed file\n", encoding="utf-8")
        g = ("--run", run_dir, "--sheet", sheet, "--class", "tuning")

        code, out, _ = run("view.py", *g, 2, 5)
        ok("view.py prints the rows asked for and no other", code == 0 and "words of row 2" in out
           and "words of row 5" in out and "words of row 1" not in out and "Items of clip" not in out)
        code, out, _ = run("view.py", *g, "--rows-of", "448")
        ok("view.py --rows-of names the rows of a meeting", code == 0 and out.strip() == "1 2 3")
        code, out, _ = run("items.py", *g, "448")
        ok("items.py lists a meeting's items as the sheet has them", code == 0 and "Items of clip 448: 3" in out and "- 9 ()" in out)
        code, out, _ = run("items.py", *g, "448", "paving", "dunn")
        ok("items.py gives the items that hold every word given", code == 0 and out.count("\n- ") == 1 and "- 4 (ITEM 4.)" in out)
        code, out, _ = run("mins.py", *g, "448", "Montclair")
        ok("mins.py shows where a pattern stands and between which tallies", code == 0 and "1 places" in out and "before tally 0" in out)
        code, out, _ = run("mins.py", *g, "448", "--tallies")
        ok("mins.py --tallies gives each tally", code == 0 and "--- tally 0 at" in out and "--- tally 1 at" in out)
        code, out, _ = run("mins.py", *g, "448", "--at", "16", "40")
        ok("mins.py --at gives the minutes from an offset", code == 0 and MINUTES_448[16:56] in out)
        code, out, _ = run("mins.py", *g, "448", "--key-lines", "0", len(MINUTES_448))
        ok("mins.py --key-lines gives the lines with a heading, a motion, a tally or an amount, each with its offset",
           code == 0 and "RESOLUTION NO. 2-10" in out and "$7,250.40" in out and "REGULAR MEETING" not in out
           and "%7d  RESOLUTION NO. 2-10" % MINUTES_448.index("RESOLUTION NO. 2-10") in out)
        code, out, _ = run("mins.py", *g, "448", "--agenda", "paving")
        ok("mins.py --agenda searches the agenda's text", code == 0 and "1 places" in out)
        code, out, err = run("mins.py", *g, "443", "meeting")
        ok("mins.py refuses a meeting that has no row in the sample", code == 2 and "no row in the sample" in err and "with no row" not in out)
        code, out, err = run("mins.py", "--run", run_dir, "--sheet", sheet, "--class", "held_out", "448", "Montclair")
        ok("an aid refuses a sample that holds a meeting of a class not given", code == 2 and "not of the classes given" in err and not out)
        code, _, err = run("mins.py", "--run", run_dir, "--sheet", sheet, "--class", "tuning", "--class", "reserve", "448", "x")
        ok("an aid refuses tuning beside a held class", code == 2 and "tuning with a held class" in err)
        code, _, err = run("view.py", "--run", run_dir, "--sheet", tmp / "sample.tsv", "--class", "tuning", 1)
        ok("an aid refuses a sheet that is not a blind sheet (the keyed file)", code == 2 and "<prefix>-blind.md" in err)

        mine, other = tmp / "reader-a1" / "readings.tsv", tmp / "reader-a2" / "readings.tsv"
        put = (*g, "--rows", "1-3", "--out", mine)
        code, out, _ = run("put.py", *put, 1, "4", "paving agreement with Dunn Construction for Montclair Road", "the agenda was read")
        ok("put.py writes a reading whose quotation stands in the minutes, a line end read as a space",
           code == 0 and "written: row 1 (1 of 3 read)" in out)
        code, _, err = run("put.py", *put, 4, "1", "Harriet Quimby be appointed")
        ok("put.py refuses a row outside the reader's batch", code == 2 and "row 4 is not of this batch" in err)
        code, _, err = run("put.py", *put, 2, "none", "a motion to adjourn the meeting")
        ok("put.py refuses a quotation that does not stand in the minutes of the row's meeting", code == 2 and "does not stand in minutes-448.txt" in err)
        code, _, err = run("put.py", *put, 2, "none", "Harriet Quimby be appointed")
        ok("put.py refuses a quotation of another meeting's minutes", code == 2 and "does not stand in minutes-448.txt" in err)
        code, _, err = run("put.py", *put, 2, "none", "")
        ok("put.py refuses an empty quotation", code == 2 and "empty or over 200" in err)
        code, _, err = run("put.py", *put, 2, "none", "Ayes: Abbott " * 20)
        ok("put.py refuses a quotation over 200 characters", code == 2 and "empty or over 200" in err)
        code, _, err = run("put.py", *put, 3, "7", "Ayes: Abbott, Austin")
        ok("put.py takes yes or no on a row that asks about one item", code == 2 and "yes or no" in err)
        code, _, err = run("put.py", *put, 2, "yes", "Ayes: Abbott")
        ok("put.py takes a printed number or none on a row that asks which item", code == 2 and "a printed number or none" in err)
        code, _, err = run("put.py", *put, 2, "item four", "Ayes: Abbott")
        ok("put.py refuses an answer that is no printed number", code == 2 and "a printed number or none" in err)
        code, out, _ = run("put.py", *put, 3, "yes", "Ayes: Abbott, Austin")
        ok("put.py writes a second row into the same file", code == 0 and "(2 of 3 read)" in out)
        code, out, _ = run("put.py", *put, 1, "none", "Councilmember Abbott made a motion to go into recess.")
        ok("put.py writes a row again in place of its first reading", code == 0 and "(2 of 3 read)" in out)
        written = [line.split("\t") for line in mine.read_text(encoding="utf-8").split("\n") if line]
        ok("the reader's file holds the nine columns of the blind table and its rows alone",
           tuple(written[0]) == COLUMNS and [cells[0] for cells in written[1:]] == ["1", "3"]
           and written[1][6:] == ["none", "Councilmember Abbott made a motion to go into recess.", ""]
           and written[2][:6] == ["3", "13", "448", "2010-02-16", "0", "7"] and written[2][6] == "yes")
        code, out, _ = run("put.py", *put, "--list")
        ok("put.py --list says which rows of the batch are read", code == 0 and "rows=3 read=2" in out and out.count("NOT READ") == 1)
        code, _, err = run("put.py", *g, "--rows", "4,5", "--out", mine, 4, "1", "Harriet Quimby be appointed")
        ok("put.py refuses to write into a file that holds another batch's rows", code == 2 and "not of this batch" in err)
        code, _, err = run("put.py", *g, "--rows", "4-6", "--out", other, 4, "1", "Harriet Quimby be appointed")
        ok("put.py refuses a batch that names a row the sample does not hold", code == 2 and "row 6 of --rows is not in the sample" in err)
        for name in ("sample-blind.tsv", "sample-blind.md", "sample.tsv"):
            code, _, err = run("put.py", *g, "--rows", "4,5", "--out", tmp / name, 4, "1", "Harriet Quimby be appointed")
            ok("put.py refuses to write over %s" % name, code == 2 and "a file of the sample" in err)
        ok("nothing was written to another reader's file or to the sample", not other.exists()
           and (tmp / "sample.tsv").read_text() == "the keyed file\n" and sheet.read_text(encoding="utf-8") == SHEET)

        code, out, _ = run("batches.py", *g, "--size", "3")
        lines = out.strip().split("\n")
        # Set A takes clip 448 (three rows) and then 936; set B takes 936 first (two rows, under the size) and adds 448.
        ok("batches.py puts every row in one batch of each set, splits no meeting, and orders the two sets differently",
           code == 0 and lines == ["rows=5 meetings=2 size=3", "A-1 rows=3 meetings=1 --rows 1,2,3",
                                   "A-2 rows=2 meetings=1 --rows 4,5", "B-1 rows=5 meetings=2 --rows 1,2,3,4,5"])
        code, out, _ = run("batches.py", *g, "--size", "35")
        ok("batches.py fills a batch up to its size", code == 0 and "A-1 rows=5 meetings=2 --rows 1,2,3,4,5" in out and "A-2" not in out)
        ok("batches.py names no clip", "448" not in out and "936" not in out)

        # The reader's file is one merge-readings takes.
        script = HERE.parents[3] / "scripts" / "vote_pilot.py"
        run("put.py", *put, 2, "none", "Councilmember Abbott made a motion to go into recess.")
        b = tmp / "reader-b1" / "readings.tsv"
        for n, item, quote in ((1, "none", "made a motion to go into recess"), (2, "none", "made a motion to go into recess"),
                               (3, "yes", "Nays: None")):
            run("put.py", *g, "--rows", "1-3", "--out", b, n, item, quote)
        done = subprocess.run([sys.executable, str(script), "merge-readings", "--a", str(mine), "--b", str(b), "--cache",
                               str(run_dir / "minutes"), "--out", str(tmp / "merged.tsv")], capture_output=True, text=True)
        ok("merge-readings takes two readers' files as put.py wrote them", done.returncode == 0
           and "rows=3 the same=3 differed=0" in done.stdout)
    print("%d checks, %d ok" % (len(CHECKS), sum(CHECKS)))
    return 0 if all(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
