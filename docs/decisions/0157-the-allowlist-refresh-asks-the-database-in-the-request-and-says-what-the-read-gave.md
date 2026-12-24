# 0157 — The allowlist refresh asks the database in the request and says what the read gave

## Decision

`POST /admin/source-security/refresh` reads the source-link allowlist from the database inside the request, through `refresh_allowlist` in `src/docket/web/source_security.py`, and answers in plain text with what the read gave: 200 and the number of hosts now allowed when it succeeded, 503 with the error and what is being served in the list's place when it did not. A refresh always asks, whatever is due; it waits for a read another thread has in flight and then makes its own; and a refresh that fails is the same event as any failed read under decision `0136`, which this record joins and does not replace.

## Rationale

Before this the route called `invalidate_cache()` and answered 200 with one fixed text, "Allowlist cache invalidated. Next request will refresh from DB.", so the database was not asked until some later page was rendered and the admin who had just added a city learned nothing about whether the read worked: under a database that was down or slow the answer was the same 200. No page has a button for the route, so the body of the answer is the whole of what the admin is told. An outside review of plan `source-links-and-blog-survive-a-slow-db` proposed the change, row `D209` of `docs/DEBT.md` held it as not taken, and the operator took it on 2026-11-24.

The alternatives, and what each would have cost. Clearing the list and then calling `get_allowlist` in the route could not say which happened: that function never raises and returns a list whether or not the read worked, so a list just read and a list kept after a failure look the same to its caller. Asking in the route itself, with a `try` of its own, would have been a second handler for the errors `0136` already has one for, free to drift from it. So `get_allowlist` and `refresh_allowlist` share one private function, `_ask_and_store`, which asks, stores and logs while the caller holds the lock: a failed refresh writes the same `source allowlist: query failed` line at the same level, keeps the last list the database gave and never a wider one, makes the list due again 30 seconds after the attempt ended, and the first read that succeeds afterwards writes `source allowlist: the database answered again`. The route adds no log line of its own.

A refresh that obeyed the ten minutes or the 30 seconds would answer "not yet", which is the old behaviour under a new text, and a second press would be answered with the result of the first. `0136` sized the 30 seconds so that at most one of the four threads is asking for at most half the time; a refresh is one more read for each hand-made request by a signed-in admin, which that sizing bears. A refresh that returned what another thread's read gave, instead of waiting and then asking, could answer with a read that began before the city was added. The cost is time: under a database that does not answer, the request can last as long as two reads, each up to a 10-second connection attempt and a 30-second statement (decision `0135`); gunicorn's threaded worker puts no limit on one request, and whether Railway's proxy ends a request that long had not been observed when this was written (`D253`). While a refresh is in flight the list in memory stays in place, so a thread that has a list to serve still never waits, as `0136` requires; `refresh_allowlist` does not call `invalidate_cache` for that reason.

The answer is 503 and not 200 with a sentence, so a script or a hand-made request can tell failure from success without reading the text, and it carries no `Retry-After`, because posting again asks again at once. The body is `text/plain`, so nothing in an error's text is read as markup; it repeats the error as the log line carries it, which can name the database's host and port, to a reader who is a signed-in admin and can already read the log. The count is in the answer because a stored `base_url` the allowlist cannot read as an address is skipped with no log line and the read still counts as a success (`D211`): a count that does not rise after a city is added is the one sign the admin gets.

`invalidate_cache` stays in the module and the application no longer calls it. Six tests state the rules of `0136` through it, and that record names it; removing it would rewrite those tests for no change an admin or a reader of the site could see. The route has no CSRF token, like every other POST in `src/docket/web/admin.py` (`D14`); what a forged request could cause is now a database read where it was a cleared variable.

What was observed when this was written: twelve tests in `tests/unit/test_source_security.py`, committed before the code with eleven of them failing (the twelfth, that a request with no session asks nothing, passes on the old code too), one of them running the route against a local socket that accepts a connection and never answers and reading `OperationalError` and `timeout expired` in a 503; and eleven single removals from the rules of the refresh (`tests/removals/allowlist-refresh-says-if-it-read/m1.json`), each of which failed a test. Production had not been asked: the route was merged with the operator's request still to make (`D253`).

## Date

2026-12-24 (UTC), plan `allowlist-refresh-says-if-it-read`, at the operator's choice of 2026-11-24.

## Status

accepted
