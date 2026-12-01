# Native Linux printing compatibility contract — 2026-12-01

## Scope and evidence

This contract translates the recovered `TfrmWordPrintOption` form structure into implementation requirements. The source is the repository's parsed Binary DFM analysis in `docs/WORD-PRINT-OPTION-DFM.md`. The DFM proves the presence and stored defaults of controls and event-handler names; it does not reveal the handler algorithms, persistence format, Word print dispatch, or exact document-copy ordering.

The Linux implementation must remain independent of the UI toolkit and of LibreOffice-specific APIs. No Windows COM/OLE automation or Wine-only printing dependency is part of the target architecture.

## Recovered user-visible controls

| Area | Recovered behavior | Evidence boundary |
|---|---|---|
| Printer | Drop-down printer selection | Runtime enumeration and default-selection rules are unknown |
| Main recipients | Checkable recipient list; select all / none | Runtime population and ordering are unknown |
| CC recipients | Separate checkable CC list; select all / none | Runtime population and ordering are unknown |
| CC on main letter | Checkbox to print CC recipients on main letters | Exact meaning and interaction with the next checkbox require handler evidence |
| Selected CC only | Checkbox to include only selected CC recipients | Filtering and empty-selection behavior are unknown |
| Page range | All pages (DFM default), current page, or explicit page expression | Parser grammar beyond the displayed example is unknown |
| Copies | Separate main-recipient, CC, archive, and selected-copy quantities | Each spin control has DFM bounds 1..200; actual print sequencing is unknown |
| Remember settings | Checkbox to remember selections and quantities | Storage location, scope and default are unknown |
| Actions | Confirm and cancel | Confirm handler semantics and failure reporting require BPL analysis |

The DFM's page-range example is `2,3,5-10`. It is not sufficient evidence for whitespace, duplicate, descending-range, malformed-input, page-bound, or locale rules.

## Proposed Linux service boundaries

1. **Print configuration model** — immutable request containing selected printer identity, recipient/CC selections, CC policy flags, page selection, four copy categories, and persistence intent.
2. **Page-range parser** — independent, deterministic parser with explicit document page-count validation and structured errors. Do not silently clamp or discard malformed ranges.
3. **Recipient/copy planner** — transforms the configuration plus the ordered recipient metadata into an explicit sequence of print units. Keep this unimplemented until handler behavior is recovered.
4. **Document renderer** — LibreOffice headless/UNO adapter that renders the correct document variant for each planned print unit. It must not own recipient-selection policy.
5. **Print transport** — CUPS/IPP adapter for printer discovery, capability inspection, job submission, cancellation and status. Printer identity and capabilities must be queried from the local system, not hardcoded.
6. **Settings store** — opt-in persistence, isolated from document contents and credentials; schema/versioning and reset behavior must be explicit.
7. **Job coordinator** — correlates render and transport outcomes per unit; reports partial success without claiming the whole batch succeeded.

These are proposed boundaries, not claims that the current application implements them.

## Required validation matrix

| Test group | Cases | Acceptance evidence |
|---|---|---|
| Page ranges | all/current, `2,3,5-10`, whitespace, duplicates, overlap, descending, zero, negative, out-of-document, malformed | parser unit tests and exact normalized page sequence |
| Recipient selection | none, one, all, mixed main/CC | deterministic planner output against anonymized fixtures |
| CC policy | print CC on main; selected CC only; both toggles; neither; empty CC selection | observed Windows handler behavior or approved business rule |
| Copies | each of four categories independently, combined, min 1, max 200, invalid/out-of-range | exact print-unit count and ordering |
| Persistence | disabled, enabled, restart, changed recipient list, invalid old schema | settings round-trip without storing document data |
| Printer discovery | no printer, one printer, multiple printers, disappeared printer | stable identity and explicit unavailable-printer error |
| Capabilities | paper size, color/mono, duplex, supported resolutions | use only reported capabilities; no assumptions based on printer model |
| Rendering | Persian RTL, mixed script, tables, headers/footers, signatures, page boundaries | exported PDF visual comparison with approved Word reference |
| Dispatch | success, rejection, offline printer, cancellation, timeout | job state and actionable error preserved |
| Partial failure | render failure after earlier jobs, transport failure mid-batch | completed units retained; remaining units not reported as printed |

## Fail-closed rules

- Do not infer event-handler behavior from control names or captions.
- Do not invent a page-range grammar from the one DFM example.
- Do not infer that four copy counters correspond to a particular recipient iteration order.
- Do not submit a print job if the selected printer is missing or the page range is invalid.
- Do not report success until the print transport confirms job acceptance; acceptance is not proof of physical paper output.
- Do not silently fall back to another printer.
- Never store letter text, signature payloads, or recipient document contents in print settings or diagnostics.
- Keep print rendering and print transport replaceable and testable without a physical printer.

## Current implementation status

The repository has a native scanner backend and scan contract work, but this document does not claim that a native printing service or CUPS adapter is implemented. The recovered print-options DFM is analysis evidence only. The next reverse-engineering gate is to resolve `FormActivate`, `btnOkClick`, `chkPrintCCToMainClick`, `chkPrintSelectedCCToMain`, `chkCopy*Click`, and `edtPagesKeyPress/KeyUp` in the matching BPL, then validate the resulting planner against anonymized fixtures.

No physical printer, CUPS job, LibreOffice print-equivalence, or Windows-versus-Linux print-parity test is claimed by this contract.
