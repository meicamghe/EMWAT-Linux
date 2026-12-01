# Explicit print page-range parser — 2026-12-01

## Implementation

Added emwat_linux.print_page_range.parse_page_range(expression, page_count) as a pure Python helper. It expands positive, 1-based single pages and inclusive ranges into an ordered tuple.

Supported example: 2,3,5-10.

The parser accepts surrounding whitespace and rejects empty terms, malformed endpoints, zero, descending ranges, duplicate/overlapping pages, and pages beyond the document. It validates page count and does not coerce booleans, floats, strings, or null into integers.

All pages and current page are distinct UI modes and are not accepted as textual expressions.

## Compatibility boundary

This is a new, conservative Linux-side contract, not a recovered statement about the original EMWAT handler. Existing DFM evidence establishes the example 2,3,5-10 and an all-pages default; it does not establish whitespace, duplicate, overlap, descending-range, localized-digit, or out-of-range behavior. The native application must not claim Windows parity until the original handler is traced or behavior is verified against the Windows application.

The parser rejects duplicate selections instead of silently deduplicating them, and preserves term order. These choices are explicit implementation policy and remain subject to evidence-based compatibility review.

## Validation added

Unit tests cover valid single pages, ranges, whitespace, the recovered example, empty terms, malformed terms, zero, descending ranges, duplicates, overlaps, out-of-document pages, invalid page counts, non-text input, Unicode whitespace, and non-ASCII numerals.

Tests were added but not executed in this environment. No print job, CUPS interaction, LibreOffice rendering, or physical printer test is claimed.