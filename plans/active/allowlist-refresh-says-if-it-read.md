# The allowlist refresh reads the database in the request and says whether the read succeeded

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub prints a link to a city's own document only when the link's host is on a closed list, the source-link allowlist: six fixed domains (Granicus, CivicClerk, CivicPlus, YouTube, youtu.be, Vimeo) and the host of every active city's stored `base_url`. The web process keeps that list in memory and reads it again from the database every ten minutes. An admin who has just added a city can ask for the list to be read sooner with `POST /admin/source-security/refresh`.

Today that request only clears the list in memory. It always answers 200 with the text "Allowlist cache invalidated. Next request will refresh from DB.", and the database is not asked until some later page is rendered. The admin learns nothing about whether the read worked: if the database is down or slow, the answer is the same 200.

After this work the same request asks the database for the list inside the request and its answer says which happened. When the read succeeded the answer is 200 and says the list was read and how many hosts it now holds. When the read failed, or was ended by one of the web process's two database limits (a connection attempt gives up after 10 seconds, a statement is ended after 30), the answer is 503, names the error, and says what is being served in the list's place: the last list the database gave, or, when none has loaded in the process, only the six fixed domains. No page has a button for this route (a search of `src/docket/web/templates` for `source-security` on 2026-11-24 printed nothing; the admin reaches the route with a hand-made POST), so the plain-text body is the whole of what the admin is told, and this plan adds no page.

How to see it working: the tests named in Validation and Acceptance, eleven of which fail on today's code and pass afterwards; and, after the merge and a deploy, the operator's one request on production, which Validation and Acceptance gives under the operator's name.

This takes one of four proposals that row `D209` of `docs/DEBT.md` records as not taken, and removes that proposal from the row. The row's other three proposals (logging set up for the web process, a health check address for Railway, one shared helper for the keep-and-ask-again rule) and the rest of the row stay as they are, under their own triggers. The operator chose this on 2026-11-24, asked whether to take the refresh-route proposal or defer it again: "i say we take it".

## Progress

- [ ] M1: an authenticated `POST /admin/source-security/refresh` reads the allowlist from the database inside the request, through the new `refresh_allowlist` in `src/docket/web/source_security.py`, and answers in plain text with what happened (200 and the number of hosts when the read succeeded; 503, the error and what is still being served when it did not); the twelve new tests of `tests/unit/test_source_security.py` were committed before the code with eleven of them failing, `test_post_invalidates_cache` is gone, and `./tools/verify` exits zero.
- [ ] M2: the documents say what the route now does: `docs/specs/operations.md` states the refresh and its answers and `docs/specs/index.md` names it, a new record under `docs/decisions/` holds the rule and its reasons, row `D209` of `docs/DEBT.md` no longer carries the refresh-route proposal while its other three proposals keep their triggers, a new row lists the operator's look after the merge, rows `D93`, `D211`, `D34` and `D14` each gain one dated sentence, and `./tools/verify` exits zero.

## Surprises & Discoveries

As authored on 2026-11-24, nothing has been executed, so no milestone has a surprise to record. What the author met while researching is in Context and Orientation and in the Decision Log.

## Decision Log

- Decision: the refresh is a new function, `refresh_allowlist`, beside `get_allowlist` in `src/docket/web/source_security.py`, and the two share one private function that asks the database and stores the outcome. The route calls `refresh_allowlist` and no longer calls `invalidate_cache`.
  Rationale: `get_allowlist` never raises and returns a list whether or not the read worked, so a route that cleared the list and then called it could not tell a list just read from a list kept after a failure. One shared function for "ask, store, log" keeps a failed refresh the same event as any other failed read (the same `source allowlist:` line, the same kept list, the same 30-second wait before a page asks again), so decision `0136` holds without a second copy of its rules. Asking inside the route itself, with its own `try`, would have written a second handler for the errors decision `0136` already has one for.
  Date/Author: 2026-11-24, plan author.

- Decision: a refresh always asks the database, even when the list in memory is not yet due and even inside the 30 seconds after a failed read.
  Rationale: the admin asked for a read now, and an answer of "not yet" would be the old behaviour under a new text. Decision `0136` sized the 30 seconds so that at most one of the four threads is asking for at most half the time; a refresh is one extra read per hand-made request by a signed-in admin, which that sizing can bear. The alternative, a refresh that obeys the 30 seconds, would answer a second press with the result of the first.
  Date/Author: 2026-11-24, plan author.

- Decision: a refresh waits for a read another thread has in flight and then makes its own read.
  Rationale: a read that began before the admin's request may have begun before the city was added, so its answer is not the one asked for. The cost is time: under a database that does not answer, the request can last as long as two reads, each up to a 10-second connection attempt and a 30-second statement. The start line gives gunicorn's threaded worker no limit on one request (`docs/specs/operations.md`, Railway specifics). Whether Railway's proxy ends a request that long has not been observed and goes in the operator's row that M2 writes.
  Date/Author: 2026-11-24, plan author.

- Decision: a failed read answers 503, with no `Retry-After` header; the body is `text/plain`.
  Rationale: 503 is the status for "the service this request needed did not answer", and a hand-made request or a script can tell it from success without reading the text. The brief the operator's goal was scoped from settled 503. The body repeats the error's text as the log line carries it; plain text means nothing in that text is read as markup. The error can name the database's host and port; the reader is a signed-in admin and the same text is already in the log.
  Date/Author: 2026-11-24, plan author.

- Decision: `invalidate_cache` stays in the module, with its docstring saying that the refresh route no longer calls it.
  Rationale: six existing tests state the rules of decision `0136` through it (what is kept after it, what a failed re-read then serves, that the recovery line is not hidden), and decision `0136` names it. Removing it would rewrite those tests for no change a reader of the site or an admin could see.
  Date/Author: 2026-11-24, plan author.

- Decision: no new log line is written, and `load_municipality_hosts` and `src/docket/web/__init__.py` are not edited.
  Rationale: each of the three would fire a debt trigger this plan was not asked to answer. A new web log line fires the web-logging clause of `D209` ("the next plan that adds a web log line"), which the operator's goal keeps deferred. A change to `load_municipality_hosts` fires `D211`. Any change to `src/docket/web/__init__.py` fires `D34` (its two `os.environ` reads), and the only edit this plan would make there is to a three-line comment; M2 writes on the `D34` row that the comment is now out of date.
  Date/Author: 2026-11-24, plan author.

- Decision: the work is two milestones, the code with its tests and then the documents.
  Rationale: each session runs `./tools/verify` at its start and end, about 354 seconds a run on the authoring machine, and writes its evidence back; the code milestone also runs the removal check `skills/plan-execute/SKILL.md` asks of new rules. The documents milestone writes present-tense text about behaviour M1 has by then shown in tests. Between the two, `D209` still lists the proposal as not taken while the code holds it; both land in one pull request.
  Date/Author: 2026-11-24, plan author.

## Outcomes & Retrospective

As authored on 2026-11-24, nothing has been executed and there is no outcome to compare with the purpose.

## Context and Orientation

The repository is a Python 3.10 Flask application. The web process is one gunicorn worker with four threads (decision `0135`, `docs/decisions/0135-the-web-service-is-one-gunicorn-worker-with-four-threads.md`), started with two database limits: `PGCONNECT_TIMEOUT=10` and `PGOPTIONS=-c statement_timeout=30000`. The rule in `ARCHITECTURE.md` is that nothing under `src/docket/web/` executes SQL; it calls functions under `src/docket/services/`.

The allowlist lives in `src/docket/web/source_security.py`. `STATIC_ALLOWED_DOMAINS` is the six fixed domains. `load_municipality_hosts(urls_fn)` turns stored `base_url` values into hosts, `build_allowlist(urls_fn)` unions them with the fixed six, and `get_allowlist(urls_fn=None)` is what every caller uses: it returns the list in memory, and reads it again when it is due. `urls_fn` is a function that takes nothing and returns the stored values; when it is `None`, `get_allowlist` imports `docket.services.query.list_active_base_urls` at the moment of the call (the import is inside the function), and that service function owns the one SQL statement. Tests pass a plain function instead.

The module keeps three pieces of state. `_CACHE` is a pair, the time the list is next due (by `time.monotonic()`) and the list being served, or `None`. `_LAST_LOADED` is the last list a read that succeeded gave, or `None` when none has in this process. `_LAST_ATTEMPT_FAILED` is true from a failed read until the next that succeeds. `_CACHE_LOCK` is a `threading.Lock`; only the thread holding it asks the database.

Decision `0136` (`docs/decisions/0136-a-web-read-the-database-does-not-answer-is-logged-served-from-what-last-loaded-and-asked-again.md`) is the rule for a failed read, and this plan keeps all of it. A read that raises anything is logged in one line that begins `source allowlist: query failed` and names the error's type and text (a warning when a list had loaded, an error when none had); what is served is `_LAST_LOADED`, never a wider list, or the fixed six alone when `_LAST_LOADED` is `None`; the list is due again 30 seconds (`_RETRY_SECONDS`) after the failed attempt ended; the first read that succeeds afterwards logs `source allowlist: the database answered again`; and a thread that has a list to serve never waits for another thread's read. A list that was read successfully is due again after ten minutes (`_CACHE_TTL_SECONDS`).

`invalidate_cache()` sets `_CACHE` to `None` and keeps the other two. `forget_allowlist()` clears all three and is for tests.

The route is `refresh_source_security` in `src/docket/web/admin.py` (the function under the comment `Source-anchor domain allowlist refresh`). It is registered on the admin blueprint as `POST /admin/source-security/refresh`. Today its body is a call of `source_security.invalidate_cache()` and a return of the fixed text with 200. The blueprint's `require_login` hook redirects any request with no `admin_user` in the session to `/admin/login`; a GET answers 405 because the route lists POST alone. Neither changes.

The tests are in `tests/unit/test_source_security.py` (86 tests on 2026-11-24). The class `TestRefreshSourceSecurityRoute` builds the real application with `create_app()` and holds three tests: `test_post_invalidates_cache` (which asserts `source_security._CACHE is None` after the POST, the old behaviour, and is removed by M1), `test_get_returns_405` and `test_unauthed_post_redirects_to_login` (both stay unchanged). The class `TestAllowlistWhenTheQueryFails` holds the tests of decision `0136`, among them one that points the real service function at a local socket that accepts a connection and never answers (`test_a_database_that_never_answers_is_logged_and_the_loaded_list_is_kept`); M1's socket test is modelled on it. The module-level helpers `_make_urls_fn(urls)`, `_failing_fn` (raises `RuntimeError("DB down")`), `_expire()` (makes the list in memory due), `_records(caplog)`, `_LOGGER`, `_A` (`https://newcity.example.gov`) and `_B` (`https://othercity.example.org`) already exist there.

`tests/unit/test_admin_module_has_no_sql.py` reads `src/docket/web/admin.py` and fails if the module imports `docket.db` or `psycopg2` or calls anything named `db`, `db_cursor` or `execute`. The route after this work calls `source_security.refresh_allowlist()` and nothing else, so that test stays green and is not edited. `tests/services/test_query_source_hosts.py` tests `list_active_base_urls`; neither it nor `src/docket/services/query.py` is edited.

Where the old rule is stated in prose, and what becomes of each place. The search was `grep -rn -i 'invalidate_cache\|invalidat\|Next request will refresh\|refresh endpoint\|admin refresh\|source-security'` over `src`, `docs/specs`, `docs/birmingham`, `docs/runbooks`, `docs/decisions`, `ARCHITECTURE.md`, `AGENTS.md`, `GOALS.md` and `transcriber`, run on 2026-11-24 at `59a487b`.

- `src/docket/web/source_security.py`, module docstring ("forces the next call to read by calling :func:`invalidate_cache`"): M1 rewrites the sentence.
- `src/docket/web/source_security.py`, `invalidate_cache` docstring ("Used by the admin refresh endpoint") and `forget_allowlist` docstring ("the operator's refresh is :func:`invalidate_cache`"): M1 rewrites both.
- `src/docket/web/source_security.py`, `get_allowlist` docstring ("or after :func:`invalidate_cache` the last one that loaded"): left alone, still true of that function.
- `src/docket/web/admin.py`, the route's docstring and its returned text: M1 rewrites both.
- `src/docket/web/__init__.py`, the comment above the Jinja global `is_source_url_safe` ("The admin endpoint ``POST /admin/source-security/refresh`` invalidates the cache for instant onboarding"): left alone, because any change to that file fires `D34`; M2 records it on that row.
- `tests/unit/test_source_security.py`, the comment heading "Allowlist TTL cache + admin refresh endpoint" and the docstring of `TestRefreshSourceSecurityRoute` ("the admin endpoint that invalidates the cache"): M1 rewords the docstring; the heading is left alone.
- `docs/decisions/0136-...md` ("`invalidate_cache()` forces the next call to ask and keeps the last list"): left alone. A decision record is written once; M2's new record says what the route does now.
- `docs/specs/operations.md`, the Railway specifics paragraph that begins "The web service is started by the `Dockerfile`'s line": it states what the allowlist does when the database does not answer and does not mention the route; M2 adds the route. No other file under `docs/specs/` names the route.
- `docs/DEBT.md` row `D209`: M2 edits it as Plan of Work says.
- `docs/birmingham/06-reader-surfaces.md` (its Security line describes the allowlist and not the refresh) and `src/docket/web/templates/partials/source_anchor_button.html` (a comment that says the city hosts are "loaded at app init", which was already out of date before this plan and is not about the refresh): left alone.
- `plans/completed/` and `docs/superpowers/` are history and are not edited.

The debt rows this work passes by. For every file the Plan of Work edits, `docs/DEBT.md` was searched on 2026-11-24 for the file's path and its bare name, and the trigger column of each row that printed was read.

- `D209`: paid in one clause only. The row stays open. M2 removes the refresh-route proposal from the Item, from the Where column and from the trigger, and leaves the unread request path, the production `base_url` reading and the three other proposals. The clause's reason, "a module `D7` still names", was already out of date: `D7` records `admin.py` as paid.
- `D209`, the web-logging clause ("the next plan that adds a web log line"): not tripped, because this plan adds no log line (Decision Log).
- `D211` (`load_municipality_hosts` drops a `base_url` it cannot read with no log line; trigger "the next plan that changes `load_municipality_hosts`"): not tripped, the function is not changed. It limits what "the read succeeded" means, since a skipped value still counts as a success; the count in the answer is what lets an admin notice, and M2 says so on the row.
- `D93` (the time `./tools/verify` takes against its 180-second budget): not a trigger; each plan's readings are added to the row, and M2 adds this plan's.
- `D7` (four web modules with SQL): not tripped. It no longer names `admin.py`, and none of its four modules is edited.
- `D14` (no CSRF token on the admin POST routes, issue #83; trigger "Before any second admin user or public launch"): not tripped. The route has no token today, like every other POST in `admin.py`, and gets none here. What changes is what a forged POST could cause, a database read where it was a cleared variable; the session cookie is `SameSite=Lax` outside development. M2 adds one sentence to the row.
- `D34` and `D162` (both name `src/docket/web/__init__.py`): not tripped, the file is not edited.
- `D26`, `D119`, `D213`, `D214`, `D216` (each names `admin.py` for another route: the vote review pages, the calendar readers, the coverage list, the rescan route, the profile pages): not tripped; their triggers name those routes or an operator's look, not the module.
- `D215` (`tests/unit/test_admin_module_has_no_sql.py`; trigger "the next edit to the test"): not tripped, the test is not edited.
- `D192`, `D200`, `D203` (each names `source_security.py` for `is_url_safe` or `is_viewer_url`): not tripped; their triggers are a change to a template partial, a second city whose votes carry a page, and a change to `pdf_page.py`.
- Rows that name `docs/specs/operations.md` (`D4`, `D43`, `D73`, `D82`, `D84`, `D105`, `D149`, `D174`, `D176`, `D178`, `D183`, `D189`, `D205`, `D206`): none has a trigger worded on an edit to the file; each waits on an event of its own (a deploy, a change to verify's check list, a change to another route).

No plan is in flight: `plans/active/` was empty when this plan was written, and `gh pr list --state open` printed an empty list on 2026-11-24.

The branch `plan/allowlist-refresh-says-if-it-read` was cut from `origin/main` at `59a487b`. Any comparison with the base names `origin/main`, never the local `main`.

## Plan of Work

### M1: the route reads and answers

The goal is the behaviour. At the end, `refresh_allowlist` exists, the route calls it, and the tests below pass.

Tests first. In `tests/unit/test_source_security.py`, add a class `TestRefreshAllowlist` after `TestAllowlistWhenTheQueryFails` with `setup_method` and `teardown_method` calling `source_security.forget_allowlist()`, and these seven tests. Each calls `source_security.refresh_allowlist` as an attribute at the time of the call, so the file still collects before the function exists.

`test_a_refresh_reads_at_once_and_reports_the_list_it_read`: with nothing loaded, `refresh_allowlist(_make_urls_fn([_A]))` returns a result whose `error` is `None`, whose `served` holds `newcity.example.gov` and the six fixed domains (seven hosts), and whose `last_loaded_kept` is false; afterwards `source_security._CACHE` is not `None` and `get_allowlist` given a function that must not be called returns the same list.

`test_a_refresh_replaces_a_list_that_is_not_yet_due`: after `get_allowlist(_make_urls_fn([_A]))`, `refresh_allowlist` given a counting function that returns `[_B]` calls it once, and the list served holds `othercity.example.org` and no longer `newcity.example.gov`.

`test_a_refresh_that_fails_reports_the_error_and_keeps_the_last_list`: after `get_allowlist(_make_urls_fn([_A]))`, `refresh_allowlist(_failing_fn)` returns `error == "RuntimeError: DB down"`, `last_loaded_kept` true and a `served` that holds `newcity.example.gov`; one warning record on the logger `docket.web.source_security` begins `source allowlist: query failed`; and `source_security._CACHE[0] - time.monotonic()` is above 0 and at most `_RETRY_SECONDS`.

`test_a_refresh_that_fails_with_no_list_loaded_reports_the_fixed_domains`: with nothing loaded, `refresh_allowlist(_failing_fn)` returns `error == "RuntimeError: DB down"`, `last_loaded_kept` false and `served == STATIC_ALLOWED_DOMAINS`, and the one record is at error level.

`test_a_refresh_asks_inside_the_retry_interval_and_logs_the_recovery`: after `get_allowlist(_make_urls_fn([_A]))`, `_expire()` and `get_allowlist(_failing_fn)`, a `refresh_allowlist` given a counting function that returns `[_A]` calls it once and returns `error` `None`, and one record says `the database answered again`. This is the case that tells "a refresh always asks" from "a refresh obeys the 30 seconds": under the second rule the function would be called zero times and the kept list returned.

`test_a_caller_with_a_list_does_not_wait_for_a_refresh_in_flight`: after `get_allowlist(_make_urls_fn([_A]))` and `_expire()`, a thread runs `refresh_allowlist` with a function that sets an event and then blocks on a second event; once the first event is set, `get_allowlist` given a function that must not be called returns within 0.2 seconds a list holding `newcity.example.gov`; then the second event is set and the thread joined.

`test_a_refresh_waits_for_a_read_in_flight_and_then_reads`: after `get_allowlist(_make_urls_fn([_A]))` and `_expire()`, one thread runs `get_allowlist` with a blocking function as above; a second thread runs `refresh_allowlist` with a counting function that returns `[_B]`; 0.2 seconds later the second thread is still alive and the count is 0; when the first is released both join, the count is 1 and the refresh's result holds `othercity.example.org`. Under the other rule, a refresh that returns what is in hand, the second thread would finish at once with a count of 0.

In `TestRefreshSourceSecurityRoute`, delete `test_post_invalidates_cache`, reword the class docstring to say the endpoint reads the list in the request, and add five tests. Each signs in as the existing tests do (`sess["admin_user"] = "tester"`), and each replaces the service function with `monkeypatch.setattr("docket.services.query.list_active_base_urls", fn)`, which works because the module imports that name at the moment of the call.

`test_post_reads_the_database_and_says_how_many_hosts`: with a counting function that returns `[_A]`, the POST answers 200, `resp.mimetype == "text/plain"`, the body contains `read from the database: 7 hosts allowed` and `1 more`, the function was called once by the time the response returned, `source_security._CACHE` is not `None`, and `is_url_safe("https://newcity.example.gov/page")` is true.

`test_post_with_a_failing_read_answers_503_names_the_error_and_keeps_the_list`: after `source_security.get_allowlist(_make_urls_fn([_A]))`, with the service function replaced by `_failing_fn`, the POST answers 503, the body contains `RuntimeError: DB down` and `last list the database gave (7 hosts)`, and `is_url_safe("https://newcity.example.gov/page")` is still true.

`test_post_with_a_failing_read_and_no_list_loaded_says_only_the_fixed_domains`: with nothing loaded and `_failing_fn`, the POST answers 503 and the body contains `RuntimeError: DB down` and `only the 6 fixed domains`.

`test_a_database_that_never_answers_gives_503_and_names_the_timeout`: build the application first; then, as the existing socket test does, bind a socket on `127.0.0.1` port 0, `listen(8)` and never accept, set `docket.db.DATABASE_URL` to `postgresql://u:p@127.0.0.1:<port>/x` and `PGCONNECT_TIMEOUT` to `2` with `monkeypatch`, and POST with the real service function. The answer is 503, the body contains `OperationalError` and `timeout expired`, and the request took more than 1 and less than 8 seconds. This is the one test that runs the route against a database that does not answer, not a fake of one.

`test_unauthed_post_does_not_ask_the_database`: with a counting function in place and no session, the POST redirects to `/admin/login` and the count is 0. This one passes on today's code, which also asks nothing; it is there so the read cannot move ahead of the sign-in check.

Run the file on a throwaway database (Concrete Steps) and record what it prints: expected 11 failed and 86 passed (the file's 86, less the one deleted, plus twelve, eleven of them failing). Commit the tests, with the plan file in the same commit carrying that observation.

Then the code. In `src/docket/web/source_security.py`:

Move the body of `get_allowlist` that asks and stores (from the lazy import of `list_active_base_urls` through the final `return allowlist`, which is the `try`/`except` around `build_allowlist`, both log calls, and the writes to `_LAST_LOADED`, `_CACHE` and `_LAST_ATTEMPT_FAILED`) into a private function `_ask_and_store(urls_fn)` that the caller runs while holding `_CACHE_LOCK`. It returns a pair: the list now being served, and the error string (the same `"TypeName: text"` string the log line carries) or `None` when the read succeeded. The log lines' texts, levels and arguments do not change by a character. `get_allowlist` keeps everything before that point (the first look without the lock, the choice between waiting and returning the list in hand, the re-check inside the lock) and returns the first element of the pair.

Add `RefreshResult`, a `typing.NamedTuple` with `served: frozenset[str]`, `error: str | None` and `last_loaded_kept: bool`, and `refresh_allowlist(urls_fn=None) -> RefreshResult`, which takes `_CACHE_LOCK` with a blocking acquire, calls `_ask_and_store(urls_fn)` with no look at `_CACHE` first, and returns the pair with `last_loaded_kept` set to whether the read failed and `_LAST_LOADED` is not `None`. It never raises on a failed read. It does not call `invalidate_cache`: `_CACHE` keeps its list while the read is in flight, so a thread whose list is not due returns it without the lock, and a thread whose list is due finds the lock taken and returns the list in hand, both as decision `0136` requires.

Rewrite the three docstring sentences Context lists (the module's, `invalidate_cache`'s, `forget_allowlist`'s) and give `refresh_allowlist` a docstring that states the three rules of the Decision Log: it always asks, it waits for a read in flight and then asks, and a failure is the same event as any failed read.

In `src/docket/web/admin.py`, `refresh_source_security` becomes: call `source_security.refresh_allowlist()`; build the text; return a `flask.Response` with `mimetype="text/plain"` and the status. With `n = len(result.served)`, `f = len(source_security.STATIC_ALLOWED_DOMAINS)` and `r = source_security._RETRY_SECONDS`, the three texts are, each followed by one line break:

    Allowlist read from the database: {n} hosts allowed, the {f} fixed domains and {n - f} more from the active cities' base_url values.

    Allowlist not read from the database ({error}). Still serving the last list the database gave ({n} hosts). The next page that needs the list at least {r} seconds from now asks again; POST again to ask now.

    Allowlist not read from the database ({error}). No list has loaded in this process, so only the {f} fixed domains are allowed. The next page that needs the list at least {r} seconds from now asks again; POST again to ask now.

The first goes with 200 when `result.error` is `None`; the second with 503 when `result.last_loaded_kept`; the third with 503 otherwise. Rewrite the route's docstring to say this. `Response` is imported from `flask` beside the names the module already imports. The module gains no SQL and no import of `docket.db`.

Run the file again (expected 97 passed), then the removal check `skills/plan-execute/SKILL.md` describes for the new rules, then `./tools/verify`. Commit with the plan file.

### M2: the documents

The goal is that every document that owns a fact this plan changed states it. No file under `src/` or `tests/` changes in M2.

`docs/specs/operations.md`: in the Railway specifics paragraph that begins "The web service is started by the `Dockerfile`'s line", directly after the sentence that ends "and the line `source allowlist: the database answered again` says when it is over.", insert:

    An admin can ask at once: `POST /admin/source-security/refresh` (`refresh_source_security` in `src/docket/web/admin.py`, through `refresh_allowlist`) reads the list in that request, whatever the ten minutes or the 30 seconds have left to run, and answers in plain text with what happened: 200 and `Allowlist read from the database: N hosts allowed, the 6 fixed domains and M more from the active cities' base_url values.` when the read succeeded, and 503 with `Allowlist not read from the database (<the error>).` and what is being served in the list's place when it did not (the last list the database gave, with its count, or only the six fixed domains when none has loaded in the process). A failed refresh is one more failed read: the same line is logged, the same list is kept, and the next page asks again 30 seconds later. The request waits for a read another thread has in flight and then makes its own, so under a database that does not answer it can last as long as two reads. No page has a button for it: signed in under `/admin/`, the admin runs `fetch('/admin/source-security/refresh', {method: 'POST'}).then(r => r.text().then(t => console.log(r.status, t)))` in the browser's console. A count that does not rise after a city is added means its `base_url` was not read as an address (`D211` in `docs/DEBT.md`).

If M1's Decision Log or Surprises changed a text or a rule, the inserted sentences follow what M1 recorded, not this draft.

`docs/specs/index.md`: in the `operations.md` row, after "what the source-link allowlist and the blog's posts do when the database does not answer and the log lines that say so", add ", what the admin's refresh of that allowlist answers".

A new decision record under `docs/decisions/`, in the form `docs/decisions/DECISION_FORMAT.md` gives (the sections of `0136` are Decision, Rationale, Date, Status). Its number is the lowest above every number spent on `origin/main` after a `git fetch origin` and on any open pull request at that moment; a milestone session can apply the refs half only, and says so in its Decision Log (`D70`). The plan does not name the figure. Its file name ends `-the-allowlist-refresh-asks-the-database-in-the-request-and-says-what-the-read-gave.md`. It records, from this plan's Decision Log and whatever M1 added: that the refresh asks in the request and answers 200 or 503 in plain text; that it always asks, whatever is due; that it waits for a read in flight and then reads; that a failed refresh is the same event as any failed read under `0136`, which it does not replace; that `invalidate_cache` is kept and no longer called by the application; and the alternatives each of those was chosen over.

`docs/DEBT.md`, row `D209`, four edits and no other change to the row. In the Item: "Four things an outside review of that plan proposed were not taken." becomes "Three things an outside review of that plan proposed were not taken."; the sentence that begins "`POST /admin/source-security/refresh` reading the database in the request" and the whole parenthesis after it, from "(2026-11-24: `D7` stopped naming `admin.py`" to "this row is overdue, not deferred.)", are deleted. In the Where column, ", `src/docket/web/admin.py` (`refresh_source_security`)" is deleted. In the Why deferred column, "each of the four proposals" becomes "each of the three proposals". In the trigger, the sentence "The refresh route: the next plan that touches `admin.py` (`D7`), or the first refresh pressed while a `source allowlist: query failed` line is in the log." is deleted.

`docs/DEBT.md`, a new row whose id is the lowest above every id spent on `origin/main` and on any open pull request (the same rule and the same limit as the decision number). Item: the operator's look at the refresh on production, which no factory session can make. Its steps, in order: after the pull request of this plan merges and `docket-web` is deployed from a clean `main` (`scripts/deploy.sh --service docket-web`), on the Legion, in the Windows browser, sign in at `https://docket.pub/admin/login`, open the browser's console on any `/admin/` page and run the `fetch` line given above; expected `200 Allowlist read from the database: 7 hosts allowed, the 6 fixed domains and 1 more from the active cities' base_url values.` (seven is the six and Birmingham's `bhamal.granicus.com`, production's one stored `base_url` as `D209` read it on 2026-11-23; another count is written down, not treated as a failure). Also unobserved and recorded in the row: whether Railway's proxy ends a request that lasts as long as two reads. Where: production; this plan (Validation and Acceptance). Trigger: the pull request of plan `allowlist-refresh-says-if-it-read` merges and `docket-web` is next deployed; the row is deleted when the answer has been seen and written into the row's deleting commit.

`docs/DEBT.md`, one dated sentence appended to the Item of each of four rows, each naming plan `allowlist-refresh-says-if-it-read`. `D93`: the `./tools/verify` readings this plan recorded (the authoring run in Artifacts and Notes, and each milestone's runs from the Progress evidence), and that M1 added eleven tests to the fast tiers. `D211`: the refresh route now answers "read from the database" with a count for a read in which a `base_url` was skipped, so the count not rising is the one sign an admin gets. `D34`: the comment above `is_source_url_safe` in `src/docket/web/__init__.py` still says the refresh "invalidates the cache"; this plan left it because any change to the file fires this row, and whoever next changes the file rewords it. `D14`: `POST /admin/source-security/refresh` now makes a database read per request where it cleared a variable, which is what a forged request could cause.

## Concrete Steps

Every command is run from the root of the worktree, `.claude/worktrees/allowlist-refresh-says-if-it-read`, with that checkout's `venv/`.

The whole check, at the start and the end of each milestone session:

    ./tools/verify

The author ran it on 2026-11-24 at `59a487b` and it exited 0; its lines are in Artifacts and Notes. It builds and drops its own database. Do not run the single-file command below while it is running: both use the one throwaway database this checkout's path names.

One test file on a throwaway database:

    DATABASE_URL=$(tools/test-db 2>/dev/null) venv/bin/python -m pytest tests/unit/test_source_security.py -q -p no:cacheprovider
    tools/test-db --drop

The author ran both lines on 2026-11-24 at `59a487b`: the first printed `86 passed, 1 warning in 3.94s` and the second printed nothing and exited 0. With `-k TestRefreshSourceSecurityRoute` added the first printed `3 passed, 83 deselected, 1 warning in 1.00s`. A bare `pytest` without the `DATABASE_URL=$(tools/test-db)` prefix is refused by `tests/conftest.py` before collection in a worktree whose `.env` names `docket_db`.

Expected after M1's tests are committed and before its code (not observed; the session records what it sees): `11 failed, 86 passed`. Expected after M1's code: `97 passed`, and with `-k TestRefreshSourceSecurityRoute`, `7 passed, 90 deselected`.

M2's checks, each given with what it printed on 2026-11-24 at `59a487b` and what it is expected to print after M2:

    grep '^| D209 ' docs/DEBT.md | grep -c -e 'source-security' -e 'refresh_source_security' -e 'The refresh route' -e 'Four things'

printed `1`; expected `0`. `grep -c` counts lines, and the row is one line.

    grep '^| D209 ' docs/DEBT.md | grep -c -F 'Three things an outside review of that plan proposed were not taken'

printed `0`; expected `1`.

    grep '^| D209 ' docs/DEBT.md | grep -c -F 'Web logging: the first time'
    grep '^| D209 ' docs/DEBT.md | grep -c -F 'The health check: the first deploy'
    grep '^| D209 ' docs/DEBT.md | grep -c -F 'The shared helper: a third module'

each printed `1`; each expected `1`.

    grep -c 'source-security/refresh' docs/specs/operations.md

printed `0`; expected `1` (the paragraph is one line).

    ls docs/decisions | grep -c 'allowlist-refresh'

printed `0`; expected `1`.

    grep -c 'allowlist-refresh-says-if-it-read' docs/DEBT.md

printed `0`; expected `5`, one line each for the new row and rows `D93`, `D211`, `D34` and `D14`. Row `D209` does not name the plan.

Every commit of a milestone session changes this plan file (decision `0037`), a Progress entry's text is never reworded, and git hooks are never bypassed.

## Validation and Acceptance

M1 is accepted when all of these hold, each observed by the session and recorded with what was printed.

The single-file command prints `97 passed`. Before the code was written, with the tests committed, it printed 11 failed: the seven of `TestRefreshAllowlist` and four of the five new route tests; `test_unauthed_post_does_not_ask_the_database` passes before and after.

`./tools/verify` prints `verify: all 6 checks passed` and exits 0. Its fast-tier total is expected to be `3965 passed` (the author's run printed `3954 passed`; twelve tests added and one removed, none parametrized); the integration total, `1182 passed`, and the producer suite's, `147 passed`, are expected unchanged.

`tests/unit/test_admin_module_has_no_sql.py` passes inside that run, which shows the route still executes no SQL.

`git diff --stat origin/main -- src/docket/web/__init__.py src/docket/services/query.py` prints nothing.

M2 is accepted when the eight greps of Concrete Steps print their expected values, `git diff --stat <the commit the M2 session started from> -- src tests` prints nothing, and `./tools/verify` exits 0 with `plans: 1 of 1 ok`.

The operator's step, after the merge, is not part of either milestone and no session takes it. On the Legion, in the WSL terminal, in the main checkout of docket-pub on a clean `main`: `scripts/deploy.sh --service docket-web`. Then in the Windows browser, signed in at `https://docket.pub/admin/login`, in the console of any `/admin/` page:

    fetch('/admin/source-security/refresh', {method: 'POST'}).then(r => r.text().then(t => console.log(r.status, t)))

Expected: `200 Allowlist read from the database: 7 hosts allowed, the 6 fixed domains and 1 more from the active cities' base_url values.` Neither the deploy nor the console line was run by the author. The row M2 writes in `docs/DEBT.md` carries these steps until the operator has made them.

## Idempotence and Recovery

Every edit is to a tracked file and is undone by `git checkout` of that file or a revert of its commit. The tests keep their state in module variables that `forget_allowlist()` clears in each class's setup and teardown, so the file can be run any number of times. `tools/test-db` rebuilds its database from the migrations on each call and `tools/test-db --drop` removes it; if a run is interrupted, run `tools/test-db --drop` once before the next.

If a session ends inside M1 after the failing tests are committed, the next session finds the tests in place, reads this plan's Progress and Surprises for what was recorded, and writes the code. If it ends with the code uncommitted in the tree, the next session reads the changed files against Plan of Work, runs the checks on them, and commits them or mends them.

A thread test that hangs means a blocking function was not released: each such test sets its release event in a `finally` and joins its threads with a timeout.

Nothing in this plan touches production, the migrations, or a database row.

## Artifacts and Notes

The author's `./tools/verify` run on 2026-11-24, begun at `59a487b` with no plan file in the tree, exit 0:

    3954 passed, 5 skipped, 4 xfailed, 2 warnings in 205.54s (0:03:25)
    1182 passed, 2 warnings in 134.51s (0:02:14)
    147 passed, 1 warning in 10.65s
    plans: no active plans
    verify: test-db ... ok (1s)
    verify: unit+web+services ... ok (207s)
    verify: integration ... ok (135s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: all 6 checks passed in 354s.

That is about twice the 180-second budget `AGENTS.md` states; row `D93` holds the history of that difference, and this plan adds its readings there and looks for no cause.

The route today, for comparison (`src/docket/web/admin.py`):

    source_security.invalidate_cache()
    return (
        "Allowlist cache invalidated. Next request will refresh from DB.",
        200,
    )

## Interfaces and Dependencies

No new library. At the end of M1, `src/docket/web/source_security.py` defines, beside what it defines today:

    class RefreshResult(NamedTuple):
        served: frozenset[str]      # the list being served when the refresh returned
        error: str | None           # None when the read succeeded, else "TypeName: text"
        last_loaded_kept: bool      # the read failed and served is the last list the database gave

    def refresh_allowlist(
        urls_fn: Callable[[], Iterable[str | None]] | None = None,
    ) -> RefreshResult: ...

    def _ask_and_store(
        urls_fn: Callable[[], Iterable[str | None]] | None,
    ) -> tuple[frozenset[str], str | None]: ...   # caller holds _CACHE_LOCK

`get_allowlist`, `invalidate_cache`, `forget_allowlist`, `build_allowlist`, `load_municipality_hosts`, `is_url_safe` and `is_viewer_url` keep their signatures and behaviour. `urls_fn` of `None` means `docket.services.query.list_active_base_urls`, imported at the moment of the call, which is the one edge from the web layer to the services this work uses and one `ARCHITECTURE.md` allows.

`refresh_source_security` in `src/docket/web/admin.py` keeps its name, its path and its method, and returns a `flask.Response` of type `text/plain` with status 200 or 503 and one of the three texts Plan of Work gives.

## Revision note

2026-11-24, authoring. This is the first version of the plan, written from the operator's goal and a scoping brief that is not committed as a file; its content is in Purpose and Context above. What the plan deliberately leaves out, from that brief and from the author's own research: the other three proposals of `D209` (logging for the web process, a Railway health check address, a shared keep-and-ask-again helper), which the goal says stay deferred under their own triggers; `D209`'s main subject, the reading of the request path for other handlers that answer with a default, and its re-read of production's `base_url` rows; a CSRF token on this route (`D14`, issue #83), which is a change to every admin POST; `D211`, the `base_url` that is skipped with no log line, which limits what "read" means and keeps its own trigger; a button or page for the refresh, since the goal is what the route does and says; the four web modules `D7` still names; any rewriting of decision `0136`, which is kept whole and joined by a new record; any edit to `src/docket/web/__init__.py`, whose one out-of-date comment is recorded on `D34` instead; the removal of `invalidate_cache`; a `Retry-After` header; and the deploy, which is the operator's, from a clean `main` after the merge. Three observations of the brief are not work for this plan: the local `main` ref was behind `origin/main` when the brief was written (the plan's checks name `origin/main`), the slug was free, and the GitHub MCP server did not connect in the scoping session or in the authoring session, where `gh` was used instead.
