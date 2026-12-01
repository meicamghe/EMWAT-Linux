import pytest

from emwat_linux.print_page_range import PageRangeError, parse_page_range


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
