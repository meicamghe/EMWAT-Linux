# Word signData image preparation: ImageEnIO and ProcessWords trace (2026-12-27)

## Scope and evidence

This is a static-analysis crosswalk of the captured Windows binary. It is not a runtime trace of an Almas letter and does not establish signer identity or a Word-to-Writer anchor mapping.

Trace evidence:

- `GetCaptionItemFont`: `0x004C19C0–0x004C2B1F`.
- `ProcessWords`: `0x004C4DBC–0x004C5CDB`.
- `Createtiff.PrintWordDoc`: `0x004C17CC–0x004C19BF`.
- ImageEnIO and VCL Graphics package import descriptors from the Delphi BPL package map.
- Focused helper crosswalk artifact: workflow run `52065688456`, artifact `17957967498`.

## Confirmed data and image preparation chain

1. `GetCaptionItemFont` reads `signData`, splits it using the configured separator and applies the native decoded-size threshold `0x400`.
2. Accepted decoded segments are passed to `0x004C17CC` at call sites `0x004C1BD9` and `0x004C1CAA`. The helper creates a temporary path, stores that path in the caller's output string, constructs a `System.Classes.TFileStream` (IAT `0x0062F800`) for that path, and writes the supplied UnicodeString payload through the stream. The path is then added to the per-call string list.
3. At `0x004C224B`, `GetCaptionItemFont` retrieves a string-list item into local `[EBP-0x10C]`; at `0x004C2259`, it passes that path in EDX to `ProcessWords`. Thus the path supplied to `ProcessWords` comes from the collected temporary-file path list.
4. `ProcessWords` creates an ImageEnIO object: `0x004C4EC5` calls thunk `0x004B02FC`, which jumps through IAT `0x00630ED0` to `PKIECtrl23.bpl!Imageenio.TImageEnIO.Create(TComponent)`.
5. It creates a VCL `TBitmap` instance through the class reference at IAT `0x0062FB48`, then calls `0x004B031C` at `0x004C4EE2`. This thunk jumps through IAT `0x00630EC0` to `TImageEnIO.SetAttachedBitmap(TBitmap)`.
6. Later, `ProcessWords` obtains the `TIOParamsVals` subobject at ImageEnIO offset `+0x1E4` and calls `0x004B0304` at `0x004C5668`. The thunk jumps through IAT `0x00630ECC` to `TIOParamsVals.SetDpi(Integer)`; the integer argument is the routine's stack parameter.
7. At `0x004C5684`, `ProcessWords` calls `0x004B030C` with the ImageEnIO instance and the path previously retrieved from the string list. This thunk jumps through IAT `0x00630EC8` to `TImageEnIO.SaveToFileJpeg(WideString)`. Because the list contains the path returned by `PrintWordDoc`, the JPEG save targets the same temporary path that was first opened as a TFileStream for the UnicodeString payload.

**This resolves the previous uncertainty:** the native `ProcessWords` path does invoke `SaveToFileJpeg`, and the destination is the path retrieved from the temporary-path list. The code creates/attaches a bitmap, sets the output DPI, and saves JPEG data at that path. The earlier conclusion that no direct SaveToFileJpeg call had been established is superseded by this focused thunk/caller crosswalk.

## What this does and does not prove

- The accepted decoded `signData` segment is passed as a UnicodeString payload to `0x004C17CC`, which writes it to a temporary file. `ProcessWords` later saves JPEG data to the same path. This is a transform/output stage; it is not evidence that the original staged bytes themselves are JPEG image data or that the file is inserted into Word at that point.
- The rasterization path is now demonstrably caption-oriented, not a simple raw-image file load. The RTTI `TCaptionItem` record is 0x20 bytes with this exact layout: `+0x00 fontNameRTL`, `+0x04 fontNameLTR`, `+0x08 fontStyleRTL`, `+0x0C fontStyleLTR`, `+0x10 fontSizeRTL`, `+0x14 fontSizeLTR`, `+0x18 Align`, `+0x19 VAlign`, and `+0x1C Text`. `TTextAlign` RTTI values are `0=taNone`, `1=taRight`, `2=taCenter`, `3=taLeft`, `4=taTop`, `5=taMiddle`, `6=taBottom`; `TDirection` values are `0=dUnknown`, `1=dRTL`, `2=dLTR`. Style parsing recognizes `bold`, `italic`, `underline`, and `strikeout`. Despite its TD32 name `GetCaptionItems`, routine `0x004C2B20` copies one 0x20-byte `TCaptionItem` record, selects the RTL/LTR font properties according to the direction argument, creates/configures a VCL `TFont`, scales its size, and returns that font object. At callsite `0x004C54B9`, `ProcessWords` passes the returned object to `TCanvas.SetFont` through thunk `0x00404574`. The canvas then measures text through `TCustomCanvas.TextWidth` (`0x00404564`) and `TCustomCanvas.TextHeight` (`0x0040455C`), while `ResizeBitmapCanvas` (`0x004C49EC`) traverses structured item arrays and performs geometry/metric calculations. `ProcessWords` entry contract is established from its prologue: EAX is the viewer instance, EDX is the output-path UnicodeString, ECX is a dynamic array (the prologue calls Delphi dynamic-array AddRef helper `0x00401408` on it), and `[EBP+0x08]` is the DPI input used for scale calculation. The caller at `0x004C2259` passes the generated output path in EDX and the caption-item array in ECX. At `0x004C559F`, canvas VMT slot `+0x90` is mapped with high confidence to `TCanvas.TextOut(Integer,Integer,UnicodeString)`: the receiver is returned by `TBitmap.GetCanvas`, EDX/ECX carry the computed X/Y coordinates, and the UnicodeString was pushed at `0x004C555D` and remains on the stack after the intervening `TextHeight` call. This confirms actual caption text drawing onto the bitmap. The TD32-labelled `TWordViwer.ClearClipboard` routine at `0x004C4D64` is called with the `TBitmap` instance; its receiver is proven by the `TBitmap.GetCanvas` thunk `0x00404654`. It sets the canvas brush style/color through `TBrush.SetStyle` (`0x0040454C`) and `TBrush.SetColor` (`0x00404544`), then calls the bitmap VMT slot `+0x6C` with width/height. The VCL package import map identifies the corresponding method as `TBitmap.SetSize(Integer,Integer)` (IAT `0x0062FA24`). The TD32 `ClearClipboard` label is therefore not accepted as semantic proof of clipboard activity; this routine is a bitmap canvas resize/setup helper. The current trace does not show the staged file bytes being loaded as an image.
- The native output path and JPEG generation do not establish which Word `Field` consumes the result, whether it becomes `Field.Result` or a different picture object, or which Writer graphic is its counterpart.
- Do not use the TD32-labelled `Get_InlineShapes` wrapper as insertion proof: its dispatch descriptor was independently crosswalked to `AttachedTemplate`, not an InlineShapes getter.
- `Fields.Update` remains confirmed in the separate print-refresh path, but it does not identify the specific field type or image being refreshed.

## Linux adapter consequence

Linux must preserve the two distinct stages:

1. Decode and stage the accepted `signData` segments as opaque, session-private inputs.
2. Produce or update a Writer graphic only after the native raster-output path, exact Word field consumer, and same-document Writer anchor are crosswalked.

`LibreOfficeAdapter._apply_staged_signature_graphics` therefore remains fail-closed with `skipped_no_exact_mapping`. A staged-segment index, a temporary filename, or a Writer twin occurrence is not sufficient signer or anchor identity. No production Writer image mutation is enabled.

## External parameter ingress and separation from letterImages

The traced `TScanDocument.PerformMethod` routine (`0x005EE82C`) performs four `TDictionary.TryGetValue` lookups using these exact keys: `wordConfig` (`0x005EE9F4`), `wordBody` (`0x005EEA88`), `letterImages` (`0x005EEAA0`), and `signData` (`0x005EEABC`). The first two values are Base64-decoded by helper `0x004735D0`; `letterImages` and `signData` are passed through as separate raw string values.

At the `LoadDocument` call (`0x005EE949`), the register/stack contract is: EAX=`wordConfig`, EDX=`wordBody`, ECX=`letterImages`, and the additional stack argument at callee `[EBP+0x10]`=`signData`. `LoadDocument` copies that stack string to `TWordViewer+0xF4 SignData` at `0x004B7902`. Separately, it passes the `letterImages` value saved at `[EBP-0x20]` to helper `0x004A0148` at `0x004B7A97` and `0x004B7ABA`. This directly confirms that `letterImages` and `signData` are independent ingress paths; they must not be merged or treated as interchangeable image payloads.

## Reachability caveat for the AddImagesToDoc branch

The static call chain `GetDocFieldName (0x004BB81C) → GetDocFieldIndex (0x004C0550) → AddImagesToDoc (0x004C0410) → GetCaptionItemFont (0x004C19C0)` is internally consistent, but the latest direct-call and raw-pointer scans found no direct callers or exact pointer references to `GetDocFieldName`. Its runtime entry may be indirect/externally registered, or this branch may be dormant in the captured workflow. Therefore the native signData/text-image pipeline is proven as a routine chain, but it is not yet proven to run on every document open or print. Separately, the active print-preparation chain `BGPrintWithGamPrintOptions → GetFieldIndexInList → FillImgFldsForPrint → GetXmlFieldInfo → FillTextField/FillImageField` remains independently established. Do not conflate these two paths until their runtime trigger is identified.

## TWordViewer data members at the native boundary

The TD32 class-field table independently names the relevant viewer members: `TWordViewer+0xE8 = FieldsList`, `+0xEC = ImgFieldsList`, and `+0xF4 = SignData`. `TWordViewer.LoadDocument` populates `SignData` at `self+0xF4`: at `0x004B7902` it passes `[EBP+0x10]` to Delphi UnicodeString assignment helper `0x00401250`. Its direct caller is `TScanDocument.PerformMethod` at `0x005EE961`; the exact upstream dictionary key/argument mapping is still under trace. `GetCaptionItemFont` later reads `SignData` from `[ESI+0xF4]` at `0x004C1A18` and `0x004C1B0B`. Separately, it scans the XML field collection for the exact `paramId` literal `signText` at `0x004C1DCF` (string constant `0x004C287C`) and follows the matching field-value path. It calls `StrToAlign` (`0x004C2EFC`) at `0x004C2156` to parse alignment metadata. Inside `StrToAlign`, four XML-sourced strings are converted through helper `0x004C2DE0`; zero results are defaulted to `2=taCenter`, `6=taBottom`, `2=taCenter`, and `6=taBottom` respectively (`0x004C3101–0x004C311F`). The exact mapping of those four values to RTL/LTR and horizontal/vertical fields remains to be confirmed. The `TCaptionItem` record supplies per-direction font/style/size and alignment settings; the `signText` field supplies the text content path consumed by the rasterizer. `StrToAlign` (`0x004C2EFC`) is the builder for the `TCaptionItems` dynamic array consumed by `ProcessWords`: it allocates the output array using dynamic-array typeinfo `0x004B09B8`, then writes 0x20-byte records at stride `index*0x20`. The field assignments match the RTTI layout: font names at `+0x00/+0x04`, font styles at `+0x08/+0x0C`, font sizes at `+0x10/+0x14`, parsed `Align`/`VAlign` bytes at `+0x18/+0x19`, and decoded text at `+0x1C`. The text field is decoded through Base64 helper `0x004735D0`; if that branch fails validation, it falls back to URL decoder `0x0045518C`, then assigns the decoded UnicodeString to the record's `Text` field (`0x004C3C0E` or `0x004C3C3C`). `GetCaptionItemFont` passes this array to `ProcessWords` at `0x004C2259`. A native positional join is now visible: it finds the XML field whose `paramId` is `signText` and stores that field index at `0x004C201A` in `[EBP-0x2A]`; it then iterates the accepted temporary-path `TStringList` from index `EBX` (`0x004C208C`). For each path index it calls `StrToAlign` at `0x004C2156` with the `signText` field index in EDX and the current accepted-path index in ECX, then calls `ProcessWords` with that path and the resulting `TCaptionItems` array. Thus the native code pairs each accepted output path with the same-index `signText` entry. `StrToAlign` selects the original `signText` child node using that path index, checks its `Text` value (`0x004C31FB`), and skips the item if the text is empty; only non-empty items increment the compact `TCaptionItems` output-array length (`0x004C3202`). Therefore the original child index must be preserved separately from the compact non-empty caption-array index. Empty child nodes must not shift later path-to-text associations. This is a data-path association only; it does not establish signer identity or a Word-field/Writer-anchor identity. The Linux adapter must use the accepted-path `segment_index` for this pairing, not the original `source_segment_index`, and must retain the original XML child index even when some text entries are empty; it still must not infer signer identity from the ordinal.

## Pre-render image load and DPI stage

Before `ProcessWords`, `GetCaptionItemFont` calls `EmbedTextToImage` at `0x004C2186` with the current accepted-path filename and an output integer. `EmbedTextToImage` (`0x004C436C`) URL-decodes that filename (`0x00455108`), calls helpers `0x004AFE88` and `0x004AFF08` to inspect/load image information, converts the returned dimensions/resolution using constants at `0x004C4590` or `0x004C459C`, clamps the resulting DPI, and calls `0x004AFF10` with the path and normalized values before cleanup via `0x004AFEB8`. The resulting DPI is then used by `ProcessWords` as its stack argument `[EBP+0x08]` at `0x004C2259`. The exact helper-to-ImageEnIO method crosswalk is still pending, so do not yet label `0x004AFE88` as a specific `LoadFromFileAuto` call; however, this proves there is a pre-render image-file handling stage, separate from the later caption drawing.

## RTL/LTR mixed-run and line-layout records

The adjacent RTTI records define the renderer's text model:

- `TStrPart` (8 bytes): `dir` enum at `+0x00`, `Text` UnicodeString at `+0x04`.
- `TWord` (12 bytes): `NewLine` at `+0x00`, `FText` UnicodeString at `+0x04`, `SParts` dynamic array at `+0x08`.
- `TLine` (8 bytes): `LineWidth` at `+0x00`, `LParts` dynamic array at `+0x04`.
- `TWrapRecord` (12-byte record): `LineHeight` at `+0x00`, `Words` dynamic array at `+0x04`, `Lines` dynamic array at `+0x08`; its associated class metadata also names `LineCount`, `TotalHeight`, and `reset`.

`ResizeBitmapCanvas` calls `0x004C468C` at `0x004C4A34` to split the caption string into `TStrPart` records. The helper walks Unicode code units, creates/merges directional sub-runs, and writes `dir` values `1`/`2` with each segment's text. The exact codepoint constants used by its classification branches (`0x004C49A8`, `0x004C49AC`, `0x004C49CC`) are being decoded in a focused helper run. At `ProcessWords` callsite `0x004C5259`, each 0x20-byte `TCaptionItem` array element is passed to `ResizeBitmapCanvas` (`0x004C49EC`). That helper copies the record and passes its `Text` field at offset `+0x1C` to `0x004C468C`, which builds the `TStrPart` directional-run arrays. `ProcessWords` also reads the record's `VAlign` byte at `+0x19` (`0x004C5280`): enum values `4=taTop`, `5=taMiddle`, and `6=taBottom` select the vertical placement branch. The horizontal `Align` byte at `+0x18` is present in the record and parsed from XML, but its final rendering use has not yet been isolated. The raster path therefore preserves directional sub-runs inside a word: each `TStrPart.dir` selects the corresponding RTL/LTR font properties from `TCaptionItem`, while the segment's `Text` is measured and drawn at computed coordinates. This is the native mixed-direction layout model that a Linux renderer must preserve; treating a signature caption as one undifferentiated string can change shaping, font choice, and line placement.

## Consequence for the Linux implementation

The Windows sequence is now materially clearer: the decoded `signData` segment is first written as a UnicodeString payload to a temporary path; the native renderer then configures a `TFont` from `TCaptionItem`, measures and positions text, draws it through `TCanvas.TextOut` onto a `TBitmap`, and saves the bitmap as JPEG to that same path. Therefore the `.jpg` filename created by `PrintWordDoc` is only a temporary path convention until `ProcessWords` completes. The decoded segment bytes must not be treated as a finished JPEG or inserted directly into Writer. The exact serialization mapping from each decoded segment to the `TCaptionItem` text/metadata remains to be proven; the rendering operation itself is now established.

In the traced `ProcessWords` call chain, no ImageEnIO `LoadFromFile`/`LoadFromStream` operation is present: it constructs a fresh `TBitmap`, attaches it to `TImageEnIO`, sets DPI, and calls `SaveToFileJpeg`. Thus the prior bytes written to the temporary path are not consumed as a source image by this routine; the path is reused as the generated JPEG destination. This conclusion is scoped to the traced native path, not every possible image path in the application. Importantly, `GetCaptionItemFont` also calls `EmbedTextToImage` (`0x004C436C`) at `0x004C2186` before `ProcessWords`; it receives the same temporary path and has a separate helper chain (`0x004AFE88`, `0x004AFF08`, `0x004AFF10`, `0x004AFEB8`). The native string table includes messages for “image file loaded” and “Caption embedded to image” in this path. Those helpers are now being traced, so the overall pipeline may load/use the original segment file before the later `ProcessWords` stage; do not conclude that the staged bytes are unused.

This changes the likely Linux implementation target from “insert each decoded segment as an image” to “reproduce the native caption/font/layout rasterization, then associate each rendered output with the exact Word field and Writer anchor.” No such production renderer or image mutation has been enabled yet.

## Next trace targets

1. Trace the remaining Word field consumer and the exact mapping from each generated JPEG to its Word field and Writer anchor; the bitmap's text-rendering operation is now resolved.
2. Trace the output-path list construction and the native image-field consumer after `ProcessWords`.
3. Establish the exact Word `Field` and its result/picture association, then match it to the same-document Writer anchor offsets.
4. Keep signer identity unknown unless explicit same-document signer metadata and exact field-anchor association are both present.

## Validation guardrails

- This update changes analysis documentation only; no application behavior changed.
- No Writer graphic mutation was enabled.
- Debian package and Ubuntu offline-installer jobs remain skipped; no final release was built.
- PR #81 remains Draft/open/unmerged until explicit authorization.
