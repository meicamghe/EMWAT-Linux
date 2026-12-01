# Immutable print request model — 2026-12-01

## Implemented

Added a toolkit-independent immutable Python model in `emwat_linux.print_request`:

- `PageMode`: all, current, explicit.
- `PageSelection`: keeps the selected mode and (only for explicit mode) the original expression.
- `PrintRequest`: keeps printer identity, main and CC recipient identifiers, CC policy flags, four independent copy counts, and remember-settings intent.

Each copy count is validated as an integer in the DFM-observed 1..200 range. The model preserves the two recipient groups separately and does not derive print ordering, filtering, or document variants.

## Evidence boundary

The fields correspond to controls recovered from `TfrmWordPrintOption` in `docs/WORD-PRINT-OPTION-DFM.md`. DFM does not establish handler algorithms, recipient ordering, persistence schema, or exact interactions between CC flags and copy categories. Accordingly, this model is data-only: it does not plan print jobs, persist settings, select printers, render documents, or dispatch CUPS/IPP jobs.

Explicit page expressions are retained verbatim here. Use `emwat_linux.print_page_range.parse_page_range` only after a document page count is known; its conservative grammar is an implementation policy, not recovered Windows behavior.

## Validation

Tests cover defaults, immutability, page-mode invariants, independent recipient groups, boolean flags, and all four copy-count bounds. Tests were added but not executed in this environment.

Recipient identifiers now reject whitespace-only strings while preserving every nonblank identifier verbatim. This prevents empty-looking IDs without silently trimming or rewriting opaque external identifiers. Tests were added but not executed.


## PageSelection-to-page-number resolver

Added `resolve_page_selection` to connect the immutable request model to the strict page-range parser once the LibreOffice document's page count is available. It resolves all/current/explicit selections into 1-based page tuples and rejects missing or cross-mode current-page arguments. It does not infer Windows handler semantics or perform rendering/dispatch. Integration tests were added but not executed.


## CI validation update — 2026-12-01

The Python Bridge workflow passed on commit `e04a0a0d68a797594dc78f1c4f1bde45187be37e`: 217 tests passed, 2 skipped, and 50 subtests passed. The run included the request-to-page-range resolver and the corrected whitespace/page-count fixtures. [Workflow run](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46594170773). This validates the Python contract only; it does not prove Windows print-handler parity or CUPS/IPP dispatch.


## Printer identifier C-string safety

The request model now rejects embedded NUL characters in a supplied printer identifier, in addition to blank/non-text values. Printer identifiers are passed to native print-system interfaces that use C-string boundaries; rejecting embedded NUL prevents silent truncation to a different destination name. This is input validation only and does not claim that a CUPS/IPP dispatch backend is implemented. A regression test covers embedded-NUL rejection.


## Printer identifier validation CI — 2026-12-01

The embedded-NUL printer identifier guard and regression test passed the Python Bridge workflow at commit `f29fc8ace76ef94a919a18a1dec559313aec3fa8`: 217 tests passed, 2 skipped, and 50 subtests passed. [Workflow run](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46595090497). This confirms the request-model validation only; no CUPS/IPP printer enumeration or dispatch is claimed.


## Identifier boundary hardening

Main-recipient and CC identifiers now reject embedded NUL characters as well as blank and non-string values. Identifiers remain opaque and are not trimmed or otherwise normalized; the added guard prevents C-string truncation or ambiguous downstream handling. Regression tests cover both recipient collections. The request model still does not infer recipient ordering or print-unit semantics.



## Copy-category enable flags — 2026-12-01

The request model now preserves the four separate copy-category checkbox states from the print form, in addition to each category's numeric count. The main-recipient checkbox is checked in the recovered DFM; the remaining checkboxes have no checked property and therefore retain the Delphi default unchecked state. The model exposes `copy_main_enabled`, `copy_cc_enabled`, `copy_archive_enabled`, and `copy_selected_enabled`, with strict Boolean validation.

CUPS preflight now checks a category's advertised copy range only when that category is enabled. Disabled categories retain their configured count without causing a false capability failure. This does not infer what the Windows handlers do with enabled categories or determine print-job order. Regression tests were added but not executed in this authoring environment.
