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
