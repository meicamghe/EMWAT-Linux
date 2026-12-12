# TWordViwer +0x64 document-property map: consumer inventory — 2026-12-08

## Scope

This note extends the dictionary lifecycle report with a bounded inventory of
procedures that read or populate the `TWordViwer +0x64` document-property map.
It is based on the TD32 procedure and field-offset artifacts generated from
`analysis-input/EmwatMethods.bpl1`; producers and consumers are distinguished.

## Confirmed consumers

| Procedure | VA | Observed use of +0x64 | Evidence boundary |
|---|---:|---|---|
| `GetDocFieldName` | `0x004BB81C` | Calls `FillPrintOptionForm`, then `FillPrintDocFields`, then enumerates remaining `+0x64` keys and sets `+0xF0` when a key equals `RtlDate` | Relevant decoded instructions confirmed; full procedure is only partially decoded |
| `FillImageField` | `0x004BC30C` | Consumes a caller-supplied key, calls body-confirmed `ContainsKey` (`0x004D3DF8`) and `GetItem` (`0x004D34B0`), reads returned object's `+4` index | Lookup/index and log path; not proof of a general text setter |
| `FillPrintDocFields` | `0x004CB638` | Normalizes Word `DOCPROPERTY` field-code names, checks `+0x64` keys, retrieves existing objects or inserts new `TDocumentCProperty` entries through body-confirmed Add (`0x004D3B78`) | Four Add callsites confirmed; exact `Index`/`Prop` source remains open |
| `FillPrintOptionForm` | `0x004D1808` | Iterates a configuration-derived list, creates `TDocumentCProperty` entries with sequential indices beginning at 1, and inserts them into `+0x64` through body-confirmed Add (`0x004D3B78`) | Option-form entry creation confirmed; semantic mapping to every Word property remains open |
| `TWordViwer.Destroy` | `0x004D1148` | Releases viewer-owned maps including +0x64/+0x68/+0x6C | Identity confirmed by VMT `vmtDestroy` slot and RTTI method record; cleanup only |

## Important negative finding

The inspected `AddCustomDocPropertiesToDic` procedure
(`0x004D1454–0x004D1807`) populates `+0x68` and `+0x6C`
with `TXmlWordConfigField` and `TXmlWordConfigTwinField` objects.
It does not show an insertion into `+0x64`. That map is populated separately
by `FillPrintOptionForm` and `FillPrintDocFields`, using the body-confirmed
Add wrapper at `0x004D3B78`.

## GetDocFieldName filter order and gate

`GetDocFieldName` calls `FillPrintOptionForm` (`0x004D1808`) and then
`FillPrintDocFields` (`0x004CB638`) before enumerating the remaining map.
It initializes `+0xF0` to false and sets it true when any remaining key
compares equal to `RtlDate` case-insensitively. The full address-level trace
and correction to the pure helper are recorded in
[GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md](GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md).

## Next trace order

1. Trace the exact source of `TDocumentCProperty.Index` and `Prop` in each `FillPrintDocFields` branch and in the `FillPrintOptionForm` branch.
2. Reconstruct the undecoded tail of `GetDocFieldName` and the business semantics of the remaining keys after both population passes.
3. Resolve the document-interface COM slots used by `FillImageField`; do not infer setter direction from log wording.
4. Treat `0x004D1148` as the destructor, not an XML-config population routine; keep the separate +0x68/+0x6C population path distinct.
5. Keep +0x64 ordinals distinct from +0x68/+0x6C XML configuration indices.

## Evidence boundary

Static TD32 field-access scan only. No live Word, Almas, LibreOffice, or
Ubuntu test was run. No production code or field mapping was changed.


## Producer resolution and lookup semantics — 2026-12-08

The earlier unresolved-producer conclusion is superseded. `FillPrintOptionForm` inserts option-form entries into `+0x64`; `FillPrintDocFields` inserts Word-field-derived `TDocumentCProperty` objects. The wrapper at `0x004D3B78` is Add by body behavior, despite its TD32 Remove label. Likewise, `0x004D3DF8` is ContainsKey and `0x004D34B0` is GetItem by their actual argument/dataflow. See [the complete correction](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).
