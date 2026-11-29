# WordConfig and signData external-parameter closure — 2026-11-28

## Confirmed native contract

- EditWordDocument requires wordConfig and forwards wordConfig, wordBody, letterImages, and signData to TWordViwer.LoadDocument.
- wordBody is Base64 legacy Word data and must decode to a non-empty document on the successful load path.
- wordConfig is a Base64 XML document. The captured example has 180 fields: 40 base identifiers plus seven signer-field families across slots 0–19.
- The external image field is SignsStart†SignsEnd with paramId="signData". It is distinct from the indexed inline image fields SignOfSignerStartN†SignOfSignerEndN.
- The captured XML contains separator="&" and concater="\\n". A separate static trace found the native setter reads the spelling concator. Neither spelling is aliased in the Linux model.
- The native handler's dictionary helper normalizes absent letterImages and signData to empty strings. The captured PCAP's signData happens to be empty; that does not establish non-empty payload semantics.
- TWordViwer.LoadDocument passes signData into XML/interface operations around 0x004B7AEB–0x004B7B2F. The exact serializer, delimiter loop, decoder, image binding, and output relationship have not yet been proven.

## Implemented in this branch

- EditWordDocumentRequest keeps signData and other auxiliary parameters opaque, bounds their sizes, and excludes document bytes, the full WordConfig (including field values), signData, and auxiliary payloads from repr().
- resolve_external_parameter_bindings() associates every WordConfig paramId with the exact outer request parameter, preserving field order, repeated references, missing-versus-present-empty state, MIME type, encoding label, and raw separator / concater / concator attributes.
- The resolver reads the WordConfig structure without decoding unrelated field values. Size accounting counts each distinct outer parameter once, even when multiple fields reference it.
- Raw parameter values are never copied into diagnostics or dataclass representations.
- The resolver intentionally performs no Base64/URL decoding, splitting, joining, or Writer mutation. This is a safe binding layer, not a claim that signData processing is complete.

## Remaining evidence required for full signData parity

1. A non-empty sanitized Windows signData request paired with its matching wordConfig and letterImages value.
2. A trace of the complete native code from 0x004B7AEB through the XML/interface calls, including string lengths, allocation/copy operations, and any Base64/URL decoder entry points.
3. The exact concater versus concator resolution and whether separator divides records, parameters, or image payload segments.
4. A byte-level mapping from each decoded segment to SignsStart†SignsEnd and any signer image target.
5. A Windows-saved response document and a round-trip comparison against LibreOffice output.

Until these are available, the correct status is: WordConfig is parsed, catalogued and externally bound; inline images and signer slots are inventoried; external signData is resolved to its request parameter but remains opaque and unapplied. Do not advertise full signature parity.


## Native SignData storage and consumption — 2026-11-28

- The actual `TWordViwer` class has a private field `SignData` at instance offset `+0xF4`. The LoadDocument path stores the external request value in this field.
- Native string key `0x004C2718` decodes to ASCII `signData`.
- `TWordViwer.GetCaptionItemFont` at `0x004C1A18` compares a caption item's key against `signData`; on the matching branch it copies the `SignData` field into a local string for caption-item processing.
- This proves that the request's `signData` value is consumed by the native caption-item path. It does not reveal the payload's encoding or fully reconstruct the final rendered object; keep the resolver's payload opaque and bounded until a non-empty Windows fixture and output comparison are available.
- The field RTTI type reference is `0x0062EEBC` and remains unresolved. The native copy pattern is consistent with Delphi string assignment.
- No use of `SignData` was found in the current BeforeClose/BeforeSave callback traces.


## Native caption-image consumption — 2026-11-28

- `signData` is stored in `TWordViwer+0xF4`; the native string key `signData` is compared in `GetCaptionItemFont` (`0x004C19C0`).
- When a caption item has that key, the routine copies the external SignData value into the caption value and later calls `EmbedTextToImage` (`0x004C436C`) with a UnicodeString and a dynamic array of `TCaptionItem`.
- `GetCaptionItems` (`0x004C2B20`) parses the caption-item structure and maps multiple attributes into XML.
- This establishes a caption/image-rendering consumer for SignData. It does not establish how the base64 value is decoded or how the PNG/TIFF bytes are produced; do not decode/split the external payload by assumption.
- The WordConfig fixture's `mimetype=image/png` and `encryption=base64` remain the authoritative metadata for the external binding; the native caption path explains where it is consumed, not the exact byte-level transformation.


## Run 1 — ImageGear caption helper identity and call order (2026-11-28)

Evidence: workflow [46181285312](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181285312), artifact `emwat-closure-next-sign-data-caption` (artifact ID `15277284195`), input BPL SHA-256 recorded in the print/SignData crosswalk.

The new direct-call trace resolves four previously opaque helper addresses as ImageGear import thunks:

| VA | Resolved ImageGear API | Caller evidence |
|---|---|---|
| `0x004AFE88` | `IG_save_file` | sole direct caller `EmbedTextToImage` at `0x004C43C7` |
| `0x004AFF08` | `IG_image_resolution_set` | `EmbedTextToImage` at `0x004C43EE`; also used by `TGearImgProc.GearType` |
| `0x004AFEB8` | `IG_image_is_valid` | `EmbedTextToImage` at `0x004C44E0`, plus independent image-editor callsites |
| `0x004AFF10` | `IG_IP_color_promote` | `EmbedTextToImage` at `0x004C44D7` |

The target procedures are six-byte import thunks (single indirect jump through their IAT slots), not locally implemented image algorithms. The caller scan independently corroborates the API labels and shows these calls belong to the caption renderer.

### Confirmed EmbedTextToImage order

Within `EmbedTextToImage` (`0x004C436C–0x004C4653`):

1. It receives a UnicodeString and a dynamic array of `TCaptionItem`; initializes the output integer to zero.
2. It converts a caption value through helper calls and invokes `IG_save_file` at `0x004C43C7`. A nonzero result branches to cleanup; the success path continues.
3. It invokes `IG_image_resolution_set` at `0x004C43EE` with the caption-derived image parameters. The return value is then branched on values 2 and 4; those values select distinct unit-conversion constants before the output dimensions are normalized.
4. It calls `IG_IP_color_promote` at `0x004C44D7` with six stack arguments.
5. It calls `IG_image_is_valid` at `0x004C44E0`, then enters the XML/interface result-update path on the normal branch.

This establishes that the native SignData caption path uses ImageGear file saving, resolution metadata, colour promotion and image validity checks. It is more specific than the earlier generic description “image/rendering helpers”.

### What remains unproven

- The exact file path and file format passed to `IG_save_file`, including whether the value is a temporary image, a source image, or an intermediate output.
- The meaning and units of each `IG_image_resolution_set` argument and the two unit-conversion branches.
- The exact `IG_IP_color_promote` argument semantics and colour-space target.
- The XML node/attribute updated by the final interface call and how that output is associated with the signer field.
- The non-empty SignData payload decoder and its delimiter/concater semantics.

The current analysis workflow decoded the wrong addresses when initially sampling the caption XML strings (procedure entry/exception addresses rather than the immediate string pointers). Therefore no caption attribute names are inferred from that output. The next trace must decode the actual string references `0x004C2D68`, `0x004C2D84`, `0x004C2DA4`, and `0x004C2DC8` and validate them against the `GetCaptionItems` body.

**Implementation boundary:** keep the Python external payload opaque and bounded. Do not call ImageGear APIs or mutate Writer content based only on these static callsites; first recover the exact path, image format, metadata mapping, and a paired non-empty Windows fixture.


## Run 2 — caption XML style attributes resolved (2026-11-28)

The corrected caption-string extraction in parallel closure workflow run [46181620053](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181620053), SignData artifact `15277838475`, targeted the actual immediate string pointers used by `TWordViwer.GetCaptionItems` (`0x004C2B20–0x004C2DDF`). It recovered four exact UTF-16LE attribute names:

| String VA | XML attribute | Use in GetCaptionItems |
|---|---|---|
| `0x004C2D68` | `bold` | presence checked; value is read and applied to the caption item |
| `0x004C2D84` | `italic` | presence checked; value is read and applied to the caption item |
| `0x004C2DA4` | `underline` | presence checked; value is read and applied to the caption item |
| `0x004C2DC8` | `strikeout` | presence checked; value is read and applied to the caption item |

The native routine checks each attribute and only enters the corresponding style update branch when the attribute lookup returns a positive result. This closes the four style-attribute names, but not the complete caption schema: dimensions, units, alignment, font family/size, colour, image path and the final XML output association still require separate evidence. The earlier run's string extraction at procedure/exception addresses was invalid and is superseded by this corrected pointer-targeted result.

**Linux consequence:** these four names can be added to a parser/schema inventory and covered by fixture tests once a real caption XML fixture exists. Do not synthesize values or assume boolean lexical forms from the attribute names alone.


## SignData storage string type — exact RTL import (2026-11-28)

The corrected Delphi BPL import-table scan resolves the shared helper used by the SignData field assignment. IAT slot 0x0062ED30 belongs to rtl230.bpl and names @System@@LStrAsg (AnsiString assignment), not @UStrAsg.

In TWordViwer.LoadDocument, the call at 0x004B790A passes EAX = TWordViwer + 0xF4 and EDX = the source string to this helper. This proves the +0xF4 SignData storage field is assigned as an AnsiString long string. This is a type/assignment finding only: it does not decode the non-empty SignData payload, define its separator/concater semantics, or prove the image-rendering output parity. The previous note describing this field assignment as UnicodeString/@UStrAsg is superseded.


## SignData caption-key consumer cross-check (2026-11-28)

The body of TWordViwer.GetCaptionItemFont at 0x004C19C0 provides a direct consumer-side cross-check for the field type and role:

- At 0x004C1AF9–0x004C1B20 it obtains the caption item's name/value, compares it with the exact literal signData at 0x004C2718 through helper 0x004012D8, and branches on the comparison result.
- On the signData match branch, it copies TWordViwer + 0xF4 into the local text buffer via the RTL string helper path; on the other branch it obtains the caption item's own value through the XML/interface accessor.
- The same +0xF4 field is assigned by @System@@LStrAsg in LoadDocument (0x004B790A), so its use as the signData caption value is consistent with AnsiString storage.
- The resulting text then enters the caption text processing loop and is later passed through the EmbedTextToImage path. This confirms the consumer path, but not the SignData payload grammar, character encoding policy beyond AnsiString storage, or byte-level rendered output.

A follow-up analysis run adds direct traces for 0x004BFDB0, 0x004C17CC, and string helpers 0x004012D8/0x00401348. These should be inspected before implementing parsing or validation.


## SignData caption equality helper and processing-helper classification (2026-11-28)

The follow-up SignData artifact 15278552535 from run 46183519646 resolves helper 0x004012D8 to rtl230.bpl!@System@@LStrEqual. Thus the comparison at 0x004C1AF9–0x004C1B20 is exact Delphi AnsiString equality against the literal signData; it is not a UnicodeString or case-folded comparison.

The same artifact identifies:
- 0x004BFDB0 as TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString), a typed WordConfig field setter/converter. Its body branches on field-type identifiers and performs conversions; it is not yet a complete SignData payload decoder.
- 0x004C17CC as TCreateTiff.PrintWordDoc(UnicodeString), not a SignData parser. Its call from GetCaptionItemFont is a separate print/validation path that must be understood in its own context.
- 0x00401348 uses IAT slot 0x0062ECB4, but the exact import name is still unresolved. A package-import scan for that slot has been added.

The consumer-side finding remains: when the caption key equals signData, the code reads TWordViwer+0xF4 into the text-processing path. The grammar and serialization boundaries of the non-empty payload remain open.


## AnsiString-to-UnicodeString conversion resolved (2026-11-28)

The dedicated .idata scan for IAT slot 0x0062ECB4, in SignData artifact 15278886882 from run 46183775668, resolves 0x00401348 to rtl230.bpl!@System@@UStrFromLStr (UnicodeString destination, AnsiString source).

This closes the consumer conversion step:
- TWordViwer+0xF4 is stored/assigned as AnsiString through @LStrAsg.
- GetCaptionItemFont compares the caption key to signData through @LStrEqual.
- On a match, it calls @UStrFromLStr to convert the AnsiString SignData field into a UnicodeString local buffer before subsequent text processing and WordConfig-field operations.

Thus the storage type is AnsiString, while the downstream caption-processing buffer is UnicodeString. This is a confirmed conversion path, not a payload decoder. The SignData serialization grammar, separators/escaping, field order, and byte-for-byte image output remain unresolved.


## Unicode processing helpers in the SignData consumer path (2026-11-28)

The SignData helper trace artifact 15278678165 identifies several RTL helpers used by the consumer/WordConfig path:

- 0x00401260 → rtl230.bpl @System@@UStrLen (UnicodeString length).
- 0x00401388 → rtl230.bpl @System@@UStrCopy (UnicodeString substring).
- 0x00401390 → rtl230.bpl @System@@UStrDelete (UnicodeString deletion).
- 0x00401378 → rtl230.bpl @System@@UStrCatN (UnicodeString concatenation).
- 0x00403248 → rtl230.bpl SysUtils.CompareText(UnicodeString).
- 0x00403268 → rtl230.bpl SysUtils.Trim(UnicodeString).
- 0x00401350 → rtl230.bpl @System@@UStrFromWStr; 0x00401358 → @System@@WStrFromUStr.

The GetCaptionItemFont path converts SignData from AnsiString to UnicodeString, measures the result against a 0x400 length boundary, and uses UnicodeString copy/delete operations while calling TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString). This is evidence of segmented/field-oriented processing, but the delimiter, segment grammar, and field ordering are not yet identified. The CompareText/Trim calls belong to the typed field-conversion helper; they do not by themselves define the SignData grammar.

The helper 0x004012F8 and 0x00401488 are still unresolved. The next run adds owner-procedure traces for adjacent image/sign-data debug strings and the WordConfig field type literals.


## WordConfig field encoding dispatch — URL-encoded and Base64 branches (2026-11-28)

The full SetFieldValue body at 0x004BFDB0 now proves that TXmlWordConfigField carries an encoding selector and the setter dispatches on two exact values:

- urlencoded at 0x004BFEE8: the input UnicodeString is passed to helper 0x00455314 (decoder path), its output is converted back into UnicodeString via @UStrFromLStr, trimmed, and then converted/assigned into the field's destination type.
- base64 at 0x004BFF0C: the input UnicodeString is converted to WideString via @WStrFromUStr, passed through helper 0x00455108, then through helper 0x004735D0, and converted back to UnicodeString via @UStrFromLStr.
- Any other encoding follows the plain Trim path.

This is direct evidence that WordConfig field values can be encoded per field and decoded by SetFieldValue. The exact helper identities for 0x00455314, 0x00455108 and 0x004735D0, plus the full field-name/index mapping in GetXmlFieldInfo/GetDocFieldIndex, are being traced. Do not infer that every SignData segment uses either encoding until the corresponding TXmlWordConfigField metadata is tied to that segment.


## SignData segmentation algorithm — dynamic delimiter and per-field decode (2026-11-28)

The complete GetCaptionItemFont body at 0x004C19C0 now exposes the segmentation loop:

1. It selects the SignData AnsiString only when the caption key equals signData, then converts it to a UnicodeString buffer with @UStrFromLStr.
2. It obtains a delimiter string through an interface property call at vtable offset +0xB8 and searches the current buffer with helper 0x00401398 (call shape is delimiter, buffer, start index 1).
3. It obtains the current TXmlWordConfigField descriptor through an interface property call at offset +0xB4.
4. It copies the substring before the delimiter with @UStrCopy, passes that segment and the field descriptor to TWordViwer.SetFieldValue, then removes the consumed prefix with @UStrDelete.
5. It repeats until no delimiter remains, then sends the final remainder through SetFieldValue using the final field descriptor.

SetFieldValue applies the field's own encoding metadata: urlencoded or base64, otherwise plain Trim. Thus SignData is a sequence of ordered field values whose separator is obtained dynamically from XML/field metadata; it is not safe to hardcode a delimiter. Each segment is checked against a 0x400 length boundary before the PrintWordDoc path is used.

When SignData is empty, the same method logs "No sign data. but calling (FillImageField) for clearing image fields area completed." and calls the image-field clearing path. It also loads igLzw32s.Dll in the non-empty image-processing path.

The exact delimiter value, field order/index mapping, and helper identity at 0x00401398 remain open. The new run traces GetXmlFieldInfo (0x004BFC18), GetDocFieldIndex (0x004C0550), and the 0x00401398 helper. No parser/runtime changes have been made.


## WordConfig field encoding branches — first body-level closure (2026-11-28)

Evidence: parallel closure run [46184635977](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46184635977), WordConfig artifact `emwat-closure-next-wordconfig-fields` (artifact ID `15279317150`).

The native `TWordViwer.SetFieldValue` routine at `0x004BFDB0` compares the field's encoding label against two exact strings:

- `urlencoded` at `0x004BFEE8`
- `base64` at `0x004BFF0C`

### urlencoded branch

- The branch calls `0x00455314`, whose TD32 symbol says `Emwatutils.UrlEncode`.
- The actual body does the reverse operation: it recognizes `%xx` sequences, converts the two following hexadecimal characters to a byte, changes `+` to a space, and copies other bytes unchanged. Its observed behavior is URL decoding, so the body semantics override the misleading `UrlEncode` symbol name.
- The result is converted from AnsiString to UnicodeString through `rtl230.bpl!@System@@UStrFromLStr` (thunk `0x00401348`), passed through UnicodeString trimming, and then stored in the field.

This is a confirmed URL-decoding path for WordConfig field values. It does not establish that every field uses this encoding; the native branch is conditional on the field's encoding metadata.

### base64 branch — still open

- The branch first calls `0x00455108`, identified by TD32 as `Emwatutils.StringToWideString`.
- It then calls the wrapper at `0x004735D0`, whose TD32 symbol is `Base64.CalcEncodedSize`; that wrapper delegates to `0x004738CC`.
- The resulting value is converted to UnicodeString via `@UStrFromLStr` before being stored. The helper at `0x004738CC` has not yet been traced, so the exact Base64 operation, input/output type, and whether this path decodes the payload are not claimed.

### Single- and multi-value WordConfig path

- `TWordViwer.GetDocFieldIndex` at `0x004C0550` calls `SetFieldValue` for the single-value path and inside a separate multi-value loop.
- The associated diagnostic strings decode to `(single) value of field readed from xml.` and `(multi) values of field extracted from xml.`.
- The multi-value path searches and slices the field value using RTL helper thunks around `0x00401388`, `0x00401390`, and `0x00401398`. Their exact semantics and the field-specific separator contract are the next trace target; do not assume that the fixture's `separator="&"` or `concater="\\n"` applies identically to every field family.

**Implementation boundary:** the Linux resolver should continue preserving raw `encoding`, `separator`, `concater`, and `concator` metadata. URL decoding can be implemented only behind the proven per-field `urlencoded` condition and with regression fixtures. Do not implement Base64 decoding or apply it to external SignData until `0x004738CC` and a non-empty Windows SignData fixture are resolved.


## URL decoder body confirmed; Base64 chain still unresolved (2026-11-28)

Artifact 15278688748 shows that helper 0x00455314 is labelled UrlEncode in TD32, but its body performs URL decoding: it scans for percent escapes, converts the two following hexadecimal digits into a byte, and maps '+' to a space. In the urlencoded branch of SetFieldValue, this is the actual decode operation despite the stale/misleading method label.

The base64 branch must not yet be described as decoded by 0x004735D0. The body at 0x004735D0 is only a short call into 0x004738CC (TD32-labelled Base64.Finalization), while 0x00455108 is TD32-labelled StringToWideString and uses a Windows string-conversion path. Separate Base64Decode symbols exist at 0x00473644, 0x00473828 and 0x0047387C, but the current callsite trace has not linked them to SetFieldValue. A new run traces these functions plus 0x004551FC and 0x00402908 to close the actual data path.


## WordConfig conversion helpers and multi-value splitting resolved (2026-11-28)

Follow-up evidence: WordConfig artifact `emwat-closure-next-wordconfig-fields` from run [46184807838](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46184807838), artifact ID `15279396896`.

- The helper calls in the multi-value path are now identified by exact RTL imports: `0x00401398` → `@System@Pos`, `0x00401388` → `@System@@UStrCopy`, and `0x00401390` → `@System@@UStrDelete`.
- `GetDocFieldIndex` uses these operations in a repeated search/copy/delete loop and calls `SetFieldValue` for each extracted piece. This proves that the native multi-value path splits a UnicodeString using a delimiter string. The exact XML attribute supplying that delimiter and the per-field separator semantics remain to be mapped; preserve the raw separator metadata.
- The encoding helper inventory identifies separate Base64 routines in `WordConfigRequestXML`: Base64Decode symbols at `0x004735C4`, `0x00473644`, `0x00473828`, and `0x0047387C`; Base64Encode symbols at `0x00473608`, `0x00473700`, and `0x004737E4`; plus size helpers at `0x004735D0` and `0x004735DC`.
- Crucially, the current `SetFieldValue` Base64 branch directly calls `0x004735D0` (TD32-labelled `CalcEncodedSize`), not one of the Base64Decode-labelled entry points. That wrapper delegates to `0x004738CC`, whose body/symbol relationship is still under review. Therefore the presence of Base64Decode routines in the module does not prove that the `SetFieldValue` branch decodes the incoming field, and no Base64 behavior is implemented or claimed yet.

The next analysis run traces the complete Base64 helper family and callers before deciding whether the `base64` branch is decoding, size calculation, finalization, or a different operation. The external SignData payload remains opaque until this is resolved against a non-empty Windows fixture.


## WordConfig field map / GAM f-array behavior (2026-11-28)

The WordConfig field-map lane recovered the key string literals used by GetDocFieldIndex at 0x004C0550:

- "f-Array fields count: " and "f-array being Updated." show that the routine builds/updates an f-array of document fields.
- Regex literal: ^sign.*end[0-2]?[0-9]?$ — used to recognize a signature-related field-name family.
- "SignsArea" is a separate named field/area in the mapping path.
- It logs single-value versus multi-value XML extraction, and tracks field index, XML index, twin status and twin field name.
- It can skip fields by business rules, repeated processing, or exceptions; a missing twin field triggers an abort path.
- A separate abort string reports that the GAM document is protected with an invalid password.

GetXmlFieldInfo at 0x004BFC18 is a dictionary/list lookup by UnicodeString key and returns field index plus field metadata. GetDocFieldIndex iterates the f-array and calls GetXmlFieldInfo for each field, so the SignData delimiter/encoding/field destination are selected from this field map, not from a hard-coded parser table.

This gives the structural map, but the actual field names, XML indices, twin relationships and per-field encoding values still depend on the real GAM/XML fixture. No runtime decoder was added.


## Base64 branch confirmed as a decoder (2026-11-28)

Evidence: WordConfig artifact from parallel closure run [46185061966](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46185061966), artifact ID `15279481238`.

The previously open Base64 branch is now closed at the helper-body level:

1. `SetFieldValue` compares its encoding argument with the literal `base64` and calls `0x00455108` (`Emwatutils.StringToWideString`) before the Base64 helper chain.
2. It calls `0x004735D0`. Although TD32 labels this `Base64.CalcEncodedSize`, the body is a forwarding stub to `0x004738CC`.
3. The body at `0x004738CC` computes the decoded output length through `0x00473608` and then calls `0x00473700` to transform Base64 alphabet symbols into output bytes.
4. The body at `0x00473608` calculates decoded length as groups of four Base64 characters converted to three bytes, subtracting one or two bytes for trailing `=` padding.
5. The body at `0x00473700` performs the actual decode: it maps input characters through the Base64 lookup table, reconstructs bytes, and writes them to the output buffer. Its TD32 `Base64Encode` label is therefore stale/misleading.
6. After the decoder returns, `SetFieldValue` calls `rtl230.bpl!@System@@UStrFromLStr` to convert the resulting AnsiString into the field's UnicodeString value.

This is body-confirmed Base64 decoding in the native WordConfig field-conversion path. Several TD32 labels in the Base64 unit are inconsistent with the code bodies; use the arithmetic and lookup-table behavior, not the names, as the evidence.

**Remaining SignData boundary:** this proves the native `base64` conversion branch exists and is called by `SetFieldValue`; it does not yet prove that the external request parameter `signData` is passed through this exact field conversion, nor that arbitrary binary PNG bytes survive the AnsiString-to-UnicodeString conversion unchanged. The captured SignData field's `mimetype=image/png` and `encryption=base64` metadata make this the leading candidate path, but a paired non-empty Windows request and resulting caption/image output are still required before claiming SignData parity or changing the Linux payload handling.

## URL decode helper cross-check

The helper at `0x004551FC`, despite its TD32 name `UrlDecode`, parses hexadecimal digits into a numeric byte value; `0x00455314` calls it while processing `%xx` sequences. Together with the explicit plus-to-space branch, this independently confirms that the `urlencoded` conversion path is URL decoding, not encoding.


## Base64 branch direction — corrected pending body-level confirmation (2026-11-28)

The SetFieldValue base64 branch calls 0x004735D0. Its TD32 label is CalcEncodedSize, and its body calls 0x004738CC (TD32 label Base64.Finalization). The 0x004738CC body in turn calls 0x00473608 and 0x00473700, whose TD32 labels are Base64Encode. Therefore it is not yet justified to call this branch a Base64 decoder. It may be an encode/transform path; the exact direction depends on the bodies of 0x00473608 and 0x00473700 and the parameter flow through 0x004738CC.

The separate Base64Decode wrappers at 0x004735C4/0x00473828/0x0047387C are not the direct targets called by SetFieldValue. A new run traces the size/encode helpers to determine whether the branch encodes, decodes, or performs a more complex transform. Keep the branch classified as "base64 transform, direction unresolved" until that is proven.


## Final body-level resolution: SetFieldValue Base64 branch decodes (2026-11-28)

This section supersedes the preceding note “Base64 branch direction — corrected pending body-level confirmation”. The previous uncertainty was based on misleading TD32 labels; the full instruction bodies resolve the direction.

Evidence: artifact `emwat-wordconfig-base64-family` from parallel closure run [46185061966](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46185061966), artifact ID `15279481238`.

- `SetFieldValue` calls `0x004735D0`; this is a forwarding stub to `0x004738CC`.
- `0x004738CC` obtains the source length and pointer, calls `0x00473608` to size the decoded output, allocates that output, then calls `0x00473700` with the source and destination buffers.
- `0x00473608` requires the input length to be divisible by four and computes `(length / 4) * 3`, subtracting two bytes for a trailing `==` or one byte for a trailing `=`. This is the Base64 decoded-byte length formula, not the encoded-length formula.
- `0x00473700` reads four input characters per iteration, maps each through a lookup table at `0x00627F98`, combines the six-bit values, and writes up to three output bytes. It explicitly handles `=` padding. The body is a Base64 decoder despite its TD32 `Base64Encode` label.
- The caller then converts the resulting AnsiString to UnicodeString through `@System@@UStrFromLStr` at thunk `0x00401348`.

Therefore the native WordConfig `base64` branch is confirmed to decode Base64. The table-window capture and RTL buffer-helper mapping are added to the next analysis run to independently verify the lookup-table and string-buffer contracts.

**Still not closed:** this proves the generic WordConfig field conversion. It does not prove that the separately supplied outer request parameter `signData` traverses this same branch for the `SignsStart†SignsEnd` field, nor that arbitrary decoded PNG bytes remain byte-identical after the AnsiString-to-UnicodeString conversion. Keep the Linux external SignData payload opaque until the field-map association and a paired non-empty Windows request/output are verified.


## Base64 direction independently confirmed by lookup tables (2026-11-28)

Evidence: WordConfig artifact from run [46185462727](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46185462727), artifact ID `15279248868`.

The PE data window independently confirms the decoder interpretation:

- The table at `0x00627F58` contains the forward Base64 alphabet `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/`.
- The table used by `0x00473700` at `0x00627F98` is the reverse lookup: invalid characters map to `0xFF`, `A–Z` map to 0–25, `a–z` to 26–51, `0–9` to 52–61, `+` to 62 and `/` to 63.
- `0x00473700` indexes that reverse table using the four input characters, combines the six-bit values, and writes one to three decoded bytes while honoring `=` padding.
- `0x00473608` calculates the exact decoded byte count from the input's four-character groups and trailing padding. This matches the output buffer length allocated by `0x004738CC` before it calls `0x00473700`.

This independent data-table evidence closes the direction question: the generic WordConfig `base64` branch decodes, not encodes. Earlier notes classifying its direction as unresolved are superseded by this code-and-table cross-check.

The remaining work is to resolve the four RTL buffer helpers used around this decoder (`0x00401270`, `0x00401288`, `0x004012E0`, `0x004012F0`) and then prove whether the external `signData` parameter is passed through this exact field-conversion path. The decoded output's AnsiString-to-UnicodeString conversion still prevents any claim of byte-identical PNG preservation without a paired Windows fixture.


## TCaptionItem vtable behind the dynamic SignData metadata (2026-11-28)

A symbol cross-check distinguishes two similarly named routines:
- 0x004BCA88 is the large TWordViwer.GetXmlFieldInfo routine returning IXMLFieldType (12,688 bytes).
- 0x004BFC18 is a separate small dictionary lookup returning TXmlWordConfigField (285 bytes).

The GetCaptionItemFont receives a 32-byte TCaptionItem record. It dereferences the record's first field as an interface pointer and calls that interface's vtable slots +0xB8 and +0xB4 for the dynamic delimiter and per-segment metadata/encoding. The exact interface type behind that field is still being mapped; TXMLFieldType exposes candidate Encryption/Concator getters. The +0xB8 result is converted from AnsiString to UnicodeString and passed as the search token to System.Pos (0x00401398); this is the dynamic delimiter. The +0xB4 call returns per-segment metadata/output information and the encoding value used by SetFieldValue. Exact TCaptionItem property names behind these two slots are still unresolved; do not rename them to separator/concater/concator until the getter mapping is proven.

The empty-SignData diagnostic mentions FillImageField. Its TD32 method address is 0x004BC30C; 0x004BCA88 is GetXmlFieldInfo, not FillImageField. A new trace includes both routines and scans IXMLFieldType interface calls to map the getters and empty-data clearing path.


## Empty-SignData / FillImageField attribution correction (2026-11-28)

Correction to the earlier wording: the empty-data branch inside GetCaptionItemFont (0x004C19C0) calls GetXmlFieldInfo at 0x004BCA88 and returns; the trace does not show a direct call to FillImageField from this branch. The string "No sign data. but calling (FillImageField) for clearing image fields area completed." is located in an adjacent image-processing routine, not within the GetCaptionItemFont procedure body. The actual FillImageField method is 0x004BC30C. Its caller chain is being traced separately; do not attribute that log or the clearing action to GetCaptionItemFont until the direct/indirect call path is proven.


## Outer SignData is split and decoded per caption-item metadata (2026-11-28)

Evidence: SignData artifact `emwat-closure-next-sign-data-caption` from run [46185267792](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46185267792), artifact ID `15279546265`.

The previously open link between the external `signData` parameter and `SetFieldValue` is now present in the body-level call chain:

1. `TWordViwer.GetCaptionItemFont` at `0x004C19C0` compares the caption item's key with the literal `signData`. On that match, it loads the external value from `TWordViwer+0xF4`.
2. It obtains a delimiter string through the caption-item interface accessor at vtable offset `+0xB8`. That string is passed to RTL `Pos` (`0x00401398`) to find boundaries in the external SignData value.
3. For each delimited piece, it uses RTL `UStrCopy` (`0x00401388`) to extract the piece, obtains a second string through the caption-item accessor at `+0xB4`, and passes both to `TWordViwer.SetFieldValue` (`0x004BFDB0`). The `+0xB4` string is the encoding selector because `SetFieldValue` compares it with `urlencoded` and `base64`.
4. It removes the processed prefix and delimiter with RTL `UStrDelete` (`0x00401390`) and repeats. When no delimiter remains, it processes the final tail through the same `+0xB4` encoding path.
5. `GetCaptionItemFont` is called by `TWordViwer.AddImagesToDoc` at `0x004C048C`; it calls `TWordViwer.EmbedTextToImage` at `0x004C2186` with the resulting UnicodeString and caption-item array.

This establishes the native SignData grammar at the control-flow level: **one external SignData string → split by the caption item's delimiter → decode each segment according to that caption item's encoding selector → pass the resulting value into the image/caption processing path.** The Base64 decoder and URL decoder identified above are therefore directly reachable from the external SignData consumer, not merely from an unrelated WordConfig field path.

The two interface accessor offsets are identified by use (delimiter at `+0xB8`, encoding selector at `+0xB4`); their exact XML property names and the per-segment field ordering still need the live fixture/crosswalk. The current capture's `separator` and `encryption` attributes are candidate mappings, not yet asserted as the only source for every caption item.

### Image handoff boundary

`EmbedTextToImage` converts its UnicodeString argument through a WideString/AnsiString path, obtains a PChar, and passes it to the Gear import thunk at `0x004AFE88` before image-resolution, color-promotion, validity, and subsequent image operations. The thunk is TD32-labelled `IG_save_file`, but the BPL import table resolves its IAT slot to `GEAR32PD.DLL!IG_load_file`. The decoded segment is therefore consumed as an image filename/path, not as raw PNG bytes.

This closes the parser control flow, but not byte-for-byte image equivalence. No runtime SignData implementation was changed in this step.


## FillImageField direct caller established (2026-11-28)

The WordConfig artifact 15279881376 confirms FillImageField at 0x004BC30C has two direct callsites, both inside FillTextField: 0x004BC9CB and 0x004BCA10. FillTextField therefore dispatches to image-field handling under two branches. This does not connect the separate "No sign data...FillImageField..." diagnostic to GetCaptionItemFont's empty SignData branch; that attribution remains open. The next run decodes the FillImageField field-name/type literals and traces FillTextField callers.


## TCaptionItem vtable attribution correction (2026-11-28)

Correction to the immediately preceding IXMLFieldType attribution: TD32 names GetCaptionItemFont (0x004C19C0) with a TCaptionItem parameter, and the +0xB4/+0xB8 indirect calls in that procedure dereference the TCaptionItem parameter's vtable. They are not proven IXMLFieldType getters. The dynamic delimiter is supplied by the interface pointer stored in the TCaptionItem record at +0xB8; +0xB4 supplies per-segment metadata/encoding. The exact interface type remains under crosswalk. Exact property names remain unresolved. GetXmlFieldInfo at 0x004BCA88 separately returns IXMLFieldType for the document field-map path and must not be conflated with the TCaptionItem parser interface. A new symbol search targets TCaptionItem/GetCaptionItemFont.


## Decoded SignData segment is consumed as an ImageGear filename (2026-11-28)

Evidence: SignData artifact `emwat-closure-next-sign-data-caption` from run [46186126168](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46186126168), artifact ID `15278829295`.

The remaining binary-versus-path ambiguity is now resolved for the `EmbedTextToImage` path:

- `GetCaptionItemFont` passes the per-segment decoded UnicodeString to `TWordViwer.EmbedTextToImage`.
- `EmbedTextToImage` converts that UnicodeString through a WideString/AnsiString path, obtains a PChar using `rtl230.bpl!@System@@LStrToPChar` (thunk `0x004012E0`), and passes the pointer to Gear thunk `0x004AFE88`.
- The BPL import crosswalk resolves IAT slot `0x00630D34` to `GEAR32PD.DLL!IG_load_file`. Thus the decoded string is consumed as an image filename/path by ImageGear, not passed as raw PNG bytes to the image loader.
- The subsequent calls in this body resolve exactly: thunk `0x004AFF08` → IAT `0x00630CF4` → `GEAR32PD.DLL!IG_image_resolution_get`; thunk `0x004AFF10` → IAT `0x00630CF0` → `IG_image_resolution_set`; thunk `0x004AFEB8` → IAT `0x00630D1C` → `IG_image_delete`. This body does not call `IG_IP_color_promote` or `IG_image_is_valid`; earlier labels for those calls were one-slot-shifted and are superseded by this import crosswalk.

This makes the generic native SignData flow:

`outer signData` → delimiter split → per-segment Base64/URL decode → UnicodeString → AnsiString/PChar → `IG_load_file(path)` → image processing.

**Linux implication:** the compatibility layer must resolve the decoded path to an available image file in its request-scoped storage. It must not treat the decoded value as the PNG byte array. The producer and lifetime of that Windows-side path (temporary file creation, upload/staging, cleanup, and whether the path is absolute or relative) are the next investigation target. Do not hard-code Windows path translation until the path producer and a real request fixture are traced.


## TXMLFieldType property getter / adjustor-thunk map (2026-11-28)

The WordResponseXML symbol table and procedure bodies identify these getter pairs:

| Property | Getter body | Interface adjustor thunk |
|---|---:|---:|
| Mimetype | 0x00478568 | 0x00474EF0 |
| Encryption | 0x004786A4 | 0x00474EF5 |
| Separator | 0x004787F0 | 0x00474EFD |
| Concator | 0x0047893C | 0x00474F05 |
| ParamId | 0x00478A84 | 0x00474F0D |
| IsNew | 0x00478BC8 | 0x00474F15 |

The Mimetype entry at 0x00474EF0 is a direct JMP; the remaining getter stubs at 0x00474EF5/0x00474EFD/0x00474F05/0x00474F0D/0x00474F15 first add -0x50 to EAX, then jump to their getter bodies. This is a concrete interface-adjustor pattern. Semantically, Get_Encryption is the likely source for the per-field urlencoded/base64 selector, and Get_Concator is the likely SignData delimiter getter. The parser's +0xB4/+0xB8 slots are consistent with Encryption/Concator respectively, but the actual interface table entries are still being scanned; do not call the slot mapping final until those entries are matched.


## SignData source field traced to LoadDocument argument (2026-11-28)

Evidence: SignData artifact `emwat-closure-next-sign-data-caption` from run [46186705122](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46186705122), artifact ID `15279353936`.

- The assignment to `TWordViwer+0xF4` is inside `TWordViwer.LoadDocument`, procedure range `0x004B7724–0x004B8A83`.
- At `0x004B7902–0x004B790A`, the routine computes `Self+0xF4`, loads the stack argument at `[EBP+0x10]`, and calls `rtl230.bpl!@System@@LStrAsg` through thunk `0x00401250`.
- This confirms that `TWordViwer+0xF4` is an AnsiString field populated directly from a stack argument of `LoadDocument`; it is not synthesized by `GetCaptionItemFont`.
- `GetCaptionItemFont` later reads this same field when the caption key is `signData`, completing the dataflow from a `LoadDocument` argument into the SignData split/decode path.

The exact source-level name/type of the stack argument at `[EBP+0x10]` and the caller that supplies it are still open. The next trace targets the `LoadDocument` entry and all callsites to identify the request-binding boundary and the producer of the decoded image filename.


## TXMLFieldType getter-label mismatch — body strings take precedence

The first body-level attribute strings contradict several TD32 getter labels:
- TD32 Get_Encryption at 0x004786A4 passes the literal at 0x0047871C, decoded as "mimetype".
- TD32 Get_Separator at 0x004787F0 passes 0x00478868, decoded as "encryption".
- TD32 Get_Concator at 0x0047893C passes 0x004789B4, decoded as "separator".

Therefore do not map interface slots from TD32 method names alone. The literal passed to the XML attribute accessor at 0x0044B4C0 is the current body-level evidence. The +0xB4/+0xB8 slot mapping is still open; +0xB4 plausibly returns the encryption selector, and +0xB8 plausibly returns the separator delimiter, but the interface table must confirm. The "concator" attribute may be read by a later getter (the 0x00478A84/0x00478BC8 bodies have not yet had their string literals decoded).

## WordConfig / SignData field and print-control update — 2026-11-29

The image-field path's confirmed discriminator is MIME type `image/*`; encoding branches include `base64` and `urlencoded`. The field metadata object exposes `mimetype`, `encryption`, `separator`, `concator`, `paramId`, and `isNew`. `FillImageField` writes decoded field content to either Word `CustomDocumentProperties` or the field result text area, then locks the field. The GEAR embed path applies caption text to the signature image.

Caption formatting literals are confirmed: Tahoma; bold/italic/underline/strikeout; horizontal left/center/right; vertical top/middle/bottom.

The separate print handler's content controls are `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps`. The selected-recipient path prefixes `رونوشت: ` before the text. This control path is separate from the WordConfig image metadata.

Still open: exact TCaptionItem interface slots/property ownership, caller-supplied LoadDocument stack string, decoded signature-image temporary-file producer/lifetime, and the actual literal values behind the OpenAsFree status/view-mode comparisons. The SignData workflow has been extended to dump these items; no runtime change is justified until its artifact is inspected.

## Internal connector argument contract — 2026-11-29

The `TScanDocument.PerformMethod` body at `0x005EE82C–0x005EEB47` now decodes the four dictionary keys and the direct `LoadDocument` call:
- `wordConfig`: required non-null receiver object; EAX/This for `LoadDocument`.
- `wordBody`: document-body string; EDX argument.
- `letterImages`: interface/object; ECX argument.
- `signData`: final stack string argument.

The call is `wordConfig.LoadDocument(wordBody, letterImages, signData)`. A null wordConfig raises the exact BPL text `Requset XML is not valid (wordConfig parameter is null)`. Missing/empty wordBody is normalized to an empty string; letterImages and signData are read as optional values. The caller performs CoInitialize/CoUninitialize around this call.

`LoadDocument` constructs a separate per-document context object through class reference `0x004B104C). It stores the `letterImages` interface at context offset `+0x40` and the `signData` string from `[EBP+0x10]` at context offset `+0xF4). This is not `TWordViwer+0xF4`; the context class identity is pending the VMT artifact. The object is then used by the WordConfig field dictionary and image-field pipeline.

The external Linux adapter remains a higher-level JSON layer: its `wordConfig` parameter is Base64 XML parsed by `parse_word_config`, while `letterImages` and `signData` are preserved as opaque external parameters and bound by `paramId`. Do not assume the JSON `wordConfig` string is byte-identical to the internal COM receiver object.

## OpenAsFree literal values — 2026-11-29

The two status/view-mode constants are decoded: `K_status="edit"`, `K_viewMode="free"`. Thus:
`OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode is empty)`.

