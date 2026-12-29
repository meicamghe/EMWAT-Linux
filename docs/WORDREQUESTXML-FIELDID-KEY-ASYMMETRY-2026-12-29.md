# XML FieldId getter/setter key asymmetry — 2026-12-29

Source: exact-head GitHub Actions run `52572175066`, artifact `18165352954` (`emwat-fieldid-dom-crosswalk`), analyzed from PR head `c7c8eb6514dba4abffa4a39d341eb4e1c3c77061`. The artifact contains complete TD32 procedure traces for both XML module copies.

## Observed mismatch

The procedures are symbolized as `TXMLAttributeType.Get_FieldId` and `TXMLAttributeType.Set_FieldId`, but their embedded XML attribute-name keys differ:

| Module copy | Getter | Getter key | Setter | Setter key |
|---|---:|---|---:|---|
| WordConfigRequestXML | `0x00479200–0x00479283` | `0x00479278` = UTF-16 `type` | `0x00479284–0x0047933B` | `0x0047932C` = UTF-16 `fieldId` |
| WordRequestXML (GScanPreview) | `0x0061AFD0–0x0061B053` | `0x0061B048` = UTF-16 `type` | `0x0061B054–0x0061B10B` | `0x0061B0FC` = UTF-16 `fieldId` |

### Getter evidence

- WordConfigRequestXML getter loads `EDX = 0x00479278` at `0x00479234`, then calls shared helper `0x0044B4C0` at `0x0047923B`.
- WordRequestXML getter loads `EDX = 0x0061B048` at `0x0061B004`, then calls the same helper `0x0044B4C0` at `0x0061B00B`.
- The UTF-16 bytes at both key addresses decode to `type`, not `fieldId`.

### Setter evidence

- WordConfigRequestXML setter loads `EDX = 0x0047932C` at `0x004792B5`; the string is UTF-16 `fieldId`.
- WordRequestXML setter loads `EDX = 0x0061B0FC` at `0x0061B085`; the string is UTF-16 `fieldId`.
- Both setters then follow the same helper/interface-write pattern beginning with `0x0044B488`.

## Interpretation boundary

This is a repeated getter/setter key asymmetry in two separately compiled XML module copies. The disassembly and literal bytes establish the mismatch; they do **not** establish whether it is an intentional compatibility alias, a code-generation/source defect, or a binary defect. Do not silently normalize the getter to `fieldId`, and do not assume a value written through Set_FieldId can be read back through Get_FieldId.

This may affect XML field identity resolution and therefore warrants a focused runtime fixture: write a known `fieldId`, then read both the `fieldId` and `type` attributes through each module's interface implementation, recording exact results and module ownership. Until that is done, the getter's semantic contract remains unresolved.

## Signature-image relevance

The native signature path depends on matching XML field metadata to Word fields before image decoding/insertion. This finding is a plausible field-identity hazard, not a proven cause of the missing Linux signature image. It does not replace the higher-priority unresolved `signData` segment → temporary file → rasterized JPEG → exact Word field/Writer anchor join.

No production code was changed. No package, installer, Release, or merge was performed.
