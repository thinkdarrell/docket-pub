"""What a page of birminghamal.gov carries as data, in either form the city has served.

A domain module: no database, no network and no services import. The city's
site is a Next.js site, and its pages hold the data the page was built from.

Until the end of 2026 that was one JSON object in
``<script id="__NEXT_DATA__">``. From the site's rebuild (first seen by the
worker on 2027-01-01, when every committee page came back without the block)
it is a stream of rows spread over ``<script>self.__next_f.push([1,"..."])
</script>`` chunks: the chunks' strings, joined, are rows of the form
``<hex id>:<JSON>`` ended by a newline, and rows of text,
``<hex id>:T<hex length>,<text>``, whose length is in UTF-8 bytes and which
end where the length says, with no newline. Rows of other kinds (a module
import, ``<id>:I[...]``; a hint, ``:HL[...]``) are not data.

``page_values`` gives the data of either form as a list of JSON values: the
one object of the old block, or the value of every JSON row and the text of
every text row, in the order the page holds them. The objects inside are the
ones the old block held (an event is the same object, a committee page's
listings are the same strings of HTML), so a caller walks the values the way
it walked the block. A page with neither form, or a block that is not JSON,
is an empty list: saying so is the caller's, which knows which page it read.
"""

from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

NEXT_DATA_ID = "__NEXT_DATA__"

# One chunk: the second element of the pushed array is a JSON string.
_PUSH = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
_ROW_ID = re.compile(rb"[0-9a-f]+:")
_TEXT_LENGTH = re.compile(rb"T([0-9a-f]+),")


def _old_block(html: str) -> list:
    if NEXT_DATA_ID not in html:
        return []
    script = BeautifulSoup(html, "html.parser").find("script", id=NEXT_DATA_ID)
    if script is None:
        return []
    try:
        return [json.loads(script.string or script.get_text())]
    except (TypeError, ValueError):
        return []


def _chunk_rows(html: str) -> list:
    chunks: list[str] = []
    for match in _PUSH.finditer(html):
        try:
            chunk = json.loads(match.group(1))
        except ValueError:
            continue
        if isinstance(chunk, str):
            chunks.append(chunk)
    data = "".join(chunks).encode("utf-8")

    values: list = []
    at = 0
    while at < len(data):
        row_id = _ROW_ID.match(data, at)
        if row_id is None:
            # Not a row this reader knows: skip to the next line.
            end = data.find(b"\n", at)
            if end < 0:
                break
            at = end + 1
            continue
        at = row_id.end()
        text = _TEXT_LENGTH.match(data, at)
        if text is not None:
            start = text.end()
            end = start + int(text.group(1), 16)
            values.append(data[start:end].decode("utf-8", "replace"))
            at = end
            continue
        end = data.find(b"\n", at)
        if end < 0:
            end = len(data)
        try:
            values.append(json.loads(data[at:end].decode("utf-8", "replace")))
        except ValueError:
            pass
        at = end + 1
    return values


def page_values(html: str | None) -> list:
    """The page's data as JSON values: the old block's one object, else the
    chunk rows' values in order, else ``[]``."""
    if not html:
        return []
    return _old_block(html) or _chunk_rows(html)


def find_value(node, key: str):
    """The first value held under ``key`` anywhere in ``node``, depth first in
    the order the data holds it; None when no object has the key."""
    if isinstance(node, dict):
        if key in node:
            return node[key]
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            found = find_value(child, key)
            if found is not None:
                return found
    return None
