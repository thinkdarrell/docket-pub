"""The nine worked examples of plan `birmingham-matter-linking-measured`, M2.

Run from the worktree root:

    venv/bin/python -m scripts.spikes.lineage.selfcheck

Prints ``selfcheck: 9 of 9 ok`` and exits 0 when every example gives the
result the plan states; otherwise prints each example that did not and
exits 1.
"""

from __future__ import annotations

import sys
from datetime import date

from scripts.spikes.lineage import fingerprints as fp


def _run() -> list[tuple[int, object, object]]:
    """Each example as (number, got, expected)."""
    out = []

    def inst(n: int, text: str, expected: list[tuple[str, str, str]]) -> None:
        got = [(i.kind, i.number, i.role) for i in fp.instruments(text)]
        out.append((n, got, expected))

    inst(1, "A Resolution amending Resolution No. 1362-26, adopted June 30, 2026, "
         "to change the amount", [("R", "1362-26", fp.SAME_MATTER)])
    inst(2, "Those properties declared by Resolution No. 2242-26, on October 13, "
         "2026, to be a public nuisance", [("R", "2242-26", fp.CITES)])
    inst(3, "An Ordinance to amend Ordinance No. 97-183, Article 1, \"Schedule of "
         "Business Licenses\", as amended", [("O", "97-183", fp.SAME_MATTER)])

    text4 = ("An Ordinance to repeal Title 2 and Title 3 of the City's Zoning "
             "Ordinance, Ordinance No. 15-133, as amended (Case No. ZAC2026-08010)")
    got4 = (fp.case_ids(text4), [(i.kind, i.number, i.role) for i in fp.instruments(text4)])
    out.append((4, got4, (["ZAC2026-08010"], [("O", "15-133", fp.CITES)])))

    inst(5, "A Resolution to recall Ordinance No. 26-50, adopted May 5, 2026",
         [("O", "26-50", fp.SAME_MATTER)])

    text6 = ("An Ordinance to amend Title 12, “Licensing and Regulation”, of the "
             "General Code of the city of Birmingham to adopt a new Chapter 23, "
             "“Short-Term Rentals”, to provide")
    out.append((6, [(c.key, c.role) for c in fp.code_sections(text6)],
                [("CODE:12-23", fp.SAME_MATTER)]))

    text7 = ("purchase of supplies in accordance with Section 3-1-7 of the "
             "Birmingham City Code")
    out.append((7, [(c.key, c.role) for c in fp.code_sections(text7)],
                [("CODE:3-1-7", fp.CITES)]))

    text8 = "(Did Not Receive Unanimous Consent, Held Over from 5/26/2026 to 6/2/2026)"
    out.append((8, [(h.from_date, h.to_date) for h in fp.held_over(text8)],
                [(date(2026, 5, 26), date(2026, 6, 2))]))

    text9 = "vacation of right-of-way, Case No. SUB2026-70"
    out.append((9, fp.case_ids(text9), ["SUB2026-00070"]))
    return out


def main() -> int:
    results = _run()
    bad = [(n, got, want) for n, got, want in results if got != want]
    for n, got, want in bad:
        print(f"selfcheck: example {n}: got {got!r}, expected {want!r}")
    print(f"selfcheck: {len(results) - len(bad)} of {len(results)} ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
