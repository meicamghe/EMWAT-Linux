# PR #81 exact-head parallel trace reconciliation — 2026-12-29

## Scope and provenance

This note records artifact review for PR #81 head `ec8e85ac54e6e836ac8841ccca93ee2e4365a9ef`. The reviewed workflow runs were triggered for that exact head. This is analysis/documentation only; no production renderer, decoder, or Writer graphic mutation was changed.

## Exact-head workflow results

Completed successfully:
- Signature image contract tests: run `52593522349`.
- ImageEnIO helper crosswalk: run `52593522385`.
- StrToAlign / Word Range-bound trace: run `52593522380`.
- Word field print-refresh trace: run `52593522404`.
- LibreOffice UNO integration: run `52593523459`.
- Python bridge transport: run `52593522603`.
- FieldId DOM and explicit FieldId traces: runs `52593522387`, `52593522411`.
- WordXP document dispatch and COM helper traces: runs `52593527279`, `52593522389`.
- TWordViewer VMT inspection: run `52593522443`.

Still running at review:
- Expanded XML field trace: run `52593522904`; its intermediate artifact `18175247108` contains XML class-head snapshots, not the completed field-to-image trace.

Intentionally skipped:
- Debian package workflow `52593522463`.
- Ubuntu 26.04 offline installer workflow `52593522424`.

## New exact-head artifact observations

### Caption record and wrapping

The StrToAlign artifact's RTTI record dump exposes the `TCaptionItem` member layout:
- `fontNameRTL` at +0x00
- `fontNameLTR` at +0x04
- `fontStyleRTL` at +0x08
- `fontStyleLTR` at +0x0C
- `fontSizeRTL` at +0x10
- `fontSizeLTR` at +0x14
- `Align` at +0x18
- `VAlign` at +0x19
- text at +0x1C

This confirms the two direction-specific font configurations are distinct fields, rather than one font record with a direction flag. It does not establish glyph shaping, bidi ordering, font fallback, or pixel parity.

The character-class helper at `0x00403220` is an indirect jump through IAT slot `0x0062F308`; the recorded target `0x00234C0A` is not mapped to a file-backed PE section. The raw character-set masks at `0x004C49AC` and `0x004C49CC` remain opaque data. No Persian/Arabic classifier semantics or bidi algorithm is claimed.

### ImageEnIO and VCL

The exact-head artifact again resolves:
- `0x004B031C` to `TImageEnIO.SetAttachedBitmap(TBitmap)`.
- `0x004B030C` to `TImageEnIO.SaveToFileJpeg(WideString)`.
- The VCL imports used by the raster path include `TBitmap` construction, `TCanvas.SetFont`, `TCustomCanvas.TextWidth`, and `TCustomCanvas.TextHeight`.

The VMT scan did not find a verified `TCanvas`, `TBitmap`, or `TFont` VMT through the available class-name RTTI references. The only previously discussed candidate `0x004F046C` remains explicitly unverified and belongs to `TfrmSimpleImageEditor`, not a proven graphics class. Therefore the virtual Canvas call at `ProcessWords` offset `0x004C559F` (slot +0x90) is still unnamed. Do not label it `TextOut` without resolving the actual VMT target.

### Word field refresh and picture insertion

The exact-head Word field refresh trace completed successfully. It confirms:
- `AddImagesToDoc` calls the `IXMLFieldType` interface at slot +0xB0, converts the returned value, compares it with a static constant at `0x004C0510`, and conditionally dispatches to `GetCaptionItemFont`.
- The static constant's semantic value is not yet decoded; no field name is assigned to it.
- `GetDocFieldIndex` and `FillTwinFields` enumerate Word fields and compare parsed field-key strings against configured member names. Missing required twin-field matches take a non-success path; no fallback substitution is justified.
- `GetXmlFieldInfo` obtains `Range.Get_InlineShapes` and calls `InlineShapes.AddPicture` with a filename.

The producer/consumer join remains unresolved: the local JPEG filename list built by `GetCaptionItemFont`/consumed by `ProcessWords` has not been proven identical to the separate filename collection consumed by `GetXmlFieldInfo`. The resulting Word InlineShape is also not yet mapped to the intended Writer graphic anchor.

## Current conclusion

The native raster pipeline is now better bounded: direction-specific caption font fields, text measurement, bitmap attachment, JPEG save, and the Word AddPicture boundary are evidenced. The remaining blockers are still material:
1. prove the exact native decoded segment-to-generated-JPEG filename join;
2. resolve the real graphics VMT and Canvas virtual method;
3. resolve the opaque tokenizer/classifier and verify RTL/bidi behavior;
4. map each inserted Word InlineShape to the correct Writer graphic anchor using same-document evidence.

No production code change is justified by these artifacts alone. Keep graphic mutation fail-closed and keep PR #81 Draft/open. Do not build packages, installers, or a release as part of this work.
