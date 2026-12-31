"""Plan `birmingham-item-text-2008-2023`, M6: seed a throwaway database for the runbook's rehearsal.

Stores, under the city `birmingham` that the migrations seed, eight council meetings of three
years before 2024, and writes their agenda texts into DIR/agendas (and makes DIR/minutes, empty).
Every title and agenda text is the made-up text of `tests/services/test_agenda_text.py`; nothing
of production is in it, and the clip ids other than the three held ones stand for no real meeting.

    2023  clip 2301 (2023-03-07), twenty worded rows; clip 2302 (2023-03-14), ten, one a clerk's
          note: a year under the stop line.
    2021  clip 1422 (2021-03-09), ten worded rows: a clip the hold file names; clip 1423
          (2021-03-16), ten.
    2008  clips 256 (2008-12-02, ten bare markers) and 243 (2008-11-12, six bare markers): the two
          other clips the hold file names; clips 250 (2008-11-18) and 251 (2008-11-25), each ten
          bare markers the agenda prints and two worded rows numbered above its last item (items
          added on the floor): 4 of 24 rows with a marker unmatched, every one `addendum`, so the
          year is over the 5% raw line and under it unexplained.

Refuses any database not named docket_test_*. With `snapshot` it prints, per year, the count of
the city's item rows and one md5 over the six columns and the search column, in id order.

    DATABASE_URL=... venv/bin/python seed.py seed DIR
    DATABASE_URL=... venv/bin/python seed.py snapshot
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, ".")

from docket.db import db_cursor  # noqa: E402
from tests.services import test_agenda_text as fixtures  # noqa: E402

CITY = "birmingham"


def _floor_meeting(cur, city: int, cache: Path, clip: str, day: date) -> None:
    fixtures._guard_meeting(cur, city, cache, clip, day, 10, bare=set(range(1, 11)))
    cur.execute("SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s", (city, clip))
    meeting = cur.fetchone()["id"]
    for n in (11, 12):
        fixtures._player(cur, meeting, f"ITEM {n}.", fixtures.ON_THE_FLOOR)


def main(argv: list[str]) -> int:
    with db_cursor() as cur:
        cur.execute("SELECT current_database() AS name")
        name = cur.fetchone()["name"]
    if not name.startswith("docket_test_"):
        print(f"refused: {name} is not a docket_test_* database", file=sys.stderr)
        return 2
    if argv[:1] == ["seed"] and len(argv) == 2:
        work = Path(argv[1])
        cache = work / "agendas"
        cache.mkdir(parents=True, exist_ok=True)
        (work / "minutes").mkdir(exist_ok=True)
        with db_cursor() as cur:
            cur.execute("SELECT id FROM municipalities WHERE slug = %s", (CITY,))
            city = cur.fetchone()["id"]
            cur.execute("SELECT count(*) AS n FROM meetings WHERE municipality_id = %s", (city,))
            if cur.fetchone()["n"]:
                print("refused: the city already holds meetings", file=sys.stderr)
                return 2
            fixtures._guard_meeting(cur, city, cache, "2301", date(2023, 3, 7), 20)
            fixtures._guard_meeting(cur, city, cache, "2302", date(2023, 3, 14), 10, notes={4})
            fixtures._guard_meeting(cur, city, cache, "1422", date(2021, 3, 9), 10)
            fixtures._guard_meeting(cur, city, cache, "1423", date(2021, 3, 16), 10)
            fixtures._guard_meeting(cur, city, cache, "256", date(2008, 12, 2), 10, bare=set(range(1, 11)))
            fixtures._guard_meeting(cur, city, cache, "243", date(2008, 11, 12), 6, bare=set(range(1, 7)))
            _floor_meeting(cur, city, cache, "250", date(2008, 11, 18))
            _floor_meeting(cur, city, cache, "251", date(2008, 11, 25))
        print(f"seeded city={CITY} meetings=8 (2023: 2, 2021: 2, 2008: 4)")
        return 0
    if argv == ["snapshot"]:
        with db_cursor() as cur:
            cur.execute(
                """SELECT extract(year FROM m.meeting_date)::int AS year, count(*) AS rows,
                          md5(string_agg(concat_ws('|', a.id, a.title, coalesce(a.description, '<null>'),
                                                   a.is_consent, coalesce(a.sponsor, '<null>'),
                                                   coalesce(a.dollars_amount::text, '<null>'),
                                                   coalesce(a.topic, '<null>'), a.search_vector::text),
                                         '~' ORDER BY a.id)) AS md5
                     FROM agenda_items a
                     JOIN meetings m ON m.id = a.meeting_id
                     JOIN municipalities mu ON mu.id = m.municipality_id
                    WHERE mu.slug = %s
                    GROUP BY 1 ORDER BY 1 DESC""", (CITY,))
            for row in cur.fetchall():
                print(f"{row['year']}: rows={row['rows']} md5 of the six columns and the search column={row['md5']}")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
