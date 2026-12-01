# Print-handler static trace map — 2026-12-01

## Purpose

This note records the existing, reproducible static-analysis targets for the Word print-options path. It is an address/coverage inventory, **not** a mapping from each address to a particular Delphi handler. No handler semantics are inferred from address proximity, class names, or control captions.

## Source evidence

The checked-in workflow `.github/workflows/analyze-word-print-handler-controller.yml` identifies the following target virtual addresses in `analysis-input/EmwatMethods.bpl1` and traces each target with the TD32 procedure, caller, and pointer-reference tools. It also emits extended disassembly and indexes these class symbols:

- `TEmwatDocPrintHandler`
- `TEDPController`
- `IEDPController`
- `TCtrlMsgs`
- `TWordViwer` (spelling preserved from the symbol query)

## Target inventory

| Target VA | Workflow trace coverage | Semantic status |
|---|---|---|
| `0x004A5014` | procedure, callers, pointer refs; extended 800 instructions | unresolved |
| `0x004A5C10` | procedure, callers, pointer refs; extended 800 instructions | unresolved |
| `0x004A5D78` | procedure, callers, pointer refs; extended 700 instructions | unresolved |
| `0x004A5EA8` | procedure, callers, pointer refs; extended 700 instructions | unresolved |
| `0x004A8E58` | procedure, callers, pointer refs; extended 700 instructions | unresolved |
| `0x004A8FCC` | procedure, callers, pointer refs; extended 700 instructions | unresolved |
| `0x004A90D4` | procedure, callers, pointer refs; extended 1200 instructions | unresolved |
| `0x004A9464` | procedure, callers, pointer refs; extended 1200 instructions | unresolved |
| `0x004A9884` | procedure, callers, pointer refs; extended 700 instructions | unresolved |
| `0x004A9A08` | procedure, callers, pointer refs; extended 900 instructions | unresolved |
| `0x004D2EC8` | procedure, callers, pointer refs; extended 700 instructions | unresolved |
| `0x004D2F2C` | procedure, callers, pointer refs; extended 400 instructions | unresolved |
| `0x004D2F44` | procedure, callers, pointer refs; extended 400 instructions | unresolved |
| `0x004BB3B0` | procedure, callers, pointer refs; extended 1400 instructions | unresolved |

The workflow is configured for manual dispatch or pushes affecting its listed inputs. This documentation change does not dispatch it and does not consume Actions minutes.

## Correlation gate

The UI resource establishes the controls and event names in `docs/WORD-PRINT-OPTION-DFM.md`; it does not identify which target address implements a handler. The next valid evidence chain is:

1. Resolve each target's TD32 procedure record using the validated segment-to-section mapping in `docs/TD32-ADDRESS-MAPPING.md`.
2. Match procedure symbols and VMT/class metadata to the named print-handler/controller classes.
3. Follow callers and pointer references to the form instance and event wiring.
4. Only then associate an address with `FormActivate`, `btnOkClick`, CC toggles, copy toggles, or page-key handlers.
5. Trace data reads/writes and external calls to recover the actual selection, persistence, page parsing, and print-job behavior.
6. Cross-check each behavior against a controlled Windows observation before implementing the Linux planner.

## Implementation boundary

Until that chain is complete, the Linux print contract remains intentionally unimplemented for recipient/copy ordering, CC policy, settings persistence, and page-range grammar. In particular, the DFM example `2,3,5-10` is not a sufficient parser specification. CUPS/IPP transport must remain separate from the unresolved EMWAT planning policy.

No BPL handler has been newly disassembled in this documentation-only step; no physical printer or print-parity test is claimed.


## DFM-to-request traceability — 2026-12-01

The recovered DFM and the current immutable request model can be correlated at the level of stored UI intent without claiming that the Delphi handlers or Windows job planner have been recovered.

| DFM control/evidence | Current model field | What is established | What remains unresolved |
|---|---|---|---|
| `cboPrinterName` | `printer_id` | Explicit queue selection is represented | Fallback/default selection and persistence |
| `clbLetterReceivers` | `main_recipient_ids` | Main-recipient identifiers can be retained independently | Ordering, filtering, expansion into documents/jobs |
| `clbLetterCC` | `cc_recipient_ids` | CC identifiers can be retained independently | Ordering and relationship to main letters |
| `chkPrintCCToMain` | `print_cc_on_main` | The UI toggle is represented | Exact insertion/printing policy |
| `chkPrintSelectedCCToMain` | `selected_cc_only` | The UI toggle is represented | Whether it filters only embedded CC or separate CC jobs too |
| `rdbAll`, `rdbCurrentPage`, `rdbRange`, `edtPages` | `page_selection` | Three UI modes and the example syntax are represented | Delphi key-handler grammar and page-boundary behavior; the Linux parser is a separately specified strict contract |
| `chkCopyMain` / `speCntCopyMain` | `copy_main_enabled` / `copies_main` | Main copy checkbox is stored Checked in DFM; count range 1..200 | Whether one copy is produced per recipient and exact job ordering |
| `chkCopyCC` / `speCntCopyCC` | `copy_cc_enabled` / `copies_cc` | Checkbox is not stored Checked; SpinEdit is DFM-disabled | Runtime enablement and per-CC job semantics |
| `chkCopyArchive` / `speCntCopyArchive` | `copy_archive_enabled` / `copies_archive` | Checkbox is not stored Checked; SpinEdit is DFM-disabled | Archive destination and job semantics |
| `chkCopySelected` / `speCntCopySelected` | `copy_selected_enabled` / `copies_selected` | Checkbox is not stored Checked; SpinEdit is DFM-disabled | Meaning of “selected” and selection source |
| `chkSaveSettings` | `remember_settings` | Remember-settings intent is represented | Storage location, key names, lifetime, and restore precedence |

### Important separation

- The DFM proves stored control properties and event names, not runtime event behavior.
- The model records independent flags and counts; it does not calculate the number, order, or contents of print jobs.
- A SpinEdit being DFM-disabled is not proof that its associated category is permanently unavailable; its checkbox handler may enable it at runtime.
- An absent DFM `Checked` property is treated as the Delphi default unchecked only for the initial form state, not as a recovered user preference.
- The parser for page expressions is not evidence of the original Delphi parser. It is the Linux-side strict contract and must remain separately tested.
- CUPS preflight validates queue readiness and advertised copy limits only. It must not be used to fill the missing EMWAT policy.

## Evidence needed to promote a row to recovered behavior

For each handler, capture the TD32 procedure record and disassembly, identify its owner through RTTI/VMT or event wiring, follow data reads/writes into the print context, then verify the resulting request/job sequence with a controlled Windows observation. Until that chain exists, the semantic status in the target inventory above remains unresolved.


## Trace-tool behavior and evidence limits — 2026-12-01

The workflow's referenced implementations are under `tools/` (not `scripts/`): `trace_td32_procedure.py`, `trace_td32_callers.py`, `trace_pe_target.py`, `scan_pe_pointer_refs.py`, and `list_td32_symbols.py`. Their relevant limits are:

- `trace_td32_procedure.py` resolves TD32 procedure ranges through the module's segment table and corresponding PE section, then disassembles the containing procedure. It depends on the segment/section mapping and raw-range checks; a target with no containing TD32 record remains unresolved.
- `trace_td32_callers.py` reports only direct immediate `CALL` instructions inside TD32-bounded procedures. It does not resolve indirect calls, VMT dispatch, or callback tables.
- `scan_pe_pointer_refs.py` searches raw section bytes for an exact little-endian 32-bit VA. A hit is only a byte-pattern reference, not proof of a live event binding.
- `trace_pe_target.py` disassembles from the supplied VA and follows only simple direct or absolute-indirect JMP thunks. Its output is not a procedure-boundary or control-flow proof.
- `list_td32_symbols.py` emits matching procedure names and mapped VAs; symbol-name similarity alone does not establish a form event assignment.

The scripts were inspected, but the BPL workflow was not dispatched and no fresh per-target artifacts were produced in this workstream. Consequently, all 14 target semantic statuses remain unresolved.
