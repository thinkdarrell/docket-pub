"""Migration 055 — two more reasons a link may be hidden: `ruling` and `ruling_undo` on
`vote_agenda_items.deactivated_reason`.

Migration 053 gave a hidden link a reason, one of five (`heading`, `consent_pulled`,
`near_cue_rematch`, `number_ruling`, `reread`), and said that a later step that needs
another value replaces the constraint in a migration of its own. This is that migration
for the rulings of plan `birmingham-vote-rulings`:

- `ruling`: an approved rulings line whose note begins `replaces link <item id>` hid
  this link before the ruling's own manual link was written
  (`docket.services.vote_rulings.apply_rulings`).
- `ruling_undo`: the operator undid an apply from its save file, hiding the manual
  links it had written (`docs/runbooks/birmingham-vote-rulings.md`, the undo).

The constraint is dropped and added again with the seven values; no row is written, and
every statement is harmless to repeat. The down restores the five-value constraint of 053;
before that it clears the two new reasons from the rows that carry them (the rows stay
hidden and lose only their reason), since the older constraint would otherwise refuse them. When 053's column is
not there (053 taken down first, or a test that dropped the column), the down
does nothing, so a rollback of 055 never fails half-way and leaves the database
between the two; tests that take 053 down take 055 down first and bring both
back with `apply_migrations`.
Plan `birmingham-vote-rulings`, M3. Plan `birmingham-vote-passages` holds migration 054 and
plan `birmingham-vote-rematch` migration 056; none of the three touches another's columns.
"""

from __future__ import annotations


SQL_UP = r"""
ALTER TABLE vote_agenda_items DROP CONSTRAINT IF EXISTS vote_agenda_items_deactivated_reason_check;
ALTER TABLE vote_agenda_items ADD CONSTRAINT vote_agenda_items_deactivated_reason_check
    CHECK (deactivated_reason IN ('heading', 'consent_pulled', 'near_cue_rematch', 'number_ruling', 'reread',
                                  'ruling', 'ruling_undo'));
"""

SQL_DOWN = r"""
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = 'vote_agenda_items'
                  AND column_name = 'deactivated_reason') THEN
        UPDATE vote_agenda_items SET deactivated_reason = NULL WHERE deactivated_reason IN ('ruling', 'ruling_undo');
        ALTER TABLE vote_agenda_items DROP CONSTRAINT IF EXISTS vote_agenda_items_deactivated_reason_check;
        ALTER TABLE vote_agenda_items ADD CONSTRAINT vote_agenda_items_deactivated_reason_check
            CHECK (deactivated_reason IN ('heading', 'consent_pulled', 'near_cue_rematch', 'number_ruling', 'reread'));
    END IF;
END $$;
"""
