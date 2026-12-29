# PR #81 exact-head decoder and raster crosswalk — 2026-12-29

## Source identity and validation

All workflow runs below were returned by GitHub for commit `459a0a197801dae2c7daa14b19e6200a346c6014` on branch `fix/signature-sign-data-path-contract-20261219`. The two completed static-trace artifacts also record that exact `head_sha`.

- ImageEnIO/VCL crosswalk: run `52585512427`, success; artifact `18171677824`.
- StrToAlign/Word Range trace: run `52585512380`, success; artifact `18173475211`.
- XML field trace: run `52585512361`, still in progress at the time of this record; intermediate XML VMT artifact `18173130847`. No final XML trace result is claimed here.
- Focused signature-image contract tests: run `52585512867`, success; log reports **147 passed**.
- LibreOffice UNO integration: run `52585512418`, success; log reports **56 tests** completed.
- Python bridge: run `52585512292`, success; log reports **576 tests, 20 skipped**, plus **18 metadata diagnostics tests passed**. The 20 skips are optional LibreOffice integration tests in this Python lane; the separate UNO workflow above is the real UNO validation.
- WordXP COM helper, WordXP document dispatch, Word field refresh, explicit FieldId, FieldId DOM, and TWordViewer VMT workflows also completed successfully on the queried commit. Their success is trace execution evidence, not proof of rendered signature parity.

The Debian package and Ubuntu offline-installer workflows were skipped. No package, installer, Release, merge, or production renderer change was made.

## New decoder evidence

### Percent/form decoder

The procedure at `0x00455314` is a byte-oriented percent/form decoder based on its control flow:

- A `%` marker consumes the next two input bytes and routes them through the hexadecimal-pair conversion helpers before appending the decoded byte.
- A `+` marker appends a space.
- Other bytes are copied to the output.
- The procedure is called from `TWordViwer.SetFieldValue` at `0x004BFE00` and from additional Word field paths.

This establishes the observed percent/form transformation. It does not by itself establish that every SignData segment follows this path, nor does it establish UTF-8/Unicode parity for non-ASCII payloads.

### Base64 routine crosswalk

The exact-head StrToAlign artifact includes the TD32 caller identity `@Base64@Base64Decode` at `0x0047383B`. The wrapper at `0x004735C4` calls the routine beginning at `0x00473828`, so `0x004735C4` is the observed wrapper to the Base64Decode routine.

Direct callsites include:

- `Createtiff.SeparteImages` at `0x004A05EF`, where the encoded image string is passed through `0x004735C4` and the decoded result is assigned back to the source string.
- `TWordViwer.StoreFieldValuesForPrint` at `0x004BFFDC`.

The wrapper at `0x004735D0` calls `0x004738CC`, whose TD32 identity is `@Base64@Finalization`; it must not be mislabeled as Base64Decode.

This closes the Base64 helper naming and the separate `letterImages` callsite. It does **not** prove that the SignData caption path uses the same decoder. The `signData → GetCaptionItemFont → ProcessWords` decoder and exact segment byte/Unicode length semantics remain a separate unresolved boundary.

## Separate letterImages pipeline

The ImageEnIO artifact contains complete procedure traces for:

- `Createtiff.SeparteImages`: `0x004A0148–0x004A0A67`.
- `CreateImageFile`: `0x004A0BA8–0x004A0E87`.
- `PrintWordDoc`: `0x004A0A68–0x004A0BA7`.

The first routine iterates the separate `letterImages` input and performs the Base64Decode call described above. The CreateImageFile routine processes each extracted image entry and calls helpers `0x00455108` and `0x004735D0`; the latter is the Base64 unit finalization wrapper, not the decoder. PrintWordDoc creates a temporary file through a TFileStream-like constructor/method call sequence. The `.jpg` suffix alone does not establish that the written buffer is JPEG-encoded.

Keep this route separate from the SignData caption rasterizer. No evidence in this artifact joins the TIFF-oriented `letterImages` outputs to the SignData JPEG list or to a signer-specific Writer graphic.

## Remaining raster/VMT boundary

The expanded ImageEnIO/VCL VMT scan still finds no verified VMT candidate for `TImageEnIO`, `TImageEnMIO`, `TStringList`, `TStrings`, `TBitmap`, `TCanvas`, or `TFont`.

Accordingly, these slots remain unresolved:

- `TStringList/TStrings +0x3C` in the native filename-list consumer.
- `TBitmap +0x6C` in the bitmap adjustment path.
- `TCanvas +0x90` in the final caption drawing path.
- ImageEn dynamic selector `-20`.

Do not assign method names to these slots from offset shape or unverified candidate VMTs.

The StrToAlign rerun also re-confirms that the two 32-byte WrapText classifier masks are present at `0x004C49AC` and `0x004C49CC`, while the called character-class helper `0x00403220` resolves outside the file-backed PE image. The mask contents and ASCII memberships are recorded by the existing rasterizer contract; Persian/non-ASCII classification, bidi shaping, and pixel parity remain open.

## Implementation consequence

No production change is justified by these traces alone. Keep automatic Writer graphic mutation fail-closed. The next required evidence is the completed XML trace's SignData segment-to-temporary-file path, followed by an exact same-document join from the generated raster file through the Word Range/InlineShape to the correct Writer graphic anchor. Until that is proven, do not infer signer identity or graphic assignment from order, index, filename suffix, or payload size.

## Additional exact-head COM and TWordViewer VMT checks

- WordXP COM helper run `52585512326`, artifact `18172311911`, confirms the local helper thunks: `0x00403488 → System.Variants.DispInvoke`, `0x00403510 → VarFromDisp`, `0x00403528 → OleVarFromVar`, and `0x00403480 → VarClr`. This validates generic late-bound COM helper identities only; it does not identify the dispatch member ID/name or make the Word Range path equivalent to the separate document-level InlineShapes path.
- TWordViewer VMT run `52585512309`, artifact `18173220491`, confirms the class-name bytes `TWordViwer` at VMT candidate `0x004B10A4` and instance size `0x11C`. Its raw slot `+0x38` target remains `0x0F7C0000`, outside the file-backed PE image. The proposed parent candidate at `0x0062EEA4` has inconsistent/non-VMT field values and is not accepted as a verified parent VMT. No method is assigned to slot `+0x38`.

These checks narrow the COM/VMT uncertainty but do not change the remaining SignData decoder, rasterizer, or Writer-anchor blockers above.

## Exact-head StrToAlign/Range rerun — run `52587143976`

- Source head: `8df4a08838e7c199f8a9cd75890cd8edb2316d4b`; run succeeded and uploaded artifact `18173191596`.
- The artifact re-captures the full `GetCaptionItemFont` body and its `StrToAlign` call boundary. In the native SignData loop, the value returned from helper `0x004BFDB0` is passed to helper `0x00401260`; the returned integer is compared with `0x400`, and only the accepted branch passes that same value to `0x004C17CC` for temporary-file creation.
- This establishes the ordering of the native gate relative to `0x004BFDB0` and `0x004C17CC`. The semantic identity of `0x00401260` and the complete transform performed by `0x004BFDB0` are not established by this artifact alone. In particular, do not assume the comparison is byte length or UTF-16 code-unit length until the helper crosswalk confirms it.
- The XML workflow on this head also traces `0x00401260` and `0x004BFDB0`; that workflow is still running. Its results are required before changing the Python gate or decoder.
- The artifact includes the Range-scoped Word insertion sequence and WordXP Document.Content/Paragraphs interface call windows. These do not replace the already established Office 10 Range.Get_InlineShapes/AddPicture typelib crosswalk and do not resolve the generated-JPEG-to-Writer-anchor join.

At the latest poll on this source head, the XML field trace was 13/36 steps (active: IXMLFieldType/IXMLAttributeType accessors), ImageEnIO was 8/18 (active: separate `letterImages` file-generation pipeline), and StrToAlign/Range had completed successfully. These progress figures refer to the source-head workflows, not the subsequent documentation commit.

## Exact-head ImageEnIO/VCL rerun — run `52587143772`

- Source head: `8df4a08838e7c199f8a9cd75890cd8edb2316d4b`; run completed successfully across all 19 steps and uploaded artifact `18171354898`.
- The expanded trace rechecked the ImageEnIO imports, `ProcessWords` canvas helpers, the native `letterImages → SeparteImages → CreateImageFile/PrintWordDoc` route, and the VCL/RTL symbol/VMT candidates.
- The separate `letterImages` path remains distinct: `SeparteImages` consumes its own input and collection, then `CreateImageFile` calls the `0x004735D0` wrapper. The companion StrToAlign artifact identifies that wrapper as Base64 unit finalization, not Base64Decode. The `.jpg`-like filename suffix and the `PrintWordDoc` stream-like write do not prove the actual byte format or a SignData JPEG association.
- The expanded VMT scans still find no verified `TStringList`/`TStrings` VMT and no verified `TBitmap`, `TCanvas`, `TCustomCanvas`, or `TFont` VMT. Therefore list slot `+0x3C`, bitmap slot `+0x6C`, Canvas draw slot `+0x90`, and ImageEn dynamic selector `-20` remain unresolved. Candidate bytes belonging to `TfrmSimpleImageEditor` are not accepted as a `TStringList` VMT.
- This successful static trace does not establish pixel output, font/DPI parity, or a signer-specific Writer anchor. No production rasterizer or graphic mutation is enabled.

At the subsequent poll, the XML field trace from the same source head remained in progress at 16/36 steps, with the native Word field-to-InlineShape update pipeline active. Its final result is still required to reconcile the generated JPEG list with the AddPicture filename list.


## Exact-head helper identity correction — run set on `d78f7b4d05cefbf45ac351b278d6bba18dd8ddc8`

The earlier note that the semantic identity of `0x00401260` was unresolved is superseded by two independent artifacts from the same exact PR head:

- StrToAlign/Range run `52588459007`, artifact `18173981860`, shows the native SignData gate call sequence: the value produced by `0x004BFDB0` is passed to `0x00401260`; its EAX result is compared with `0x400`; the accepted branch passes the same value to `PrintWordDoc` at `0x004C17CC`.
- WordXP COM helper run `52588459087`, artifact `18172627771`, crosswalks the exact local thunk `0x00401260` to IAT `0x0062ED28`, which resolves to `rtl230.bpl!@System@@UStrLen$qqrx20System@UnicodeString`.
- The StrToAlign helper listing independently shows the thunk instruction `0x00401260: jmp [0x0062ED28]`. This closes the local-thunk-to-IAT association, not merely a nearby import-table candidate.

Therefore the native `0x400` gate measures the length of the UnicodeString returned by `0x004BFDB0` (Delphi UnicodeString length units / UTF-16 code units), not the byte length of a Python `bytes` object. The gate's position before `PrintWordDoc` is also confirmed. Do not equate that UnicodeString length with decoded payload byte length until the exact output representation and conversion behavior of `0x004BFDB0` are established. `PrintWordDoc` subsequently converts the accepted UnicodeString to AnsiString before writing the stream buffer; this later conversion does not change what the earlier gate measured.

Implementation consequence: the current Python property `meets_native_minimum_size` is explicitly documented as a byte-length proxy and is not yet a faithful implementation of the native gate for all possible payload encodings. Do not silently relabel it as exact parity. The next decoder task is to recover the complete `0x004BFDB0` transform and the UnicodeString-to-AnsiString byte mapping, then update the gate and boundary tests together. No production code change is made by this documentation correction.

The XML field trace run `52588459075` on this exact head has advanced through the native field-to-InlineShape update method trace and is currently processing Word picture insertion interface calls; its final artifact is not yet available. The separate ImageEnIO run `52588459104` and StrToAlign run `52588459007` both completed successfully on this head. Debian package and Ubuntu installer workflows remain skipped by design.


## Completed XML field / SetFieldValue decoder trace — exact head `459a0a197801dae2c7daa14b19e6200a346c6014`

The expanded XML workflow `52585512361` completed successfully (all 33 analysis steps plus artifact upload; artifact `18171504321`, with intermediate VMT snapshot `18173130847`). This supersedes the earlier in-progress status recorded above for the same investigation line. The run's artifact metadata records the exact source head `459a0a197801dae2c7daa14b19e6200a346c6014`.

### SetFieldValue is the actual producer at the native length gate

The artifact identifies `0x004BFDB0` as `TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString)`, not as an opaque decoder helper. The SignData caption caller at `GetCaptionItemFont` callsite `0x004C1C6B` invokes it and immediately measures the returned UnicodeString with `0x00401260 = rtl230.bpl!System.UStrLen(UnicodeString)`; the result is compared with `0x400`. Thus the native gate applies to the final UnicodeString produced by the configured SetFieldValue transformation.

### Exact URL-form branch

The SetFieldValue field selector compares against the UTF-16 literal `urlencoded` at `0x004BFEE8`. Its branch is bounded as follows:

1. Convert the incoming UnicodeString to AnsiString through `0x004012F8`, whose IAT target is `rtl230.bpl!System.LStrFromUStr`.
2. Call `0x00455314`, a byte-oriented percent/form decoder. It decodes each `%HH` pair to one byte, maps `+` to ASCII space, and copies other bytes unchanged.
3. Convert the decoder's AnsiString result back to UnicodeString through `0x00401348`, whose IAT target is `rtl230.bpl!System.UStrFromLStr`.
4. Apply UnicodeString `Trim` through `0x00403268`.
5. Convert the trimmed UnicodeString to AnsiString again through `LStrFromUStr`, pass through helper `0x00401488` (its target is not yet resolved), then convert the resulting WideString back to UnicodeString through `0x00401350 = rtl230.bpl!System.UStrFromWStr` before assigning the result to the output parameter.

This establishes the branch ordering and intermediate string families. It does **not** yet establish the active ANSI code page used by the AnsiString conversions, the semantics of helper `0x00401488`, or byte-for-byte behavior for non-ASCII percent-decoded content. Therefore it is not yet safe to replace the Linux decoder or to claim full payload-byte parity.

### Exact Base64 selector boundary; decode remains unproven here

The second selector literal is `base64` at `0x004BFF0C`. In this SetFieldValue branch the code converts the input through `0x00401358 = rtl230.bpl!System.WStrFromUStr`, calls `0x00455108` (TD32 identity `Emwatutils.StringToWideString(AnsiString)`), then calls `0x004735D0` (TD32 identity `Base64.CalcEncodedSize`) before converting back through `0x00401348`. The artifact does not show a direct call to the previously identified `Base64Decode` wrapper at `0x004735C4` in this branch. Do not relabel `0x004735D0` as Base64Decode or assume this branch is a byte decoder until its actual runtime semantics and the upstream field-value representation are reconciled.

Separately, `0x004735C4` remains the Base64Decode wrapper used by `Createtiff.SeparteImages` and `StoreFieldValuesForPrint`; that evidence belongs to the distinct `letterImages`/print-field paths and must not be silently transferred to the SignData caption branch.

### Implementation consequence

The native `0x400` gate is confirmed to count the final UnicodeString returned by SetFieldValue. The URL-form branch now has a concrete multi-stage transformation, but its ANSI code-page and WideString helper details remain unresolved; the Base64 branch is not yet shown to decode at this callsite. Keep the current Python byte-length property explicitly provisional and do not alter the production decoder or threshold until these conversion details are closed and boundary fixtures cover ASCII, Persian/non-ASCII, percent escapes, plus signs, and Base64-marked values. No production code change is justified by this static trace alone.

### Exact-head run status

On source head `459a0a197801dae2c7daa14b19e6200a346c6014`, XML trace `52585512361`, ImageEnIO/VCL crosswalk `52585512427`, StrToAlign/Range trace `52585512380`, focused signature tests `52585512867`, Python bridge `52585512292`, and LibreOffice UNO `52585512418` all completed successfully. The focused signature suite reports 147 passed; UNO reports 56 tests; the bridge reports 576 tests with 20 optional skips and 18 metadata diagnostics passed. Debian package and Ubuntu offline-installer workflows were skipped. These are source-head validation results, not a claim of visible signature output or production rasterizer parity.


### Follow-up correction: UTF8Decode thunk is resolved

The XML artifact's import crosswalk also resolves helper `0x00401488`: its exact thunk jumps through IAT `0x0062EC14`, whose symbol is `rtl230.bpl!System.UTF8Decode(AnsiString)`. Therefore the final URL-form branch sequence is more specific than the initial bounded note above: after the percent decoder's AnsiString → UnicodeString conversion and `Trim`, the value is converted back to AnsiString, passed through `UTF8Decode` to a WideString, and converted to the final UnicodeString through `0x00401350 = System.UStrFromWStr`. This closes the helper identity; it still leaves the active ANSI code page used by the two AnsiString conversions and malformed UTF-8 behavior to be measured or recovered. Do not remove the two code-page-sensitive round trips when implementing parity.


## Exact caption rasterizer pipeline — ImageEnIO + VCL crosswalk on head `4484833cb570cb7dcf7f0901130571d32e2f4455`

The expanded ImageEnIO run `52590813646` (artifact `18174891196`) and StrToAlign/Range run `52590813562` (artifact `18174381838`) both completed successfully on the exact same PR source head `4484833cb570cb7dcf7f0901130571d32e2f4455`. This closes a useful part of the native rasterization chain, while leaving its final Word/Writer anchor join open.

### Object construction and attachment

The `ProcessWords` disassembly shows this concrete sequence:

1. Construct `TImageEnIO` through `0x004B02FC` (IAT `0x00630ED0`, `PKIECtrl23.bpl!TImageEnIO.Create(TComponent)`).
2. Construct the local graphics object through class reference `0x0062FB48` / constructor helper `0x00404614`; its result is stored at `[EBP-0x28]`. The object is then passed to `0x004B031C`, whose IAT target is `TImageEnIO.SetAttachedBitmap(TBitmap)`. The argument type is therefore a VCL `TBitmap`; the class reference's own RTTI identity is not yet independently decoded.
3. The same `TImageEnIO` instance is used for the subsequent render/export stage. The earlier helper `0x00401140` is **not** an image loader: its thunk resolves to `rtl230.bpl!System.CallDynaInst`, a generic Delphi dynamic-dispatch helper.

### Native VCL text raster operations

The exact StrToAlign/ProcessWords helper crosswalk resolves the graphics calls used against the attached bitmap:

- `0x00404654` → `vcl230.bpl!TBitmap.GetCanvas`.
- `0x00404574` → `vcl230.bpl!TCanvas.SetFont(TFont)`.
- `0x00404564` → `vcl230.bpl!TCustomCanvas.TextWidth(UnicodeString)`.
- `0x0040455C` → `vcl230.bpl!TCustomCanvas.TextHeight(UnicodeString)`.
- In `ProcessWords`, the code obtains the bitmap canvas, applies a font object from helper `0x004C2B20`, computes per-fragment text width/height, and issues a virtual call through the canvas VMT slot `+0x90` at `0x004C559F` with X/Y and text arguments. The method identity for slot `+0x90` is not yet verified; do not label it `TextOut` without resolving the concrete VMT.
- The line-placement code uses measured text extents, spacing and alignment-dependent branches. This establishes that the caption image is rendered through a VCL bitmap canvas, not merely passed through a file-format conversion routine. It does not yet prove exact bidi/font/DPI pixel parity with Linux.

### DPI and JPEG export

At the end of `ProcessWords`:

- `0x004B0304` resolves to `PKIECtrl23.bpl!TIOParamsVals.SetDpi(Integer)`; the caller obtains the parameter from its incoming stack argument and applies it to the ImageEnIO parameter object at `TImageEnIO + 0x1E4`.
- `0x004B030C` resolves to `PKIECtrl23.bpl!TImageEnIO.SaveToFileJpeg(WideString)`; the caller passes the generated output filename.

This confirms the native chain `TBitmap → TCanvas/font/text metrics + canvas virtual draw → TImageEnIO.SetDpi → SaveToFileJpeg`. The output is a JPEG file path. The earlier `GetCaptionItemFont` code stores successful generated paths in its temporary string list, which is later consumed by the Word field/InlineShapes path. However, the exact identity of the target Word field/range for each generated signer image and its corresponding Writer anchor remains unresolved.

### What remains deliberately unclaimed

- The concrete `TBitmap` class reference at `0x0062FB48` and VMT slot `+0x90` still need a valid RTTI/VMT crosswalk.
- The VMT sweep did not produce a verified complete graphics-class method table; do not infer missing virtual method names from adjacent slot offsets.
- Exact font object construction/properties, RTL/bidi shaping behavior, canvas draw-call semantics, DPI scaling, JPEG parameters and per-signer field/anchor association still require evidence or controlled fixtures.
- No production renderer or Writer graphic mutation was enabled by this static analysis. Keep fail-closed behavior until the signer-to-field-to-anchor mapping and Linux rendering parity are proven.

## Exact-head validation update

On head `4484833cb570cb7dcf7f0901130571d32e2f4455`, ImageEnIO trace `52590813646`, StrToAlign/Range trace `52590813562`, Word field refresh trace `52590813690`, WordXP COM helper trace `52590813557`, focused signature tests `52590813573`, Python bridge `52590813727`, UNO `52590813667`, FieldId DOM `52590813783`, explicit FieldId `52590813628`, WordXP dispatch `52590813846`, and TWordViewer VMT `52590813615` completed successfully. XML field trace `52590813643` was still running at the latest poll (step 16 of 36 completed; step 17 active). Debian package and Ubuntu offline-installer workflows were skipped. These results validate static trace jobs and tests only; they do not establish visible signature output in a fresh Linux deployment.


### Font-record to VCL font-object preparation — helper `0x004C2B20`

A further read of the exact-head ImageEnIO artifact's `helper-004C2B20.md` closes the input side of the canvas font selection. `0x004C2B20` copies an eight-DWORD style record from its caller, constructs a graphics font object using class reference `0x0062FB64` and constructor helper `0x004044FC`, then applies the record's font name and numeric/style attributes before returning the font object used by `TCanvas.SetFont`.

The embedded constants and branches show a default font name `Tahoma` when the supplied name is empty, plus explicit recognition of `bold`, `italic`, `underline`, and `strikeout`. The routine also derives a scaled numeric font size from the record and its incoming scale factor. The helper IDs used for individual property writes are not yet independently crosswalked to every TFont setter, so the exact internal field-to-property mapping remains bounded rather than fully named. This is native font-object preparation evidence; it does not prove that the Linux host has the same font metrics, glyph fallback, shaping or pixel output.


## Exact-head rerun on `4e24cbe951581795966d8036f0cf5bb7850886ae` — 2026-12-29

The following new evidence comes from workflow runs whose artifact metadata records the exact source SHA above. It supplements, but does not replace, the earlier source-head sections.

### Native caption layout and wrapping path — StrToAlign/Range run `52592388724`

The completed artifact `18175233331` includes the full `StrToAlign` body (`0x004C2EFC–0x004C436B`), `WrapText` (`0x004C468C–0x004C49EB`), the full `GetCaptionItemFont` body, and the `ProcessWords` callsites.

- `StrToAlign` reads multiple caption/alignment settings through the XML-backed interface chain rooted at `self+0x40`. Four byte-sized values are defaulted when zero (to 2, 6, 2, and 6 respectively) before the main caption-item loop. This is evidence of native per-caption layout configuration; the artifact does not justify renaming those values to specific user-facing alignment enum names.
- The SignData caption loop obtains each caption item through an interface indexed getter, resolves the item text/record, and passes the item into `ProcessWords` at `0x004C4DBC`. It also calls `GetXmlFieldInfo` after processing the caption list.
- `WrapText` at `0x004C468C` consumes the caption record, iterates text fragments, builds font objects through `0x004C2B20`, measures fragments with `TCustomCanvas.TextWidth` and `TextHeight`, and accumulates line extents. Its caller `ProcessWords` then uses those prepared fragment/line records while placing the caption on the bitmap canvas. This ties wrapping and text metrics directly into the rasterizer; it is not just a later Writer formatting operation.
- The helper `0x00403220` called by the wrap classifier is not inside a TD32 procedure range in this PE image. Its character-class semantics therefore remain unresolved. The 32-byte classifier masks at `0x004C49AC` and `0x004C49CC` remain data evidence, not proof of correct Persian/Arabic classification or bidi shaping.
- The artifact's `TCaptionItem` field-offset scans did not recover a reliable record field map. Do not infer the meanings of the record's eight DWORDs from their position alone.

This makes native line wrapping, text metrics, and layout configuration part of the Linux signature-image parity requirement. It still does not establish glyph shaping, font fallback, RTL/bidi parity, or pixel equality.

### ImageEnIO/VCL rerun — run `52592388691`

The run completed successfully and uploaded artifact `18175621054` (549,461 bytes), tied to the same exact source SHA.

- It reconfirms the ImageEnIO imports and the separate `letterImages` procedures. The separate `letterImages` path remains distinct from SignData caption rendering.
- It re-captures the `ProcessWords` helper sequence and the `TImageEnIO.SetAttachedBitmap(TBitmap)`, DPI, and JPEG-export boundaries already documented above.
- The VMT sweep did **not** resolve the needed `TBitmap`, `TCanvas`, or `TFont` VMTs. The file named `Graphics-VMT-slots.md` reports an explicitly **unverified** candidate for `TfrmSimpleImageEditor`, whose parent is `TCustomForm`; it is not a valid `TCanvas` or `TBitmap` method table. The companion `TStringList-VMT-slots.md` repeats that same unverified editor-form candidate and therefore does not resolve `TStringList/TStrings` slot `+0x3C`.
- The VCL230 graphics symbol extraction file is empty in this artifact. Thus the original VCL package's class/VMT mapping is still an active dependency; do not promote the editor-form candidate or infer the canvas virtual method name from slot `+0x90`.

### Word field refresh — run `52592388876`

The run completed successfully and uploaded artifact `18175176306` on this same exact SHA.

- `AddImagesToDoc` at `0x004C0410` reads a property through the supplied `IXMLFieldType` interface slot `+0xB0`, converts the returned value, compares it with a static string constant, and conditionally calls `GetCaptionItemFont` at `0x004C19C0`. The string constant at `0x004C0510` is not decoded in this artifact; the branch must not be assigned a semantic field name without that literal crosswalk.
- The `GetCaptionItemFont` call receives the current Word Fields collection, an index, the interface and additional caller state. The code confirms a conditional dispatch from the document's field loop into the caption rasterizer, but does not by itself establish the signer identity represented by that index.
- `GetDocFieldIndex` and `FillTwinFields` enumerate Word fields and compare parsed field-key strings against configured member names. Missing required twin-field matches take a non-success branch; the exact failure behavior should be preserved rather than silently substituting another field.
- The existing `GetXmlFieldInfo` path still obtains `Range.Get_InlineShapes` and invokes `InlineShapes.AddPicture` with the generated file path. The Word insertion boundary is confirmed; the final same-document mapping from each generated JPEG to its intended field and Linux Writer anchor remains open.

### Current exact-head workflow status

On `4e24cbe951581795966d8036f0cf5bb7850886ae`:
- Signature image contract tests: run `52592388944`, success.
- Python bridge: run `52592388693`, success.
- LibreOffice UNO: run `52592388645`, success.
- Word field print-refresh: run `52592388876`, success.
- ImageEnIO/VCL crosswalk: run `52592388691`, success.
- StrToAlign/Range trace: run `52592388724`, success.
- XML field trace: run `52592388716`, still in progress at the time this note was written; its intermediate VMT artifact is `18175456336`. No final XML completion is claimed.
- TWordViewer VMT, WordXP dispatch, FieldId DOM, explicit FieldId and WordXP COM helper traces all completed successfully.
- Debian package and Ubuntu offline-installer workflows were skipped.

These successes are static trace/test results only. They do not prove visible signature output in Linux. No production renderer, decoder, or Writer graphic mutation was changed; no package, installer, Release, or merge was produced.
