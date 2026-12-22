"""Migration 052 — `agenda_item_redirects`: where a retired agenda item's address now leads.

The clerk sometimes places two or more markers on the video for one agenda
item, and each marker became a stored row. `docket.services.item_merge` makes
such rows one row: what hangs off the others is moved to the survivor and the
others are deleted. This table is the record of each deleted row.

- `retired_id`: the id of the row that is gone. It names no row, so it has no
  foreign key; `/al/<slug>/items/<retired_id>/` answers 301 to the survivor.
- `survivor_id`: the row that survived. A survivor that is itself deleted
  takes its redirects with it (the address then answers 404, as any deleted
  row's does); a survivor that is later merged into another row has its
  redirects repointed by the merge before it goes.
- `retired_row`: the whole retired row as it was, without `search_vector`, so
  its video time, chapter id and AI lines are not lost.
- `kept_back`: every dependent row that could not be moved because the
  survivor already had its like, by table name.

A row is never redirected to itself (the CHECK). Additive, and harmless to
repeat; the down drops the table and the records in it.

Plan `birmingham-items-match-city-documents`, M6.
"""

from __future__ import annotations


SQL_UP = r"""
CREATE TABLE IF NOT EXISTS agenda_item_redirects (
    retired_id  INTEGER PRIMARY KEY,
    survivor_id INTEGER NOT NULL REFERENCES agenda_items(id) ON DELETE CASCADE,
    retired_row JSONB NOT NULL,
    kept_back   JSONB NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT agenda_item_redirects_not_itself CHECK (retired_id <> survivor_id)
);
CREATE INDEX IF NOT EXISTS idx_agenda_item_redirects_survivor ON agenda_item_redirects (survivor_id);
"""

SQL_DOWN = r"""
DROP TABLE IF EXISTS agenda_item_redirects;
"""
