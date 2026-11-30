"""Migration 051 — Mobile's YouTube channel: its id, the bodies it brings in, the kinds created at once, and whose channel it is.

Mobile's metadata gains four keys, read by `docket.services.youtube_meetings.sync_city`
and by the meeting page:

- `youtube_channel_id`, `UCdLrEwf3ewSNmCNm21fVfNg`: the channel "City of Mobile, AL",
  which the city's livestream page links
  (https://www.cityofmobile.gov/government/city-council/livestream/, read 2026-11-30).
  The worker's `youtube_ingest` task reads every active city that has the key, so this
  is what turns Mobile's channel on.
- `youtube_meeting_types`, `["council"]`: only council recordings (the meeting and the
  pre-council session, the council's work session) are brought in; recordings of every
  other body on the channel are reported `left_out` and not stored.
- `youtube_create_at_once`, `["work_session"]`: a pre-council recording becomes its
  `yt-` row on the first run that reads it, with no three-day wait, because the city's
  CivicClerk portal lists no pre-council session for a row to arrive from.
- `youtube_channel_owner`, `city`: the meeting page names the channel "the city's";
  a city without the key has it named "the council's", as Birmingham's is.

The up is a JSONB merge, so a second run leaves one value of each key; the down
removes the four keys and leaves the rest of the metadata. No other city is touched.

Plan `mobile-recordings-from-youtube`, M4.
"""

from __future__ import annotations


SQL_UP = r"""
UPDATE municipalities
   SET metadata = metadata || '{
        "youtube_channel_id": "UCdLrEwf3ewSNmCNm21fVfNg",
        "youtube_meeting_types": ["council"],
        "youtube_create_at_once": ["work_session"],
        "youtube_channel_owner": "city"
       }'::jsonb
 WHERE slug = 'mobile';
"""

SQL_DOWN = r"""
UPDATE municipalities
   SET metadata = metadata - 'youtube_channel_id' - 'youtube_meeting_types'
                           - 'youtube_create_at_once' - 'youtube_channel_owner'
 WHERE slug = 'mobile';
"""
