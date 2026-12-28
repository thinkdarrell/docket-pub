# Birmingham: votes ruled to have no agenda item

The written rulings `scripts/hide_heading_links.py no-item` reads (`docs/runbooks/birmingham-heading-links.md`, step 5). A vote ruled here is marked in `votes.no_item_reason` and the vote matcher passes over it from then on; the check counts it as `no item` and not as `waiting` (`docs/specs/votes.md`, "Headings, hidden links and votes with no item"). `procedural` is a motion on the meeting itself, with no item on the agenda (the minutes, an adjournment, a recess, an executive session, the rules); `off_agenda` is a matter that was never on the agenda.

The line form, one Markdown list line per vote; any line that does not begin `- vote ` is prose, and a vote is ruled on once:

    - vote <vote id> | procedural | <reason>
    - vote <vote id> | off_agenda | <reason>

The 23 lines below were proposed by Claude on 2026-12-28, from the read-only listing made on production that day (`docs/runbooks/birmingham-heading-links.md`, Record): of the 42 votes that listing proposed on its two signs, these are the ones whose last 160 characters before their own tally read as a motion on the meeting itself. The operator read them and on 2026-12-28 approved the file as it stands ("ready to approve as-is"), ruling by name on the six motions to suspend the rules or cut off debate: a motion that only governs how the meeting is run (speaking time, cutting off debate) is `procedural` and is not shown on the item under debate, while a deferral or an amendment, which changes the item's text or its timeline, belongs to the item. The operator's approval of this file, by merging it as it stands or by editing it first (striking a line, adding one, changing a ruling or a reason), is what makes its lines rulings; until then no command that writes has read it. A vote is marked only after its link to a heading is hidden: before that it reads `has an active link, left alone`. A file with no `- vote ` line is a valid file: the command then prints `nothing to do`.

- vote 1607 | procedural | a motion to go into executive session
- vote 1695 | procedural | a motion to go into executive session
- vote 2094 | procedural | a motion to go into executive session
- vote 2824 | procedural | a motion to go into executive session
- vote 2861 | procedural | a motion to go into executive session
- vote 5202 | procedural | a motion to go into executive session
- vote 5697 | procedural | a motion to go into executive session
- vote 8339 | procedural | a motion to go into executive session
- vote 10612 | procedural | a motion to go into executive session
- vote 12113 | procedural | a motion to go into executive session
- vote 3410 | procedural | a motion to recess or adjourn
- vote 3489 | procedural | a motion to recess or adjourn
- vote 4004 | procedural | a motion to recess or adjourn
- vote 5608 | procedural | a motion to recess or adjourn
- vote 10639 | procedural | a motion to recess or adjourn
- vote 10701 | procedural | a motion to recess or adjourn
- vote 10887 | procedural | a motion to recess or adjourn
- vote 10292 | procedural | a motion to suspend the rules to let someone speak, or to cut off debate
- vote 10294 | procedural | a motion to suspend the rules to let someone speak, or to cut off debate
- vote 10295 | procedural | a motion to suspend the rules to let someone speak, or to cut off debate
- vote 11060 | procedural | a motion to suspend the rules to let someone speak, or to cut off debate
- vote 11061 | procedural | a motion to suspend the rules to let someone speak, or to cut off debate
- vote 11137 | procedural | a motion to suspend the rules to let someone speak, or to cut off debate
