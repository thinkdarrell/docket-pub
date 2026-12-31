"""Plan `birmingham-item-text-2008-2023`, M6: run the command's `apply` and kill it at one moment.

    interrupted.py before-second-meeting <the arguments of scripts/match_agenda_text.py>
    interrupted.py after-first-commit    <the same>

Stands for a killed terminal in the runbook's rehearsal, the way the tests of M4 do it: an
exception nothing in the service catches is raised at one point of `apply_window`.
`before-second-meeting` raises it when the second meeting's transaction is about to begin (its
`pending` line is on disk, its rows untouched). `after-first-commit` raises it when the first
meeting's `committed` line is about to be written (its rows are written, the record does not say
so). Refuses any database not named docket_test_*.
"""
import importlib.util
import sys

sys.path.insert(0, ".")

from docket.db import db_cursor  # noqa: E402
from docket.services import agenda_text  # noqa: E402


class Killed(BaseException):
    pass


def main(argv: list[str]) -> int:
    with db_cursor() as cur:
        cur.execute("SELECT current_database() AS name")
        name = cur.fetchone()["name"]
    if not name.startswith("docket_test_"):
        print(f"refused: {name} is not a docket_test_* database", file=sys.stderr)
        return 2
    mode, args = argv[0], argv[1:]
    if mode == "before-second-meeting":
        real, seen = agenda_text._apply_meeting, []

        def dying(meeting, *more, **named):
            seen.append(meeting["clip"])
            if len(seen) == 2:
                raise Killed(f"before the transaction of clip {meeting['clip']}")
            return real(meeting, *more, **named)

        agenda_text._apply_meeting = dying
    elif mode == "after-first-commit":
        real_line = agenda_text._record_line

        def dying_line(path, line):
            if line["kind"] == "committed":
                raise Killed(f"after the commit of clip {line['clip']}, before its committed line")
            return real_line(path, line)

        agenda_text._record_line = dying_line
    else:
        print(__doc__, file=sys.stderr)
        return 2
    spec = importlib.util.spec_from_file_location("match_agenda_text", "scripts/match_agenda_text.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    try:
        return script.main(args)
    except Killed as killed:
        sys.stdout.flush()
        print(f"(the process is killed here: {killed})")
        return 137


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
