# Linux signature-image implementation gap and next steps — 2026-12-29

## Scope

This document records the remaining work for the signature-image path only. The native `ProcessWords` pipeline renders the XML `signText` caption onto a signature image; it is **not** the main letter-body text renderer.

The production-code baseline for this analysis remains `8a0ec932e4c9206fe80e849145fc3f6a56e9a76f`. Later branch commits in this investigation add trace tooling, tests, and documentation; they do not yet implement a Linux signature rasterizer or change Writer graphic materialization.

## Existing Linux path

1. `editword_request.py` retains the incoming SignData text and the external-parameter bindings.
2. `word_external_parameters.py` splits each bound parameter using the field separator, decodes the configured Base64 or URL-encoded payload, applies the native decoded-length threshold (`>= 0x400`), and stages accepted raw segments as temporary `.jpg`-suffixed files.
   - `segment_index` is the accepted-path ordinal after the native length gate.
   - `source_segment_index` is the original position in the split source string.
3. `libreoffice_adapter.py` invokes the staging path and passes the staged segments to `_apply_staged_signature_graphics`.
4. `word_assets.py` inventories XML image fields and `signText` caption metadata, including the 32-byte `TCaptionItem` layout and native font-size scaling.
5. `build_staged_writer_graphic_updates` is deliberately fail-closed. It requires a separate rasterized JPEG path, an exact twin-end-anchor match, one accepted segment per field, and an existing Writer graphic to update.

## Confirmed native stages

| Native stage | Address / contract | Current evidence |
|---|---|---|
| External SignData parsing | `TWordViwer.GetCaptionItemFont`, `0x004C19C0` | Selects `paramId=signData`, splits segments, applies the decoded-string length gate, and loads accepted files into ImageEnIO. |
| Caption selection | XML field property literal `signText` | `GetCaptionItemFont` enumerates XML fields and selects caption metadata. This is signature-image caption text, not letter-body text. |
| Caption wrapping and drawing | `ProcessWords`, `0x004C4DBC` | Builds token/fragment and line state, selects RTL/LTR caption font settings, measures text using VCL Canvas `TextWidth`/`TextHeight`, and invokes an unresolved Canvas VMT draw slot `+0x90`. |
| Image metadata adjustment | `EmbedTextToImage`, `0x004C436C` | Uses GEAR32PD load/resolution-get/resolution-set/delete operations. The traced operations adjust resolution metadata; they do not establish pixel resampling. |
| Image-field record production | `FillMSWFields`, `0x004C009C` | Appends 16-byte records to `TWordViwer.FieldsList` (`Self+0xE8`) and `ImgFieldsList` (`Self+0xEC`). |
| Word insertion | `GetXmlFieldInfo`, `0x004BCA88` | Builds a Word Range and consumes an accepted-path `TStringList` in descending index order, calling `InlineShapes.AddPicture`. |
| Separate letter image route | `CreateImageFile` / `PrintWordDoc`, `0x004A0BA8` / `0x004A0A68` | Independent ampersand-delimited JPEG-intermediate/TIFF-output route; do not merge with SignData. |

## Recovered data layouts

### Caption item

`TCaptionItem` RTTI at `0x004B08AC`, size `0x20`:

- `+0x00` fontNameRTL
- `+0x04` fontNameLTR
- `+0x08` fontStyleRTL
- `+0x0C` fontStyleLTR
- `+0x10` fontSizeRTL
- `+0x14` fontSizeLTR
- `+0x18` Align
- `+0x19` VAlign
- `+0x1C` `Text` (UnicodeString); confirmed by the completed RTTI crosswalk below

### WordViewer arrays

`FillMSWFields` confirms 16-byte element strides for both arrays.

- `FieldsList` (`Self+0xE8`): UnicodeString at `+0x00`, byte flag at `+0x04`, UnicodeString at `+0x08`, byte index at `+0x0C`.
- `ImgFieldsList` (`Self+0xEC`): UnicodeString at `+0x00`, byte flag at `+0x04`, per-record `TStringList` object at `+0x08`, dynamic array of 16-bit values at `+0x0C`.
- The per-record list receives an item through `TStringList` VMT slot `+0x30`; its source is obtained through a separate interface call at slot `+0x1C`. The string's exact semantic meaning and the record-index-to-SignData/Word-field join remain unresolved.
- New trace workflows dump the dynamic-array type information at `0x004B0FDC` and `0x004B1014` to resolve the element names and exact member types.

### Wrapping record

`TWrapRecord` is 12 bytes: `LineHeight` at `+0x00`, `Words` dynamic array at `+0x04`, and `Lines` dynamic array at `+0x08`. Its element layouts are `TWord` (12 bytes: `NewLine`, `FText`, `SParts`), `TLine` (8 bytes: `LineWidth`, `LParts`), and `TStrPart` (8 bytes: `dir`, `Text`). The record/stride layout is closed; delimiter classification and complete tokenizer semantics remain unresolved.

## Confirmed Linux implementation gaps

- There is no Linux signature rasterizer module in the current Python package.
- No current code populates `StagedExternalParameterSegment.rasterized_path`; the adapter therefore cannot pass the staged raw payload through the required rasterized-output contract.
- The generic staged mapping path still targets existing Writer graphics only. A separate adapter primitive, `insert_writer_graphic_at_docproperty_result_end`, now inserts an `AS_CHARACTER` graphic at an explicitly named custom DocProperty result end and verifies its anchor after insertion. A real UNO integration test exercises this primitive. It is not yet invoked by the automatic SignData path because the segment-to-field join and rasterized output are not ready; it also handles one image per named field, not multiple images within one field.
- The current mapping deliberately rejects multiple accepted segments per field and ambiguous Writer graphics. It must remain fail-closed until the native record/order crosswalk is established.
- `SignTextFieldMetadata` extraction exists, but the join from `signText.sourceId` to a specific image record/segment is not yet established.

## Active unresolved native dependencies

- The concrete `TWordViwer` VMT candidate at `0x004B10A4` has a raw slot `+0x38` target of `0x0F7C0000`. That target is not mapped in `EmwatMethods.bpl1`; a TD32 trace against that module therefore cannot resolve it.
- The parent VMT candidate at `0x0062EEA4` also needs ownership and layout confirmation.
- The archived installer BPL inventory is being scanned for the PE image ranges owning `0x0F7C0000` and `0x0062EEA4`.
- The original `PKIECtrl23.bpl`, `vcl230.bpl`, and `rtl230.bpl` are being extracted for VMT recovery. Still unresolved: ImageEnIO dynamic selector `-20`, Canvas draw slot `+0x90`, and exact RTL stream/string-list virtual slots.

## Next implementation sequence

1. Resolve the two external VMT target addresses to their owning archived BPLs; inspect the matching VMTs and TD32 methods.
2. Finish the `ImgFieldsList` element RTTI and trace the interface slot `+0x1C` source value to its actual Word/XML accessor.
3. Prove the join: accepted SignData segment → `ImgFieldsList` record → Word field/Range → Writer twin-field range. Preserve accepted/source ordinals separately.
4. Port the native caption pipeline: font selection, tokenization, wrapping, line placement, Canvas drawing, and image-resolution metadata. Use the existing RTL/LTR font and `TCaptionItem` metadata; do not rasterize the letter body.
5. Implement Writer graphic insertion at the exact mapped text range, not only replacement of a pre-existing graphic. Derive image dimensions and placement from the rasterized result and native field contract.
6. Validate one- and two-signer cases, caption/no-caption cases, RTL/LTR, skipped undersized source segments, and multiple letters in one session. Keep ambiguous mappings fail-closed.

## Release boundary

No final package, offline installer, or Release has been built. PR #81 remains Draft/open and unmerged. Do not merge or publish a release without explicit user authorization.


## 2026-12-29 StrToAlign index roles narrowed

The native `GetCaptionItemFont → StrToAlign` call frame now distinguishes the index domains precisely:

- EDX is the signText item index already matched by `type == signText` and `fieldId == IXMLFieldType.id`.
- ECX is the current accepted-path/TStringList index.
- `StrToAlign` uses EDX to select the matched signText item and ECX to select a path-specific nested collection beneath it.
- Within that selected collection, `[EBP-0x0B]` is the original child index; `[EBP-0x0C]` is the compacted non-empty `TCaptionItem` output index. Empty children advance only the original child index.

This proves that path index, original child index, and compacted caption index are distinct. The Linux model must keep `segment_index` separate from `source_child_index`. The remaining parser uncertainty is the exact serialized-XML tree representation of the path-indexed nested interface collection; the current parser therefore remains conservative and no new segment-to-child mapping is enabled yet.

The native JPEG filename chain is already closed by the same-path trace: the local `TStringList` is passed to `GetXmlFieldInfo`, enumerated with Count/Get, and each filename is supplied to `InlineShapes.AddPicture`. The unresolved Linux work is now the caption rasterizer (ImageEn/VCL geometry, resolution, fonts and RTL text shaping) plus the final Word InlineShape-to-Writer graphic occurrence/anchor join. No production Writer mutation or release is enabled.


## 2026-12-29 LibreOffice Draw rasterization feasibility proof

A headless UNO prototype now proves that the already-installed LibreOffice runtime can compose a bitmap graphic and a Persian RTL caption into one JPEG without Pillow or ImageMagick in the application path:

- Create a Draw document with a 760×260 page.
- Load a source SVG through `com.sun.star.graphic.GraphicProvider` and place it as a `GraphicObjectShape`.
- Add a `TextShape`, set its text, font, right paragraph alignment and `WritingMode=RL_TB`.
- Export through `draw_jpg_Export`.

The prototype produced a valid 760×260 JPEG (6,966 bytes) containing both the signature-like bitmap and the RTL caption. A gated integration test, `test_draw_uno_can_rasterize_signature_bitmap_with_rtl_caption`, has been added to `python/tests/test_libreoffice_integration.py` to preserve this capability in the real UNO test lane.

This is a feasibility result, not a production rasterizer: it does not yet reproduce ImageEn/VCL wrapping, baseline placement, DPI/font scaling, or the native per-caption layout. The test container lacks B Nazanin, B Titr and Times New Roman, so the prototype used DejaVu Sans; final font resolution must honor the optional installed fonts. No automatic Writer mutation was enabled.


## 2026-12-29 ImageEn resolution, font scale and wrap-record trace

The new ImageEn/VCL crosswalk closes part of the resolution and font-scale call sequence needed by a Linux rasterizer; it does not yet establish a complete native resolution conversion contract:

- Do not confuse `TWordViewer.GetImageResolution` at `0x004C2DE0` with image DPI. Its string table is `right`, `center`, `left`, `top`, `middle`, `bottom`; it returns alignment ordinals 1–6 for `StrToAlign`.
- `EmbedTextToImage` at `0x004C436C` calls GEAR32PD `IG_image_resolution_get` and `IG_image_resolution_set` through helpers `0x004AFF08` and `0x004AFF10` (with separate load/delete operations). The native getter carries four rational components (X numerator/denominator and Y numerator/denominator) plus a unit selector. The trace confirms conversion branches for raw unit selectors 2 and 4 and a write using selector 3, but the complete denominator arithmetic, exact enum semantics, and version-specific GEAR ABI are not yet established. Do not describe selector 3 as inches/DPI or the conversion as a complete X/Y normalization until those points are resolved. `GetCaptionItemFont` consumes the resulting X numerator/scalar and skips `ProcessWords` when that scalar is zero; the native zeroing/threshold path remains a separate traced guard.
- The normalized X-DPI scalar is passed into `ProcessWords`; its tail calls `TIOParamsVals.SetDpi` (IAT `0x00630ECC`) before `SaveToFileJpeg`.
- `ProcessWords` obtains the source bitmap width and height through the `TWordViewer` image-view object at `+0x44`. At `0x004C4E27–0x004C4E2F` it computes `scale = image_width_px / scalar` and stores it as binary32 `Single`. That value is passed to `GetCaptionItems`, where the selected XML font size is multiplied by the `Single` and rounded with Delphi `System.Round`. The `native_caption_font_scale(image_width_px, dpi)` helper mirrors this downstream scalar calculation. `normalize_gear32pd_resolution` remains provisional: it accepts scalar X/Y values and does not model the native four rational components, so it is not a complete GEAR32PD mirror and must not be wired as one.
- The wrap builder uses `TBitmap.GetCanvas`, `TCanvas.SetFont`, `TCustomCanvas.TextWidth` and `TextHeight`. The corrected `TWrapRecord` layout is `LineHeight` at `+0`, `Words` at `+4`, and `Lines` at `+8`; see the typed record correction below. Empty text children are skipped while the source child index remains distinct from the compacted caption-array index.
- The final canvas draw dispatch at VMT offset `+0x90` has the argument shape of `TCanvas.TextOut`, but its exact VCL slot name remains a candidate pending the VCL graphics VMT crosswalk. The line/word measurements and font scale are now bounded; exact baseline placement and the complete text-run classification are still open.

The UNO Draw feasibility test currently exports at 96 DPI by default (JFIF density 96×96). A production renderer must preserve the native source DPI as well as the original pixel dimensions; the test does not yet prove the final DPI metadata rewrite or ImageEn/VCL pixel parity. No automatic Writer mutation is enabled.



## Exact-head correction: caption and wrapping record types (2026-12-29)

The earlier provisional layout notes above are superseded by the completed typed RTTI/StrToAlign crosswalk on the same investigation line:

- `TCaptionItem` is exactly 0x20 bytes. Its final member at `+0x1C` is `Text` (UnicodeString); it is not an unnamed/reserved dword.
- `TWrapRecord` is 12 bytes: `LineHeight` at `+0x00`, `Words` dynamic array at `+0x04`, and `Lines` dynamic array at `+0x08`.
- `TWord` elements are 12 bytes (`NewLine` +0, `FText` +4, `SParts` +8); `TLine` elements are 8 bytes (`LineWidth` +0, `LParts` +4); `TStrPart` elements are 8 bytes (`dir` +0, UnicodeString `Text` pointer +4).
- These layouts close the record schema and array-stride uncertainty, but do not decode all delimiter/classification semantics, line-height accumulation, or the Canvas virtual draw target at `+0x90`.

The exact PR-head trace also confirms the GEAR helper import names: `0x004AFE88` is `IG_load_file`, `0x004AFF08` is `IG_image_resolution_get`, `0x004AFF10` is `IG_image_resolution_set`, and `0x004AFEB8` is `IG_image_delete`. The decorated TD32 labels at the first and last addresses disagree with their IAT targets; use the imported target names. The GEAR unit-enum/version and full rational-denominator contract remain open.

The active implementation blockers are therefore not the caption/wrap record sizes or the native JPEG path identity. They remain: (1) reproduce the native token classification, line geometry and Canvas drawing operation with correct RTL/font/DPI behavior; (2) resolve the path-indexed caption-child collection semantics; and (3) prove the exact Word InlineShape occurrence to Writer graphic anchor join for each accepted segment. The current Linux package still does not populate `rasterized_path` through a production-equivalent rasterizer, and automatic SignData graphic mutation remains disabled.


## Exact-head WrapText control-flow refinement — 2026-12-29

The completed `WrapText` procedure trace (`0x004C468C–0x004C49EB`) narrows the tokenizer without guessing the unresolved classifier:

- The first pass splits the source UnicodeString using a one-character space delimiter at `0x004C49A8`. It appends each resulting token to the `Words` dynamic array; each `TWord` record has the 12-byte stride already documented.
- The second pass walks each word's UTF-16 code units and calls helper `0x00403220` with the current code unit in EAX and a string-constant pointer in EDX. A positive result controls a part boundary; subsequent code copies the intervening substring into an 8-byte `TStrPart` record and sets its classification byte.
- A further per-character scan calls the same helper with a second constant pointer at `0x004C49CC`; its result controls another part-boundary path. The current string extractor cannot decode either constant at `0x004C49AC` or `0x004C49CC`, and the requested helper address has no TD32 procedure record in the analyzed module. Therefore the exact character classes (for example punctuation, bidi controls, or whitespace classes) are **not** identified yet.
- This confirms a two-stage tokenizer after space splitting, not a simple whitespace-only wrapper. It does not establish Unicode bidi shaping or the exact semantics of the part `dir` byte.

The ImageEnIO, StrToAlign/Range, WordXP dispatch, FieldId, and WordXP COM helper workflows completed successfully on the preceding exact head. The XML-field trace is still running; the UNO workflow currently has no job record. Focused signature contract tests passed on commit `69f4f51fae16b78bb5671580921b720b587b1fc3`; package and installer workflows remain skipped by design. No production rasterizer or Writer graphic mutation was added.


## Exact-head VCL/ImageEnIO VMT sweep — 2026-12-29 (`952f1d0`)

The ImageEnIO/VCL crosswalk workflow (`52536688341`) completed successfully on the exact PR head `952f1d0fae9ec31cc8779773acc865d56240923d` and uploaded artifact `18151641828`. The expanded VMT scan again found no verified class VMT through the available class-name RTTI-pointer route for `TCanvas`, `TCustomCanvas`, `TBitmap`, `TFont`, `TStringList`, or `TStrings`. Apparent address-shaped entries in the broad scan are not sufficient to assign a VMT or method without a coherent Delphi VMT header and class identity.

Consequently, this exact-head rerun does **not** resolve the three outstanding dispatches: bitmap slot `+0x6C` in the bitmap-adjustment helper, Canvas slot `+0x90` in the final caption draw, or the local string-list slot `+0x3C` used when adding generated paths. The trace also keeps `letterImages` TIFF generation separate from the `signData`/`ProcessWords` JPEG route. No VCL method names are inferred from the unresolved slots, and no production rasterizer or Writer mutation was introduced.

The same exact-head CI refresh reports WordXP document dispatch (`52536688445`) and focused signature contract tests (`52536688377`) successful. The XML field trace (`52536688494`) remains in progress at the IXMLFieldType/IXMLAttributeType accessor step; LibreOffice UNO integration (`52536688439`) remains pending with no job records. Debian package and Ubuntu offline-installer workflows are skipped by design. PR #81 remains open and Draft; no package, merge, or release was created.


## Exact-head field-refresh and COM-helper crosswalk — 2026-12-29 (`889a1f2`)

Two additional exact-head analyses completed on PR head `889a1f27f9693e6d71988d8d003f38e440f44d22`:

- Word field print-refresh trace `52537526511` completed successfully (artifact `18150283766`). Its `GetDocFieldIndex` call-site scan identifies one direct caller of `AddImagesToDoc`, at `0x004C0A5D`. In that caller, the call is behind the nonzero image/field branch and a positive result from `FillTwinFields`; the returned Boolean is checked immediately afterward. `AddImagesToDoc` itself performs an XML-field lookup/guard and calls `GetCaptionItemFont` only on the branch where that guard does not short-circuit. This narrows the native caption rasterization entry condition: it is conditional field-refresh work, not an unconditional pass over every document field. It does not establish a signer-specific Writer anchor or prove that every image in the input list is a signature.
- WordXP COM helper trace `52537526587` completed successfully (artifact `18151756499`). The helper/package crosswalk includes the RTL package's `TStringList`/`TStrings` exported class and method symbols, but it does not provide a coherent class VMT or assign the unresolved virtual slots in `TWordViwer`/the rasterizer. Generic Delphi interface helper addresses such as `0x00403480`, `0x00403488`, and `0x00403510` have no TD32 procedure boundary in this module; their bounded call windows are not sufficient to rename them as a particular COM property or VCL method.

At this exact head, StrToAlign/Range (`52537526588`) and ImageEnIO (`52537526620`) remain in progress; XML field trace (`52537526464`) remains in progress; UNO (`52537526456`) is pending with no job records. Signature contract tests (`52537526603`) are successful. This update is documentation-only; no production rasterizer, image mutation, package build, merge, or release was performed.


## Exact-head UNO failure diagnosis and CI dependency correction — 2026-12-29 (`f2809a1`)

The LibreOffice UNO workflow on PR head `f2809a1cb26b2ae434c118fbe079aadd1939736b` completed with one error in run `52539314626`, job `162605765796`. The test summary was 56 tests with 1 error. The failing test was the isolated Draw raster-composite feasibility gate, at `test_libreoffice_integration.py:1934`, where `loadComponentFromURL("private:factory/sdraw", ...)` returned `com.sun.star.lang.IllegalArgumentException: Unsupported URL ... type detection failed`.

The workflow setup installed only `libreoffice-writer` and `python3-uno`; it did not install the LibreOffice Draw component required by the test's `private:factory/sdraw` document factory. The other 55 tests passed, including the real Writer inline-graphic insertion tests, two-signer cached-graphic mapping, two-signer RTL partial-mapping rejection, and the loopback bridge integration.

The CI workflow now explicitly installs `libreoffice-draw` alongside Writer and Python UNO. This is a CI dependency correction, not a production code or renderer change. The workflow must rerun on the new commit before this is considered fixed. No automatic rasterizer, Writer mutation, package build, merge, or release was introduced.


## Exact-head line-height helper closure and current validation — 2026-12-29

- The previously unresolved `0x004035D0` call is now identified as `rtl230.bpl!System.Math.Max(Integer, Integer)` by the exact branch-head StrToAlign/Range run `52583789356` (artifact `18172290819`, head `6983e6a2ef2abe0a85d498e2968fe695c2fba04d`). In the wrap-record producer, native `TWrapRecord.LineHeight` is updated as the maximum of its current value and each measured fragment's `TCustomCanvas.TextHeight`. See `WORD-PROCESSWORDS-WRAPRECORD-LAYOUT-AND-LINE-METRICS-2026-12-29.md` for the call-frame evidence.
- This closes one line-metric helper only. It does not close the native token-classification sets, final Canvas draw VMT slot `+0x90`, RTL shaping/font parity, or a production rasterizer.
- On exact head `6983e6a`, the signature-image contract workflow (`52583789366`), LibreOffice UNO integration (`52583789447`), Python bridge workflow (`52583789454`), ImageEnIO crosswalk (`52583789550`), and StrToAlign/Range trace (`52583789356`) all completed successfully. The bridge artifact reports 576 discovered tests, with 20 skipped in that lane; the separate UNO integration lane succeeded. The XML field trace (`52583789367`) was still running at this checkpoint.
- The current implementation remains intentionally fail-closed: raw signData payloads are staged, but `rasterized_path` is not populated by a production-equivalent renderer and the adapter returns `skipped_no_exact_mapping` rather than mutating Writer graphics. No claim of visible signature output is made.

## Exact PR-head validation checkpoint — 2026-12-29 (`8df4a08838e7c199f8a9cd75890cd8edb2316d4b`)

The following GitHub Actions runs were returned for this exact PR head:

- Focused signature-image contract: run `52587143804`, success; **147 passed**.
- LibreOffice UNO integration: run `52587143783`, success; **56 tests** completed.
- Python bridge: run `52587143881`, success; **576 tests, 20 skipped**, and the separate metadata diagnostics suite **18 passed**. The skipped tests are optional LibreOffice integration cases in this Python-only lane; the separate UNO workflow above is the integration result.
- TWordViewer VMT slot trace: run `52587143792`, success; artifact `18172427033`. The concrete `TWordViwer` class/instance size is reconfirmed; its raw `+0x38` target remains outside the file-backed PE image and the parent-VMT candidate remains invalid/unverified.
- WordXP COM helper trace: run `52587143845`, success; artifact `18172177844`.
- FieldId DOM crosswalk: run `52587143846`, success; artifact `18173076131`.
- Word field print-refresh trace: run `52587143806`, success; artifact `18173142145`.
- Explicit FieldId contract trace: run `52587143826`, success; artifact `18173041319`.
- XML field trace: run `52587143897`, still in progress at checkpoint; 9/36 steps completed. Its only uploaded artifact is intermediate XML VMT heads (`18173910624`), not the completed field/collection trace.
- ImageEnIO helper crosswalk: run `52587143772`, still in progress; 7/18 steps completed, no final artifact yet.
- StrToAlign/Word Range-bound trace: run `52587143976`, still in progress; 6/11 steps completed, no final artifact yet.
- Debian package and Ubuntu offline-installer workflows were skipped by design. No package or installer was produced.

The intermediate XML VMT artifact inventories WordConfig/WordRequest XML class candidates, but does not establish the outstanding `TDocumentCProperty` record layout or the SignData segment-to-AddPicture filename join. The three active trace workflows remain independent workstreams; their successful completion is not inferred from partial artifacts.

No production renderer, automatic Writer graphic mutation, merge, package, or Release was performed. The implementation remains fail-closed until rasterized output and the exact same-document Writer anchor association are proven.


## 2026-12-31 cross-route reconciliation and implementation gate

This addendum reconciles the signature-image findings with the separate letterImages route. It does not supersede the exact-head call-frame evidence cited above.

### Confirmed separation

TScanDocument.PerformMethod reads four distinct request values: wordConfig, wordBody, letterImages, and signData. They are passed to LoadDocument as separate inputs. Do not route letterImages through the SignData segment decoder or treat signData as the whole-letter image collection.

### SignData output chain — closed only at filename-list level

The same local TStringList in GetCaptionItemFont is passed to ProcessWords and then to GetXmlFieldInfo. ProcessWords attaches a VCL TBitmap to TImageEnIO, paints caption text through Canvas measurement/draw operations, sets output DPI, and saves JPEG to the path. GetXmlFieldInfo consumes that path list and calls Word Range.Get_InlineShapes → InlineShapes.AddPicture.

This proves the list/path producer-consumer join. It does not prove the semantic association between a particular source SignData segment, signer, nested caption child, Word InlineShape occurrence, and final Writer anchor. Keep all selector domains separate as documented in the 2026-12-30 reconciliation.

### SignData parser/decoder cautions

- The native 0x400 threshold is applied to the native decoded string length in UTF-16 code units at the traced SignData gate. A Python byte-length proxy is not exact parity.
- The URL-encoded branch includes percent decoding (%HH), plus-to-space conversion, trimming, and a UTF-8 decode boundary. The exact ANSI code-page and malformed UTF-8 behavior remains open.
- A separate Base64Decode wrapper is proven in the letterImages path. The Base64-related SignData branch is not yet proven to be a Base64 decoder. Do not share decoder assumptions across these paths.
- A .jpg filename suffix is not proof of JPEG input bytes. In the SignData route, JPEG is produced later by ImageEnIO; in the letterImages route, CreateImageFile writes a string buffer to a .jpg-suffixed file, and its payload format remains unresolved.

### Rasterizer and Writer boundary

The native SignData caption path is not the letter-body renderer. ProcessWords rasterizes caption text onto a signature image using VCL Canvas font selection, TextWidth/TextHeight measurements, wrapping/line metrics, placement, DPI, and JPEG output. A substitute that merely inserts the raw source image or paints one unmeasured text string is not equivalent.

The existing Linux UNO Draw prototype demonstrates that an RTL caption and bitmap can be exported together as JPEG. It is feasibility evidence only; it does not establish native ImageEn/VCL parity for font metrics, wrapping, baseline, DPI, or pixel output. Production rasterized_path remains unpopulated by a parity-qualified renderer. Automatic Writer mutation must remain fail-closed until the same-document occurrence-to-anchor join is demonstrated.

### ImageGear LZW extension boundary

IGLZW32S.DLL is an ImageGear extension with GIF detection/header/page-count/read/thumbnail-read/write exports and a TIFF LZW procedure export. This identifies supported extension capabilities, not proof that every SignData payload passes through the DLL. The message strings “igLzw32s.Dll loaded/unloaded”, “Image files have have invalid format, Length of buffer is : %d”, and “ValidateImage FAILED” are useful instrumentation anchors. Their exact emitting callsites and the buffer's provenance still need a bounded caller trace before assigning the failure to the DLL or to a specific input representation.

### Required test matrix before enabling mutation

1. One signature image with caption; one without caption.
2. Two signers, with independent captions and one/two image payloads as supported by the source fixture.
3. One source SignData field containing multiple segments; include both accepted and below-native-threshold segments.
4. RTL and LTR caption text, mixed-script text, and long words that exercise wrapping.
5. Letter with text plus one independent letterImages image.
6. Letter with multiple independent letterImages images.
7. Image-only letter (no ordinary body text) and multi-page TIFF candidate, with page count/order recorded rather than inferred.
8. Multiple documents in one session; verify no path, image, or anchor crosses document boundaries.

For each fixture record only privacy-safe structural metadata: document identity token, input family, item/segment count, accepted/rejected counts, dimensions, DPI, format detection result, Word InlineShape count, Writer graphic count, anchor type/offset, and outcome. Do not collect letter body text, image bytes, credentials, or service endpoints in general diagnostic reports.

### Current status

- Native SignData raw-payload staging exists on the PR branch; visible signature parity is not established.
- Filename-list identity to Word AddPicture is established; semantic segment/signer/anchor mapping remains open.
- letterImages has an independent TIFF and per-item file path; the written file's true format and UI presentation semantics remain open.
- ImageGear LZW/GIF/TIFF capabilities are statically documented; runtime use for the failing SignData fixture is not proven.
- No production rasterizer parity, automatic Writer graphic mutation, package, installer, merge, or Release is claimed by this addendum.


## Exact PR-head validation checkpoint — 2026-12-31 (`530ed842a2e123aff59200a2faae9b5f36f8db8a`)

- Focused signature-image/Writer mapping tests: **147 passed** (run `52914591944`).
- Bridge transport: **576 passed / 20 skipped**, plus **18 diagnostics tests passed** (run `52914591903`). The 20 skips include optional GTK and LibreOffice integration tests because those dependencies are not installed in the bridge job.
- Dedicated UNO integration (`52914591912`) was still installing Writer/Draw/UNO dependencies at this checkpoint; no UNO pass is claimed here.
- ImageEnIO, StrToAlign/Range, explicit FieldId, and XML field traces remained in progress. The latest trace completion statuses must be checked before treating any artifact as reviewed evidence.

No new runtime behavior is enabled by this checkpoint. The SignData source-segment to Word InlineShape to Writer anchor mapping, image-only and multi-image letter fixtures, and rasterizer pixel parity remain unresolved. Package/installer workflows are skipped by design; no merge or release.


## PR #81 validation refresh — exact head 3397e130 (2026-12-31)

PR #81 exact head at this checkpoint: `3397e13078b8c95c1c8baa3077d9ded97814b9f3`. The PR remains open and Draft; no merge or release occurred.

- Focused signature-image contract: **147 passed** (run `52917524417`).
- Python bridge: **576 tests, 20 skipped**, plus **18 diagnostics passed** (run `52917524550`). The skipped tests require optional GTK/LibreOffice dependencies unavailable in that lane.
- Dedicated LibreOffice UNO: **56 passed** (run `52917524422`).
- WordXP dispatch, Word field print-refresh, TWordViewer VMT, and FieldId DOM trace workflows completed successfully (runs `52917524651`, `52917524423`, `52917524419`, `52917524441` respectively).
- ImageEnIO, XML field, WordXP COM helper, StrToAlign/Range, and explicit FieldId traces remained active at the checkpoint (runs `52917524413`, `52917524420`, `52917524450`, `52917524402`, `52917524580`).

Code review reconfirmed that `_apply_staged_signature_graphics` intentionally leaves existing Writer graphics untouched and reports `signature_segment_occurrence_mapping_unverified`. This is the current safety boundary, not a completed signature fix. A range-only or frame-co-residence candidate is not sufficient to associate a specific native SignData accepted-path entry with a Writer graphic.

No production rasterizer, automatic signature-image replacement, package, offline installer, merge, or Release is enabled by this checkpoint. The remaining acceptance blockers are real same-document segment/InlineShape/Writer-anchor correspondence, native-equivalent caption rasterization and persistence after save/reopen, plus separate image-only and multi-image letter fixtures for the independent `letterImages` route.
