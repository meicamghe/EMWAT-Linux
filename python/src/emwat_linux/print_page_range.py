"""Strict, deterministic parsing for explicit print page ranges.

This parser implements a deliberately conservative Linux-side grammar. It is
not evidence of the original EMWAT/Word handler complete input semantics.
"""
from __future__ import annotations


class PageRangeError(ValueError):
    """Raised when an explicit page expression is invalid."""


def _is_ascii_digits(value: str) -> bool:
    return bool(value) and value.isascii() and value.isdecimal()


def _parse_ascii_integer(value: str, term: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise PageRangeError(f"page number is too large to parse: {term!r}") from exc


def parse_page_range(expression: str, page_count: int) -> tuple[int, ...]:
    """Expand a 1-based explicit page expression into an ordered tuple.

    Grammar: comma-separated positive page numbers or inclusive start-end
    ranges. Surrounding whitespace is accepted. Duplicate pages, overlaps,
    empty terms, descending ranges, and out-of-document pages are rejected.

    "All pages" and "current page" are separate UI modes.
    """
    if not isinstance(expression, str):
        raise PageRangeError("page expression must be text")
    if isinstance(page_count, bool) or not isinstance(page_count, int) or page_count < 1:
        raise PageRangeError("page_count must be a positive integer")

    source = expression.strip()
    if not source:
        raise PageRangeError("page expression cannot be empty")

    pages: list[int] = []
    seen: set[int] = set()
    for raw_term in source.split(","):
        term = raw_term.strip()
        if not term:
            raise PageRangeError("page expression contains an empty term")
        if "-" in term:
            if term.count("-") != 1:
                raise PageRangeError(f"invalid page range term: {term!r}")
            raw_start, raw_end = (part.strip() for part in term.split("-", 1))
            if not _is_ascii_digits(raw_start) or not _is_ascii_digits(raw_end):
                raise PageRangeError(f"range endpoints must be ASCII positive integers: {term!r}")
            start = _parse_ascii_integer(raw_start, term)
            end = _parse_ascii_integer(raw_end, term)
            if start > end:
                raise PageRangeError(f"descending page range is not allowed: {term!r}")
            values = range(start, end + 1)
        else:
            if not _is_ascii_digits(term):
                raise PageRangeError(f"page number must be an ASCII positive integer: {term!r}")
            values = (_parse_ascii_integer(term, term),)
        for page in values:
            if page < 1:
                raise PageRangeError("page numbers are 1-based")
            if page > page_count:
                raise PageRangeError(f"page {page} is outside the document ({page_count} pages)")
            if page in seen:
                raise PageRangeError(f"page {page} is selected more than once")
            seen.add(page)
            pages.append(page)
    return tuple(pages)
