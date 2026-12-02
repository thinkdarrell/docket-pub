"""The pure pieces behind the parallel test run (plan
`verify-inside-its-budget`, M1): which unit of work a test belongs to, which
database suffix a pytest-xdist worker builds, the pattern that reads verify's
budget from `AGENTS.md`, and the refusals of `tools/test-db`.

None of these tests needs a worker or a database of its own. The
`tools/test-db` refusals happen before the script touches the server.
"""

from __future__ import annotations

import glob
import os
import re
import subprocess

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_MIGRATION_SHAPES = (
    re.compile(r"^test_[0-9]+_migration\.py$"),
    re.compile(r"^test_migration_[0-9]+\.py$"),
)


def _integration_files(pattern: str) -> list[str]:
    """Repository-relative paths, as pytest writes them in a node id."""
    found = glob.glob(os.path.join(REPO_ROOT, "tests", "integration", pattern))
    return sorted(os.path.relpath(path, REPO_ROOT).replace(os.sep, "/") for path in found)


# ---------------------------------------------------------------------------
# scope_for
# ---------------------------------------------------------------------------

def test_scope_for_pins_every_migration_test_file_on_disk():
    from tests.support.parallel import MIGRATION_SCOPE, scope_for

    files = [
        path for path in _integration_files("test_*migration*.py")
        if any(shape.match(os.path.basename(path)) for shape in _MIGRATION_SHAPES)
    ]
    assert files, "no migration test file found under tests/integration/"
    for path in files:
        assert scope_for(f"{path}::test_x") == MIGRATION_SCOPE, path


@pytest.mark.parametrize("nodeid", [
    "tests/integration/test_033_migration.py::test_033_up_refreshes_mv_with_filter",
    "tests/integration/test_migration_013.py::test_013_up_down_up_cycle",
    "tests/integration/test_migration_013.py",
    "/abs/checkout/tests/integration/test_051_migration.py::TestX::test_y",
])
def test_scope_for_gives_the_migration_scope_for_both_shapes(nodeid):
    from tests.support.parallel import MIGRATION_SCOPE, scope_for

    assert MIGRATION_SCOPE == "tests/integration::migrations"
    assert scope_for(nodeid) == MIGRATION_SCOPE


@pytest.mark.parametrize("nodeid, expected", [
    ("tests/integration/test_city_calendar_refresh.py::test_x",
     "tests/integration/test_city_calendar_refresh.py"),
    ("tests/unit/test_dollar_tier.py::test_x",
     "tests/unit/test_dollar_tier.py"),
    # A number in the name does not make a file a migration test file.
    ("tests/integration/test_committee_documents_dry_run_before_045.py::test_x",
     "tests/integration/test_committee_documents_dry_run_before_045.py"),
    # The two shapes count only under tests/integration/.
    ("tests/unit/test_033_migration.py::test_x",
     "tests/unit/test_033_migration.py"),
    # The scope is the text before the first "::", not the last.
    ("tests/unit/test_a.py::TestB::test_c", "tests/unit/test_a.py"),
])
def test_scope_for_gives_the_file_for_every_other_test(nodeid, expected):
    from tests.support.parallel import scope_for

    assert scope_for(nodeid) == expected


def test_migration_files_are_the_first_unit_of_the_integration_tier():
    from tests.support.parallel import MIGRATION_SCOPE, scope_for

    files = _integration_files("test_*.py")
    assert files, "no test file found under tests/integration/"
    first = files[0]
    assert scope_for(f"{first}::test_x") == MIGRATION_SCOPE, (
        f"{first} sorts before every migration test file. The migration files "
        "must be the first unit of the integration tier, so that they run "
        "first in their worker's fresh database (docs/DEBT.md D122): a new "
        "file must not sort before test_029_migration.py. Rename the file, "
        "or mend D122."
    )


# ---------------------------------------------------------------------------
# worker_suffix
# ---------------------------------------------------------------------------

_SERVER = "postgresql://docket:secret@localhost:5432"


@pytest.mark.parametrize("base_url, expected", [
    (f"{_SERVER}/docket_test_a045a44c", "gw3"),
    (f"{_SERVER}/docket_test_a045a44c?sslmode=disable", "gw3"),
    (f"{_SERVER}/docket_test_a045a44c_scope", "scopegw3"),
    (f"{_SERVER}/docket_test_a045a44c_scope?sslmode=disable", "scopegw3"),
    # A name of another shape: the worker's name alone.
    (f"{_SERVER}/docket_test_umami_123_abc", "gw3"),
    (f"{_SERVER}/docket_test_A045A44C_scope", "gw3"),
])
def test_worker_suffix(base_url, expected):
    from tests.support.parallel import worker_suffix

    assert worker_suffix(base_url, "gw3") == expected


def test_worker_suffix_takes_a_base_suffix_of_24_characters():
    from tests.support.parallel import worker_suffix

    base = "a" * 24
    assert worker_suffix(f"{_SERVER}/docket_test_a045a44c_{base}", "gw0") == base + "gw0"


def test_worker_suffix_refuses_a_base_suffix_of_25_characters():
    from tests.support.parallel import worker_suffix

    with pytest.raises(ValueError, match="24"):
        worker_suffix(f"{_SERVER}/docket_test_a045a44c_{'a' * 25}", "gw0")


def test_worker_url_variables_are_named_for_the_worker():
    from tests.support.parallel import WORKER_URL_ENV_PREFIX

    assert WORKER_URL_ENV_PREFIX == "DOCKET_TEST_WORKER_URL_"


# ---------------------------------------------------------------------------
# The budget pattern
# ---------------------------------------------------------------------------

def test_budget_pattern_reads_a_positive_integer_from_agents_md():
    from tests.support.parallel import BUDGET_PATTERN

    with open(os.path.join(REPO_ROOT, "AGENTS.md"), encoding="utf-8") as handle:
        matches = [BUDGET_PATTERN.match(line) for line in handle]
    found = [match for match in matches if match]
    assert found, (
        "no budget found on the Verify line of AGENTS.md Commands; tools/verify "
        'reads it there (expected "budget <N> s")'
    )
    assert int(found[0].group(1)) > 0


@pytest.mark.parametrize("line, expected", [
    ("- Verify (cheap, after any edit): `./tools/verify` (about 80 seconds; budget 240 s). Builds", "240"),
    ("- Verify (cheap): `./tools/verify` (budget 240s).", "240"),
    ("- Verify (cheap): `./tools/verify` (budget  240  s).", "240"),
    ("- Verify (cheap): `./tools/verify` (budget240 s).", "240"),
])
def test_budget_pattern_allows_any_spacing(line, expected):
    from tests.support.parallel import BUDGET_PATTERN

    match = BUDGET_PATTERN.match(line)
    assert match and match.group(1) == expected


@pytest.mark.parametrize("line", [
    "- Live tests: budget 240 s",
    "  - Verify (cheap): budget 240 s",
    "- Verify (cheap): `./tools/verify` (no figure here).",
    "- Verify (cheap): `./tools/verify` (budget s).",
])
def test_budget_pattern_reads_only_the_verify_line(line):
    from tests.support.parallel import BUDGET_PATTERN

    assert BUDGET_PATTERN.match(line) is None


# ---------------------------------------------------------------------------
# tools/test-db refusals (before the server is touched)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("argv", [
    ["--suffix", "A b"],
    ["--suffix"],
    ["--bogus"],
    ["--suffix", ""],
    ["--suffix", "a" * 33],
    ["--suffix", "gw0", "--suffix", "gw1"],
    ["--drop", "--suffix"],
    ["--drop", "--drop"],
    ["--suffix", "gw_0"],
])
def test_test_db_refuses_bad_arguments_before_touching_the_server(argv):
    # A server nothing listens on: a refusal that came after the script
    # reached for the server would not exit 2 with the usage text.
    env = dict(os.environ, DATABASE_URL="postgresql://nobody@127.0.0.1:1/docket_test_refusal")
    result = subprocess.run(
        [os.path.join(REPO_ROOT, "tools", "test-db"), *argv],
        capture_output=True, text=True, env=env, timeout=30,
    )
    assert result.returncode == 2, (result.returncode, result.stderr)
    assert result.stdout == ""
    assert "usage: tools/test-db" in result.stderr
    assert "--suffix" in result.stderr
