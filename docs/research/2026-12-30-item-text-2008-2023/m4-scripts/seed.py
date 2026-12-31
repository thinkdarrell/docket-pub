"""Plan `birmingham-item-text-2008-2023`, M4: seed a throwaway database with one year before 2024.

Stores the three meetings of 2012 that the tests of the record, the undo and the check use
(`_year_2012` of tests/services/test_agenda_text.py: clip 610 with six rows, among them values
that are empty, NULL, and that hold a tab, a line break and signs outside ASCII; clip 611 with
twenty; clip 612 with ten) under that file's own city, and writes their agenda texts into
DIR/cache. Refuses any database not named docket_test_*. With `snapshot` it prints one md5 over
the six columns and the search column of every row of that city, in id order.

    DATABASE_URL=... venv/bin/python seed.py seed DIR
    DATABASE_URL=... venv/bin/python seed.py snapshot
"""
import sys
from pathlib import Path

sys.path.insert(0, ".")

from docket.db import db_cursor  # noqa: E402
from tests.services import test_agenda_text as fixtures  # noqa: E402


def main(argv: list[str]) -> int:
    with db_cursor() as cur:
        cur.execute("SELECT current_database() AS name")
        name = cur.fetchone()["name"]
    if not name.startswith("docket_test_"):
        print(f"refused: {name} is not a docket_test_* database", file=sys.stderr)
        return 2
    if argv[:1] == ["seed"] and len(argv) == 2:
        work = Path(argv[1])
        work.mkdir(parents=True, exist_ok=True)
        fixtures._delete_cities()
        seeded = fixtures._year_2012(work)
        print(f"seeded city={fixtures.SLUG} meetings=3 rows the plan changes={len(seeded['changed'])}")
        return 0
    if argv == ["snapshot"]:
        with db_cursor() as cur:
            cur.execute(
                """SELECT count(*) AS rows,
                          md5(string_agg(concat_ws('|', a.id, a.title, coalesce(a.description, '<null>'),
                                                   a.is_consent, coalesce(a.sponsor, '<null>'),
                                                   coalesce(a.dollars_amount::text, '<null>'),
                                                   coalesce(a.topic, '<null>'), a.search_vector::text),
                                         '~' ORDER BY a.id)) AS md5
                     FROM agenda_items a
                     JOIN meetings m ON m.id = a.meeting_id
                     JOIN municipalities mu ON mu.id = m.municipality_id
                    WHERE mu.slug = %s""", (fixtures.SLUG,))
            row = cur.fetchone()
        print(f"rows={row['rows']} md5 of the six columns and the search column={row['md5']}")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
