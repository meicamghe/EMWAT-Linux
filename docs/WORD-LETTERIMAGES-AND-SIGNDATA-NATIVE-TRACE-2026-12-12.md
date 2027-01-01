# Word letterImages and signData native trace — 2026-12-12

## Confirmed connector inputs

The TD32 trace of `TScanDocument.PerformMethod` at `0x005EE82C` shows four separate dictionary lookups, in this order:

1. `wordConfig`
2. `wordBody`
3. `letterImages`
4. `signData`

The values are passed onward to the WordViewer document-loading routine. The two image-related values are not interchangeable and must remain separate in the Linux bridge.

## letterImages route

The `TWordViwer.LoadDocument` trace at `0x004B7724` uses its `letterImages` argument at two call sites:

- `0x004B7A9C`
- `0x004B7ABD`

Both call `Createtiff.SeparteImages` at `0x004A0148`. The routine accepts an ANSI string and writes a result through an output parameter. The returned result is subsequently passed to an indirect object method at vtable offset `+0x68` in the LoadDocument path.

The SeparteImages routine also calls `THidePrintingThread.Execute` at `0x004A0E88` and iterates an image/result collection. The exact payload delimiter, decoding sequence, temporary-file naming, and identity of the indirect `+0x68` method are not yet proven. The current VMT candidate for `TWordViwer` is explicitly unverified and is not sufficient to name that method.

## signData route

`signData` is retrieved separately by `TScanDocument.PerformMethod` and passed as a separate stack argument to the load routine. WordConfig image fields can refer to it through `paramId='signData'`.

The Linux helper `word_external_parameters.py` already preserves the field binding metadata and has a metadata-safe decoder for the verified signData segment rules: split by the field's `separator`, then URL-decode or Base64-decode each segment according to `encryption`. It reports decoded lengths and the native 1,024-byte acceptance threshold without including payload bytes. The Linux adapter now stages qualifying decoded payloads as private temporary image files in the office-session directory. It does not yet insert images into Writer.

## What this means for the Linux implementation

- Keep `letterImages` and `signData` as distinct request inputs.
- Do not concatenate them, apply the signData separator to letterImages, or infer one parameter from the other.
- The wildcard MIME fix only restores image inventory diagnostics. It does not decode external payloads or insert them.
- Do not map the existing Writer graphic `Image1` to a signature without an exact native-to-Writer anchor proof.
- Preserve the existing metadata-only diagnostics boundary; never write request payload bytes or document text into the diagnostic JSON.

## Next trace

The parallel reverse-engineering workflow has been extended to trace `CreateImageFile` and decode the string constants used by `SeparteImages` and `LoadDocument`. That run is still in progress at the time of this note. Its results must establish the exact payload format and staging behavior before any Linux image insertion code is changed.

## Acceptance evidence still required

A fresh diagnostic from the target Ubuntu desktop is needed after the wildcard MIME correction. It should show whether `letterImages` and `signData` are present, their character lengths, and the decoded signData segment lengths/threshold status. This evidence must be correlated with the new Writer text-field metadata and `word_config_apply_report` before deciding which field and graphic targets to update.


## Additional confirmed data flow

In the same `LoadDocument` trace, the `signData` stack argument is copied into the WordViewer-owned object at offset `+0xF4` (instructions `0x004B7902–0x004B790A`). This confirms it is retained as separate WordViewer state for later field processing; it is not the `letterImages` string passed to `SeparteImages`.

The two `SeparteImages` calls at `0x004B7A9C` and `0x004B7ABD` write a result through the local output slot. The result is then passed at `0x004B7B2F` to an indirect method at offset `+0x68`. The target interface/class for that slot is not yet resolved, so the method is deliberately unnamed.


## CreateImageFile caller trace

The native symbol table resolves `CreateImageFile` at `0x004A0BA8` (736 bytes). Its only direct TD32 caller is `SeparteImages` at call site `0x004A02FB`.

The body enumerates a list-like collection, extracts individual string items, calls `PrintWordDoc` at `0x004A0A68` for each item, and handles the printer/worker result. This points to a file-item conversion/print staging path; it is not evidence that `letterImages` is a single base64 image blob. The exact item separator, input path form, output extension, and `PrintWordDoc` behavior are pending the follow-up string-constant and procedure traces.

The Linux implementation must therefore not decode `letterImages` as base64 merely because `signData` uses base64/urlencoded segments. Those are separate native paths.


## signData consumer boundary

A TD32 class-field reference scan for `TWordViwer+0xF4` found two reads, both inside `TWordViwer.GetCaptionItemFont` at `0x004C1A18` and `0x004C1B0B`. No other consumer was found by this class-field scan. This proves that the stored value is read by the caption-font routine; it does not yet prove that this field is the byte source used by the image-insertion path.

The native trace of `GetCaptionItemFont` is now an explicit follow-up target. Until that procedure is reviewed, keep the statement narrow: `signData` is a separate WordViewer input and a field value used by caption-font processing; its exact role in the image field's final insertion remains unproven.


## Decoded image-staging constants

The follow-up string decode resolved the native image-staging constants:

- `CreateImageFile` uses the delimiter `&` and the extension `.jpg`.
- Its error strings identify the stages `[GetImagesFromXML]` and `[AddImagesToDoc]`, including an explicit "Image file not found" failure.
- `SeparteImages` identifies itself as `CreateTiff.TiffOut`, uses the `.tif` extension, and reports GAM virtual-printer installation/paused-state errors and TIFF conversion success/failure.

The direct call chain is now:

`TWordViwer.LoadDocument` → `SeparteImages` (`0x004A0148`) → `CreateImageFile` (`0x004A0BA8`) → `PrintWordDoc` (`0x004A0A68`).

`CreateImageFile` calls `PrintWordDoc` at `0x004A0C96`; `SeparteImages` calls `CreateImageFile` at `0x004A02FB`. The current evidence therefore points to `letterImages` being a delimiter-separated image-file/XML staging input that is converted through the GAM TIFF-output path, not a single base64 payload. The exact item grammar and how the generated TIFFs are attached remain to be confirmed from the remaining thread/consumer trace.

**Implementation consequence:** do not Base64-decode `letterImages`. Treat it as a separate path/staging contract until its item grammar is proven. Keep `signData` separate; its `TWordViwer+0xF4` consumer is still being traced through `GetCaptionItemFont`.


## LoadDocument image-field metadata constants

The `LoadDocument` constant decode also recovered `image/tif` and `base64`, alongside response-status strings for the document-content result. Its field loop compares a WordConfig field MIME against `image/tif`; this is a separate clue from the generic `image/*` descriptor in the supplied report. The native implementation therefore has more than one image representation in its open path.

Do not normalize every image to JPEG based only on the `.jpg` temporary-file suffix in `CreateImageFile`: the WordConfig image-field path explicitly recognizes `image/tif`, and the exact boundary between the letterImages conversion path and field-level image payloads remains under investigation.


## GetCaptionItemFont: confirmed SetFieldValue consumer

The full `TWordViwer.GetCaptionItemFont` procedure (`0x004C19C0`) confirms that `signData` is used by a native field-setting path, not merely stored:

- It checks the WordViewer instance field at `+0xF4`.
- It copies the `signData` string into a local value and iterates over segments.
- It obtains field-name candidates from the caption-item object and calls `TWordViwer.SetFieldValue` (`0x004BFDB0`) with each segment and its corresponding field name at call sites `0x004C1B8F` and `0x004C1C6B`.
- It checks the segment length against `0x400` (1,024 bytes). Segments meeting the threshold are passed to helper `0x004C17CC`; shorter segments follow a separate fallback path.
- A caption-item property is compared against a constant at `0x004C2718` before selecting one of the field-name paths.

This directly links the `signData` parameter to the native `SetFieldValue` mechanism. It does **not** yet prove that every segment is an image: the exact segment delimiter, field-name source, meaning of the 1,024-byte helper, and output of `0x004C17CC` are pending the next trace.

The Linux implementation currently decodes signData only for metadata and does not apply these segments to Writer. The next parity step is to trace `0x004C17CC` and decode the caption-item constants, then build a fixture-backed mapping from each segment to its exact WordConfig/Writer destination. No field-order or property-order mapping is permitted.


## Implication for the missing date/number fields

Because `GetCaptionItemFont` calls `SetFieldValue` with caption-item-derived field names and `signData` segments, this route may populate additional document fields beyond the custom-property update stage. It is therefore a candidate source for the blank date/number fields, including the user-identified `letterId` number target. No direct mapping from a particular segment to `LetterRegistrationDate`, `LetterRegistrationNo`, `ProduceDate`, or `letterId` has yet been proven.

The fresh Linux report must be correlated across three independent records: `native_special_field_metadata`, `external_parameter_decode_metadata`, and `word_config_apply_report`. A segment must not be assigned to a Writer field until its caption-item field name and Writer destination match exactly.


## signData image-list and AddImageToDoc evidence

The constant decode resolves `0x004C2718` to the literal `signData`. The `GetCaptionItemFont` branch compares a caption-item property with this value before reading the WordViewer `+0xF4` signData string. This is the native parameter-ID gate, not a guessed field-name match.

Additional constants from the same procedure:

- `AddImageToDoc method called.`
- `No sign data. but calling (FillImageField) for clearing image fields area completed.`
- `Image files have invalid format, Length of buffer is : %d`
- `Image files have been created. count: %d`
- `MakeImageList`
- `Ready to call method for add images to doc.`
- `AddImageToDoc succeed.`
- `igLzw32s.Dll unloaded.`

Together with the 1,024-byte branch, these strings establish that qualifying signData segments enter a native image-list and `AddImageToDoc` path, and that the legacy IGLZW32S codec is loaded/unloaded during that path. When signData is absent, the native path explicitly clears the image-field area.

The helper at `0x004C17CC` is named `PrintWordDoc`, but its body does **not** create a `TStringList`. The 2026-12-21 import/disassembly trace resolves IAT `0x0062F800` as `TFileStream`; the helper creates a temporary `.jpg`-suffixed file, converts the decoded UnicodeString to AnsiString, and writes that byte buffer through the stream's virtual write slot `+0x10`. The caller appends the generated path to its separate per-call `TStringList`. This is the payload-to-file staging step, not the complete image decoder or caption renderer. The remaining image-list/attachment helpers called by `GetCaptionItemFont` include `0x004C009C`, `0x004C2EFC`, `0x004C436C`, and `0x004C4DBC`.

This materially narrows the Linux work: preserve the `signData` parameter gate, segment splitting, per-field `SetFieldValue` mapping, 1,024-byte validity check, image-list creation, and exact target insertion. Use libtiff for the Linux TIFF/LZW operation; do not attempt to load the Windows IGLZW32S DLL.


## TIFF worker boundary

The full `Createtiff.THidePrintingThread.Execute` procedure at `0x004A0E88` confirms that the `SeparteImages` path hands work to a dedicated Windows print worker. It prepares temporary/output paths, checks the GAM virtual-printer installation/state, polls the print-job completion path, and handles timeout/failure before reporting TIFF output status.

This is a Windows printer/spooler implementation detail. The Linux replacement should reproduce the required image/TIFF output contract with the native Linux toolchain (LibreOffice/export and libtiff), not reproduce Windows Spooler restarts or GAM printer internals.


## TCaptionItem is a dynamic-array record path, not a standalone VMT class

The TD32 symbol index resolves these related methods:

- `TWordViwer.AddImagesToDoc` at `0x004C0410`
- `TWordViwer.GetCaptionItemFont` at `0x004C19C0`
- `TWordViwer.GetCaptionItems` at `0x004C2B20`, returning a dynamic array of `TCaptionItem`
- `TWordViwer.EmbedTextToImage` at `0x004C436C`, accepting a dynamic array of `TCaptionItem`

The direct caller scan shows `AddImagesToDoc` calls `GetCaptionItemFont` at `0x004C048C`. The VMT resolver found no `TCaptionItem` class candidate; the TD32 signatures instead point to a dynamic-array data structure. The next mapping step is therefore to trace `GetCaptionItems` and `EmbedTextToImage` and recover the `TCaptionItem` record layout and field order, not to infer VMT slot names.


## Helper-name correction from TD32 procedure headers

The procedure-header trace corrected several earlier address guesses based on log strings:

- `0x004C009C` is `TWordViwer.FillMSWFields`, not `AddImageToDoc`.
- `0x004C2EFC` is `StrToAlign`, not `MakeImageList`.
- `0x004C4DBC` is `ProcessWords`.
- `0x004C436C` is `EmbedTextToImage`.

The `AddImageToDoc` text is a log message, not a proven TD32 procedure name. The actual named entry point found is `TWordViwer.AddImagesToDoc` at `0x004C0410`; it directly calls `GetCaptionItemFont` at `0x004C048C`. The expanded workflow now traces `AddImagesToDoc` and `GetCaptionItems` to identify the real insertion routine and caption-record layout. Earlier address-to-name guesses are superseded by these TD32 headers.


## 2026-12-12 follow-up — caption records and image embedding boundary

The completed parallel artifacts provide additional procedure-level evidence:

- `TWordViwer.GetCaptionItems` (`0x004C2B20`) is an XML-driven method returning a dynamic array of `TCaptionItem`. It obtains an XML node/interface, reads a set of named values through the XML-node vtable, checks optional values, and converts a numeric value before returning. The exact XML property literals are being decoded from the constants referenced at `0x004C2D68`, `0x004C2D84`, `0x004C2DA4`, and `0x004C2DC8`; do not invent record member names before that decode completes.
- `TWordViwer.AddImagesToDoc` (`0x004C0410`) obtains a WordConfig field through the XML field interface and conditionally calls `GetCaptionItemFont` (`0x004C19C0`). This confirms the field/record pipeline is driven by the WordConfig XML interface, rather than a fixed Writer object order.
- `TWordViwer.EmbedTextToImage` (`0x004C436C`) consumes a UnicodeString and the `TCaptionItem[]` array. Its body parses a text value and numeric geometry, handles at least two unit-conversion branches, validates a geometry bound, and passes the resulting values to image helper routines. The conversion constants and exact geometry semantics remain pending; do not map them to Writer page coordinates yet.
- The current Linux `image_mapping.py` remains deliberately inventory-only. It can identify exact/case-folded graphic names and known anchor markers, but it does not yet reproduce this native caption-record geometry or insert signData images. That boundary is intentional until the XML property names and record-to-image contract are proven.

The next reverse-engineering pass now decodes the XML property constants referenced by `GetCaptionItems` and traces the image helpers called by `EmbedTextToImage` (`0x004AFE88`, `0x004AFF08`, `0x004AFF10`, `0x004AFEB8`). The expanded workflow was committed as `5c22dd1` and `905682a`; the latter run is still executing.


## Caption styling and ImageGear API evidence — decoded 2026-12-12

The `GetCaptionItems` constant decode recovered the caption style contract:

- Default font name: `Tahoma`.
- Boolean style keys: `bold`, `italic`, `underline`, and `strikeout`.
- Their associated flag values are respectively `0x01`, `0x02`, `0x04`, and `0x08`.
- The method reads a numeric setting and defaults it to `8` when absent. Its precise unit/property label is not yet decoded, so it must not yet be named or mapped to Writer point size.
- These are caption/text-style properties, not signature image field IDs.

The `EmbedTextToImage` API boundary is now exact from its direct callsites and the GEAR32PD import table:

- `0x004AFE88` → `IG_load_file` (loads the source image).
- `0x004AFF08` → `IG_image_resolution_get`.
- `0x004AFF10` → `IG_image_resolution_set`.
- `0x004AFEB8` → `IG_image_delete`.
- Nearby but not called by this `EmbedTextToImage` body: `0x004AFE90` → `IG_save_file`; `0x004AFEC0` → `IG_image_is_valid`; `0x004AFF18` → `IG_IP_color_promote`.

This corrects the earlier broad helper grouping: `EmbedTextToImage` specifically loads an image, reads/sets its resolution, and deletes its image handle. It does not directly call `IG_save_file` or `IG_IP_color_promote` in the decoded body. The text/image composition and output-save boundary must be traced separately before selecting Linux equivalents.

The two floating constants at `0x004C4590` and `0x004C459C` are 80-bit x87 values used as divisors in the coordinate conversion branches. Their exact values and unit interpretation remain pending a raw-byte decode. The procedure also emits `Image resolution detected: %d.`, confirming resolution is part of this caption/image geometry path.


## Focused caption geometry trace — exact XML keys and unit constants

The focused workflow (`48981474089`, artifact `16619632077`) completed successfully and resolved previously unknown values:

- `AddImagesToDoc` compares the field MIME against the exact literal `image/*`.
- Its XML-field path emits `twin filling start.` and `twin filling end.`; the missing image path reports `[AddImagesToDoc]. Image file not found.`.
- `GetCaptionItemFont` reads the exact caption node/key `signText`. This is distinct from the outer request parameter `signData`: `signData` selects the external image-data parameter, while `signText` is a caption-text XML key.
- The image path validates each file before processing; native messages include `ValidateImage FAILED. ImageFiles[%s]: "%s" not exists.` and `Image[%d] is processing.`.
- `GetCaptionItems` uses `Tahoma` as its default font and reads `bold`, `italic`, `underline`, and `strikeout` flags. The flag values are `1`, `2`, `4`, and `8`. A separate numeric property defaults to `8`; its XML key and unit are not yet established.

The two 80-bit x87 constants used by `EmbedTextToImage` are now decoded exactly:

- `0x004C4590 = 39.37`; the code divides coordinate values by this constant, equivalent to multiplying by `0.0254`.
- `0x004C459C = 0.3937`; the code divides coordinate values by this constant, equivalent to multiplying by `2.54`.

These are the inch-to-meter and inch-to-centimeter conversion factors when the incoming values are in inches. The branch selector/caller still needs to establish which unit mode is active in each document. The function also reads image resolution and writes the selected resolution back through `IG_image_resolution_set`; the exact returned geometry is not yet a Writer anchor mapping.

**Implementation consequence:** we can now represent caption style and the two unit conversions explicitly in a future Linux port, but must keep the numeric property name, source unit selector, caption placement, and final Writer insertion anchor unresolved until the remaining caller/field mapping is proven.


## ProcessWords: Word/image DPI and caption style-run path

The expanded full-body trace confirms that `TWordViwer.ProcessWords` (`0x004C4DBC`) is the text-layout stage called after `EmbedTextToImage` and `StrToAlign`:

- It calls `GetCaptionItems` (`0x004C2B20`) while processing the `signText` caption content.
- It reads image resolution and Word PPI and computes a `font-scale` value. The native diagnostic string is `<i> img res: %d, word.ppi: %d, font-scale: %f`.
- Related messages include `embedtext method called` and `image file loaded. Params.Dpi: `.
- This proves the native layout is resolution-aware: caption font metrics are scaled against both the image DPI and the Word document PPI. The exact ratio direction and Writer point conversion still need a variable-level trace before implementation.

This strengthens the Linux parity requirement: the caption text/style path must use the source image's effective DPI and the document's page/font scale; simply applying the XML numeric default `8` as a fixed Writer point size would not match the native behavior.


## Confirmed caption rasterization and output-save stage

The full `ProcessWords` constant decode now resolves the end-to-end caption-image stage:

- `Caption wrapping and calculation end.`
- `image resized from %d*%d to %d*%d. (w*h)`
- `Caption embeded to image.`
- `image saved to file. Params.Dpi: %d`
- `embedtext method succeed.`

The procedure calls `ResizeBitmapCanvas` (`0x004C49EC`) to reshape the bitmap/canvas around the caption runs, then reaches the output-image save helper path (`0x004B0304`/`0x004B030C`). This establishes that the actual raster text/caption composition and file output are in `ProcessWords`/its resize and save helpers, not in the small `EmbedTextToImage` routine alone.

The Linux parity target is therefore a real image transformation pipeline: load source image, preserve/normalize its DPI, calculate font scale using image resolution and Word PPI, wrap the caption, resize the bitmap canvas, render the caption styles, and save the generated image file. It is not equivalent to adding an unrelated Writer text box beside the original signature image.

The helper bodies and the `0x004C5BA4` float constant are the next pending trace outputs; do not hardcode a DPI divisor or image-save format until they are decoded.


## Caption alignment divisor and save-helper qualification

The focused raw-byte decode resolves `0x004C5BA4` as float32 `2.0`. In `ProcessWords`, the value is used in two remaining-space calculations that divide by two; this is part of the text-alignment/centering geometry, not the DPI conversion factor.

The direct callsite scan confirms `ProcessWords` calls `0x004B0304` and `0x004B030C` immediately before the `image saved to file. Params.Dpi: %d` and `embedtext method succeed.` messages. These addresses are outside TD32 procedure ranges, so their actual thunk/interface targets are not yet named. The next focused pass resolves them with PE-level thunk tracing. Do not assign a specific save API or output format to these calls until that trace is complete.


## Correlation with the 2026-12-10 Linux sample JSON

The previously analyzed Almas JSON sample provides a useful fixture boundary for the native trace:

- It contained two active signature field pairs: `SignOfSenderStart/SignOfSenderEnd` and `SignOfSignerStart0/SignOfSignerEnd0`.
- It described 24 configured image fields and one graphic object (`Image1`) plus one frame (`Frame1`). The sample did not prove that `Image1` was the signature image or that it was attached to either active signature pair.
- The Linux report preserved `letterImages` under `extra_parameters` but did not process it. The accepted decoded `signData` segment is image-payload data, not a filesystem path. The native helper `0x004C17CC` writes the decoded bytes to a generated `.jpg`-suffixed temporary file; the generated path, not the decoded bytes, is later consumed by `IG_load_file(path)`. The suffix does not prove that the payload encoding is JPEG. This interpretation is supported by the later 2026-12-20 helper trace in `WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md` (the `Native signData payload-to-Word-field crosswalk` section).
- The native trace now confirms that `signData` is the outer parameter gate, qualifying segments enter the image-list/WordConfig field route, and `signText` supplies caption text/style data used by the rasterization pipeline. The exact segment-to-signature-pair and segment-to-Writer-anchor mappings remain unproven.
- `LetterRegistrationDate` and `LetterRegistrationNo` exist in the Writer document, but the sample analysis did not record their actual values or prove their source mapping. `letterId` remains a distinct letter-number target and must not be conflated with `LetterRegistrationNo`.

**Fixture rule:** use the two active signature pairs and the 24 image-field inventory as test expectations, but do not hardcode `Image1` as a signature or attach any decoded segment to a field by enumeration order. The next Linux acceptance report must show exact source segment identity, native field pair, Writer target/anchor, generated image filename, and inserted graphic relationship without exposing the image payload itself.


## Image output helpers resolved — JPEG and DPI contract

The PE-level thunk trace (`48982356868`, artifact `16620605747`) resolved the two non-TD32 calls in `ProcessWords`:

- `0x004B0304` → `PKIECtrl23.bpl!TIOParamsVals.SetDpi`.
- `0x004B030C` → `PKIECtrl23.bpl!TImageEnIO.SaveToFileJpeg`.

The callsite order is explicit: after caption layout and bitmap resize, `ProcessWords` sets the output image DPI, then saves the result as JPEG, then logs `image saved to file. Params.Dpi: %d` and `embedtext method succeed.`.

This closes the output-format question for the native caption rasterization path: the generated captioned image is JPEG, and its DPI is deliberately set before saving. The Linux equivalent must preserve the image dimensions, JPEG output, and DPI metadata; TIFF/LZW is a separate downstream GAM/letterImages route and must not be conflated with this JPEG save operation.


## Word image-field insertion and signature field selection

The full `FillImgFldsForPrint` (`0x004CCDC8`) and `FillImageField` (`0x004BC30C`) traces expose the native Word field-selection boundary:

- `AddImagesToDoc` compares the WordConfig MIME to `image/*`.
- `FillImgFldsForPrint` uses the exact regular expression `^sign.*end[0-2]?[0-9]?$` when selecting sign-end fields. It also has a special `SignsArea` branch and iterates configured Word fields rather than assuming an image enumeration order.
- `FillImageField` is a Word COM method whose parameters include the Word `_Document`, the target `Field`, a UnicodeString, a `TStringList` of image paths, and two numeric arguments.
- Direct callsites show `FillImageField` is invoked from `FillTextField` (`0x004BC980`) in two branches. The complete `FillTextField` body is now the next trace target.
- The `FillImgFldsForPrint` path also calls `GetFieldIndexInList`, which calls `FillImgFldsForPrint` while iterating the document's field list. This is the native field-aware mapping route, not a fixed position/index mapping.

The sample's `SignOfSenderStart/SignOfSenderEnd` and `SignOfSignerStart0/SignOfSignerEnd0` pairs satisfy the native sign-end naming pattern. This is the first concrete link between the sample's active signature fields and the native image-field selection rule. It still does not prove which specific `signData` segment belongs to which pair; that requires the `FillTextField` and caption-list trace.

**Linux implementation consequence:** select signature destinations by the proven field IDs and native end-field rule, then map each image path through the field-aware list. Do not assign images by field index, XML order, or the `Image1` graphic name.


## Superseding correction — source-pixel preservation is not established (2026-12-28)

The earlier wording above that described the caption pipeline as "load source image → preserve/normalize DPI → render caption → save" is too broad and is withdrawn as a pixel-data claim.

The later exact helper traces establish two separate behaviors:

1. `EmbedTextToImage` (`0x004C436C`) calls GEAR32PD `IG_load_file`, reads and normalizes image-resolution metadata with `IG_image_resolution_get/set`, then deletes the GEAR image handle. The traced helper has no pixel-read, pixel-copy, draw, or `IG_save_file` call. It therefore proves a metadata probe/normalization operation, not preservation or composition of source pixels.
2. `ProcessWords` (`0x004C4DBC)) constructs a fresh `TBitmap`, attaches it to `TImageEnIO`, sets DPI, renders caption text/style runs, and saves the result through `TImageEnIO.SaveToFileJpeg`. The traced body has no `LoadFromFile` or `LoadFromStream` call.

Accordingly, the native path confirms a generated caption JPEG, but does **not** establish that the original decoded `signData` segment's image pixels are present in that JPEG. The original file is loaded by the preceding GEAR helper only for resolution metadata in the traced body. Do not describe this as a source-signature-preserving transform until a pixel-bearing source-to-bitmap call is found.

This also means the caption JPEG cannot currently be treated as the user's handwritten signature bitmap. The separate `letterImages` path remains independent and must be traced from its own payload producer through the Word picture consumer.

Evidence:
- `WORD-SIGNDATA-IMAGEGEAR-PROCESSWORDS-TRACE-2026-12-27.md`, updated 2026-12-28.
- `WORDVIEWER-GEAR-IMAGE-HELPER-CROSSWALK-2026-12-27.md`, corrected exact IAT mapping.
- `WORD-SIGNTEXT-IMAGEENIO-AND-LETTERIMAGES-PATH-SEPARATION-2026-12-28.md`.

No Writer graphic mutation or signer-image association is authorized by this correction.


## 2026-12-28 producer collection interface refinement

The latest producer-side trace further narrows the independent `letterImages` path:

- `SeparteImages` constructs a collection consistent with `TXMLFieldsType` / `IXMLFieldsType`.
- Its interface VTable calls map to the known collection methods: Add at `+0xC0 → 0x00478338`, Insert at `+0xC4 → 0x004783DC`, and the collection's `Get_Id` slot at `+0xC8 → 0x00478444` (the TD32 label/body semantic caveat remains as documented in the root-interface crosswalk).
- `LoadDocument` passes the returned collection to the root `TXMLWorddocumentType` interface at `+0x68`.
- The root interface's verified `Get_Fields` accessor is at `+0xBC` and returns `IXMLFieldsType`. The paired `+0x68` call is therefore a strong candidate for the `Fields` property setter, but the helper thunk `0x0044B568` still needs its exact XMLRTL method contract before this is stated as a closed setter identity.

This confirms the producer's returned object is the native XML fields collection family and strengthens the candidate chain:

`letterImages → SeparteImages → IXMLFieldsType collection → root XML document +0x68 → no-signData GetCaptionItemFont/GetXmlFieldInfo candidate`.

The final consumer join is still open. In particular, the viewer virtual `+0x38` used by the no-signData branch has not been assigned a verified method name, and its result has not yet been tied to the exact `TStringList` filename receiver passed to `GetXmlFieldInfo` / `InlineShapes.AddPicture`. Do not claim that every letterImages item is inserted as one Word InlineShape, or that it maps to a particular Writer graphic. Keep `letterImages` separate from `signData`; keep production Writer mutation fail-closed.



## Explicit supersession note — 2026-12-28

The earlier paragraph in this document stating that `ProcessWords` has no `LoadFromFile` / `LoadFromStream` call and therefore does not establish source-pixel loading is superseded. The later exact dynamic-method trace identifies the call at `0x004C4EFE` as `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean`. It loads the accepted signData temporary path into the attached bitmap before caption drawing; `SaveToFileJpeg` then writes to the same path. The earlier GEAR helper remains only a DPI metadata probe. See `WORD-SIGNTEXT-IMAGEENIO-AND-LETTERIMAGES-PATH-SEPARATION-2026-12-28.md` and `WORD-NATIVE-PROCESSWORDS-IMAGEENIO-RASTER-OUTPUT-2026-12-27.md`.

This supersession closes the native source-pixel load stage only. It does not prove Linux rasterizer parity, exact successful Range bounds, or Writer graphic-anchor mapping. Production Writer mutation remains fail-closed.
