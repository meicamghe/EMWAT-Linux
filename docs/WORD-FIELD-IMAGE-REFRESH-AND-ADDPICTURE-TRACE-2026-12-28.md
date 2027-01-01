# Word field image refresh and AddPicture filename contract — 2026-12-28

## Evidence

This trace combines Word field print-refresh run `52278177222`, artifact `18041898998`, the native Word picture-insertion trace for `GetXmlFieldInfo` (`0x004BCA88`), and the signature XML trace run `52278177255`, artifact `18043302296`.

## Field-name to FieldsList mapping

`TWordViwer.CollectFieldsSets` at `0x004CB5E4`:
- reads the dynamic array at `TWordViwer+0xE8` (`FieldsList`);
- obtains its length via the Delphi dynamic-array helper;
- iterates entries at a 16-byte stride (`index * 0x10`);
- compares the UnicodeString pointer at entry offset `+0x00` with the requested field name using `0x00403248`;
- `0x00403248` resolves to `rtl230.bpl!System.SysUtils.CompareText(UnicodeString, UnicodeString)`;
- returns the matching byte index, or `0xFF` when no entry matches.

This proves case-insensitive field-name lookup for this collection. It does not establish signer identity.

## FieldsList record fields consumed by FillImgFldsForPrint

`FillImgFldsForPrint` at `0x004CCDC8`:
- iterates the Word `Fields` collection via `Fields.Count` (+0x28) and `Fields.Item` (+0x38);
- reads `Field.Code.Text` and parses the field name through `GetDocFieldName` (`0x004BB81C`);
- applies regex `^sign.*end[0-2]?[0-9]?$` at `0x004CD094`; a positive match skips that field in this loop;
- treats `SignsArea` (`0x004CD0D0`) as a separate special case and calls `FillTextField` (`0x004BC980`);
- otherwise calls `CollectFieldsSets` (`0x004CB5E4`) to obtain the FieldsList index.

For a matched entry, the code indexes `FieldsList` at a 16-byte stride:
- `+0x00`: field-name UnicodeString used by `CollectFieldsSets`;
- `+0x04`: flag byte used to select the text/value path versus the image-list path;
- `+0x08`: value passed to `FillTextField` when the flag is zero;
- `+0x0C`: signed byte used as an index into `ImgFieldsList` when the flag is nonzero.

When the flag is nonzero, `FillImgFldsForPrint` reads `TWordViwer+0xEC` (`ImgFieldsList`) using that image index, checks the associated list count, then calls `0x004CCBBC`.

## ImgFieldsList producer and caller distinction

`FillMSWFields` at `0x004C009C` constructs the arrays. Its callers include `GetDocFieldIndex` (`0x004C0550`) and `GetCaptionItemFont` (`0x004C19C0`), but their stack flags differ:
- The traced `GetDocFieldIndex` calls pass zero in the image-branch flag slot; those calls populate the `FieldsList` text/value record and do not append an `ImgFieldsList` image record.
- The traced `GetCaptionItemFont` call at `0x004C2294` passes flag `1`; this enters the image branch. Its source object argument is the local `TStringList` created at `0x004C1AC0`.

That source `TStringList` is populated from accepted external `signData` segments: each accepted decoded segment is written through `0x004C17CC` to a temporary path and the path is added to the list. The image branch of `FillMSWFields` creates a new object at `ImgFieldsList+0x08`, obtains a string from the source list through virtual slot `+0x1C`, then calls virtual slot `+0x30` on the new object with that string. The EAX return is stored at `ImgFieldsList+0x04`. The exact method identities of source slot `+0x1C`, destination slot `+0x30`, and source-list path insertion slot `+0x3C` are pending the concrete VMT crosswalk; do not label them `GetTextStr`, `Add`, or `AddObject` until that crosswalk completes.

The exact meaning of source-list slot `+0x1C` is being cross-checked against the concrete VMT; do not yet assume it returns one path rather than the list's serialized text. The source list is iterated by `GetCaptionItemFont`, so cardinality and one-path-per-record behavior need explicit confirmation.

## Exact AddPicture filename source

The call boundary at `GetXmlFieldInfo` (`0x004BCA88`) establishes the final filename source:
- The helper `0x004CCBBC` passes the `ImgFieldsList[imageIndex]+0x08` object into `GetXmlFieldInfo` stack arguments.
- `GetXmlFieldInfo` uses that object at `[EBP+0x10]` as a VCL `TStrings` receiver: it calls virtual slot `+0x0C` with the current item index and an output string location.
- The returned UnicodeString is converted to the Word-compatible WideString form and pushed as the filename argument to `InlineShapes.AddPicture` at `0x004BED74`.
- The same list object's `Count` is read through slot `+0x14`; the insertion loop walks item indices from `Count-1` down to zero.

Therefore the final Word picture filename comes from a string item in the per-entry `TStringList` at `ImgFieldsList+0x08`. It is not taken directly from the raw dynamic-array member at `ImgFieldsList+0x0C`; that member and its length are separate arguments to `GetXmlFieldInfo`, and their semantics remain unresolved.

## Separate letterImages path

Keep the intermediate file writer and the final TIFF worker stages distinct:

- `SeparteImages` (`0x004A0148`) parses the separate `letterImages` input and builds an XML image-field collection.
- It calls `CreateImageFile` (`0x004A0BA8`) for individual list items. `CreateImageFile` uses delimiter `&` and an intermediate `.jpg` suffix; its helper `PrintWordDoc` (`0x004A0A68`) writes the supplied UnicodeString buffer bytes to a stream. That is a raw buffer-to-file write, not proof of JPEG encoding.
- `SeparteImages` also uses the `CreateTiff.TiffOut` / GAM virtual-printer worker path (`THidePrintingThread.Execute`, `0x004A0E88`) and a `.tif` output extension. The separate LoadDocument field loop compares MIME against `image/tif`.

Therefore the `.jpg` suffix is an intermediate staging name only; the final letterImages representation is associated with a distinct TIFF/`image/tif` path. Do not Base64-decode `letterImages` using the `signData` rules, and do not conflate this TIFF worker path with the signData caption JPEG path.

The no-signData `GetCaptionItemFont` call to `GetXmlFieldInfo` remains a candidate consumer for the XML image-field collection produced by `SeparteImages`. The exact collection → viewer +0x38 → TStrings filename-list join is still pending VMT crosswalk; do not mark the letterImages-to-AddPicture chain fully closed yet. See also `WORD-SIGNTEXT-IMAGEENIO-AND-LETTERIMAGES-PATH-SEPARATION-2026-12-28.md`.

## Remaining proof obligations

- Resolve source-list virtual slot `+0x1C` from the `TStringList` VMT and confirm whether it returns a single path or serialized list text.
- Trace the source string added to the per-entry `ImgFieldsList` list and its exact relationship to the `ProcessWords` JPEG destination.
- Determine whether/how the separate `letterImages` output is consumed by a distinct `GetXmlFieldInfo` call.
- Identify any stable same-document signer mapping. Do not infer identity from array order, image index, size, or technical suffix.

No Writer graphic mutation is authorized by this trace.

## signData caption JPEG path into the image-list producer

`GetCaptionItemFont` provides the currently traced image-branch caller:
- It creates the source `TStringList` at `0x004C1AC0` using class reference `0x0062F810`.
- Accepted external `signData` segments are decoded and written to per-segment temporary paths through `0x004C17CC`; the resulting path is passed to source-list virtual slot `+0x3C` (exact VMT method name pending).
- The routine iterates the source list using Count (+0x14) and Strings[index] (+0x0C). For each accepted path it calls `ProcessWords` (`0x004C4DBC)); the ImageEnIO stage creates a fresh `TBitmap`, sets DPI, and writes a JPEG back to that path through `TImageEnIO.SaveToFileJpeg`.
- It then calls `FillMSWFields` at `0x004C2294` with image-branch flag 1, the caption dynamic array, and the source `TStringList` object.
- `FillMSWFields` obtains a string from that source list through virtual slot `+0x1C`, then stores it as an item in the per-entry list at `ImgFieldsList+0x08`.
- The later `GetXmlFieldInfo` consumer retrieves an item from that per-entry list through +0x0C and uses it as the `InlineShapes.AddPicture` filename.

This is a strong end-to-end connection from the `signData` caption-rasterization path to native Word picture insertion. The exact source-list +0x1C method name and the cardinality semantics remain open: if the source list has multiple paths, it is not yet proven whether +0x1C returns a single item or a serialized list. The dedicated `TStringList` VMT slot trace is now queued.

The source-pixel question is closed by the later dynamic-method crosswalk: at `0x004C4EFE`, `ProcessWords` dispatches ImageEn dynamic method ID `-20` through `@System@@CallDynaInst`; the exact signature is `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean`. It loads the accepted signData temporary path into the attached bitmap before caption drawing. The subsequent `SaveToFileJpeg` call writes to the same path. The earlier conclusion that the bitmap had no identified source-image loader is superseded. The helper `0x004C4D64` still configures bitmap graphics/font state, and the Canvas drawing dispatch remains separately cross-identified by its X/Y/WideString signature. Keep the independent `letterImages` TIFF path distinct.

## All direct GetXmlFieldInfo callsites

The signature XML trace found three direct callers of `GetXmlFieldInfo` (`0x004BCA88`):
1. `GetCaptionItemFont` at `0x004C1A82`: called on the early/fallback branch, with a local interface at `[EBP-0x40]` and the WordXP document interface at `TWordViwer+0x48`. This is a separate XML-field path; its stack arguments and source list are not yet mapped.
2. `GetCaptionItemFont` at `0x004C2329`: called after the signData caption-rasterization loop, with a different local interface at `[EBP-0x114]`. This is the signData-related callsite.
3. `WordAppDocumentBeforeClose` at `0x004CCCC9`: called from `FillImgFldsForPrint` and passes the per-entry `ImgFieldsList` data.

The first callsite may be the route by which XML-backed images (potentially including `letterImages`) reach Word, but the current evidence does not establish that identity. Do not claim that `letterImages` is consumed by any of these three paths until the first call's stack arguments and XML object provenance are joined.

## Candidate XML/letterImages consumer call

There is now a concrete candidate path for the separate `letterImages` ingress:
- `LoadDocument` (`0x004B7724`) calls `GetImagesFromXML` (`0x004A0148`) with the `letterImages` XML string, then calls the root XML document interface at `+0x68` with the returned object.
- On the early branch of `GetCaptionItemFont` (`0x004C19C0`), when the input field's `+0x50` flag is false and viewer `SignData` at `+0xF4` is null, it calls the viewer's virtual slot `+0x38` twice. The first result is retained in local `[EBP-0x3C]`; the second in `[EBP-0x40]`.
- It then calls `GetXmlFieldInfo` (`0x004BCA88`) with the WordXP document interface and those two local objects. From the call stack, `[EBP+0x10]` inside `GetXmlFieldInfo` is the first object; that routine treats it as the indexed string-list receiver used to obtain AddPicture filenames. The second object is the XML field interface supplied in ECX.

This is consistent with the XML collection produced by `GetImagesFromXML` being consumed through the no-signData branch, but the exact viewer +0x38 method identity and proof that its collection is the object assigned by the root +0x68 setter remain pending. The VMT trace now includes `TWordViwer` and `TXMLWorddocumentType` to resolve that. Until then, label this a candidate `letterImages`-to-AddPicture path, not a fully closed proof.

### What the letterImages parser constructs

The complete `SeparteImages` procedure (`0x004A0148`) adds useful producer-side detail:
- It creates a temporary `TStringList`-class object at `[EBP-0x20]`.
- When the `letterImages` input is present, it calls helper `0x004A0BA8`, iterates the returned list through Count (+0x14) and indexed string getter (+0x0C), and forwards each extracted string to the temporary list through virtual slot +0x3C.
- It then creates a second XML-oriented object/collection and iterates the path list while populating per-image field objects through several virtual setters/adders. The exact concrete class and method names for those slots are pending the VMT crosswalk.
- The procedure returns the constructed collection to `LoadDocument`, which passes it to the root XML document interface at +0x68. The collection class is consistent with `TXMLFieldsType`: its interface VTable Add method at +0xC0 maps to `0x00478338`, with Insert at +0xC4 and Get_Id at +0xC8.

This confirms that `letterImages` produces an XML image-field collection built from extracted path strings. It makes the no-signData `GetCaptionItemFont` call a strong candidate consumer of that collection. The exact join from the returned collection to the viewer +0x38 getter and then to the `GetXmlFieldInfo` filename list remains pending; do not mark the letterImages-to-AddPicture path fully closed yet.

### ProcessWords bitmap provenance — narrowed, not closed

The call boundary at `0x004C4DBC` shows:
-  `0x004C4ED4` calls `0x00404614` with class reference `0x0062FB48`; its thunk resolves through IAT `0x0062FAA0` to `vcl230.bpl!TBitmap.Create`. The returned object is stored in `[EBP-0x28]`.
- The same object is passed to `TImageEnIO.SetAttachedBitmap` at `0x004C4EE2`.
- The traced direct call list contains no identified `TBitmap.LoadFromFile/LoadFromStream` or `TImageEnIO.LoadFromFile` call.
- Before `SaveToFileJpeg`, `ProcessWords` calls `0x004C4D64` at `0x004C533D`. That helper obtains graphics/font state from the bitmap and invokes a virtual method at slot `+0x6C`; exact receiver/method semantics are pending the focused graphics VMT crosswalk.

The later `LoadFromFileAuto` crosswalk proves that the accepted signData source image is loaded into the attached bitmap before caption rendering. The native JPEG therefore contains the loaded source image with caption processing applied; it is not merely a blank caption canvas. The unresolved items are Linux rasterizer parity, exact successful Range bounds, and the Word InlineShape/Range → Writer graphic anchor association.

### Viewer +0x38 VMT ambiguity

A current candidate derived from the `TWordViwer` VMT scan is `0x004C31F0` for the viewer virtual slot `+0x38`. That address lies inside `StrToAlign` (`0x004C2EFC–0x004C436B`), not at its TD32 procedure entry. The instruction at `0x004C31F0` is an interior `lea edx, [ebp-0x84]` within StrToAlign's existing stack frame, so it cannot be treated as an ordinary method entry. It is therefore not safe to name this as a real viewer method yet. The dedicated VMT trace checks whether the candidate is an interior/shared-code target, and a second candidate VMT base `0x004B10E4` is being inspected. Until those checks settle, the viewer +0x38 → list/field output relationship remains provisional.

## Linux adapter parity gap identified

A read-through of the current Linux implementation shows the likely missing branch:
- [`word_external_parameters.py`](https://github.com/meicamghe/EMWAT-Linux/blob/cc11c9fe73a7afb5899ade387edd6f21263887c6/python/src/emwat_linux/word_external_parameters.py) inventories all `paramId` bindings, but its decoder/stager is explicitly documented and implemented for the verified `signData` segment contract: caption-item separator, Base64/URL decoding, 0x400 gate, and raw `.jpg`-suffixed staging. It does not implement the native `SeparteImages` / GAM TIFF worker pipeline.
- [`word_assets.py`](https://github.com/meicamghe/EMWAT-Linux/blob/cc11c9fe73a7afb5899ade387edd6f21263887c6/python/src/emwat_linux/word_assets.py) decodes inline `image/*` field payloads and inventories external references, but it does not turn an external `letterImages` binding into the per-image TIFF/XML field collection seen in the Windows trace.
- `build_staged_writer_graphic_updates` currently requires a separately produced JPEG `rasterized_path` and an exact safe Writer anchor mapping. There is no corresponding external `letterImages` TIFF asset/anchor producer.

This identifies a separate general-image parity gap: Linux currently has no demonstrated equivalent of the Windows `letterImages → intermediate files → GAM TIFF/image-tif fields` route. This is not the proven signData signature-image source. The later dynamic-method trace closes the signData source-load and Word AddPicture path; the signature-specific Linux gap is that raw signData is staged but no native-equivalent load/caption/JPEG rasterizer currently produces `rasterized_path`. Keep the two paths separate and keep Writer mutation fail-closed until the Writer anchor association is proven.


Implementation detail: `editword_request.py` preserves all external `paramId` bindings in the request, but `libreoffice_adapter.py` explicitly skips every binding whose `parameter_id` is not `signData`. Thus `letterImages` is currently captured as metadata and then ignored by the adapter; it is not accidentally decoded with the signData rules. This is the precise Linux-side missing branch to implement after the native parser/anchor join is closed.

### TIFF worker ordering and native symbols

The existing full `SeparteImages` disassembly provides one more boundary:
- `SeparteImages` calls `0x004A0E88` on the input string before calling `CreateImageFile` (`0x004A0BA8`). The TD32 string table contains the decorated `Createtiff.TiffOut` symbol, and `0x004A0E88` is the immediate next procedure after `CreateImageFile`; treat this as the `TiffOut` candidate pending the dedicated body trace.
- Later in `SeparteImages`, it constructs a thread-like object from class reference `0x0062F800` and invokes its first virtual method at `+0x00`. The TD32 string table contains `Createtiff.THidePrintingThread.Execute` (THidePrintingThread.Execute) and `Zanprinter.SetPrinterForTiffout`, consistent with the hidden TIFF worker path.
- `CreateImageFile` (`0x004A0BA8–0x004A0E87`) separately splits the input into items, converts each item through helpers, and calls `PrintWordDoc` (`0x004A0A68`) to write the resulting buffer to an intermediate file. The `SeparteImages` procedure then builds the XML image-field collection.

The order matters: `TiffOut` is called before `CreateImageFile`, while the thread-like worker is invoked later. Do not simplify this into a direct JPEG-to-TIFF conversion until the `TiffOut`, conversion helpers, and worker method bodies are traced. The ImageEnIO workflow now targets `0x004A0E88` and the conversion helpers.

TD32 symbol inventory also contains `Createtiff.TiffOut`, `Createtiff.THidePrintingThread.Execute` (THidePrintingThread.Execute), `Zanprinter.SetPrinterForTiffout`, `Iemio.TImageEnMIO.SaveToFileTIFF`, and `Graphicex.TTIFFGraphic.SaveToTifFile`. These names establish available native TIFF/printing components, not yet that every one is called by this exact `letterImages` path. The targeted ImageEnIO/IEMIO IAT and caller crosswalk is required before assigning the actual encoder/worker call chain.


At the `SeparteImages` callsite (`0x004A02B8`), `EAX` carries the input UnicodeString, `EDX` points to an output AnsiString local, and the caller tests `AL` as a success flag. This matches the decorated `TiffOut(const UnicodeString; var AnsiString): Boolean` signature. The output string's exact semantic (final TIFF path vs. printer/job result) remains unresolved until the `0x004A0E88` body is traced.

## Superseding signData source-load and Word picture consumer crosswalk

The exact dynamic-method trace in `WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md` closes the native signData image pipeline at the file/list level:

1. `GetCaptionItemFont` stages accepted signData segments to temp paths and adds those paths to its accepted-path `TStringList`.
2. `ProcessWords` constructs `TImageEnIO`, creates and attaches a VCL `TBitmap`, then calls dynamic method ID `-20` at `0x004C4EFE`. The RTL dispatcher is `@System@@CallDynaInst`; the exact method is `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean`.
3. The accepted source image is loaded into the attached bitmap, caption layout/text is rendered, DPI is set, and `TImageEnIO.SaveToFileJpeg` writes to the same accepted temp path.
4. The same accepted-path `TStringList` is passed to `GetXmlFieldInfo` at `0x004C2329`; the consumer enumerates it and calls the proven `Range.Get_InlineShapes → InlineShapes.AddPicture` sequence.

Thus `signData` is the native signature-image source path: original image pixels are loaded, captioned, and saved as JPEG before Word picture insertion. The earlier "caption-only/no source loader" conclusion is withdrawn.

### Linux implementation consequence

The Linux adapter currently stages raw signData bytes but has no producer for `rasterized_path`. The signature-specific missing step is a Linux-native equivalent of `LoadFromFileAuto → caption layout/render → DPI normalization → JPEG save`, while preserving the raw staged input separately. Existing caption metadata and image-mapping code can be reused only after their field/geometry contracts are validated. This can be developed independently of the still-unresolved Writer graphic anchor mapping; do not enable Writer mutation until the exact Word InlineShape/Range-to-Writer anchor association is proven.

The `letterImages` TIFF route remains a distinct non-signData image path. Its missing Linux parser/materializer is a separate parity gap and must not be used as a substitute for the signData signature-image pipeline.

### Caption direction argument provenance

The native call chain also narrows the source of the caption-direction argument:
- `GetDocFieldIndex` (`0x004C0550`) initializes local `[EBP-0x28]` to 1 at `0x004C0656` and increments it at `0x004C0E17` as it iterates fields.
- At `0x004C0A5D`, that loop value is passed in `EDX` to `AddImagesToDoc`.
- `AddImagesToDoc` stores it in `[EBP-4]`; at `0x004C0476` it passes that value in `ECX` to `GetCaptionItemFont`.
- The TD32 signature identifies the first explicit `GetCaptionItemFont` argument as `Wordviewer.TDirection`; the hidden result is `TCaptionItem`. Thus the native `TDirection` argument is sourced from the 1-based `GetDocFieldIndex` loop ordinal in this call path, not from the accepted-path index used later by `StrToAlign`.

This is direction-argument provenance, not signer identity or image-to-Writer mapping. The Linux helper `resolve_sign_text_font_settings` already accepts a direction value, but the adapter must not substitute accepted-path order or signer order for the native field-loop value unless the corresponding field iteration is explicitly matched. The direction enum/value interpretation remains constrained by the existing RTL/LTR branch trace (value 2 selects LTR; other values select RTL).
