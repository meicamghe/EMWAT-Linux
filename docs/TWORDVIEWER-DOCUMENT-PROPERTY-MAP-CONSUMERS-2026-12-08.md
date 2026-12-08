# TWordViwer +0x64 document-property map: consumer inventory — 2026-12-08

## Scope

This note extends the dictionary lifecycle report with a bounded inventory of
procedures that read the `TWordViwer +0x64` document-property map. It is
based on the TD32 field-offset scan artifact generated from
`analysis-input/EmwatMethods.bpl1`. It does not claim that any listed
consumer populates the map.

## Confirmed consumers

| Procedure | VA | Observed use of +0x64 | Evidence boundary |
|---|---:|---|---|
| `GetDocFieldName` | `0x004BB81C` | Calls `FillPrintOptionForm`, then `FillPrintDocFields`, then enumerates remaining `+0x64` keys and sets `+0xF0` when a key equals `RtlDate` | Relevant decoded instructions confirmed; full procedure is only partially decoded |
| `FillImageField` | `0x004BC30C` | Calls `0x004D3DF8` and `0x004D34B0` using +0x64; reads returned object's `+4` as an integer | Lookup/index path; not proof of final text assignment |
| `FillPrintDocFields` | `0x004CB638` | Repeated ContainsValue-shaped calls and removals through `0x004D3B78` | Separate print-field processing path; preserve its own index domain |
| `FillPrintOptionForm` | `0x004D1808` | Iterates a configuration-derived list and removes corresponding keys from `+0x64` through `0x004D3B78` | Exact business meaning of each removed key remains unresolved |
| `TWordViwer.Destroy` | `0x004D1148` | Releases viewer-owned maps including +0x64/+0x68/+0x6C | Identity confirmed by VMT `vmtDestroy` slot and RTTI method record; cleanup only |

## Important negative finding

The inspected `AddCustomDocPropertiesToDic` procedure
(`0x004D1454–0x004D1807`) populates `+0x68` and `+0x6C`
with `TXmlWordConfigField` and `TXmlWordConfigTwinField` objects.
It does not show an insertion into `+0x64`. The producer of
`TDocumentCProperty` entries therefore remains unresolved.

## GetDocFieldName filter order and gate

`GetDocFieldName` calls `FillPrintOptionForm` (`0x004D1808`) and then
`FillPrintDocFields` (`0x004CB638`) before enumerating the remaining map.
It initializes `+0xF0` to false and sets it true when any remaining key
compares equal to `RtlDate` case-insensitively. The full address-level trace
and correction to the pure helper are recorded in
[GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md](GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md).

## Next trace order

1. Trace the true producer/insertion path for `TDocumentCProperty` entries
   in `+0x64`; its consumers and removal passes are now better constrained.
2. Reconstruct the undecoded tail of `GetDocFieldName` and the business
   semantics of the keys removed by the two preceding passes.
3. Trace all constructors and insertion calls for `TDocumentCProperty`;
   do not infer a producer from consumers or from dictionary reset.
4. Treat `0x004D1148` as the destructor, not an XML-config population routine; locate the true +0x68/+0x6C population stage separately.
5. Keep +0x64 ordinals distinct from +0x68/+0x6C XML configuration indices.

## Evidence boundary

Static TD32 field-access scan only. No live Word, Almas, LibreOffice, or
Ubuntu test was run. No production code or field mapping was changed.


## Producer resolution and lookup semantics — 2026-12-08

The earlier unresolved-producer conclusion is superseded. `FillPrintOptionForm` inserts option-form entries into `+0x64`; `FillPrintDocFields` inserts Word-field-derived `TDocumentCProperty` objects. The wrapper at `0x004D3B78` is Add by body behavior, despite its TD32 Remove label. Likewise, `0x004D3DF8` is ContainsKey and `0x004D34B0` is GetItem by their actual argument/dataflow. See [the complete correction](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).
