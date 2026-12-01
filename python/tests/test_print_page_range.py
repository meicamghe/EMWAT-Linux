import pytest

from emwat_linux.print_page_range import (
    PageRangeError,
    parse_page_range,
    resolve_print_pages,
)


@pytest.mark.parametrize(("expression", "expected"), [
    ("2", (2,)),
    ("2,3,5-10", (2, 3, 5, 6, 7, 8, 9, 10)),
    (" 2 , 4 - 6 ", (2, 4, 5, 6)),
    ("10-10", (10,)),
    ("1,3,5", (1, 3, 5)),
])
def test_expands_supported_explicit_ranges(expression, expected):
    assert parse_page_range(expression, 10) == expected


@pytest.mark.parametrize(("expression", "page_count"), [
    ("", 10), ("   ", 10), (",2", 10), ("2,", 10), ("2,,3", 10),
    ("0", 10), ("-2", 10), ("2-", 10), ("4-2", 10), ("1-2-3", 10),
    ("1,x", 10), ("11", 10), ("2-11", 10), ("2,2", 10),
    ("2-4,4-6", 10), ("1, 1-2", 10),
])
def test_rejects_ambiguous_or_out_of_document_ranges(expression, page_count):
    with pytest.raises(PageRangeError):
        parse_page_range(expression, page_count)


@pytest.mark.parametrize("page_count", [0, -1, True, 1.5, "10", None])
def test_requires_positive_integer_page_count(page_count):
    with pytest.raises(PageRangeError):
        parse_page_range("1", page_count)


def test_rejects_page_expression_above_resource_safety_limit():
    with pytest.raises(PageRangeError, match="safety limit"):
        parse_page_range("1" * 65_537, 10)


def test_rejects_non_text_expression():
    with pytest.raises(PageRangeError):
        parse_page_range(None, 10)


def test_accepts_unicode_surrounding_whitespace_but_ascii_digits_only():
    assert parse_page_range("\u20032-3\u2003", 3) == (2, 3)
    with pytest.raises(PageRangeError):
        parse_page_range("۲-۳", 3)


def test_oversized_numeric_tokens_raise_page_range_error():
    with pytest.raises(PageRangeError):
        parse_page_range("9" * 5000, 10)
    with pytest.raises(PageRangeError):
        parse_page_range("1-" + "9" * 5000, 10)


@pytest.mark.parametrize(("mode", "kwargs", "expected"), [
    ("all", {}, (1, 2, 3, 4)),
    ("current", {"current_page": 3}, (3,)),
    ("explicit", {"expression": "2,4-5"}, (2, 4, 5)),
])
def test_resolves_print_page_modes(mode, kwargs, expected):
    page_count = 5 if mode == "explicit" else 4
    assert resolve_print_pages(mode, page_count, **kwargs) == expected


@pytest.mark.parametrize(("mode", "kwargs"), [
    ("all", {"expression": "1"}),
    ("all", {"current_page": 1}),
    ("current", {}),
    ("current", {"current_page": 0}),
    ("current", {"current_page": 5}),
    ("current", {"current_page": True}),
    ("current", {"current_page": 1, "expression": "1"}),
    ("explicit", {}),
    ("explicit", {"expression": "1", "current_page": 1}),
    ("unknown", {}),
])
def test_rejects_invalid_print_page_mode_arguments(mode, kwargs):
    with pytest.raises(PageRangeError):
        resolve_print_pages(mode, 4, **kwargs)


def test_all_pages_rejects_invalid_document_page_count():
    with pytest.raises(PageRangeError):
        resolve_print_pages("all", True)



@pytest.mark.parametrize(
    ("mode", "kwargs"),
    [
        ("all", {}),
        ("current", {"current_page": 1}),
        ("explicit", {"expression": "1"}),
    ],
)
def test_resolver_rejects_oversized_document_before_mode_expansion(mode, kwargs):
    with pytest.raises(PageRangeError, match="safety limit"):
        resolve_print_pages(mode, 1_000_001, **kwargs)


def test_rejects_document_page_count_above_resource_safety_limit():
    with pytest.raises(PageRangeError, match="safety limit"):
        parse_page_range("1", 1_000_001)
    with pytest.raises(PageRangeError, match="safety limit"):
        resolve_print_pages("all", 1_000_001)
