# Word fields and signature images — implementation workstream (2026-12-16)

## Current baseline

Reviewed against integration head `49818826cff1fc220a36afc6595ebef4af750a2e`.

- `parse_editword_request()` decodes `wordConfig` and `wordBody`, preserves outer parameters, and resolves exact `paramId` references.
- `inspect_word_assets()` inventories inline Base64 image fields and the 20 signer metadata slots. Empty fields remain empty; external image references remain separate metadata.
- `image_mapping.py` is read-only diagnostic candidate matching. It does not insert graphics and does not authorize an automatic mapping.
- `build_writer_graphic_updates()` and `apply_writer_graphic_updates()` support explicit target names transactionally, but the native field-to-Writer graphic crosswalk is not proven.
- The adapter intentionally leaves image and `signData` fields untouched.
- `letterImages` remains a separate opaque channel; its file-list/TIFF grammar is not established.

## Native signData contract

The decoded `signData` segment is image-payload data. Native
`GetCaptionItemFont` applies the configured `separator` and `encryption`
rules, then writes qualifying decoded payloads to temporary files through
`0x004C17CC`. The generated `.jpg`-suffixed path is later consumed by
`EmbedTextToImage` and `IG_load_file(path)`. The suffix does not establish
the encoded payload format. Linux now stages the accepted payloads in a
private office-session directory; native caption rasterization and the final
Writer graphic/anchor association remain unresolved.

## Safety boundary

The missing production-critical fact is the exact relation between each
native image input and its Writer destination. The current evidence does not
establish a general field-index-to-graphic-name mapping. Therefore no
automatic insertion/replacement is permitted.

- Do not infer signer identity from `signData` segment order, payload size,
  field index, image enumeration order or visual position.
- Do not treat empty image data as a delete instruction.
- A missing image must never cause another signer's image to be displayed.
- Never write raw image bytes or external parameters to diagnostics, logs,
  reprs or exception text.
- Read-only letters remain byte-preserving and must not be mutated.

## Implementation slices

### I1 — payload pipeline

- Preserve exact source field index, parameter ID, segment index, MIME type
  and payload size in value-free diagnostics.
- Decode configured `signData` segments and stage accepted image payloads in
  private request-scoped files, matching the native materialization boundary.
- Keep `letterImages` unresolved until its own grammar and real fixture are
  documented.
- Enforce per-image and aggregate size bounds for actual inline image bytes.
- Ensure duplicate references cannot multiply memory use or create ambiguous
  ownership.

### I2 — native-to-Writer anchor crosswalk

- Use paired Windows/Almas fixtures and native traces to identify exact target
  anchors.
- Distinguish general `SignsStart/SignsEnd` from indexed
  `SignOfSignerStartN/SignOfSignerEndN` fields.
- Verify zero, one and multiple signers, missing image payloads, and signer
  metadata without images.
- Record only evidence-backed mappings; ambiguous cases remain untouched.

### I3 — safe Writer application

- Apply only to existing, uniquely identified Writer graphic objects or
  verified text/field anchors.
- Validate all targets before the first mutation.
- Preserve frame/anchor geometry and rollback all prior changes on failure.
- Keep staged files inside the owning document session.
- Integrate with editable/read-only policy.

### I4 — text-field parity

- Complete exact destination mappings for registration date, registration
  number, letter ID, recipient and signer names.
- Preserve the distinct meaning and placement of letter number and letter ID.
- Apply date transformations only when the native runtime gate is proven.
- Verify RTL paragraph/run properties for recipient and signer names; do not
  insert line breaks or alter text content to mask layout defects.
- Refresh Writer fields only after verified updates.
- Do not treat Writer Input fields as durable Word targets; the observed
  DOCX roundtrip flattens them.

## Required fixtures and tests

- Windows-good and Linux-bad samples with source image presence and resulting
  Writer graphic inventory.
- Complete letter with two signer images.
- Letter with signer names but no image.
- Letter with one signer and no second signer.
- General `signData` and indexed signer image fields.
- A real `letterImages` list/TIFF fixture before implementing its decoder.
- Duplicate field IDs, duplicate target names, empty payload, unsupported
  MIME, malformed Base64, oversized image and aggregate-size overflow.
- Rollback test where the second graphic update fails.
- Read-only letter unchanged byte-for-byte.

## Release gate

Do not claim signature-image parity until the payload pipeline,
evidence-backed anchor crosswalk, Writer application, rollback behavior and
all required fixtures pass on Ubuntu 26.04 with the supplied Almas letters.
Do not invent a target map to make the visible symptom disappear.


## Writer image payload integrity gate — 2026-12-17

The image pipeline now validates the byte signature against the declared MIME
at both update-plan construction and immediately before UNO access. PNG,
JPEG/JPG, GIF, TIFF/TIF and BMP are accepted only when their leading signature
matches the declared type. Unsupported types and mismatches fail closed. The
entire batch is validated before the Writer graphic container is queried or
any object is mutated. This gate does not infer a field-to-graphic mapping and
does not interpret external signData path segments or letterImages.
Regression tests cover mismatched MIME and prove invalid data is rejected
before any UNO document access.


## Native signData and image-source boundary — 2026-12-17

This 2026-12-17 interpretation is superseded by the 2026-12-19 native
caller/helper trace. Each qualifying decoded signData segment is image-payload
data written by `0x004C17CC` to a generated `.jpg`-suffixed temporary file;
the generated path is then consumed by ImageGear `IG_load_file(path)`.
Linux now mirrors this bounded materialization step in a private office-session
directory. This still does not authorize Writer graphic insertion.

The separate `letterImages` route is a JSON/image-list and TIFF/print-worker
path. It must not be decoded using signData's Base64/urlencoded rules. The
native signature route also uses caption-item `signText`, caption geometry,
DPI-aware rasterization, JPEG output, and a field-aware Word field selection
path. None of these facts alone identifies the exact Writer graphic object
for either signer.

The explicit Writer graphic update primitive is now guarded by MIME/file
signature checks, validates the whole batch before UNO access, and retains
rollback. It still requires a separately proven target-name map. External
signData references are explicitly refused by the inline-image update
builder; empty external fields are not treated as image deletions.

The remaining semantic gate is the same-document crosswalk: exact
caption-item field name and decoded path, source file identity/lifetime,
native target Word field, imported Writer field/graphic anchor, and the
known-good final document. The sanitized 2026-12-16 capture does not yet
contain that complete crosswalk.


## Payload-integrity gate CI evidence — 2026-12-17

PR #73 added the fail-closed MIME/signature validation and explicit
external-signData rejection in the inline Writer update builder. It was
squash-merged as `02a0dd1563c10b383f6779335a4f975edb79224f` from exact
head `e84178fe6b9136b3101dd3a9e72a24289e05f244`.

Exact-head hosted checks all passed:

- Python bridge transport: run `50045662628`.
- Linux application Debian package lifecycle: run `50045662633`.
- Ubuntu 26.04 offline installer, including clean-container installation
  with networking disabled and UNO binding metadata verification:
  run `50045662867`.
- Post-merge integration tree integrity: run `50046271106`.

This completes the independently implementable payload-integrity slice.
It does not complete the native-to-Writer signature mapping or claim that
signature images are now inserted. The remaining crosswalk requires a
same-document sanitized source Word body, its exact WordConfig and a
known-good Windows final document, plus the corresponding Writer catalog.


## Caption-pipeline artifact review — 2026-12-19

The 62-file native caption geometry trace has now been reviewed. Its call
sequence and remaining implementation gates are recorded in
[WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md](WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md).
The artifact confirms the `signText` caption key, `signData` path input,
source-path validation and `TImageEnIO.SaveToFileJpeg` output stage.
Caller-level control flow is now corrected: `ProcessWords` returns zero on
the traced success path, while nonzero statuses `6` and `0x0A` are observed
on separate error paths; `GetCaptionItemFont` exits early on any nonzero
status and calls `FillMSWFields` only after zero. The exact `0x0A`
size-guard metric, generated-JPEG handoff to the Word target, source-path
production/lifetime and Word-field-to-Writer-anchor crosswalk remain
unresolved; automatic insertion remains disabled.


### Word field-value path is not a picture insertion path — 2026-12-19

A further TD32 trace cross-check establishes that `TWordViwer.FillImageField`
(`0x004BC30C`) writes text to either a Word field's `Result.Text` or a
custom document property; its method body does not insert a graphic.
`FillImgFldsForPrint` is a separate print-time sign-end-field workflow that
calls this value writer. It must not be used as the native image insertion
contract or mapped to Writer `GraphicURL`.

Keep these paths separate:

- `signData → GetCaptionItemFont → SetFieldValue → ProcessWords → FillMSWFields`
  is the caption/source-image processing path.
- `FillImgFldsForPrint → FillImageField` is the Word field text/custom
  property update path.

This narrows the implementation target but does not close the Writer graphic
crosswalk. The new detailed evidence and exact call sites are in
[WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md](WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md).


## Linux adapter external-signData application gap — 2026-12-19

A source audit of the exact PR #81 head
(`761986efbc9504e33138c785699fd58c2711e9dd`) establishes the following:

1. `resolve_external_parameter_bindings()` binds each WordConfig `paramId`
   to the exact outer request parameter. `decode_external_parameter_segments()`
   returns bounded opaque segment bytes. It does not interpret those bytes
   as a filesystem path, open a file, stage a source image, or generate a
   captioned JPEG.
2. `inspect_word_assets()` preserves an external image reference as an
   `ExternalImageParameterReference` and an empty-data `WordImageAsset`.
   It does not resolve the external parameter into image bytes.
3. `build_writer_graphic_updates()` rejects an empty external asset with
   `external_image_parameter_unresolved`. It only constructs updates from
   inline image bytes whose MIME signature matches the declared image type.
4. `LibreOfficeAdapter.open_document()` inventories image fields and
   records Writer structure as diagnostics; it does not call
   `apply_word_image_fields()` or `apply_writer_graphic_updates()`.
   The explicit apply methods require a caller-supplied field-index-to-existing
   graphic-name mapping and cannot resolve `signData` themselves.

The adapter now decodes and stages the external `signData` payloads in
private session-owned temporary files. This is a confirmed implementation
slice, not a proven cause for every missing signature and not a completed
display fix. The remaining blockers are the native caption rasterization
parity and the exact Word-field-to-Writer-anchor association. Do not map by
signer/field order or insert/replace graphics at guessed anchors.

The next production slice is to reproduce the native captioned-JPEG output
stage and prove the exact Word-field-to-Writer-graphic association. Until
those are proven, the adapter must not mutate or replace Writer graphics.


## Follow-up native boundary audit — CreateImageFile and Word COM — 2026-12-19

A second-pass search across the supplied TD32 symbol/call-site artifacts was
used to test two tempting shortcuts.

### CreateImageFile is not yet a proven signData source producer

- The symbol inventory places the global `CreateImageFile` procedure in the
  `Createtiff` unit, adjacent to `SeparteImages`, `PrintWordDoc` and
  `THidePrintingThread.Execute`.
- Its visible call-site neighborhood is in the TIFF/print-related address
  region. The available caller snippets show string conversion and path/
  formatting operations, but not a body that consumes the outer
  `signData` parameter or creates the source file later opened by
  `IG_load_file(path)`.
- The procedure body is not included in the supplied disassembly set.
  Therefore the name `CreateImageFile` is not sufficient evidence that it
  produces signData source files. Keep this lead separate from the confirmed
  `GetCaptionItemFont` path-list lifecycle.

### COM insertion remains outside the supplied call graph

- The Word `Get_InlineShapes` and `Get_Shapes` wrappers remain property
  getters only in the inspected bodies/call-site inventories.
- The broad TD32 symbol and string inventories contain no
  `InlineShapes.AddPicture`, `AddPicture`, or equivalent named insertion
  method in the available modules.
- This remains a bounded negative finding: it does not exclude a late-bound
  `IDispatch` call, a method in an unprovided module, or an import/document
  side effect. No such dynamic call has yet been positively identified.

### Consequence for the next implementation decision

Do not wire `CreateImageFile` into `signData` merely because of its name,
and do not substitute a guessed Word COM method. The remaining evidence task
is to obtain the missing procedure/module body or a same-session runtime
trace that links (1) the exact `signData` token, (2) the source file opened
by ImageGear, (3) the JPEG rewrite path, and (4) the native Word field/graphic
target. The Linux-to-Writer anchor mapping remains a separate final link.

No production code change is justified by this pass. It is a static-artifact
audit only; no Ubuntu runtime test or signature-image fix is claimed.


## 2026-12-19 field-refresh follow-up

The native image handoff is not a named AddPicture API in the bounded
disassembly. The new trace shows a distinct field-based path:

1. FillImageField stores the generated image path in a custom document
   property or Word Field.Result.Text.
2. GetDocFieldName recognizes DOCPROPERTY field codes.
3. The before-print Word event obtains Document.Fields and invokes its update
   operation, then logs Doc.Field.Update.

This is evidence for a field-driven refresh mechanism; it does not prove the
actual template field code is INCLUDEPICTURE, because the exact DOCX field
code is not available in the sample and the binary contains no literal
INCLUDEPICTURE token. The Writer equivalent still requires a same-document
anchor/graphic crosswalk. The existing anchor-marker candidate inventory is
the right diagnostic surface, but it must remain non-mutating until a real
fixture proves the match.


## 2026-12-19 exact twin-field matching result

The native FillTwinFields helper resolves Word Fields by reading Code.Text,
extracting the DOCPROPERTY name, and matching it case-insensitively to each
configured twin-field member. GetDocFieldIndex requires the twin members and
reports Err_20006 if a required member is missing. AddImagesToDoc then routes
image-MIME fields through GetCaptionItemFont using the matched Word Field
object. This confirms exact name-based twin resolution and rules out
positional/signature-order mapping.

Linux already inventories the matching Writer custom text fields and exact
signer anchor markers. The remaining unresolved fact is which existing Writer
graphic object is anchored to the corresponding twin-field range in the
real document. The historical diagnostic report only records Image1 without
its anchor text; therefore automatic graphic mutation remains disabled.


The Linux twin-field inventory now records Writer text-field enumeration
indices for both members and flags the pair as ordered/reversed/missing/
ambiguous. For native sign-end signature fields, only the end member can
produce a graphic candidate; the start member remains a boundary marker.
This narrows candidate mapping without enabling automatic mutation.


Repeated Writer twin-field members are now paired as ordered candidate
occurrences, following the native helper's forward scan from a starting field
index. Partial/reversed sequences remain diagnostic failures; no image update
is applied from occurrence order alone.


Writer diagnostics now record value-free anchor offsets for twin fields and
graphics. A unique graphic anchored at the twin end field, or uniquely inside
the exact twin range, can be surfaced as a candidate. Multiple graphics,
missing offsets, repeated pairs, or incomplete pairs remain non-applicable.
No graphic mutation is enabled by this diagnostic.

## Signature application guard correction — 2026-12-20

The adapter's signature application method now stops explicitly after staging
and value-free Writer inventory. It records
`skipped_no_exact_mapping` with
`signature_segment_occurrence_mapping_unverified` whenever staged SignData
segments exist but the native accepted-path-list index has not been proven to
identify the same occurrence as a Writer twin-field pair.

An unreachable implementation block that previously followed this unconditional
guard has been removed. The adapter no longer contains a latent path that could
replace a Writer graphic merely because a candidate's anchor offset equals a
twin end-field offset. The exact-anchor fixture now asserts non-mutation until
the native occurrence crosswalk is established.

The diagnostic allowlist now accepts the explicit unresolved-crosswalk code,
so the local report can preserve the reason instead of silently degrading to a
diagnostic-write failure. This is a safety and test-contract correction, **not**
a signature-image display fix. No Ubuntu/UNO integration test has been run for
this update, and automatic graphic replacement remains disabled.

## 2026-12-20 native call-site recheck and exact-head CI

The downloaded `emwat-caption-geometry-trace` artifact (workflow run
`48982356868`, artifact `16620605747`) was unpacked and the bounded
`AddImagesToDoc` procedure was re-read directly.

- `AddImagesToDoc` at `0x004C0410–0x004C054F` reads the XML field MIME
  property through the field interface and compares it with the exact
  `image/*` marker. Only that branch calls `GetCaptionItemFont` at
  `0x004C19C0`; other MIME values bypass this caption-image path.
- The call passes the current Word `Fields` interface, the caller-provided
  field/index context and the XML field object. This confirms that native
  caption processing is entered from a field-aware document operation; it
  does not establish a Linux Writer graphic name or prove that the passed
  index equals a Writer enumeration index.
- Inside `GetCaptionItemFont`, the same indexed `TStringList` path item is
  read for `EmbedTextToImage` and then supplied as the JPEG destination to
  `ProcessWords`. Successful rasterization is followed by
  `FillMSWFields`; the bounded call sequence still does not expose a direct
  picture-insertion operation or prove the generated JPEG's final Word
  graphic/field association.
- The missing same-document crosswalk therefore remains the release blocker.
  No production mapping or graphic mutation is enabled on the basis of this
  recheck.

Exact-head PR #81 CI for commit `d3c5da474adedd92ed2ff15dd62d3b80b31474d2`
has now completed successfully:

- Python bridge: 526 tests passed, 14 skipped.
- LibreOffice UNO round-trip: 50 tests passed, including real Writer
  document open/export and primary-profile cases.
- Application package lifecycle: build, install, upgrade and removal passed.
- Ubuntu 26.04 offline bundle: build, clean-container installation with
  networking disabled, and UNO binding metadata verification passed.

These hosted checks validate the branch's regression and packaging
contracts. They do **not** contain the missing real Almas signature-image
fixture or demonstrate that a signature image appears in a final letter.
Automatic signature graphic replacement remains disabled.

### Follow-up: generated JPEG path enters the native field map

The full `GetCaptionItemFont` call-site trace was cross-checked against the
`FillMSWFields` procedure body at `0x004C009C`. After a successful
`ProcessWords` call, the caller passes both the current path-list object
(`TStringList`) and a dynamic array of 16-bit values into `FillMSWFields`,
alongside the Word `Fields` interface and caption-item context. The callee
stores keyed records in its `+0xE8` and `+0xEC` arrays; on the flagged
branch it constructs per-entry `TStringList` state and invokes methods on
the supplied Word `Fields` interface.

This narrows the native handoff: the captioned-JPEG path list is not merely
discarded after rasterization; it is supplied to the native field-map
population routine. However, the available bounded body still does not
identify which exact Word Field/DOCPROPERTY name receives each list item, nor
which imported Writer graphic represents its evaluated result. The next
native trace target is the consumer of the `+0xEC` records and its connection
to the Word field refresh/update path. Do not equate the array's 16-bit values
with Writer field indices without tracing that consumer.

### Native twin-field lookup: algorithm now reconstructed

A separate artifact set containing the complete `FillTwinFields` body
(`0x004C02EC–0x004C040D`), its only direct caller, and the helper
`0x004BC170` resolves the native Word-side lookup more precisely:

- `GetDocFieldIndex` (`0x004C0550`) walks the live Word `Fields`
  collection using its 1-based `Item(index)` accessors. For each candidate
  it obtains the field's code/result data and normalizes the field-code
  string through `0x004BC170`.
- `0x004BC170` explicitly recognizes the `DOCPROPERTY` token and extracts
  the property-name portion. The resulting name is compared case-insensitively
  by `0x00403248` (`System.SysUtils.CompareText`).
- `FillTwinFields` receives the live Word Fields collection, a starting
  index, and the expected field name. It walks forward through that
  collection, normalizes each candidate's field code with `0x004BC170`,
  compares the extracted property name, and returns the matching Word field
  index (or zero when no match is found).
- `GetDocFieldIndex` passes that returned index directly to
  `AddImagesToDoc` (`0x004C0410`). The latter reads the XML field MIME
  value and enters `GetCaptionItemFont` only for `image/*`.

This is stronger than an anchor-position heuristic: the native application
selects a concrete Word Field by its DOCPROPERTY name and then passes that
Word collection index into its image-caption processing path. It gives us a
native identity key to preserve across import: the exact custom-property
field name, with case-insensitive comparison semantics and the field's
occurrence in the live collection.

It still does **not** make a Writer graphic target deterministic by itself.
The Linux inspector currently records Writer `DocInfo.Custom` text fields
and their UNO text-field enumeration indices, plus graphic names and anchor
offsets. Those are different collections and there is no evidence that their
indices equal Word's 1-based Fields indices. The next safe implementation
step is to correlate the exact DOCPROPERTY name and its occurrence with the
imported Writer custom-field instance, then prove which existing graphic is
owned by that field in the same loaded document. Until that relation is
observed and unique, the adapter must retain its no-mutation guard.

### Writer-side crosswalk audit after native lookup reconstruction

The current implementation was checked against the native lookup algorithm:

- `writer_inspector._text_fields()` enumerates UNO `document.getTextFields()`
  and records a zero-based enumeration index. For
  `com.sun.star.text.TextField.DocInfo.Custom`, it also records the exact
  `Name` property, which is the closest currently captured Writer-side
  representation of the native `DOCPROPERTY <name>` key.
- `image_mapping.py` groups those custom fields by case-folded property
  name and pairs repeated start/end occurrences by measured document
  `anchor_start_offset`, never by UNO enumeration order. If any required
  offset is missing, it emits no occurrence pair (`offsets_unavailable`).
  It then considers only graphics whose text-anchor offsets fall inside the
  measured range. A graphic exactly at the end-field result boundary is
  tagged `twin_end_anchor_offset`; a graphic merely inside the range is
  tagged `twin_range_anchor`.
- The production adapter currently refuses both kinds of inferred candidate
  until the native Word occurrence can be crosswalked to the imported Writer
  field/graphic in the same document. This remains the correct behavior:
  the native Word index is 1-based over Word's complete Fields collection,
  while UNO's recorded index is zero-based over Writer's TextFields
  enumeration. They are not interchangeable, and equal offsets alone do
  not prove object ownership.

A two-signer DOCX/UNO regression fixture now confirms that two independent
nested `INCLUDEPICTURE` cached graphics can be mapped to their own technical
twin-field ranges by exact result-end offsets even when Writer enumerates the
custom fields out of document order (Start0, End1, Start1, End0). The fixture
asserts each candidate's target graphic has the exact corresponding end-field
result boundary. This is still only a same-document field-range-to-cached-
graphic diagnostic: it does not pair `signData` payload segments, prove
signer identity, or authorize production mutation.

The next investigation is now narrowly scoped: resolve the native
`signData` segment-to-field/target contract from the Word-side producer and
consumer paths, then compare it against same-document fixture metadata. If
that relation cannot be proved independently of image order, size, index, or
technical marker labels, leave the payload-to-graphic mapping unresolved.

### Local LibreOffice anchor experiment and correction to the 16-bit handoff

A local headless LibreOffice 25.2.3.2 experiment used a minimal DOCX containing
a real `DOCPROPERTY SignEnd0` field, a matching custom document property,
and a one-pixel inline drawing. The document was imported through UNO and
inspected using the same `getTextFields()`, `getGraphicObjects()`,
`getAnchor()`, and cursor-offset approach used by the project inspector.

- When the inline drawing was placed **inside the DOCPROPERTY field result**,
  UNO reported the custom field anchor start and graphic anchor start at the
  same document offset (6).
- When the same drawing was placed **after the field result**, UNO reported
  field offset 6 and graphic offset 16.

This confirms on the local LibreOffice build that exact anchor-start equality
distinguishes an inline graphic embedded in a field result from a nearby
graphic after that result. It strengthens the `twin_end_anchor_offset`
candidate as a diagnostic and potential write-target rule. It is still a
synthetic DOCX experiment, not an observation of an actual Almas letter or
the Ubuntu 26.04 CI Writer ABI, so it does not by itself authorize enabling
production replacement.

The same trace also corrects the interpretation of the 16-bit dynamic-array
argument passed from `GetCaptionItemFont` to `FillMSWFields`: immediately
before the array write, `EmbedTextToImage` stores its first normalized
ImageGear resolution component through the caller's output pointer
(`[ebp-8]` after unit normalization). The value copied into the 16-bit array
is therefore resolution metadata, **not** a Word/Writer field index. The
Word-side destination lookup is the separate
`GetDocFieldIndex → FillTwinFields → AddImagesToDoc` path described above.
No field-index mapping should be derived from that 16-bit array.

The same local UNO probe was repeated with **two** occurrences of the same
`DOCPROPERTY SignEnd0` field, each containing its own inline graphic.
UNO enumerated the two custom fields in document order (offsets 6 and 18),
and each corresponding graphic had the matching field-result start offset
(6 and 18). This supports occurrence-order pairing for repeated property
names in this controlled DOCX shape; it does not prove that every Almas
template uses that shape.

### Per-path FillMSWFields records: corrected cardinality boundary

A closer instruction-by-instruction review of `GetCaptionItemFont`
(`0x004C19C0`) corrects the earlier assumption that `FillMSWFields`
runs once after the complete image-path loop. The call at `0x004C2294`
is **inside** the loop:

1. The method iterates the invocation-local image-path `TStringList`
   using EBX as the current list index.
2. It retrieves that indexed path and calls `EmbedTextToImage`
   (`0x004C2186`), then passes the same path to `ProcessWords`
   (`0x004C2259`).
3. On a zero `ProcessWords` status, it appends the current image's
   resolution value to the 16-bit array at index EBX
   (`0x004C2215–0x004C223A`).
4. It then calls `FillMSWFields` at `0x004C2294`, before incrementing EBX
   and branching back to the next path at `0x004C22A9–0x004C22AD`.

The complete `FillMSWFields` body (`0x004C009C–0x004C02EB`) shows that
each invocation appends one `+0xE8` record. When its image flag is 1, it
also appends one `+0xEC` record, links the `+0xE8` record to that
`+0xEC` record, stores the invocation's path-list pointer in the new
record, creates an associated `TStringList`, and copies the resolution
array supplied by the caller. Since the caller invokes it once for each
successfully processed path, the native trace establishes **one
FillMSWFields/+0xE8/+0xEC record event per successful ProcessWords loop
iteration**, not one record for the entire GetCaptionItemFont invocation.

Important limits remain:

- Each per-path record points to the same invocation-local path-list object,
  which contains the complete staged path group.
- The resolution array passed at each call is the prefix accumulated through
  the current EBX item.
- The byte stored at `+0xEC+0x04` comes from the caller's byte argument
  (`GetCaptionItemFont[ebp+0x14]`). The callback loads it and passes it to
  the Word Fields collection's indexed accessor (VMT slot `+0x38`), so it
  is a native Word Fields selector, not a signData path-list ordinal or a
  Writer occurrence index.
- The callback separately uses its incoming `DL` value—the current
  Word-Fields enumeration ordinal—to perform a second indexed lookup on
  that same collection. It therefore resolves two Word Field objects for
  the `GetXmlFieldInfo` operation; the reason for the two-object pairing
  and which field result receives each path still require tracing.

This narrows the cardinality question substantially: path processing and
native record creation are per successful image iteration, while the path
list itself is shared across those records. It still does **not** prove that
the accepted path ordinal equals a Writer twin occurrence, or that one
processed path corresponds to exactly one existing Writer graphic. Keep the
staged Writer graphic builder disconnected from automatic application until
the callback's list-item selection and the same-document Writer graphic
ownership relation are both proven.

### Newly traced consumer of the +0xE8/+0xEC image records

The available native artifact also includes the full `FillImgFldsForPrint`
(`0x004CCDC8`) and `WordAppDocumentBeforeClose`
(`0x004CCBBC`) procedures. Their bounded call graph adds an important
consumer to the earlier `FillMSWFields` analysis:

- `FillImgFldsForPrint` enumerates Word Fields, normalizes each candidate
  field code through `0x004BC170`, and uses `CollectFieldsSets`
  (`0x004CB5E4`) to find the corresponding `+0xE8` record.
- For a flagged record, it follows that record's byte index into the
  `+0xEC` array, obtains the associated `TStringList`, and checks its
  count before calling `WordAppDocumentBeforeClose` with both the record
  index and the current Word Fields enumeration index.
- `WordAppDocumentBeforeClose` then reads the selected `+0xE8` and
  `+0xEC` record members and calls `GetXmlFieldInfo`
  (`0x004BCA88`) to resolve the XML field information for the current
  field-processing operation.

This confirms that the image-path/caption records populated by
`FillMSWFields` are later consumed by a real Word-field processing path;
they are not dead diagnostic state. It still does not expose a proven
one-to-one mapping from each local staged path-list item to an imported
Writer graphic. The next native trace should resolve the exact meaning of
the byte index passed to `WordAppDocumentBeforeClose` and the selected
`TStringList` item as it flows through `GetXmlFieldInfo` and
`FillImageField`. The no-mutation guard remains in place.

### Full nested callback trace: print-time lookup is field-indexed, not graphic insertion

The complete TD32 artifact for `0x004CCBBC–0x004CCDC7` resolves the nested
callback called by `FillImgFldsForPrint`. Its TD32 symbol is
`WordAppDocumentBeforeClose`; the recent analysis artifact labels the
same address as `GetTwinImageListItem` because it was traced as the
callback's functional role. These are not two different procedures.

The call path is now bounded precisely:

1. `FillImgFldsForPrint` enumerates the live Word `Fields` collection
   starting at ordinal 1. For each field it extracts the DOCPROPERTY key
   using `0x004BC170`, then calls `CollectFieldsSets` (`0x004CB5E4`)
   to resolve the matching `+0xE8` record.
2. When that record is flagged and its linked `+0xEC` list has entries,
   the loop calls the nested callback with the `+0xE8` record index in
   EAX and the current Word Fields enumeration ordinal in DL.
3. The callback follows `+0xE8[record].byte(+0x0C)` to the corresponding
   `+0xEC` record. It loads `+0xEC[record].byte(+0x04)` and passes it
   to the Word Fields collection's indexed accessor (VMT slot `+0x38`).
   It separately uses the incoming DL ordinal for a second indexed lookup
   on that same Fields collection. Thus two distinct Word Field objects
   are obtained.
4. The callback also passes the `+0xE8` key, the `+0xEC` path-list
   pointer (`+0`), its associated `TStringList` (`+8`), the resolution
   array (`+0xC`) and its length, plus the field/string context, into
   `GetXmlFieldInfo` (`0x004BCA88`). The callback itself does not index
   the shared path list; the exact path-item selection is delegated to
   `GetXmlFieldInfo`.
5. The callback returns the `GetXmlFieldInfo` result to
   `FillImgFldsForPrint`; it does not call Writer, does not create a
   Word `InlineShape`, and does not directly replace a graphic.

This is stronger evidence that the native print-time pipeline carries a
per-record link into a specific Word Fields collection entry, rather than
blindly zipping all staged paths against every signature marker. However,
the bounded callback still ends at XML field metadata resolution. It does
not show the resulting XML value being materialized as an inline Word
picture, nor identify the corresponding imported Writer graphic.

**Scope correction:** `FillImgFldsForPrint` is a print-field routine.
Its existence must not be used as proof that the final read-only letter's
normal open/display path executes the same routine. The missing Linux
crosswalk remains: native Word field identity → imported Writer field
result → owned existing Writer graphic. Automatic graphic mutation remains
disabled.

### Native image-payload materialization: confirmed TFileStream write

A second native branch inside `GetCaptionItemFont` now has a concrete file-materialization trace.

- At `0x004C1BD9` and `0x004C1CAA`, the caller passes the current string buffer and an output-path slot to helper `0x004C17CC`, but only after the current buffer length passes the `0x400` (1024) threshold. The short-buffer branch reports the observed length through the diagnostic string at `0x004C2730`; it does not call the writer helper.
- `0x004C17CC` asks helper `0x00454B9C` for a temporary path using the literal extension `.jpg` at `0x004C1801–0x004C1809`. The path helper uses the system temp-path wrapper `0x0044A998` and a generated name component; the output is a temp JPEG path.
- At `0x004C1827–0x004C1835`, it constructs a `TFileStream` through the imported `rtl230.bpl!TFileStream.Create(UnicodeString, Word)` thunk (`0x004041BC`, IAT `0x0062F670`).
- At `0x004C184B–0x004C185D`, it obtains the input buffer length, passes the original buffer pointer and length to the stream object's virtual write method at VMT slot `+0x10`. The PE import table independently identifies `TStream.WriteBuffer(const Buffer; Count)` at IAT `0x0062F678`; the call's receiver/argument shape matches that write operation.
- On a successful helper return, `GetCaptionItemFont` appends the generated temp path to its local image-path list (the list later supplies the same indexed paths to `EmbedTextToImage` and `ProcessWords`). The error return exits the current processing path.

This establishes a real data-to-file materialization route for the long-buffer branch:
current image buffer → temporary `.jpg` file via `TFileStream.WriteBuffer` → local image-path list → ImageGear load/normalization → JPEG save/rewrite. It does **not** establish that every `signData` item takes this branch, that the buffer is already a valid JPEG byte sequence, or that one resulting file necessarily corresponds to one Writer graphic. Those remain separate proof obligations.

### Separate TIFF export helper: do not conflate with signature image insertion

The other procedure named `CreateImageFile` at `0x004A0BA8` has only one direct caller in the available TD32 scan: `Createtiff.SeparteImages` at `0x004A02FB`. Its local string parsing uses the literal `&`, and the procedure contains a `.jpg` extension and a `[GetImagesFromXML]` diagnostic prefix. This is evidence for a TIFF/export-side image extraction path, not evidence that the final-letter signature display path inserts Writer graphics. Keep it separate from the `GetCaptionItemFont` → `TFileStream` path above unless a further caller/data-flow trace joins them.

### Encoding-to-file buffer crosswalk correction

The preceding materialization trace can now be tightened using the complete `SetFieldValue` body (`0x004BFDB0`) and its exact caller stack setup.

- `GetCaptionItemFont` passes the extracted segment, the caption item's encoding descriptor, and a pointer to a caller-local output string to `SetFieldValue` (`0x004C1B6D–0x004C1B8F`).
- `SetFieldValue` compares the descriptor against the literal `urlencoded` (`0x004BFDE0)) and `base64` (`0x004BFE49`). The matching branches decode/convert the incoming value and write the result through the caller-supplied output-string pointer; the fallback copies the input unchanged.
- Immediately after the call, `GetCaptionItemFont` assigns that output string back to its working buffer with `UStrLAsg` (`0x004C1B94–0x004C1B9A`; thunk `0x00401248`).
- The length gate at `0x004C1BA2–0x004C1BAC` and the later `TFileStream.WriteBuffer` path therefore operate on the post-`SetFieldValue` working buffer, not the untouched original segment.

This closes an important ambiguity: for the recognized `base64` and `urlencoded` descriptors, the temporary JPEG writer receives the converted output buffer. It still does not prove that the converted payload is a structurally valid JPEG, nor that the extension alone guarantees its actual encoding. The field-to-Writer-graphic ownership and one-to-one cardinality questions remain open.

### signData segment grammar: delimiter and encoding roles resolved by use

The previously unknown caption-item virtual calls in `GetCaptionItemFont` can now be described by their actual data-flow roles without assigning unverified property names:

- The value returned by the call through `+0xC0` is compared with the literal `signData`. On equality, the parser's source string is copied from `TWordViwer+0xF4`; otherwise it reads the ordinary field value through the other branch. This confirms that `signData` is a distinguished external parameter selector.
- The value returned through `+0xB8` is passed as the delimiter to Delphi `Pos` (`0x004C1B23–0x004C1B4C`). The loop copies the segment preceding that delimiter and removes the consumed prefix before continuing. This is the actual segment boundary used by the parser.
- The value returned through `+0xB4` is passed as the encoding descriptor to `SetFieldValue`. That routine recognizes the exact strings `urlencoded` and `base64`; its result is copied back into the current segment buffer before the length check and temporary-file write.

The bounded per-segment sequence is therefore:
`signData` source → split by the caption item's delimiter → decode according to its encoding descriptor → replace the working segment with the decoded output → reject/log a segment shorter than 1024 characters → write the accepted long segment to a temporary `.jpg` using `TFileStream.WriteBuffer` → append its path to the invocation-local image list.

This resolves the parser's delimiter/encoding behavior. The subsequent path loop processes each staged path separately and calls `FillMSWFields` for each successful `ProcessWords` iteration; the corrected per-path record layout is detailed below. What remains unresolved is how the print callback selects the appropriate item from the shared path list and how that native field/path association maps to an existing Writer graphic. Keep the Writer mutation guard enabled.

### FillMSWFields record layout and per-path invocation

The call at `GetCaptionItemFont+0x8D4` (`0x004C2294`) is made inside the
per-image processing loop, after the current path has passed
`ProcessWords` and its resolution value has been appended. It is not a
single post-loop call. Each successful loop iteration calls
`FillMSWFields` with the shared invocation-local path-list object and the
resolution-array prefix accumulated through that iteration.

The callee appends one `+0xE8` record on every invocation. With image flag
1, it appends one `+0xEC` record and links it from the `+0xE8` record.
The `+0xEC` record stores the shared path-list pointer, a newly constructed
associated `TStringList`, the caller-supplied byte value, and a copy of the
resolution-array data passed on that invocation. Consequently, multiple
`+0xEC` records created during one `GetCaptionItemFont` invocation can
reference the same full path list while carrying different accumulated
resolution prefixes and caller-byte values.

The confirmed relationship is therefore **one native record-creation event
per successfully processed path**, with a shared path-list backing object.
It is not yet safe to interpret the caller byte as a path ordinal or Writer
occurrence index. The print callback's use of that byte and its selection
from the shared path list still need to be resolved before mapping any
record to a Writer graphic.


### Fresh full-body review of GetXmlFieldInfo (2026-12-20)

The complete TD32 procedure for `GetXmlFieldInfo` was re-opened from the
`emwat-caption-geometry-trace` workflow artifact
(`16620605747`). Its bounded range is
`0x004BCA88–0x004BFC17` (12,688 bytes; 3,149 decoded instructions,
11,984 bytes decoded by the artifact).

The direct-call inventory in that same artifact identifies exactly three
call sites:

- `GetCaptionItemFont` at `0x004C1A82`;
- `GetCaptionItemFont` again at `0x004C2329`;
- `WordAppDocumentBeforeClose` at `0x004CCCC9`.

The two caption-path call sites store the returned AL byte in the caller's
local status byte. The print callback also receives the function result and
returns it to its caller. This means the same resolver is shared by the
caption/image path and the separate before-close/print-field callback; its
name alone must not be used to assume that every invocation performs the
same image operation.

Within the opening block, `GetXmlFieldInfo` makes two direct calls to
`FillTextField` (`0x004BCB1E` and `0x004BCB38`). Later in the procedure,
two further direct calls occur at `0x004BE89C` and `0x004BE8B6`.
The body also initializes and iterates multiple XML-interface collections,
normalizes field-code text through `0x004BC170`, and compares extracted
names against supplied string arguments. The procedure is therefore a
substantial field-resolution/population routine, not a single list-item
getter.

This review does **not** show a direct call to Writer, a Word
`InlineShapes.AddPicture` operation, or a direct graphic replacement inside
`GetXmlFieldInfo`. It also does not by itself identify which item from the
grouped `TStringList` becomes which image-bearing field result. The
previously documented grouped-list cardinality risk therefore remains.

**Next native trace:** resolve the exact argument values and branch outcomes
at the two `GetCaptionItemFont` call sites separately from the
`WordAppDocumentBeforeClose` call site; then follow the successful
`ProcessWords` JPEG output into the Word document/field refresh boundary.
Do not enable Writer graphic mutation based on the shared resolver or the
print callback.

### Caller-context split for the two caption-path GetXmlFieldInfo calls (2026-12-20)

The two direct calls from `GetCaptionItemFont` have now been compared in
their surrounding control flow, rather than treated as interchangeable:

- At `0x004C1A82`, execution reaches the resolver from the early branch after
  the caption-item VMT call at `+0x50` has produced a null output and the
  WordViewer `+0xF4` external-parameter string is also null. The branch
  condition is explicit at `0x004C1A12–0x004C1A1F`; when either value is
  non-null, execution instead jumps to the signData parsing path at
  `0x004C1A8F`. The resolver receives EAX=self (WordViewer), EDX=the
  WordViewer `+0x48` string, and ECX=the local string built at
  `[ebp-0x40]`; its AL result is stored at `[ebp-0x1D]`.
- At `0x004C2329`, execution reaches the resolver after the signData
  path-processing loop has completed. Each successful loop iteration had
  already called `FillMSWFields` at `0x004C2294` before advancing to the
  next path. The resolver again passes EAX=self and EDX=WordViewer
  `+0x48`, but ECX now points to a different local string,
  `[ebp-0x114]`. Its AL result is stored in the same local status byte.
- The print callback at `0x004CCCC9` is a third context: it loads two
  strings from the callback frame and invokes the same resolver, then
  returns its result to `FillImgFldsForPrint`. It must remain distinct from
  both caption-path calls.

The useful correction is that the two caption-path calls share the same
WordViewer instance and EDX source string, but **not** the same ECX lookup
string or control-flow precondition. Treating the second call as a repeat
of the first would erase the distinction between the empty/no-external-data
fallback and the post-signData processing branch. The current trace does not
yet identify the semantic names of either local lookup string or prove that
either call creates/replaces a graphic. No Writer target mapping follows from
these calls alone.

### ProcessWords output boundary tightened (2026-12-20)

The successful `ProcessWords` tail confirms the staged path is an output
destination for an image rewrite:

- The caller `GetCaptionItemFont` passes the selected local image-list path
  to `ProcessWords` at `0x004C2259`, and exits the current operation if
  the returned status byte is nonzero. On each successful iteration, the
  caller appends the current resolution entry and calls `FillMSWFields`
  before advancing to the next path.
- Inside `ProcessWords`, the image-engine object is finalized through
  `0x004B0304` at `0x004C5668`; the saved output path is then loaded from
  the caller's saved string argument and passed to
  `PKIECtrl23.bpl!TImageEnIO.SaveToFileJpeg` through thunk
  `0x004B030C` at `0x004C5684`.
- On the normal tail, the procedure returns its status byte at
  `0x004C57DB–0x004C57E5`. The caller tests that status before advancing
  to the next path and, after the loop, submits the grouped path list and
  resolution metadata to `FillMSWFields`.

This closes the file-output boundary as
`staged JPEG path → ImageEnIO.SaveToFileJpeg(path) → status → grouped
FillMSWFields record`. It still does not identify a Word `InlineShape`
creation call or an equivalent UNO graphic operation in this bounded
procedure. The saved JPEG is therefore confirmed as a processed file
artifact, not yet as a specific embedded graphic object. The next required
native evidence is the consumer that reads the grouped `+0xEC` record and
materializes or refreshes the corresponding Word field result; the Writer
adapter remains read-only for inferred signature candidates.

### Identified the reverse-enumerated collection as IXMLFieldType (2026-12-20)

The caller chain now identifies the collection that `GetXmlFieldInfo`
reverse-enumerates:

- `AddImagesToDoc` has an explicit `IXMLFieldType` argument in its
  TD32 signature and passes it through to `GetCaptionItemFont`.
- At the early `GetXmlFieldInfo` call (`0x004C1A82`), the argument
  occupying the callee's collection slot is explicitly zero. The
  Count/Item loop is therefore skipped.
- At the post-processing call (`0x004C2329`), that same argument slot
  receives the caller's `IXMLFieldType` interface. In the callee,
  `GetXmlFieldInfo` obtains its Count through VMT slot `+0x14`,
  initializes the index to `Count-1`, obtains each item through VMT
  slot `+0x0C`, and decrements the index until it reaches zero.
- The local staged-image `TStringList` created by
  `GetCaptionItemFont` is passed in a different argument slot. Thus
  the reverse loop is an enumeration of XML field definitions/items,
  not a reverse enumeration of signData JPEG paths.

This closes the earlier collection-identity ambiguity. It still does not
show which XML field item is paired with which staged JPEG path, nor the
exact downstream Word Field result/graphic update. The remaining trace
must follow the per-item XML interface calls and the separate staged-list
argument together. No Writer graphic mutation is enabled.

### Native descriptor lookup and companion-record crosswalk (2026-12-21)

The 2026-12-21 artifact resolves the previously open `+0xE8/+0xEC`
lookup boundary:

- `FillMSWFields` (0x004C009C) constructs the two per-document dynamic
  arrays. The `+0xE8` entries are 16-byte descriptors, and `+0xEC`
  entries are 16-byte companion records. The descriptor's final byte at
  `+0x0C` links to a companion-record index; it is not a signer ordinal.
- `CollectFieldsSets` (0x004CB5E4) linearly compares the requested
  normalized field name with each descriptor key at `+0x00`, returning
  the matching zero-based descriptor index or `0xFF`. This is the direct
  lookup called by `FillImgFldsForPrint`.
- `FillImgFldsForPrint` branches on descriptor flag `+0x04`. The normal
  branch reads descriptor string `+0x08` and calls `FillTextField`.
  The image/sign-data branch follows descriptor byte `+0x0C` into the
  `+0xEC` companion array and passes the selected record into
  `WordAppDocumentBeforeClose` (0x004CCBBC).
- `WordAppDocumentBeforeClose` reads the companion record's flag,
  interface and string/list-backed members, selects the corresponding
  local path/list item, and calls `GetXmlFieldInfo` (0x004BCA88) with the
  selected XML field interface. This is the bridge from the native
  companion record to the XML caption/field definition collection.
- `FindFieldInActiveFields` (0x004BC170) is a string-normalization helper
  with a UnicodeString out parameter. It does not return a numeric field
  index. `FillTextField` (0x004BC980) is also a text helper, not a graphic
  mutator. The separate `FillImageField` routine at 0x004BC30C performs
  Word-side field/image operations, but its final graphic association has
  not yet been joined to the staged JPEG path.

This evidence strengthens the native field identity chain, but does not yet
prove which Writer graphic owns a selected staged path. The current Linux
adapter therefore continues to stage SignData images, inventory Writer
objects, and skip automatic graphic mutation. The next trace targets are
the XML interface getter implementations called by `GetXmlFieldInfo`,
the exact companion-record list-item selection, and the Word-side
`FillImageField` destination operation.

### WordXP field-result setter crosswalk (2026-12-21)

The existing WordXP.pas type-library crosswalk resolves the destination
semantics of `FillImageField` (0x004BC30C): `Field.Get_Result` at slot
`+0x40` returns a Range; `Range.Set_Text(value)` at slot `+0x20`
writes the prepared value; `Field.Set_Locked(True)` at slot `+0x38`
locks the field. If protection is active, `_Document.Unprotect`
(`+0x2F0`) and `_Document.Protect` (`+0x2EC`) bracket the same write.

Therefore the native routine is a field-result text setter, not a proven
`InlineShapes.AddPicture` or graphic replacement call. The upstream
`GetXmlFieldInfo → FillTextField(ECX=0) → FillImageField` chain is now
confirmed, but the exact prepared string, subsequent Word field refresh,
and equivalent Writer range/graphic ownership remain open. The Writer
adapter remains staged-only and must not mutate graphics by guessed order.

### Superseding native Word picture-insertion finding (2026-12-27)

The earlier section above correctly described `FillImageField` as a field-result text setter and did not find picture insertion in that routine. It should not be read as ruling out picture insertion elsewhere in the native signature pipeline. The later `GetXmlFieldInfo` call-frame analysis proves a separate direct Word picture insertion chain:

`signData TStringList path → Document.Range(Start, End) → Range.Get_InlineShapes (+0x164) → InlineShapes.AddPicture (+0x34) → InlineShape.Select (+0x8C)`.

The apparent argument mismatch at `Range +0x164` is resolved by the caller's staged stack: the AddPicture hidden result pointer, three `EmptyParam` optional arguments, and FileName path are pushed before the Range getter's own output pointer. The getter consumes only its own output pointer; the lower staged arguments remain for the immediate InlineShapes.AddPicture call. Office 10 WordXP.pas confirms Range IID `0002095E-0000-0000-C000-000000000046` method index 82, InlineShapes IID `000209A9-0000-0000-C000-000000000046` method index 6, and InlineShape IID `000209A8-0000-0000-C000-000000000046` method index 28.

This resolves the native Word insertion API, but not the final Linux mapping. The selected Word Range derives from a same-document field/shape scan; the matching Writer TextFrame/graphic still requires an explicit same-document identity join. Keep automatic graphic mutation fail-closed.

## 2026-12-28 — superseding native trace and Linux implementation checkpoint

This addendum supersedes earlier statements in this workstream where the new native evidence below is more specific. It does not close Issue #31 or authorize Writer mutation.

### Newly established Windows-native behavior
- `GetXmlFieldInfo` contains a typed WordXP Range → InlineShapes → AddPicture sequence, followed by InlineShape.Select. This establishes a native Word picture-insertion callsite; it does not prove that every external `signData` segment reaches this callsite or identify its Writer counterpart.
- `ProcessWords` creates ImageEnIO, attaches a bitmap, sets DPI from its parameter, and calls `TImageEnIO.SaveToFileJpeg` with the generated path. This establishes Windows caption-rasterization output as JPEG. It does not establish Linux rasterizer parity.
- `letterImages` follows a separate raw string-buffer-to-file helper path. Its encoding/serialization format remains unproven and must not be treated as signData or JPEG by assumption.
- `StrToAlign` selection indices, accepted-path indices, original XML child indices and compact non-empty caption indices are distinct. None is signer identity.

### Linux state and fail-closed boundary
- Decoded eligible signData payloads are staged in a private office-session directory with exact source-segment metadata and filesystem checks.
- The staged `.jpg` suffix is only a native-compatible temporary filename convention; staging does not prove the bytes are JPEG.
- A separate rasterized output is required by the guarded Writer graphic-update path. No production Linux rasterizer currently creates that output.
- Writer graphic updates remain skipped unless a same-document exact mapping to a verified Writer destination exists. No signer mapping may be inferred from order, size, index, image enumeration or visual position.

### Exact-head CI snapshot
On PR #81 head `12f251a8370e8d8969617670cbf1cc76998d2bc9`, the signature contract, Python bridge, UNO integration, WordXP dispatch/COM, FieldId and ImageEnIO/Range trace workflows listed in [the current status](CURRENT-STATUS-2026-12-28.md) passed. The full signature XML trace was still in progress at the last poll. Debian/offline package jobs were intentionally skipped. Re-query Actions before updating this statement.

### Remaining proof required
1. Finish native XML trace and identify the actual AddPicture filename/Range provenance.
2. Obtain a paired same-document fixture containing non-empty signData and expected Word/Writer result.
3. Establish exact field/Range/InlineShape-to-Writer graphic anchor mapping without positional inference.
4. Implement and validate Linux rasterization against the Windows ImageEnIO behavior.
5. Pass rollback, multi-signer, missing-image, no-image signer, read-only and save/reopen acceptance before enabling mutation.


## Exact PR-head validation snapshot — 2026-12-31

The following independent jobs completed successfully on the PR-head analysis batch `7872b78df4d34ee82a999a43c33b466d125c6159`:

- Python bridge transport: workflow run `52907863345`; all 557 reported tests passed, with no skips or failures in that run.
- LibreOffice UNO integration: workflow run `52907863318`; all 56 reported tests passed, with no skips or failures in that run. This includes the real UNO loopback bridge test, independent mapping of two synthetic cached INCLUDEPICTURE anchors, and fail-closed handling of the two-signer RTL multi-segment case.
- Word field print-refresh trace: workflow run `52907863436`; all requested static traces and callsite inventories were generated and the artifact was uploaded (artifact `18305603774`). This is trace-job completion, not proof of a new semantic mapping.
- WordXP COM helper trace: workflow run `52907863567`; helper/interface inventory artifact `18307000851` uploaded, including 293 indirect-slot callsites, 168 interface entries across candidate VMTs, and 27 calls in the all-module slot 0x80–0x2CC sweep. Candidate counts are not proof of a unique implementing VMT or a confirmed picture insertion call.

These are CI validations of the current synthetic contracts and static-analysis jobs. They do not substitute for a paired real Almas document capture, and they do not validate image-only or multi-image letters. The signature image issue remains open until real-document segment/file/Word-shape/Writer-anchor identity and save/reopen parity are demonstrated.

The Python bridge and UNO test results above are specific to run IDs `52907863345` and `52907863318`, whose source head was `7872b78`; do not attribute them to later documentation-only commits unless their own workflows are rerun.


## Letter image topology — required fixture split

A letter is not necessarily a text document with a signature image embedded in it. The validation set must distinguish at least these document shapes:

1. Text-bearing letter with one or more SignData signature segments.
2. Text-bearing letter whose non-signature pictures are supplied through the separate `letterImages` input.
3. Letter whose visible page content is entirely one raster image.
4. Letter composed of multiple independent raster images (for example, page fragments or separate page images), with or without additional text/signature data.

A zero count of Word `InlineShapes` or `Shapes` in a text-oriented capture is not evidence that the document has no visible images; an image-only letter may carry its visual content through a different input/rendering path. Likewise, a multi-image letter cannot be represented by a single-image success case.

The Windows capture for each document must preserve document identity while recording only metadata: page count; InlineShapes/Shapes counts; section/header/footer image counts; image format, byte length, dimensions and digest; and separate presence/count metadata for `letterImages` and `signData`. Do not capture document body text or image bytes in the report. The Linux fixture matrix must include each category above before the image pipeline is considered complete. This is a fixture requirement, not a claim that the image-only/multi-image paths have already been recovered.


## Focused image-contract test rerun — 2026-12-31

The focused contract workflow completed successfully on source commit `cff70cbf212a1c9e592c8fc1355dd5bf3b3ee96e` (run `52908812380`). The six targeted test modules completed with **147 passed**:
- `test_emwat_field_catalog.py`
- `test_word_assets.py`
- `test_image_mapping.py`
- `test_local_diagnostics.py`
- `test_libreoffice_adapter.py`
- `test_native_field_target_semantics.py`

This confirms the existing fail-closed contract and synthetic image-mapping behavior still pass at that source commit. It does not prove the unresolved real-document mapping or image-only/multi-image cases. The run's source commit predates the subsequent documentation-only head updates; no CI result is attributed to those later documentation commits.


## Current Linux ingestion boundary for image-only and letterImages inputs

A source review of the current PR branch confirms that the image-only/multi-image clarification is not yet implemented as a complete Linux asset path:

- `parse_editword_request` binds `signData` to the verified external-parameter decoder path, but explicitly preserves `letterImages` as opaque extra parameters because its native file-list/TIFF grammar is not the SignData encoding contract.
- `local_payload_capture` decodes and records metadata for `signData` segments only; it preserves `letterImages` only inside the opaque extra-parameter capture.
- `inspect_word_assets` inventories image-typed fields present in WordConfig and signer metadata. It does not decode or enumerate the separate `letterImages` parameter or reconstruct page-level image sequences from `wordBody`.

Therefore the current `WordAssetInventory` and SignData staging path cannot be treated as a general letter-image importer. This is an explicit coverage gap, not a proven regression: the native `letterImages` grammar and its association with page/document image rendering remain to be recovered separately. Do not feed `letterImages` through the SignData decoder, infer JPEG from a file suffix, or silently ignore it when a request includes it. The image-only and multi-image fixture categories added above remain release-blocking acceptance cases.


The corresponding unit tests make this boundary explicit: `test_editword_request.py` verifies that a `paramId=letterImages` reference is retained as an opaque outer parameter, and `test_local_payload_capture.py` verifies that the capture preserves its value only in the separate extra-parameter file while recording decoded SignData segment metadata independently. These tests validate privacy-preserving pass-through, not `letterImages` decoding, TIFF splitting, page count/order, or image-only document rendering.

## Exact PR-head CI validation — 2026-12-31 (`fe441325c0a7333aeab86600c6993d89f532ac36`)

The following pull-request workflows completed successfully on this exact PR head:

- Signature image and Writer mapping contract tests: **147 passed** (run `52909201177`).
- Python bridge transport suite: **576 passed** (run `52909201267`); metadata-only diagnostics: **18 passed** in the separate diagnostics invocation. One optional LibreOffice integration test in the bridge job was skipped because that job does not install the UNO dependencies; the dedicated UNO job below did install them.
- Dedicated LibreOffice UNO integration: **56 passed** (run `52909201214`).
- Native XML field trace: completed successfully and uploaded artifact `18307718692` (run `52909201197`).
- ImageEnIO/VCL helper crosswalk: completed successfully and uploaded artifact `18306693358` (run `52909201524`).
- StrToAlign/Word Range-bound trace: completed successfully and uploaded artifact `18307461527` (run `52909201263`).
- Word field print-refresh trace: completed successfully and uploaded artifact `18307861098` (run `52909201240`).
- FieldId DOM crosswalk: completed successfully and uploaded artifact `18305729901` (run `52909201199`).
- WordXP COM helper, WordXP document dispatch, explicit FieldId, and TWordViewer VMT traces also completed successfully on this head (runs `52909201193`, `52909201196`, `52909201221`, and `52909201486`).

These are CI execution results, not a claim that the newly uploaded native trace artifacts have all been semantically reviewed. In particular, the real Almas payload-to-Writer-anchor association, image-only letter rendering, multi-image page reconstruction, and Windows/Linux visual parity remain unproven. No physical Almas end-to-end display test is claimed. Package and offline-installer workflows were skipped by design; no package or release was produced.

## Follow-up validation on documentation head `02e94387f12fde15c6880a6c91ca2d18930889de` — 2026-12-31

The documentation-only PR head triggered a fresh validation set. Results observed so far:

- Focused signature/image contract suite: **147 passed** (run `52914132298`).
- Python bridge suite: **576 passed**, with **20 skipped** because optional GTK/LibreOffice integration dependencies are not installed in that job; the separate diagnostics invocation reports **18 passed** (run `52914132339`). The skipped cases include the real Writer image/anchor integration tests and must not be counted as exercised by this job.
- Dedicated LibreOffice UNO integration: **56 passed** with the UNO dependencies installed (run `52914132399`).
- WordXP document-dispatch trace: completed successfully (run `52914132356`).
- TWordViewer VMT slot inspection: completed successfully (run `52914132292`).

At the time this section was written, FieldId DOM, ImageEnIO helper, StrToAlign/Range, WordXP COM, explicit FieldId, XML-field, and Word field-refresh traces were still running. Their completion and artifact identities must be recorded separately after the jobs finish. This run set validates the current branch's test contracts and analysis automation, not the unresolved real-letter image mapping. The complete-letter/unsigned-letter separation, no-cross-document-leakage acceptance, local-only real samples, and `letterImages` parsing remain open under issue #31. No release or package was produced.

## PR-head `1af45c3d30347c2c69bcd603d24989622b222ee3` validation checkpoint — 2026-12-31

The subsequent docs-only commit triggered another full check set. Confirmed completed results:

- Focused signature/image contract tests: **147 passed**, run `52914313963`.
- Python bridge: **576 passed / 20 skipped**, plus **18 diagnostics tests passed**, run `52914313920`. The 20 skips include GTK runtime and LibreOffice integration tests unavailable in this job.
- Dedicated LibreOffice UNO integration: **56 passed**, run `52914313923`.
- WordXP document-dispatch trace: successful, artifact `18309032040` (58,594 bytes), run `52914313941`.
- TWordViewer VMT inspection: successful, artifact `18307649318` (16,253 bytes), run `52914314020`.
- FieldId DOM crosswalk: successful, artifact `18308886566` (120,863 bytes), run `52914313965`.
- Explicit FieldId contract trace: successful, artifact `18308129936` (242,376 bytes), run `52914313990`.

At this checkpoint the ImageEnIO helper, StrToAlign/Word Range, Word field refresh, WordXP COM helper, and XML field trace jobs were still running. The completed trace artifacts are recorded by identity only; their binary payloads have not been semantically reviewed in this update. Do not infer new method names, field behavior, or image-to-anchor mapping from artifact existence. The real signed/unsigned letter fixture and independent `letterImages` path remain unresolved under issue #31. No package or release was produced.

### Additional completed native traces on the same CI batch — 2026-12-31

Two more analysis jobs in the same PR-head batch completed successfully:

- Word field print-refresh trace: run `52914313929`, artifact `18308422824` (136,551 bytes).
- WordXP COM helper trace: run `52914313992`, artifact `18307943624` (327,022 bytes).

As with the other artifacts in this batch, only successful generation/upload and artifact identity are confirmed here. No binary semantic review is claimed. ImageEnIO helper, StrToAlign/Word Range, and XML field trace jobs were still in progress at the latest poll. The runtime image-to-Writer mapping gate is unchanged.
