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
- Expanded XML field trace: run `52593522904`, completed successfully; final artifact `18177371666` (`emwat-signature-xml-trace`). This is the completed procedure/consumer trace; intermediate VMT snapshots are separate artifacts.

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

The helper at `0x00403220` is now resolved through IAT `0x0062F308` to `rtl230.bpl!System.Sysutils.CharInSet(Byte, TSysCharSet)`. The caller loads a UTF-16 code unit but the imported helper accepts a byte, so classification uses the low byte. The 32-byte set at `0x004C49AC` contains ASCII A-Z/a-z; the set at `0x004C49CC` contains ASCII space, digits, and A-Z/a-z. This is not Unicode-aware Arabic/Persian classification. It can classify distinct Persian/Arabic code units inconsistently by low byte; it does not establish full line-break outcomes or bidi shaping.

### ImageEnIO and VCL

The exact-head artifact again resolves:
- `0x004B031C` to `TImageEnIO.SetAttachedBitmap(TBitmap)`.
- `0x004B030C` to `TImageEnIO.SaveToFileJpeg(WideString)`.
- The VCL imports used by the raster path include `TBitmap` construction, `TCanvas.SetFont`, `TCustomCanvas.TextWidth`, and `TCustomCanvas.TextHeight`.

The earlier candidate `0x004F046C` remains a false lead belonging to `TfrmSimpleImageEditor`. A later VCL230 package scan identifies a strong `TCanvas` VMT at method-table base `0x50969D60` (parent `TCustomCanvas`), and its slot `+0x90` points to `0x509705D4`. This resolves the actual slot target, but the VCL230 target has no usable TD32 name and its internal GDI calls have not yet been resolved. Record it as `TCanvas VMT +0x90 → 0x509705D4`; do not call it `TextOut` or `TextRect` yet.

### Word field refresh and picture insertion

The exact-head Word field refresh trace completed successfully. It confirms:
- `AddImagesToDoc` calls the `IXMLFieldType` interface at slot +0xB0, converts the returned value, compares it with a static constant at `0x004C0510`, and conditionally dispatches to `GetCaptionItemFont`.
- The static constant's semantic value is not yet decoded; no field name is assigned to it.
- `GetDocFieldIndex` and `FillTwinFields` enumerate Word fields and compare parsed field-key strings against configured member names. Missing required twin-field matches take a non-success path; no fallback substitution is justified.
- `GetXmlFieldInfo` obtains `Range.Get_InlineShapes` and calls `InlineShapes.AddPicture` with a filename.

The filename-list producer/consumer join is closed by the caller/callee stack evidence and independently corroborated by XML run `52593522904` (artifact `18177371666`): `GetCaptionItemFont` creates the `TStringList` at `[EBP-0x24]`; it fetches each accepted path and passes that same path to `ProcessWords`, which passes it to `TImageEnIO.SaveToFileJpeg`; the later `GetXmlFieldInfo` call passes the same list as its `[EBP+0x10]` argument. `GetXmlFieldInfo` enumerates that list through Count slot `+0x14` and indexed-string slot `+0x0C`, converts each path to WideString, then supplies it as `InlineShapes.AddPicture.FileName`. The two AddPicture callsites are alternative control-flow branches, not two sequential insertion passes. This closes accepted path → JPEG destination → Word AddPicture filename. It does not close the exact path-index-to-InlineShape/Range occurrence or the Writer graphic anchor.

## Current conclusion

The native raster pipeline is now better bounded: direction-specific caption font fields, text measurement, bitmap attachment, JPEG save, and the Word AddPicture boundary are evidenced. The remaining blockers are still material:
1. preserve the original SignData segment ordinal separately from the compacted successful-JPEG path index, and resolve the path-indexed nested caption-child selection;
2. disassemble the verified VCL230 `TCanvas +0x90` target `0x509705D4` to identify its actual drawing/GDI behavior;
3. build differential Persian/Arabic wrap tests for the byte-oriented `CharInSet` behavior; bidi shaping, glyph order, and pixel parity remain open;
4. resolve the runtime Word Range bounds and map each resulting InlineShape occurrence to the correct Writer graphic anchor using a same-document fixture, independently for each signer.

No production code change is justified by these artifacts alone. Keep graphic mutation fail-closed and keep PR #81 Draft/open. Do not build packages, installers, or a release as part of this work.


## Superseding exact-head XML and VCL corrections — 2026-12-29

The completed XML artifact for source head `ec8e85ac54e6e836ac8841ccca93ee2e4365a9ef` (run `52593522904`, artifact `18177371666`) independently confirms the path-list ABI already recorded in the later per-field trace notes:

- `GetCaptionItemFont` owns the `TStringList` at local `[EBP-0x24]`.
- The same list is passed to `GetXmlFieldInfo` as `[EBP+0x10]`.
- The callee reads Count and indexed strings from that exact object, then passes each resulting filename to the typed Word `Range.Get_InlineShapes → InlineShapes.AddPicture` sequence.
- The accepted path is also the destination passed by `ProcessWords` to `TImageEnIO.SaveToFileJpeg`.

Therefore the previous wording that the producer/consumer list identity was unresolved is superseded. The remaining unresolved join is not filename provenance; it is the per-path occurrence's exact Range/InlineShape position and its same-document Writer graphic-anchor counterpart. The selected `signText` item index, compact path-list index, original nested caption-child index, and compacted non-empty caption-record index remain separate selectors. No signer identity may be inferred from any of those ordinals.

The exact helper correction is also incorporated above: `0x00403220` is byte-typed `System.Sysutils.CharInSet`, and the two masks are ASCII sets. This is evidence of a native low-byte classification quirk, not evidence of Unicode bidi shaping. The VCL230 Canvas slot is now resolved to address `0x509705D4`, but its method identity and GDI call sequence remain open.

The subsequent PR head `4b8f7fc8bff0f3e004c3c640161a5d0b12c606c5` adds four targeted XML accessor traces (`0x00477A34`, `0x00477B00`, `0x00478568`, `0x004786A4`) to the XML workflow. Those exact-head runs were queued at the time of this note; no result is claimed for them here.
