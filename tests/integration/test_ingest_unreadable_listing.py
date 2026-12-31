"""An unreachable Homewood is a city not ingested.

Plan `four-debts-before-the-big-jobs`, M5. Homewood's adapter
(`GenericCMSAdapter`) lists eleven archive pages. When none of them can be
read, the listing raises, `ingest_municipality` reports the failure, and the
ingest tasks count the city as not ingested. The migrations seed Homewood, so
this test adds no row of its own, and nothing is fetched: `requests.get` is
replaced for the adapter's module.
"""

from unittest.mock import patch

import requests

from docket.services.ingest import ingest_municipality
from docket.worker import tasks


def test_an_unreachable_homewood_is_not_ingested():
    with patch(
        "docket.adapters.generic_cms.requests.get",
        side_effect=requests.ConnectionError("network down"),
    ) as get, patch("docket.adapters.generic_cms.time.sleep"):
        result = ingest_municipality("homewood")

    assert get.call_count == 11
    assert result.meetings_found == 0
    assert result.errors, "an unread listing must report an error"
    assert result.errors[0].startswith(
        "Failed to scrape meetings: no archive page could be read ("
    )
    assert tasks._city_was_ingested(result) is False
