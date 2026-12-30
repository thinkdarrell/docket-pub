# 0177 — Every entry on the coming-up page prints its own short date beside its time

## Decision

On `/al/<slug>/coming-up/` every entry, of every kind, cancelled or not, under every filter, prints its own day in its head line, in one `<time>` element: the abbreviated weekday and month and the day, with no year, then " · " and the clock time when the entry has a start ("Tue, Jan 5 · 6:00 p.m."), and the day alone when it has none ("Tue, Nov 24"). The day headings stay as they are, the clock keeps "a.m." and "p.m.", and the calendar and hearings feeds do not change.

## Rationale

The day used to be printed once, in the heading over a day's entries, and each entry printed only its clock time, or nothing when it had no start. On production on 2026-12-29 the Birmingham neighborhood view held 193 entries over 34 days, 14 of them under one heading on the busiest day, and the operator, reading it on a phone, said it is hard to know the date with so many on one day: a reader who has scrolled past a heading no longer knows which day the entry in front of him is on. The date on each entry is therefore not a repeat of the heading to be tidied away; it is what tells the day once the heading is off the screen.

The alternative was a heading that stays on screen while its day scrolls (a sticky heading). It was put to the operator beside this one and he chose the date on each entry on 2026-12-30 ("yes, i think 1 is the better option"). A sticky heading would have left each entry as it was and cost a strip of a phone's screen for the whole page; it would also have said nothing in a copy, a print or a reader that ignores the stylesheet.

There is no year because the page's window is 60 days, so a month and a day name one day in it, the heading above carries the year, and a year on each of 193 lines would lengthen a line that has to fit a phone. The clock stays "6:00 p.m." and is not changed to "6:00 PM", the form of the example in the request, because the page, its tests and the neighborhood schedule the city prints all use "a.m." and "p.m.", and restyling the clock is a separate choice nobody asked for. One element and not two, because HTML's `datetime` attribute takes a date as well as a datetime, so an entry with no start gains a machine-readable date and the order of an entry's parts stays what it was. The date is printed from the entry's `on`, the field the heading is built from, so the line and the heading cannot disagree, and an entry with no start still prints no time (`docs/PRINCIPLES.md`, "Source or silence"). The feeds are left alone because a calendar program shows an event's date itself.

The look on a phone was not observed by the session that built this; `docs/DEBT.md` row `D290` holds the operator's check after the deploy. `docs/specs/coming-up.md` states the behaviour.

## Date

2026-12-30, Darrell Nance (operator), on the question put by Claude; built by plan `coming-up-entries-show-their-date`.

## Status

accepted
