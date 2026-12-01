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

## Page-mode resolution

Added `resolve_print_pages(mode, page_count, ...)` to turn the three recovered UI modes into an explicit 1-based page tuple. All-pages expands to the full document, current-page requires an in-range integer, and explicit mode delegates to the strict range parser. Cross-mode arguments and unknown modes are rejected.

This is a new Linux-side contract, not recovered Windows handler behavior. It performs no print ordering, recipient expansion, rendering, or dispatch. Unit tests were added but not executed.


## Resource bound follow-up

- Both explicit-range parsing and all-pages resolution reject a document page count above 1,000,000 before expanding a page tuple.
- This is a defensive Linux-side resource ceiling, not a recovered Word limit. A future requirement for documents above this size should replace tuple materialization with a lazy/streaming page-selection representation rather than raising the cap blindly.
- Regression tests cover the explicit parser and all, current, and explicit resolver modes. They are authored but not executed here.


## Expression-size resource bound

The parser rejects page expressions longer than 65,536 characters before splitting terms or expanding ranges. This is a defensive Linux-side input ceiling, independent of the 1,000,000-page document ceiling; neither limit is claimed as original Word behavior. A regression test covers the first rejected size. Tests remain authored but unexecuted.
