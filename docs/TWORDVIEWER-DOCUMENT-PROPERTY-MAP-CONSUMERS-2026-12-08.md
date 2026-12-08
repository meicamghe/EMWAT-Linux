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
| `GetDocFieldName` | `0x004BB81C` | Reads the map pointer, reads a member at map/object-related offset `+8`; another branch calls `0x004D3F24` | Exact helper semantics and returned object interpretation require the procedure body |
| `FillImageField` | `0x004BC30C` | Calls `0x004D3DF8` and `0x004D34B0` using +0x64; reads returned object's `+4` as an integer | Lookup/index path; not proof of final text assignment |
| `FillPrintDocFields` | `0x004CB638` | Repeated ContainsValue-shaped calls and removals through `0x004D3B78` | Separate print-field processing path; preserve its own index domain |
| `FillPrintOptionForm` | `0x004D1808` | Reads +0x64 and passes the map plus local key/receiver values into a helper call | Consumer role is not fully reconstructed |
| `TWordViwer.Destroy` | `0x004D1148` | Releases viewer-owned maps including +0x64/+0x68/+0x6C | Identity confirmed by VMT `vmtDestroy` slot and RTTI method record; cleanup only |

## Important negative finding

The inspected `AddCustomDocPropertiesToDic` procedure
(`0x004D1454–0x004D1807`) populates `+0x68` and `+0x6C`
with `TXmlWordConfigField` and `TXmlWordConfigTwinField` objects.
It does not show an insertion into `+0x64`. The producer of
`TDocumentCProperty` entries therefore remains unresolved.

## Next trace order

1. Reconstruct `FillPrintOptionForm` at `0x004D1808` and its
   callers to determine whether it enumerates, reads, or only displays existing
   document-property entries.
2. Reconstruct `GetDocFieldName` at `0x004BB81C`, including
   `0x004D3F24`, to establish how keys and `TDocumentCProperty`
   values are traversed.
3. Trace all constructors and insertion calls for `TDocumentCProperty`;
   do not infer a producer from consumers or from dictionary reset.
4. Treat `0x004D1148` as the destructor, not an XML-config population routine; locate the true +0x68/+0x6C population stage separately.
5. Keep +0x64 ordinals distinct from +0x68/+0x6C XML configuration indices.

## Evidence boundary

Static TD32 field-access scan only. No live Word, Almas, LibreOffice, or
Ubuntu test was run. No production code or field mapping was changed.
