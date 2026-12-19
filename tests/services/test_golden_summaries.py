"""docket.services.golden_summaries.capture: the read that fills the golden
set's items from a database (plan `item-summaries-say-only-the-text`, M5).

Seeded rows carry the prefix ``goldsum_test_`` in their city's slug
(meetings and their items go with the city's meetings, and the city's
badge configuration with the city); they are deleted before and after every
test. The item texts are invented here. The service and the script are
imported inside each test, so the file collects before they exist. Runs in
the services tier (DATABASE_URL names docket_test_*).
"""

from __future__ import annotations

import functools
import importlib.util
import json
import pathlib

import pytest

from docket.db import db_cursor

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "golden_summaries.py"
PREFIX = "goldsum_test_"
CITY_SLUG = PREFIX + "city"
OTHER_SLUG = PREFIX + "other"
D1, D2, D3 = "2026-03-03", "2026-03-10", "2026-03-17"


def _gs():
    from docket.services import golden_summaries
    return golden_summaries


@functools.lru_cache(maxsize=1)
def _script():
    spec = importlib.util.spec_from_file_location("golden_summaries_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _delete_seeded() -> None:
    like = (PREFIX + "%",)
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN "
            "(SELECT id FROM municipalities WHERE slug LIKE %s)", like)
        cur.execute("DELETE FROM municipalities WHERE slug LIKE %s", like)


@pytest.fixture(autouse=True)
def _clean():
    _delete_seeded()
    yield
    _delete_seeded()


def _city(slug: str = CITY_SLUG, name: str = "Goldsum Test City") -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'GranicusAdapter', '{}', TRUE) RETURNING id""",
            (slug, name))
        return cur.fetchone()["id"]


@pytest.fixture
def city() -> int:
    return _city()


def _meeting(city_id: int, day: str, *, hidden: bool = False) -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO meetings (municipality_id, title, meeting_date, is_hidden)
               VALUES (%s, 'Goldsum test meeting', %s, %s) RETURNING id""",
            (city_id, day, hidden))
        return cur.fetchone()["id"]


def _item(meeting_id: int, title: str, *, description=None, headline=None, why=None,
          status="completed", amount=None, sponsor=None, topic=None, consent=False,
          version=4, voice="completed") -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO agenda_items
                   (meeting_id, title, description, headline, why_it_matters,
                    processing_status, dollars_amount, sponsor, topic, is_consent,
                    ai_rewrite_version, ai_rewrite_voice)
               VALUES (%s, %s, %s, %s, %s, %s::processing_status_enum, %s, %s, %s, %s, %s, %s)
               RETURNING id""",
            (meeting_id, title, description, headline, why, status, amount, sponsor,
             topic, consent, version, voice))
        return cur.fetchone()["id"]


def _case(case_id: str, find: list[str], *, dates=(D1,), take=1, forbid=("abandoned",),
          require_any=()) -> dict:
    return {"id": case_id, "test": "agenda", "dates": list(dates), "find": find,
            "take": take, "failure_type": "unsupported_detail",
            "quoted": "abandoned structure", "said": "The item gives only an address.",
            "forbid": list(forbid), "require_any": list(require_any), "items": []}


def _doc(cases: list[dict], controls_take: int = 0) -> dict:
    return {"version": 1, "source": "a/document.md", "cases": cases,
            "controls": {"take": controls_take, "items": []}}


def _ids(case: dict) -> list[int]:
    return [item["item_id"] for item in case["items"]]


class TestACaseFindsItsItems:
    def test_by_date_and_by_every_fragment_ignoring_case(self, city):
        m1, m2 = _meeting(city, D1), _meeting(city, D2)
        wanted = _item(m1, "Demolition at 12 Elm Street",
                       headline="ABANDONED Structure at 12 Elm to come down",
                       why="Clears the lot.")
        _item(m1, "Demolition at 14 Elm Street", headline="Structure at 14 Elm to come down",
              why="Clears an abandoned lot.")
        other_day = _item(m2, "Demolition at 16 Elm Street",
                          headline="Abandoned structure at 16 Elm to come down")
        doc = _gs().capture(_doc([_case("c", ["Abandoned Structure", "ELM"])]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [wanted]
        # A case searches its own dates and no other case's.
        doc = _gs().capture(_doc([
            _case("c", ["Abandoned Structure", "ELM"], dates=(D2,)),
            _case("another", ["zeppelin"], dates=(D1,)),
        ]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [other_day]

    def test_a_fragment_may_be_in_the_headline_the_why_or_the_title(self, city):
        m1 = _meeting(city, D1)
        in_headline = _item(m1, "Item one", headline="Sole-source uniform purchase")
        in_why = _item(m1, "Item two", headline="Uniform purchase", why="A sole-source buy.")
        in_title = _item(m1, "A sole-source purchase", headline="Uniform purchase")
        _item(m1, "Item four", description="A sole-source purchase.", headline="Uniform purchase")
        doc = _gs().capture(_doc([_case("c", ["sole-source"], take=10)]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [in_headline, in_why, in_title]

    def test_fragments_may_sit_in_different_lines(self, city):
        m1 = _meeting(city, D1)
        # Each of these two holds one fragment and not the other.
        _item(m1, "Purchase of fire uniforms", headline="Competitive purchase")
        _item(m1, "Purchase of radios", headline="Sole-source purchase")
        wanted = _item(m1, "Purchase of police uniforms", headline="Sole-source purchase")
        doc = _gs().capture(_doc([_case("c", ["sole-source", "uniform"])]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [wanted]

    def test_take_is_respected_in_order_of_date_then_id(self, city):
        later = _meeting(city, D2)
        first = _meeting(city, D1)
        b = _item(later, "Abandoned vehicle on Oak")
        c = _item(later, "Abandoned vehicle on Pine")
        a = _item(first, "Abandoned vehicle on Ash")
        doc = _gs().capture(
            _doc([_case("c", ["abandoned"], dates=(D1, D2), take=2)]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [a, b]
        assert c not in _ids(doc["cases"][0])
        all_three = _gs().capture(
            _doc([_case("c", ["abandoned"], dates=(D1, D2), take=5)]), CITY_SLUG)
        assert _ids(all_three["cases"][0]) == [a, b, c]

    def test_one_item_is_never_given_to_two_cases(self, city):
        m1 = _meeting(city, D1)
        a = _item(m1, "Sole-source purchase of police uniforms")
        b = _item(m1, "Sole-source purchase of radios")
        doc = _gs().capture(_doc([
            _case("uniforms", ["sole-source", "uniform"]),
            _case("others", ["sole-source"], take=10),
            _case("again", ["radios"]),
        ]), CITY_SLUG)
        assert [_ids(c) for c in doc["cases"]] == [[a], [b], []]

    def test_a_case_with_no_match_stays_empty_and_is_reported(self, city):
        m1 = _meeting(city, D1)
        _item(m1, "Purchase of radios", headline="Radios bought for the police")
        doc = _gs().capture(
            _doc([_case("found", ["radios"], forbid=("bought",)), _case("lost", ["zeppelin"])]),
            CITY_SLUG)
        assert [len(c["items"]) for c in doc["cases"]] == [1, 0]
        assert _gs().capture_lines(doc) == [
            "captured found: 1 item(s)", "not found lost", "captured controls: 0 item(s)"]

    def test_a_hidden_meeting_and_another_city_are_not_read(self, city):
        _item(_meeting(city, D1, hidden=True), "Abandoned vehicle on Oak")
        other = _city(OTHER_SLUG, "Goldsum Other City")
        _item(_meeting(other, D1), "Abandoned vehicle on Pine")
        doc = _gs().capture(_doc([_case("c", ["abandoned"], take=5)]), CITY_SLUG)
        assert doc["cases"][0]["items"] == []

    def test_an_item_of_any_status_can_be_a_case_s(self, city):
        m1 = _meeting(city, D1)
        a = _item(m1, "Abandoned vehicle on Oak", status="pending")
        doc = _gs().capture(_doc([_case("c", ["abandoned"])]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [a]
        assert doc["cases"][0]["items"][0]["old"]["processing_status"] == "pending"

    def test_an_old_line_that_passes_its_own_check_is_reported(self, city):
        m1 = _meeting(city, D1)
        fails = _item(m1, "Demolition at 12 Elm", headline="Abandoned structure to come down")
        passes = _item(m1, "Demolition of the abandoned mill", headline="Mill to come down")
        doc = _gs().capture(_doc([_case("c", ["abandoned"], take=2)]), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [fails, passes]
        assert _gs().capture_lines(doc) == [
            "captured c: 2 item(s)",
            f"old text passes its own check: c item {passes}",
            "captured controls: 0 item(s)"]


class TestACapturedItem:
    def test_holds_the_item_s_text_and_its_stored_summary(self, city):
        with db_cursor() as cur:
            cur.execute("SELECT slug FROM priority_badge_templates WHERE kind = 'policy' "
                        "ORDER BY slug LIMIT 2")
            slugs = [row["slug"] for row in cur.fetchall()]
            assert len(slugs) == 2
            cur.execute(
                "INSERT INTO priority_badges_config (city_id, template_slug, enabled) "
                "VALUES (%s, %s, TRUE), (%s, %s, FALSE)", (city, slugs[0], city, slugs[1]))
        item_id = _item(
            _meeting(city, D1), "Demolition at 12 Elm Street",
            description="Demolition at a cost of $4,200.50. (Submitted by the Mayor)",
            headline="Abandoned structure at 12 Elm to come down", why="Clears the lot.",
            amount="4200.50", sponsor="The Mayor", topic="housing", consent=True,
            version=100, voice="upcoming")
        gs = _gs()
        doc = gs.capture(_doc([_case("c", ["abandoned"])]), CITY_SLUG)
        assert doc["cases"][0]["items"] == [{
            "item_id": item_id,
            "meeting_date": D1,
            "city_name": "Goldsum Test City",
            "title": "Demolition at 12 Elm Street",
            "description": "Demolition at a cost of $4,200.50. (Submitted by the Mayor)",
            "sponsor": "The Mayor",
            "dollars_amount": "4200.50",
            "topic": "housing",
            "is_consent": True,
            "policy_badge_slugs": [slugs[0]],
            "old": {
                "headline": "Abandoned structure at 12 Elm to come down",
                "why_it_matters": "Clears the lot.",
                "ai_rewrite_version": 100,
                "ai_rewrite_voice": "upcoming",
                "processing_status": "completed",
            },
        }]

    def test_an_item_with_no_amount_and_no_summary(self, city):
        _item(_meeting(city, D1), "Abandoned vehicle on Oak", status="pending",
              version=None, voice=None)
        item = _gs().capture(_doc([_case("c", ["abandoned"])]), CITY_SLUG)["cases"][0]["items"][0]
        assert item["dollars_amount"] is None and item["description"] is None
        assert item["old"] == {"headline": None, "why_it_matters": None,
                               "ai_rewrite_version": None, "ai_rewrite_voice": None,
                               "processing_status": "pending"}

    def test_the_filled_set_is_written_and_read_back(self, city, tmp_path):
        _item(_meeting(city, D1), "Abandoned vehicle on Oak", amount="12.00")
        gs = _gs()
        given = _doc([_case("c", ["abandoned"])])
        filled = gs.capture(given, CITY_SLUG)
        assert given["cases"][0]["items"] == []
        path = tmp_path / "cases.json"
        gs.save_cases(path, filled)
        assert gs.load_cases(path) == filled
        assert path.read_text(encoding="utf-8").endswith("}\n")


def _seed_for_controls(city: int) -> dict:
    """Two meetings. Returns the ids by name. In order of date then id:
    a case's item; items the control rule must pass over; then ten sound
    items with a dollar sign and nine without, alternating."""
    m1, m2 = _meeting(city, D1), _meeting(city, D2)
    ids = {"dollar": [], "plain": []}
    ids["case"] = _item(m1, "Payment of $50 to Acme, an abandoned claim",
                        headline="Acme paid $50", why="Settles a claim.")
    # Passed over: not completed, no headline, an unsupported figure, a line
    # over its cap, a line that looks cut.
    ids["pending"] = _item(m1, "Payment of $51 to Acme", headline="Acme paid $51",
                           status="pending")
    ids["no_headline"] = _item(m1, "Payment of $52 to Acme")
    ids["blank_headline"] = _item(m1, "Payment of $53 to Acme", headline="  ")
    ids["unsupported"] = _item(m1, "Payment of $54.25 to Acme", headline="Acme paid $54")
    ids["cut_headline"] = _item(m1, "Payment to Acme for goods", headline="h" * 80)
    ids["cut_why"] = _item(m1, "Payment to Acme for services", headline="Acme paid",
                           why="w" * 280)
    for n in range(10):
        meeting = m1 if n < 5 else m2
        ids["dollar"].append(_item(
            meeting, f"Payment to Vendor {n}", description=f"In the amount of ${n + 100}.00.",
            headline=f"Vendor {n} paid ${n + 100}", why="Pays for goods received."))
        if n < 9:
            ids["plain"].append(_item(
                meeting, f"Appointment of Member {n}", headline=f"Member {n} appointed",
                why="Fills a seat."))
    return ids


class TestTheControls:
    def test_eight_with_a_dollar_sign_then_seven_without(self, city):
        ids = _seed_for_controls(city)
        doc = _gs().capture(
            _doc([_case("c", ["abandoned"], dates=(D1, D2))], controls_take=15), CITY_SLUG)
        assert _ids(doc["cases"][0]) == [ids["case"]]
        assert _ids(doc["controls"]) == ids["dollar"][:8] + ids["plain"][:7]
        assert _gs().capture_lines(doc)[-1] == "captured controls: 15 item(s)"

    def test_none_that_a_case_took_and_none_that_fails_a_computed_check(self, city):
        ids = _seed_for_controls(city)
        doc = _gs().capture(
            _doc([_case("c", ["abandoned"], dates=(D1, D2))], controls_take=15), CITY_SLUG)
        controls = set(_ids(doc["controls"]))
        for name in ("case", "pending", "no_headline", "blank_headline", "unsupported",
                     "cut_headline", "cut_why"):
            assert ids[name] not in controls, name
        gs = _gs()
        for item in doc["controls"]["items"]:
            old = item["old"]
            assert old["processing_status"] == "completed"
            failed = gs.check_text(None, old["headline"], old["why_it_matters"], item)
            # The rule names three checks; a why on a title-only item (the
            # appointments here have no description) does not bar a control.
            assert set(failed) <= {"why_on_title_only"}
        assert gs.CONTROL_CHECKS == ("unsupported_dollar_figure", "over_length", "truncated")

    def test_an_item_no_case_took_can_be_a_control(self, city):
        ids = _seed_for_controls(city)
        doc = _gs().capture(
            _doc([_case("c", ["zeppelin"], dates=(D1, D2))], controls_take=15), CITY_SLUG)
        assert _ids(doc["controls"]) == [ids["case"]] + ids["dollar"][:7] + ids["plain"][:7]

    def test_the_dollar_sign_may_be_in_the_title_or_the_description(self, city):
        m1 = _meeting(city, D1)
        in_title = _item(m1, "Payment of $7 to Acme", headline="Acme paid $7")
        in_description = _item(m1, "Payment to Acme", description="In the amount of $8.",
                               headline="Acme paid $8")
        plain = _item(m1, "Appointment of a member", headline="Member appointed")
        doc = _gs().capture(_doc([_case("c", ["zeppelin"])], controls_take=3), CITY_SLUG)
        assert _ids(doc["controls"]) == [in_title, in_description, plain]

    def test_the_controls_come_from_the_cases_dates_only(self, city):
        _item(_meeting(city, D3), "Payment of $7 to Acme", headline="Acme paid $7")
        on_date = _item(_meeting(city, D2), "Payment of $8 to Acme", headline="Acme paid $8")
        doc = _gs().capture(
            _doc([_case("a", ["zeppelin"]), _case("b", ["zeppelin"], dates=(D2,))],
                 controls_take=15), CITY_SLUG)
        assert _ids(doc["controls"]) == [on_date]

    def test_a_smaller_take_is_split_the_same_way(self, city):
        ids = _seed_for_controls(city)
        doc = _gs().capture(
            _doc([_case("c", ["abandoned"], dates=(D1, D2))], controls_take=5), CITY_SLUG)
        assert _ids(doc["controls"]) == ids["dollar"][:3] + ids["plain"][:2]


class TestRefusals:
    def test_a_set_that_holds_items_is_refused_unless_told_to_recapture(self, city):
        m1 = _meeting(city, D1)
        first = _item(m1, "Abandoned vehicle on Oak")
        gs = _gs()
        filled = gs.capture(_doc([_case("c", ["abandoned"])]), CITY_SLUG)
        with db_cursor() as cur:
            cur.execute("DELETE FROM agenda_items WHERE id = %s", (first,))
        second = _item(m1, "Abandoned vehicle on Pine")
        with pytest.raises(ValueError, match="--recapture"):
            gs.capture(filled, CITY_SLUG)
        again = gs.capture(filled, CITY_SLUG, recapture=True)
        assert _ids(again["cases"][0]) == [second]
        assert _ids(filled["cases"][0]) == [first]

    def test_a_set_that_holds_only_controls_is_refused_too(self, city):
        _item(_meeting(city, D1), "Appointment of a member", headline="Member appointed")
        gs = _gs()
        filled = gs.capture(_doc([_case("c", ["zeppelin"])], controls_take=2), CITY_SLUG)
        assert len(filled["controls"]["items"]) == 1
        with pytest.raises(ValueError, match="--recapture"):
            gs.capture(filled, CITY_SLUG)

    def test_an_unknown_city_is_refused(self):
        with pytest.raises(ValueError, match=PREFIX + "nowhere"):
            _gs().capture(_doc([_case("c", ["abandoned"])]), PREFIX + "nowhere")


class TestTheCaptureCommand:
    def _file(self, tmp_path, doc) -> pathlib.Path:
        path = tmp_path / "cases.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def test_it_fills_the_file_in_place_and_prints_what_it_found(self, city, tmp_path, capsys):
        m1 = _meeting(city, D1)
        a = _item(m1, "Demolition at 12 Elm", headline="Abandoned structure to come down")
        b = _item(m1, "Appointment of a member", headline="Member appointed")
        path = self._file(tmp_path, _doc(
            [_case("c", ["abandoned"]), _case("lost", ["zeppelin"])], controls_take=2))
        assert _script().main(["capture", "--city", CITY_SLUG, "--cases", str(path)]) == 0
        assert capsys.readouterr().out.splitlines() == [
            "captured c: 1 item(s)", "not found lost", "captured controls: 1 item(s)",
            "golden summaries: 2 cases, 1 with captured items, 1 items, 1 controls"]
        written = _gs().load_cases(path)
        assert _ids(written["cases"][0]) == [a]
        assert _ids(written["controls"]) == [b]

    def test_it_refuses_a_filled_file_with_exit_2_and_leaves_it(self, city, tmp_path, capsys):
        _item(_meeting(city, D1), "Abandoned vehicle on Oak")
        path = self._file(tmp_path, _doc([_case("c", ["abandoned"])]))
        argv = ["capture", "--city", CITY_SLUG, "--cases", str(path)]
        assert _script().main(argv) == 0
        before = path.read_text(encoding="utf-8")
        capsys.readouterr()
        assert _script().main(argv) == 2
        assert "--recapture" in capsys.readouterr().err
        assert path.read_text(encoding="utf-8") == before
        assert _script().main(argv + ["--recapture"]) == 0

    def test_an_unknown_city_exits_2_and_leaves_the_file(self, tmp_path, capsys):
        path = self._file(tmp_path, _doc([_case("c", ["abandoned"])]))
        before = path.read_text(encoding="utf-8")
        code = _script().main(["capture", "--city", PREFIX + "nowhere", "--cases", str(path)])
        assert code == 2
        assert PREFIX + "nowhere" in capsys.readouterr().err
        assert path.read_text(encoding="utf-8") == before

    def test_it_writes_nothing_to_the_database(self, city, tmp_path):
        item_id = _item(_meeting(city, D1), "Abandoned vehicle on Oak",
                        headline="Abandoned vehicle to be towed")
        with db_cursor() as cur:
            cur.execute("SELECT xmin::text AS x FROM agenda_items WHERE id = %s", (item_id,))
            before = cur.fetchone()["x"]
        path = self._file(tmp_path, _doc([_case("c", ["abandoned"])], controls_take=1))
        assert _script().main(["capture", "--city", CITY_SLUG, "--cases", str(path)]) == 0
        with db_cursor() as cur:
            cur.execute("SELECT xmin::text AS x FROM agenda_items WHERE id = %s", (item_id,))
            assert cur.fetchone()["x"] == before
