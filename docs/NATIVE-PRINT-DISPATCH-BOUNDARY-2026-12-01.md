# Native print dispatch boundary — 2026-12-01

Status: implementation boundary and evidence checklist. This document does not claim that print dispatch or Almas-compatible recipient ordering is implemented.

## Current composable layers

The current work can be connected in this order without inventing behavior:

1. `PageSelection` stores all/current/explicit page intent. `resolve_page_selection()` resolves it only after the final document page count and, for current-page mode, a known current page are available.
2. `PrintRequest` is immutable and retains main recipients, CC recipients, the two recovered CC flags, page selection, four copy counts, four independent copy-enable flags, and remember-settings intent.
3. `CupsPrinterBackend` performs read-only printer discovery and reads supported color modes, sides, media, resolutions, and copies range.
4. `validate_print_request()` verifies the selected printer, accepting-jobs state, and copy limits only for enabled copy categories. Unknown CUPS attributes remain warnings rather than guessed values.

These layers have separate responsibilities. A successful preflight is not a print job and does not imply that the printer can reproduce EMWAT's per-recipient output.

## Invariants to preserve at the dispatch boundary

- Do not submit a CUPS job until a separate dispatch API has explicit document bytes/path ownership, a verified MIME/format, and a failure/cleanup contract.
- Do not infer the meaning or ordering of main-recipient, CC, archive, and selected-copy categories from their names or SpinEdit defaults.
- Keep the four copy counts independent. A disabled category's stored count must not trigger capability failure or silently become an enabled job.
- Keep `print_cc_on_main` and `selected_cc_only` as independent intent flags. Their exact interaction with recipient selection remains unresolved.
- Preserve recipient identifiers verbatim after validation; do not trim, sort, deduplicate, pair, or concatenate them at this layer.
- Resolve page selection against the final Writer pagination. Do not treat a page expression as resolved before the document is laid out.
- Treat CUPS `copies-supported` as a printer capability bound, not proof that the original application uses one job with the IPP copies attribute rather than multiple jobs.
- A printer accepting jobs and passing preflight does not prove that the selected media, sides, color mode, resolution, or physical output matches the Windows workflow.

## Recovered UI facts versus unknown behavior

The recovered print form exposes a printer selector, main and CC recipient checklists, select-all/select-none controls, CC-on-main and selected-CC-only checkboxes, all/current/explicit page modes, four copy counts bounded 1..200, and remember-settings. These facts define the request model's dimensions.

The event-handler/controller traces are still required to establish:
- which checklist items are selected by default and how select-all/select-none mutate them;
- whether the CC-on-main flag changes the main document, job grouping, or recipient expansion;
- whether selected-CC-only is a filter, a separate copy category, or both;
- whether the four copy categories produce one job, several jobs, or document variants;
- exact ordering, per-job page selection, and whether CUPS copies is used;
- persistence scope and timing for remember-settings;
- behavior when a recipient group is empty or a printer disappears between preflight and dispatch.

No one of these semantics should be inferred from control captions alone.

## Required next implementation sequence

1. Capture anonymized handler traces for the recovered print form events and controller calls.
2. Write fixture-backed pure tests for each proven selection and expansion rule, keeping unknown rules explicit.
3. Add a pure `PrintPlan` only after job grouping and ordering are evidenced. It should contain concrete immutable job intents, not perform I/O.
4. Validate every planned job's document, pages, printer, and copy capability independently.
5. Add a separate CUPS dispatcher with explicit cancellation, timeout, temporary-file cleanup, and partial-submission reporting.
6. Run a physical printer acceptance matrix for one main recipient, multiple main recipients, CC-on-main, selected CC only, archive, selected category, page ranges, copies, and failure recovery.

## Safety and compatibility boundary

Until those gates pass, report the state as printer discovery + request modeling + page parsing + read-only preflight. Do not describe it as native EMWAT printing, batch printing, recipient-aware printing, or printer compatibility. The CUPS adapter currently does not submit or cancel jobs.
