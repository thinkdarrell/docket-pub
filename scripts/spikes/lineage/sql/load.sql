\set ON_ERROR_STOP on
DROP SCHEMA IF EXISTS lineage CASCADE;
CREATE SCHEMA lineage;
CREATE TABLE lineage.meetings (id int PRIMARY KEY, external_id text, title text, meeting_date date, meeting_type text, session_kind text, body_name text, type_source text, agenda_url text, minutes_url text, minutes_adopted_at timestamptz, is_hidden boolean);
CREATE TABLE lineage.agenda_items (id int PRIMARY KEY, meeting_id int, external_id text, item_number text, title text, description text, section text, is_consent boolean, sponsor text, processing_status text);
CREATE TABLE lineage.votes (id int PRIMARY KEY, meeting_id int, external_id text, result text, source text, header_result text, raw_text text, resolution_number text, caption text, motion_text text, declared_text text, source_page int);
CREATE TABLE lineage.vote_agenda_items (id int PRIMARY KEY, vote_id int, agenda_item_id int, association_type text, match_method text, provisional boolean, is_manual boolean, is_active boolean);
CREATE TABLE lineage.search_cards (agenda_item_id int PRIMARY KEY, transcript_id int, prompt_version int, discussed boolean, start_seq int, end_seq int, card jsonb);
\copy lineage.meetings FROM 'data/lineage/export/meetings.csv' WITH (FORMAT csv, HEADER)
\copy lineage.agenda_items FROM 'data/lineage/export/agenda_items.csv' WITH (FORMAT csv, HEADER)
\copy lineage.votes FROM 'data/lineage/export/votes.csv' WITH (FORMAT csv, HEADER)
\copy lineage.vote_agenda_items FROM 'data/lineage/export/vote_agenda_items.csv' WITH (FORMAT csv, HEADER)
\copy lineage.search_cards FROM 'data/lineage/export/search_cards.csv' WITH (FORMAT csv, HEADER)
SELECT 'meetings' AS t, count(*) FROM lineage.meetings UNION ALL SELECT 'agenda_items', count(*) FROM lineage.agenda_items UNION ALL SELECT 'votes', count(*) FROM lineage.votes UNION ALL SELECT 'vote_agenda_items', count(*) FROM lineage.vote_agenda_items UNION ALL SELECT 'search_cards', count(*) FROM lineage.search_cards ORDER BY 1;
