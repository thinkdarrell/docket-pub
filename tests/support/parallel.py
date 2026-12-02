"""The pure pieces behind running the test tiers on pytest-xdist workers
(plan `verify-inside-its-budget`, M1).

``tests/conftest.py`` uses them: it gives every worker process a throwaway
database of its own, built by ``tools/test-db --suffix``, and keeps the
migration test files of the integration tier on one worker in collection
order. They live here, apart from the conftest, so that
``tests/unit/test_parallel_support.py`` can test them without workers.

This module must import nothing from ``docket``: ``docket.config`` reads
``DATABASE_URL`` once, at import, and the conftest imports this module in a
worker before it has put that worker's own URL in the environment.
"""

from __future__ import annotations

import os
import re
import subprocess

# One unit of work for every migration test file of the integration tier.
# test_033_migration.py must run before test_migration_013.py in the same
# database (docs/DEBT.md D38), and test_038_migration.py and
# test_043_migration.py before any test that leaves a city with a calendar
# key (D122). As one unit the files run on one worker in collection order,
# and, being first in collection order, first in that worker's fresh database.
MIGRATION_SCOPE = "tests/integration::migrations"

# The controller hands each worker its database URL in the variable named
# this followed by the worker's name upper-cased: DOCKET_TEST_WORKER_URL_GW0.
WORKER_URL_ENV_PREFIX = "DOCKET_TEST_WORKER_URL_"

# The budget on the Verify line of AGENTS.md Commands, in seconds. tools/verify
# reads the same line with the same pattern written for sed; a change to one
# is a change to the other.
BUDGET_PATTERN = re.compile(r"^- Verify .*budget\s*([0-9]+)\s*s")

# tools/test-db takes a suffix of at most 32 characters, and a worker's
# suffix is the base suffix followed by gw<N>: 24 leaves room for "gw" and
# six digits.
MAX_BASE_SUFFIX = 24

_MIGRATION_FILE = re.compile(
    r"(?:^|/)tests/integration/(?:test_[0-9]+_migration|test_migration_[0-9]+)\.py$"
)
_SUFFIXED_NAME = re.compile(r"^docket_test_[0-9a-f]{8}_([a-z0-9]+)$")
_TEST_DB = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "tools",
    "test-db",
)


def scope_for(nodeid: str) -> str:
    """The unit of work a test belongs to under ``--dist loadfile``.

    ``MIGRATION_SCOPE`` for a test in a migration test file of the integration
    tier (``test_<digits>_migration.py`` or ``test_migration_<digits>.py``),
    and the test's file otherwise.
    """
    path = nodeid.split("::", 1)[0]
    if _MIGRATION_FILE.search(path):
        return MIGRATION_SCOPE
    return path


def worker_suffix(base_url: str, worker: str) -> str:
    """The ``tools/test-db --suffix`` value for one worker's database.

    A run on ``docket_test_<hash>`` builds ``gw0``; a run on
    ``docket_test_<hash>_scope`` builds ``scopegw0``, so two runs in one
    checkout on differently suffixed databases do not share workers'
    databases, and ``tools/test-db --drop --suffix scope`` finds them.
    """
    name = base_url.split("?", 1)[0].rsplit("/", 1)[-1]
    match = _SUFFIXED_NAME.match(name)
    if match is None:
        return worker
    base = match.group(1)
    if len(base) > MAX_BASE_SUFFIX:
        raise ValueError(
            f"the database suffix '{base}' is {len(base)} characters; a run on "
            f"workers takes a suffix of at most {MAX_BASE_SUFFIX}, because each "
            "worker's database is named with the suffix followed by gw<N> and "
            "tools/test-db takes at most 32"
        )
    return base + worker


def build_worker_databases(base_url: str, count: int) -> dict[str, str]:
    """Build one throwaway database per worker, all at once.

    Returns the URL of each, keyed by worker name (``gw0`` and so on). Raises
    ``RuntimeError`` carrying the build's stderr if any build fails, and
    ``ValueError`` from ``worker_suffix`` before anything is built.
    """
    workers = [f"gw{i}" for i in range(count)]
    suffixes = {worker: worker_suffix(base_url, worker) for worker in workers}
    env = dict(os.environ, DATABASE_URL=base_url)
    builds = {
        worker: subprocess.Popen(
            [_TEST_DB, "--suffix", suffixes[worker]],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        for worker in workers
    }
    urls: dict[str, str] = {}
    failures: list[str] = []
    for worker, build in builds.items():
        stdout, stderr = build.communicate()
        url = stdout.strip()
        if build.returncode != 0 or not url:
            failures.append(
                f"tools/test-db --suffix {suffixes[worker]} exited "
                f"{build.returncode}:\n{stderr.strip()}"
            )
        else:
            urls[worker] = url.splitlines()[-1]
    if failures:
        raise RuntimeError("\n".join(failures))
    return urls
