"""Migration 053 — why a link is hidden, why a vote has no item, and what part a vote played: `vote_agenda_items.deactivated_reason`, `votes.no_item_reason` and `votes.vote_role`.

Until now a hidden link (`vote_agenda_items.is_active` false, migration 009)
said nothing of who hid it or why, and a vote with no link could not say
that it has no agenda item to be linked to. Three nullable TEXT columns,
each with a CHECK on its values:

- `vote_agenda_items.deactivated_reason`: why the link was hidden, written
  by the writer that hides it and cleared by a writer that brings it back.
  `heading`: the item is an agenda heading and not an item (the operator's
  `scripts/hide_heading_links.py apply`); `consent_pulled`: the item has a
  separate one-to-one vote, so it was pulled from the consent agenda
  (`strict_reparse_meeting` of the vote matcher); `near_cue_rematch`: the
  re-match of video votes read near a cue moved the vote to the row before
  (`docket.services.vote_rematch`); `number_ruling`: an operator's ruling
  in the recovery of printed numbers (`docket.services.vote_number_recovery`);
  `reread`: the minutes re-read's link rule (`docket.services.minutes_reread`).
- `votes.no_item_reason`: the operator has ruled that the vote has no
  agenda item, and the matcher leaves it alone. `procedural`: a motion on
  the meeting itself (the minutes, an adjournment, a recess);
  `off_agenda`: business that was on no agenda. Written only by
  `scripts/hide_heading_links.py no-item`.
- `votes.vote_role`: what part the vote played for its item (`adoption`,
  `unanimous_consent`, `amend`, `substitute`, `defer`, `reconsider`,
  `consent_block`, `procedural`, `unknown`). Added here so that one deploy
  carries the three columns; nothing writes or reads it until the step
  that reads each vote's own passage.

No value is set on existing rows: a hidden link with a NULL reason predates
the column. No constraint ties `deactivated_reason` to `is_active`, so the
undo by hand of a runbook (one statement setting `is_active` true) does not
fail on a link that carries a reason; the check command counts an active
link with a reason as a fault instead. A later step that needs another
value replaces the constraint in a migration of its own.

Additive, and every statement is harmless to repeat. The down drops the
three constraints and the three columns and leaves `is_active` as it was,
so hidden links stay hidden and lose only their reason, and a marked vote
loses only its mark.
Plan `birmingham-vote-links-stop-the-damage`, M1.
"""

from __future__ import annotations


SQL_UP = r"""
ALTER TABLE vote_agenda_items
    ADD COLUMN IF NOT EXISTS deactivated_reason TEXT NULL;

ALTER TABLE vote_agenda_items DROP CONSTRAINT IF EXISTS vote_agenda_items_deactivated_reason_check;
ALTER TABLE vote_agenda_items ADD CONSTRAINT vote_agenda_items_deactivated_reason_check
    CHECK (deactivated_reason IN ('heading', 'consent_pulled', 'near_cue_rematch', 'number_ruling', 'reread'));

ALTER TABLE votes
    ADD COLUMN IF NOT EXISTS no_item_reason TEXT NULL,
    ADD COLUMN IF NOT EXISTS vote_role TEXT NULL;

ALTER TABLE votes DROP CONSTRAINT IF EXISTS votes_no_item_reason_check;
ALTER TABLE votes ADD CONSTRAINT votes_no_item_reason_check
    CHECK (no_item_reason IN ('procedural', 'off_agenda'));

ALTER TABLE votes DROP CONSTRAINT IF EXISTS votes_vote_role_check;
ALTER TABLE votes ADD CONSTRAINT votes_vote_role_check
    CHECK (vote_role IN ('adoption', 'unanimous_consent', 'amend', 'substitute', 'defer', 'reconsider',
                         'consent_block', 'procedural', 'unknown'));
"""

SQL_DOWN = r"""
ALTER TABLE votes DROP CONSTRAINT IF EXISTS votes_vote_role_check;
ALTER TABLE votes DROP CONSTRAINT IF EXISTS votes_no_item_reason_check;
ALTER TABLE vote_agenda_items DROP CONSTRAINT IF EXISTS vote_agenda_items_deactivated_reason_check;

ALTER TABLE votes
    DROP COLUMN IF EXISTS vote_role,
    DROP COLUMN IF EXISTS no_item_reason;

ALTER TABLE vote_agenda_items
    DROP COLUMN IF EXISTS deactivated_reason;
"""
