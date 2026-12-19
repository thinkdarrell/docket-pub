"""The dollar check and the bracket check on what Stage 2 wrote (plan
`item-summaries-say-only-the-text`, M3).

Pure tests: no database, no model call. Every row of the plan's Expected
readings, both lists, is one parametrised case of
`test_expected_reading`. The module under test is imported inside each
test: at the commit that holds these tests failing, its new names do not
exist yet.
"""

from __future__ import annotations

import re
from decimal import Decimal

import pytest

# (id, written, the item's text, the unsupported figures as written)
# The first list: worked by the plan's author by hand.
AUTHOR_READINGS = [
    ("east-side-park-role-not-judged",
     "East Side Park gets $1.3M boost",
     "A Resolution amending the agreement, not to exceed $1,300,000.00, "
     "an increase of $300,000 over the prior amount.",
     []),
    ("sum-the-model-made",
     "9 properties assessed $4,595 total",
     "Assessing $455.40, $455.41, $455.42, $455.43, $455.44, $455.45, "
     "$455.46, $455.47 and $455.28 against nine properties.",
     ["$4,595"]),
    ("rounded-to-thousands",
     "Paving contract for $792K",
     "A contract for paving in the amount of $792,237 with the low bidder.",
     ["$792K"]),
    ("short-form-exact",
     "Program costs $1.15M",
     "An agreement to fund the program, $1,150,000 over one year.",
     []),
    ("short-form-of-another-value",
     "Program costs $1.15M",
     "An agreement to fund the program, $1,500,000 over one year.",
     ["$1.15M"]),
    ("lower-case-k",
     "Awards capped at $20k",
     "The total of the awards shall not equal or exceed $20,000 in a year.",
     []),
    ("text-with-no-dollar-sign",
     "Costs $500",
     "A Resolution approving the purchase of signs for the park.",
     ["$500"]),
    ("comma-then-m-is-not-a-scale",
     "$2,372.21, M Street repairs",
     "Payment of $2,372.21 for repairs on M Street.",
     []),
    ("million-as-a-word",
     "$5 million grant",
     "Accepting a grant of $5,000,000.00 from the agency.",
     []),
    ("billion-as-a-word",
     "$3.5 billion",
     "A budget of $3,500,000,000 for the fiscal year.",
     []),
    ("comma-cents-in-the-text",
     "Pays $225,000",
     "Settlement in the amount of $225,000,00 to the claimant.",
     []),
    ("nothing-written",
     None,
     "Payment of $2,372.21 for repairs on M Street.",
     []),
]

# The second list: printed by the reviser's scratch reader on 2026-12-18.
REVISER_READINGS = [
    ("words-million-dollars",
     "Grant of 5 million dollars",
     "Accepting a grant of $5,000,000 from the agency.",
     []),
    ("words-thousand-dollars-rounded",
     "Pays 792 thousand dollars",
     "A contract in the amount of $792,237 with the low bidder.",
     ["792 thousand dollars"]),
    ("words-on-both-sides",
     "Library gets 31,000 dollars",
     "An appropriation of 31,000 dollars to the library board.",
     []),
    ("dollar-sign-and-words-is-one-figure",
     "$5 million dollars",
     "Accepting a grant of $5,000,000 from the agency.",
     []),
    ("mm-in-the-text",
     "Bond of $1.3M",
     "A bond in the amount of $1.3MM for the project.",
     []),
    ("unknown-scale-fails-closed",
     "Bond of $2.5bn",
     "Bonds in the amount of $2,500,000,000 for the project.",
     ["$2.5"]),
    ("leading-decimal-point",
     "Fee of $.75 per ticket",
     "A fee of $.75 per ticket sold at the arena.",
     []),
    ("leading-decimal-point-with-scale",
     "Half of $.5M",
     "One half of the cost, $500,000 in all.",
     []),
    ("list-with-commas-and-comma-cents",
     "Liens of $100,000, $200,000",
     "Liens of $100,000, $200,000, and $50,000,00",
     []),
    ("scale-belongs-to-one-end-of-a-range",
     "Costs $500–$750K",
     "A cost of $500,000 to $750,000 for the work.",
     ["$500"]),
    ("range-with-both-ends-scaled",
     "Costs $500K–$750K",
     "A cost of $500,000 to $750,000 for the work.",
     []),
    ("hyphen-range-not-interpreted",
     "Costs $1-2M",
     "A cost of $1,000,000 to $2,000,000 for the work.",
     ["$1"]),
    ("per-year",
     "Pays $45,000/year",
     "A salary of $45,000 per year",
     []),
    ("bare-dollar-sign",
     "Cost of $ unknown",
     "A contract in the amount of $45,000 for the work.",
     ["$"]),
    ("full-stop-ends-the-sentence",
     "Total $1,314,287.42",
     "For a total of $1,314,287.42.",
     []),
    ("dropped-cents",
     "Paving for $14,962",
     "Payment for paving in the amount of $14,962.36 to the vendor.",
     ["$14,962"]),
]

READINGS = [pytest.param(w, t, u, id=i)
            for i, w, t, u in AUTHOR_READINGS + REVISER_READINGS]


def test_the_readings_are_one_per_row_of_both_lists():
    assert len(AUTHOR_READINGS) == 12
    assert len(REVISER_READINGS) == 16


@pytest.mark.parametrize("written,text,unsupported", READINGS)
def test_expected_reading(written, text, unsupported):
    from docket.ai.rewrite_guard import unsupported_figures

    # The text is the item's description; the title holds no figure.
    got = unsupported_figures(written, "A Resolution", text)
    assert [f.text for f in got] == unsupported


def _values(text):
    from docket.ai.rewrite_guard import dollar_figures
    return [f.value for f in dollar_figures(text)]


class TestDollarFigures:
    """What the reader reads, value by value."""

    @pytest.mark.parametrize("text,values", [
        ("East Side Park gets $1.3M boost", [Decimal("1300000")]),
        ("not to exceed $1,300,000.00, an increase of $300,000",
         [Decimal("1300000"), Decimal("300000")]),
        ("Program costs $1.15M", [Decimal("1150000")]),
        ("Awards capped at $20k", [Decimal("20000")]),
        ("Paving contract for $792K", [Decimal("792000")]),
        ("$2,372.21, M Street repairs", [Decimal("2372.21")]),
        ("$5 million grant", [Decimal("5000000")]),
        ("$3.5 billion", [Decimal("3500000000")]),
        ("costs $1.2 Billion", [Decimal("1200000000")]),
        ("a $40 thousand study", [Decimal("40000")]),
        ("the amount of $225,000,00 to", [Decimal("225000")]),
        ("Grant of 5 million dollars", [Decimal("5000000")]),
        ("Pays 792 thousand dollars", [Decimal("792000")]),
        ("Library gets 31,000 dollars", [Decimal("31000")]),
        ("a fee of 1 dollar", [Decimal("1")]),
        ("$5 million dollars", [Decimal("5000000")]),
        ("$ 5 million dollars", [Decimal("5000000")]),
        ("in the amount of $1.3MM for", [Decimal("1300000")]),
        ("Bond of $2.5bn", [Decimal("2.5")]),
        ("Bond of $2.5mil", [Decimal("2.5")]),
        ("Fee of $.75 per ticket", [Decimal("0.75")]),
        ("Half of $.5M", [Decimal("500000")]),
        ("Liens of $100,000, $200,000, and $50,000,00",
         [Decimal("100000"), Decimal("200000"), Decimal("50000")]),
        ("Costs $500–$750K", [Decimal("500"), Decimal("750000")]),
        ("Costs $1-2M", [Decimal("1")]),
        ("Pays $45,000/year", [Decimal("45000")]),
        ("Total $1,314,287.42.", [Decimal("1314287.42")]),
        ("Paving for $14,962.36", [Decimal("14962.36")]),
        ("Cost of $ unknown", []),
        ("no figure here, 31,000 residents", []),
        # Spaces may follow the dollar sign.
        ("a fee of $ 500 a day", [Decimal("500")]),
        # The comma that ends the number is dropped before the comma-cents
        # test, so comma-cents followed by a comma is still cents.
        ("liens of $50,000,00, and more", [Decimal("50000")]),
        # A number that is the tail of a word is not an amount in words.
        ("on lot A5 dollars were spent", []),
        ("a grant of 5 Million Dollars", [Decimal("5000000")]),
        ("", []),
        (None, []),
    ])
    def test_values(self, text, values):
        assert _values(text) == values

    def test_figure_keeps_the_text_as_written(self):
        from docket.ai.rewrite_guard import Figure, dollar_figures

        figures = dollar_figures("Liens of $100,000, $1.3M and 5 million dollars.")
        assert figures == [
            Figure(text="$100,000", value=Decimal("100000")),
            Figure(text="$1.3M", value=Decimal("1300000")),
            Figure(text="5 million dollars", value=Decimal("5000000")),
        ]

    def test_figures_come_in_the_order_written(self):
        assert _values("5 thousand dollars, then $7, then 9 dollars") == [
            Decimal("5000"), Decimal("7"), Decimal("9")]

    def test_every_dollar_sign_before_a_digit_yields_a_figure(self):
        text = "$1 $2.50 $3K $4 million $5,000 $6,000,00 $.7"
        assert len(_values(text)) == len(re.findall(r"\$\.?\d", text)) == 7


class TestUnsupportedFigures:
    def test_the_title_is_part_of_the_text(self):
        from docket.ai.rewrite_guard import unsupported_figures

        assert unsupported_figures("Pays $500", "Payment of $500", None) == []
        assert unsupported_figures("Pays $500", None, "Payment of $500") == []
        assert [f.text for f in unsupported_figures("Pays $500", None, None)] == ["$500"]

    def test_a_figure_split_across_title_and_description_is_not_made(self):
        """The two are joined by a space, so the end of the title and the
        start of the description never read as one number."""
        from docket.ai.rewrite_guard import unsupported_figures

        got = unsupported_figures("Pays $5,000", "Payment of $5", ",000 signs")
        assert [f.text for f in got] == ["$5,000"]

    def test_no_tolerance(self):
        from docket.ai.rewrite_guard import unsupported_figures

        text = "in the amount of $3,896.60"
        for written in ("$3,897", "$3,896", "$3,896.6001", "$3.9K", "$3,896.61"):
            assert [f.text for f in unsupported_figures(written, None, text)] == [written]
        for written in ("$3,896.60", "$3,896.6", "$3896.60"):
            assert unsupported_figures(written, None, text) == []

    def test_every_unsupported_figure_is_returned_in_order(self):
        from docket.ai.rewrite_guard import unsupported_figures

        got = unsupported_figures(
            "From $10 to $20, then $30 and 40 dollars", None, "a fee of $20")
        assert [f.text for f in got] == ["$10", "$30", "40 dollars"]
        # A bare dollar sign takes its place among the figures.
        got = unsupported_figures("From $ to $30 or $TBD", None, "a fee of $20")
        assert [f.text for f in got] == ["$", "$30", "$TBD"]

    def test_a_bare_dollar_sign_is_returned_with_what_follows_it(self):
        from docket.ai.rewrite_guard import Figure, unsupported_figures

        text = "a fee of $45,000"
        assert unsupported_figures("Cost of $ unknown", None, text) == [
            Figure(text="$", value=Decimal(-1))]
        assert unsupported_figures("Cost of $TBD later", None, text) == [
            Figure(text="$TBD", value=Decimal(-1))]
        assert unsupported_figures("Costs $45,000 or $", None, text) == [
            Figure(text="$", value=Decimal(-1))]

    def test_a_bare_dollar_sign_in_the_text_supports_nothing(self):
        from docket.ai.rewrite_guard import dollar_figures, unsupported_figures

        assert dollar_figures("a fee of $ to be set") == []
        got = unsupported_figures("Fee of $", None, "a fee of $ to be set")
        assert [f.text for f in got] == ["$"]

    def test_empty_written_is_supported(self):
        from docket.ai.rewrite_guard import unsupported_figures

        assert unsupported_figures("", "T", "a fee of $20") == []
        assert unsupported_figures(None, None, None) == []


class TestTheTwoThatTellThisRuleFromTheOthers:
    def test_the_city_pages_tolerant_check_accepts_what_the_guard_rejects(self):
        """`services.briefing.passes_dollar_check` allows a headline figure
        within min(p / 2, h / 10) of the stored amount: for $792K the
        tolerance is 500 and the difference from 792,237 is 237."""
        from docket.ai.rewrite_guard import unsupported_figures
        from docket.services.briefing import passes_dollar_check

        title = "Paving on two streets, $792,237 and a contingency of $10,000"
        headline = "Paving contract for $792K"
        assert passes_dollar_check(title, None, headline, 792237) is True
        assert [f.text for f in unsupported_figures(headline, title, None)] == ["$792K"]

    def test_the_existing_reader_sees_no_figure_where_the_guard_reads_one(self):
        from docket.analysis.structured_facts import extract_dollar_amounts
        from docket.ai.rewrite_guard import dollar_figures, unsupported_figures

        assert not extract_dollar_amounts("Program costs $1.15M")
        assert [f.value for f in dollar_figures("Program costs $1.15M")] == [
            Decimal("1150000")]
        got = unsupported_figures("Program costs $1.15M", None, "... $1,500,000 ...")
        assert [f.text for f in got] == ["$1.15M"]


class TestPlaceholderBrackets:
    def test_returns_every_bracketed_span_in_order(self):
        from docket.ai.rewrite_guard import placeholder_brackets

        assert placeholder_brackets(
            "[Vendor] wins [amount] contract for [purpose]"
        ) == ["[Vendor]", "[amount]", "[purpose]"]
        assert placeholder_brackets("Set to [] and [case name].") == ["[]", "[case name]"]

    def test_nothing_for_a_line_without_one(self):
        from docket.ai.rewrite_guard import placeholder_brackets

        assert placeholder_brackets("City settles Smith v. City for $20,000") == []
        assert placeholder_brackets("") == []
        assert placeholder_brackets(None) == []

    def test_a_span_runs_to_the_next_closing_bracket(self):
        from docket.ai.rewrite_guard import placeholder_brackets

        assert placeholder_brackets("a [b [c] d] e") == ["[b [c]"]
        assert placeholder_brackets("an opening [ alone") == []
        assert placeholder_brackets("a closing ] alone") == []

    @pytest.mark.parametrize("which", ["completed", "upcoming"])
    def test_every_bracketed_span_of_the_prompts_is_returned(self, which):
        from docket.ai.rewrite import SYSTEM_PROMPT, SYSTEM_PROMPT_UPCOMING
        from docket.ai.rewrite_guard import placeholder_brackets

        prompt = {"completed": SYSTEM_PROMPT, "upcoming": SYSTEM_PROMPT_UPCOMING}[which]
        spans = re.findall(r"\[[^\]]*\]", prompt)
        assert len(spans) > 10
        assert "[amount]" in spans
        assert placeholder_brackets(prompt) == spans
        for span in spans:
            assert placeholder_brackets(f"City pays {span} today") == [span]


def test_the_module_imports_the_standard_library_only():
    import ast
    import sys

    import docket.ai.rewrite_guard as guard

    with open(guard.__file__, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= set(sys.stdlib_module_names)
    # The M3 names exist (this is what fails before the change).
    assert guard.Figure and guard.dollar_figures and guard.placeholder_brackets


# The count check (plan `item-counts-come-from-the-text`, M1). Every row of
# the plan's Expected readings is one case. The title is a short label that
# holds no number in every case.
COUNT_LIST = (
    "A Resolution authorizing the abatement of the nuisances existing on the "
    "following properties: EEN2026-05471 29-30-1-02-11.000 R; 3028 33RD ST SW; "
    "LOT 28 BLK 56 EEN2026-05472 13-26-3-00-129.000 RR; 1736 27TH ST"
)

# (id, written, the item's description, the unsupported counts as written)
COUNT_READINGS = [
    ("self-made-count-of-a-list",
     "97 properties face nuisance abatement", COUNT_LIST, ["97 properties"]),
    # Refused under this rule; a rule that read any run of digits as stated
    # would accept it, because 129 is inside "13-26-3-00-129.000".
    ("number-inside-a-parcel-identifier-is-not-stated",
     "City abates nuisances on 129 blighted parcels", COUNT_LIST,
     ["129 blighted parcels"]),
    ("street-addresses-are-not-counts",
     "Nuisances abated at 3028 33rd St SW and 1736 27th St", COUNT_LIST, []),
    ("count-the-text-states",
     "Weed abatement hearing set for 291 properties",
     "declaring the weeds growing upon 291 properties to be a public nuisance", []),
    ("count-with-a-comma-stated-in-brackets",
     "Weed abatement hearing set for 1,291 properties",
     "upon one thousand two hundred ninety-one (1,291) properties", []),
    ("under-the-floor",
     "Weed liens set on 9 properties",
     "fixing a special assessment against the following properties", []),
    ("at-the-floor-or-over-and-not-stated",
     "Weed liens set on 15 properties",
     "fixing a special assessment against the following properties",
     ["15 properties"]),
    ("a-range-states-both-ends",
     "Greenlining to develop 35–40 homes in Druid Hills",
     "to develop 35-40 single family homes", []),
    ("a-count-in-words-is-not-read",
     "Greenlining to develop 40 homes in Druid Hills",
     "to develop thirty-five to forty homes", ["40 homes"]),
    ("a-dollar-amount-states-no-count",
     "City spends $40,000 on 12 vehicles",
     "purchase of police vehicles in the amount of $40,000.00", ["12 vehicles"]),
    ("count-stated-in-brackets",
     "City buys 12 vehicles for police",
     "purchase of twelve (12) police vehicles", []),
    ("a-street-number-the-text-states",
     "Demolition ordered at 5201 Messer-Airport Highway buildings",
     "the structure located at 5201 Messer-Airport Highway (Building A)", []),
    # The known limit (item 70101): a number that happens to stand alone in
    # the text supports the same count.
    ("a-standalone-number-supports-the-count",
     "Costs range from $278.16 to $917.56 across 28 lots",
     "(Recommended by the Director) 28 Parcel ID: 22-15-1-14-09.000-RR; Cost: $278.16",
     []),
    ("number-inside-an-identifier-again",
     "Costs across 28 lots", "Parcel ID: 22-15-1-28-09.000-RR; LOT 3", ["28 lots"]),
    ("a-noun-outside-the-list-is-not-read",
     "Program serves 24 participants at 3 sites", "to launch microenterprises", []),
    ("seats-are-not-a-counted-noun",
     "Fills 12 seats", "appointing members", []),
    ("nothing-written", None, "y", []),
    # Four cases beyond the plan's list, each added because taking one
    # clause out of the patterns failed none of the cases above.
    ("number-at-the-end-of-an-identifier-is-not-stated",
     "Costs across 14 lots", "Parcel ID: 22-15-1-14; LOT 3", ["14 lots"]),
    ("a-street-ordinal-is-not-stated",
     "27 lots cleared of nuisances", COUNT_LIST, ["27 lots"]),
    ("a-dollar-amount-before-a-noun-is-not-a-count",
     "Program pays $1,250 homes repair grants",
     "grants of $1,250.00 for the repair of homes", []),
    ("a-count-with-a-comma-is-read-whole",
     "Weed abatement hearing set for 1,291 properties",
     "declaring the weeds growing upon the following properties",
     ["1,291 properties"]),
]


@pytest.mark.parametrize(
    "written,description,expected",
    [pytest.param(w, d, e, id=i) for i, w, d, e in COUNT_READINGS],
)
def test_count_reading(written, description, expected):
    from docket.ai.rewrite_guard import unsupported_counts

    assert unsupported_counts(written, "Item label", description) == expected


def test_count_constants():
    from docket.ai import rewrite_guard as guard

    assert guard.COUNT_FLOOR == 10
    assert guard.COUNT_NOUNS == (
        "properties", "parcels", "lots", "vehicles", "structures",
        "buildings", "addresses", "homes", "houses", "sites")
    assert guard.unsupported_counts("", "t", "d") == []
    # The title states a number as the description does.
    assert guard.unsupported_counts(
        "Hearing set for 291 properties", "Weeds on 291 properties", None) == []
