# Native caption/image pipeline artifact review — 2026-12-19

## Source and scope

Reviewed the 62-file `emwat-caption-geometry-trace` artifact from workflow run
`48982356868` (artifact `16620605747`). This note records static control-flow
from the supplied native binary trace. It does not claim live runtime parity or
a completed Linux implementation.

## Confirmed call sequence

1. `AddImagesToDoc` compares the WordConfig field MIME against the exact
   `image/*` marker and calls `GetCaptionItemFont` for that route.
2. `GetCaptionItemFont` inspects the caption XML item and uses the exact
   `signText` key to select caption text. This is distinct from the outer
   request parameter `signData`, which supplies external image payload data.
3. The routine enumerates configured caption items/fields, validates the
   image-file path, and emits the native `Image file not found` diagnostic
   when a referenced file is absent.
4. Qualifying decoded `signData` segments are image payload bytes. The
   `GetCaptionItemFont` caller passes each accepted decoded buffer to
   `0x004C17CC`, which creates a temporary path with a `.jpg` suffix,
   opens it through `TFileStream.Create` in create mode, and writes the
   buffer. The generated path—not the decoded bytes—is appended to the
   image-path list and later passed to `IG_load_file(path)`.
5. `EmbedTextToImage` loads the source image, reads its resolution and applies
   the native resolution handling. It is not, by itself, the text rasterizer.
6. `ProcessWords` performs caption layout and wrapping, calculates font scale
   using image resolution and Word PPI, resizes the bitmap canvas, sets output
   DPI, and calls `TImageEnIO.SaveToFileJpeg` for the generated captioned
   image.
7. `ProcessWords` returns a status byte. It initializes to `0`; the trace
   assigns `6` in an exception/error handler and `0x0A` in a separate
   pre-processing size-guard/dialog path. At the call site in
   `GetCaptionItemFont`, any nonzero status takes the early cleanup/exit path.
   Only zero continues into `FillMSWFields` at `0x004C009C`. Thus
   `FillMSWFields` is reached after `ProcessWords` reports success, not as a
   fallback after a failed `ProcessWords` call. The `FillMSWFields` body writes
   Word field values into its internal field structures; it is not evidence of
   direct inline-picture insertion. The exact semantic meaning of the
   size-guard metric is not yet proven, so the `0x0A` branch must not be
   reimplemented as a guessed pixel-width rule.

## Additional helper/caller cross-check

The trace resolves a potentially misleading helper at VA `0x00455108`:
it is Delphi `StringToWideString` conversion, not the image-file writer.
The actual SignData materializer is the separately traced
`0x004C17CC` routine. The unrelated `CreateImageFile` symbol in the
`Createtiff` unit remains unconnected to this SignData path.

## Caption-item metadata recovered

The `GetCaptionItems` trace reads font/style properties including font name,
font size, bold, italic, underline and strikeout. It defaults the font family
to Tahoma and the size to 8 when those values are absent. The exact complete
`TCaptionItem` record layout and every geometry/unit selector are not yet
proven; do not encode a guessed record schema in production.

The artifact also confirms the inch conversion constants used in
`EmbedTextToImage` are 39.37 and 0.3937. These are unit-conversion constants,
not Writer anchor coordinates. The active unit branch still requires caller
context.

## What this resolves

- The captioned output format is JPEG, with DPI set before save.
- The output-save calls are `TImageEnIO.SaveToFileJpeg`; the nearby modal
  dialog helper is not the save operation.
- `signText` is caption text/style metadata; `signData` is the external
  image-path parameter.
- Source image loading, caption rasterization, and Word-field population are
  distinct stages.
- Missing source files are explicitly detected by the native path.

## ProcessWords JPEG destination — caller/argument trace completed

A fresh cross-check of artifact `16983008110` with the import-resolution
artifact `16983690212` resolves the JPEG save destination passed into
`ProcessWords`:

1. At the `GetCaptionItemFont` call site (`0x004C2244–0x004C2259`),
   the caller invokes a VMT method on the current caption/field item with
   index `ebx`; its output is written to local `[ebp-0x10C]`.
   The caller then passes that local in `EDX` to `ProcessWords` at
   `0x004C2259`.
2. `ProcessWords` saves its incoming `EDX` string into local
   `[ebp-0x1C]` near its prologue. At the end of the successful path,
   it copies that string to `[ebp-0xE4]` at
   `0x004C566D–0x004C5676`.
3. It passes the resulting WideString as `EDX` and its `TImageEnIO`
   instance as `EAX` to helper `0x004B030C` at
   `0x004C5684`. The helper is an import thunk for
   `PKIECtrl23.bpl!TImageEnIO.SaveToFileJpeg` (IAT
   `0x00630EC8`), as independently recorded in
   `EmwatMethods-imaging-import-callers.md` (artifact
   `16983690212`).
4. On return, `ProcessWords` completes cleanup and returns its status
   byte. The caller only continues to `FillMSWFields` when that status
   is zero.

This proves that the output filename is supplied to `ProcessWords` by
the caption/field item's indexed getter and is used as the JPEG destination.
It does **not** yet prove that the same filename is passed as a value to
`FillMSWFields`: the latter receives a separate set of field/array
arguments at `0x004C2271–0x004C2294`. The exact relation between the
saved JPEG destination, the Word field target, and the final Word graphic
object remains open. Do not equate the indexed getter's result with a
signer identity or a Writer graphic index.

## FillMSWFields internal map structure — second-pass trace

The full TD32 body for `FillMSWFields` at `0x004C009C–0x004C02EB`
was rechecked against the PE import table and its downstream reader:

- `+0xE8` is used as a dynamic array of 16-byte records. The routine
  increments its length, writes a UnicodeString pointer at record offset
  `+0`, a byte flag at `+4`, a second UnicodeString pointer at `+8`,
  and a byte/index at `+12`. The record stride is 16 bytes
  (`index * 2 * 8` in the generated code).
- `CollectFieldsSets` at `0x004CB5E4` iterates the `+0xE8` array and
  compares each record's first string against the supplied string through
  the string comparison helper at `0x00403248`. This confirms that at
  least the first string is a lookup key/name, not an image byte buffer.
- `+0xEC` is also extended as a dynamic array of 16-byte records. On the
  branch where the incoming flag is 1, the routine stores a string at
  record `+0`, a byte at `+4`, and an object pointer at `+8`.
  The object is constructed from the imported class reference at IAT
  `0x0062F810`, independently resolved as
  `System.Classes.TStringList`. It then invokes the incoming Word
  `Fields` interface at vtable slot `+0x1C` and invokes a method on
  the newly created list object at slot `+0x30`. A further string buffer
  is allocated at record `+0xC` and populated from the supplied string
  argument.
- The exact semantic names of the flags, second string and interface
  methods are not recovered by this trace alone. The safe conclusion is
  that `FillMSWFields` builds a keyed field map with per-entry string-list
  state and associated text values. It is not a direct picture insertion
  routine.
- The post-rasterization caller at `0x004C2294` passes the successful
  `ProcessWords` result context, caption/field strings and a Word
  `Fields` interface into `FillMSWFields`. The call is real; an earlier
  caller-index report incorrectly grouped the call under the neighboring
  `GetDocFieldIndex` symbol. The TD32-bounded procedure body and the
  caller body identify the call site as `GetCaptionItemFont`.

## Native twin-field lookup to image-processing handoff — 2026-12-20

The completed TD32 trace artifact `17364082578` (workflow run
`50621830251`) closes the native field-selection path more precisely:

1. `FillTwinFields` at `0x004C02EC` enumerates the Word `Fields`
   collection from the caller-supplied starting index. For each item it reads
   `Code.Text`, parses the `DOCPROPERTY` member through `0x004BC170`, and
   compares the parsed name against the requested twin member with
   `0x00403248`.
2. Its direct caller is `GetDocFieldIndex` at `0x004C0550`
   (`0x004C0A17`). The caller initializes the collection index to 1; a
   positive return is retained as the matching Word Fields index, while
   zero/non-positive means no match.
3. On a positive match, `GetDocFieldIndex` calls `AddImagesToDoc` at
   `0x004C0410` (`0x004C0A5D`) and passes that same index. The latter
   reads the XML field metadata, checks the image MIME route, and calls
   `GetCaptionItemFont` for the selected field.

This proves that the native pipeline can resolve a configured twin member to
a specific Word Fields collection index by the field's parsed
`DOCPROPERTY` name; it does not rely on signer order or the graphic
enumeration order. It also identifies the precise handoff from field lookup
to the image-processing routine. It still does **not** prove which final
Word graphic object receives the captioned JPEG or how that graphic maps to
the imported Writer shape.

A separate helper, `CollectFieldsSets` at `0x004CB5E4`, scans the
`TWordViwer+0xE8` keyed records and returns the matching record index. Its
call from `FillImgFldsForPrint` is at `0x004CCEB8`. This is a keyed
field-map lookup, not a picture-insertion call.

### InlineShapes and picture-insertion search status

The available artifacts contain the `TWordDocument.Get_InlineShapes`
COM wrapper at `0x0042CA99/0x0042CAB1`, but the wrapper only retrieves
the property through its interface dispatch. No caller that uses the
returned collection to call `AddPicture` or another insertion method is
present in the current artifact set. The string/import scans likewise
show no Word `InlineShapes.AddPicture` symbol. This is a bounded negative
result for these artifacts, not proof that the original application never
inserts a picture: another Word automation wrapper, a different binary
module, or a method resolved dynamically may be involved.

The native image-control imports include `TImageEnMView.InsertImage`,
but its presence alone does not connect it to the Word document or to the
caption JPEG output. Do not treat it as the missing Word insertion call
without a caller chain.

## Additional image-control import cross-check

The import-caller inventory resolves the native
`TImageEnMView.InsertImage` entry (IAT `0x00630DDC`) only to
`TfrmImageTools.FreeRotate` at `0x00508C2D` in the available trace.
It is therefore an image-editor operation, not evidence of insertion into
the Word document. The other nearby image-view methods are likewise called
from the image-tools form. This removes a tempting but incorrect candidate
for the missing Word picture insertion route.

## Still unresolved — implementation blockers

- The exact native temporary-directory selection and cleanup/lifetime of
  each staged SignData file.
- The exact relationship between each path/list item, caption item and native
  Word field pair.
- The exact relationship between the JPEG destination returned by the indexed
  caption/field-item getter and the keyed map / `TStringList` state built by
  `FillMSWFields`; the saved output path and field-map structure are proven,
  but their association with the final Word image/field target is not.
- The semantic unit and threshold meaning behind the `0x0A` size-guard branch.
- The exact native Word field to LibreOffice Writer graphic/anchor crosswalk
  for the same document, including the two-signer case.
- Full `TCaptionItem` layout and the selected unit mode for each template.

## Linux implementation gate

Do not write decoded `signData` bytes as image files. Do not assign segments
to signers by order, payload length, WordConfig index, or Writer graphic
enumeration. Do not create or replace a Writer graphic until the same-document
source-path, native-field and Writer-anchor relationship is established.

The Linux implementation must eventually stage the actual source image within
the private office-session directory, reproduce the caption rasterization and
DPI behavior, and apply the result only to an exact existing Writer target.


## Confirmed request-to-WordViewer signData handoff (additional artifact cross-check)

A second artifact set, `emwat-word-image-field-path` (artifact
`16983470455`), includes the complete TD32 procedure traces for
`TScanDocument.PerformMethod` at `0x005EE82C` and
`TWordViwer.LoadDocument` at `0x004B7724`. Together they close an important
part of the request-to-consumer chain:

1. `PerformMethod` looks up the exact request key `signData` at
   `0x005EE917–0x005EE91E` and stores the resulting string in its local
   `[ebp-0x10]`.
2. Immediately before calling `LoadDocument`, it pushes that local at
   `0x005EE949–0x005EE961` as a stack argument.
3. In `LoadDocument`, `[ebp+0x10]` is copied into the object field at
   offset `+0xF4`: `mov eax,[ebp-0x24]`; `add eax,0xF4`;
   `mov edx,[ebp+0x10]`; `call 0x401250` (`0x004B78FF–0x004B790A`).
4. `GetCaptionItemFont` later checks `[esi+0xF4]` and, on the
   `signData`-specific branch, copies that field into its local working
   string at `0x004C1A18` and `0x004C1B0B–0x004C1B16`.
5. The same branch obtains a caption-item string, calls the RTL
   `Pos` helper (`0x00401398`, resolved to
   `rtl230.bpl!@System@Pos$qqrx20System@UnicodeStringt1i`) against the
   `signData` working string, and uses `UStrCopy` / `UStrDelete`
   (`0x00401388` / `0x00401390`) while iterating. This proves that the
   native consumer parses the `signData` string in relation to caption-item
   data. The caption-item VMT getters have now been identified as the
   `encryption` (`+0xB4`) and `separator` (`+0xB8`) attributes. The
   extracted value is decoded by `SetFieldValue`, then materialized by
   `0x004C17CC` as a temporary image file. The exact segment-to-signer and
   final Word graphic associations remain open.

### Reclassification of CreateImageFile lead

The separate `EmwatMethods` static-analysis artifact lists a global
`CreateImageFile` procedure under the `Createtiff` unit (TD32 segment 1,
offset `0x0009FBA8`, size `0x2E0`). The image-field artifact's RTL caller
inventory labels helper calls around `0x004A0BF8–0x004A0C7E` as belonging
to `CreateImageFile`, but does not include that procedure's full body.
The same `Createtiff` symbol neighborhood contains `SeparteImages`,
`TiffOut`, `PrintWordDoc`, and `THidePrintingThread.Execute`. These
artifacts do not establish that this TIFF/print helper creates any of the
paths supplied through `signData`; it is therefore not an implementation
basis and must not be treated as the confirmed signData producer.

## Next native trace target

The caption-item attribute names and the payload-to-temp-file
materializer are now resolved. Continue from the generated path and caption
item through the successful JPEG rewrite and native Word document save/
automation boundary. The final Word graphic and Writer anchor association
remains unproven. Do not infer signer order from string order.


## Caption-item token parsing and SetFieldValue handoff

The same `GetCaptionItemFont` branch can be followed one step further:

- It compares the caption item's property at `0x004C1AEB–0x004C1B01` with
  the literal `signData`. On this branch, it copies the WordViewer field
  `+0xF4` into a working string.
- It obtains another caption-item string through the item's VMT slot
  `+0xB8`, then calls `Pos` at `0x004C1B3F–0x004C1B4C` to search for that
  string in the working `signData` string.
- When found, the prefix before the match is copied with `UStrCopy`
  (`0x00401388`). The routine obtains a second caption-item value through
  VMT slot `+0xB4` and calls `TWordViwer.SetFieldValue` at
  `0x004C1B87–0x004C1B8F` with the extracted prefix and caption-item data.
  It then removes a prefix from the working string with `UStrDelete`
  (`0x00401390`) and repeats the search loop.
- `SetFieldValue` at `0x004BFDB0` is a distinct field-value routine. Its
  body explicitly recognizes the encoding labels `urlencoded` and
  `base64` (`0x004BFDE0` and `0x004BFE49`) and follows different conversion
  paths before writing the resulting value to its target. This confirms
  that the extracted `signData` substring is routed as a field value, not
  passed as raw image bytes to a Writer graphic.

This is stronger than merely knowing that `signData` is stored in
`TWordViwer +0xF4`: the consumer matches caption-item metadata against the
string, extracts a value, and sends that value through the native field
setter. The `+0xB8` and `+0xB4` properties resolve to `separator` and
`encryption` respectively. The exact token-to-caption/field association and
the mapping to the final Word/Writer graphic are still not established. The subsequent path from the
field value to the final image target still needs to be tied to the
`AddImagesToDoc` / `FillImageField` / Word field call chain.



## Separate Word field-writing routine: FillImageField is not image insertion

The complete TD32 trace for `TWordViwer.FillImageField` at
`0x004BC30C–0x004BC97F` is available in artifact
`16983470455`. Its body does not call `IG_load_file`, Word
`InlineShapes.AddPicture`, or an equivalent graphic insertion API. Instead,
it branches between two Word field-value destinations:

- At `0x004BC3A2–0x004BC4CA`, it reads the supplied string and writes it
  through the custom-document-property collection. The associated native
  diagnostic literal at `0x004BC82C` is
  `"%s" field value stored in CustomDocumentProperties[%d]`.
- At `0x004BC4CF–0x004BC5DB`, it accesses the supplied Word Field's
  `Result` object and writes text there. The exact diagnostic literal at
  `0x004BC8A8` is `field value stored on Field.Result.Text area.` The
  routine then checks/sets the field lock state (literal at `0x004BC910`).

The method name `FillImageField` is therefore not evidence that it inserts
an image. It fills a Word field's textual result or a custom document
property with a value. Mapping this routine directly to Writer graphic
replacement would be incorrect.

### Its caller is a distinct print-time field workflow

`FillImgFldsForPrint` at `0x004CCDC8–0x004CD153` enumerates the native
Word field collection and selects field identifiers matching the native
sign-end pattern. It then uses the Word field index / per-field arrays and
calls `FillImageField` (e.g. at `0x004CCF04`, `0x004CCF5B`, and the
other call sites listed in artifact `16981748929`). The field arrays at
object offsets `+0xE8` and `+0xEC` hold per-field metadata and values used
by this print path. This print-time operation is separate from the
`AddImagesToDoc → GetCaptionItemFont → ProcessWords → FillMSWFields`
caption/image-processing path.

### Consequence for the Linux port

There are now two proven native paths, but neither proves the missing
same-document Writer graphic crosswalk:

1. `signData → GetCaptionItemFont` parses the external string against
   caption-item metadata, extracts values, and calls `SetFieldValue`.
2. `FillImgFldsForPrint → FillImageField` writes values to Word field
   result text or custom document properties; it does not insert pictures.

The native caption path loads image files and rasterizes/embeds caption text
through ImageGear, but the available call traces still do not identify a
Word inline-shape insertion operation or a stable relationship between its
output and a particular Writer graphic/anchor. Do not route the print-time
field text into Writer GraphicURL. Next trace the Word document's inline
shape collection access at `0x0042CA99/0x0042CAB1` and its surrounding
caller to establish whether that path performs image enumeration or
insertion, and separately continue the `ProcessWords` output handoff.


## Source-image load path — EmbedTextToImage caller and ImageGear cross-check

A fresh caller-chain review of artifact `16983470455` and the bounded
procedure inventory in artifact `16983690212` resolves the actual caller of
the ImageGear file-load import:

1. Inside `GetCaptionItemFont`, the current indexed item is queried through
   the object at `[ebp-0x24]`. At `0x004C2171–0x004C2178`, the caller passes
   index `ebx` to that object's VMT slot `+0x0C`, receiving a string in
   `[ebp-0xFC]`.
2. That returned string is passed as `EDX` to
   `TWordViwer.EmbedTextToImage` at `0x004C2186`. The caller also passes
   `[ebp-0x28]` as an output parameter through `ECX`.
3. In `EmbedTextToImage` (`0x004C436C–0x004C4653`), the incoming string is
   retained, converted from Unicode to the ANSI path form used by the
   ImageGear call, and passed to `IG_load_file` through thunk
   `0x004AFE88` at `0x004C43C7`. The method then reads image resolution
   through `IG_image_resolution_get` at `0x004C43EE`; depending on the
   returned unit selector, it converts the four resolution/dimension values
   using the constants at `0x004C4590` and `0x004C459C`. It sets the
   adjusted resolution through `IG_image_resolution_set` at
   `0x004C44D7`, then deletes the temporary ImageGear image handle through
   `IG_image_delete` at `0x004C44E0`.
4. The method reports its result through the caller-provided output slot.
   This is a source-image load/metadata-normalization operation. It does not
   call a Word document collection, `InlineShapes.AddPicture`, or a Writer
   graphic API; it must not be mistaken for the missing insertion operation.

### Paired indexed getter remains unresolved

The same `GetCaptionItemFont` loop invokes VMT slot `+0x0C` on the same
object and with the same index `ebx` again at `0x004C2244–0x004C224B`.
That second returned string is placed in `[ebp-0x10C]` and passed to
`ProcessWords` at `0x004C2259`, where the previously traced call chain uses
it as the JPEG output destination for `SaveToFileJpeg`.

The two call sites therefore establish two distinct uses of the indexed
getter result in the surrounding pipeline: one is supplied to
`EmbedTextToImage` as an input image path, and the later one is supplied to
`ProcessWords` as its output JPEG path. The static artifacts do not capture
the runtime string values or explain why repeated calls to the same VMT slot
and index yield the respective values. Do not assign semantic names to the
getter, infer signer identity from `ebx`, or assume that either path is the
final Word graphic target until the getter implementation and its backing
object state are traced.

### ImageGear import attribution correction

The resolved import/caller table in artifact `16983690212` attributes
`IG_load_file` (IAT `0x00630D34`) only to
`TWordViwer.EmbedTextToImage` at `0x004C43C7` within the bounded procedure
set. This is distinct from `IG_load_FD` (IAT `0x00630D2C`), whose callers
belong to scanner and image-processing workflows. The helper thunk at
`0x004AFE88` is the `IG_load_file` thunk; `0x004AFE90` is not that API.


## Same indexed signData path is reused as source and JPEG destination

A further cross-check of the complete `GetCaptionItemFont` body resolves the
previously open question about the two indexed getter calls:

- The object stored in local `[ebp-0x24]` is constructed at
  `0x004C1AC2` from the class reference at IAT `0x0062F810`, which the
  import/type trace resolves as `System.Classes.TStringList`.
- The loop obtains its count from that object at `0x004C207B–0x004C208D`.
  It retrieves item `ebx` through VMT slot `+0x0C` at
  `0x004C2171–0x004C2178`; the returned string is passed to
  `EmbedTextToImage` as the source-image path.
- Later in the same loop, the same object, same VMT slot and same index
  `ebx` are used again at `0x004C2244–0x004C224B`. That returned
  `TStringList[ebx]` value is passed to `ProcessWords`, and the separately
  traced successful save path passes it to `SaveToFileJpeg` as the JPEG
  destination.
- No write to this `TStringList` entry appears between those two reads in
  the bounded caller trace. The evidence therefore supports that the native
  caption path uses the same indexed path value first as the ImageGear source
  image and then as the captioned JPEG output destination. This is consistent
  with an in-place update of the staged image file; the artifacts do not show
  the runtime filesystem operation or prove whether the ImageEn library uses
  a temporary/atomic replacement internally.

This narrows the source/output handoff substantially: the unresolved problem
is no longer whether the two getter results are intended to identify the same
indexed item. They are the same `TStringList` object, same index and same
getter, with no intervening list mutation in the traced loop. What remains
unproven is how that resulting staged JPEG is subsequently bound to a native
Word graphic/field and, in Linux, to the exact Writer graphic object/anchor.
This finding still does not authorize automatic Writer graphic replacement.


## Indexed path-list lifecycle — list creation, append, source load and JPEG rewrite

The surrounding control flow in the full `GetCaptionItemFont` procedure
(`0x004C19C0–0x004C2B1F`) gives a stronger identity proof for the staged
image path:

1. The routine constructs the local list object at `0x004C1AC2` from the
   class reference at IAT `0x0062F810`. The PE import/type inventory resolves
   this class reference as `System.Classes.TStringList`.
2. In the `signData` parsing loop, after extracting a segment and passing it
   through `SetFieldValue`, the code calls the list's virtual method at
   `0x004C1BFF–0x004C1C01` with the parsed path string. This is the append
   point for the per-item path list. The code then removes the consumed token
   from the working `signData` string and repeats.
3. The later processing loop uses the same list object and loop index
   `ebx`. At `0x004C2171–0x004C2178`, it reads that indexed string and
   passes it to `EmbedTextToImage` as the ImageGear source path.
4. At `0x004C2244–0x004C224B`, before leaving the same loop iteration, it
   reads the same indexed string again from the same object and passes it as
   the `ProcessWords` output-path argument. The successful path then calls
   `TImageEnIO.SaveToFileJpeg` with that path at `0x004C5684`.
5. There is no append, delete, replace or index change to this list entry
   between the two reads in the bounded procedure body. The source path and
   JPEG destination are therefore the same stored list value for that
   iteration, not two independent getter results.

This proves an in-place-path rewrite at the application data-flow level:
the staged source image path is reused as the destination name for the
captioned JPEG. It does not prove the lower-level file replacement strategy
inside ImageEn (direct overwrite versus internal temporary file/rename), nor
does it prove how the resulting file is represented in the Word document.

## Word picture-insertion search — stronger bounded negative result

The Word wrapper scan was rechecked across all currently supplied artifacts:

- `TWordDocument.Get_InlineShapes` at `0x0042CA99` is a generated
  COM-property getter wrapper. Its body dispatches the property retrieval
  through the generic automation helper and returns the resulting interface.
  The only references in the supplied call-site inventories are the wrapper
  implementation's own property-result cleanup calls; no caller in the
  available TD32 procedure set consumes the returned collection.
- `TWordDocument.Get_Shapes` has the same getter-wrapper pattern. Its
  observed references are likewise confined to the wrapper implementation;
  no subsequent `AddPicture`, `AddShape`, `Add`, or equivalent image
  creation call is present in the available bounded call graph.
- A whole-artifact text/symbol scan finds no `AddPicture`,
  `InlineShape`, or `InlineShapes` insertion method symbol. The scan is
  not proof against late-bound COM dispatch or code in an unprovided module,
  but it rules out claiming that the current trace has found a native
  `InlineShapes.AddPicture` call.

The present evidence now supports this exact boundary: the native caption
routine stages/re-writes image files and updates Word field/value structures;
the current artifacts do not expose the subsequent Word graphic insertion
or attachment mechanism. Linux must not emulate an imagined
`InlineShapes.AddPicture` step or treat a Writer text-field/custom-property
value as a graphic. The next evidence target is the Word automation boundary
outside this bounded module set (including any dynamically dispatched
method or document-save/import side effect), followed by same-document
Writer graphic/anchor identification.


## Linux adapter audit — current open path deliberately does not apply image fields

The current PR branch source was re-read after the native trace update:

- `LibreOfficeAdapter.open_document` applies only exact, unique text fields
  through `apply_exact_word_config_fields`. Its own contract explicitly
  leaves ambiguous/unmapped fields and all image/`signData` fields untouched.
- The open path subsequently builds `inspect_word_image_mapping` as a
  read-only inventory and writes it into local diagnostics. It does not call
  `apply_word_image_fields` or `apply_writer_graphic_updates`.
- `apply_word_image_fields` is a separate explicit operation requiring a
  caller-supplied field-index-to-existing-graphic-name mapping. The adapter
  does not infer a target from field names, signer slots or image position.
- `word_assets.inspect_word_assets` distinguishes inline Base64 image bytes
  from image fields that refer to an outer parameter such as `signData`.
  External references are preserved as unresolved references in the asset
  inventory. The separate `word_external_parameters` decoder now correctly
  returns image-payload bytes, and `stage_external_parameter_segments`
  writes native-qualified payloads to private session-owned `.jpg`-suffixed
  files.
- `LibreOfficeAdapter.open_document` now decodes and stages exact
  `signData` bindings in the office session work directory. It does not yet
  bind those staged files to Writer graphics or mutate any graphic object.

### Implementation consequence

The Linux open path now has the first executable native-equivalent payload
materialization step: qualifying decoded `signData` bytes are written to
private, request-scoped temporary image files. This is not yet a completed
signature-image fix. The remaining gates are (a) the exact caption-item and
native Word field association for each staged file, (b) the generated JPEG
output/Word graphic handoff, and (c) the same-document Writer graphic/anchor
crosswalk. No automatic Writer graphic replacement is enabled.

### Verification status

This pass is a source and static-artifact audit only. The repository branch
is available through GitHub source inspection, but no local checkout/Ubuntu
LibreOffice test environment was used in this pass. No runtime test, CI
success, or fixed-signature claim is made.


## Native signData payload materialization — corrected trace (2026-12-19)

A focused caller and helper trace supersedes the earlier path-string
interpretation:

- WordConfig XML getter slot `+0xB4` resolves to the attribute name
  `encryption`; slot `+0xB8` resolves to `separator`. The corresponding
  request-XML getters use the same attribute names. The native
  `GetCaptionItemFont` routine therefore obtains the exact segment delimiter
  and decoder label from the caption item, then calls `SetFieldValue`.
- After `SetFieldValue` returns and the decoded value reaches the native
  `0x400` length gate, `GetCaptionItemFont` calls `0x004C17CC` at
  `0x004C1BD9` / `0x004C1CAA`, passing the decoded buffer and an output
  path pointer.
- `0x004C17CC` obtains a generated path using the `.jpg` extension constant
  at `0x004C1924` and helper `0x00454B9C`. It constructs
  `TFileStream` through the resolved `0x004041BC` thunk with mode
  `0xFF00` (`fmCreate`), then invokes the stream write method with the
  decoded buffer and its length. It returns the generated path to the caller.
- The caller appends that path to its `TStringList`; the same indexed path is
  later used as the ImageGear source and as the destination passed to
  `TImageEnIO.SaveToFileJpeg` after caption rasterization.

The temporary filename suffix is `.jpg`; this does not prove that the
original payload's encoded format is JPEG. WordConfig MIME metadata and the
ImageGear loader remain relevant. The exact native temp-directory selection
and cleanup lifetime are still under investigation.

The Linux implementation now mirrors the bounded materialization boundary:
`decode_external_parameter_segments` decodes the configured segment and
`stage_external_parameter_segments` writes accepted payloads to unique
0600 files under a 0700 office-session subdirectory. Files are removed with
the office session. This staging does not select or modify a Writer graphic.

### Current implementation boundary

- **Implemented:** Exact `signData` binding, configured separator/encryption
decoding, native 1024-byte gate, and private temporary-file staging.

**Not implemented:** Native caption rasterization parity, Word field/graphic
association, and Writer anchor replacement.

The Python bridge CI result and the remaining integration checks are recorded
separately; this section is not a claim that the signature is visible in Writer.


## Native Word field refresh boundary (2026-12-19)

A second trace pass identifies a field-driven Word handoff after image-file
materialization:

- `TWordViwer.FillImageField` (`0x004BC30C`) does not create an inline
  picture. It writes the image field's value either to
  `CustomDocumentProperties[index]` or to the supplied Word
  `Field.Result.Text` area. The native diagnostic strings distinguish those
  two branches.
- `TEmwatDocPrintHandler.GetDocFieldName` (`0x004A8F78`) searches Word
  field code text for the literal `DOCPROPERTY` and extracts its property
  name. This is consistent with custom document properties being the key
  store for pre-existing document fields.
- `TWordViwer.WordAppDocumentBeforePrintBGPrint` (procedure
  `0x004CE030–0x004CF157`) obtains the document's Fields collection, invokes
  its update operation, then emits the `Doc.Field.Update` log entry. The
  log is after the call; it is not itself the update operation.
- The corresponding BeforeSave handler at `0x004CD154` does not show the
  same Fields.Update call in its bounded trace. The positively identified
  update is on the before-print path.

This establishes a native field-refresh boundary, not a direct
`InlineShapes.AddPicture` call. A pre-existing Word field could reference a
custom document property (including a nested image field), but the actual
DOCX field code is not present in the supplied report, and the binary string
inventory contains no literal `INCLUDEPICTURE` token. Therefore the exact
Word field-code/image rendering mechanism remains a hypothesis, not a proven
fact.

The 2026-12-10 report contains custom property names
`SignOfSenderStart/End` and `SignOfSignerStart0/End0`, while the Writer
inventory reports a generic graphic object named `Image1`. That report does
not include the graphic's anchor text/marker, so it cannot establish that
`Image1` belongs to signer 0. Current Linux diagnostics can recognize exact
indexed signer anchor markers and return a candidate mapping, but those
candidates remain read-only and are never applied automatically.

### Implication for the remaining implementation

The next step is to prove the chain:

`caption item / WordConfig field ID → CustomDocumentProperties or Field.Result
→ Word Fields.Update → same-document Writer anchor/graphic`.

Do not replace this with a guessed AddPicture call, positional signer mapping,
or an unconditional insertion at the end of the document.


## Native twin-field resolver and image coordinator (2026-12-19)

The dedicated trace of `TWordViwer.FillTwinFields` and
`TWordViwer.AddImagesToDoc` resolves the native field-selection contract:

- `FillTwinFields` (`0x004C02EC`) iterates the Word document's Fields
  collection, reads each field's Code.Text, calls the native
  `GetDocFieldName` parser, and compares the extracted DOCPROPERTY name with
  the requested twin-field member. It returns the actual matching Word field
  index; this is name-based resolution, not field-order or signer-order
  inference.
- `GetDocFieldIndex` (`0x004C0550`) resolves the twin-field members through
  that helper. If a required member is missing, it takes the native
  `Err_20006` error path: `Field "%s" of Twin fields not found in Doc.`
- `AddImagesToDoc` (`0x004C0410`) checks the XML field MIME type. For
  image fields it calls `GetCaptionItemFont` with the resolved Word field
  object and the associated XML field/configuration. It does not call a
  named `InlineShapes.AddPicture` API.
- The image path then flows through the previously traced payload materializer,
  caption/JPEG processing, and `FillImageField`'s CustomDocumentProperties
  or Field.Result.Text branch. The before-print Fields.Update refresh follows.

This proves that native target selection is based on exact twin-member field
names extracted from Word field codes. It does not prove which imported Writer
graphic object corresponds to a given twin pair. The existing Linux
`image_mapping` inventory already uses the exact twin member names and
anchor markers; it remains diagnostic-only until the actual same-document
graphic anchor is uniquely established.

The older Windows diagnostic report lists custom properties for both
`SignOfSenderStart/End` and `SignOfSignerStart0/End0`, but only a generic
graphic name `Image1` and no anchor-text details. It cannot safely decide
which pair owns that graphic. Do not bind `Image1` to signer 0 by elimination.


## Linux twin-field diagnostics tightened (2026-12-19)

The read-only Writer image inventory now mirrors the native twin lookup more
closely: it records the exact Writer text-field enumeration indices for each
configured twin start/end member and reports ordered, reversed, missing, or
ambiguous pairs. This is diagnostic evidence only; enumeration order is not
treated as a graphic insertion instruction.

For native signature fields selected by the sign-end rule, graphic candidates
are now restricted to the configured end member. A graphic anchored only to
the start marker is explicitly rejected as a signature target. Exact end
anchor matches remain review candidates and are not applied automatically.


The native FillTwinFields helper accepts a starting field index and searches
forward for the next exact DOCPROPERTY member. Writer diagnostics therefore
now retain repeated twin-field occurrences as ordered candidate pairs rather
than treating every duplicate name as ambiguous. Unmatched starts/ends and
reversed sequences are reported explicitly. This mirrors native sequential
name resolution but does not infer a signer identity or apply a graphic.


## Same-document Writer anchor-position mapping (2026-12-19)

Writer inspection now records only the character offset of each text-field,
graphic, and text-frame anchor from the beginning of the document. The
selected text is discarded; only its length is retained. The image mapper
uses the exact ordered twin-field pair to locate a unique graphic whose
anchor falls between the start and end field offsets. An anchor exactly at
the end field is classified separately from a graphic merely inside the
range. Multiple graphics in the same range remain ambiguous.

This supplies the missing structural evidence without exposing document text
or modifying the document. The resulting candidates are still read-only;
automatic GraphicURL replacement remains disabled until a real fixture
confirms the field-to-graphic association and segment cardinality.


## XML field getter/literal mismatch found in the response-XML class (2026-12-20)

The focused XML trace artifact from workflow run `50608470692`
(artifact `17358602623`) exposed a mismatch between several TD32 getter
symbols and the UTF-16 attribute-name literals passed by their bodies to
the XML attribute reader:

| TD32 getter symbol | Literal passed by its body |
|---|---|
| `TXMLFieldType.Get_Mimetype` at `0x00478568` | `id` |
| `TXMLFieldType.Get_Encryption` at `0x004786A4` | `mimetype` |
| `TXMLFieldType.Get_Separator` at `0x004787F0` | `encryption` |
| `TXMLFieldType.Get_Concator` at `0x0047893C` | `separator` |
| `TXMLFieldType.Get_ParamId` at `0x00478A84` | `concator` |
| `TXMLFieldType.Get_IsNew` at `0x00478BC8` | `paramId` |

The corresponding setters use their own named literals (for example,
`Set_ParamId` at `0x00478B10` passes `paramId`, and `Set_IsNew`
passes `IsNew`). This is a static disassembly finding; it is not yet
evidence that the runtime dispatch used by `GetXmlFieldInfo` reaches these
concrete getter bodies. The interface vtable-to-implementation map must be
resolved before assigning a property name to an indirect slot.

In the reverse collection loop, `GetXmlFieldInfo` obtains Count through
slot `+0x14`, retrieves each `IXMLFieldType` item through slot `+0x0C`,
and calls slot `+0x34` on a separately obtained interface reference at
`0x004BE6DB`. The current trace does **not** prove that this slot is
`Get_ParamId`; the getter/literal mismatch makes that assumption unsafe.
The separate staged `TStringList` argument remains distinct from this
XML-field collection.

### Consequence

Do not use the `+0x34` return value as a `paramId` join key, nor assume
that the native mapping is based on `ParamId`, until the interface
implementation table and the actual WordConfig XML property values are
cross-checked. The next trace task is to resolve the exact interface
implementation for the `+0x164`/ `+0x34` calls and compare the
response-XML and request-XML class mappings. No production code change or
Writer graphic mutation is justified by this finding.


## IXMLFieldType vtable crosswalk — correction to the +0x34 hypothesis (2026-12-20)

The WordConfigRequestXML `IXMLFieldType` implementation is class
`TXMLFieldType` (VMT `0x004751E4`, interface VTable `0x00475084`,
interface offset `0x50`). The concrete slot targets and observed body
shapes are:

| VTable offset | Concrete TD32 target | Observed body shape |
| --- | --- | --- |
| `+0xAC` | `Set_Id` (`0x004784B8`) | attribute-node/value extraction for `id` |
| `+0xB0` | `Set_Mimetype` (`0x004785E8`) | attribute-node/value extraction for `mimetype` |
| `+0xB4` | `Set_Encryption` (`0x00478730`) | attribute-node/value extraction for `encryption` |
| `+0xB8` | `Set_Separator` (`0x00478880`) | attribute-node/value extraction for `separator` |
| `+0xBC` | `Set_Concator` (`0x004789C8`) | attribute-node/value extraction for `concator` |
| `+0xC0` | `Set_ParamId` (`0x00478B10`) | attribute-node/value extraction for `paramId` |
| `+0xC4` | `Set_IsNew` (`0x00478C50`) | attribute-node/value extraction for `IsNew` |
| `+0xC8` | `Get_Mimetype` (`0x00478568`) | calls `TXMLNode.SetAttribute` with literal `id` |
| `+0xCC` | `Get_Encryption` (`0x004786A4`) | calls `TXMLNode.SetAttribute` with literal `mimetype` |
| `+0xD0` | `Get_Separator` (`0x004787F0`) | calls `TXMLNode.SetAttribute` with literal `encryption` |
| `+0xD4` | `Get_Concator` (`0x0047893C`) | calls `TXMLNode.SetAttribute` with literal `separator` |
| `+0xD8` | `Get_ParamId` (`0x00478A84`) | calls `TXMLNode.SetAttribute` with literal `concator` |
| `+0xDC` | `Get_IsNew` (`0x00478BC8`) | calls `TXMLNode.SetAttribute` with literal `paramId` |
| `+0xE0` | `0x00478D04` | target not yet body-traced |

The first seven entries are the observed read-like attribute-node/value
extraction group despite their TD32 `Set_*` names. The next six entries
are setter-shaped at the observed callsite despite their TD32 `Get_*`
names. Do not infer the property contract from the TD32 symbol names.

The separate TD32 procedure `Get_Id` at `0x00478444` is not a direct
target in this interface VTable. Its body uses a different VMT-dispatched
helper path and must not be inserted into the slot sequence by assumption.

Slot `+0x34` remains an inherited XML-node operation, not ParamId. In
`GetCaptionItemFont`, the call at `0x004C1AF3` through slot `+0xC0`
reaches the read-like `Set_ParamId` body; the returned parameter is
compared with literal `signData`. The same interface's `+0xB8` and
`+0xB4` calls reach the read-like `Set_Separator` and
`Set_Encryption` bodies. This supports the signData parameter selection
path, but not the segment-to-signer or Writer-graphic association.

The import table independently resolves thunk `0x0044B4C0` through IAT
`0x006302D0` to `TXMLNode.SetAttribute(UnicodeString, OleVariant)`;
adjacent thunk `0x0044B4B0` resolves through IAT `0x006302D8` to
`TXMLNode.GetAttribute(UnicodeString)`. The higher-level property
contract and return-value flow remain unresolved. The Python parser stays
unchanged, and Writer graphic mutation remains disabled.

## Resolved the indirect XML interface slot used by GetXmlFieldInfo (2026-12-20)

Evidence: parallel trace workflow run
[50611103279](https://github.com/meicamghe/EMWAT-Linux/actions/runs/50611103279),
artifact `emwat-signature-xml-trace` (artifact ID `17360355730`),
file `delphi-vmt-interface-map.md`.

The previous unresolved `GetXmlFieldInfo` call at
`0x004BE6DB` is now resolved at the thunk/import level:

- The `TXMLFieldType` Delphi VMT candidate is `0x004751E4`, with a
  self-pointer match, instance size `0x5C`, parent class metadata for
  `TXMLNode`, and one interface-table entry.
- That interface entry has vtable `0x00475084`. Its slot 13 (byte offset
  `+0x34`) points to thunk `0x00474F75`.
- The thunk adjusts the interface pointer by `-0x50` and jumps to
  `0x0044B5B8`, which is an import thunk through IAT `0x00630254`.
  The import table resolves that IAT slot to
  `rtl230.bpl!TXMLNode.GetNodeName()`.
- The same VMT's slot 89 (byte offset `+0x164`) points to
  `0x0044B500`, an import thunk through IAT `0x006302B0`, resolved to
  `rtl230.bpl!TXMLNode.CreateChildNode(IDOMNode)`.

Therefore the `+0x34` call in the `GetXmlFieldInfo` item loop is **not**
`Get_ParamId` and is not a generated field-property getter. It is the
inherited XML-node `GetNodeName()` operation. The preceding `+0x164`
dispatch resolves to the XML-node child-creation operation. This removes
the supposed `+0x34 = ParamId` join path from the mapping model.

The interface vtable slots 43–55 map to the listed TD32 procedures, but
those procedure labels do not establish the semantic direction of each
method. In particular, the six TD32-labelled `Get_*` bodies call
`TXMLNode.SetAttribute(UnicodeString, OleVariant)` through import thunk
`0x0044B4C0` / IAT `0x006302D0`, using the shifted literals documented
below. They are setter-shaped at that callsite. Do not treat slots 50–55
as proven property getters until the full method return/value flow and
interface RTTI are reconciled.

### Impact on signature-image mapping

This closes one false lead but does not yet establish how an XML field item
is joined to the staged SignData image paths or to a Word Field result.
The separate staged `TStringList` remains distinct; the native Word field
selection and the exact Writer graphic ownership mapping are still open.
No production image mutation is enabled by this trace.


### TD32-labelled getter-slot boundary

The six interface-vtable entries at slots 50–55 target procedures whose
TD32 symbols are labelled `Get_Mimetype`, `Get_Encryption`,
`Get_Separator`, `Get_Concator`, `Get_ParamId`, and `Get_IsNew`. They are
not yet proven semantic getters: the bodies call `TXMLNode.SetAttribute`
at the callsite described above. A full scan of all 128 entries in the
`TXMLFieldType` interface vtable found no direct entry or adjustment thunk
to the TD32 procedure `Get_Id` at `0x00478444`. That procedure uses a
different XML-node/helper path and must not be added to the six-slot
sequence by assumption. The `Set_Id`-labelled procedure is present at slot
43. This asymmetry is unresolved interface metadata, not proof that the
XML `id` attribute is absent or write-only.


## Separate XML-tree walk for signText (2026-12-20)

Do not interpret every `+0xC0` call in `GetCaptionItemFont` as the
`IXMLFieldType.ParamId` getter. The first call at `0x004C1AF3` is made
through the interface pointer stored in the first field of the
`TCaptionItem` record and reads `paramId`; it compares that value with
`signData`.

A later sequence beginning at `0x004C1D6F` is different: it starts from
`TWordViwer+0x40`; the call chain resolves to XMLRTL
`TXMLNode.GetChildNodes`, `TXMLNodeCollection.GetCount`,
`TXMLNodeCollection.GetNode`, and `TXMLNode.GetNodeName`. It enumerates
the child nodes and compares each node name with the UTF-16 literal
`signText` at `0x004C287C` (comparison at `0x004C1DD4`). This is an
XML-tree child enumeration for optional `signText` metadata, not the
`paramId="signData"` selection and not the image-to-Word-field join.

The expanded interface trace now includes `IXMLNode`, `IXMLNodeList`
and `IXMLNamedNodeMap` RTTI so the `TWordViwer+0x40` and child-list
interface slots can be named from their concrete vtables. This distinction
is required before reproducing optional text embedding in the Linux path.


### Import-thunk correction: XML node-name lookup and setter-shaped bodies

A second pass decoded the exact import table entries for the interface
thunks. The `+0x34` thunk target `0x0044B5B8` jumps through IAT
`0x00630254`, which resolves to
`rtl230.bpl!TXMLNode.GetNodeName()` (not FindNamespaceDecl).
The `+0x164` thunk target `0x0044B500` jumps through IAT
`0x006302B0`, resolving to
`rtl230.bpl!TXMLNode.CreateChildNode(IDOMNode)`.

The same import crosswalk also changes how the shifted getter-literal
finding must be described. The TD32-labelled bodies
`Get_Mimetype`, `Get_Encryption`, `Get_Separator`,
`Get_Concator`, `Get_ParamId`, and `Get_IsNew` call the import thunk
`0x0044B4C0`, whose IAT `0x006302D0` is
`TXMLNode.SetAttribute(UnicodeString, OleVariant)`. Their respective
UTF-16 name literals are `id`, `mimetype`, `encryption`,
`separator`, `concator`, and `paramId`. Thus the bodies are
setter-shaped at this callsite; do not describe them as proven attribute
reads. The TD32 symbols and the interface-vtable targets are established,
but the generated accessor semantics/return-value path still need
reconciliation before changing the Linux XML parser.


## GetXmlFieldInfo is traversing IXMLNode, not invoking the field-property getters (2026-12-20)

The `TXMLFieldType` interface vtable also exposes the inherited
`IXMLNode` method slots. Decoding the complete slot table maps the
repeated calls in `GetXmlFieldInfo` to XML-node operations:

| Interface offset | Resolved method |
|---|---|
| `+0x1C` | `TXMLNode.GetCollection()` |
| `+0x20` | `TXMLNode.GetDOMNode()` |
| `+0x28` | `TXMLNode.GetIsTextElement()` |
| `+0x30` | `TXMLNode.GetNamespaceURI()` |
| `+0x34` | `TXMLNode.GetNodeName()` |
| `+0x38` | `TXMLNode.GetNodeType()` |
| `+0x3C` | `TXMLNode.GetNodeValue()` |
| `+0x40` | `TXMLNode.GetOwnerDocument()` |
| `+0x48` | `TXMLNode.GetPrefix()` |
| `+0x50` | `TXMLNode.GetText()` |
| `+0x70` | `TXMLNode.AddChild()` |
| `+0x78` | `TXMLNode.CloneNode()` |
| `+0x88` | `TXMLNode.HasAttribute(UnicodeString)` |
| `+0x8C` | `TXMLNode.HasAttribute(UnicodeString, namespace)` |
| `+0x94` | `TXMLNode.Normalize()` |

The procedure has repeated calls through these inherited XML-node offsets,
including the `+0x34` node-name read. It has **no indirect call** to the
six later TD32-labelled property-accessor targets at interface offsets
`+0xC8` through `+0xDC`. Consequently, the shifted `Get_*` method
bodies are not the mechanism by which this particular
`GetXmlFieldInfo` walk reads the XML field attributes.

The item loop converts/enumerates XML node interfaces, reads node names,
node types/values, namespace and attribute presence, and traverses child
nodes. The exact join from this XML tree walk to the separate staged
SignData path list and then to a concrete Word Field is still unresolved.
This narrows the next trace target to the XML-node attribute/value branches
and the point where their results are combined with the distinct staged
`TStringList`; it does not justify Writer graphic mutation.


## Image-field loop's native marker and unresolved target interface (2026-12-20)

The `GetXmlFieldInfo` image branch contains explicit diagnostics:
`Fill image fileds called.`, `image count: %d`,
`image[%d] added.`, `document protected.`,
`document unprotected.`, and `Fill image fileds succeed.`.
The reverse `IXMLFieldType` collection loop begins at
`0x004BE63A`; it obtains each item through collection slot `+0x0C`,
converts/wraps the item through the XML-node path, and reads its node name
through `IXMLNode.GetNodeName` at `0x004BE6DB`.

For the item branch at `0x004BE6F0–0x004BE746`, the trace shows:
- an `IXMLNode.HasAttributeNS` check through interface slot `+0x8C`;
- `IXMLNode.GetDOMNode` through slot `+0x20`;
- `IXMLNode.GetNodeValue` through slot `+0x3C`;
- a subsequent indirect call through a separate local interface at
  `[ebp-0x14] + 0x144`;
- the argument string at `0x004BFA0C` is exactly U+0020 SPACE followed
  by U+200F RIGHT-TO-LEFT MARK;
- the next diagnostic formats `image[%d] added.`.

This proves the image branch consumes XML node/DOM-node data and applies a
separate interface operation with an RTL marker before logging the item as
added. It does **not** yet identify the `[ebp-0x14]` interface or prove
that the operation inserts a picture. The new expanded interface-table
trace is targeting this `+0x144` method to identify its owning interface
and concrete method name. Keep the distinction between XML image-field
registration, the staged JPEG path list, and actual Word/Writer graphic
insertion until that method is resolved.


## XML node helpers and native Word-field key (2026-12-20)

The XMLRTL package-import scan resolves the two long-overload calls in
`GetXmlFieldInfo`:

- `IXMLFieldType` slot `+0x164` -> thunk `0x0044B500` ->
  `xmlrtl230.bpl!TXMLNode.CreateChildNode`.
- `IXMLFieldType` slot `+0x34` -> thunk `0x0044B5B8` ->
  `xmlrtl230.bpl!TXMLNode.GetNodeName`.

So the loop is using XML node wrappers and node names; it is not reading
`ParamId` through `+0x34`. The external parameter selection remains the
separate `IXMLFieldType+0xC0` read of `paramId="signData"`.

The Word-side identity key is now also established:

1. `GetDocFieldIndex` / `FillTwinFields` normalize the live Word
   `Field.Code.Text`, extract the `DOCPROPERTY` property name and compare
   it case-insensitively.
2. `AddImagesToDoc` is called with the selected Word field index and the
   field-name string, then passes its arguments into
   `GetCaptionItemFont`.
3. `FillMSWFields` stores a string key in 16-byte records in
   `TWordViwer+0xE8`, with a corresponding entry in `+0xEC` holding the
   per-field `TStringList` and associated values.
4. `CollectFieldsSets` compares that stored key to the current
   `DOCPROPERTY` name using `System.SysUtils.CompareText`.
5. `WordAppDocumentBeforeClose` uses the matched record to recover the
   correct list and calls `GetXmlFieldInfo` for the current Word Field
   index.

This proves that the native association is keyed by the exact Word
`DOCPROPERTY` property name (case-insensitive), with per-key list state;
it is not a global image-order guess. The exact register/stack source of
the `FillMSWFields` key is still being reconciled with the
`AddImagesToDoc`/`GetCaptionItemFont` argument flow, so the key is not
yet claimed to be a particular `IXMLFieldType.Id` value. The Linux
Writer port must preserve the property-name key and occurrence
association. It must not reuse Word's 1-based Fields index as a Writer
UNO index.

### Remaining Linux/Writer boundary

The native Word key is known, but the equivalent Writer graphic ownership
is not yet proven on the actual Almas template. The safe next step is to
crosswalk the exact custom-field `Name` to its Writer text-field range and
then prove which existing graphic object belongs to that range. No
production graphic mutation is enabled until that Writer-side ownership is
deterministic.


## Two-key association inside GetCaptionItemFont (2026-12-20)

The detailed loop after the `paramId="signData"` check establishes a second
identity, distinct from the Word field-result key:

- The method enumerates the XML child nodes under `TWordViwer+0x40`.
  It finds a child whose node name is `signText`.
- For each matching `signText` node, it reads that node's value and
  compares it with `IXMLFieldType.Id` (interface slot `+0xAC`) from the
  current image-field descriptor. This binds the text metadata to the
  specific XML image field ID.
- It enumerates the nested `signText` entries and checks their count
  against the staged signData path-list count. The later loop uses the same
  occurrence index for the path list and corresponding text metadata.
- For each paired occurrence it calls `EmbedTextToImage` for image
  resolution normalization and `ProcessWords` to produce the processed
  JPEG with the corresponding caption/text formatting.
- The processed per-field path list is then handed to `FillMSWFields`;
  the Word-side record lookup is separately keyed by the
  `DOCPROPERTY` property name, as described above.

The native association therefore has two levels:
(1) `IXMLFieldType.Id` selects the matching `signText` metadata and
per-field image/text occurrences; (2) the Word `DOCPROPERTY` name selects
the Word Field result that receives the corresponding path list. These
keys must not be collapsed into one identifier or replaced with global
segment order.

For the captured two-signer case, the known XML image IDs are
`SignOfSender` and `SignOfSigner0`, while the Word body exposes the
corresponding start/end marker families. This is consistent with the
two-level native model, but the exact per-segment-to-end-field crosswalk
still needs to be read from the caller arguments and actual Writer anchor
inventory before enabling automatic mutation.


## Word Selection method crosswalk: native RTL marker insertion (2026-12-20)

The high-offset calls in `GetXmlFieldInfo` were cross-checked against the
Word XP type-library interface declaration in
[WordXP.pas](https://github.com/rfriedr1/SAMS/blob/47cc131e99b5bb3c7ae7de57022bb2a54601516a/Worddriver/WordXP/WordXP.pas).
The BPL's `WordSelection` interface typeinfo carries the Word Selection
IID `00020975-0000-0000-C000-000000000046`. In that interface, the method
order maps the relevant byte offsets as follows:

| Interface offset | Word.Selection method | Callsite in GetXmlFieldInfo |
|---|---|---|
| `+0x144` | `InsertAfter(const Text: WideString)` | `0x004BE740`, `0x004BEDD9` |
| `+0x164` | `MoveWhile(var Cset, var Count)` | `0x004BE5C4`, `0x004BE607`, `0x004BE6C7`, `0x004BE979`, `0x004BE9BC`, `0x004BED60` |
| `+0x17C` | `Cut()` | `0x004BEA4A` |
| `+0x180` | `Copy()` | `0x004BE528` (receiver/stack arguments still need confirmation) |
| `+0x2A0` | `RtlPara()` | `0x004BEB12` |

The `+0x144` calls pass the exact string U+0020 SPACE followed by
U+200F RIGHT-TO-LEFT MARK. The byte offset and one-string call signature
match `Word.Selection.InsertAfter` exactly. Separately, helper
`0x0043EC28` and its caller at `0x004BEA71` establish a Word.Selection-like
interface chain from the `TWordViewer +0x44` helper object: the returned
interface is called at `+0x78` with an out-interface destination, matching
`Selection.Get_Paragraphs`, and the returned Paragraphs interface is then
called at `+0x18C`, matching `Paragraphs.Get_ReadingOrder`. A sibling call
at `0x004BEB12` uses `+0x2A0`, matching `Selection.RtlPara`. Together these
cross-checks strongly support that the routine is actively navigating and
formatting Word selections and paragraphs. The `[ebp-0x14]` receiver of the
marker call is still not directly tied to the helper-returned Selection,
so the exact marker receiver remains a high-confidence, not fully proven,
assignment. The `+0x180` call also retains unresolved stack arguments.

This is the first concrete native insertion-position primitive found for
the signature-image path. It gives a deterministic text-marker anchor to
investigate on the Linux side. The local interface variable's provenance
and the exact mapping from each XML item/staged JPEG path to the selected
Word range are still being traced. The separate `+0x18C` call at `0x004BEA90` is **not** `Selection.InsertFile`.
The preceding `+0x78` call on the selection receiver maps to
`Word.Selection.Get_Paragraphs`; its out-interface local is then used as
the receiver for `+0x18C`, which maps to `Word.Paragraphs.Get_ReadingOrder`.
The code is querying paragraph reading order, not inserting a file.
No production Writer graphic mutation is enabled on this evidence alone.


### Candidate Paragraphs/ReadingOrder crosswalk (receiver unresolved)

The sequence at `0x004BEA65–0x004BEA90` has this shape:

1. Helper `0x0043EC28` writes an interface into local
   `[ebp-0x4D8]`.
2. The caller invokes interface offset `+0x78` on that local, with
   `[ebp-0x4D4]` prepared as an out-interface destination.
3. It then invokes offset `+0x18C` on the resulting
   `[ebp-0x4D4]` interface.

If helper `0x0043EC28` returns `Word.Selection`, the first call would be
`Selection.Get_Paragraphs()` and the second would be
`Paragraphs.Get_ReadingOrder()`. This is a plausible direction/layout
query, but the helper's returned interface type has not been resolved yet.
Because `+0x18C` maps to different methods on different Word interfaces
(including `Selection.InsertFile`), neither method name is confirmed until
the helper's output type is established.


### Helper 0x0043EC28 and the Selection/Paragraphs candidate chain

The helper at `0x0043EC28` was disassembled directly. It obtains an
interface held by the object passed in EAX (through helper
`0x0043E210`), calls that interface's vtable slot `+0x3C`, then copies
the same interface to the caller's out location. It does not itself select
an image path or insert a picture.

At `0x004BEA71`, the caller supplies `TWordViewer +0x44` as that object
and receives the interface in `[ebp-0x4D8]`. The following calls are
consistent with this being a Word Selection:
- `+0x3C` on the held interface: `Selection.Get_Font` (the helper's
  probe call);
- `+0x78` on the returned interface: `Selection.Get_Paragraphs`;
- `+0x18C` on the resulting out-interface: `Paragraphs.Get_ReadingOrder`.

This gives a coherent explanation for the `+0x18C` call as a paragraph
reading-order query rather than `Selection.InsertFile`. It also links
the per-item helper object at `TWordViewer +0x44` to a likely Word
Selection/paragraph-formatting path. The identity of the interface stored
at the helper object's `+0x124` field has not yet been confirmed from its
constructor/field writes, so this remains a high-confidence candidate
crosswalk, not a fully proven type assignment. The separate
`[ebp-0x14]` receiver for the `+0x144` marker call is still not
independently tied to this interface.


## Correction: the per-item helper returns WordBasic, not Word.Selection (2026-12-20)

The completed TD32 trace artifact from workflow run `50614217532`
resolved helper `0x0043EC28` as
`@Wordxp@TWordApplication@Get_WordBasic`. The TWordViewer class field
table independently names offset `+0x44` as `WordApp`. Therefore the
call chain at `0x004BEA71` starts from the `WordApp` wrapper and obtains
its WordBasic interface; it does **not** establish that the receiver is
`Word.Selection`.

This supersedes the earlier candidate interpretation of the subsequent
`+0x78`, `+0x18C`, and `+0x2A0` calls as
`Selection.Get_Paragraphs`, `Paragraphs.Get_ReadingOrder`, and
`Selection.RtlPara`. Those offsets must be resolved against the actual
WordBasic/returned-interface types before assigning method names. The
`+0x144` call that passes U+0020 SPACE + U+200F RIGHT-TO-LEFT MARK still
has the same numeric offset and argument shape as
`Word.Selection.InsertAfter`, but its receiver `[ebp-0x14]` has not been
proven to be a Word.Selection interface. Keep it as an unresolved
candidate; do not implement against it yet.

The confirmed progress is narrower but important: the native routine
obtains WordBasic from the application's WordApp wrapper while processing
the XML field collection. The next trace must identify the WordBasic
interface's vtable/type-library contract and the provenance of the
`[ebp-0x14]` receiver before determining which WordBasic/Word object
operation inserts the RTL marker or the image.


## EmwatDocument selection output and RTL marker call (2026-12-20)

A byte-level recheck of `0x004BE701–0x004BE746` clarified the receiver
provenance for the marker insertion:

- `0x004BE701` and `0x004BE709` initialize two interface locals,
  `[ebp-0x14]` and `[ebp-0x4AC]`.
- Their addresses are pushed as two output parameters before invoking
  `[EmwatDocument-interface +0x20]` at `0x004BE71C`.
- After the call and HRESULT check, the second output
  `[ebp-0x4AC]` is used as an interface receiver at `+0x3C`.
- The first output `[ebp-0x14]` is then used at `+0x144` with exactly
  one WideString argument: the literal U+0020 SPACE + U+200F RIGHT-TO-LEFT
  MARK.

This is substantially stronger than a bare offset coincidence: the
`EmwatDocument` method returns two interface objects, and the first
returned interface is invoked with the exact one-string signature that
matches `Word.Selection.InsertAfter` in the Word Selection interface.
The best-supported interpretation is therefore that `[ebp-0x14]` is the
Word Selection used to insert the RTL marker at the current image-field
position. The EmwatDocument method's own interface/type name and the
second returned interface are still unresolved, so this is a high-confidence
crosswalk rather than a fully typed proof.

This selection output is separate from the `WordApp.Get_WordBasic` path
through `TWordViewer +0x44`. The latter provides WordBasic operations;
the former supplies the Selection-like interface that receives the marker.


The second output local `[ebp-0x4AC]` is called at slot `+0x3C` with
no explicit arguments immediately after the EmwatDocument method returns.
That slot is consistent with `Word.Range.Get_Font` (and also appears on
Selection), so the most plausible pair is `Word.Selection` in
`[ebp-0x14]` plus a related `Word.Range`/formatting interface in
`[ebp-0x4AC]`. The second interface identity remains provisional; the
important confirmed behavior is that the first output is used for the RTL
marker insertion.


## Correction to the XML getter hypothesis (2026-12-20)

The earlier table of getter-name/literal pairs is a valid observation about
the individual TD32 procedure bodies, but it does **not** establish that the
image resolver calls those getters or that the mismatch causes signature
loss. In particular:

- The `TXMLFieldType` Delphi interface map places a base XML-node thunk at
  interface slot `+0x34`; it is not a direct pointer to the TD32
  `Get_ParamId` body. The interface map is in artifact
  `signature-xml-vmt-trace.zip`, section `TXMLFieldType`.
- At `0x004BE6DB`, `GetXmlFieldInfo` calls `+0x34` on a separately
  obtained interface in local `[ebp-0x4A8]`, not directly on the item
  interface in `[ebp-0x4A4]`. The preceding call at `0x004BE6C7`
  obtains that interface through another object's `+0x164` method.
- Therefore the prior assumption that `+0x34` is `Get_ParamId` is
  withdrawn. The literal mismatch must remain a static anomaly, not a
  causal explanation or implementation key, until the `+0x164` receiver,
  returned interface type, and interface method contract are resolved.

This also means no change to signature mapping policy: no Writer graphic
mutation is enabled from this trace alone.


## Native signData payload-to-Word-field crosswalk (2026-12-20)

The focused helper trace at workflow run `50618110631` establishes the
payload staging step:

- `PrintWordDoc` at `0x004C17CC` receives the decoded segment string and
  an output-path variable. It obtains a `.jpg` suffix, creates a
  `TFileStream` in create mode, writes the segment bytes, and returns a
  success/failure flag. The caller appends the resulting path to the
  per-call `TStringList`.
- This matches the Linux external-parameter staging behavior: decode the
  segment, write its bytes to a temporary JPEG-suffixed file, and retain
  the path. Payload staging is not the remaining insertion gap.

The native field selection path is now clearer:

1. `GetDocFieldIndex` normalizes the current Word field code through
   `0x004BC170`, extracts the `DOCPROPERTY` property name, and tests the
   exact pattern `^sign.*end[0-2]?[0-9]?$`.
2. It calls `FillTwinFields` with the expected property name. That routine
   searches the Word `Fields` collection and compares normalized property
   names case-insensitively; it returns the concrete matching Word field
   index.
3. `AddImagesToDoc` reads the XML field MIME value and enters the image
   path only for `image/*`. The request-XML interface slot `+0xB0`
   dispatches to the body at `0x0061A634`, which reads the
   `mimetype` attribute (the TD32 symbol is named `Set_Mimetype`; its
   behavior, not its symbol prefix, is authoritative).
4. `GetCaptionItemFont` reads the field's `paramId` through interface
   slot `+0xC0`, compares it with `signData`, reads the segment separator
   through `+0xB8`, and the encoding/encryption descriptor through
   `+0xB4`. It creates the JPEG path list and calls `FillMSWFields`.
5. `FillMSWFields` stores a record in the `+0xE8` array keyed by the
   current Word field's normalized property name. Its linked `+0xEC`
   record carries the twin/expected field name and a `TStringList` of
   staged JPEG paths.
6. `FillImgFldsForPrint` later normalizes each Word field name, uses
   `CollectFieldsSets` to find the `+0xE8` record, follows its secondary
   index to the associated `+0xEC` record, and passes that path list into
   `WordAppDocumentBeforeClose` / `GetXmlFieldInfo`.

This explains why `paramId=signData` need not be present on every
individual `SignOf...End` field: the native code uses a separate
field-name/twin-field crosswalk. It also disproves the earlier direct
`+0x34 = Get_ParamId` assumption: in the XML-node path, `+0x34` on the
returned interface is `GetNodeName`; `0x00401358` is the
UnicodeString-to-WideString conversion helper.

**Still not proven:** the exact rule that selects a particular path-list
occurrence for a particular Writer graphic object, and the ownership of
that graphic relative to the imported Writer field range. No automatic
Writer graphic mutation is enabled until those two links are proven.


## 2026-12-20 follow-up — print-time field updater is not picture insertion

Artifact `emwat-signature-xml-trace` from workflow run `50619928490` (artifact ID `17363502665`) adds a bounded call-site cross-check. The artifact is useful for control-flow confirmation, but its `procedure-004BC30C.md` decoder reports only 960 of 1,652 procedure bytes decoded; do not describe that body as a complete disassembly.

### Confirmed caller chain

- `FillImgFldsForPrint` enumerates the native Word field collection and applies the sign-end field-name filter. For the ordinary indexed branch it obtains the corresponding per-field metadata from the `TWordViwer+0xE8` array; a separate branch reads associated state from `+0xEC`.
- The print routine passes the selected native `Field`, the document context, and the per-document image-path `TStringList` into `FillTextField` (`0x004BC980`). The direct call-site trace records this at `0x004CCF04` and `0x004CCF5B`.
- `FillTextField` conditionally calls `FillImageField` (`0x004BC30C`) at `0x004BC9CB` and `0x004BCA10`. Its input is therefore field-aware; the path list is not simply enumerated and pasted into Writer graphics.
- The `FillImageField` signature explicitly includes Word `_Document`, Word `Field`, a UnicodeString, a `TStringList` of image paths, and numeric arguments. The bounded body contains late-bound interface calls and field-result/custom-property handling. It does not expose a proven `InlineShapes.AddPicture` call.

### Inline-shape negative result

The new symbol scan finds the generated `TWordDocument.Get_InlineShapes` wrapper, but the available TD32 call-site scan finds no consumer of the returned collection. The bounded module contains no `AddPicture`, `InsertPicture`, or `InlineShapes` insertion symbol. This is a negative result only for the supplied module/artifact set: it does not rule out late-bound COM dispatch, another module, or an import/save side effect.

### Implementation consequence

Do not treat `FillImageField` as proof that Word inserts a new inline picture, and do not translate its `Field.Result`/custom-property values into Writer `GraphicURL`. Keep the current no-mutation gate. The next trace must finish the full `FillImageField` body and resolve the two field-interface vtable calls around `0x004BC541` and `0x004BC5B6`; then follow the selected field's value through the Word automation boundary. Separately, prove how the resulting Word-rendered graphic is represented in the imported Writer document before applying any image update.

**Status:** field-aware print-time dispatch is better established; Word picture insertion and the same-document Writer graphic crosswalk remain unproven. No signature-fix claim is made.


## Print-time field dispatcher — 2026-12-20

The completed trace artifact `17364167879` adds the next orchestration
layer:

- `GetFieldIndexInList` at `0x004CB1B4` has one direct caller:
  `BGPrintWithGamPrintOptions` at `0x004C6F3F`. The caller supplies one
  string from its indexed list; this is a print-options path.
- `GetFieldIndexInList` calls `FillPrintDocFields` at
  `0x004CB638`, receives a dynamic array, and iterates that array. Each
  element is passed to `FillImgFldsForPrint` at `0x004CCDC8` together
  with the original input string and the WordViewer context.
- On the completed path it invokes a method on the Word `Fields` collection
  through interface slot `+0xDC`, passing `-1`, then marks
  `TWordViwer+0x5E` true. The slot's exact method name is not established by
  the current interface map, so this is not labelled as `Fields.Update`.
- `FillPrintDocFields` enumerates the supplied Word fields and repeatedly
  parses field code text through `0x004BC170`; it constructs the array
  consumed by the dispatcher. It does not directly call
  `FillImageField` or a named `InlineShapes.AddPicture` method.

This establishes a concrete print-time chain:
`BGPrintWithGamPrintOptions` → `GetFieldIndexInList` →
`FillPrintDocFields` → per-entry `FillImgFldsForPrint` →
`FillTextField`/conditional `FillImageField`.

It narrows the native investigation to how `FillImageField` updates the
selected Word Field and how Word materializes the image result. The bounded
trace still has not identified a direct `AddPicture`/InlineShapes consumer,
nor the exact Word Field interface method names at the unresolved slots.
This path is print-time; it must not be assumed to be the same as the
saved-document view path without further event/caller evidence.

## LibreOffice 26.2 Graphic snapshot compatibility — 2026-12-20

The UNO integration run `50622766494` exposed that
`apply_writer_graphic_updates` attempted to read `GraphicURL` from an
imported `TextGraphicObject`. LibreOffice's API reference documents that
`GraphicURL` has been deprecated since 6.1, is now set-only, and directs
clients to use the `Graphic` XGraphic property instead:
https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1text_1_1TextGraphicObject.html

The production primitive was corrected in commit
`8c29a06ba38df59f0a6c2e8df4c1b4b5cb0a6f6b`: it snapshots the existing
`Graphic` payload, prefers the old URL only when a build exposes it as
readable, and restores the XGraphic when the URL is write-only. The target
object still receives the replacement through the supported external-URL
setter. The subsequent real UNO integration run `50622959664` passed,
including the existing-anchor replacement and export/reopen test.

This is an API-compatibility correction for the staged update primitive; it
does not authorize automatic signature mapping. The independent gates for
native field occurrence mapping and the imported Writer graphic anchor
remain in force.

## Custom-property record layout — 2026-12-20

The new VMT field-table trace identifies the value type stored in
`TWordViwer+0x64` (`docCustomDocumentProperties`) as
`TDocumentCProperty`, in a
`TDictionary<System.UnicodeString, TDocumentCProperty>`. Its instance size is
`0x1C`; the published field table identifies:

- `Index: Integer` at object offset `+0x04`.
- `Prop: OleVariant` at object offset `+0x08`.

This corrects the earlier assumption that the dictionary value was simply an
image-path string. The native structure is a keyed record carrying an integer
index and a variant property value. `FillImageField` looks up against the
`TWordViwer+0x64` dictionary and reads the record's `Index` field before
continuing through its field-update path.

The raw VMT field table also contains adjacent XML config record layouts:
`TXmlWordConfigField` has `Index` and `Field`; the twin-field record has
`Index`, `Field1Name`, and `Field2Name`. Their exact type descriptors
and the dictionary helper call semantics are being traced separately. Do not
equate `TDocumentCProperty.Index` with a `signData` segment index until the
dictionary construction and the `TStringList` path-selection calls are
closed by the next trace.

## Follow-up: native field-map construction and SetFieldValue caller context — 2026-12-21

Artifact `17413426338` (workflow run `50743023800`, head
`aebc3ffa452d1135ff24ab332458b7964e05098e`) adds complete procedure traces
for `FillMSWFields`, `FillTwinFields`, `GetDocFieldIndex`,
`GetFieldIndexInList`, and the print-time field walker.

### What the new traces establish

1. `GetDocFieldIndex` walks the XML config-field collection with a
   one-based loop counter beginning at `1`. It reads field attributes,
   obtains the configured field identity/type, and calls `FillMSWFields`
   to populate the per-document lookup structures.
2. `FillMSWFields` appends records to the `TWordViwer+0xE8` field map.
   For image-bearing field types it also appends a corresponding
   `TStringList` record to `TWordViwer+0xEC`, stores the association
   index back into the field-map record, and copies the supplied image
   string data into that per-field list. The code uses the field key as
   the association identity; it does not append all images into one
   global positional list.
3. `FillImgFldsForPrint` resolves a field name through
   `GetFieldIndexInList`. For a normal mapped entry it uses the stored
   association index in the `+0xE8` record to select the corresponding
   `+0xEC` image-list object. It then reads the image-list count and
   invokes `FillTextField` with that field's list. The separate
   missing-entry branch falls back to the configured default path only
   for the relevant image field type.
4. `FillImageField` uses `TDocumentCProperty.Prop` as a key into the
   document custom-property dictionary and uses the resulting record's
   `Index` in the Word document field-update call. The dictionary
   accessor returns the stored record; its key is the textual field
   identity, not a global image sequence number.

### SignData processing handoff recovered in GetCaptionItemFont

The same artifact includes the full caller body for
`GetCaptionItemFont` (`0x004C19C0`), which narrows the image-data route:

- The routine traverses caption/config metadata and handles long external
  image values through the temporary-file helper at `0x004C17CC`.
- Its later pass traverses the field/config collection at
  `TWordViwer+0x40`, checks field metadata and associated values, and
  calls `0x004C2EFC`, which TD32 names `StrToAlign`, with the current
  loop index and a field discriminator. This is a caption/formatting helper;
  it is **not** evidence that the routine decodes or selects a SignData
  segment. Its exact contribution to caption rendering remains under review.
- For a non-empty result, the routine invokes `EmbedTextToImage`
  (`0x004C436C`) and `ProcessWords` (`0x004C4DBC`) to create the
  captioned image output. It accumulates the resulting output paths in a
  local string array and passes that array, its count, and the field/list
  context to `FillMSWFields` at `0x004C2294`.
- `AddImagesToDoc` is called by `GetDocFieldIndex` after a positive
  `FillTwinFields` match and passes the selected Word Fields index into
  the caption/image routine.

This confirms the high-level handoff **configured field selection →
captioned image path(s) → per-field FillMSWFields storage → print-time
field updater**. It does not yet prove the helper's exact segment extraction
rules, whether every output path corresponds one-to-one with a twin
occurrence, or the final Word-to-Writer graphic import anchor.

The caller chain is now explicit in the trace:
`GetDocFieldIndex` calls `AddImagesToDoc` at `0x004C0A5D`;
`AddImagesToDoc` applies an XML field-type gate and calls
`GetCaptionItemFont` at `0x004C048C`; `GetCaptionItemFont` then calls
`FillMSWFields` at `0x004C2294`. Thus the XML config-field processing,
the selected Word-field context, and the per-field image-list builder are
connected by native callsites rather than by a guessed global image order.
The remaining issue is the exact ordinal/key assignment inside the
`TDocumentCProperty` dictionary and the mapping of its selected graphic
through the DOCX import into Writer.

A separate small routine, `FillField` (`0x004BC2C4`), only appends a
UnicodeString to the `TWordViwer+0x60` `ActiveFields`; it does not mutate a
Word COM Field or a `TDocumentCProperty` record. The XML-field setter
`SetFieldValue` (`0x004BFDB0`) likewise operates on a
`TXmlWordConfigField`, not the custom-property dictionary.

The dictionary's true add-or-replace entry point is the separately named
`AddOrSetValue` (`0x004D3D3C`); its body and direct callers are now
targeted explicitly. The generated `GetItem`/`SetItem` pair at
`0x004D348C`/`0x004D34B0` is used by the dictionary lookup path and
must not be treated as proof of the record's producer. The next trace
therefore follows `AddOrSetValue` and its internal `DoAdd`/`DoSetValue`
operations to establish how `TDocumentCProperty.Index` and `Prop` are
populated.

### Important correction about SetFieldValue

The newly traced `SetFieldValue` method is called from
`GetDocFieldIndex` while XML config-field values are being read. Its
signature accepts a `TXmlWordConfigField` object and a UnicodeString.
It performs type-dependent conversion/assignment on that XML field
object. It is **not** the generic dictionary `SetItem` routine for
`TDocumentCProperty`; the dictionary has separate generated
`GetItem`/`SetItem` methods at `0x004D348C`/`0x004D34B0`.
Therefore the SetFieldValue trace alone does not establish how
`TDocumentCProperty.Index` is assigned.

### Still required before enabling production mutation

The native per-field image-list association is now established. The
remaining proof is narrower but still material:

- Trace the producer of each `TDocumentCProperty` record and prove the
  exact assignments of `Index` and `Prop`.
- Prove how accepted `signData` segments are partitioned and assigned
  to each XML field's per-field `TStringList` (including multiple
  signers and skipped/undersized segments).
- On the actual Almas-generated DOCX, correlate the selected Word Field
  object/result with the exact imported Writer graphic anchor.

Until those joins are demonstrated, the Linux implementation must keep
the production graphic mutation fail-closed. The successful UNO
round-trip test proves Writer can replace and preserve a graphic at a
known field-result anchor; it does not prove that the real Almas
signData-to-field selection is correct.

## Field-table cross-check of the native signData path — 2026-12-21

Artifact `17365026524` confirms the relevant `TWordViwer` instance layout
and the two distinct native indices already described in the
`Native signData payload-to-Word-field crosswalk` section above.

### Confirmed class fields

The decoded Delphi field table reports instance size `0x11C` and these
relevant offsets:

- `docCustomDocumentProperties`: `+0x64`
- `XmlWordConfigFields`: `+0x68`
- `XmlWordConfigTwinFields`: `+0x6C`
- `FieldsArray`: `+0xA4`
- `FieldsList`: `+0xE8`
- `ImgFieldsList`: `+0xEC`
- `SignData`: `+0xF4`

The record layouts are independently established:

- `TDocumentCProperty`: `Index: Integer` at `+0x04`,
  `Prop: OleVariant` at `+0x08`.
- `TXmlWordConfigField`: `Index: Integer` at `+0x04`,
  `Field: UnicodeString` at `+0x08`.

### Keep the two index domains separate

`GetDocFieldIndex` starts its Word Fields search at ordinal `1` and
retains the matching Word Fields index returned by `FillTwinFields`.
That is a one-based Word-field ordinal. It is not a `signData` segment
index and must never be reused as a Writer UNO index. The relationship
between this return value and `TDocumentCProperty.Index` is still being
verified; the two values must not be equated by name alone.

`FillMSWFields` stores a normalized Word `DOCPROPERTY` key in the
`+0xE8` field map and associates it with a `+0xEC` record containing
the per-field `TStringList` of staged JPEG paths. The
`FillImgFldsForPrint`/`CollectFieldsSets` path resolves that key and
recovers the associated path list. This is the native name-keyed
association; it is not a global image-order mapping.

The `FillImageField` body separates the two lookup values in
`TDocumentCProperty`: it extracts the string payload of `Prop` as the
lookup key passed to `ImgFieldsList` through interface slot `+0x40`, and
then reads the returned per-field collection through slot `+0x20`. It also
reads `Index` and passes that numeric value into the Word document update
call chain. This establishes **image-list key (`Prop`) + numeric field
selector (`Index`) → image value / Word update**, but the current evidence
does not yet prove that `TDocumentCProperty.Index` is identical to the
one-based Word Fields ordinal returned by `GetDocFieldIndex`. Keep those
numeric domains separate until the dictionary record producer is traced.

`GetCaptionItemFont` also calls `SetFieldValue` with an XML config-field
object and a UnicodeString while processing the `SignData` branch. The
new trace establishes that this routine performs type-dependent assignment
on the `TXmlWordConfigField` object; it is not the custom-property
dictionary insertion routine.

The dictionary's add-or-replace entry point is `AddOrSetValue`
(`0x004D3D3C`). Its procedure and caller/pointer-reference traces are now
being added to establish exactly where the `TDocumentCProperty` record's
`Index` and `Prop` fields are assigned.

### Remaining proof boundary

The field-table and `FillImageField` evidence confirm the two-key
native lookup layout, but do not close the final mapping to a Writer graphic.
The unresolved joins remain:

1. Exact `AddOrSetValue` producer/caller data flow and the assignments of
   `TDocumentCProperty.Index` and `Prop`.
2. Whether `TDocumentCProperty.Index` is the Word Fields ordinal from
   `GetDocFieldIndex`, the XML config-field ordinal, or a separate selector.
3. Exact ordering that pairs each accepted `SignData` segment with the XML
   config field and its per-field staged JPEG list.
4. Exact occurrence mapping from the selected Word field result to the
   imported Writer graphic anchor.

No production Writer graphic mutation is enabled until all four joins are
proven on the real template.

## Writer anchor endpoint investigation (2026-12-20)

An earlier analysis note recorded an ad-hoc synthetic DOCX import experiment
using an `INCLUDEPICTURE "{ DOCPROPERTY SignOfSenderEnd }" \\d` field, a
preceding `DOCPROPERTY SignOfSignerStart` marker, and a cached inline picture.
That note reported these LibreOffice 25.2.3.2 offsets:

- `SignOfSenderStart`: anchor start 7, text length 3, end 10.
- `SignOfSenderEnd`: anchor start 10, text length 31, end 41.
- Cached graphic: anchor start 41.

However, a repository test audit found that the checked-in UNO test does not
construct or import that INCLUDEPICTURE fixture: it imports a plain
`DOCPROPERTY SignOfSenderEnd` field and then manually inserts a new graphic
at the field anchor's end. The companion unit test uses a synthetic
`WriterDocumentCatalog` and does not perform UNO import. The ad-hoc fixture
and its raw observation output are not preserved as a reproducible test in
the current branch. Therefore, retain the reported offsets as a provisional
manual observation, not as a CI-verified native-import contract.

The matcher calculates the field result end only when both the start offset
and result length are available. If the result length is unknown, it now
returns unresolved rather than assuming a zero-length result. An exact
end-offset match can be reported as a read-only candidate; a graphic merely
inside the twin range is also diagnostic/review-only. Neither result enables
production mutation.

The reproducible UNO test
`test_insert_inline_graphic_at_named_docproperty_field_result_end`
verifies manual insertion at the field result end and export/reopen
persistence. The synthetic matcher test is named
`test_maps_graphic_at_end_of_docproperty_result_range` and checks only the
matching arithmetic. Neither proves how LibreOffice imports a cached
`INCLUDEPICTURE` graphic.

**Required next fixture:** build a DOCX containing an actual nested
`INCLUDEPICTURE`/`DOCPROPERTY` field with an embedded cached image, import
it into Writer, and record the graphic anchor before any manual insertion.
Keep the no-mutation gate until that result and the independent
`signData` segment-to-native-field mapping are both established.

## 2026-12-20 evidence correction — synthetic insertion is not native import

A review of `test_insert_inline_graphic_at_named_docproperty_field_result_end`
in `python/tests/test_libreoffice_integration.py` found that the test imports
a DOCX containing a plain `DOCPROPERTY SignOfSenderEnd` field, then creates a
new `TextGraphicObject` and inserts it manually with a cursor collapsed to
the field anchor's end. It verifies the UNO insertion coordinate and that the
graphic survives a Writer export/reopen round-trip.

That test does **not** contain an `INCLUDEPICTURE` field or a cached graphic
inside an imported Word field result. Likewise,
`test_maps_graphic_at_end_of_docproperty_result_range` uses a synthetic
`WriterDocumentCatalog`; it verifies arithmetic/matching behavior only.
Neither test establishes where LibreOffice imports a cached Word
`INCLUDEPICTURE` graphic.

Accordingly, the end-of-DOCPROPERTY result rule remains a candidate matching
hypothesis, not a proven native-import contract. The read-only matcher may
report a candidate for diagnostics, but this evidence does not authorize
activating staged signature-graphic mutation. The missing regression fixture
must contain an actual nested `INCLUDEPICTURE`/ `DOCPROPERTY` field and an
embedded cached image, then inspect the imported Writer graphic's anchor
before any manual insertion. Segment-to-native-field association remains a
separate unresolved gate.


## 2026-12-21 reproducible nested INCLUDEPICTURE import and persistence test

The earlier 2026-12-20 note saying the checked-in integration test did not
contain a nested INCLUDEPICTURE fixture is now superseded by
`test_import_cached_includepicture_graphic_at_named_docproperty_result_end`
in `python/tests/test_libreoffice_integration.py`.

The current fixture builds a DOCX with all of the following real package
parts and relationships:

- a `DOCPROPERTY SignOfSenderStart` field and a
  `DOCPROPERTY SignOfSenderEnd` field;
- a nested `INCLUDEPICTURE` instruction whose path is the end-field
  custom property;
- a cached inline DrawingML picture with an embedded image relationship;
- the corresponding `docProps/custom.xml` entries.

The test opens that DOCX in a real headless LibreOffice Writer session and,
before any manual graphic insertion, measures the imported graphic. It
asserts that the imported cached graphic is an `AS_CHARACTER` object whose
anchor equals the measured end of the `SignOfSenderEnd` field result.
It then runs the production graphic-replacement primitive against that
already-imported object, verifies the replacement image bytes in an
exported DOCX, verifies unchanged anchor and geometry, saves the live Writer
document, exports the adapter's legacy Word snapshot, reopens it, and
verifies the replacement image and anchor again.

The test passed in the UNO CI run for commit
`d386e79566a46f1970dfed09fe9dc7f5be7d2238` (52 tests total). This now
establishes the Writer-side import/anchor/replacement/persistence contract
for this controlled nested-field DOCX fixture. It supersedes the older
statement that the repository lacked a reproducible cached INCLUDEPICTURE
import test.

It still does **not** prove that Almas' real `signData` accepted-segment
ordinal maps to a particular XML twin field and imported graphic occurrence.
That independent native crosswalk remains fail-closed.

## 2026-12-21 custom document-property producer trace expansion

The expanded `TWordViwer` field-reference scan locates the native method
`AddCustomDocPropertiesToDic` at `0x004D1454`, alongside
`AddXmlWordConfigFieldsToDic` at `0x004D1148`. The former reads the
Word document interface stored at `TWordViwer+0x40` and also accesses the
`+0x6C` twin-field collection. The latter reads the XML configuration
source/interface at `+0x44` and releases/accesses the three field/dictionary
containers at `+0x64`, `+0x68`, and `+0x6C`. The field table independently identifies
`docCustomDocumentProperties` at `+0x64`,
`XmlWordConfigFields` at `+0x68`, and
`XmlWordConfigTwinFields` at `+0x6C`.

This identifies the native producer routine that must be decoded to close
the `TDocumentCProperty.Index` / `Prop` assignments. The trace workflow
has been expanded to decode this routine and scan its callers and pointer
references, as well as the `TDocumentCProperty` VMT. Do not infer the
record's index domain from the method name or collection offsets alone;
wait for the complete producer data flow.


## 2026-12-21 complete AddCustomDocPropertiesToDic producer trace — index-domain correction

Artifact `emwat-signature-xml-trace` from workflow run
`50756477372` (head `e15b298da92c4a0f16694a5d2031bfa34ab0a505`)
now includes the complete procedure body for
`TWordViwer.AddCustomDocPropertiesToDic`
(`0x004D1454–0x004D1807`).

This trace corrects the interpretation of the earlier producer lead:

- `AddCustomDocPropertiesToDic` does **not** instantiate
  `TDocumentCProperty`. It instantiates the XML configuration record
  classes: the twin-field record (class reference at global
  `0x004B071C`, corresponding to `TXmlWordConfigTwinField`) and the
  single-field record (class reference at global `0x004B0634`,
  corresponding to `TXmlWordConfigField`).
- The routine obtains the Word document's CustomDocumentProperties
  collection through `TWordViwer+0x40`, obtains its count, and loops with
  a zero-based counter. It writes that loop counter to each created XML
  config record's `Index` field at object offset `+0x04`.
- For a two-member property string, the twin record receives the two parsed
  member names at `+0x08` and `+0x0C`, and the associated field string at
  `+0x10`; it is inserted into `XmlWordConfigTwinFields` (`+0x6C`).
  The single-field branch creates a `TXmlWordConfigField`, writes its
  `Index` at `+0x04` and its `Field` string at `+0x08`, then inserts
  it into `XmlWordConfigFields` (`+0x68`).
- `GetXmlFieldInfo` at `0x004BFC18` confirms how those records are
  consumed: it looks up the requested field name in the single-field
  dictionary first, returning that record's `Index` and `Field`; if not
  found, it checks the twin record's two member names and returns the
  twin record's `Index` and associated `Field`.

Therefore the `Index` written by this routine is a **zero-based
CustomDocumentProperties enumeration index stored in XML-config field
records**. It is not a Word Fields collection ordinal, not a SignData
segment ordinal, and not a Writer UNO index.

Crucially, this routine is **not** the producer of the separate
`TDocumentCProperty` value type stored in
`TWordViwer+0x64`. The previous paragraph identifying it as the routine
that would close `TDocumentCProperty.Index` / `Prop` was too broad and
is superseded by this distinction. The `TDocumentCProperty` producer and
the relationship between its `Index` and the XML-config record index
remain unresolved.

The same run completed all 20 trace steps successfully, including
`Resolve XML item-to-node conversion and lookup slots` and
`Trace signData segment-to-temporary-file helper`. The next investigation
must target the actual `TDocumentCProperty` dictionary insertion callsite
and the custom-property record construction path, then correlate its
`Prop` key and `Index` with the per-field `TStringList` and selected
Word Field. The production Writer mutation gate remains closed.

## Follow-up — native Word field and image-list crosswalk (2026-12-21)

The fresh 2026-12-21 trace resolves the key native structures more precisely.
It also corrects the earlier interpretation of two helper names: neither
`FindFieldInActiveFields` nor `FillTextField` is a Writer graphic mutator.

### Proven native flow

- `FillMSWFields` (0x004C009C) builds two parallel dynamic arrays on
  `TWordViwer`: the field/twin descriptor array at offset `+0xE8`, and
  the associated image/sign-data record array at `+0xEC`. Each descriptor
  occupies 16 bytes (the code indexes records as 8-byte units with a
  doubled logical index). Its fields include a UnicodeString key at
  `+0x00`, a byte flag at `+0x04`, a UnicodeString at `+0x08`, and a
  byte link/index at `+0x0C`. The companion record also uses a 16-byte
  stride and stores its own flag and interface/string-backed payload data.
  The exact semantic names of every companion member still require tracing
  its XML interface accessors.
- `GetFieldIndexInList` (0x004CB1B4) scans the XML field list and compares
  each field code against the normalized requested field name. It returns
  a found/not-found result and the selected XML field-list index; it also
  retains an auxiliary per-field result at `self+0x5E`. Its body includes
  a normalization step before the comparison, so raw Word field code text
  must not be compared to XML IDs without the same normalization.
- `CollectFieldsSets` (0x004CB5E4) scans the `+0xE8` descriptor array,
  compares each stored key with the supplied field name, and returns the
  matching zero-based descriptor index as a byte; `0xFF` means no match.
  This is the direct lookup used by `FillImgFldsForPrint` (0x004CCDC8).
- `FillImgFldsForPrint` first reads each Word `Field.Code.Text`, normalizes
  it through `FindFieldInActiveFields` (0x004BC170), checks the native
  signature end-field predicate, then calls `CollectFieldsSets`. A matched
  descriptor's flag chooses between a normal text-fill path and the
  companion image/sign-data record path. In the latter case its `+0x0C`
  link selects a record in the `+0xEC` array; it is not the signer number
  and is not the XML config-field index.
- `WordAppDocumentBeforeClose` (0x004CCBBC) consumes the selected descriptor
  and companion-record data, then calls `GetXmlFieldInfo` (0x004BCA88).
  `GetXmlFieldInfo` parses the XML field interface; it is not itself a
  Writer/Word graphic mutation routine. Likewise `FillTextField`
  (0x004BC980) is a text-field helper, not the image destination writer.
- `FillImageField` (0x004BC30C) is a distinct Word field/image helper. Its
  body branches on field metadata and Word document state and performs
  native Word-side field operations. Its call sites from `FillTextField`
  do not prove an equivalent Writer graphic target.

### Corrected interpretation of FindFieldInActiveFields

`FindFieldInActiveFields` (0x004BC170) accepts a UnicodeString and writes a
UnicodeString result through its out parameter. The disassembly shows string
search/extraction and replacement using embedded constants; it does not
return a numeric field index. Its callers include `FillTwinFields`,
`GetDocFieldIndex`, `FillPrintDocFields`, and `FillImgFldsForPrint`.
The actual descriptor-index lookup used by the image loop is
`CollectFieldsSets` (0x004CB5E4).

### Implications for Linux

The current Linux code correctly keeps these domains distinct:

- WordConfig XML field position (`field_index`);
- accepted signData segment ordinal within that XML field;
- native `+0xE8` descriptor index;
- native `+0xEC` companion-record link;
- Writer text-field enumeration index;
- Writer graphic object name/anchor.

None may be substituted for another without a same-document fixture-backed
crosswalk. The current `_apply_staged_signature_graphics` no-mutation gate
therefore remains correct. Candidate twin-range/anchor matches are diagnostic
evidence only and must not trigger graphic replacement.

### Next exact native trace targets

1. Trace the XML interface accessors and callers used to populate every
   `+0xEC` companion-record member in `FillMSWFields`, including the
   `+0x08` interface and `+0x0C` payload/list member.
2. Trace the full `GetXmlFieldInfo` branches that materialize the selected
   image/sign-data item and identify its returned XML field identity.
3. Trace the Word-side image destination operation in `FillImageField`
   (0x004BC30C), including the exact Range/InlineShape/Shape property
   assignments and the data passed into them.
4. Capture one identical source document through Windows Word and Linux
   Writer: WordConfig, field codes, XML payload, staged image bytes,
   Writer text-field catalog, Writer graphics/anchors, and final saved file.

Do not apply images by signer order, segment order, XML field ordinal,
native descriptor index, companion-record link, or visual position alone.

### Confirmed Word-side image-field dispatch from GetXmlFieldInfo (2026-12-21)

The 2026-12-21 `GetXmlFieldInfo` body closes an important call-chain gap.
Its opening block calls `FillTextField` (0x004BC980) twice, at
`0x004BCB1E` and `0x004BCB38`. Both call sites explicitly set
`ECX=0`. In `FillTextField`, that value selects the zero-branch at
`0x004BC9C6–0x004BC9D1`, which calls `FillImageField`
(0x004BC30C) with the parent frame. This is a confirmed native
Word-side image-field dispatch, not just a possible helper relationship.

The resulting bounded chain is:

`FillImgFldsForPrint` → `WordAppDocumentBeforeClose` →
`GetXmlFieldInfo` → `FillTextField(ECX=0)` →
`FillImageField`.

This establishes that the XML-field resolution callback can reach the
native Word image-field routine. It still does not identify which existing
Writer graphic corresponds to that Word Field, nor does the bounded
`FillImageField` body alone establish that its COM dispatch slots are
equivalent to a Writer UNO operation. The next trace now targets the
`FillImageField` caller-frame arguments and its Word COM vtable dispatch
slots `+0x2EC` and `+0x2F0`.

The Linux adapter's no-mutation gate remains required until a same-document
fixture maps the native field and image-list record to a unique Writer
graphic and validates the saved/reopened output.

### WordXP type-library correction for FillImageField destination semantics (2026-12-21)

The existing WordXP type-library crosswalk
(`WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md`) resolves the
two dispatch slots in `FillImageField` (0x004BC30C):

- `Wordxp.Field +0x40` is `Get_Result`, returning a Range interface.
- Returned `Wordxp.Range +0x20` is `Set_Text(value)`.
- `Wordxp.Field +0x38` is `Set_Locked(True)`.
- `Wordxp._Document +0x2F0` is `Unprotect`; `+0x2EC` is `Protect`.
  These bracket the same field-result text write when the saved protection
  type is not -1. Both paths reach the shared field-lock operation.

This changes the interpretation of the native image routine: `FillImageField`
is confirmed to write text into the existing Word field result and lock that
field. It is **not** proven to call `InlineShapes.AddPicture`, replace an
inline graphic, or create a new picture object. The prepared text is supplied
by the parent `FillTextField` frame; its exact content for the selected
image/signData record and the later Word field refresh/render step remain
separate proof obligations.

Combined with the new `GetXmlFieldInfo` callsites, the proven native route is
`GetXmlFieldInfo → FillTextField(ECX=0) → FillImageField →
Field.Get_Result → Range.Set_Text(value) → Field.Set_Locked(True)`.
Where protection is active, Word document Unprotect/Protect calls surround
the write. This gives us the native field-result mutation contract to mirror
in Writer, but it still does not identify which Writer text range or graphic
represents that field in a given imported document.

Do not replace an existing Writer graphic solely because a matching twin
marker or anchor candidate exists. The remaining crosswalk must establish
whether the source template's signature is represented in Writer as a
field-result range, an existing graphic object, or both, and then associate
the processed JPEG path with that exact object/range.


## 2026-12-26 — custom-property guard, logging branch, and signText inventory

The completed trace artifact `emwat-signature-xml-trace` from run `51903254673` (artifact `17894514423`) resolves an important boundary in `FillImageField` and corrects earlier overinterpretations:

- `TWordViwer+0x64` is the `docCustomDocumentProperties` dictionary, typed as `TDictionary<System.UnicodeString, TDocumentCProperty>`.
- The `TDocumentCProperty` VMT field table exposes `Index` at object offset `+0x04` and `Prop` at `+0x08`. Do not call the second field `Field`; that belongs to the separate `TXmlWordConfigField` record.
- `AddCustomDocPropertiesToDic` (`0x004D1454`) walks child nodes of the XML object at `TWordViwer+0x40`. In its equals-delimited branch it constructs a `TDocumentCProperty`, assigns the loop's child-node ordinal to `Index`, and inserts it in the `+0x64` dictionary. The alternate branch constructs a `TXmlWordConfigField` for the `+0x68` dictionary. Other producers also create `TDocumentCProperty`; therefore Index semantics must be tied to the producer, not generalized.
- In `FillImageField` (`0x004BC30C`), a matching `docCustomDocumentProperties` key causes the code to read the object's Index, build a small type-`0x11` record, call the shared global interface at `+0x18`, and exit. Other call sites use the same global interface for logging. This branch is not proven to insert an image and does not execute the Range text setter.
- If the key is absent, the fallback branch obtains the `TStringList.Text` value, calls the Word field-result Range text setter, and then applies field locking/document protection. This is the confirmed Word-side text/path handoff.
- The `TWordDocument.Get_InlineShapes` getter at `0x0042CA50` has no direct callers in the scanned modules; no direct `InlineShapes.AddPicture` call was found in this trace. This is a bounded negative finding, not proof that Word's later field refresh cannot render an inline picture.

The Linux parser now preserves nested optional-attribute XML and unknown extension sections without interpreting or exposing their text. The asset inventory additionally records `signText` node field IDs, nested occurrence counts, and candidate WordConfig image-field indices. It prefers an explicit `fieldId` attribute when present; only when that attribute is absent does it fall back to the base identity represented by a twin pair such as `SignOfSenderStart†SignOfSenderEnd` or `SignOfSignerStart0†SignOfSignerEnd0`. This is a diagnostic matching rule, not proof that the XML attribute and native `IXMLFieldType.Id` are identical. It deliberately does not pair signData segments or select Writer graphic objects. The open diagnostic exposes this inventory under `image_asset_metadata.sign_text_fields`; `word_writer_evidence.fields[*].explicit_field_id` also reports an explicit `fieldId` attribute when present. Neither report includes caption text. The Python bridge workflow now runs the pytest-style local-diagnostics suite separately (17 tests), in addition to the 535 unittest cases.

**Remaining gate:** resolve how the per-field `ImgFieldsList` path list is grouped against the `signText` occurrences, then prove how the resulting Word field result or cached graphic maps to the imported Writer field/anchor. `TDocumentCProperty.Index` is not a Writer graphic index and must not be used as one. Keep automatic graphic mutation disabled until that join is fixture-backed.


## 2026-12-26 — per-field signText count gate and bounded picture-API search

The diagnostic now reports `sign_text_reconciliation` for every signText field and each matching WordConfig image-field index. It compares the nested occurrence count with a candidate path count:
- direct image-field payload: one candidate path when non-empty;
- external image parameter: decoded segment count when decoding succeeds;
- invalid or unavailable payload: count unavailable.

Statuses are `count_match_candidate`, `count_mismatch`, `unavailable`, and `unmatched`. This is only the native count-gate check; it does not assign individual segment indices to fields, and the privacy metadata explicitly records `sign_text_segment_pairing_inferred=false`.

The completed trace run `51905762732` (artifact `17896075332`) also searched the Word inline-picture API surface. It found the `Get_InlineShapes` getter (`0x0042CA50`) but no direct callers in the scanned modules and no `InlineShapes.AddPicture` call. Combined with the confirmed fallback `TStringList.Text → Field.Result.Range.Set_Text` path, this supports a Word field-result/refresh mechanism rather than direct picture-object insertion in the traced code. This remains a bounded finding: it does not rule out Word's own later field rendering or a component outside the scanned modules.

Latest relevant tests: 535 Python unittest cases and 18 local-diagnostics pytest cases pass. The count reconciliation is diagnostic-only; the Writer mutation gate remains closed pending a same-document fixture that proves both field-to-image targets.


## 2026-12-26 — correct XML interface accessor crosswalk

The latest trace artifact exposed a naming error in the earlier helper scan: addresses in the `0x0044B4xx–0x0044B6xx` range are mostly short import thunks into `xmlrtl230.bpl`, not standalone WordConfig field-property getters. Their actual XML DOM targets include `TXMLNode.GetAttribute`, `GetChildNodes`, `GetChildValue`, `GetCollection`, `GetHasChildNodes`, `GetIsTextElement`, `GetLocalName`, `GetNamespaceURI`, `GetNodeName`, `GetNodeType`, `GetNodeValue`, `GetOwnerDocument`, `GetParentNode`, `GetPrefix`, `GetReadOnly`, `GetText`, plus setters and namespace helpers. The new workflow names these artifacts `xml-dom-thunk-*` so they cannot be mistaken for the typed field accessors.

The `IXMLFieldType` interface VTable for the WordConfigRequestXML implementation (`TXMLFieldType`, VTable `0x00475084`) has its typed property methods after the inherited XML-node interface methods. The interface-byte offsets map as follows:

| VTable offset | Concrete TD32 target | Observed body shape |
| --- | --- | --- |
| `+0xAC` | `Set_Id` (`0x004784B8`) | attribute-node/value extraction for `id` |
| `+0xB0` | `Set_Mimetype` (`0x004785E8`) | attribute-node/value extraction for `mimetype` |
| `+0xB4` | `Set_Encryption` (`0x00478730`) | attribute-node/value extraction for `encryption` |
| `+0xB8` | `Set_Separator` (`0x00478880`) | attribute-node/value extraction for `separator` |
| `+0xBC` | `Set_Concator` (`0x004789C8`) | attribute-node/value extraction for `concator` |
| `+0xC0` | `Set_ParamId` (`0x00478B10`) | attribute-node/value extraction for `paramId` |
| `+0xC4` | `Set_IsNew` (`0x00478C50`) | attribute-node/value extraction for `IsNew` |
| `+0xC8` | `Get_Mimetype` (`0x00478568`) | calls `TXMLNode.SetAttribute` with literal `id` |
| `+0xCC` | `Get_Encryption` (`0x004786A4`) | calls `TXMLNode.SetAttribute` with literal `mimetype` |
| `+0xD0` | `Get_Separator` (`0x004787F0`) | calls `TXMLNode.SetAttribute` with literal `encryption` |
| `+0xD4` | `Get_Concator` (`0x0047893C`) | calls `TXMLNode.SetAttribute` with literal `separator` |
| `+0xD8` | `Get_ParamId` (`0x00478A84`) | calls `TXMLNode.SetAttribute` with literal `concator` |
| `+0xDC` | `Get_IsNew` (`0x00478BC8`) | calls `TXMLNode.SetAttribute` with literal `paramId` |
| `+0xE0` | `0x00478D04` | not yet traced |

The TD32 procedure labels are not reliable semantic names for this interface mapping: the read-like attribute-node/value extraction group is named `Set_*`, while the setter-shaped `TXMLNode.SetAttribute` group is named `Get_*`. The standalone `Get_Id=0x00478444` body is not a direct target in this interface VTable. The separate WordRequestXML unit has a parallel `TXMLFieldType` implementation for Id, Mimetype, Encryption, Separator and Concator, with distinct addresses. The workflow now traces the actual getter/setter bodies and callers in both units.

Important distinction: `GetXmlFieldInfo`'s observed calls at interface offsets `+0x1C`, `+0x28`, and `+0x88` are inherited XML-node operations (`GetCollection`, `GetHasChildNodes`, and `HasAttribute`), not `IXMLFieldType.Get_Id` or the image payload accessors. The typed-property trace must therefore follow the call sites in the correct caller (including `LoadDocument`) rather than infer that `GetXmlFieldInfo` invokes every property getter.

This closes the interface-name mapping, not yet the payload-to-Writer mapping. The `signText`/image-field reconciliation remains count-only; it still does not identify which signData segment belongs to which signer or which Writer graphic is the target. No automatic Writer graphic mutation is authorized by this finding.

## Final accessor-map correction — concrete slot targets versus TD32 names (2026-12-26)

The complete interface-table artifact (workflow run `51907952078`,
artifact `17895709492`) supersedes the earlier alternating getter/setter
offset table. In particular, the first seven typed slots `+0xAC` through
`+0xC4` point to TD32-labelled `Set_*` methods whose bodies follow the
read-like XML attribute-node/value extraction path. The next six slots
`+0xC8` through `+0xDC` point to TD32-labelled `Get_*` methods whose
bodies call XMLRTL `TXMLNode.SetAttribute` with shifted attribute-name
literals. Slot `+0xE0` points to `0x00478D04`, now added to the trace
workflow but not yet resolved. The standalone `Get_Id` procedure at
`0x00478444` is not a direct target in this interface VTable.

Do not use the former table that described `+0xAC` as `Get_Id`,
`+0xB0` as `Set_Id`, or subsequent alternating getter/setter slots.
The concrete targets and observed body shapes are documented in the
crosswalk section above. No parser semantics or image-to-signer mapping
has been changed.


## Signer identity boundary correction — technical image markers are not signer slots (2026-12-26)

The Linux metadata catalog previously classified
`SignOfSignerStartN†SignOfSignerEndN` as an indexed `signature_image`
signer family and populated `SignerMetadataSlot.signature_image_field_index`
from the numeric suffix. That was too strong: the suffix and marker names
are technical Word field identifiers and do not prove signer identity.

The implementation now:

- Groups only the six textual signer metadata families
  (`LetterSignerDepN`, `LetterSignerPerN`, `LetterSignerUnitN`,
  `LetterSignerIndexUnitN`, `SignNumberOfSignerN`, and
  `BehalfNameOfSignerN`) into indexed signer metadata slots.
- Excludes `SignOfSignerStartN†SignOfSignerEndN` from signer-slot parsing.
  Such IDs remain attached to their `WordImageAsset` as technical
  `start_field_id`/`end_field_id` metadata for structural diagnostics only.
- Retains `SignerMetadataSlot.signature_image_field_index` for API
  compatibility, but it is always `None`; it must not be used to connect an
  image to a signer.
- Keeps `signText` reconciliation count-only. It still does not establish a
  one-to-one pairing or identity without a same-document native
  `fieldId`/`signText` and Word/Writer anchor crosswalk.

Focused regression tests now assert that technical twin markers are not
returned by `parse_indexed_signer_field`, are not counted as indexed signer
metadata, and never populate `signature_image_field_index`. The dedicated
test workflow `.github/workflows/signature-image-contract-tests.yml` runs
these contract tests without building a Debian package, offline installer,
or release artifact.

No automatic Writer graphic mutation is enabled by this change.


## LoadDocument interface-object distinction — same slot, different interface (2026-12-26)

The earlier callsite inventory listed `LoadDocument` displacements
`+0xAC`, `+0xC4`, and `+0xC0` together. They must not be interpreted
as one `IXMLFieldType` vtable:

- At `0x004B7963`, `LoadDocument` calls `+0xAC` through the interface
  stored at `TWordViwer+0x40`. The interface-table crosswalk identifies this
  object as the `IXMLFieldsType` collection; its `+0xAC` target is
  XMLRTL `TXMLNodeCollection.GetCount` (`0x0044B648`).
- At `0x004B79A4`, the same collection interface is called through
  `+0xC4`, whose `IXMLFieldsType` table target is `0x004783DC`.
  This is a collection-side method, not the `IXMLFieldType` property slot
  at `+0xC4`.
- At `0x004B79AF`, the code calls `+0xAC` on the retrieved field-item
  interface. In the `IXMLFieldType` table, `+0xAC` targets the
  TD32-labelled `Set_Id` procedure `0x004784B8`, whose body follows the
  XML attribute-node/value extraction path for `id`.
- At `0x004B79E0`, the code calls `+0xC0` on a field-item interface;
  for `IXMLFieldType`, this reaches the TD32-labelled `Set_ParamId`
  procedure `0x00478B10`, whose body follows the attribute-node/value
  extraction path for `paramId`.

Therefore a displacement is meaningful only after identifying the concrete
interface pointer at that callsite. The next trace workflow now captures the
full `LoadDocument` body and callers, plus full procedure traces for
`0x00478338`, `0x004783DC`, and `0x00478444`, to verify the collection
side and its transitions into individual field interfaces. No field mapping
or Writer mutation is inferred from slot numbers alone.


## Addendum — separate WordRequest collection dispatch (2026-12-26)

The completed trace distinguishes the collection used by `LoadDocument` from the receiver used later in `GetCaptionItemFont`. At `0x004C1D6F`, `0x004C1D9A`, and `0x004C1DEC`, the receiver is loaded from `[ESI+0x40]`; the interface table identifies the relevant candidate as WordRequestXML `IXMLFieldsType` (VTable `0x00617360`, interface offset `0x70`). It is not the WordConfigRequestXML collection VTable `0x00474CBC`. Therefore the WordConfig meanings for collection slots `+0xC0` / `+0xC4` (Insert / Add) must not be copied onto these WordRequest call sites. The WordRequest `+0xC0` implementation is queued for a dedicated body/caller trace; until then the returned objects and subsequent item-property calls remain interface-qualified, not semantically inferred.

The same trace resolves WordConfig collection methods used by `LoadDocument`: collection `+0xAC` = GetCount, `+0xB0` = GetNode, `+0xC0` = Insert, `+0xC4` = Add, and `+0xC8` = collection-side Get_Id wrapper. This does not alter the rule that image-to-signer identity requires exact same-document metadata and anchor evidence.


## Addendum — caption-item consumer separation (2026-12-26)

The successful trace artifact identifies `GetCaptionItems` at `0x004C2B20` and its two direct callers: `ResizeBitmapCanvas` (`0x004C4AED`) and `ProcessWords` (`0x004C54B9`). This is the caption-item/dynamic-array path used by image-caption processing. It is not a direct payload-to-graphic association routine and is not called directly by `AddImagesToDoc`.

`AddImagesToDoc` (`0x004C0410`) calls `GetCaptionItemFont` (`0x004C19C0`) at `0x004C048C` after obtaining a Word field through its WordXP `Fields` collection. Keep these paths distinct: caption item parsing, caption/font rendering, Word field lookup, and signData payload staging are related stages, but none alone proves which of the two inline signature images belongs to which signer.


## Addendum — two-signer cached-image fixture exposed Writer enumeration reordering (2026-12-26)

A real LibreOffice UNO fixture now imports two nested `INCLUDEPICTURE` fields, each containing its own `DOCPROPERTY SignOfSignerEndN` result and cached inline image. It exposed a concrete ordering trap in the previous diagnostic pairing: UNO `getTextFields()` enumerated the four custom fields as Start0, End1, Start1, End0 (indices 0, 1, 2, 3), while their document anchor offsets retained the correct text positions. Pairing start/end occurrences by enumeration index therefore found only one of the two graphic candidates and marked the other twin range reversed.

The mapping inventory has been corrected to pair start/end occurrences by measured `anchor_start_offset`, never by Writer enumeration index. If any required offset is unavailable, the range is now `offsets_unavailable` and no occurrence pair is emitted. A synthetic regression case preserves the out-of-order enumeration shape; the new UNO fixture checks that both technical twin ranges resolve to two distinct cached Writer graphics by exact result-end anchor offsets.

This establishes only a same-document technical field-range-to-cached-graphic crosswalk. It does **not** associate either `signData` segment with a field, infer signer identity, or authorize automatic graphic replacement. The production adapter continues to skip staged image mutation until the native segment-to-field contract is independently proven.
