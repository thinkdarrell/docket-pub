"""tools/removal_check.py: the removal check (run it as tools/removal-check).

Takes one removals file. Applies each removal in it alone to a temporary copy
of the tree, runs the named pytest tests in a fresh Python process for each,
and prints one line per removal: `failed` (a test failed, so the rule is
pinned), `survived` (every test passed, so nothing pins it), `timed-out` (the
tests were stopped at the file's time limit), or a refusal with its kind. A
probe in every Python process of a test run records each open of the altered
file, and a run in which no process opened it is a refusal, never a verdict.
When the copy holds an executable tools/test-db, each test run is on a
database of its own, built by the copy's script before the run and dropped
after it. The working tree is never written, and a run stopped by SIGINT or
SIGTERM leaves no process or temporary file, and no database unless the drop
fails, which its last line then says. Standard output holds
no duration and no temporary path. The contract is
docs/capabilities/removal-check.md; the file format and the lines the card
does not give are in docs/specs/operations.md, Tests.

Exit status: 0 every verdict is the one the file expects; 1 at least one is
not; 2 refused; 70 an error of this program's own; 130 interrupted.

Standard library only.
"""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ElementTree

PREFIX = "removal-check: "
USAGE = "usage: tools/removal-check <removals-file>"
TOP_KEYS = ("tests", "removals", "timeout_seconds")
REMOVAL_KEYS = ("label", "file", "find", "replace", "tests", "survives")
DEFAULT_TIMEOUT = 300
# Taken out of every child's environment. The first is this tool's own
# family; a test run under tests/ reads the other two to decide whether it is
# a pytest-xdist worker and which database is its own.
DROPPED_PREFIXES = ("REMOVAL_CHECK_", "PYTEST_XDIST_", "DOCKET_TEST_WORKER_URL_")
# The limit, in seconds, for one run of tools/test-db and for asking the
# checkout which server it builds on.
DATABASE_LIMIT = 120
# What tools/test-db itself asks when DATABASE_URL is not set.
RESOLVE = "from docket.config import DATABASE_URL; print(DATABASE_URL)"
# "stop" is the signal that asked the run to stop; "done" and "total" are the
# removals judged so far and in all, for the line an interrupted run prints.
RUN = {"stop": None, "done": 0, "total": 0, "left": None}

# The probe: the sitecustomize module of every Python process of a test run,
# found through the first entry of PYTHONPATH. It appends the real path of
# each watched file a process opens to a log, through a descriptor of its own
# and never through a stream, which the tests may have captured or closed.
PROBE = '''\
"""The removal check's probe (tools/removal_check.py writes this file)."""
import os
import sys


def _install():
    log = os.environ.get("REMOVAL_CHECK_PROBE_LOG")
    listing = os.environ.get("REMOVAL_CHECK_PROBE_TARGETS")
    if not log or not listing:
        return
    with open(listing, "rb") as handle:
        targets = frozenset(handle.read().split(b"\\n"))
    realpath, fsencode = os.path.realpath, os.fsencode
    os_open, os_write, os_close = os.open, os.write, os.close
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT

    def hook(event, args):
        if event != "open" and event != "cpython.run_file":
            return
        try:
            path = fsencode(realpath(args[0]))
            if path in targets:
                descriptor = os_open(log, flags, 0o600)
                try:
                    os_write(descriptor, path + b"\\n")
                finally:
                    os_close(descriptor)
        except Exception:
            pass

    sys.addaudithook(hook)


_install()
'''


class Refusal(Exception):
    """A defect of the removals file's shape."""


class DatabaseRefusal(Exception):
    """No database could be built for a test run, or one could not be dropped."""


class Interrupted(Exception):
    """SIGINT or SIGTERM arrived; raised once the child that was running is gone."""


def stop(number, frame):
    """The handler of SIGINT and SIGTERM. It raises nothing: `bounded` looks."""
    RUN["stop"] = number


def say(text):
    print(PREFIX + text, flush=True)


def note(text):
    print(PREFIX + text, file=sys.stderr, flush=True)


def git(args, cwd=None):
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return done.returncode, done.stdout


# The file's shape.


def text_of(obj, key, where, required=True, empty=False, one_line=False):
    """The string at obj[key], or None when an optional key is absent."""
    if key not in obj:
        if required:
            raise Refusal(f'{where} has no "{key}" key.')
        return None
    value = obj[key]
    if not isinstance(value, str):
        raise Refusal(f'{where}: "{key}" must be a {"" if empty else "non-empty "}string.')
    if not value and not empty:
        raise Refusal(f'{where}: "{key}" must be a non-empty string.')
    if one_line and ("\n" in value or "\r" in value):
        raise Refusal(f'{where}: "{key}" must be on one line.')
    return value


def tests_of(obj, where):
    if "tests" not in obj:
        raise Refusal(f'{where} has no "tests" key.')
    value = obj["tests"]
    if not isinstance(value, list) or not value:
        raise Refusal(f'{where}: "tests" must be a non-empty list.')
    for entry in value:
        if not isinstance(entry, str) or not entry:
            raise Refusal(f'{where}: "tests" holds an entry that is not a non-empty string.')
        if entry.startswith("-"):
            raise Refusal(
                f'{where}: "tests" entry {entry!r} begins with "-"; name paths or test ids only.'
            )
    return tuple(value)


def read_shape(raw):
    """(removals, timeout) from the file's text, or Refusal."""
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise Refusal(f"is not JSON ({exc}).")
    if not isinstance(data, dict):
        raise Refusal("must hold one JSON object.")
    for key in data:
        if key not in TOP_KEYS:
            raise Refusal(f'unknown key "{key}".')
    tests = tests_of(data, "the file")
    if "removals" not in data:
        raise Refusal('the file has no "removals" key.')
    if not isinstance(data["removals"], list) or not data["removals"]:
        raise Refusal('"removals" must be a non-empty list.')
    timeout = data.get("timeout_seconds", DEFAULT_TIMEOUT)
    if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
        raise Refusal('"timeout_seconds" must be a positive whole number.')
    removals, labels = [], set()
    for position, item in enumerate(data["removals"], 1):
        where = f"removal {position}"
        if not isinstance(item, dict):
            raise Refusal(f"{where} must be a JSON object.")
        for key in item:
            if key not in REMOVAL_KEYS:
                raise Refusal(f'{where} has an unknown key "{key}".')
        label = text_of(item, "label", where, one_line=True)
        if label in labels:
            raise Refusal(f'{where} repeats the label "{label}".')
        labels.add(label)
        name = text_of(item, "file", where)
        if name.startswith("/"):
            raise Refusal(f'{where}: "file" must be relative to the repository root.')
        if "\\" in name:
            raise Refusal(f'{where}: "file" must use "/" separators.')
        if ".." in name.split("/"):
            raise Refusal(f'{where}: "file" must have no ".." part.')
        removals.append({
            "number": f"{position:03d}",
            "label": label,
            "file": name,
            "find": text_of(item, "find", where),
            "replace": text_of(item, "replace", where, required=False, empty=True) or "",
            "tests": tests_of(item, where) if "tests" in item else tests,
            "survives": text_of(item, "survives", where, required=False, one_line=True),
        })
    return removals, timeout


# Each removal against the working tree's file, before anything runs.


def is_python(name, text):
    first = text.split("\n", 1)[0]
    return name.endswith(".py") or (first.startswith("#!") and "python" in first)


def defect(root, listed, removal):
    """None when the removal can be applied, else (kind, what to do).

    On success the removal gains "original" and "altered", the file's text
    before and after.
    """
    path = os.path.join(root, removal["file"])
    if removal["file"] not in listed or os.path.islink(path) or not os.path.isfile(path):
        return "no-such-file", "the file is not in the tree; give its path from the repository root."
    with open(path, encoding="utf-8", newline="") as handle:
        original = handle.read()
    count = original.count(removal["find"])
    if count == 0:
        return "text-not-found", (
            "the text to find occurs 0 times; copy it from the file exactly, whitespace included."
        )
    if count > 1:
        return "text-not-unique", (
            f"the text to find occurs {count} times; lengthen it until it occurs once."
        )
    altered = original.replace(removal["find"], removal["replace"])
    if altered == original:
        return "no-change", "the replacement leaves the file as it is; change the replacement."
    if is_python(removal["file"], altered):
        try:
            compile(altered, removal["file"], "exec", dont_inherit=True)
        except SyntaxError as exc:
            return "does-not-compile", (
                f"line {exc.lineno}: {exc.msg}; write the replacement so the file still compiles."
            )
    removal["original"], removal["altered"] = original, altered
    return None


# The copy.


def make_copy(root, listed, copy):
    """Every listed path, a link as a link, and a link to the root's venv."""
    for name in sorted(listed):
        source, target = os.path.join(root, name), os.path.join(copy, name)
        if os.path.islink(source):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.symlink(os.readlink(source), target)
        elif os.path.isfile(source):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(source, target)
    if os.path.isdir(os.path.join(root, "venv")):
        os.symlink(os.path.join(root, "venv"), os.path.join(copy, "venv"))


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def holds(path, text):
    """Whether the file is there and holds exactly this text."""
    try:
        with open(path, "rb") as handle:
            return handle.read() == text.encode("utf-8")
    except OSError:
        return False


# A child of the tool's.


def ended(child, timeout):
    """Whether the child ends within `timeout` seconds. It is not waited for,
    so its process id still names its process group and nothing else."""
    deadline = time.monotonic() + timeout
    while True:
        if os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None:
            return True
        left = deadline - time.monotonic()
        if left <= 0:
            return False
        time.sleep(min(left, 0.01))


def end_group(group):
    """Kill what a child that ended by itself left running in its process
    group. The child has not been waited for, so the group is still there."""
    os.killpg(group, signal.SIGKILL)


def bounded(command, limit, interruptible=True, **how):
    """Run a command in a process group of its own, for at most `limit` seconds.

    Returns its exit status, or None when it was killed, with its whole
    group, at the limit. When the run has been asked to stop and the command
    is `interruptible`, the group is killed and Interrupted is raised. When
    the command ends by itself, whatever it left in its group is killed.
    """
    child = subprocess.Popen(command, start_new_session=True, **how)
    deadline = time.monotonic() + limit
    while True:
        left = deadline - time.monotonic()
        stopping = interruptible and RUN["stop"] is not None
        if stopping or left <= 0:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
            if stopping:
                raise Interrupted()
            return None
        if ended(child, timeout=min(left, 0.1)):
            end_group(child.pid)
            return child.wait()


# The database.


def database_server(area, root, copy):
    """The server a run's database is built on, or None when the copy has no
    tools/test-db it can run and so nothing is built.

    DATABASE_URL when it is set, else what the checkout's own interpreter
    says docket.config resolves, asked in the checkout: a copy under the
    temporary directory has no .env above it. tools/test-db is never left to
    fall back to a server of its own choosing.
    """
    script = os.path.join(copy, "tools", "test-db")
    if not os.path.isfile(script) or not os.access(script, os.X_OK):
        return None
    server = os.environ.get("DATABASE_URL", "")
    if not server:
        answer = os.path.join(area, "server")
        try:
            with open(answer, "wb") as out:
                status = bounded(
                    [os.path.join(root, "venv", "bin", "python"), "-c", RESOLVE], DATABASE_LIMIT,
                    cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                )
        except OSError:  # the checkout has no interpreter to ask
            status = None
        if status == 0:
            with open(answer, encoding="utf-8", errors="replace") as handle:
                server = handle.read().strip()
    if not server:
        raise DatabaseRefusal(
            "DATABASE_URL is not set and the checkout's docket.config gave no server; set"
            " DATABASE_URL to the server tools/test-db is to build on."
        )
    return server


def test_db(run, copy, env, server, *args, interruptible=True):
    """The copy's own tools/test-db, on the server. Returns what it printed."""
    shown = " ".join(["tools/test-db", *args])
    printed = os.path.join(run, "test-db")
    with open(printed, "wb") as out:
        status = bounded(
            [os.path.join(copy, "tools", "test-db"), *args], DATABASE_LIMIT, interruptible,
            env=dict(env, DATABASE_URL=server),
            stdout=out, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
        )
    if status is None:
        raise DatabaseRefusal(f"{shown} did not end within {DATABASE_LIMIT} s; run it by hand to see why.")
    if status != 0:
        raise DatabaseRefusal(f"{shown} exited {status}; run it by hand to see why.")
    with open(printed, encoding="utf-8", errors="replace") as handle:
        return handle.read().strip()


# A test run.


def child_environment(copy, cache, probe, log, listing):
    """The tool's own environment with what would mislead a child taken out.

    Holds however the tool was started, so a tool run inside a tool run
    inherits none of the outer run's settings.
    """
    env = {
        name: value for name, value in os.environ.items()
        if not name.startswith(DROPPED_PREFIXES)
    }
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env.pop("PYTHONPATH", None)
    if os.path.isdir(os.path.join(copy, "src")):
        env["PYTHONPATH"] = os.path.join(copy, "src")
    # The probe's directory first, so that its sitecustomize is the one every
    # Python process of the run imports.
    env["PYTHONPATH"] = os.pathsep.join([probe, env["PYTHONPATH"]]) if "PYTHONPATH" in env else probe
    env["PYTHONPYCACHEPREFIX"] = cache
    env["REMOVAL_CHECK_PROBE_LOG"] = log
    env["REMOVAL_CHECK_PROBE_TARGETS"] = listing
    return env


def first_failing(output):
    """The id on the first FAILED or ERROR line of pytest's short summary."""
    in_summary = False
    for line in output.splitlines():
        if "short test summary info" in line:
            in_summary = True
        elif in_summary and line.startswith(("FAILED ", "ERROR ")):
            return line.split(" ", 1)[1].split(" - ", 1)[0]
    return "?"


def run_tests(limit, server, area, copy, tests, name, watched):
    """One fresh pytest process in the copy, for at most `limit` seconds, on a
    database of its own when `server` names where to build one.

    `watched` names the files of the copy the probe watches. Returns a dict:
    "kind" is "pass", "fail", "error" or "timeout"; "status" is pytest's exit
    status; "ran" the tests less the skipped; "bad" the failures plus the
    errors; "first" the first failing test's id; "unread" the watched files
    that no process of the run opened; "limit" the limit it was given.
    """
    run = os.path.join(area, "runs", name)
    os.makedirs(run)
    # A bytecode cache of this run's own, empty at its start: one shared by
    # two runs can hand the second the first one's compiled code.
    cache = os.path.join(run, "pycache")
    os.mkdir(cache)
    junit = os.path.join(run, "junit.xml")
    # What the probe watches, by real path: a process may reach the copy
    # through a link, and the probe resolves what it is given.
    targets = {os.fsencode(os.path.realpath(os.path.join(copy, name))): name for name in watched}
    log, listing = os.path.join(run, "opened"), os.path.join(run, "targets")
    with open(listing, "wb") as handle:
        handle.write(b"\n".join(targets))
    command = [
        sys.executable, "-m", "pytest", *tests,
        "-q", "-rfE", "-p", "no:cacheprovider", "--junitxml", junit,
    ]
    env = child_environment(copy, cache, os.path.join(area, "probe"), log, listing)
    note(f"running {name}")
    started = time.monotonic()
    ended = False
    try:
        if server:
            # The build is a process of the run: it has the run's path and its
            # probe, so what it reads of the copy is the copy's, and is seen.
            env["DATABASE_URL"] = test_db(run, copy, env, server)
            if not env["DATABASE_URL"]:
                raise DatabaseRefusal("tools/test-db printed no URL; run it by hand to see why.")
        with open(os.path.join(run, "stdout"), "wb") as out, \
                open(os.path.join(run, "stderr"), "wb") as err:
            status = bounded(
                command, cwd=copy, env=env, limit=limit,
                stdin=subprocess.DEVNULL, stdout=out, stderr=err,
            )
        ended = True
    finally:
        if server:
            # Dropped however the run ended, a build that failed or was
            # stopped half way included; a drop is not cut short by a signal.
            try:
                test_db(run, copy, env, server, "--drop", interruptible=False)
            except DatabaseRefusal as exc:
                if ended:
                    raise
                # What stopped the run is still what is reported; a run
                # stopped by a signal says this beside it.
                RUN["left"] = str(exc)
    note(f"{name} took {time.monotonic() - started:.1f}s")
    try:
        with open(log, "rb") as handle:
            opened = set(handle.read().split(b"\n"))
    except OSError:  # no watched file was opened, so the probe made no log
        opened = set()
    unread = [name for path, name in targets.items() if path not in opened]
    result = {
        "kind": "error", "status": status, "ran": 0, "bad": 0, "first": "?", "unread": unread,
        "limit": limit,
    }
    if status is None:
        result["kind"] = "timeout"
        return result
    try:
        suites = list(ElementTree.parse(junit).getroot().iter("testsuite"))
    except (OSError, ElementTree.ParseError):
        return result

    def total(attribute):
        return sum(int(suite.get(attribute, 0)) for suite in suites)

    result["ran"] = total("tests") - total("skipped")
    result["bad"] = total("failures") + total("errors")
    if status == 0 and result["ran"] > 0:
        result["kind"] = "pass"
    elif status == 1 and result["bad"] > 0:
        result["kind"] = "fail"
        with open(os.path.join(run, "stdout"), encoding="utf-8", errors="replace") as handle:
            result["first"] = first_failing(handle.read())
    return result


def baseline_refusal(result):
    if result["kind"] == "timeout":
        return (
            f"the tests did not end within {result['limit']} s with nothing removed; name tests"
            ' that end, or raise "timeout_seconds".'
        )
    if result["kind"] == "fail":
        return (
            f"pytest exited 1 with nothing removed ({result['bad']} of {result['ran']} tests"
            f" failed, first {result['first']}); make the tests pass before removing anything."
        )
    return (
        f"pytest exited {result['status']} with nothing removed (not a pass and not a failing"
        " test: an error collecting or running the tests, or no test that ran); name tests"
        " that run and pass."
    )


# The run.


def judge(area, root, listed, removals, sets, fault, limit):
    copy = os.path.join(area, "root")
    make_copy(root, listed, copy)
    os.mkdir(os.path.join(area, "probe"))
    write_text(os.path.join(area, "probe", "sitecustomize.py"), PROBE)
    server = database_server(area, root, copy)
    for number, tests in enumerate(sets, 1):
        # The baseline is asked about every file a removal of this set alters.
        watched = [removal["file"] for removal in removals if removal["tests"] == tests]
        result = run_tests(limit, server, area, copy, tests, f"baseline {number}", watched)
        if result["kind"] != "pass":
            say(f"refused baseline {number}: {baseline_refusal(result)}")
            return 2
        for name in result["unread"]:
            say(
                f"refused baseline {number} not-read: [{name}] is opened by no test of"
                f" {' '.join(tests)}; name tests that exercise it."
            )
        if result["unread"]:
            return 2
        say(f"baseline {number} ok: {result['ran']} passed ({' '.join(tests)})")
    failed = survived = accepted = timed_out = 0
    refused, unexpected = [], []
    for position, removal in enumerate(removals, 1):
        RUN["done"] = position - 1
        number = removal["number"]
        path = os.path.join(copy, removal["file"])
        write_text(path, removal["altered"])
        try:
            result = run_tests(limit, server, area, copy, removal["tests"], number, [removal["file"]])
            # Before the copy is put back: does it still hold what was written?
            kept = holds(path, removal["altered"])
        finally:
            write_text(path, removal["original"])
        if not holds(path, removal["original"]):
            raise RuntimeError(f"the copy's {removal['file']} was not put back after removal {number}")
        if fault == position:
            raise RuntimeError(f"REMOVAL_CHECK_SELFTEST_FAULT asked for a fault at removal {number}")
        what = f"{removal['label']} [{removal['file']}]"
        if result["kind"] == "error":
            refusal = (
                f"test-run-error: {what} pytest exited {result['status']}"
                " (an error collecting or running the tests, not a failing test); write the"
                " removal so the code still imports."
            )
        elif not kept:
            refusal = (
                f"altered-file-changed: {what} a test rewrote the altered file; run tests that"
                " do not write it."
            )
        elif result["unread"]:
            refusal = (
                f"not-read: {what} no test process opened the altered file; name tests that"
                " exercise it."
            )
        else:
            refusal = None
        if refusal:
            refused.append(number)
            say(f"{number} refused {refusal}")
        elif result["kind"] == "fail":
            failed += 1
            line = (
                f"{number} failed: {what} {result['bad']} of {result['ran']} tests,"
                f" first {result['first']}"
            )
            if removal["survives"]:
                unexpected.append(number)
                line += (
                    '; UNEXPECTED: the file says this removal survives; take the "survives"'
                    " key out."
                )
            say(line)
        elif result["kind"] == "timeout":
            # Never the verdict a file expects, whatever it says of the removal.
            timed_out += 1
            unexpected.append(number)
            say(
                f"{number} timed-out: {what} the tests did not end within {result['limit']} s;"
                ' write the removal so a test fails instead of waiting, or raise "timeout_seconds".'
            )
        else:
            survived += 1
            line = f"{number} survived: {what} {result['ran']} tests passed"
            if removal["survives"]:
                accepted += 1
                line += f"; accepted: {removal['survives']}"
            else:
                unexpected.append(number)
                line += (
                    "; UNPINNED: add an assertion that fails without this rule, or give the"
                    ' removal a "survives" reason.'
                )
            say(line)
    if refused:
        code = 2
        tail = f"REFUSED: {', '.join(refused)} gave no verdict; the figures above are not a result."
    elif unexpected:
        code = 1
        tail = f"NOT as the file expects: {', '.join(unexpected)}."
    else:
        code = 0
        tail = "As the file expects."
    say(
        f"{len(removals)} tried: {failed} failed a test, {survived} survived ({accepted} accepted),"
        f" {timed_out} timed out, {len(refused)} refused. {tail}"
    )
    return code


def main(argv):
    if argv in (["-h"], ["--help"]):
        print(USAGE)
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        print(USAGE, file=sys.stderr)
        return 2
    fault = os.environ.get("REMOVAL_CHECK_SELFTEST_FAULT", "")
    fault = int(fault) if fault.isdigit() else None

    status, root = git(["rev-parse", "--show-toplevel"])
    if status != 0:
        say("refused: not inside a git repository; run it from the checkout the removals file is for.")
        return 2
    root = root.rstrip("\n")
    shown = os.path.relpath(os.path.realpath(argv[0]), os.path.realpath(root)).replace(os.sep, "/")
    try:
        with open(argv[0], "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        say(f"refused file: {shown}: cannot be read ({exc.strerror}).")
        return 2
    try:
        removals, timeout = read_shape(raw)
    except Refusal as exc:
        say(f"refused file: {shown}: {exc}")
        return 2

    listed = set(git(["ls-files", "-co", "--exclude-standard", "-z"], cwd=root)[1].split("\0"))
    listed.discard("")
    defective = []
    for removal in removals:
        found = defect(root, listed, removal)
        if found:
            defective.append(removal["number"])
            say(f"{removal['number']} refused {found[0]}: {removal['label']} [{removal['file']}] {found[1]}")
    if defective:
        say(
            f"refused: {len(defective)} of {len(removals)} removals are defective"
            f" ({', '.join(defective)}); no test was run."
        )
        return 2

    sets = []
    for removal in removals:
        if removal["tests"] not in sets:
            sets.append(removal["tests"])
    commit = git(["rev-parse", "--verify", "-q", "HEAD"], cwd=root)[1].strip()[:12] or "none"
    dirty = git(["status", "--porcelain"], cwd=root)[1].splitlines()
    tree = f"tree dirty ({len(dirty)} paths)" if dirty else "tree clean"
    say(
        f"commit {commit} {tree} | removals {shown} sha256 {hashlib.sha256(raw).hexdigest()[:12]}"
        f" | {len(removals)} removals | {len(sets)} test sets | timeout {timeout}s"
    )

    RUN["total"] = len(removals)
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    area = tempfile.mkdtemp(prefix="removal-check-")
    try:
        return judge(area, root, listed, removals, sets, fault, timeout)
    except DatabaseRefusal as exc:
        say(f"refused database: {exc}")
        return 2
    finally:
        shutil.rmtree(area, ignore_errors=True)


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except Interrupted:  # the temporary area is gone by now
        say(f"interrupted after {RUN['done']} of {RUN['total']} removals; no summary.")
        code = 130
        if RUN["left"]:
            say(
                f"database not dropped: {RUN['left']}"
                " A docket_test_ database of this run may be left on the server."
            )
    except Exception as exc:  # an error of the tool's own is never a verdict
        say(f"internal error: {type(exc).__name__}: {exc}; no verdict was reached.")
        code = 70
    sys.exit(code)
