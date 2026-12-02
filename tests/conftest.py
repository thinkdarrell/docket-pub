"""Root pytest configuration shared across unit + integration tests.

Two env-var hygiene fixes for the local test environment:

1. ``ANTHROPIC_API_KEY`` — set to a dummy value if unset so tests that
   construct an ``AIClient`` (e.g. ``test_run_once_refuses_over_budget``)
   clear ``AIClient.__init__``'s "is set" check. Every test that
   exercises the SDK mocks ``anthropic.Anthropic``/``anthropic_client``,
   so the dummy value is never sent over the wire — but the constructor
   still needs a truthy string. The dummy value is intentionally
   recognizable so an accidental real-API call surfaces a clear error.

2. ``PGTZ=UTC`` — match the Railway production environment's
   PostgreSQL session timezone. ``worker._today_spend`` uses
   ``date_trunc('day', NOW() AT TIME ZONE 'UTC')`` which returns a
   naive timestamp; when compared to a ``timestamptz`` column,
   Postgres reinterprets it using the *session* TZ. On Railway
   (UTC session) this is correct; on a developer's Mac (often
   Central/Pacific) it shifts the comparison by several hours and
   newly-inserted ai_runs rows don't match "today UTC" — breaking
   ``test_run_once_refuses_over_budget`` and any local query that
   relies on the same trick.

Both use ``os.environ.setdefault`` so an operator can override from
the shell (e.g. ``PGTZ=America/Chicago pytest …`` to reproduce a
local-only bug).

Third, a refusal. ``pytest_sessionstart`` below stops the session, with
exit status 2 and before any test is collected, when ``DATABASE_URL``
names a database that is not ``docket_test_*``. The unit-tier fixture
``fresh_db`` runs ``DELETE FROM`` on seven tables against whatever
``DATABASE_URL`` names (``docs/DEBT.md`` ``D37``), so a bare ``pytest``
against a developer ``docket_db`` destroys its votes; ``./tools/verify``
exports a throwaway ``docket_test_<hash>`` URL, and that is the only
kind of database the suite may touch. The one exemption is the exact
marker expression ``live`` (``-m live``), because the live tier
legitimately reads a real database. There is no environment-variable
escape hatch: the guard exists to remove that judgment, not to move it.

Fourth, a database for every worker. Under pytest-xdist (``-n <N>``) the
process the command starts is the controller, and each worker is a fresh
process named ``gw0``, ``gw1`` and so on. Once the refusal above has
passed, the controller's ``pytest_sessionstart`` builds one throwaway
database per worker with ``tools/test-db --suffix`` (named
``docket_test_<hash>_gw<N>``; ``tests/support/parallel.py``), all at
once, and hands each worker its URL in ``DOCKET_TEST_WORKER_URL_GW<N>``.
The hook is marked ``tryfirst`` because pytest-xdist starts the workers
from its own ``pytest_sessionstart``. A worker copies its URL into
``DATABASE_URL`` at the top of this module, before anything imports
``docket`` (``docket.config`` reads the variable once, at import), and a
worker that was handed none stops with exit status 2: it never falls
back to the database the run was given, which the other workers would
then share. The databases are built at the start of every run, so each
run starts on fresh ones; ``tools/test-db --drop`` removes them with
the run's own.

Fifth, the order the integration tier leans on. With ``--dist loadfile``
every file is one unit of work, except that the migration test files
(``test_<number>_migration.py`` and ``test_migration_<number>.py``) are
together one unit, so they run on one worker in collection order
(``docs/DEBT.md`` ``D38`` and ``D122``; ``scope_for`` in
``tests/support/parallel.py``). ``pytest_xdist_make_scheduler`` below
does that by overriding ``_split_scope``, the one method pytest-xdist's
own file scheduler overrides; the version range in ``pyproject.toml`` is
the guard against that name moving.
"""

from __future__ import annotations

import os

os.environ.setdefault("ANTHROPIC_API_KEY", "test-dummy-key-not-for-real-api-calls")
os.environ.setdefault("PGTZ", "UTC")
# TZ is paired with PGTZ so Python's ``date.today()`` and Postgres's
# ``CURRENT_DATE`` agree on which calendar day "today" is. Without
# this, tests that seed via ``date.today() - timedelta(days=N)`` and
# query against ``CURRENT_DATE - N`` flip by one day during the
# cross-midnight window (e.g. 21:30 Central is already 02:30 UTC).
os.environ.setdefault("TZ", "UTC")
import time  # noqa: E402 — apply TZ immediately so tests see UTC dates
time.tzset()

import pytest  # noqa: E402

# Nothing imported above this line or by this module may import docket.
from tests.support.parallel import (  # noqa: E402
    WORKER_URL_ENV_PREFIX,
    build_worker_databases,
    scope_for,
)

# In a pytest-xdist worker, take the database the controller built for it
# before any docket module reads DATABASE_URL.
_XDIST_WORKER = os.environ.get("PYTEST_XDIST_WORKER")
_WORKER_URL = (
    os.environ.get(WORKER_URL_ENV_PREFIX + _XDIST_WORKER.upper())
    if _XDIST_WORKER
    else None
)
if _WORKER_URL:
    os.environ["DATABASE_URL"] = _WORKER_URL


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    """Refuse any database not named ``docket_test_*`` outside the live tier,
    then, in a pytest-xdist controller, build each worker's database."""
    markexpr = getattr(session.config.option, "markexpr", None)
    if markexpr is not None and markexpr.strip() == "live":
        return
    if _XDIST_WORKER and not _WORKER_URL:
        pytest.exit(
            f"tests: worker {_XDIST_WORKER} was given no database of its own "
            f"({WORKER_URL_ENV_PREFIX}{_XDIST_WORKER.upper()} is not set); a "
            "worker never falls back to the database the run was given, which "
            "the other workers would share (tests/conftest.py).",
            returncode=2,
        )
    url = os.environ.get("DATABASE_URL")
    if not url:
        # Only when the shell did not export it: docket.config also reads .env.
        from docket.config import DATABASE_URL as url  # noqa: N811
    from urllib.parse import urlsplit

    name = urlsplit(url).path.lstrip("/")
    if not name.startswith("docket_test_"):
        pytest.exit(
            f"tests: refusing to run against database '{name}': the unit tier "
            "deletes rows from whatever DATABASE_URL names (docs/DEBT.md D37). "
            "Run ./tools/verify, or one tier with "
            "DATABASE_URL=$(tools/test-db) venv/bin/python -m pytest <tier> -q "
            "-p no:cacheprovider; tools/test-db --drop "
            "(docs/specs/operations.md Tests). The live tier (-m live) is exempt.",
            returncode=2,
        )
    if _XDIST_WORKER:
        return
    workers = getattr(session.config.option, "numprocesses", None)
    if isinstance(workers, bool) or not isinstance(workers, int) or workers <= 0:
        return
    try:
        urls = build_worker_databases(url, workers)
    except (RuntimeError, ValueError) as exc:
        pytest.exit(
            f"tests: could not build the worker databases: {exc}",
            returncode=2,
        )
    for worker, worker_url in urls.items():
        os.environ[WORKER_URL_ENV_PREFIX + worker.upper()] = worker_url


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_make_scheduler(config, log):
    """Under ``--dist loadfile``, keep the migration test files one unit."""
    if config.getoption("dist") != "loadfile":
        return None
    from xdist.scheduler.loadscope import LoadScopeScheduling

    class _FileSchedulingWithMigrationsPinned(LoadScopeScheduling):
        def _split_scope(self, nodeid):
            return scope_for(nodeid)

    return _FileSchedulingWithMigrationsPinned(config, log)
