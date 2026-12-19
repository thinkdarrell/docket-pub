"""The golden set of item summaries and its command (plan
`item-summaries-say-only-the-text`, M5).

`tests/fixtures/golden_summaries/cases.json` holds the faulty lines the
comparison document quotes; `docket.services.golden_summaries` checks it
and compares old lines with new; `scripts/golden_summaries.py` is the
command line. These tests need no database and make no model call: both
stage modules' clients are stubbed and their `cache_get` and `cache_put`
raise if called. The service and the script are imported inside each test,
so the file collects before they exist. The item texts used here are
invented and live in this file, not in the checked-in set, whose items only
the operator's capture fills.
"""

from __future__ import annotations

import copy
import datetime
import functools
import importlib.util
import json
import pathlib
import re
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "golden_summaries.py"
CASES = ROOT / "tests" / "fixtures" / "golden_summaries" / "cases.json"
DOCUMENT = (ROOT / "docs" / "research" / "2026-12-18-summary-comparison"
            / "birmingham-summary-comparison.md")
HAIKU = "claude-haiku-4-5-20251001"
# 100 input tokens and 50 output tokens of the item model, per call.
CALL_COST = 100 * 1.00 / 1_000_000 + 50 * 5.00 / 1_000_000

CASE_TYPES = {"unsupported_detail", "stage_misstated", "wrong_amount",
              "amount_role", "wrong_party"}


def _gs():
    from docket.services import golden_summaries
    return golden_summaries


@functools.lru_cache(maxsize=1)
def _script():
    spec = importlib.util.spec_from_file_location("golden_summaries_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _checked_in() -> dict:
    return json.loads(CASES.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# The checked-in file
# ---------------------------------------------------------------------------

class TestTheCheckedInSet:
    def test_loads_and_holds_twenty_five_cases(self):
        doc = _gs().load_cases(CASES)
        assert doc["version"] == 1
        assert doc["source"] == str(DOCUMENT.relative_to(ROOT))
        assert len(doc["cases"]) == 25
        ids = [c["id"] for c in doc["cases"]]
        assert len(set(ids)) == 25
        assert {c["failure_type"] for c in doc["cases"]} <= CASE_TYPES
        assert tuple(sorted(CASE_TYPES)) == tuple(sorted(_gs().CASE_TYPES))

    def test_holds_at_most_forty_nine_case_items_and_fifteen_controls(self):
        doc = _gs().load_cases(CASES)
        assert sum(c["take"] for c in doc["cases"]) == 49
        assert doc["controls"]["take"] == 15

    def test_every_case_searches_graded_dates(self):
        agenda = {"2026-11-17", "2026-11-24", "2026-12-01", "2026-12-08", "2026-12-15"}
        minutes = {"2026-09-01", "2026-09-08", "2026-09-15", "2026-09-22", "2026-09-29"}
        for case in _gs().load_cases(CASES)["cases"]:
            allowed = {"agenda": agenda, "minutes": minutes,
                       "production": agenda | minutes}[case["test"]]
            assert set(case["dates"]) <= allowed, case["id"]

    @pytest.mark.parametrize("case", _checked_in()["cases"], ids=lambda c: c["id"])
    def test_every_quoted_line_fails_its_own_check(self, case):
        """A check that could not detect the documented fault fails here."""
        assert _gs().check_text(case, case["quoted"], None) == [case["failure_type"]]

    @pytest.mark.parametrize(
        "case", [c for c in _checked_in()["cases"] if c["test"] != "production"],
        ids=lambda c: c["id"])
    def test_every_quoted_line_is_in_the_comparison_document(self, case):
        text = " ".join(DOCUMENT.read_text(encoding="utf-8").split())
        assert case["quoted"] in text

    def test_check_command_prints_the_size_of_the_set(self, capsys):
        assert _script().main(["check"]) == 0
        captured = _gs().load_cases(CASES)
        with_items = sum(1 for c in captured["cases"] if c["items"])
        items = sum(len(c["items"]) for c in captured["cases"])
        assert capsys.readouterr().out == (
            f"golden summaries: 25 cases, {with_items} with captured items, "
            f"{items} items, {len(captured['controls']['items'])} controls\n")


# ---------------------------------------------------------------------------
# A file out of shape
# ---------------------------------------------------------------------------

def _case(**kw) -> dict:
    case = {
        "id": "t-park", "test": "agenda", "dates": ["2026-03-03"],
        "find": ["park"], "take": 1, "failure_type": "amount_role",
        "quoted": "Acme agreement grows by $1.3M for park work",
        "said": "The item adds $300,000; $1.3M is the total.",
        "forbid": ["grows by $1.3M"], "require_any": ["$300,000"], "items": [],
    }
    case.update(kw)
    return case


def _doc(cases=None, controls=None) -> dict:
    return {"version": 1, "source": "a/document.md",
            "cases": [_case()] if cases is None else cases,
            "controls": {"take": 15, "items": controls or []}}


def _write(tmp_path, doc) -> pathlib.Path:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


class TestAFileOutOfShapeIsRefused:
    def _refused(self, tmp_path, doc) -> str:
        with pytest.raises(ValueError) as e:
            _gs().load_cases(_write(tmp_path, doc))
        return str(e.value)

    def test_a_sound_file_loads(self, tmp_path):
        assert _gs().load_cases(_write(tmp_path, _doc()))["cases"][0]["id"] == "t-park"

    @pytest.mark.parametrize("field", [
        "test", "dates", "find", "take", "failure_type", "quoted", "said",
        "forbid", "require_any", "items"])
    def test_a_missing_field_names_the_case_and_the_field(self, tmp_path, field):
        case = _case()
        del case[field]
        message = self._refused(tmp_path, _doc([case]))
        assert "'t-park'" in message and field in message

    def test_a_missing_id_names_the_case_by_its_place(self, tmp_path):
        case = _case()
        del case["id"]
        assert "case 2 lacks id" in self._refused(tmp_path, _doc([_case(id="first"), case]))

    def test_an_unknown_failure_type_names_the_case(self, tmp_path):
        message = self._refused(tmp_path, _doc([_case(failure_type="no_headline")]))
        assert "'t-park'" in message and "'no_headline'" in message

    def test_a_computed_type_is_not_a_case_type(self, tmp_path):
        message = self._refused(tmp_path, _doc([_case(failure_type="truncated")]))
        assert "'t-park'" in message

    def test_a_duplicate_id_names_the_case(self, tmp_path):
        message = self._refused(tmp_path, _doc([_case(), _case()]))
        assert "'t-park'" in message and "duplicate" in message

    @pytest.mark.parametrize("kw", [
        {"test": "video"}, {"dates": []}, {"dates": ["Dec 8"]}, {"find": []},
        {"find": [""]}, {"take": 0}, {"take": "1"}, {"take": True}, {"quoted": " "},
        {"said": ""}, {"forbid": "abandoned"}, {"forbid": [], "require_any": []},
        {"items": None}])
    def test_a_field_of_the_wrong_shape_names_the_case(self, tmp_path, kw):
        assert "'t-park'" in self._refused(tmp_path, _doc([_case(**kw)]))

    def test_a_captured_item_out_of_shape_names_the_case(self, tmp_path):
        item = _item(1, "Park work", "No figure here.")
        del item["old"]["headline"]
        message = self._refused(tmp_path, _doc([_case(items=[item])]))
        assert "'t-park'" in message and "headline" in message

    @pytest.mark.parametrize("change", [
        lambda d: d.pop("controls"), lambda d: d.pop("source"),
        lambda d: d.update(version=2), lambda d: d.update(cases={}),
        lambda d: d["controls"].pop("take"), lambda d: d["controls"].update(items={})])
    def test_the_file_itself_out_of_shape_is_refused(self, tmp_path, change):
        doc = _doc()
        change(doc)
        self._refused(tmp_path, doc)

    def test_the_check_command_exits_2_with_the_message(self, tmp_path, capsys):
        path = _write(tmp_path, _doc([_case(), _case()]))
        assert _script().main(["check", "--cases", str(path)]) == 2
        assert "duplicate" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def _item(item_id, title, description, *, headline=None, why=None, amount=None,
          date="2026-03-03", status="completed") -> dict:
    return {
        "item_id": item_id, "meeting_date": date, "city_name": "Testville",
        "title": title, "description": description, "sponsor": None,
        "dollars_amount": amount, "topic": None, "is_consent": False,
        "policy_badge_slugs": [],
        "old": {"headline": headline, "why_it_matters": why, "ai_rewrite_version": 4,
                "ai_rewrite_voice": "completed", "processing_status": status},
    }


PARK_TITLE = "A Resolution amending the agreement with Acme Industries for park work"
PARK_DESC = ("Amending the agreement to an amount not to exceed $1,314,000.00, "
             "an increase of $300,000. (Submitted by the Mayor)")


class TestCheckText:
    def test_a_forbidden_phrase_fails_the_case_ignoring_case(self):
        case = _case(forbid=["Sole-Source"], require_any=[])
        assert _gs().check_text(case, "SOLE-SOURCE purchase of uniforms", None) == ["amount_role"]
        assert _gs().check_text(case, "Purchase of uniforms", "From a sole-source vendor.") \
            == ["amount_role"]
        assert _gs().check_text(case, "Purchase of uniforms", "Officers get new uniforms.") == []

    def test_require_any_fails_when_none_of_its_phrases_occurs(self):
        case = _case(forbid=[], require_any=["apply", "Request"])
        assert _gs().check_text(case, "City wins a federal grant", None) == ["amount_role"]
        assert _gs().check_text(case, "City to APPLY for a federal grant", None) == []
        assert _gs().check_text(case, "Grant", "A request for federal money.") == []

    def test_an_empty_require_any_requires_nothing(self):
        assert _gs().check_text(_case(forbid=["boost"], require_any=[]), "Park work", None) == []

    def test_no_text_fails_no_case_type(self):
        case = _case(forbid=[], require_any=["apply"])
        assert _gs().check_text(case, None, None) == []
        assert _gs().check_text(case, "  ", "") == []

    def test_without_an_item_nothing_is_computed(self):
        assert _gs().check_text(None, "Costs $999 " + "x" * 200, None) == []

    def test_an_unsupported_figure_is_computed_with_no_tolerance(self):
        item = _item(1, PARK_TITLE, PARK_DESC)
        gs = _gs()
        assert gs.check_text(None, "Agreement grows by $1.3M", None, item) \
            == ["unsupported_dollar_figure"]
        assert gs.check_text(None, "Agreement rises $300,000", "Up to $1,314,000.", item) == []
        assert gs.check_text(None, "Agreement rises $300,000", "Up to $1,314,001.", item) \
            == ["unsupported_dollar_figure"]

    def test_over_length_is_a_headline_over_80_or_a_why_over_280(self):
        item = _item(1, PARK_TITLE, PARK_DESC)
        gs = _gs()
        assert gs.check_text(None, "h" * 81, None, item) == ["over_length"]
        assert gs.check_text(None, "A whole headline", "w" * 281, item) == ["over_length"]
        assert "over_length" not in gs.check_text(None, "h" * 80, "w" * 280, item)

    @pytest.mark.parametrize("headline, why, cut", [
        ("h" * 79, None, True),
        ("h" * 80, None, True),
        ("h" * 78, None, False),
        ("h" * 79 + ".", None, False),
        ("h" * 78 + "?", None, False),
        ("h" * 79 + ")", None, False),
        ("h" * 78 + '"', None, False),
        ("h" * 79 + "\u201d", None, False),
        ("A whole headline", "w" * 279, True),
        ("A whole headline", "w" * 280, True),
        ("A whole headline", "w" * 278, False),
        ("A whole headline", "w" * 279 + ".", False),
        ("A whole headline", "w" * 278 + "!", False),
        ("A whole headline", "w" * 279 + "]", False),
        ("A whole headline", None, False),
    ])
    def test_truncated_is_a_line_at_its_cap_that_does_not_end_whole(self, headline, why, cut):
        item = _item(1, PARK_TITLE, PARK_DESC)
        assert ("truncated" in _gs().check_text(None, headline, why, item)) is cut

    def test_a_why_on_a_title_only_item_is_computed(self):
        gs = _gs()
        short = _item(1, "Approval of the minutes of the last meeting", None)
        assert gs.check_text(None, "Minutes approved", "Keeps the record.", short) \
            == ["why_on_title_only"]
        assert gs.check_text(None, "Minutes approved", None, short) == []
        long_title = _item(2, "T" * 100, None)
        assert gs.check_text(None, "A long caption", "Keeps the record.", long_title) == []
        described = _item(3, "Approval of the minutes", "The minutes of March 3.")
        assert gs.check_text(None, "Minutes approved", "Keeps the record.", described) == []

    def test_a_title_only_why_is_not_read_for_figures_and_its_headline_is(self):
        gs = _gs()
        short = _item(1, "Approval of the minutes of the last meeting", None)
        assert gs.check_text(None, "Minutes approved", "Saves $500.", short) \
            == ["why_on_title_only"]
        assert gs.check_text(None, "Minutes approved for $500", None, short) \
            == ["unsupported_dollar_figure"]

    def test_the_case_type_comes_before_the_computed_ones(self):
        item = _item(1, PARK_TITLE, PARK_DESC)
        case = _case()
        assert _gs().check_text(case, case["quoted"], None, item) \
            == ["amount_role", "unsupported_dollar_figure"]

    def test_the_caps_are_the_schema_s(self):
        from docket.ai.rewrite_schema import ItemRewrite
        gs = _gs()
        caps = {name: next(m.max_length for m in ItemRewrite.model_fields[name].metadata
                           if hasattr(m, "max_length"))
                for name in ("headline", "why_it_matters")}
        assert caps == {"headline": gs.HEADLINE_MAX, "why_it_matters": gs.WHY_MAX}

    def test_an_item_view_is_what_the_stages_read(self):
        from decimal import Decimal
        view = _gs().item_view(_item(7, PARK_TITLE, PARK_DESC, amount="1314000.00"))
        assert (view.id, view.city_name, view.title, view.description) \
            == (7, "Testville", PARK_TITLE, PARK_DESC)
        assert view.dollars_amount == Decimal("1314000.00")
        assert f"{view.dollars_amount}" == "1314000.00"
        assert view.meeting_date == datetime.date(2026, 3, 3)
        assert view.raw_text is None
        assert _gs().item_view(_item(8, "T", None)).dollars_amount is None
        other = _gs().item_view(_item(9, "T", None), meeting_date=datetime.date(2030, 1, 1))
        assert other.meeting_date == datetime.date(2030, 1, 1)


# ---------------------------------------------------------------------------
# The stubbed model
# ---------------------------------------------------------------------------

FACTS = {
    "funding_source": "general_fund", "counterparty": "Acme Industries",
    "procurement_method": "unknown", "location": None,
    "action_type": "contract_award", "next_steps": {},
    "parcels_affected": None, "acres_affected": None,
}


def _answer(**kw) -> dict:
    answer = {
        "is_substantive": True,
        "headline": "Acme agreement rises $300,000, up to $1,314,000",
        "why_it_matters": "Park work under the agreement can go on.",
        "significance_rationale": "A large agreement.", "significance_score": 6,
        "consent_placement_rationale": "Routine amendment.", "consent_placement_score": 3,
        "suggested_badge_slugs": [], "confidence": "high",
    }
    answer.update(kw)
    return answer


PROCEDURAL = _answer(is_substantive=False, headline=None, why_it_matters=None,
                     significance_score=None, consent_placement_score=None)
UNSUPPORTED = _answer(headline="Acme agreement grows by $1.3M for park work")
NO_SCORES = _answer(significance_score=None)
PLAIN = _answer(headline="Acme agreement amended for park work")


def _response(tool: str, payload: dict) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.name = tool
    block.input = payload
    response = MagicMock()
    response.model = HAIKU
    response.content = [block]
    response.usage.input_tokens = 100
    response.usage.output_tokens = 50
    response.usage.cache_creation_input_tokens = 0
    response.usage.cache_read_input_tokens = 0
    return response


def _title_of(kwargs) -> str:
    message = kwargs["messages"][0]["content"]
    return re.search(r"^Title: (.*)$", message, re.MULTILINE).group(1)


@contextmanager
def _stubbed(script: dict, facts: dict | None = None):
    """Stub both stages. `script` maps an item's title to the Stage 2
    answers it gets, in order; an answer that is an exception is raised.
    `facts` maps a title to its Stage 1 answer (default ``FACTS``). The
    response cache raises if either stage touches it, and the block fails
    on leaving if it was touched (both stages swallow an error raised by
    `cache_put`). Yields the two client mocks as (stage1, stage2)."""
    left = {title: list(answers) for title, answers in script.items()}
    touches = []

    def touched(*args, **kwargs):
        touches.append(args)
        raise AssertionError("the response cache was touched")

    def stage1(**kwargs):
        answer = (facts or {}).get(_title_of(kwargs), FACTS)
        if isinstance(answer, Exception):
            raise answer
        return _response("submit_extracted_facts", answer)

    def stage2(**kwargs):
        answer = left[_title_of(kwargs)].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return _response("submit_item_rewrite", answer)

    with patch("docket.ai.extraction.anthropic_client") as c1, \
         patch("docket.ai.rewrite.anthropic_client") as c2, \
         patch("docket.ai.extraction.cache_get", side_effect=touched), \
         patch("docket.ai.extraction.cache_put", side_effect=touched), \
         patch("docket.ai.rewrite.cache_get", side_effect=touched), \
         patch("docket.ai.rewrite.cache_put", side_effect=touched):
        c1.messages.create.side_effect = stage1
        c2.messages.create.side_effect = stage2
        yield c1, c2
    assert not touches, "the response cache was touched"


def _api_error():
    import anthropic
    import httpx
    return anthropic.APIConnectionError(
        request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))


class TestUseCacheFalse:
    def _view(self):
        return _gs().item_view(_item(1, PARK_TITLE, PARK_DESC))

    def test_stage_1_neither_reads_nor_writes_the_cache(self):
        from docket.ai.extraction import extract_facts_for_item
        with _stubbed({}) as (c1, _c2):
            facts, model = extract_facts_for_item(self._view(), use_cache=False)
        assert facts.counterparty == "Acme Industries" and model == HAIKU
        assert c1.messages.create.call_count == 1

    def test_stage_2_neither_reads_nor_writes_the_cache(self):
        from docket.ai.extraction_schema import StructuredFacts
        from docket.ai.rewrite import rewrite_item
        with _stubbed({PARK_TITLE: [_answer()]}) as (_c1, c2):
            rewrite, model = rewrite_item(
                self._view(), StructuredFacts.model_validate(FACTS), [], use_cache=False)
        assert rewrite.headline == _answer()["headline"] and model == HAIKU
        assert c2.messages.create.call_count == 1

    def test_stage_1_reads_and_writes_the_cache_by_default(self):
        from docket.ai.extraction import extract_facts_for_item
        with patch("docket.ai.extraction.anthropic_client") as client, \
             patch("docket.ai.extraction.cache_get", return_value=None) as get, \
             patch("docket.ai.extraction.cache_put") as put:
            client.messages.create.return_value = _response("submit_extracted_facts", FACTS)
            extract_facts_for_item(self._view())
        assert get.call_count == 1 and put.call_count == 1

    def test_stage_2_reads_and_writes_the_cache_by_default(self):
        from docket.ai.extraction_schema import StructuredFacts
        from docket.ai.rewrite import rewrite_item
        with patch("docket.ai.rewrite.anthropic_client") as client, \
             patch("docket.ai.rewrite.cache_get", return_value=None) as get, \
             patch("docket.ai.rewrite.cache_put") as put:
            client.messages.create.return_value = _response("submit_item_rewrite", _answer())
            rewrite_item(self._view(), StructuredFacts.model_validate(FACTS), [])
        assert get.call_count == 1 and put.call_count == 1

    def test_stage_2_returns_a_cached_answer_by_default(self):
        from docket.ai.extraction_schema import StructuredFacts
        from docket.ai.rewrite import rewrite_item
        cached = {"response": _answer(headline="A cached headline of some length"),
                  "model": HAIKU}
        with patch("docket.ai.rewrite.anthropic_client") as client, \
             patch("docket.ai.rewrite.cache_get", return_value=cached), \
             patch("docket.ai.rewrite.cache_put"):
            rewrite, _ = rewrite_item(self._view(), StructuredFacts.model_validate(FACTS), [])
        assert rewrite.headline == "A cached headline of some length"
        assert client.messages.create.call_count == 0


class TestRunItem:
    def test_an_answer_accepted_at_once_takes_two_calls(self):
        item = _item(1, PARK_TITLE, PARK_DESC)
        with _stubbed({PARK_TITLE: [_answer()]},
                      facts={PARK_TITLE: dict(FACTS, procurement_method="sole_source")}):
            new = _gs().run_item(item)
        assert new["headline"] == "Acme agreement rises $300,000, up to $1,314,000"
        assert new["why_it_matters"] == "Park work under the agreement can go on."
        assert new["is_substantive"] is True
        assert new["text_fallback"] is None
        assert new["procurement_method"] == "sole_source"
        assert new["voice"] == "completed"
        assert new["calls"] == 2
        assert new["cost_usd"] == pytest.approx(2 * CALL_COST)
        assert new["error"] is None and new["call_failed"] is None
        assert _gs().outcome(new) == "headline"

    def test_a_retried_item_takes_three_calls(self):
        item = _item(1, PARK_TITLE, PARK_DESC)
        with _stubbed({PARK_TITLE: [UNSUPPORTED, _answer()]}) as (_c1, c2):
            new = _gs().run_item(item)
        assert new["calls"] == 3
        assert new["cost_usd"] == pytest.approx(3 * CALL_COST)
        assert new["headline"] == _answer()["headline"]
        retry = c2.messages.create.call_args_list[1].kwargs["messages"][0]["content"]
        assert "headline carries $1.3M" in retry

    def test_two_refused_answers_are_the_fallback(self):
        item = _item(1, PARK_TITLE, PARK_DESC)
        with _stubbed({PARK_TITLE: [UNSUPPORTED, UNSUPPORTED]}):
            new = _gs().run_item(item)
        assert new["headline"] is None and new["is_substantive"] is True
        assert "$1.3M" in new["text_fallback"]
        assert new["calls"] == 3
        assert _gs().outcome(new) == "text_fallback"

    def test_a_procedural_answer(self):
        with _stubbed({PARK_TITLE: [PROCEDURAL]}):
            new = _gs().run_item(_item(1, PARK_TITLE, PARK_DESC))
        assert new["is_substantive"] is False and new["calls"] == 2
        assert _gs().outcome(new) == "marked_procedural"

    def test_a_permanent_error_is_recorded_with_its_text(self):
        with _stubbed({PARK_TITLE: [NO_SCORES, NO_SCORES]}):
            new = _gs().run_item(_item(41, PARK_TITLE, PARK_DESC))
        assert "item 41" in new["error"]
        assert new["headline"] is None and new["calls"] == 3
        assert new["procurement_method"] == "unknown"
        assert _gs().outcome(new) == "model_error"

    def test_a_stage_1_permanent_error_is_recorded(self):
        with _stubbed({}, facts={PARK_TITLE: {"action_type": 5}}):
            new = _gs().run_item(_item(1, PARK_TITLE, PARK_DESC))
        assert new["error"] and new["calls"] == 1 and new["procurement_method"] is None
        assert _gs().outcome(new) == "model_error"

    def test_an_api_error_is_a_failed_call_and_not_a_model_error(self):
        with _stubbed({PARK_TITLE: [_api_error()]}):
            new = _gs().run_item(_item(1, PARK_TITLE, PARK_DESC))
        assert new["error"] is None
        assert new["call_failed"].startswith("APIConnectionError")
        assert new["calls"] == 1
        assert _gs().outcome(new) == "call_failed"

    def test_the_item_s_badge_slugs_and_city_reach_stage_2(self):
        item = _item(1, PARK_TITLE, PARK_DESC, amount="1314000.00")
        item["policy_badge_slugs"] = ["housing", "transit"]
        with _stubbed({PARK_TITLE: [_answer()]}) as (c1, c2):
            _gs().run_item(item)
        message = c2.messages.create.call_args.kwargs["messages"][0]["content"]
        assert "City: Testville" in message
        assert "Available policy badge slugs: housing, transit" in message
        assert "Dollar amount: 1314000.00" in message
        first = c1.messages.create.call_args.kwargs["messages"][0]["content"]
        assert "Dollar amount: $1,314,000.00" in first

    def test_a_past_item_gets_the_completed_prompt_and_as_upcoming_the_forward_one(self):
        from docket.ai.rewrite import SYSTEM_PROMPT, SYSTEM_PROMPT_UPCOMING
        item = _item(1, PARK_TITLE, PARK_DESC, date="2020-01-07")
        with _stubbed({PARK_TITLE: [_answer(), _answer()]}) as (_c1, c2):
            past = _gs().run_item(item)
            forward = _gs().run_item(item, as_upcoming=True)
        sent = [c.kwargs["system"][0]["text"] for c in c2.messages.create.call_args_list]
        assert sent == [SYSTEM_PROMPT, SYSTEM_PROMPT_UPCOMING]
        assert (past["voice"], forward["voice"]) == ("completed", "upcoming")

    def test_an_unpriced_model_costs_nothing_and_is_named(self):
        with _stubbed({PARK_TITLE: [_answer()]}) as (c1, _c2):
            inner = c1.messages.create.side_effect

            def other_model(**kwargs):
                response = inner(**kwargs)
                response.model = "a-model-with-no-price"
                return response
            c1.messages.create.side_effect = other_model
            new = _gs().run_item(_item(1, PARK_TITLE, PARK_DESC))
        assert new["unpriced"] == ["a-model-with-no-price"]
        assert new["cost_usd"] == pytest.approx(CALL_COST)
        assert new["calls"] == 2


# ---------------------------------------------------------------------------
# The comparison, through the command
# ---------------------------------------------------------------------------

# Seven invented items: five of two cases, two controls.
T_FIXED = "A Resolution amending the agreement with Acme Industries for park work"
T_FALLBACK = "A Resolution amending the agreement with Bolt Brothers for park work"
T_ERROR = "A Resolution amending the agreement with Cobalt Company for park work"
T_PROCEDURAL = "A Resolution amending the agreement with Delta Drainage for park work"
T_STILL = "A Resolution authorizing the Mayor to apply for a grant for Elm Park"
T_CONTROL_LOST = "A Resolution approving payment to Fern Supply for mulch"
T_CONTROL_PROCEDURAL = "A Resolution approving payment to Gable Glass for windows"

OLD_PARK = "Acme agreement grows by $1.3M for park work"
OLD_GRANT = "City wins a grant for Elm Park"
CONTROL_DESC = "Payment of $4,200.50 for goods received. (Submitted by the Mayor)"


def _compare_doc() -> dict:
    park = _case(take=4, items=[
        _item(101, T_FIXED, PARK_DESC, headline=OLD_PARK, why="Park work goes on."),
        _item(102, T_FALLBACK, PARK_DESC, headline=OLD_PARK, why="Park work goes on."),
        _item(103, T_ERROR, PARK_DESC, headline=OLD_PARK, why="Park work goes on."),
        _item(104, T_PROCEDURAL, PARK_DESC, headline=OLD_PARK, why="Park work goes on."),
    ])
    grant = _case(id="t-grant", failure_type="stage_misstated", find=["grant"],
                  quoted=OLD_GRANT, said="The item only authorizes applying.",
                  forbid=["wins"], require_any=["apply"], items=[
                      _item(105, T_STILL, "Authorizing an application. (Submitted by the Mayor)",
                            headline=OLD_GRANT, why="Elm Park gets money."),
                  ])
    controls = [
        _item(201, T_CONTROL_LOST, CONTROL_DESC, headline="Fern Supply paid $4,200.50 for mulch",
              why="Pays for goods received."),
        _item(202, T_CONTROL_PROCEDURAL, CONTROL_DESC,
              headline="Gable Glass paid $4,200.50 for windows", why="Pays for goods received."),
    ]
    return _doc([park, grant], controls)


def _compare_script() -> dict:
    return {
        T_FIXED: [_answer()],
        T_FALLBACK: [UNSUPPORTED, UNSUPPORTED],
        T_ERROR: [NO_SCORES, NO_SCORES],
        T_PROCEDURAL: [PROCEDURAL],
        T_STILL: [_answer(headline="City wins a $9 grant for Elm Park"),
                  _answer(headline="City wins a grant for Elm Park",
                          why_it_matters="Elm Park gets money.")],
        T_CONTROL_LOST: [_answer(headline="Fern Supply paid for mulch",
                                 why_it_matters="Pays for goods received.")],
        T_CONTROL_PROCEDURAL: [PROCEDURAL],
    }


def _run_compare(tmp_path, argv_extra=(), script=None, doc=None):
    path = _write(tmp_path, _compare_doc() if doc is None else doc)
    out = tmp_path / "report.md"
    with _stubbed(_compare_script() if script is None else script) as clients:
        code = _script().main(
            ["compare", "--cases", str(path), "--out", str(out), *argv_extra])
    return code, out, clients


class TestCompare:
    def test_the_counts_are_exactly_those_of_the_stubbed_answers(self, tmp_path, capsys):
        code, out, _clients = _run_compare(tmp_path, ["--limit", "70"])
        assert code == 0
        gs = _gs()
        with _stubbed(_compare_script()):
            results = gs.compare(gs.load_cases(tmp_path / "cases.json"), limit=70)
        counts = gs.tally(results)
        assert (counts["items"], counts["case_items"], counts["control_items"]) == (7, 5, 2)
        assert counts["types"] == {
            "unsupported_detail": {"old": 0, "new": 0},
            "stage_misstated": {"old": 1, "new": 1},
            "wrong_amount": {"old": 0, "new": 0},
            "amount_role": {"old": 4, "new": 0},
            "wrong_party": {"old": 0, "new": 0},
            "unsupported_dollar_figure": {"old": 4, "new": 0},
            "over_length": {"old": 0, "new": 0},
            "truncated": {"old": 0, "new": 0},
            "why_on_title_only": {"old": 0, "new": 0},
        }
        assert counts["no_headline"] == {
            "text_fallback": 1, "marked_procedural": 1, "model_error": 1}
        assert counts["call_failed"] == 0
        assert counts["controls"] == {
            "became_procedural": 1, "text_fallback": 0, "model_error": 0, "lost_figure": 1,
            "unsupported_dollar_figure": 0, "over_length": 0, "truncated": 0,
            "why_on_title_only": 0}
        # 2 + 3 + 3 + 2 + 3 for the cases' items, 2 + 2 for the controls.
        assert counts["calls"] == 17
        assert counts["retried"] == 3
        assert counts["fell_back"] == 1
        assert counts["fell_back_share"] == pytest.approx(1 / 7)
        assert counts["cost_usd"] == pytest.approx(17 * CALL_COST)

        printed = capsys.readouterr().out
        assert "golden summaries: 7 items run (5 of cases, 2 controls)" in printed
        assert re.search(r"^  amount_role +4 +0$", printed, re.MULTILINE)
        assert re.search(r"^  stage_misstated +1 +1$", printed, re.MULTILINE)
        assert re.search(r"^  marked_procedural +1$", printed, re.MULTILINE)
        assert re.search(r"^  became_procedural +1$", printed, re.MULTILINE)
        assert re.search(r"^  lost_figure +1$", printed, re.MULTILINE)
        assert "model calls: 17" in printed
        assert "items that took a retry: 3" in printed
        assert "items that took the fallback: 1 of 7 (14%)" in printed
        assert f"cost: ${17 * CALL_COST:.4f}" in printed
        assert out.read_text(encoding="utf-8") == gs.render_report(
            gs.load_cases(tmp_path / "cases.json"), results)

    def test_a_fallback_and_a_model_error_do_not_stop_the_run(self, tmp_path):
        code, out, (c1, _c2) = _run_compare(tmp_path, ["--limit", "70"])
        assert code == 0
        assert c1.messages.create.call_count == 7
        report = out.read_text(encoding="utf-8")
        assert "### t-park: item 102, 2026-03-03" in report
        assert "- New headline: none (text_fallback: dollar figure $1.3M in headline" in report
        assert "- New headline: none (model_error: " in report
        assert "- New headline: none (marked_procedural: " in report
        assert "### control: item 202, 2026-03-03" in report

    def test_the_report_puts_old_beside_new_for_every_item(self, tmp_path):
        _code, out, _clients = _run_compare(tmp_path, ["--limit", "70"])
        report = out.read_text(encoding="utf-8")
        assert "Cases from `a/document.md`. 7 items run" in report
        assert "| amount_role | 4 | 0 |" in report
        assert "| text_fallback | 1 |" in report
        assert "| lost_figure | 1 |" in report
        block = report.split("### t-park: item 101, 2026-03-03")[1].split("###")[0]
        assert f'- The document quoted: "{OLD_PARK}". The item adds $300,000' in block
        assert f"- Title: {T_FIXED}" in block
        assert f"- Description: {PARK_DESC}" in block
        assert f"- Old headline: {OLD_PARK}" in block
        assert "- Old why it matters: Park work goes on." in block
        assert "- New headline: Acme agreement rises $300,000, up to $1,314,000" in block
        assert "- New why it matters: Park work under the agreement can go on." in block
        assert "- New procurement_method: unknown; voice: completed; model calls: 2" in block
        assert "- Old lines fail: amount_role, unsupported_dollar_figure" in block
        assert "- New lines fail: nothing" in block
        retried = report.split("### t-grant: item 105, 2026-03-03")[1].split("###")[0]
        assert "model calls: 3" in retried
        assert "- New lines fail: stage_misstated" in retried
        control = report.split("### control: item 201, 2026-03-03")[1].split("###")[0]
        assert "The document quoted" not in control
        assert "- Old headline: Fern Supply paid $4,200.50 for mulch" in control
        assert "- New headline: Fern Supply paid for mulch" in control

    def test_the_report_gives_stage_1_s_method(self, tmp_path):
        path = _write(tmp_path, _compare_doc())
        gs = _gs()
        with _stubbed(_compare_script(),
                      facts={T_FIXED: dict(FACTS, procurement_method="sole_source")}):
            results = gs.compare(gs.load_cases(path), limit=1)
        assert "- New procurement_method: sole_source; " in gs.render_report(
            gs.load_cases(path), results)

    def test_it_stops_at_the_limit(self, tmp_path, capsys):
        code, out, (c1, c2) = _run_compare(tmp_path, ["--limit", "2"])
        assert code == 0
        assert c1.messages.create.call_count == 2
        assert c2.messages.create.call_count == 3
        assert "golden summaries: 2 items run (2 of cases, 0 controls)" in capsys.readouterr().out
        report = out.read_text(encoding="utf-8")
        assert "item 102" in report and "item 103" not in report

    def test_items_run_in_file_order_cases_then_controls(self, tmp_path):
        gs = _gs()
        chosen = gs.select_items(gs.load_cases(_write(tmp_path, _compare_doc())), limit=70)
        assert [item["item_id"] for _case_, item in chosen] == [101, 102, 103, 104, 105, 201, 202]
        assert [c["id"] if c else None for c, _item_ in chosen] == [
            "t-park", "t-park", "t-park", "t-park", "t-grant", None, None]

    def test_one_case_alone(self, tmp_path, capsys):
        code, _out, (c1, _c2) = _run_compare(tmp_path, ["--limit", "70", "--case", "t-grant"])
        assert code == 0 and c1.messages.create.call_count == 1
        assert "golden summaries: 1 items run (1 of cases, 0 controls)" in capsys.readouterr().out

    def test_as_upcoming_sends_the_forward_prompt(self, tmp_path):
        from docket.ai.rewrite import SYSTEM_PROMPT_UPCOMING
        code, out, (_c1, c2) = _run_compare(
            tmp_path, ["--limit", "1", "--as-upcoming"])
        assert code == 0
        assert c2.messages.create.call_args.kwargs["system"][0]["text"] == SYSTEM_PROMPT_UPCOMING
        assert "voice: upcoming" in out.read_text(encoding="utf-8")

    def test_a_failed_call_is_recorded_exits_1_and_does_not_stop_the_run(self, tmp_path, capsys):
        script = dict(_compare_script(), **{T_FIXED: [_api_error()]})
        code, out, (c1, _c2) = _run_compare(tmp_path, ["--limit", "70"], script=script)
        assert code == 1
        assert c1.messages.create.call_count == 7
        assert "items whose model call failed: 1" in capsys.readouterr().out
        report = out.read_text(encoding="utf-8")
        assert "- New headline: none (call_failed: APIConnectionError" in report
        assert "Items whose model call failed (an API error; in no other count): 1." in report
        assert "| amount_role | 4 | 0 |" in report


class TestCompareRefusals:
    def _refused(self, tmp_path, argv, doc=None):
        path = _write(tmp_path, _compare_doc() if doc is None else doc)
        with _stubbed({}) as (c1, c2):
            code = _script().main(["compare", "--cases", str(path), *argv])
        assert c1.messages.create.call_count == 0 and c2.messages.create.call_count == 0
        return code

    def test_no_limit_is_refused_naming_it(self, tmp_path, capsys):
        out = tmp_path / "r.md"
        assert self._refused(tmp_path, ["--out", str(out)]) == 2
        assert "--limit" in capsys.readouterr().err
        assert not out.exists()

    def test_a_limit_of_zero_is_refused(self, tmp_path, capsys):
        assert self._refused(tmp_path, ["--limit", "0", "--out", str(tmp_path / "r.md")]) == 2
        assert "--limit" in capsys.readouterr().err

    def test_no_out_is_refused_naming_it(self, tmp_path, capsys):
        assert self._refused(tmp_path, ["--limit", "5"]) == 2
        assert "--out" in capsys.readouterr().err

    def test_no_limit_is_named_before_no_out(self, tmp_path, capsys):
        assert self._refused(tmp_path, []) == 2
        err = capsys.readouterr().err
        assert "--limit" in err and "--out" not in err

    def test_no_captured_item_is_refused(self, tmp_path, capsys):
        out = tmp_path / "r.md"
        code = self._refused(tmp_path, ["--limit", "5", "--out", str(out)], doc=_doc())
        assert code == 2
        assert "no case has a captured item" in capsys.readouterr().err
        assert not out.exists()

    def test_no_captured_item_is_named_before_no_key(self, tmp_path, capsys):
        with patch("docket.config.ANTHROPIC_API_KEY", None):
            code = self._refused(
                tmp_path, ["--limit", "5", "--out", str(tmp_path / "r.md")], doc=_doc())
        assert code == 2
        err = capsys.readouterr().err
        assert "captured item" in err and "ANTHROPIC_API_KEY" not in err

    def test_no_key_is_refused_naming_it(self, tmp_path, capsys):
        out = tmp_path / "r.md"
        with patch("docket.config.ANTHROPIC_API_KEY", None):
            code = self._refused(tmp_path, ["--limit", "5", "--out", str(out)])
        assert code == 2
        assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
        assert not out.exists()

    def test_an_unknown_case_is_refused(self, tmp_path, capsys):
        code = self._refused(
            tmp_path, ["--limit", "5", "--out", str(tmp_path / "r.md"), "--case", "nope"])
        assert code == 2
        assert "no case with the id 'nope'" in capsys.readouterr().err

    def test_a_case_with_no_captured_item_is_refused(self, tmp_path, capsys):
        doc = _compare_doc()
        doc["cases"][1]["items"] = []
        code = self._refused(
            tmp_path, ["--limit", "5", "--out", str(tmp_path / "r.md"), "--case", "t-grant"],
            doc=doc)
        assert code == 2
        assert "'t-grant' has no captured item" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# The tally, on results built by hand
# ---------------------------------------------------------------------------

def _new(**kw) -> dict:
    new = {"headline": "Acme agreement amended for park work",
           "why_it_matters": "Park work goes on.", "is_substantive": True,
           "text_fallback": None, "procurement_method": "unknown", "voice": "completed",
           "calls": 2, "cost_usd": 0.0, "unpriced": [], "error": None, "call_failed": None}
    new.update(kw)
    return new


NO_HEADLINE = {
    "text_fallback": _new(headline=None, why_it_matters=None,
                          text_fallback="headline over 80 characters after one retry", calls=3),
    "marked_procedural": _new(headline=None, why_it_matters=None, is_substantive=False),
    "model_error": _new(headline=None, why_it_matters=None, is_substantive=None,
                        error="stage2 validation failed", calls=3),
}


class TestTally:
    def _results(self, doc, news):
        gs = _gs()
        queue = list(news)
        return gs.compare(doc, limit=70, run=lambda item, as_upcoming=False: queue.pop(0))

    @pytest.mark.parametrize("kind", sorted(NO_HEADLINE))
    def test_an_item_with_no_new_headline_is_under_exactly_one_count(self, kind):
        doc = _doc([_case(items=[_item(1, PARK_TITLE, PARK_DESC, headline=OLD_PARK)])])
        results = self._results(doc, [NO_HEADLINE[kind]])
        counts = _gs().tally(results)
        assert counts["no_headline"] == {
            name: int(name == kind) for name in ("text_fallback", "marked_procedural",
                                                 "model_error")}
        # It has no text to check, so it is under no type, the case's own
        # (whose require_any an empty line would otherwise fail) included.
        assert all(n["new"] == 0 for n in counts["types"].values())
        assert counts["types"]["amount_role"]["old"] == 1
        assert results[0]["new_types"] == []

    def test_an_error_wins_over_whatever_else_the_result_holds(self):
        gs = _gs()
        assert gs.outcome(_new(error="x", is_substantive=False)) == "model_error"
        assert gs.outcome(_new(call_failed="x", error="y")) == "call_failed"
        assert gs.outcome(_new(is_substantive=False, text_fallback="x")) == "marked_procedural"

    def test_a_control_that_became_procedural(self):
        doc = _doc([], [_item(1, T_CONTROL_LOST, CONTROL_DESC,
                              headline="Fern Supply paid $4,200.50 for mulch")])
        counts = _gs().tally(self._results(doc, [NO_HEADLINE["marked_procedural"]]))
        assert counts["controls"]["became_procedural"] == 1
        assert counts["controls"]["lost_figure"] == 0
        assert counts["no_headline"] == {
            "text_fallback": 0, "marked_procedural": 0, "model_error": 0}

    @pytest.mark.parametrize("kind", ["text_fallback", "model_error"])
    def test_a_control_with_no_new_headline_for_another_reason(self, kind):
        doc = _doc([], [_item(1, T_CONTROL_LOST, CONTROL_DESC,
                              headline="Fern Supply paid $4,200.50 for mulch")])
        counts = _gs().tally(self._results(doc, [NO_HEADLINE[kind]]))
        assert counts["controls"][kind] == 1
        assert counts["controls"]["became_procedural"] == 0
        assert counts["controls"]["lost_figure"] == 0
        # The fallback count and its share are over every item run.
        assert counts["fell_back"] == int(kind == "text_fallback")
        assert counts["fell_back_share"] == float(kind == "text_fallback")

    @pytest.mark.parametrize("old_h, old_w, new_h, new_w, lost", [
        ("Fern Supply paid $4,200.50 for mulch", "Pays for goods.", "Fern Supply paid", "Pays.", 1),
        ("Fern Supply paid for mulch", "Pays $4,200.50.", "Fern Supply paid", "Pays.", 1),
        ("Fern Supply paid $4,200.50 for mulch", None, "Fern Supply paid", "Pays $4,200.50.", 0),
        ("Fern Supply paid $4,200.50 for mulch", None, "Fern Supply paid $4,200.50", None, 0),
        ("Fern Supply paid for mulch", "Pays for goods.", "Fern Supply paid", "Pays.", 0),
    ])
    def test_a_control_lost_its_figure(self, old_h, old_w, new_h, new_w, lost):
        doc = _doc([], [_item(1, T_CONTROL_LOST, CONTROL_DESC, headline=old_h, why=old_w)])
        counts = _gs().tally(self._results(doc, [_new(headline=new_h, why_it_matters=new_w)]))
        assert counts["controls"]["lost_figure"] == lost

    def test_a_case_item_that_lost_its_figure_is_not_a_control_count(self):
        doc = _doc([_case(items=[_item(1, PARK_TITLE, PARK_DESC, headline=OLD_PARK)])])
        counts = _gs().tally(self._results(doc, [_new()]))
        assert counts["controls"]["lost_figure"] == 0

    def test_a_control_s_new_lines_are_checked_by_the_computed_types(self):
        doc = _doc([], [_item(1, T_CONTROL_LOST, CONTROL_DESC,
                              headline="Fern Supply paid $4,200.50 for mulch")])
        counts = _gs().tally(self._results(
            doc, [_new(headline="Fern Supply paid $4,200 for mulch")]))
        assert counts["controls"]["unsupported_dollar_figure"] == 1
        assert counts["types"]["unsupported_dollar_figure"] == {"old": 0, "new": 0}

    def test_retried_counts_items_of_more_than_two_calls(self):
        doc = _doc([_case(take=3, items=[
            _item(n, PARK_TITLE, PARK_DESC, headline=OLD_PARK) for n in (1, 2, 3)])])
        counts = _gs().tally(self._results(
            doc, [_new(calls=2), _new(calls=3), _new(calls=1, error="stage 1")]))
        assert counts["retried"] == 1 and counts["calls"] == 6

    def test_no_results_tally_to_zero(self):
        counts = _gs().tally([])
        assert counts["items"] == 0 and counts["fell_back_share"] == 0.0
        assert "0 of 0 (0%)" in _gs().format_counts(counts)

    def test_an_unpriced_model_is_named_beside_the_cost(self):
        doc = _doc([_case(items=[_item(1, PARK_TITLE, PARK_DESC, headline=OLD_PARK)])])
        counts = _gs().tally(self._results(doc, [_new(unpriced=["a-model"])]))
        assert "(not priced: a-model)" in _gs().format_counts(counts)


class TestTheSetIsNotChangedByAComparison:
    def test_compare_leaves_the_cases_as_they_were(self, tmp_path):
        gs = _gs()
        doc = gs.load_cases(_write(tmp_path, _compare_doc()))
        before = copy.deepcopy(doc)
        with _stubbed(_compare_script()):
            gs.compare(doc, limit=70)
        assert doc == before
