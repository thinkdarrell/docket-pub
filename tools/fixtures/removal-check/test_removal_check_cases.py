"""The removal check's self-test (plan `removal-check-is-a-committed-tool`).

Each case builds a small git repository under pytest's tmp_path, writes a
removals file into it, runs `tools/removal-check` there, and asserts the exit
status and the lines printed. The contract is
`docs/capabilities/removal-check.md`. The tool is the one in the checkout
that holds this file, so that when the tool checks its own source the altered
copy's tool is the one these cases run.

The fixture repositories ignore the machine's git configuration, as
`tools/fixtures/judge/run` does. Run through `tools/fixtures/removal-check/run`.
"""
import copy
import hashlib
import json
import os
import py_compile
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "removal-check"

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    # No maintenance in the background after a commit: a case that copies a
    # fixture repository must not meet a lock file that is there and then gone.
    "GIT_CONFIG_COUNT": "2",
    "GIT_CONFIG_KEY_0": "gc.auto",
    "GIT_CONFIG_VALUE_0": "0",
    "GIT_CONFIG_KEY_1": "maintenance.auto",
    "GIT_CONFIG_VALUE_1": "false",
}

RULES = '''\
import os

LIMIT = 1000
THRESHOLD = LIMIT

with open(os.path.join(os.path.dirname(__file__), "greeting.txt")) as handle:
    GREETING = handle.read()


def price(amount, member):
    total = amount
    if member:
        total = total - 10
    if amount > THRESHOLD:
        total = total - 50
    return total


def label(name):
    name = name.strip()
    return name.upper()


def greeting(name):
    return GREETING.format(name=name)
'''

# The first test module pytest collects: it looks at the bytecode cache before
# this process has imported the package, so a cache left by an earlier run of
# the tool (one prefix shared by two runs) is seen.
TEST_CACHE = '''\
import os
import sys

assert "pkg.rules" not in sys.modules
PREFIX = sys.pycache_prefix
STALE = sorted(
    name
    for _, _, names in os.walk(PREFIX or os.devnull)
    for name in names
    if name.startswith("rules.")
)


def test_bytecode_cache_starts_empty():
    assert PREFIX
    assert STALE == []
'''

# test_member_discount prints a line shaped like pytest's own summary before
# it asserts; pytest shows it in the failure report, above the real summary.
TEST_RULES = '''\
import pytest

from pkg.rules import greeting, label, price


def test_member_discount():
    print("FAILED tests/decoy.py::test_decoy - printed by the test")
    assert price(100, True) == 90


def test_plain_price():
    assert price(100, False) == 100


def test_label_is_upper():
    assert label("a") == "A"


def test_greeting():
    assert greeting("a") == "Hello, a!\\n"


@pytest.mark.skip(reason="a skipped test is neither passed nor failed")
def test_skipped():
    assert False
'''

TEST_SETUP = '''\
import pytest

from pkg.rules import label


@pytest.fixture
def stripped():
    assert label(" a ").lower() == "a"


def test_uses_stripped(stripped):
    pass
'''

# Run with the copy's root as the current directory: the copy holds what git
# lists (a link as a link, no ignored file) and a link to the root's venv, and
# no earlier run has left pytest's cache in it.
TEST_TREE = '''\
import os


def test_the_copy_holds_what_git_lists():
    assert os.path.islink("linked")
    assert os.listdir("linked")
    assert os.path.exists("venv/marker")
    assert not os.path.exists("ignored.txt")
    assert not os.path.exists(".pytest_cache")
'''

# The same for a root that has no venv: the copy gets no link, not a dangling
# one.
TEST_TREE_NO_VENV = TEST_TREE.replace(
    'assert os.path.exists("venv/marker")', 'assert not os.path.lexists("venv")'
)

# The fixture's own pytest options switch the short summary off; the tool
# asks for it on the command line, which is read after these.
PYTEST_INI = "[pytest]\naddopts = -rN\n"

TEST_ENV = '''\
import importlib.util
import os
import sys


def test_environment_is_clean():
    for prefix in ("PYTEST_XDIST_", "DOCKET_TEST_WORKER_URL_"):
        assert [name for name in os.environ if name.startswith(prefix)] == []
    # Of the tool's own family the child has the probe's two, set for this
    # run, and nothing the tool was started with.
    own = sorted(name for name in os.environ if name.startswith("REMOVAL_CHECK_"))
    assert own == ["REMOVAL_CHECK_PROBE_LOG", "REMOVAL_CHECK_PROBE_TARGETS"]
    # Both are files of this run's own temporary area, which holds the copy
    # this test runs in.
    area = os.path.realpath(os.path.dirname(os.getcwd())) + os.sep
    for name in own:
        assert os.path.realpath(os.environ[name]).startswith(area)
    assert "PYTHONDONTWRITEBYTECODE" not in os.environ
    assert not getattr(sys.modules.get("sitecustomize"), "DECOY", False)
    assert importlib.util.find_spec("decoy_only") is None
'''

# A conftest that, when the bulk discount is gone, makes pytest end in a way
# that is neither a pass nor a failing test. It imports the package inside its
# hooks, after tests/test_cache.py has looked at the bytecode cache.
CONFTEST_ODD_ENDINGS = '''\
import os


def gone():
    from pkg.rules import price

    return price(2000, False) != 1950


def pytest_sessionfinish(session, exitstatus):
    if gone() and os.path.exists("exit_one"):
        session.exitstatus = 1


def pytest_unconfigure(config):
    if gone() and os.path.exists("no_junit"):
        os.remove(config.option.xmlpath)
'''


def git(repo, *args, check=True):
    env = dict(os.environ)
    env.update(GIT_ENV)
    return subprocess.run(
        ["git", *args], cwd=repo, env=env, check=check, capture_output=True, text=True
    ).stdout


def make_repo(tmp_path, layout="src", extra=None, commit=True):
    """A fixture repository. `layout` is "src" (src/pkg, and a venv) or "flat"
    (pkg at the root, and no venv)."""
    repo = tmp_path / "repo"
    pkg = "src/pkg" if layout == "src" else "pkg"
    files = {
        f"{pkg}/__init__.py": "",
        f"{pkg}/rules.py": RULES,
        f"{pkg}/greeting.txt": "Hello, {name}!\n",
        "tests/test_cache.py": TEST_CACHE,
        "tests/test_rules.py": TEST_RULES,
        "tests/test_setup.py": TEST_SETUP,
        "tests/test_tree.py": TEST_TREE if layout == "src" else TEST_TREE_NO_VENV,
        "pytest.ini": PYTEST_INI,
        ".gitignore": "venv/\nignored.txt\n__pycache__/\n",
        "ignored.txt": "not in the copy\n",
    }
    if layout == "src":
        files["venv/marker"] = "the root's venv\n"
    files.update(extra or {})
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    os.symlink(pkg.split("/")[0], repo / "linked")
    git(repo, "init", "-q")
    if commit:
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "fixture")
    return repo


def rules_file(layout="src"):
    return "src/pkg/rules.py" if layout == "src" else "pkg/rules.py"


def pinned(layout="src"):
    return {
        "label": "member discount",
        "file": rules_file(layout),
        "find": "    if member:\n        total = total - 10\n",
    }


def unpinned():
    return {
        "label": "bulk discount",
        "file": rules_file(),
        "find": "    if amount > THRESHOLD:\n        total = total - 50\n",
    }


def upper():
    return {
        "label": "label is upper",
        "file": rules_file(),
        "find": "return name.upper()",
        "replace": "return name",
    }


def strip():
    return {"label": "label strips", "file": rules_file(), "find": "    name = name.strip()\n"}


def doc(*removals, **top):
    out = {"tests": ["tests"], "removals": list(removals)}
    out.update(top)
    return out


def write_removals(repo, content, commit=True):
    """Write removals/case.json; `content` is a document or raw text."""
    path = repo / "removals" / "case.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content, indent=2))
    if commit:
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "removals")
    return path


def tool_environment(tmp_path, extra_env):
    """The environment a case starts the tool with; a value of None takes a
    variable out."""
    tmpdir = tmp_path / "tmpdir"
    tmpdir.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update(GIT_ENV)
    env["TMPDIR"] = str(tmpdir)
    env.update(extra_env)
    return tmpdir, {name: value for name, value in env.items() if value is not None}


def tool(repo, tmp_path, *args, within=None, stdin=None, **extra_env):
    """Run the tool in `repo`. Returns (exit status, stdout lines, stderr).

    With `within`, the tool must return in that many seconds; one that does
    not is killed with everything it started in its own process group, and
    the case fails. `stdin` is an open file to give the tool as its standard
    input, where a case does not want /dev/null."""
    tmpdir, env = tool_environment(tmp_path, extra_env)
    child = subprocess.Popen(
        [str(TOOL), *(args or ("removals/case.json",))],
        cwd=repo, env=env, text=True, stdin=stdin or subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
    )
    try:
        out, err = child.communicate(timeout=within)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        out, err = child.communicate()
        raise AssertionError(f"the tool did not return within {within} seconds\n{out}{err}")
    finally:
        # A tool that ended by itself, an altered one that failed above all,
        # leaves nothing running in the process group it was given here.
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    # Whatever the outcome, the tool leaves nothing in its temporary directory.
    assert os.listdir(tmpdir) == [], out + err
    return child.returncode, out.splitlines(), err


def run_case(tmp_path, content, repo=None, commit=True, **extra_env):
    repo = repo or make_repo(tmp_path)
    write_removals(repo, content, commit=commit)
    return tool(repo, tmp_path, **extra_env)


def header(repo, removals, sets, tree="tree clean", timeout=300):
    sha = git(repo, "rev-parse", "--verify", "-q", "HEAD", check=False).strip()[:12] or "none"
    digest = hashlib.sha256((repo / "removals" / "case.json").read_bytes()).hexdigest()[:12]
    return (
        f"removal-check: commit {sha} {tree} | removals removals/case.json sha256 {digest}"
        f" | {removals} removals | {sets} test sets | timeout {timeout}s"
    )


P = "removal-check: "
BASELINE = P + "baseline 1 ok: 7 passed (tests)"
FAILED_PINNED = (
    P + "001 failed: member discount [src/pkg/rules.py] 1 of 7 tests,"
    " first tests/test_rules.py::test_member_discount"
)
UNPINNED_TAIL = (
    '; UNPINNED: add an assertion that fails without this rule, or give the removal a'
    ' "survives" reason.'
)
UNEXPECTED_TAIL = (
    '; UNEXPECTED: the file says this removal survives; take the "survives" key out.'
)
NO_TEST_RUN = "; no test was run."


def summary(tried, failed, survived, accepted, refused, tail, timed_out=0):
    return (
        f"{P}{tried} tried: {failed} failed a test, {survived} survived ({accepted} accepted),"
        f" {timed_out} timed out, {refused} refused. {tail}"
    )


# The verdicts.


def test_pinned_rule(tmp_path):
    repo = make_repo(tmp_path)
    code, lines, _ = run_case(tmp_path, doc(pinned()), repo=repo)
    assert lines == [
        header(repo, 1, 1),
        BASELINE,
        FAILED_PINNED,
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0


def test_unpinned_rule(tmp_path):
    code, lines, _ = run_case(tmp_path, doc(unpinned()))
    assert lines[2:] == [
        P + "001 survived: bulk discount [src/pkg/rules.py] 7 tests passed" + UNPINNED_TAIL,
        summary(1, 0, 1, 0, 0, "NOT as the file expects: 001."),
    ]
    assert code == 1


def test_accepted_survivor(tmp_path):
    removal = dict(unpinned(), survives="no order is ever over the threshold")
    code, lines, _ = run_case(tmp_path, doc(removal))
    assert lines[2:] == [
        P + "001 survived: bulk discount [src/pkg/rules.py] 7 tests passed;"
        " accepted: no order is ever over the threshold",
        summary(1, 0, 1, 1, 0, "As the file expects."),
    ]
    assert code == 0


def test_stale_expectation(tmp_path):
    removal = dict(pinned(), survives="nothing reads the discount")
    code, lines, _ = run_case(tmp_path, doc(removal))
    assert lines[2:] == [
        FAILED_PINNED + UNEXPECTED_TAIL,
        summary(1, 1, 0, 0, 0, "NOT as the file expects: 001."),
    ]
    assert code == 1


def test_each_removal_alone(tmp_path):
    # The second removal is in another file than the first: were the first
    # file not written back, both alterations would be in the copy.
    salutation = {"label": "the salutation", "file": "src/pkg/greeting.txt", "find": "Hello, "}
    code, lines, _ = run_case(tmp_path, doc(pinned(), salutation, upper(), strip()))
    assert lines[2:] == [
        FAILED_PINNED,
        P + "002 failed: the salutation [src/pkg/greeting.txt] 1 of 7 tests,"
        " first tests/test_rules.py::test_greeting",
        P + "003 failed: label is upper [src/pkg/rules.py] 1 of 7 tests,"
        " first tests/test_rules.py::test_label_is_upper",
        # An error in a fixture is a failing test, and its line begins ERROR.
        P + "004 failed: label strips [src/pkg/rules.py] 1 of 7 tests,"
        " first tests/test_setup.py::test_uses_stripped",
        summary(4, 4, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0


def test_text_file_is_not_compiled(tmp_path):
    removal = {"label": "the salutation", "file": "src/pkg/greeting.txt", "find": "Hello, "}
    code, lines, _ = run_case(tmp_path, doc(removal))
    assert lines[2:] == [
        P + "001 failed: the salutation [src/pkg/greeting.txt] 1 of 7 tests,"
        " first tests/test_rules.py::test_greeting",
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0


@pytest.mark.parametrize("variant", ["shell_script", "text_naming_python"])
def test_only_python_is_compiled(tmp_path, variant):
    # A first line that begins #! and does not name python, and one that names
    # python and does not begin #!: neither file is Python, so an altered text
    # that would not compile as Python is judged, not refused.
    name, content = {
        "shell_script": ("scripts/hello", "#!/bin/sh\necho 'hello'\n"),
        "text_naming_python": ("notes/python.txt", "what python (does\nmore\n"),
    }[variant]
    # A test opens the file, so the removal is judged and not refused not-read.
    reader = f"def test_reads_the_file():\n    assert open({name!r}).read()\n"
    repo = make_repo(tmp_path, extra={name: content, "tests/test_reader.py": reader})
    second = content.splitlines()[1]
    removal = {"label": "half a line", "file": name, "find": second + "\n", "replace": second + " ('\n"}
    code, lines, _ = run_case(tmp_path, doc(removal), repo=repo)
    assert lines[2:] == [
        f"{P}001 survived: half a line [{name}] 8 tests passed" + UNPINNED_TAIL,
        summary(1, 0, 1, 0, 0, "NOT as the file expects: 001."),
    ]
    assert code == 1


def test_same_output_twice(tmp_path):
    repo = make_repo(tmp_path)
    content = doc(
        pinned(),
        unpinned(),
        dict(unpinned(), label="bulk discount, accepted", survives="never over the threshold"),
        dict(upper(), survives="nothing reads the label"),
    )
    write_removals(repo, content)
    first = tool(repo, tmp_path)
    second = tool(repo, tmp_path)
    assert first[:2] == second[:2]
    assert first[0] == 1
    assert first[1][-1] == summary(4, 2, 2, 1, 0, "NOT as the file expects: 002, 004.")


@pytest.mark.parametrize("variant", ["dirty", "no_commit"])
def test_header_line(tmp_path, variant):
    repo = make_repo(tmp_path, commit=(variant == "dirty"), extra={"notes.txt": "a file\n"})
    if variant == "dirty":
        # Listed by git and no longer on disk: the copy passes it over.
        os.remove(repo / "notes.txt")
    own = ["tests/test_rules.py"]
    content = doc(
        dict(upper(), tests=own), pinned(), dict(strip(), tests=own), timeout_seconds=7
    )
    write_removals(repo, content, commit=False)
    paths = len(git(repo, "status", "--porcelain").splitlines())
    assert paths == (2 if variant == "dirty" else 7)
    code, lines, _ = tool(repo, tmp_path)
    assert lines == [
        header(repo, 3, 2, tree=f"tree dirty ({paths} paths)", timeout=7),
        P + "baseline 1 ok: 4 passed (tests/test_rules.py)",
        BASELINE.replace("baseline 1", "baseline 2"),
        P + "001 failed: label is upper [src/pkg/rules.py] 1 of 4 tests,"
        " first tests/test_rules.py::test_label_is_upper",
        FAILED_PINNED.replace("001", "002"),
        # The removal's own tests are the ones run: the fixture that pins it is
        # not among them.
        P + "003 survived: label strips [src/pkg/rules.py] 4 tests passed" + UNPINNED_TAIL,
        summary(3, 2, 1, 0, 0, "NOT as the file expects: 003."),
    ]
    assert code == 1


# Refusals before any test runs.


def refused_before(tmp_path, *removals, repo=None):
    code, lines, _ = run_case(tmp_path, doc(*removals), repo=repo)
    assert code == 2
    assert not [line for line in lines if "baseline" in line]
    assert lines[-1].startswith(P + "refused: ") and lines[-1].endswith(NO_TEST_RUN)
    return lines


def test_text_not_found(tmp_path):
    missing = dict(pinned(), find="    if member is None:\n")
    twice = dict(pinned(), label="both discounts", find="total = total - ")
    lines = refused_before(tmp_path, missing, dict(pinned(), label="sound"), twice)
    assert lines == [
        P + "001 refused text-not-found: member discount [src/pkg/rules.py] the text to find"
        " occurs 0 times; copy it from the file exactly, whitespace included.",
        P + "003 refused text-not-unique: both discounts [src/pkg/rules.py] the text to find"
        " occurs 2 times; lengthen it until it occurs once.",
        P + "refused: 2 of 3 removals are defective (001, 003)" + NO_TEST_RUN,
    ]


def test_text_not_unique(tmp_path):
    lines = refused_before(tmp_path, dict(pinned(), find="total = total - "))
    assert lines == [
        P + "001 refused text-not-unique: member discount [src/pkg/rules.py] the text to find"
        " occurs 2 times; lengthen it until it occurs once.",
        P + "refused: 1 of 1 removals are defective (001)" + NO_TEST_RUN,
    ]


def test_no_change(tmp_path):
    lines = refused_before(tmp_path, dict(upper(), replace="return name.upper()"))
    assert lines[0] == (
        P + "001 refused no-change: label is upper [src/pkg/rules.py] the replacement leaves"
        " the file as it is; change the replacement."
    )


@pytest.mark.parametrize("variant", ["missing", "ignored", "link", "deleted"])
def test_no_such_file(tmp_path, variant):
    repo = make_repo(tmp_path, extra={"notes.txt": "a tracked file\n"})
    name = {
        "missing": "src/pkg/absent.py",
        "ignored": "ignored.txt",      # on disk, and not what git lists
        "link": "alias.txt",           # listed, and a link, not a regular file
        "deleted": "notes.txt",        # listed, and no longer on disk
    }[variant]
    if variant == "link":
        os.symlink("notes.txt", repo / "alias.txt")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "a link")
    find = "not in the copy\n" if variant == "ignored" else "a tracked file\n"
    write_removals(repo, doc({"label": "gone", "file": name, "find": find}))
    if variant == "deleted":
        # After the commit, so that git still lists the path.
        os.remove(repo / "notes.txt")
    code, lines, _ = tool(repo, tmp_path)
    assert code == 2 and len(lines) == 2
    assert lines[1] == P + "refused: 1 of 1 removals are defective (001)" + NO_TEST_RUN
    assert lines[0] == (
        f"{P}001 refused no-such-file: gone [{name}] the file is not in the tree;"
        " give its path from the repository root."
    )


@pytest.mark.parametrize("variant", ["module", "script"])
def test_does_not_compile(tmp_path, variant):
    script = "#!/usr/bin/env python3\nprint('report')\n"
    repo = make_repo(tmp_path, extra={"scripts/report": script})
    if variant == "module":
        removal = dict(pinned(), find="    if member:\n")
    else:
        removal = {"label": "member discount", "file": "scripts/report", "find": "report')"}
    lines = refused_before(tmp_path, removal, repo=repo)
    assert lines[0].startswith(
        f"{P}001 refused does-not-compile: member discount [{removal['file']}] line "
    )
    assert lines[0].endswith("; write the replacement so the file still compiles.")


VALID = {"tests": ["tests"], "removals": [pinned()]}


def changed(path, value, base=None):
    """VALID with the value at `path` replaced (or the key deleted, for ...)."""
    out = copy.deepcopy(base or VALID)
    at = out
    for key in path[:-1]:
        at = at[key]
    if value is ...:
        del at[path[-1]]
    else:
        at[path[-1]] = value
    return out


R0 = ("removals", 0)
MALFORMED = {
    "not_json": ("{not json", "is not JSON"),
    "not_an_object": ([], "must hold one JSON object"),
    "no_removals": (changed(("removals",), ...), 'has no "removals" key'),
    "removals_empty": (changed(("removals",), []), '"removals" must be a non-empty list'),
    "removals_not_a_list": (changed(("removals",), {"a": 1}), '"removals" must be a non-empty list'),
    "unknown_key": (changed(("comment",), "x"), 'unknown key "comment"'),
    "no_tests": (changed(("tests",), ...), 'has no "tests" key'),
    "tests_empty": (changed(("tests",), []), '"tests" must be a non-empty list'),
    "tests_not_a_list": (changed(("tests",), "tests"), '"tests" must be a non-empty list'),
    "test_not_a_string": (changed(("tests",), [1]), "entry that is not a non-empty string"),
    "test_empty_string": (changed(("tests",), [""]), "entry that is not a non-empty string"),
    "test_begins_with_dash": (changed(("tests",), ["tests", "-n4"]), 'begins with "-"'),
    "timeout_zero": (changed(("timeout_seconds",), 0), '"timeout_seconds" must be a positive'),
    "timeout_text": (changed(("timeout_seconds",), "9"), '"timeout_seconds" must be a positive'),
    "timeout_true": (changed(("timeout_seconds",), True), '"timeout_seconds" must be a positive'),
    "removal_not_an_object": (changed(R0, "x"), "removal 1 must be a JSON object"),
    "removal_unknown_key": (changed(R0 + ("why",), "x"), 'removal 1 has an unknown key "why"'),
    "no_label": (changed(R0 + ("label",), ...), 'removal 1 has no "label" key'),
    "label_empty": (changed(R0 + ("label",), ""), 'removal 1: "label" must be a non-empty'),
    "label_not_text": (changed(R0 + ("label",), 3), 'removal 1: "label" must be a non-empty'),
    "label_two_lines": (changed(R0 + ("label",), "a\nb"), 'removal 1: "label" must be on one'),
    "label_carriage_return": (changed(R0 + ("label",), "a\rb"), 'removal 1: "label" must be on one'),
    "label_twice": (
        changed(("removals",), [pinned(), upper(), dict(strip(), label="label is upper")]),
        'removal 3 repeats the label "label is upper"',
    ),
    "no_file": (changed(R0 + ("file",), ...), 'removal 1 has no "file" key'),
    "file_empty": (changed(R0 + ("file",), ""), 'removal 1: "file" must be a non-empty'),
    "file_absolute": (changed(R0 + ("file",), "/etc/hosts"), 'removal 1: "file" must be relative'),
    "file_dotdot": (
        changed(R0 + ("file",), "src/../src/pkg/rules.py"),
        'removal 1: "file" must have no ".." part',
    ),
    "file_backslash": (
        changed(R0 + ("file",), "src\\pkg\\rules.py"),
        'removal 1: "file" must use "/" separators',
    ),
    "no_find": (changed(R0 + ("find",), ...), 'removal 1 has no "find" key'),
    "find_empty": (changed(R0 + ("find",), ""), 'removal 1: "find" must be a non-empty'),
    "replace_not_text": (changed(R0 + ("replace",), 1), 'removal 1: "replace" must be a string'),
    "own_tests_empty": (changed(R0 + ("tests",), []), 'removal 1: "tests" must be a non-empty'),
    "own_test_dash": (changed(R0 + ("tests",), ["-x"]), 'removal 1: "tests"'),
    "survives_empty": (changed(R0 + ("survives",), ""), 'removal 1: "survives" must be a non-'),
    "survives_two_lines": (
        changed(R0 + ("survives",), "a\nb"),
        'removal 1: "survives" must be on one',
    ),
}


@pytest.mark.parametrize("variant", sorted(MALFORMED))
def test_malformed_file(tmp_path, variant):
    content, needle = MALFORMED[variant]
    code, lines, _ = run_case(tmp_path, content)
    assert code == 2
    assert len(lines) == 1
    assert lines[0].startswith(P + "refused file: removals/case.json: ")
    assert needle in lines[0]


def test_well_formed_file_with_every_key(tmp_path):
    # The counterpart of test_malformed_file: every optional key, in a form
    # the checks must let through ("find" and "replace" on several lines, a
    # "replace" that is empty).
    removal = dict(pinned(), replace="", tests=["tests/test_rules.py"])
    other = dict(upper(), find="    name = name.strip()\n    return name.upper()",
                 replace="    name = name.strip()\n    return name")
    code, lines, _ = run_case(tmp_path, doc(removal, other, timeout_seconds=60))
    assert code == 0
    assert lines[-1] == summary(2, 2, 0, 0, 0, "As the file expects.")


def test_removals_file_missing(tmp_path):
    repo = make_repo(tmp_path)
    code, lines, _ = tool(repo, tmp_path, "removals/absent.json")
    assert code == 2
    assert len(lines) == 1
    assert lines[0].startswith(P + "refused file: removals/absent.json: cannot be read")


def test_outside_a_repository(tmp_path):
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain" / "case.json").write_text(json.dumps(VALID))
    code, lines, _ = tool(tmp_path / "plain", tmp_path, "case.json", GIT_CEILING_DIRECTORIES=str(tmp_path))
    assert code == 2
    assert lines == [P + "refused: not inside a git repository; run it from the checkout the removals file is for."]


def test_usage(tmp_path):
    repo = make_repo(tmp_path)
    for args in (("-h",), ("--help",)):
        code, lines, err = tool(repo, tmp_path, *args)
        assert (code, err) == (0, "")
        assert lines == ["usage: tools/removal-check <removals-file>"]
    write_removals(repo, doc(pinned()))
    for args in (("removals/case.json", "removals/case.json"), ("--fast",)):
        code, lines, err = tool(repo, tmp_path, *args)
        assert (code, lines) == (2, [])
        assert err == "usage: tools/removal-check <removals-file>\n"


# Refusals of a test run.


def test_baseline_fails(tmp_path):
    broken = "def test_broken():\n    assert False\n"
    repo = make_repo(tmp_path, extra={"tests/test_broken.py": broken})
    code, lines, _ = run_case(tmp_path, doc(pinned()), repo=repo)
    assert lines[1:] == [
        P + "refused baseline 1: pytest exited 1 with nothing removed (1 of 8 tests failed,"
        " first tests/test_broken.py::test_broken); make the tests pass before removing"
        " anything."
    ]
    assert code == 2


def test_second_baseline_fails(tmp_path):
    # A removal's own test set gets a baseline of its own, and a failing one
    # stops the run before any removal, whichever set it is.
    broken = "def test_broken():\n    assert False\n"
    repo = make_repo(tmp_path, extra={"broken/test_broken.py": broken})
    content = doc(pinned(), dict(upper(), tests=["broken"]))
    code, lines, _ = run_case(tmp_path, content, repo=repo)
    assert lines[1:] == [
        BASELINE,
        P + "refused baseline 2: pytest exited 1 with nothing removed (1 of 1 tests failed,"
        " first broken/test_broken.py::test_broken); make the tests pass before removing"
        " anything.",
    ]
    assert code == 2


NOT_A_PASS = (
    " with nothing removed (not a pass and not a failing test: an error collecting or"
    " running the tests, or no test that ran); name tests that run and pass."
)


def test_no_tests_collected(tmp_path):
    repo = make_repo(tmp_path, extra={"tests/test_none.py": "# no test here\n"})
    code, lines, _ = run_case(tmp_path, doc(pinned(), tests=["tests/test_none.py"]), repo=repo)
    assert lines[1:] == [P + "refused baseline 1: pytest exited 5" + NOT_A_PASS]
    assert code == 2


def test_all_tests_skipped(tmp_path):
    only = ["tests/test_rules.py::test_skipped"]
    code, lines, _ = run_case(tmp_path, doc(pinned(), tests=only))
    assert lines[1:] == [P + "refused baseline 1: pytest exited 0" + NOT_A_PASS]
    assert code == 2


RUN_ERROR = (
    " (an error collecting or running the tests, not a failing test); write the removal so"
    " the code still imports."
)


def test_collection_error(tmp_path):
    limit = {"label": "the limit", "file": rules_file(), "find": "LIMIT = 1000\n"}
    code, lines, _ = run_case(tmp_path, doc(limit, dict(pinned())))
    assert lines[2:] == [
        P + "001 refused test-run-error: the limit [src/pkg/rules.py] pytest exited 2" + RUN_ERROR,
        # The run goes on through every removal.
        FAILED_PINNED.replace("001", "002"),
        summary(2, 1, 0, 0, 1, "REFUSED: 001 gave no verdict; the figures above are not a result."),
    ]
    assert code == 2


@pytest.mark.parametrize("variant,status", [("exit_one", 1), ("no_junit", 0)])
def test_run_that_is_neither_pass_nor_failure(tmp_path, variant, status):
    # pytest ends with status 1 and no failing test, or with status 0 and no
    # result file: neither is a verdict.
    repo = make_repo(tmp_path, extra={"tests/conftest.py": CONFTEST_ODD_ENDINGS, variant: ""})
    code, lines, _ = run_case(tmp_path, doc(unpinned()), repo=repo)
    assert lines[2:] == [
        f"{P}001 refused test-run-error: bulk discount [src/pkg/rules.py] pytest exited {status}"
        + RUN_ERROR,
        summary(1, 0, 0, 0, 1, "REFUSED: 001 gave no verdict; the figures above are not a result."),
    ]
    assert code == 2


def test_internal_error(tmp_path):
    repo = make_repo(tmp_path)
    write_removals(repo, doc(pinned(), unpinned()))
    code, lines, _ = tool(repo, tmp_path, REMOVAL_CHECK_SELFTEST_FAULT="2")
    assert lines[2:] == [
        FAILED_PINNED,
        P + "internal error: RuntimeError: REMOVAL_CHECK_SELFTEST_FAULT asked for a fault at"
        " removal 002; no verdict was reached.",
    ]
    assert code == 70
    code, lines, _ = tool(repo, tmp_path, REMOVAL_CHECK_SELFTEST_FAULT="1")
    assert code == 70
    assert lines[-1].startswith(P + "internal error: ") and "no verdict was reached" in lines[-1]
    assert not [line for line in lines if line.startswith(P + "00")]


# What a run leaves, and what it hands its children.


def snapshot(repo):
    digests, caches = {}, []
    for folder, names, files in os.walk(repo):
        if ".git" in names:
            names.remove(".git")
        caches += [os.path.join(folder, n) for n in names if n in ("__pycache__", ".pytest_cache")]
        for name in files:
            path = os.path.join(folder, name)
            digests[path] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return git(repo, "status", "--porcelain"), digests, caches


def test_working_tree_untouched(tmp_path):
    repo = make_repo(tmp_path)
    write_removals(repo, doc(pinned(), unpinned()))
    before = snapshot(repo)
    code, lines, _ = tool(repo, tmp_path)
    assert code == 1 and len(lines) == 5
    assert snapshot(repo) == before
    assert before[2] == []


@pytest.mark.parametrize("layout", ["src", "flat"])
def test_nested_environment(tmp_path, layout):
    extra = {"tests/test_env.py": TEST_ENV}
    if layout == "src":
        # A sitecustomize of the repository's own, later on the path than the
        # probe's.
        extra["src/sitecustomize.py"] = "DECOY = True\n"
    repo = make_repo(tmp_path, layout=layout, extra=extra)
    # A directory that would mislead a child: the package as it was, and a
    # sitecustomize every Python process with it on its path would import.
    decoy = tmp_path / "decoy"
    (decoy / "pkg").mkdir(parents=True)
    for name in ("__init__.py", "rules.py", "greeting.txt"):
        (decoy / "pkg" / name).write_bytes((repo / rules_file(layout)).with_name(name).read_bytes())
    (decoy / "sitecustomize.py").write_text("DECOY = True\n")
    (decoy / "decoy_only.py").write_text("")
    # When this case is itself run by the tool (the tool checking its own
    # source), the outer run's probe stays in front of the decoy and keeps its
    # own log, so that the outer run sees the tool's file opened here. The
    # tool under test is started with a probe's settings either way, and must
    # hand none of them on.
    outer_path = os.environ.get("PYTHONPATH")
    code, lines, _ = run_case(
        tmp_path, doc(pinned(layout)), repo=repo,
        PYTHONPATH=os.pathsep.join([outer_path, str(decoy)]) if outer_path else str(decoy),
        PYTHONPYCACHEPREFIX=str(tmp_path / "stale-cache"),
        PYTHONDONTWRITEBYTECODE="1",
        REMOVAL_CHECK_PROBE_LOG=os.environ.get("REMOVAL_CHECK_PROBE_LOG", str(tmp_path / "outer.log")),
        REMOVAL_CHECK_PROBE_TARGETS=os.environ.get(
            "REMOVAL_CHECK_PROBE_TARGETS", str(tmp_path / "outer.targets")
        ),
        REMOVAL_CHECK_OUTER="1",
        PYTEST_XDIST_WORKER="gw0",
        PYTEST_XDIST_WORKER_COUNT="8",
        DOCKET_TEST_WORKER_URL_GW0="postgresql://fixture/docket_test_wrong",
    )
    assert lines[1:] == [
        BASELINE.replace("7 passed", "8 passed"),
        FAILED_PINNED.replace("src/pkg", "src/pkg" if layout == "src" else "pkg").replace("1 of 7", "1 of 8"),
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0
    # No process of the run wrote the log the tool was started with.
    assert not (tmp_path / "outer.log").exists()


# The altered file is what the tests read, or the tool refuses (M2).


REFUSED_ONE = "REFUSED: 001 gave no verdict; the figures above are not a result."
NOT_READ = "no test process opened the altered file; name tests that exercise it."

OTHER = "def spare():\n    return 1\n"


def not_read_line(name, tests="tests", number=1):
    return (
        f"{P}refused baseline {number} not-read: [{name}] is opened by no test of {tests};"
        " name tests that exercise it."
    )


def test_not_read(tmp_path):
    # Two files no test imports, and one the tests do: the baseline is refused
    # once for each of the two, and no removal is run.
    repo = make_repo(tmp_path, extra={"src/pkg/other.py": OTHER, "src/pkg/spare.txt": "spare\n"})
    other = {"label": "the spare", "file": "src/pkg/other.py", "find": "return 1", "replace": "return 2"}
    spare = {"label": "the spare text", "file": "src/pkg/spare.txt", "find": "spare"}
    again = {"label": "the spare, again", "file": "src/pkg/other.py", "find": "def spare", "replace": "def spared"}
    code, lines, _ = run_case(tmp_path, doc(other, pinned(), spare, again), repo=repo)
    assert lines == [
        header(repo, 4, 1),
        not_read_line("src/pkg/other.py"),
        not_read_line("src/pkg/spare.txt"),
    ]
    assert code == 2


def test_baseline_watches_its_own_files(tmp_path):
    # Each test set is asked only about the files its own removals alter: the
    # first set never opens the note and the second never imports the package.
    note_test = "def test_note():\n    assert open('notes.txt').read() == 'a note\\n'\n"
    repo = make_repo(tmp_path, extra={"notes.txt": "a note\n", "notes/test_note.py": note_test})
    note = {"label": "the note", "file": "notes.txt", "find": "a ", "tests": ["notes"]}
    code, lines, _ = run_case(tmp_path, doc(pinned(), note), repo=repo)
    assert lines[1:] == [
        BASELINE,
        P + "baseline 2 ok: 1 passed (notes)",
        FAILED_PINNED,
        P + "002 failed: the note [notes.txt] 1 of 1 tests, first notes/test_note.py::test_note",
        summary(2, 2, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0
    # The second set named with tests that do not open its file is refused,
    # and the line names that set's tests.
    code, lines, _ = run_case(tmp_path, doc(pinned(), dict(note, tests=["tests/test_setup.py"])), repo=repo)
    assert lines[1:] == [BASELINE, not_read_line("notes.txt", "tests/test_setup.py", 2)]
    assert code == 2


def test_not_read_once_altered(tmp_path):
    # The baseline opens the file and the removal's run does not: the test
    # looks at the file's size first, and changes its mode, which names the
    # file to the probe in an event that is not an open. Every test passes,
    # and that is not a survivor.
    sized = (
        "import os\n\n\n"
        "def test_note():\n"
        "    os.chmod('notes.txt', 0o644)\n"
        "    if os.path.getsize('notes.txt') == 7:\n"
        "        assert open('notes.txt').read() == 'a note\\n'\n"
    )
    repo = make_repo(tmp_path, extra={"notes.txt": "a note\n", "tests/test_note.py": sized})
    note = {"label": "the note", "file": "notes.txt", "find": "a "}
    code, lines, _ = run_case(tmp_path, doc(note), repo=repo)
    assert lines[1:] == [
        BASELINE.replace("7 passed", "8 passed"),
        P + "001 refused not-read: the note [notes.txt] " + NOT_READ,
        summary(1, 0, 0, 0, 1, REFUSED_ONE),
    ]
    assert code == 2


CONFTEST_IMPORTS_FIRST = """\
import pytest

from pkg.rules import price


@pytest.fixture
def price_as_first_imported():
    return price
"""


def test_conftest_imports_first(tmp_path):
    # The conftest holds the function before any test module is collected; a
    # checker that altered the module afterwards changed nothing it holds.
    uses = "def test_member_price(price_as_first_imported):\n    assert price_as_first_imported(100, True) == 90\n"
    repo = make_repo(tmp_path, extra={
        "tests/conftest.py": CONFTEST_IMPORTS_FIRST,
        "tests/test_conftest_price.py": uses,
        # The fixture's own look at the cache wants the package not yet imported.
        "tests/test_cache.py": "def test_nothing():\n    pass\n",
    })
    code, lines, _ = run_case(tmp_path, doc(pinned(), tests=["tests/test_conftest_price.py"]), repo=repo)
    assert lines[1:] == [
        P + "baseline 1 ok: 1 passed (tests/test_conftest_price.py)",
        P + "001 failed: member discount [src/pkg/rules.py] 1 of 1 tests,"
        " first tests/test_conftest_price.py::test_member_price",
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0


@pytest.mark.parametrize("variant", ["ignored", "tracked"])
def test_stale_bytecode(tmp_path, variant):
    # A bytecode file beside the source, compiled from the original and
    # marked so that Python loads it without looking at the source. Ignored,
    # it is not in the tool's copy; tracked, it is.
    repo = make_repo(tmp_path)
    source = repo / "src/pkg/rules.py"
    cached = repo / "src/pkg/__pycache__" / f"rules.{sys.implementation.cache_tag}.pyc"
    py_compile.compile(
        str(source), cfile=str(cached), doraise=True,
        invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH,
    )
    if variant == "tracked":
        git(repo, "add", "-f", "src/pkg/__pycache__")
        git(repo, "commit", "-q", "-m", "a bytecode file")
    # The hazard: the removal applied by hand, beside that bytecode file, and
    # the test that pins the rule passes.
    second = tmp_path / "second"
    shutil.copytree(repo, second, symlinks=True)
    removal = pinned()
    text = (second / removal["file"]).read_text()
    assert text.count(removal["find"]) == 1
    (second / removal["file"]).write_text(text.replace(removal["find"], ""))
    env = {
        name: value for name, value in os.environ.items()
        if name not in ("PYTHONPYCACHEPREFIX", "PYTHONDONTWRITEBYTECODE")
    }
    env["PYTHONPATH"] = str(second / "src")
    by_hand = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_rules.py", "-q", "-p", "no:cacheprovider"],
        cwd=second, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
    )
    assert by_hand.returncode == 0, by_hand.stdout + by_hand.stderr
    assert "4 passed" in by_hand.stdout
    # The tool, on the fixture that holds the bytecode file.
    code, lines, _ = run_case(tmp_path, doc(removal), repo=repo)
    assert lines[1:] == [BASELINE, FAILED_PINNED, summary(1, 1, 0, 0, 0, "As the file expects.")]
    assert code == 0


TEST_STREAMS = """\
import io
import os
import sys


def test_closed_streams():
    # The package is first imported here, with both streams closed.
    kept = sys.stdout, sys.stderr
    out, err = io.StringIO(), io.StringIO()
    out.close()
    err.close()
    sys.stdout, sys.stderr = out, err
    try:
        from pkg.rules import price
        value = price(100, True)
    finally:
        sys.stdout, sys.stderr = kept
    assert value == 90


def test_capsys(capsys):
    from pkg.rules import price
    print("x")
    assert price(100, False) == 100
    assert capsys.readouterr().out == "x\\n"


def test_capfd(capfd):
    from pkg.rules import label
    # A file opened by its descriptor has no path for the probe to look up.
    with open(os.dup(1), "w") as handle:
        handle.write("y\\n")
    assert label("a") == "A"
    assert capfd.readouterr().out == "y\\n"
"""


def test_captured_streams(tmp_path):
    repo = make_repo(tmp_path, extra={"streams/test_streams.py": TEST_STREAMS})
    code, lines, _ = run_case(tmp_path, doc(pinned(), unpinned(), tests=["streams"]), repo=repo)
    assert lines[1:] == [
        P + "baseline 1 ok: 3 passed (streams)",
        P + "001 failed: member discount [src/pkg/rules.py] 1 of 3 tests,"
        " first streams/test_streams.py::test_closed_streams",
        P + "002 survived: bulk discount [src/pkg/rules.py] 3 tests passed" + UNPINNED_TAIL,
        summary(2, 1, 1, 0, 0, "NOT as the file expects: 002."),
    ]
    assert code == 1


PAGE = '''\
import os

HERE = os.path.dirname(__file__)


def template():
    with open(os.path.join(HERE, "page.html")) as handle:
        return handle.read()


def style():
    # By a path relative to the current directory, and through a link.
    with open("linked/pkg/style.css") as handle:
        return handle.read()
'''

TEST_PAGE = '''\
from pkg.page import style, template


def test_template():
    assert "<h1>{{ title }}</h1>" in template()


def test_style():
    assert "color: red;" in style()
'''


def test_file_that_is_not_python(tmp_path):
    # The tool's temporary directory is reached through a link, so the path
    # the tool gives a file and the path a process opens it by differ until
    # both are resolved.
    (tmp_path / "real").mkdir()
    os.symlink("real", tmp_path / "tmpdir")
    repo = make_repo(tmp_path, extra={
        "src/pkg/page.py": PAGE,
        "src/pkg/page.html": "<main>\n  <h1>{{ title }}</h1>\n</main>\n",
        "src/pkg/style.css": "h1 {\n  color: red;\n}\n",
        "tests/test_page.py": TEST_PAGE,
    })
    heading = {"label": "the heading", "file": "src/pkg/page.html", "find": "  <h1>{{ title }}</h1>\n"}
    colour = {"label": "the colour", "file": "src/pkg/style.css", "find": "  color: red;\n"}
    code, lines, _ = run_case(tmp_path, doc(heading, colour, tests=["tests/test_page.py"]), repo=repo)
    assert lines[1:] == [
        P + "baseline 1 ok: 2 passed (tests/test_page.py)",
        P + "001 failed: the heading [src/pkg/page.html] 1 of 2 tests,"
        " first tests/test_page.py::test_template",
        P + "002 failed: the colour [src/pkg/style.css] 1 of 2 tests,"
        " first tests/test_page.py::test_style",
        summary(2, 2, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0


REPORT = "ITEMS = [1, 2, 3]\ncount = len(ITEMS)\nprint(f'report: {count} items')\n"

TEST_REPORT = '''\
import os
import subprocess
import sys


def run(env=None):
    return subprocess.run(
        [sys.executable, "scripts/report.py"], capture_output=True, text=True, env=env
    )


def test_report():
    assert run().stdout == "report: 3 items\\n"


def test_python_without_the_tool_around_it():
    # A Python process that has the run's path and none of the tool's
    # variables starts as it would anywhere, with nothing said.
    env = {k: v for k, v in os.environ.items() if not k.startswith("REMOVAL_CHECK_")}
    done = subprocess.run(
        [sys.executable, "-c", "print('quiet')"], capture_output=True, text=True, env=env
    )
    assert (done.stdout, done.stderr) == ("quiet\\n", "")
    for name in ("REMOVAL_CHECK_PROBE_LOG", "REMOVAL_CHECK_PROBE_TARGETS"):
        env = {k: v for k, v in os.environ.items() if k != name}
        done = subprocess.run(
            [sys.executable, "-c", "print('quiet')"], capture_output=True, text=True, env=env
        )
        assert (done.stdout, done.stderr) == ("quiet\\n", "")
'''


def test_script_in_child_process(tmp_path):
    # The altered file is read by a child of the test process and by nothing
    # else: no test imports it.
    repo = make_repo(tmp_path, extra={"scripts/report.py": REPORT, "tests/test_report.py": TEST_REPORT})
    count = {"label": "the count", "file": "scripts/report.py", "find": "len(ITEMS)", "replace": "0"}
    code, lines, _ = run_case(tmp_path, doc(count, tests=["tests/test_report.py"]), repo=repo)
    assert lines[1:] == [
        P + "baseline 1 ok: 2 passed (tests/test_report.py)",
        P + "001 failed: the count [scripts/report.py] 1 of 2 tests,"
        " first tests/test_report.py::test_report",
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0


@pytest.mark.parametrize("variant", ["rewrites", "deletes"])
def test_test_rewrites_the_file(tmp_path, variant):
    # A test puts the file back as it was committed, or takes it away, after
    # reading it: what the other tests then read is not the altered text.
    after = {
        "rewrites": "    open('notes.txt', 'w').write('a note\\n')\n",
        "deletes": "    os.remove('notes.txt')\n",
    }[variant]
    writer = "import os\n\n\ndef test_note():\n    assert open('notes.txt').read()\n" + after
    repo = make_repo(tmp_path, extra={"notes.txt": "a note\n", "tests/test_note.py": writer})
    note = {"label": "the note", "file": "notes.txt", "find": "a "}
    changed_line = (
        P + "001 refused altered-file-changed: the note [notes.txt] a test rewrote the altered"
        " file; run tests that do not write it."
    )
    if variant == "rewrites":
        code, lines, _ = run_case(tmp_path, doc(note), repo=repo)
        assert lines[2:] == [changed_line, summary(1, 0, 0, 0, 1, REFUSED_ONE)]
    else:
        # The run goes on, on a copy put back as it was: the file is there
        # again for the second removal's run, in which one test fails.
        code, lines, _ = run_case(tmp_path, doc(note, pinned()), repo=repo)
        assert lines[2:] == [
            changed_line,
            FAILED_PINNED.replace("001", "002").replace("1 of 7", "1 of 8"),
            summary(2, 1, 0, 0, 1, REFUSED_ONE),
        ]
    assert lines[1] == BASELINE.replace("7 passed", "8 passed")
    assert code == 2



# Bounded, clean, and with a database of its own (M3).


def gone(pid):
    """Whether no live process has this id. A process that was killed and
    awaits its parent is not alive."""
    deadline = time.monotonic() + 5
    while True:
        try:
            state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        except OSError:
            return True
        if state == "Z":
            return True
        if time.monotonic() > deadline:
            return False
        time.sleep(0.05)


COUNT = '''\
def count(limit):
    n = 0
    total = 0
    while n < limit:
        total += n
        n += 1
    return total
'''

# The test starts a child of its own and writes both process ids down, so the
# case can see that neither outlives a run that was stopped.
TEST_COUNT = '''\
import os
import subprocess

from pkg.count import count


def test_count():
    child = subprocess.Popen(["sleep", "60"])
    with open(os.environ["FIXTURE_PIDS"], "a") as handle:
        handle.write(f"{os.getpid()} {child.pid}\\n")
    try:
        assert count(3) == 3
    finally:
        child.kill()
        child.wait()
'''

TIMED_OUT = (
    ' s; write the removal so a test fails instead of waiting, or raise "timeout_seconds".'
)


def test_timed_out(tmp_path):
    repo = make_repo(tmp_path, extra={"src/pkg/count.py": COUNT, "tests/test_count.py": TEST_COUNT})
    # Without the step the loop never ends. A reason to survive does not make
    # a run that never ended into the verdict the file expects.
    step = {
        "label": "the step", "file": "src/pkg/count.py", "find": "        n += 1\n",
        "survives": "nothing counts the steps",
    }
    total = {"label": "the sum", "file": "src/pkg/count.py", "find": "        total += n\n"}
    pids = tmp_path / "pids"
    started = time.monotonic()
    code, lines, _ = run_case(
        tmp_path, doc(step, total, tests=["tests/test_count.py"], timeout_seconds=10),
        repo=repo, within=90, FIXTURE_PIDS=str(pids),
    )
    assert time.monotonic() - started < 90
    assert lines == [
        header(repo, 2, 1, timeout=10),
        P + "baseline 1 ok: 1 passed (tests/test_count.py)",
        P + "001 timed-out: the step [src/pkg/count.py] the tests did not end within 10" + TIMED_OUT,
        # The run goes on to the next removal, and the summary is printed.
        P + "002 failed: the sum [src/pkg/count.py] 1 of 1 tests, first tests/test_count.py::test_count",
        summary(2, 1, 0, 0, 0, "NOT as the file expects: 001.", timed_out=1),
    ]
    assert code == 1
    # The baseline and two removals each ran the test, and no process of any
    # of them is alive: not pytest, and not the child the test started.
    recorded = [int(pid) for pid in pids.read_text().split()]
    assert len(recorded) == 6
    assert [pid for pid in recorded if not gone(pid)] == []


# The test leaves a child of its own running in the pytest process's group
# and writes the child's process id down.
TEST_LEAVES = '''\
import os
import subprocess

from pkg.count import count


def test_count():
    child = subprocess.Popen(["sleep", "60"])
    with open(os.environ["FIXTURE_PIDS"], "a") as handle:
        handle.write(f"{child.pid}\\n")
    assert count(3) == 3
'''


def test_nothing_left_by_a_run_that_ended(tmp_path):
    repo = make_repo(tmp_path, extra={"src/pkg/count.py": COUNT, "tests/test_count.py": TEST_LEAVES})
    total = {"label": "the sum", "file": "src/pkg/count.py", "find": "        total += n\n"}
    pids = tmp_path / "pids"
    code, lines, _ = run_case(
        tmp_path, doc(total, tests=["tests/test_count.py"]),
        repo=repo, within=30, FIXTURE_PIDS=str(pids),
    )
    assert lines == [
        header(repo, 1, 1),
        P + "baseline 1 ok: 1 passed (tests/test_count.py)",
        P + "001 failed: the sum [src/pkg/count.py] 1 of 1 tests, first tests/test_count.py::test_count",
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0
    # Neither pytest process was killed: each ended by itself, one passing
    # and one failing. What each left in its process group ended with it.
    recorded = [int(pid) for pid in pids.read_text().split()]
    try:
        assert len(recorded) == 2
        assert [pid for pid in recorded if not gone(pid)] == []
    finally:
        # A tool altered not to kill them does not leave them to the machine.
        for pid in recorded:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def test_baseline_times_out(tmp_path):
    slow = "import time\n\n\ndef test_slow():\n    time.sleep(30)\n"
    repo = make_repo(tmp_path, extra={"tests/test_slow.py": slow})
    code, lines, _ = run_case(
        tmp_path, doc(pinned(), tests=["tests/test_slow.py"], timeout_seconds=1),
        repo=repo, within=20,
    )
    assert lines[1:] == [
        P + "refused baseline 1: the tests did not end within 1 s with nothing removed; name"
        ' tests that end, or raise "timeout_seconds".'
    ]
    assert code == 2


# Passes while the member discount is there; without it, writes its process
# id down and waits.
TEST_WAIT = '''\
import os
import time

from pkg.rules import price


def test_waits_without_the_discount():
    if price(100, True) != 90:
        with open(os.environ["FIXTURE_PIDS"], "w") as handle:
            handle.write(str(os.getpid()))
        time.sleep(60)
'''


def interrupt(repo, tmp_path, signum, running, **extra_env):
    """Start the tool, wait until it says `running` is under way and the
    fixture has written a process id down, and send the tool the signal.
    Returns (exit status, stdout lines, the process id written)."""
    tmpdir, env = tool_environment(tmp_path, extra_env)
    pids = tmp_path / "pids"
    env["FIXTURE_PIDS"] = str(pids)
    before = git(repo, "status", "--porcelain")
    child = subprocess.Popen(
        [str(TOOL), "removals/case.json"], cwd=repo, env=env, text=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        for line in child.stderr:
            if line.rstrip("\n") == f"{P}running {running}":
                break
        deadline = time.monotonic() + 20
        while not (pids.exists() and pids.read_text()) and time.monotonic() < deadline:
            time.sleep(0.02)
        assert pids.exists() and pids.read_text(), "the fixture never said it was waiting"
        child.send_signal(signum)
        out, _ = child.communicate(timeout=30)
    finally:
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate()
    pid = int(pids.read_text())
    assert gone(pid)
    assert os.listdir(tmpdir) == []
    assert git(repo, "status", "--porcelain") == before
    return child.returncode, out.splitlines(), pid


@pytest.mark.parametrize("variant", ["sigint", "sigterm", "after_one"])
def test_interrupted(tmp_path, variant):
    repo = make_repo(tmp_path, extra={"tests/test_wait.py": TEST_WAIT})
    # `after_one`: the first removal is judged and the second is waiting.
    removals = [upper(), pinned()] if variant == "after_one" else [pinned(), upper()]
    write_removals(repo, doc(*removals, tests=["tests/test_wait.py"]))
    signum = signal.SIGTERM if variant == "sigterm" else signal.SIGINT
    running = "002" if variant == "after_one" else "001"
    code, lines, _ = interrupt(repo, tmp_path, signum, running)
    judged = [
        P + "001 survived: label is upper [src/pkg/rules.py] 1 tests passed" + UNPINNED_TAIL
    ] if variant == "after_one" else []
    assert lines == [
        header(repo, 2, 1),
        P + "baseline 1 ok: 1 passed (tests/test_wait.py)",
        *judged,
        f"{P}interrupted after {len(judged)} of 2 removals; no summary.",
    ]
    assert code == 130


# A stand-in for tools/test-db: a shell script, as the real one is, that hands
# over to Python so that the probe sees what it reads. It writes down what it
# was asked, where it is, and the server it was given; builds a database
# whose name it reads from db/name.txt; and misbehaves as FIXTURE_DB_FAULT
# says. A drop asked for while the process the fixture wrote down is still
# there, killed or not, is written down as one that came too soon: the real
# script cannot drop a database a test process still holds open.
STUB_DB = '''\
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAULT = os.environ.get("FIXTURE_DB_FAULT", "")
assert sys.argv[1:] in ([], ["--drop"]), sys.argv
assert not sys.stdin.read()
what = "drop" if sys.argv[1:] else "build"
PIDS = os.environ.get("FIXTURE_PIDS", "")
if what == "drop" and os.path.exists(PIDS):
    with open(PIDS) as handle:
        if os.path.exists("/proc/" + handle.read().strip()):
            what = "drop-too-soon"
with open(os.environ["FIXTURE_DB_LOG"], "a") as log:
    log.write(f"{what} {HERE} {os.environ.get('DATABASE_URL')}\\n")
if what != "build":
    # "stopped-drop-fails": only the drop of a run the fixture was waiting in.
    late = "stopped-drop-fails" in FAULT and os.path.exists(PIDS)
    sys.exit(3 if "drop-exits" in FAULT or late else 0)
if "build-exits" in FAULT:
    print("postgresql://fixture/docket_test_half_built")
    sys.exit(1)
if "build-silent" in FAULT:
    sys.exit(0)
with open(os.path.join(HERE, "src", "pkg", "rules.py")) as handle:
    discount = "total - 10" in handle.read()
if "build-waits" in FAULT and not discount:
    with open(os.environ["FIXTURE_PIDS"], "w") as handle:
        handle.write(str(os.getpid()))
    time.sleep(60)
with open(os.path.join(HERE, "db", "name.txt")) as handle:
    print("postgresql://fixture/docket_test_" + handle.read().strip())
'''

TEST_DATABASE = '''\
import os


def test_database_is_this_runs_own():
    assert os.environ["DATABASE_URL"] == "postgresql://fixture/docket_test_stub"
'''

RESOLVE = "from docket.config import DATABASE_URL; print(DATABASE_URL)"
BASE = "postgresql://fixture/base"


def db_repo(tmp_path, extra=None, executable=True, python=None):
    """The fixture with the stand-in tools/test-db. `python` is the text of a
    venv/bin/python for the fixture: the checkout's interpreter, which the
    tool asks for the server when DATABASE_URL is not set."""
    files = {
        "tools/test-db": f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/stub_db.py" "$@"\n',
        "tools/stub_db.py": STUB_DB,
        "db/name.txt": "stub\n",
        "tests/test_database.py": TEST_DATABASE,
    }
    if python:
        files["venv/bin/python"] = python
    files.update(extra or {})
    repo = make_repo(tmp_path, extra=files, commit=False)
    if executable:
        os.chmod(repo / "tools/test-db", 0o755)
    if python:
        os.chmod(repo / "venv/bin/python", 0o755)
    return repo


def db_log(tmp_path):
    path = tmp_path / "db.log"
    return [line.split(" ", 2) for line in path.read_text().splitlines()] if path.exists() else []


# A venv/bin/python that says where it was run and what it was asked, and
# answers with a server.
def resolver(answer='echo "postgresql://fixture/from-config"'):
    return f'#!/bin/sh\necho "resolve $(pwd -P) $1 $2" >> "$FIXTURE_DB_LOG"\n{answer}\n'


def test_database_per_run(tmp_path):
    # The server is in the environment, so the checkout's interpreter is not
    # asked for one.
    repo = db_repo(tmp_path, python=resolver())
    name = {"label": "the database's name", "file": "db/name.txt", "find": "stub", "replace": "other"}
    # The tool's own standard input has something to read; the script's is
    # /dev/null all the same (the stand-in fails if it can read anything).
    (tmp_path / "typed").write_text("a password\n")
    with open(tmp_path / "typed") as typed:
        code, lines, _ = run_case(
            tmp_path, doc(pinned(), name), repo=repo, stdin=typed,
            DATABASE_URL=BASE, FIXTURE_DB_LOG=str(tmp_path / "db.log"),
        )
    # The build is a process of the run: it reads the copy's files, under the
    # probe, so a removal in a file only the build reads is judged.
    assert lines[1:] == [
        BASELINE.replace("7 passed", "8 passed"),
        FAILED_PINNED.replace("1 of 7", "1 of 8"),
        P + "002 failed: the database's name [db/name.txt] 1 of 8 tests,"
        " first tests/test_database.py::test_database_is_this_runs_own",
        summary(2, 2, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0
    log = db_log(tmp_path)
    assert [what for what, _, _ in log] == ["build", "drop"] * 3
    # Every one was the copy's script, given the server and not a database a
    # run before it built.
    places = {place for _, place, _ in log}
    assert len(places) == 1 and str(repo.resolve()) not in places
    assert not os.path.exists(places.pop())
    assert {server for _, _, server in log} == {BASE}


@pytest.mark.parametrize("variant", ["no_script", "not_executable", "directory"])
def test_database_url_passes_through(tmp_path, variant):
    # With no tools/test-db the copy can run (none, one that is not
    # executable, a directory of that name), nothing is built and the tests
    # get the DATABASE_URL the tool was started with.
    passed = TEST_DATABASE.replace("postgresql://fixture/docket_test_stub", BASE)
    repo = db_repo(tmp_path, extra={"tests/test_database.py": passed}, executable=False)
    if variant != "not_executable":
        os.remove(repo / "tools/test-db")
    if variant == "directory":
        (repo / "tools/test-db").mkdir()
        (repo / "tools/test-db/notes.txt").write_text("not a script\n")
    code, lines, _ = run_case(
        tmp_path, doc(pinned()), repo=repo,
        DATABASE_URL=BASE, FIXTURE_DB_LOG=str(tmp_path / "db.log"),
    )
    assert lines[1:] == [
        BASELINE.replace("7 passed", "8 passed"),
        FAILED_PINNED.replace("1 of 7", "1 of 8"),
        summary(1, 1, 0, 0, 0, "As the file expects."),
    ]
    assert code == 0
    assert db_log(tmp_path) == []


BY_HAND = "; run it by hand to see why."


DB_FAULTS = {
    "exits_one": ("build-exits", "tools/test-db exited 1"),
    "prints_nothing": ("build-silent", "tools/test-db printed no URL"),
    "drop_fails": ("drop-exits", "tools/test-db --drop exited 3"),
    # The build's failure is the one reported when the drop after it fails too.
    "both_fail": ("build-exits drop-exits", "tools/test-db exited 1"),
}


@pytest.mark.parametrize("variant", sorted(DB_FAULTS))
def test_database_build_fails(tmp_path, variant):
    fault, line = DB_FAULTS[variant]
    repo = db_repo(tmp_path)
    code, lines, _ = run_case(
        tmp_path, doc(pinned()), repo=repo,
        DATABASE_URL=BASE, FIXTURE_DB_LOG=str(tmp_path / "db.log"), FIXTURE_DB_FAULT=fault,
    )
    assert lines == [header(repo, 1, 1), P + "refused database: " + line + BY_HAND]
    assert code == 2
    # The drop is asked for whether or not the build succeeded.
    assert [what for what, _, _ in db_log(tmp_path)] == ["build", "drop"]


@pytest.mark.parametrize("variant", ["during_tests", "during_build"])
def test_database_dropped_on_interrupt(tmp_path, variant):
    repo = db_repo(tmp_path, extra={"tests/test_wait.py": TEST_WAIT})
    write_removals(repo, doc(pinned(), tests=["tests/test_wait.py", "tests/test_database.py"]))
    code, lines, _ = interrupt(
        repo, tmp_path, signal.SIGINT, "001",
        DATABASE_URL=BASE, FIXTURE_DB_LOG=str(tmp_path / "db.log"),
        FIXTURE_DB_FAULT="build-waits" if variant == "during_build" else "",
    )
    assert lines == [
        header(repo, 1, 1),
        P + "baseline 1 ok: 2 passed (tests/test_wait.py tests/test_database.py)",
        P + "interrupted after 0 of 1 removals; no summary.",
    ]
    assert code == 130
    # The database of the run that was stopped is dropped, whether the signal
    # came while it was being built or while the tests ran on it.
    assert [what for what, _, _ in db_log(tmp_path)] == ["build", "drop"] * 2


def test_database_not_dropped_on_interrupt(tmp_path):
    # The run was stopped and the drop after it failed: the interrupt is still
    # what ended the run, and the line after it says a database was left.
    repo = db_repo(tmp_path, extra={"tests/test_wait.py": TEST_WAIT})
    write_removals(repo, doc(pinned(), tests=["tests/test_wait.py", "tests/test_database.py"]))
    code, lines, _ = interrupt(
        repo, tmp_path, signal.SIGINT, "001",
        DATABASE_URL=BASE, FIXTURE_DB_LOG=str(tmp_path / "db.log"),
        FIXTURE_DB_FAULT="stopped-drop-fails",
    )
    assert lines == [
        header(repo, 1, 1),
        P + "baseline 1 ok: 2 passed (tests/test_wait.py tests/test_database.py)",
        P + "interrupted after 0 of 1 removals; no summary.",
        P + "database not dropped: tools/test-db --drop exited 3" + BY_HAND
        + " A docket_test_ database of this run may be left on the server.",
    ]
    assert code == 130
    assert [what for what, _, _ in db_log(tmp_path)] == ["build", "drop"] * 2


@pytest.mark.parametrize("variant", ["from_the_checkout", "no_interpreter", "no_answer", "fails"])
def test_database_server(tmp_path, variant):
    # DATABASE_URL is not set, so the tool asks the checkout's own interpreter,
    # in the checkout, once; with no answer it refuses, and never lets
    # tools/test-db fall back to a server of its own choosing.
    python = {
        "from_the_checkout": resolver(),
        "no_interpreter": None,
        "no_answer": resolver("exit 0"),
        "fails": resolver('echo "postgresql://fixture/half-an-answer"; exit 1'),
    }[variant]
    repo = db_repo(tmp_path, python=python)
    write_removals(repo, doc(pinned()))
    # Started in a directory below the root: the interpreter is still asked in
    # the root.
    code, lines, _ = tool(
        repo / "tests", tmp_path, "../removals/case.json",
        DATABASE_URL=None, FIXTURE_DB_LOG=str(tmp_path / "db.log"),
    )
    log = db_log(tmp_path)
    asked = [["resolve", str(repo.resolve()), "-c " + RESOLVE]]
    if variant == "from_the_checkout":
        assert lines[1:] == [
            BASELINE.replace("7 passed", "8 passed"),
            FAILED_PINNED.replace("1 of 7", "1 of 8"),
            summary(1, 1, 0, 0, 0, "As the file expects."),
        ]
        assert code == 0
        assert log[:1] == asked
        assert [what for what, _, _ in log[1:]] == ["build", "drop"] * 2
        assert {server for _, _, server in log[1:]} == {"postgresql://fixture/from-config"}
    else:
        assert lines == [
            header(repo, 1, 1),
            P + "refused database: DATABASE_URL is not set and the checkout's docket.config"
            " gave no server; set DATABASE_URL to the server tools/test-db is to build on.",
        ]
        assert code == 2
        assert log == ([] if variant == "no_interpreter" else asked)
