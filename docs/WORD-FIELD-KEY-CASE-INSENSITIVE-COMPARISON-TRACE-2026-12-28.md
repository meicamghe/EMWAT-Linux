# Word field-key case-insensitive comparison trace — 2026-12-28

## Evidence

Workflow run `52278177202`, artifact `18041898998`, resolves executable thunk `0x00403248` through the Delphi BPL package import table:

- `0x00403248` -> IAT `0x0062F2F4`
- `rtl230.bpl!@System@Sysutils@CompareText$qqrx20System@UnicodeStringt1`

This is the RTL UnicodeString `CompareText` routine. Its use means the specific callsites below compare field/key strings case-insensitively.

## Direct callers in the native Word field path

The trace finds `0x00403248` calls in:
- `LoadDocument`: `0x004B7A07`, `0x004B7BF5`
- `GetDocFieldName`: `0x004BB9C8`, `0x004BBA7A`
- `AddFieldInActivefields`: `0x004BC2A5`
- `FillImageField`: `0x004BC355`, `0x004BC369`, `0x004BC37D`
- `FillTextField`: `0x004BCA06`
- `GetXmlFieldInfo`: `0x004BFCC5`, `0x004BFCE0`
- `SetFieldValue`: `0x004BFDE2`, `0x004BFE49`
- `StoreFieldValuesForPrint`: `0x004BFF6E`, `0x004BFFBE`
- `FillTwinFields`: `0x004C03B9`
- `AddImagesToDoc`: `0x004C046B`
- `GetCaptionItemFont`: `0x004C1DD4`

## Scope and limits

This establishes case-insensitive comparison at these specific callsites. It does not establish that every field lookup is case-insensitive, nor does it provide a mapping from a signData segment to a signer or Writer graphic. Preserve exact FieldId/anchor requirements; do not use case-folded names alone as signer identity.
