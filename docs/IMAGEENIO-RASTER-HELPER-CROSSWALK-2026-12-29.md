# ImageEnIO and raster-helper crosswalk — 2026-12-29

## Source and scope

- Repository workflow: `EMWAT signData ImageEnIO helper crosswalk`
- Successful run: `52452582960`
- Artifact: `18115557653` (`emwat-signData-imageenio-helper-crosswalk`)
- Trace commit: `25120ba19acb018cfd56f8ebcee3bb0b763d3b3e`
- This is a static PE/import/VMT crosswalk. It is not a Linux runtime test and does not establish pixel parity or a signer-to-Writer-Graphic association.

## Confirmed call and import boundaries

- The trace records the native `ProcessWords` image-processing path and its `TImageEnIO` / `TImageEnMIO` import references separately from the `letterImages` path.
- The import reference at `0x00630D74` is reached from the `0x004B014E` thunk region for the `TImageEnMIO.LoadFromFileAuto` candidate.
- The import reference at `0x00630EC8` is reached from `0x004B030E` for the `TImageEnIO.SaveToFileJpeg` candidate.
- The constructor reference at `0x00630ED0` is found at `0x004B02FE`. These are import-reference crosswalks; they should not be treated as proof of the complete object lifecycle by themselves.
- `0x00404654` resolves through the IAT to `vcl230.bpl!TBitmap.GetCanvas`.
- `0x0040454C` resolves through the IAT to `vcl230.bpl!TBrush.SetStyle`.
- The string table independently contains the `Tahoma`, `bold`, `italic`, `underline`, and `strikeout` caption-style literals, and the `signData` and `letterImages` request keys. These strings are not evidence that body-letter font properties are applied.

## Important negative results

- The bounded class-name/VMT scan did not recover a verified VMT candidate for `TImageEnIO`, `TImageEnMIO`, `TStringList`, or `TStrings`.
- It also did not recover verified VMT candidates for `TBitmap`, `TCanvas`, or `TFont`. Individual imported VCL methods such as `TBitmap.GetCanvas` can still be resolved, but that does not supply the missing class-wide VMT/method map.
- Therefore, do not infer unresolved `TStrings`/ `TStringList` method names from virtual-slot offsets alone.
- The trace does not prove exact JPEG raster output, font metrics, DPI behavior, anti-aliasing, or Windows/Linux pixel parity.
- It does not connect a decoded `signData` segment to a particular signer identity or Writer graphic anchor.

## Pipeline separation retained

- `signData` remains the caption/raster pipeline: decoded segment staging, ImageEn loading, caption processing, and JPEG output.
- `letterImages` remains a separate image-generation/decoder path (including TIFF-related work); it must not be conflated with the signature JPEG pipeline.
- The `EmbedTextToImage` helper is not promoted to the primary signature rasterizer by this trace.

## Safe implementation boundary

No production Writer graphic mutation or signer assignment is enabled by these findings. Continue to require an exact same-document payload/field/anchor crosswalk and explicit signer metadata. Do not associate images by array order, image size, index, visual position, or proximity. The unresolved VMT/helper mappings remain trace targets rather than guessed production semantics.


## Exact PR-head rerun — 2026-12-29 (run 52453105632)

- The expanded ImageEnIO workflow completed successfully across all 12 analysis steps and uploaded artifact `18117115453` from exact code head `e5dea4a2a37a6b88f296bd46659bfdc81068ddc7`.
- The rerun separately traced the `letterImages` path and native `signText` / `letterImages` decoder references, and completed the additional import-reference and caption/wrapping-record scans.
- The full TD32 procedure `@Createtiff@SeparteImages` at `0x004A0148–0x004A0A67` was decoded (2,336/2,336 bytes; 897 instructions). It iterates a source collection, performs per-item object/interface operations, and follows a distinct TIFF-oriented image generation path. This reinforces that `letterImages` is separate from the signData caption-to-JPEG path. The virtual slots in that routine are not assigned semantic method names where the interface/VMT evidence is insufficient.
- The expanded scans still do not provide a verified class VMT/method map for `TImageEnIO`, `TImageEnMIO`, `TStringList`, `TStrings`, `TBitmap`, `TCanvas`, or `TFont`. Candidate VMT-like addresses and large slot dumps are not treated as verified class identities; some are explicitly labelled unverified or have inconsistent RTTI/header evidence.
- Accordingly, the earlier bounded negative result remains: imported helper references can be traced, but unresolved virtual slots must not be renamed by guesswork. No new proof of exact raster output, DPI/font parity, signer identity, or Writer anchor association was obtained.

## Exact PR-head workflow rerun — 2026-12-29 (run 52453820086)

- The ImageEnIO helper crosswalk workflow completed successfully on PR head `3c2f2c642fcac347e27358d58e6846c19c3d6194`.
- GitHub uploaded artifact `18116327394` (`emwat-signData-imageenio-helper-crosswalk`, 449,250 bytes). The artifact is retained until 2027-03-29.
- This confirms that the static analysis workflow executed successfully against the current PR head. A successful trace job is not itself proof of Windows/Linux pixel parity, exact font metrics, DPI behavior, or signer-to-Writer-anchor mapping; those boundaries above remain open until the artifact is reviewed and same-document fixtures establish them.
- This rerun does not authorize production Writer graphic mutation, PR merge, or package/release generation.

## Exact PR-head raster call boundary from artifact 18116327394

The current-head artifact contains the full disassembly around the caption producer and the ImageEnIO/VCL import thunks. The following call sequence is directly supported by that artifact:

1. `GetCaptionItemFont` at `0x004C19C0` calls `ProcessWords` at `0x004C4DBC` from callsite `0x004C2259`, after selecting and preparing the caption text/item data.
2. `ProcessWords` constructs `TImageEnIO` through thunk `0x004B02FC` → `PKIECtrl23.bpl!TImageEnIO.Create`, creates a VCL bitmap through `0x00404614` → `vcl230.bpl!TBitmap.Create`, and attaches it through `0x004B031C` → `TImageEnIO.SetAttachedBitmap`.
3. At `0x004C4EFE`, it dispatches ImageEn dynamic method ID `-20` through `0x00401140` → RTL `@System@@CallDynaInst`. The receiver is the `TImageEnIO` instance constructed above, and the path argument is the staged signData path. **The exact dynamic-method name is not established by the available BPL1 evidence**: the external `PKIECtrl23.bpl` dynamic-method table is absent. Do not identify this call as `TImageEnIO.LoadFromFileAuto`.
4. Caption drawing uses the attached bitmap canvas: `0x00404654` → `TBitmap.GetCanvas`; `0x00404574` → `TCanvas.SetFont`; `0x00404564` → `TCustomCanvas.TextWidth`; `0x0040455C` → `TCustomCanvas.TextHeight`. The drawing loop calls the Canvas VMT slot `+0x90` at `0x004C559F` with the prepared coordinates and text; the signature-level crosswalk identifies this as the TextOut-shaped call, while the external VCL VMT itself is not part of this BPL.
5. Before output, `0x004C5668` calls `0x004B0304` → `TIOParamsVals.SetDpi`; `0x004C5684` calls `0x004B030C` → `TImageEnIO.SaveToFileJpeg`. Both operations are in the same ProcessWords routine that loaded the source image and drew the caption.

This closes an important *native producer-side* gap: the source signData image is loaded into the attached bitmap, caption text is laid out/drawn using the VCL canvas/font path, DPI is assigned to ImageEn output parameters, and JPEG output is requested. It does **not** close Linux implementation parity. The artifact does not provide pixel-level reference output, exact runtime font metrics, DPI interpretation across platforms, or a verified same-document association from each accepted path/Word InlineShape to a Writer graphic anchor. The current Linux implementation still has no demonstrated producer that fills `StagedExternalParameterSegment.rasterized_path`; do not enable Writer mutation on the basis of this native call trace alone.


## Correction — dynamic method name is unresolved on the available evidence

The earlier sentence in step 3 that named the `SI=0xFFEC` dispatch as `TImageEnIO.LoadFromFileAuto` was unsupported and is retracted. The later exact-head trace in `WORD-SIGNTEXT-RASTERIZER-AND-DIRECTION-CONTRACT-2026-12-29.md` establishes only the receiver (`TImageEnIO`), dispatch mechanism (`System.CallDynaInst`), selector (`-20`), and path argument. The `TImageEnMIO.LoadFromFileAuto` import at `0x00630D74` belongs to a different class and cannot name this method. The method name remains open pending the matching `PKIECtrl23.bpl` dynamic-method metadata or equivalent runtime evidence.


## Exact PR-head VCL and wrapping-record crosswalk — 2026-12-29

- Successful workflow run: `52485330700`; artifact: `18128484456` (`emwat-signData-imageenio-helper-crosswalk`); trace head: `3ecfea40636ed9871382ea7342ea5a7452e2a643`.
- The expanded import scan resolves these additional VCL boundaries: `0x00404574` → `TCanvas.SetFont(TFont)`; `0x00404564` → `TCustomCanvas.TextWidth(UnicodeString)`; `0x0040455C` → `TCustomCanvas.TextHeight(UnicodeString)`; `0x00404654` → `TBitmap.GetCanvas()`; `0x0040454C` → `TBrush.SetStyle`. These are package import resolutions, not a recovered class VMT.
- The class/VMT pass again found no verified VMT for `TBitmap`, `TCanvas`, `TFont`, `TStringList`, or `TStrings`. The scan saw seven `TBitmap` class-name occurrences but could not validate a VMT; `TCanvas`, `TFont`, `TStringList`, and `TStrings` had no usable class-name RTTI occurrence. Do not assign semantics to Canvas slot `+0x90` from this artifact alone.
- The new `TWrapRecord` field scan confirms use of offsets `+0x0`, `+0x4`, and `+0x8` in `LineCount`, `reset`, and `TotalHieght`. `TotalHieght` zeroes `+0x0` and calls `rtl230.bpl!System.DynArrayClear` (`0x004013F8`) on both `+0x4` and `+0x8`, passing distinct type-info pointers (`0x004B0C10` and `0x004B0C48`); these two fields are therefore dynamic arrays, not plain integer dimensions. `reset` invokes a separate helper (`0x004013E0`) on `+0x8`, whose exact RTL import/semantics remain unresolved. The element types and line-wrap policy are still open. Keep this record separate from the signData image payload and Writer anchor association.
- The workflow also completed the separate `letterImages` TIFF-path and native decoder scans. This reinforces pipeline separation; it does not make TIFF processing a fallback for signature JPEG generation.
- No pixel parity, native Canvas VMT identity, ImageEn dynamic selector name, signer identity, or Writer graphic anchor mapping was established. No production graphic mutation is enabled.


## Exact-head caption record layout — 2026-12-29

- Successful exact-head StrToAlign/Range trace: run `52487425511`, artifact `18130338264`, head `8a0ec932e4c9206fe80e849145fc3f6a56e9a76f`.
- The TD32-linked record type-info at `0x004B08AC` identifies `TCaptionItem` with a declared size of `0x20` bytes and these named field offsets:
  - `+0x00 fontNameRTL`
  - `+0x04 fontNameLTR`
  - `+0x08 fontStyleRTL`
  - `+0x0C fontStyleLTR`
  - `+0x10 fontSizeRTL`
  - `+0x14 fontSizeLTR`
  - `+0x18 Align`
  - `+0x19 VAlign`
- The type-info also contains a ninth entry at `+0x1C`, but its field name is truncated/absent in the extracted record; its semantics are intentionally left unresolved. Do not treat the whole record as eight fields or repurpose the trailing four bytes.
- The dynamic-array type-info at `0x004B09B8` names `TCaptionItems` and points to the `TCaptionItem` element type-info at `0x004B08AC`. This grounds the caption item array element type and the separate RTL/LTR font-name/style/size storage.
- The `StrToAlign` routine at `0x004C2EFC–0x004C436B` consumes caption/style data through multiple XML interface accessors. The type-info establishes the record field names and offsets; it does not, by itself, establish every XML field's mapping into those members or the semantic meaning of the final `+0x1C` entry.
- This is useful input for Linux rasterizer parity, but it does not identify the unresolved ImageEn dynamic method `-20`, Canvas VMT slot `+0x90`, native pixel algorithm, or exact Writer graphic association. No production rasterizer or Writer mutation was changed from this static record evidence.
- Parallel exact-head evidence: ImageEnIO/letterImages run `52487425462`, artifact `18131455304`, completed successfully; XML field/VMT trace run `52487425507` is still running through the native Word field-to-InlineShape update pipeline. The letterImages TIFF route remains separate from signData JPEG.


## Exact-head WrapText tokenization and fragment-record trace — 2026-12-29

- Successful exact-head ImageEnIO helper crosswalk: run `52490412090`, artifact `18130874041`, source head `b8e66cdd5567b44211b88e514102ae81e2858038`.
- The full TD32 procedure `WrapText` at `0x004C468C–0x004C499B` was recovered (864 bytes). Its first pass repeatedly calls a helper with the literal one-character string `" "` and the current Unicode string, then uses the returned position to split that string. When the returned position is zero, it falls back to the current string length. This grounds a literal U+0020 space-delimited token boundary in this stage; it is not evidence for a generic Unicode-whitespace tokenizer. Tabs, non-breaking spaces, and other whitespace have not been shown to be delimiters.
- The first-pass output is stored as 12-byte entries in the dynamic array at `TWrapRecord +0x4`; the code writes a per-entry byte terminator/marker at each entry base. The procedure then iterates those entries and constructs a separate dynamic array at `TWrapRecord +0x8`, whose elements are 8 bytes and whose leading byte receives marker values `1` or `2`; additional string fragments are copied into the element's trailing field. This is a second-stage character/fragment pass, not just the initial space split.
- In the second pass, two distinct string constants at `0x004C49AC` and `0x004C49CC` are passed to a string comparison helper. The first is not safely decoded as a Delphi string by the current artifact, and the second is an empty-string candidate; their exact character-class semantics and the resulting marker interpretation remain unresolved. Do not label marker 1/2 as RTL/LTR or letter/digit without further proof.
- The current exact-head artifact also recovers the complete caller-side `ProcessWords` window and confirms that the resulting fragment records feed caption/font selection and Canvas text measurement. This ties the two-stage preprocessing to the native wrapping pipeline, but does not yet recover the exact line-height accumulator, all dynamic-array element RTTI, or Canvas draw method.
- Import mapping is incomplete for helper `0x00401398` (IAT `0x0062EC8C`) and helper `0x00403xxx` string comparisons in this artifact. The one-space literal and the call/data flow are directly visible, but do not assign an RTL function name to the unresolved helper based on its apparent signature alone.
- This finding narrows the native line-wrap parity requirement: preserve the first-stage literal-space boundary and the second-stage fragment pass as separate operations. Do not replace them with Python `str.split()`, broad Unicode whitespace splitting, or a one-pass token wrapper until the unresolved comparison classes and fragment markers are decoded. No production code was changed.

## Exact-head ImageEnIO and Word-close consumer crosswalk — 2026-12-29

- Successful run `52490412090`, artifact `18130874041`, includes extended call-site scans for `TImageEnIO.SetAttachedBitmap`, ImageEnIO import references, `letterImages` helpers, and `WordAppDocumentBeforeClose` consumers.
- The scan continues to distinguish the `ProcessWords` signData raster route from the `letterImages` file-generation route. It does not establish a verified `TCanvas` VMT slot `+0x90`, the ImageEn dynamic selector `-20` name, or a concrete writer-side graphic identity mapping.
- The paired StrToAlign/Range run `52490412044`, artifact `18132920255`, completed the `ProcessWords` text-measurement and record/Variant/OleVariant helper scans. The full XML trace on the same head has not yet completed its TWordViwer assignment and Range/AddPicture steps; do not treat these artifacts as final proof of the Word-to-Writer image association.


## Exact TWordViwer signData and image-field-list owner offsets — 2026-12-29

- Exact VMT field-table bytes for concrete `TWordViwer` VMT `0x004B10A4` identify the field offsets directly. The entry for `ImgFieldsList` has offset `0xEC`; the entry for `SignData` has offset `0xF4`. These are object instance offsets, not COM interface slots. The field table also identifies `FieldsList` at `0xE8` and `FlgRtlDate` at `0xF0`.
- The native `GetCaptionItemFont` procedure (`0x004C19C0`) reads `[Self+0xF4]` at `0x004C1A18` and again at `0x004C1B0B`. Its XML field accessor at slot `+0xC0` is compared against the literal `signData` (`0x004C2718`); when that name matches, the routine copies `TWordViwer.SignData` from `+0xF4` into its local payload string. Otherwise it obtains the payload through the separate XML field accessor at slot `+0x50`. This directly links the named `SignData` instance field to the native rasterizer's input-selection branch; it is not merely inferred from a similarly named XML property.
- `FillMSWFields` (`0x004C009C`) accesses `TWordViwer.FieldsList` at `+0xE8` and `ImgFieldsList` at `+0xEC`. In its branch gated by the incoming byte flag equal to 1, it appends an `ImgFieldsList` entry using a 16-byte stride: it stores an entry value at `+0x0`, a byte at `+0x4`, an object pointer at `+0x8`, and allocates/writes a UTF-16 word sequence at `+0xC`. The precise semantic meaning of each entry member and the UTF-16 sequence is not yet proven.
- `FillImgFldsForPrint` (`0x004CCDC8`) consumes both `FieldsList` (`+0xE8`) and `ImgFieldsList` (`+0xEC`). It reads the per-entry flag and pointer/array members, checks a collection count, and dispatches through the existing Word field helper. This is the native print-time consumer of the image-field list, distinct from `GetXmlFieldInfo`'s accepted-path `InlineShapes.AddPicture` insertion path.
- The class field table and procedure references therefore establish two distinct native objects involved in the image path: the `SignData` payload string at `TWordViwer+0xF4`, and the image-field collection at `TWordViwer+0xEC`. Do not merge them or treat `ImgFieldsList` as the raw signData payload. No production code was changed.
- The current exact-head XML trace also confirms the root `IXMLWorddocumentType` object at `TWordViwer+0x40`; the `SignData` and `ImgFieldsList` offsets above are ordinary Delphi instance fields, not part of that root interface's COM vtable.


### SignData storage-string conversion detail

- At the `GetCaptionItemFont` branch that reads `TWordViwer.SignData` (`+0xF4`), the source pointer is passed to helper `0x00401348`. Its import is `rtl230.bpl!System.UStrFromLStr` (`IAT 0x0062ECB4`): the native code converts the stored long/ANSI string to a UnicodeString local before continuing its delimiter parsing. Thus the storage-side `SignData` value is consumed as an AnsiString source, not copied as an already-UnicodeString buffer. The field table's external type-info pointer for this field is `0x0062EEBC`; its pointee has not yet been independently decoded, so the import/call signature is the current evidence for the conversion contract.
- The helper `0x00401398` used later in the same parser and in `WrapText` remains to be resolved by the newly extended XML helper-import workflow. Do not assign it the name `Pos` until the package import report confirms it.


### SignData RTTI pointer resolved

- The field-table type-info pointer for `TWordViwer.SignData` is `0x0062EEBC`. The exact package import table identifies that pointer as `@$xp$17System@AnsiString` (XML trace artifact `18133170268`, `xmlrtl-package-imports.md`, import entry 175). This independently confirms the storage type as Delphi `System.AnsiString`; the call to `System.UStrFromLStr` at `0x00401348` is the expected native conversion to UnicodeString for parsing.
- Consequently, the current native data contract is explicit: `TWordViwer.SignData` is an AnsiString field at instance offset `+0xF4`, and `GetCaptionItemFont` converts it to UnicodeString before the subsequent delimiter/token parsing. This resolves the prior type-info-pointee uncertainty; no production parser change has yet been made.


## Native SignData segment-to-file materialization path — 2026-12-29

- Exact caller trace in `GetCaptionItemFont` (`0x004C19C0`) shows the selected payload source is either `TWordViwer.SignData` (`+0xF4`, when the XML field accessor result matches literal `signData`) or the supplied XML field interface value at slot `+0x50`.
- The parser obtains a delimiter string through the XML field interface slot `+0xB8`. It searches the UnicodeString source with `System.Pos` (`0x00401398` → IAT `0x0062EC8C`), extracts each segment with `System.UStrCopy` (`0x00401388` → IAT `0x0062EC94`), and removes the consumed prefix with `System.UStrDelete` (`0x00401390` → IAT `0x0062EC90`). It repeats until no delimiter remains, then handles the final remainder. This is a delimiter-driven sequence parser, not one Base64 blob for the whole field.
- For each extracted segment, the caller obtains another XML field-interface value through slot `+0xB4` and passes the segment plus that value to `TWordViwer.SetFieldValue` (`0x004BFDB0`). The callee compares the encoding string against two static constants at `0x004BFEE8` and `0x004BFF0C`, then follows distinct decode/conversion branches before storing the resulting string. The constant text is not present in the current artifact, so the two encodings are deliberately unnamed here; the next XML trace has been extended to decode these exact constants and resolve helper `0x00401248`.
- The decoded result then reaches `PrintWordDoc` (`0x004C17CC`) with an output-string parameter. This helper creates a `TFileStream` (the import at `0x0062F800` resolves to `System.Classes.TFileStream`), converts the decoded UnicodeString to an AnsiString using `System.LStrFromUStr` (`0x004012F8` → IAT `0x0062ECDC`), obtains its byte length using `System.LStrLen` (`0x00401270` → IAT `0x0062ED20`), and passes the byte buffer and length to the stream VMT write call at `+0x10`. It returns the generated filename through the output string. This is payload-to-file materialization, not opening a path contained in the payload.
- The returned filename is then consumed by the caller's ImageEnIO path. Therefore the native signature sequence is: source string selection → delimiter-based segment extraction → per-segment encoding conversion via `SetFieldValue` → AnsiString byte materialization through `TFileStream` → ImageEnIO file loading/rasterization. The exact meaning of the two XML accessors (`+0xB4`, `+0xB8`) and encoding constant names remain to be finalized by the current XML interface trace.
- `PrintWordDoc` is a shared low-level file writer: it is called from the signData `GetCaptionItemFont` path and from the separate `letterImages` `CreateImageFile` path. Keep the two caller-level pipelines distinct even though they reuse this file-writing helper.
- This resolves a major gap in the current Linux implementation: `word_fields.decode_word_fields` decodes inline field values, while `word_assets.inspect_word_assets` explicitly leaves an external `paramId=signData` unresolved and does not parse the native delimiter-separated string. Do not equate an unresolved external parameter with an empty image; the native path can materialize multiple per-field payloads from that external string. No production parser change was made pending exact accessor and encoding-string confirmation.


### Captured WordConfig metadata corroborates the native SignData split contract

- The Library capture `open-20261201T140549-21efc58fc77f.json` records the `SignsStart†SignsEnd` image field at index 7 with `external_parameter_id=signData`, `external_parameter_encryption=base64`, `external_parameter_separator=&`, and `external_parameter_concater=\\n`. The same capture records `external_parameter_present=true` but `external_parameter_length_chars=0`, `payload_length_bytes=0`, `decoded_segment_count=0`, and `decode_status=payload_empty`. This is a metadata-only observation: it confirms the configured delimiter and encoding but contains no segment bytes with which to validate a decode.
- The observed `separator=&` is consistent with the native `GetCaptionItemFont` loop that calls `System.Pos`, `System.UStrCopy`, and `System.UStrDelete` to split the external parameter into per-field segments. The observed `encryption=base64` is consistent with the first encoding branch in `SetFieldValue`; the static literal at `0x004BFEE8` still awaits direct string decoding in the next XML artifact before assigning that exact label to the branch.
- The capture also records the twin field IDs `SignsStart` and `SignsEnd`; the external parameter belongs to the combined field ID `SignsStart†SignsEnd`, not to every image field in the WordConfig. Other image fields in the same capture have independent binding states. Do not broadcast the one external parameter to all signer images by array position alone.
- This confirms the Linux-side unresolved state is not a fabricated missing value: this particular captured config advertises `signData` but supplies zero characters. The native parser path must still be implemented for non-empty payloads, and that requires a real non-empty metadata-safe fixture or a controlled test exchange. No production code was changed.


## Exact XML field-interface slot labels and caller-side contract discrepancy — 2026-12-29

The completed XML trace artifact `18133170268` contains the concrete WordConfigRequestXML `IXMLFieldType` interface table:

- IID: `cbe7001d-902b-4edd-80a7-048e49c6bbd6`
- Implementing class: `TXMLFieldType`
- Class VMT: `0x004751E4`
- Interface VTable: `0x00475084`
- Interface offset: `+0x50`

The sampled interface wrappers resolve these relevant slots to the following TD32-named implementations:

| Interface slot | Wrapper target | TD32 implementation name |
|---:|---:|---|
| `+0xAC` | `0x00474EB5` | `TXMLFieldType.Set_Id` at `0x004784B8` |
| `+0xB0` | `0x00474EBD` | `TXMLFieldType.Set_Mimetype` at `0x004785E8` |
| `+0xB4` | `0x00474EC5` | `TXMLFieldType.Set_Encryption` at `0x00478730` |
| `+0xB8` | `0x00474ECD` | `TXMLFieldType.Set_Separator` at `0x00478880` |
| `+0xBC` | `0x00474ED5` | `TXMLFieldType.Set_Concator` at `0x004789C8` |
| `+0xC0` | `0x00474EDD` | `TXMLFieldType.Set_ParamId` at `0x00478B10` |
| `+0xC4` | `0x00474EE5` | `TXMLFieldType.Set_IsNew` at `0x00478C50` |
| `+0xC8` | `0x00474EED` | `TXMLFieldType.Get_Mimetype` at `0x00478568` |
| `+0xCC` | `0x00474EF5` | `TXMLFieldType.Get_Encryption` at `0x004786A4` |
| `+0xD0` | `0x00474EFD` | `TXMLFieldType.Get_Separator` at `0x004787F0` |
| `+0xD4` | `0x00474F05` | `TXMLFieldType.Get_Concator` at `0x0047893C` |
| `+0xD8` | `0x00474F0D` | `TXMLFieldType.Get_ParamId` at `0x00478A84` |
| `+0xDC` | `0x00474F15` | `TXMLFieldType.Get_IsNew` at `0x00478BC8` |

This is a class-specific interface table; do not transfer these wrapper addresses or offsets to the separate WordRequestXML `IXMLFieldType` IID (`d9fbc309-e026-431e-a640-0b7476f0ef44`), whose VTable is `0x00617704`.

**Receiver identity and effective semantics are now resolved:** the only direct caller of `GetCaptionItemFont` is `TWordViwer.AddImagesToDoc` at `0x004C048C`. Its decorated signature explicitly includes `WordConfigRequestXML.IXMLFieldType`; the caller passes that interface as the stack argument at `[EBP+8]`. At the callee entry, `GetCaptionItemFont` calls `System.IntfAddRef` (`0x00401438` → IAT `0x0062EC3C`) on that same stack argument. Thus the indirect calls at `[ecx+0xB8]` and `[ecx+0xB4]` in `GetCaptionItemFont` are dispatches on the WordConfigRequestXML `IXMLFieldType` receiver mapped above; this is not merely a displacement-based guess.

The caller consumes the returned values as strings:
- `+0xB8` is the table entry labelled `Set_Separator` (implementation `0x00478880`), and its result is passed to `System.Pos` as the separator used to split SignData.
- `+0xB4` is labelled `Set_Encryption` (implementation `0x00478730`), and its result is passed into the per-segment `SetFieldValue` conversion path.

The implementation bodies explain the apparent naming reversal. The methods labelled `Set_Separator` (`0x00478880`) and `Set_Encryption` (`0x00478730`) call the XML node's `GetAttributeNodes` helper (`0x0044B488`) and read an attribute-node value through its interface slot `+0x50`; in these observed call paths they act as getters. Conversely, the methods labelled `Get_Separator` (`0x004787F0`) and `Get_Encryption` (`0x004786A4`) call the XML node's `SetAttribute` helper (`0x0044B4C0`); their bodies behave as setters in this snapshot. This is a concrete implementation/name mismatch, not a reason to swap interface slot numbers or to rename the generated methods in code without tests.

For the native SignData path, use the *observed interface dispatch and body behavior*: slot `+0xB8` supplies the delimiter and slot `+0xB4` supplies the encoding selector. Preserve the decorated names in low-level ABI documentation so future work does not confuse interface slot order with the misleading method labels. The distinct getter-labelled slots `+0xCC` and `+0xD0` should not be substituted into this caller path; they map to the bodies that write attributes in this snapshot.

## Native caption text tokenization — exact delimiter found

The completed ImageEnIO trace artifact `18130874041` resolves the first split in `0x004C468C`:

- `0x004C49A8` is the one-character UnicodeString literal containing an ordinary space (`U+0020`).
- `0x00401398` resolves through IAT `0x0062EC8C` to `rtl230.bpl!System.Pos(UnicodeString, UnicodeString, Integer)`.
- At `0x004C46F3–0x004C46FB`, the helper passes the space literal, source string, and start index 1 to `System.Pos`; the returned position drives substring extraction with `System.UStrCopy` and prefix removal with `System.UStrDelete`.
- The first-stage caption/fragment split is therefore based on literal U+0020 spaces. It is not a generic Unicode whitespace tokenizer.

After this split, the helper performs a second pass over UTF-16 code units. At `0x004C4803` and `0x004C48A9`, it passes the current 16-bit code unit and static data addresses `0x004C49AC` and `0x004C49CC` to helper thunk `0x00403220`. A separate direct caller in `TfrmFaxRecipientsForm.Exists` at `0x00500AAE` passes a 16-bit character and static data address `0x00500AC0`; when the helper returns false, that caller clears the character. This independent call shape establishes `0x00403220` as a character-set membership predicate (the exact imported symbol/package name is still being cross-checked), rather than a general string matcher.

The two `WrapText` set results control fragment-boundary flag writes and subsequent character copying. The raw-header heuristic reports a 32-unit candidate at `0x004C49AC` but no recoverable UTF-16 text, and a zero-length candidate at `0x004C49CC`; these are consistent with static character-set/bitmap data, not ordinary textual delimiters. The first data address influences where a token is split into subfragments; the second controls whether a code unit is copied into the fragment buffer. Exact set bytes and membership semantics for each codepoint remain unresolved pending the raw-byte and import cross-check. Do not normalize tabs, newlines, NBSP, or other Unicode separators into spaces unless a separate native trace establishes that behavior.

The helper still builds nested dynamic arrays and line-fragment records consumed by `ProcessWords`; this new finding resolves only the first delimiter, not the complete tokenization/classification algorithm, line wrapping, or pixel renderer. No production parser or rasterizer code changed.


### GetCaptionItemFont loop and native payload size gate

- The completed `GetCaptionItemFont` body shows the delimiter loop explicitly: after processing one segment it calls `System.UStrDelete` at `0x004C1C0E`, searches the remaining source with `System.Pos` at `0x004C1C37`, and repeats the segment-processing block while a delimiter is found. The final remainder is processed once when no delimiter remains.
- After `SetFieldValue` returns the decoded value, the routine calls `System.UStrLen` (`0x00401260`) and compares the UnicodeString length to `0x400`. Values shorter than 1024 code units take the native error/reporting branch; values at least 1024 code units proceed to `PrintWordDoc`. This is a length check on the decoded UnicodeString, not a direct check of the original encoded SignData string.
- On the accepted branch, `PrintWordDoc` receives the decoded value and an output path variable. Its result is then passed to an object method at VMT slot `+0x3C` on the ImageEnIO instance held in local `[EBP-0x24]`. The exact method name for this slot is still awaiting the ImageEnIO VMT/import crosswalk; do not label it `LoadFromFile` until that crosswalk confirms it.
- This confirms one native materialization cycle per delimiter-separated segment and a minimum decoded-value length gate before the ImageEnIO handoff. The code later enumerates the root document's `Fields` collection and checks field properties, so field-to-image assignment is a separate subsequent phase; segment order alone is not yet a safe signer mapping key.


### FillMSWFields establishes the two 16-byte WordViewer record arrays

- `TWordViwer.FillMSWFields` at `0x004C009C–0x004C02EB` appends records to both `TWordViwer.FieldsList` (`Self+0xE8`) and, when the image flag is set, `TWordViwer.ImgFieldsList` (`Self+0xEC`). Both arrays use a 16-byte element stride (`index * 2 * 8` in the generated code).
- The `FieldsList` element writes a UnicodeString at `+0x00`, a byte flag at `+0x04`, a UnicodeString at `+0x08`, and a byte index at `+0x0C`.
- The `ImgFieldsList` element writes a UnicodeString at `+0x00`, a byte flag at `+0x04`, a newly constructed `TStringList` object pointer at `+0x08`, and a dynamic array of 16-bit elements at `+0x0C`. The latter array is length-set through type-info pointer `0x004B03F4` and filled from the incoming UTF-16 sequence. The new StrToAlign workflow now dumps the `FieldsList` and `ImgFieldsList` dynamic-array type-info at `0x004B0FDC` and `0x004B1014` to resolve element names and exact types.
- The per-image `TStringList` receives an item through its VMT slot `+0x30`; the source string is returned by a separate interface call through slot `+0x1C`. The source string's exact semantic name is not yet proven, so it is not labelled as a path or field ID here.
- This gives a concrete native structure for the missing segment-to-field crosswalk: each image-list record carries a field-like UnicodeString, a flag, a per-record string list, and a UTF-16 dynamic array. The exact relationship between its record index, the external SignData segment index, and the Word field occurrence is pending the RTTI dump and the caller-side interface accessor trace. No production code was changed.


### Scope of ProcessWords text rendering

- `GetCaptionItemFont` enumerates XML fields and explicitly selects fields whose property at the traced accessor is the literal `signText`; it then obtains caption/font metadata and invokes the ImageEnIO/Canvas processing path. The `ProcessWords` line-wrap and Canvas text-measurement path therefore renders the signature's `signText` caption onto the signature image. It is not the main letter-body text layout or Writer paragraph renderer.
- The raw SignData image loading, `signText` caption selection, ProcessWords wrapping/drawing, and Word InlineShapes insertion are separate stages. A Linux implementation must preserve those boundaries rather than treating the entire letter body as one rasterization target.


### Linux staging ordinal semantics

- `StagedExternalParameterSegment.segment_index` is the accepted-path ordinal after the native `UStrLen >= 0x400` gate; `source_segment_index` preserves the original position in the ampersand-split source string. The staging code skips undersized segments and increments the accepted ordinal only for retained payloads.
- `build_staged_writer_graphic_updates` correctly uses `segment_index` for occurrence matching. The contract test now explicitly covers a staged item with `source_segment_index=1` and `segment_index=0`, preventing future confusion between source position and accepted-image order. No production behavior changed in this clarification.


## Exact-head typed fragment and line record layouts — 2026-12-29

- Successful exact-head StrToAlign/Range run: `52490412044`, artifact `18132920255`; paired ImageEnIO run: `52490412090`, artifact `18130874041`; source head `b8e66cdd5567b44211b88e514102ae81e2858038`.
- The complete TD32/RTTI dump resolves the previously unnamed trailing `TCaptionItem` member: `TCaptionItem` is 0x20 bytes and its final field at `+0x1C` is `Text` (UnicodeString). The earlier note that the ninth entry was unnamed is superseded by this exact-head artifact.
- The same RTTI snapshot identifies the records used by `WrapText`:
  - `TStrPart`, 8 bytes: `dir` at `+0x00`, `Text` at `+0x04`.
  - `TWord`, 12 bytes: `NewLine` at `+0x00`, `FText` at `+0x04`, `SParts` at `+0x08`.
  - `TLine`, 8 bytes: `LineWidth` at `+0x00`, `LParts` at `+0x04`.
  - `TWrapRecord`, 12 bytes: `LineHeight` at `+0x00`, `Words` at `+0x04`, `Lines` at `+0x08`.
- The typed layout reconciles the native code's array strides: the first `WrapText` pass creates 12-byte `TWord` entries in `TWrapRecord.Words`; the later line pass creates 8-byte `TLine` entries in `TWrapRecord.Lines`. `TWord.SParts` and `TLine.LParts` are nested fragment arrays whose elements use the 8-byte `TStrPart` layout. This is stronger than the earlier raw stride-only interpretation.
- The first-pass delimiter remains the literal U+0020 space, resolved to `System.Pos` in the preceding section. The second pass still uses two static character-set data addresses; do not infer the meaning of `dir` marker values or classify Unicode codepoints without decoding those sets and tracing the producer writes.
- This resolves the record schema needed to reproduce native wrapping structure, but not the complete token classification, line-height accumulation helper, Canvas VMT slot `+0x90`, or exact ImageEn pixel output. No production parser/rasterizer code was changed.

## XML/Word image-field trace completed on the same head

- The XML field contract run `52490411935` completed successfully and uploaded `18133170268`; all 30 analysis stages completed, including the native Word field-to-InlineShape update and Range/AddPicture argument preparation.
- The artifact confirms the WordConfigRequestXML `IXMLFieldType` table previously documented, and additionally captures the Word picture/Range callsite inventory. `GetXmlFieldInfo` obtains a Word Document Range through interface slot `+0x2C8`; its arguments are two prepared Variants. The first is constructed from the matched field result's end plus one; the second is produced through a separate XML field interface path and adjusted before the call. The second bound's property meaning remains unresolved, so do not relabel it as a specific field property.
- The scan separately enumerates Word InlineShapes methods and consumers. It does not provide a complete same-document runtime identity join between each accepted signData file, the exact Word InlineShape, and the corresponding Writer graphic anchor. Keep the existing fail-closed Writer association policy.
- The `TDocumentCProperty` scan found a Delphi class/type-info candidate at VMT `0x004B05A8` (instance size 0x1C), but the field-offset pass found no usable TD32 method references for its own instance members; the many matching decorated symbols are generic collection specializations over that value type. Do not infer a property record schema or map those generic collection methods onto Word field slots from the class-name match alone.
- No production Writer graphic mutation was enabled.


## 2026-12-29 follow-up validation and VCL slot boundary

- The native unknown-direction fallback correction is covered by the focused contract workflow on head `bda41b6f9d40c81c2d5f34d9d1a44d666e3a586f`: run `52526806735`, job `162509839222`, **147 tests passed**. This includes `tests/test_word_assets.py` and the signature/image mapping contract suites.
- The ImageEnIO helper crosswalk also completed on that head: run `52526806195`, artifact `18148215795`. The analysis reconfirmed the separate `letterImages` file-generation path and attempted to resolve the VCL graphics VMT from `vcl230.bpl`.
- Important limitation: the VCL230 package contains no usable TD32 debug signature for `TCanvas`, `TCustomCanvas`, `TBitmap`, or `TFont` in this extraction. The attempted package VMT resolution emitted `TD32 debug signature not found`; no `TCanvas` VMT slot mapping was produced. Therefore the `ProcessWords` virtual call at canvas VMT offset `+0x90` remains **unresolved**. Its argument shape remains consistent with a text draw operation, but this artifact does not authorize naming it `TextOut`.
- The XML field-to-InlineShape trace remains in progress on the same head; do not treat its pending steps as completed. No production rasterizer or Writer mutation was enabled.



## Exact PR-head GEAR helper import reconciliation — 2026-12-29

- Successful ImageEnIO/VCL helper trace on PR head `e8a037df059982b961bb1dfecb3ae3227603429f`: run `52532024587`, artifact `18149796795`.
- The extended thunk/IAT crosswalk resolves the four GEAR32PD operations used by `TWordViwer.EmbedTextToImage`:
  - `0x004AFE88` → `GEAR32PD.DLL!IG_load_file` (IAT `0x00630D34`). The TD32-decorated procedure label at this address says `IG_save_file`; that label is inconsistent with the actual imported target and must not be used as the operation name.
  - `0x004AFF08` → `GEAR32PD.DLL!IG_image_resolution_get` (IAT `0x00630CF4`).
  - `0x004AFF10` → `GEAR32PD.DLL!IG_image_resolution_set` (IAT `0x00630CF0`).
  - `0x004AFEB8` → `GEAR32PD.DLL!IG_image_delete` (IAT `0x00630D1C`). The TD32-decorated label at this address says `IG_image_is_valid`; this is likewise inconsistent with the imported target.
- The `EmbedTextToImage` callsites confirm the order: load the staged source path (`0x004C43C7)); read the four rational resolution components plus unit selector (`0x004C43EE)); convert the four components for raw unit selectors 2 or 4 and write unit selector 3 (`0x004C44D7)); then delete/release the GEAR image handle (`0x004C44E0`). This helper adjusts resolution metadata; it is not the caption painter and no pixel resampling is inferred.
- This resolves the helper import names, not the unit-enum/version contradiction. Keep the rational denominator and exact runtime GEAR32PD ABI under investigation; do not promote the scalar Python helper to a complete native mirror.
- The same exact-head artifact again fails to recover verified `TCanvas`, `TBitmap`, `TFont`, `TStringList`, or `TStrings` VMT identities. The Canvas `+0x90` draw slot and list `+0x3C` call remain unnamed. The separate `letterImages` TIFF route remains out of scope.
- This is static binary/import evidence only. No Linux rasterizer, Writer graphic mutation, package, merge, or release was introduced by this trace.


## Exact current branch-head rerun — 2026-12-29 (`6983e6a`)

- ImageEnIO/VCL crosswalk run `52583789550` completed successfully against branch head `6983e6a2ef2abe0a85d498e2968fe695c2fba04d`; artifact `18169824167` (`emwat-signData-imageenio-helper-crosswalk`).
- The artifact reconfirms the import-level call boundaries: `0x004B02FC` → `TImageEnIO.Create`, `0x004B030C` → `TImageEnIO.SaveToFileJpeg`, and `0x004B031C` → `TImageEnIO.SetAttachedBitmap`. The associated ImageEn import references remain distinct from the separate `letterImages` path.
- The expanded VMT sweep again finds no verified VMT candidate through the available RTTI-pointer route for `TImageEnIO`, `TImageEnMIO`, `TStringList`, `TStrings`, `TBitmap`, `TCanvas`, or `TFont`. Consequently, this run does not resolve the local list slot `+0x3C`, the ImageEn dynamic selector `-20`, or Canvas draw slot `+0x90`; none is renamed from a raw slot value.
- This is a successful static-analysis run, not a Linux rasterizer or image-display integration test. The staged raw payload is still not the final JPEG, and no automatic Writer graphic mutation or signer assignment is enabled. No package, merge, or release was performed.
