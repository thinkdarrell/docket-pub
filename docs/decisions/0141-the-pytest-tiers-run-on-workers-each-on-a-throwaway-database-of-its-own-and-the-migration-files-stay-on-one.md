# 0141 — The two pytest tiers under tests/ run on pytest-xdist workers, each worker on a throwaway database of its own built at the start of the pytest run, and the migration test files stay on one worker in collection order

## Decision

`./tools/verify` runs its `unit+web+services` and `integration` checks with `-n auto --dist loadfile` (`VERIFY_WORKERS` sets the count, and `0` is the serial run). Under `-n`, the controlling pytest process builds one database per worker, `docket_test_<hash>_gw<i>`, with `tools/test-db --suffix`, from `pytest_sessionstart` in `tests/conftest.py`, and each worker puts the URL it was handed into `DATABASE_URL` before any `docket` module is imported; a worker handed none stops with exit 2 and never falls back to the shared database. Every migration test file of the integration tier (`test_<number>_migration.py`, `test_migration_<number>.py`) is one unit of work on one worker, by `scope_for` in `tests/support/parallel.py`; the two pytest checks stay two checks run one after the other.

## Rationale

The serial run had grown to 367 seconds on the eight-core development machine and 448 to 590 seconds in continuous integration, against a stated budget of 180. On eight workers the fast tiers took 37 seconds against 212 and the integration tier 27 against 136, with the same totals, and verify as a whole 78 or 79 seconds against 363 (plan `verify-inside-its-budget`, Artifacts and Notes, M1 and M2).

One database per worker, and not one shared database, because the unit tier's `fresh_db` fixture deletes whole tables from whatever it is given (`D37`) and many tests assert over every row of a table. The names extend decision `0036`: still `docket_test_<hash>` from the checkout's path, with a suffix after it, so a later process can recompute and drop them, and `tools/test-db --drop` removes the workers' with the base. They keep decision `0055`: every name begins `docket_test_`, the guard runs in the controller before anything is built, and it has no new exemption.

The databases are built from the conftest, and not by `tools/verify`, because `docket.config` reads `DATABASE_URL` once at import, so the variable must be right before the first import in each worker; because a tier run by hand with `-n` then needs no extra step; and because the integration tier cannot be run twice on the same databases (a second run on used worker databases failed two tests), so every pytest run that uses workers must start on databases built for it. The hook is marked `tryfirst` to state the order it depends on: pytest-xdist 3.8.0 starts its workers in a `trylast` hook. Building them from a template database was considered and not taken: eight built at once from the migrations took about one second.

File-level distribution keeps every module-scoped fixture and every order inside a file. The orders between files that the suite leans on are kept by the pin and not mended: `test_033_migration.py` must run before `test_migration_013.py` in one database (`D38`), and the migration files before any test that leaves a city with a calendar key (`D122`). As one unit they are the first unit in collection order and so the first thing run in their worker's fresh database, and the 21 files take under nine seconds together, so the pin costs nothing; a unit test fails when a file is added whose name sorts before `test_029_migration.py`. Mending the two dependences outright would have changed tests whose meaning the goal said to keep. The scheduler rule subclasses `xdist.scheduler.loadscope.LoadScopeScheduling` and overrides `_split_scope`, which is why `pyproject.toml` bounds pytest-xdist below 4. Running the two checks at once as well would have saved perhaps 25 seconds and interleaved their output, which the failing case of `docs/capabilities/fast-verify.md` needs readable; splitting the continuous-integration job was ruled out because the required check is the single context `verify` (decision `0052`).

What equal totals cannot show is a test that passes for a different reason on a fresh database. One such dependence was found, eight tests of `tests/integration/test_search_vector_v3.py` that skipped without a meeting row an earlier test had left, and it was mended in the file. One parallel run of the fast tiers in 33 printed two errors that were not captured and did not recur; that is unexplained (the plan's Surprises & Discoveries, M1 and M2).

## Date

2026-12-01, the plan author (Claude, for the operator) and the operator's session revising the plan after the principal engineer's review, in the Decision Log of plan `verify-inside-its-budget`; built in its M1 and M2 and graduated in its M4 on 2026-12-02.

## Status

accepted
