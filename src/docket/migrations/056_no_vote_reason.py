"""Migration 056 — why an agenda item has no vote, `agenda_items.no_vote_reason`, and one more reason a
link may be hidden, `rematch_undo` on `vote_agenda_items.deactivated_reason`.

- `agenda_items.no_vote_reason`: one of eleven values (`withdrawn`, `deferred`, `referred`,
  `communication`, `presentation`, `hearing`, `tabled`, `held_over`, `preliminary`, `nomination`,
  `no_action`), written only by the operator's `scripts/mark_no_vote_items.py` and only where the agenda's
  or the minutes' own words say it (`docket.analysis.no_vote_reason`; decision `0184`). NULL means that
  nothing is said: not that a vote was taken, and not that none was found. No value is set on existing
  rows. The vocabulary is `NO_VOTE_REASONS` of `docket.models.no_vote`; a change to it is a migration of
  its own that replaces the constraint.
- `rematch_undo`: the operator undid a year of the rematch from its save file, hiding the links it had
  written (`docs/runbooks/birmingham-vote-rematch-undo.sql`).

The column and its constraint are added where they are not there, and the constraint of 055 on
`deactivated_reason` is dropped and added again with the eighth value, so every statement is harmless to
repeat. The down drops the column (its values with it: a save file of the apply holds them) and restores the
seven-value constraint of 055; before that it clears the new reason from the rows that carry it (the rows stay
hidden and lose only their reason), since the older constraint would otherwise refuse them. When 053's column
is not there the down leaves that table alone, as 055's does. The constraint is replaced in turn by 053, 055
and this migration, so a rollback goes in the reverse order: tests that take 053 or 055 down take 056 down
first and bring all back with `apply_migrations`.
Plan `birmingham-vote-rematch`, M6.
"""

from __future__ import annotations

SQL_UP = r"""
ALTER TABLE agenda_items ADD COLUMN IF NOT EXISTS no_vote_reason TEXT NULL;
ALTER TABLE agenda_items DROP CONSTRAINT IF EXISTS agenda_items_no_vote_reason_check;
ALTER TABLE agenda_items ADD CONSTRAINT agenda_items_no_vote_reason_check
    CHECK (no_vote_reason IN ('withdrawn', 'deferred', 'referred', 'communication', 'presentation', 'hearing',
                              'tabled', 'held_over', 'preliminary', 'nomination', 'no_action'));

ALTER TABLE vote_agenda_items DROP CONSTRAINT IF EXISTS vote_agenda_items_deactivated_reason_check;
ALTER TABLE vote_agenda_items ADD CONSTRAINT vote_agenda_items_deactivated_reason_check
    CHECK (deactivated_reason IN ('heading', 'consent_pulled', 'near_cue_rematch', 'number_ruling', 'reread',
                                  'ruling', 'ruling_undo', 'rematch_undo'));
"""

SQL_DOWN = r"""
ALTER TABLE agenda_items DROP COLUMN IF EXISTS no_vote_reason;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = 'vote_agenda_items'
                  AND column_name = 'deactivated_reason') THEN
        UPDATE vote_agenda_items SET deactivated_reason = NULL WHERE deactivated_reason = 'rematch_undo';
        ALTER TABLE vote_agenda_items DROP CONSTRAINT IF EXISTS vote_agenda_items_deactivated_reason_check;
        ALTER TABLE vote_agenda_items ADD CONSTRAINT vote_agenda_items_deactivated_reason_check
            CHECK (deactivated_reason IN ('heading', 'consent_pulled', 'near_cue_rematch', 'number_ruling', 'reread',
                                          'ruling', 'ruling_undo'));
    END IF;
END $$;
"""
