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
import subprocess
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
import os
import sys


def test_environment_is_clean():
    for prefix in ("PYTEST_XDIST_", "DOCKET_TEST_WORKER_URL_", "REMOVAL_CHECK_"):
        assert [name for name in os.environ if name.startswith(prefix)] == []
    assert "PYTHONDONTWRITEBYTECODE" not in os.environ
    assert not getattr(sys.modules.get("sitecustomize"), "DECOY", False)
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


def tool(repo, tmp_path, *args, **extra_env):
    """Run the tool in `repo`. Returns (exit status, stdout lines, stderr)."""
    tmpdir = tmp_path / "tmpdir"
    tmpdir.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update(GIT_ENV)
    env["TMPDIR"] = str(tmpdir)
    env.update(extra_env)
    done = subprocess.run(
        [str(TOOL), *(args or ("removals/case.json",))],
        cwd=repo, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
    )
    # Whatever the outcome, the tool leaves nothing in its temporary directory.
    assert os.listdir(tmpdir) == [], done.stdout + done.stderr
    return done.returncode, done.stdout.splitlines(), done.stderr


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


def summary(tried, failed, survived, accepted, refused, tail):
    return (
        f"{P}{tried} tried: {failed} failed a test, {survived} survived ({accepted} accepted),"
        f" 0 timed out, {refused} refused. {tail}"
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
    repo = make_repo(tmp_path, extra={name: content})
    second = content.splitlines()[1]
    removal = {"label": "half a line", "file": name, "find": second + "\n", "replace": second + " ('\n"}
    code, lines, _ = run_case(tmp_path, doc(removal), repo=repo)
    assert lines[2:] == [
        f"{P}001 survived: half a line [{name}] 7 tests passed" + UNPINNED_TAIL,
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
    code, lines, _ = run_case(tmp_path, doc(removal, other, timeout_seconds=1))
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
    repo = make_repo(tmp_path, layout=layout, extra={"tests/test_env.py": TEST_ENV})
    # A directory that would mislead a child: the package as it was, and a
    # sitecustomize every Python process with it on its path would import.
    decoy = tmp_path / "decoy"
    (decoy / "pkg").mkdir(parents=True)
    for name in ("__init__.py", "rules.py", "greeting.txt"):
        (decoy / "pkg" / name).write_bytes((repo / rules_file(layout)).with_name(name).read_bytes())
    (decoy / "sitecustomize.py").write_text("DECOY = True\n")
    code, lines, _ = run_case(
        tmp_path, doc(pinned(layout)), repo=repo,
        PYTHONPATH=str(decoy),
        PYTHONPYCACHEPREFIX=str(tmp_path / "stale-cache"),
        PYTHONDONTWRITEBYTECODE="1",
        REMOVAL_CHECK_PROBE_LOG=str(tmp_path / "probe.log"),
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
