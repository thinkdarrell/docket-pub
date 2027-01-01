"""The reader of what a birminghamal.gov page carries as data.

The city served its data in a ``<script id="__NEXT_DATA__">`` JSON block until
the end of 2026 and, from the site's rebuild, in ``self.__next_f.push``
script chunks. ``docket.adapters.next_page`` reads either; the two adapters
that parse the city's pages (committee documents, the city calendar) come
through it. No database and no network.
"""

import json


def _pushes(*chunks: str) -> str:
    """A page whose only data is the given chunk strings, one push each."""
    scripts = "".join(f"<script>self.__next_f.push([1,{json.dumps(chunk)}])</script>" for chunk in chunks)
    return f"<html><body><script>self.__next_f.push([0])</script>{scripts}</body></html>"


def test_the_old_block_is_the_one_value():
    from docket.adapters.next_page import page_values

    data = {"props": {"pageProps": {"nodeResource": {"id": "1"}}}}
    html = f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'
    assert page_values(html) == [data]


def test_chunk_rows_of_json_and_of_text_are_values_in_order():
    from docket.adapters.next_page import page_values

    text = "<h4>JANUARY 5</h4>\n<article>é</article>"
    length = len(text.encode("utf-8"))
    rows = '1:{"a":["x",{"b":2}]}\n' + f"2:T{length:x},{text}" + '3:["$","div",null,{"c":"$2"}]\n'
    assert page_values(_pushes(rows)) == [{"a": ["x", {"b": 2}]}, text, ["$", "div", None, {"c": "$2"}]]


def test_a_text_rows_length_is_in_bytes_not_characters():
    from docket.adapters.next_page import page_values

    text = "née – ñ"  # 7 characters, 10 bytes
    length = len(text.encode("utf-8"))
    assert (len(text), length) == (7, 10)
    rows = f"a:T{length:x},{text}" + 'b:{"after":1}\n'
    assert page_values(_pushes(rows)) == [text, {"after": 1}]


def test_a_row_split_across_two_chunks_is_one_row():
    from docket.adapters.next_page import page_values

    assert page_values(_pushes('1:{"title":"COMMITTEE ', 'MEETING"}\n2:{"b":1}\n')) == [
        {"title": "COMMITTEE MEETING"},
        {"b": 1},
    ]


def test_rows_that_are_not_json_are_left_out():
    from docket.adapters.next_page import page_values

    rows = '1:I[8893,["$3"],"$4"]\n2:{"kept":true}\n:HL["/x.css","style"]\n3:"$Sreact.fragment"\n'
    assert page_values(_pushes(rows)) == [{"kept": True}, "$Sreact.fragment"]


def test_a_page_with_neither_form_has_no_values():
    from docket.adapters.next_page import page_values

    assert page_values("<html><body><p>Not found</p></body></html>") == []
    assert page_values("") == []
    assert page_values(None) == []


def test_an_old_block_that_is_not_json_has_no_values():
    from docket.adapters.next_page import page_values

    assert page_values('<script id="__NEXT_DATA__">{not json</script>') == []


def test_find_value_is_the_first_value_under_the_key_depth_first():
    from docket.adapters.next_page import find_value

    values = ["text", {"a": {"nodeResource": {"id": "1"}}}, [{"nodeResource": {"id": "2"}}]]
    assert find_value(values, "nodeResource") == {"id": "1"}
    assert find_value(values, "absent") is None
    assert find_value([], "nodeResource") is None
