# Field semantics reverse-engineering worklist — 2026-11-30

## Goal

Resolve remaining Almas/EMWAT field mismatches by reconstructing the native Windows decision tree, not by applying broad name-based substitutions. Keep the Linux runtime conservative until each field family has a proven source, transformation, destination, and round-trip behavior.

## Evidence already established

1. `TWordViwer.LoadDocument` calls `AddCustomDocPropertiesToDic` at `0x004D1454`.
2. `AddCustomDocPropertiesToDic` enumerates Word `CustomDocumentProperties` in order. Entry index *i* is paired with `wordConfig.fields[i]`; the original unsplit Word property name remains the dictionary key. The XML `id` is a separate identity.
3. A first U+2020 DAGGER in a property name creates a twin descriptor. The descriptor retains the XML field interface at the same index. The two twin members are not two separate XML field rows.
4. `GetDocFieldName` is not a generic property lookup only: it calls `ShowRecAndCcOptionForm`, and the latter accesses several viewer collections. Recipient/CC processing therefore needs its own semantic adapter.
5. `FindFieldInActivefields` recognizes Word `DOCPROPERTY` field codes with native token extraction rules. It is not equivalent to matching every visible Writer text field by name.
6. Native `SetFieldValue` dispatches on each field's `encryption`: `urlencoded`, `base64`, or unchanged text. Native URL decoding maps literal `+` to space and `%2B` to plus.
7. `FillField`, `FillImageField`, `FillMSWFields`, `AddImagesToDoc`, and `FillPrintDocFields` are distinct paths. The symbol names alone do not prove which destination or transformation a given field uses.
8. Native `Set_Concator` reads the exact XML attribute `concator`; `concater` is not proven to be an alias.
9. A gated component-reversal transform is observed for `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate` in one special `FillImageField` branch. The +0xF0 gate is now traced to runtime custom-property dictionary keys: it is true when any key differs from RtlDate under CompareText; do not enable this transform globally without the matching key set and a verified Writer target.

## High-priority unresolved behavior

### A. Base64 text versus binary image values

The Linux decoder currently returns `bytes` for every `base64` field. The native helper chain used by `SetFieldValue` includes a separate byte/string conversion path (the helper at `0x004738CC` was identified as requiring further tracing). The image path must retain raw bytes, while a base64-encoded textual field may require a native-compatible Unicode conversion.

**Next proof required:** trace the complete `0x00455108 → 0x004735D0 → 0x004738CC` call/data path and its callers; identify whether the conversion is conditional on `mimetype`, caller, or a separate field class. Compare non-ASCII text and binary image fixtures. Do not convert all Base64 values to UTF-8 until this is proven.

### B. Actual destination selection

The current Writer audit reports exact-name candidates across custom properties, DocInfo.Custom fields, bookmarks, ranges, sections, tables, frames, graphics and indexes. This is intentionally not a mapping.

**Next proof required:** extend the now-confirmed FillImageField branch to the remaining FillField/FillMSWFields paths and validate the runtime dictionary key/index against a real anonymized template. For each remaining branch record: lookup key, active-field match, descriptor type, XML metadata consumed, destination Word interface/member, and failure behavior.

### C. Twin fields

A twin descriptor is indexed by its original Word custom-property key and carries two member names. Native lookup can resolve the opposite member with case-insensitive comparison, while field-code discovery has its own scan and first-match behavior.

**Next proof required:** reconstruct the full `GetXmlFieldInfo` twin branch and `FillTwinFields` callers. Determine whether both Word fields must exist, which one is searched first, how missing partners raise `Err_20006`, and whether the two sides receive the same or different transformations. Never write one twin member to both Writer targets by assumption.

### D. Recipient / CC fields

`ShowRecAndCcOptionForm` is called from `GetDocFieldName` and reads several viewer collections. This is a dedicated workflow, not ordinary text replacement.

**Next proof required:** identify the collection construction/population sites and the mapping of receiver, department, ceremonial-unit and CC identifiers. Trace how the user's selection affects Word fields and returned document content. Keep `tokenizedReceivers` content private in all diagnostics.

### E. Image/signature fields

The captured request includes inline image fields and a `paramId="signData"` external reference, but the capture's `signData` is empty. The native handler also receives `letterImages`. Therefore the existing capture cannot prove external image assembly, payload order, or anchor placement.

**Next proof required:** trace `FillImageField`, `GetImagesFromXML`, `AddImagesToDoc`, and `AddImageToDoc` with non-empty, anonymized `letterImages`/ `signData`; establish exact Base64 handling, separator grammar, `concator` behavior, field association, image dimensions, anchor type and insertion order.

### F. Special registration/date transforms

The component-reversal transform is gated by viewer +0xF0. GetDocFieldName runs FillPrintOptionForm's dictionary key-removal pass before enumerating the remaining TDocumentCProperty keys; the exact business association of those removed keys is not established. The flag is enabled if any remaining key differs from RtlDate under CompareText.

**Next proof required:** validate the post-filter key set on an anonymized matching DOC/CFB + wordConfig fixture and determine the exact target template's key/index. Do not connect the gate to a guessed wordConfig Boolean.

## Required fixture set

The repository currently has parser/unit tests and a captured schema report, but no checked-in anonymized matching pair of a real Almas DOC/CFB template and its exact `wordConfig` containing representative values. The existing documented capture has empty `signData`, so it is insufficient for image/signature validation.

For conclusive per-field mapping, use a privacy-reviewed fixture pair with:
- one plain text field;
- one Base64 text field if present;
- one twin pair;
- one registration/date field;
- one recipient and one CC selection;
- one inline image;
- one external `signData` image;
- matching original DOC/CFB and exact `wordConfig`.

Remove names, letter contents, tokens, receiver identities and signature data before sharing. A metadata-only fixture can validate structure, but value/encoding semantics require synthetic non-sensitive values.

## Implementation guardrails

- Do not infer semantics from exact-name intersections alone.
- Do not use Word custom-property enumeration order as Writer enumeration order.
- Do not globally reverse date components or normalize `concater` to `concator`.
- Do not decode Base64 images as text or coerce binary payloads to Unicode.
- Do not invent `signData` splitting or concatenate fields until the native byte-level behavior is proven.
- Preserve unknown XML attributes and original identifiers.
- Keep diagnostic reports free of document text, field values, receiver data, tokens and image bytes.
- Tests/CI are not run as part of this checkpoint.

## Current conclusion

The next implementation risks are Base64 text/binary differentiation, twin-field error behavior, and mapping the now-recovered native Word destinations onto the actual LibreOffice template objects. These remain investigation priorities, not confirmed fixes for the user's visible field errors.

## User-observed field symptoms and Linux runtime gap — 2026-11-30

The user reports three visible symptoms in the current Almas/LibreOffice test:

- The recipient name appears with excessive spaces or separated words. This may be a Writer bidirectional-text/layout issue (paragraph direction, RTL run properties, alignment, or mixed-script shaping), but it may also be an incorrect recipient value or recipient-selection result. Right alignment alone is not proof of correct RTL behavior.
- The letter registration number is not displayed.
- The letter date is not displayed.

### Confirmed implementation boundary

Static review of the current `feat/writer-field-alignment-audit` branch confirms:

1. `parse_editword_request()` decodes `wordConfig` into structured XML metadata and decodes `wordBody` into the original DOC/CFB bytes.
2. `LibreOfficeAdapter.open_document()` writes and opens those original document bytes in Writer.
3. `apply_custom_property_updates()` exists as a guarded adapter operation, but it requires a caller-supplied mapping of already verified Writer custom-property names to string values.
4. The current `EditWordDocumentService → DocumentCoordinator → LibreOfficeAdapter` request path does not build or apply such a mapping from `request.config.fields`. The parsed EMWAT field values therefore are not currently populated into Writer by this path.
5. `refresh_writer_text_fields()` only refreshes fields after a custom-property batch has been applied; it does not itself discover or populate EMWAT fields.

This is a concrete implementation gap and a strong explanation for missing registration number/date values. It does not yet identify the exact native destination for either field, so no guessed property mapping should be added.

### Separate diagnostic tracks

- **Recipient spacing:** inspect the actual value at the request/config boundary (without logging it), then inspect the target Writer paragraph/text portions for paragraph writing mode, RTL direction, alignment, character properties and mixed Persian/Latin/digit runs. Compare the same sanitized string inserted into a known RTL paragraph versus the imported template location. Do not normalize internal spaces or reverse the string as a workaround.
- **Registration number:** trace its XML field and corresponding Word custom-property/field-code target through native `GetXmlFieldInfo` / `FillField` / special `FillImageField` branches. Determine whether the value is absent, gated, transformed, or written to a non-text destination.
- **Registration date:** follow the same source/destination trace and separately resolve the +0xF0 gate for the observed component-reversal branch. Do not apply date reversal globally.

### Next implementation sequence

1. Reconstruct the native lookup and destination for the registration number/date fields.
2. Establish a safe field-population layer driven by verified mappings, rather than exact-name guesses.
3. Add RTL paragraph/run handling only after confirming the recipient string itself is correct and the imported Writer target is the intended one.
4. Add redacted/synthetic regression fixtures for Persian text, mixed digits, registration number, and date; never include real recipient names or letter content in diagnostics.

No runtime code was changed for these symptoms in this checkpoint. Tests and CI were not run.

## Parallel field investigation — recipient RTL and registration fields — 2026-11-30

A deeper static-analysis checkpoint from the historical `work/template-mapping-inventory` branch was compared against the active feature branch. The findings below are carried forward as evidence, not as a claim that the old branch's runtime code is part of the current feature build.

### Recipient / CC path

- FillPrintOptionForm is at 0x004D1808 and performs a dictionary key-removal/preparation pass. ShowRecAndCcOptionForm is at 0x004D1B30; it reads optional tokenizedReceivers and uses U+2020 DAGGER (†) when constructing the receiver list.
- The four XML-config keys are exactly Receivers, ReceiverDeps, ccReceivers, and ccReceiverDeps. The constructor at 0x004D08B4 initializes four corresponding field slots (names at viewer offsets +0xA8, +0xB8, +0xC8, +0xD8; descriptor pointers at +0xB4, +0xC4, +0xD4, +0xE4). ShowRecAndCcOptionForm contains five direct calls to SetFieldValue: four for the configured fields and one for the tokenizedReceivers optional attribute. Its five collections map to +0x8C Receivers, +0x90 tokenizedReceivers, +0x94 ReceiverDeps, +0x98 ccReceivers, and +0x9C ccReceiverDeps.
- This is a dedicated recipient/CC workflow, not generic text-field substitution. The collection-to-source-group association is mapped, but UI selection/filtering and final text assembly remain unresolved; do not invent further splitting or joining rules.
- The native URL-decoder used by `SetFieldValue` maps `+` to space and percent-decodes `%HH`. Thus a recipient display problem can originate before Writer's layout engine; compare the decoded value and selected recipient structure before changing alignment.

### Native RTL / Persian-number handling

- The historical trace records that after the controller notification path, two values from viewer offset `+0x80` pass through `FixDirectionInFarsiNumericMode` (`0x004563A8`) and helper `0x00456DFC`.
- The same offset is used in the path-normalization/recovery-file path (`.easd/.easz`), so this finding must **not** be misrepresented as proof that recipient names are passed through this helper. The helper's exact input contract and relationship to visible letter text still require call-context proof.
- Added a metadata-only Writer audit for paragraph `ParaAdjust`, `WritingMode/WritingMode2`, and text-run locale/font/weight properties in body, table-cell and frame paragraphs. It never reads paragraph strings or field presentation. This can distinguish right alignment from actual RTL writing mode and mixed Persian/Latin run formatting on a target template.

### Registration number/date destination and transform

- Native `FillImageField` handles more than image insertion. Its logs identify two distinct text destinations: `CustomDocumentProperties[index]` and `Field.Result.Text`; the latter checks whether the Word field is locked.
- When viewer flag `+0xF0` is enabled, the special IDs `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate` enter a special path through `FindWindowExtd` (`0x0045644C`). That helper reverses slash/hyphen-delimited components while preserving separators (e.g. `A/B/C` → `C/B/A`). It is not a general date formatter and must not be applied globally.
- The source of viewer flag +0xF0 is now resolved (see the addendum below). The native destination branch is conditional: a non-recipient field uses CustomDocumentProperties[index] when its exact key is present in the runtime TDocumentCProperty dictionary, otherwise it uses Field.Result.Text. The user's particular DOC/CFB destination and corresponding LibreOffice object remain unverified.

### Active implementation checkpoint

- Added `writer_direction_audit.py` and `LibreOfficeAdapter.inspect_text_direction()` as a read-only diagnostic path. It reports formatting metadata only; it does not mutate the document or log text/value content.
- Added a focused fake-UNO unit test for an RTL paragraph containing Persian and Latin runs. The test has been authored but not executed.
- No automatic field mapping, text normalization, or RTL formatting changes have been enabled.

## 2026-11-30 — viewer +0xF0 special-field gate resolved

A previously downloaded native field-analysis artifact (artifact `14201844295`) includes the full `GetDocFieldName` body and the generic dictionary enumerator helper. This closes the earlier open question about the source of viewer flag `+0xF0`:

1. `GetDocFieldName` resets viewer `+0xF0` to false at `0x004BB990`.
2. It obtains an enumerator for the runtime dictionary at viewer `+0x64` (`TDictionary<UnicodeString,TDocumentCProperty>`) via `0x004D3F24`.
3. Each `TPairEnumerator` pair is read through `0x004D4528`; the key is compared against the literal `RtlDate` at `0x004BBE9C` using `0x00403248` (`System.SysUtils.CompareText`).
4. If **any** dictionary key compares unequal to `RtlDate`, the routine sets viewer `+0xF0` to true at `0x004BB9D4`. The loop advances through `0x004D45CC` (`TPairEnumerator.DoMoveNext`).
5. Therefore the gate is not a registry/config setting. It is derived from the keys currently present in the runtime custom-property dictionary: empty or RtlDate-only → false; at least one non-RtlDate key → true (case-insensitive comparison).

The Python helper `should_enable_native_special_field_transform()` now mirrors this key-based gate as a pure function. It is not connected to production document mutation yet because the Linux runtime still lacks the verified EMWAT-field-to-Writer destination binding. Tests were added but not run.

This supersedes the earlier statements that the source of +0xF0 was unknown. The exact string/value semantics of every `TDocumentCProperty` entry and the mapping of registration fields to Writer targets remain separate questions.

## 2026-11-30 — Recipient fields explicitly use Word Field.Result.Text

The image-field artifact `14204378458` decodes the constants used by `FillImageField` and confirms the branch behavior:

- The three registration/date IDs are `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate`.
- The next four IDs are exactly `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps`.
- In `FillImageField`, these four recipient/CC identifiers branch around the `TDocumentCProperty` dictionary-backed custom-property update path. They proceed through the alternative Word field path, whose native log is `field value stored on Field.Result.Text area.` and whose following COM operation updates the field result.
- Consequently, the recipient spacing symptom is especially relevant to Writer text-field/anchor formatting and bidirectional paragraph/run properties. It is not enough to update a custom property or apply right alignment globally.
- The Writer direction audit now also records text-field service names and only whitelisted known EMWAT `Name` identifiers (`Receivers`, CC variants, and registration/date fields). It still does not read `CurrentPresentation`, field result text, or paragraph strings. This lets a future target-template audit associate EMWAT field runs with their paragraph RTL metadata.

## 2026-11-30 — Native FillImageField destination branch resolved

Artifact 14204378458 contains the complete FillImageField trace at 0x004BC30C:

1. If viewer flag +0xF0 is set, the routine checks LetterRegistrationDate, LetterRegistrationNo, and ProduceDate. For those IDs it applies FindWindowExtd to the incoming value before destination selection.
2. Receivers, ReceiverDeps, ccReceivers, and ccReceiverDeps bypass the dictionary-backed custom-property branch and go directly to Word Field.Result.Text.
3. For other IDs, the routine looks up the field ID in viewer dictionary +0x64. A successful lookup obtains the descriptor's custom-property index and writes CustomDocumentProperties[index]; a miss takes the Field.Result.Text path. The latter path also checks the Word field's locked state.
4. Registration number/date therefore do not have an unconditional destination. Their destination depends on whether the corresponding key is present in the runtime TDocumentCProperty dictionary for that request/document. The Linux request path still does not populate parsed fields into Writer, and the exact target template's key/index remains unverified.

A new pure helper, native_field_target_semantics.native_fill_image_field_destination(), mirrors this branch classification for explicit key sets. It is not connected to document mutation. It deliberately uses exact key membership without case normalization; confirm the Delphi dictionary comparer against a real fixture before treating case behavior as fully verified.

### Recipient workflow correction from artifact 14201844295

- FillPrintOptionForm is 0x004D1808; ShowRecAndCcOptionForm is 0x004D1B30. The latter parses tokenizedReceivers using the dagger separator and prepares option-form data.
- ShowRecAndCcOptionForm is 0x004D1B30. It has five direct SetFieldValue call sites: four correspond to the configured fields Receivers, ReceiverDeps, ccReceivers, and ccReceiverDeps; the additional call handles the optional tokenizedReceivers attribute found while scanning the optional-attribute collection. The five collections at +0x8C through +0x9C are a separate set of runtime collections.
- The five viewer collections are now associated with their data groups from the adjacent SetFieldValue and collection-update call sites: +0x8C Receivers, +0x90 tokenizedReceivers, +0x94 ReceiverDeps, +0x98 ccReceivers, and +0x9C ccReceiverDeps. The finer selection/filtering semantics and exact final rendered string construction remain unresolved.
- This is not enough evidence to reconstruct a receiver string or decide Writer paragraph formatting. Keep receiver payload out of logs and compare decoded structure, selected values, and Writer RTL metadata independently.

The classifier and its unit tests have been added on feat/writer-field-alignment-audit; tests and CI have not been run. No production Writer mutation is enabled.

### Follow-up: ordering of receiver filtering and the +0xF0 gate

The direct-call sites in artifact 14201844295 establish this order inside GetDocFieldName:

1. FillPrintOptionForm (0x004D1808) runs first at call site 0x004BB897. It performs a dictionary key-removal pass through TDictionary.Remove (0x004D3B78); the exact semantic mapping of the removed keys is not established by this trace.
2. GetDocFieldName then derives viewer +0xF0 by enumerating the current dictionary and comparing remaining keys with RtlDate.
3. ShowRecAndCcOptionForm (0x004D1B30) runs afterward at call site 0x004BBA51. It parses the optional tokenizedReceivers attribute and contains five direct SetFieldValue calls: four configured recipient/CC field descriptors plus that optional attribute.

Therefore should_enable_native_special_field_transform() must be given the dictionary key set as it exists after FillPrintOptionForm's key-removal pass. Do not assume that this pass is identical to tokenizedReceivers parsing; the latter is observed in ShowRecAndCcOptionForm, which runs afterward. The helper remains pure and does not perform either operation.

### Collection-to-field association refinement

Reading the five direct SetFieldValue call sites in order together with the immediately following collection writes in ShowRecAndCcOptionForm yields this structural association:

| Viewer collection | Associated input | Evidence path |
|---|---|---|
| +0x8C | Receivers | first field slot at +0xB4, then collection +0x8C |
| +0x90 | tokenizedReceivers optional attribute | optional-attribute name match, SetFieldValue, then collection +0x90 |
| +0x94 | ReceiverDeps | second configured field slot at +0xC4, then collection +0x94 |
| +0x98 | ccReceivers | third configured field slot at +0xD4, then collection +0x98 |
| +0x9C | ccReceiverDeps | fourth configured field slot at +0xE4, then collection +0x9C |

This maps the collection slots to their source groups; it does not yet establish the full UI selection rules, department/receiver concatenation grammar, or exact final Word field text. The implementation must preserve these five source groups independently until those semantics are traced.

### Tokenized receiver fallback and blank-item cleanup

The same ShowRecAndCcOptionForm trace provides an additional deterministic rule:

- If the tokenizedReceivers collection is nonempty, it is kept as supplied.
- If it is empty, the routine walks Receivers in steps of two, concatenates each adjacent pair as item[i] + U+2020 DAGGER + item[i+1], and preserves an odd trailing item by itself.
- After this fallback, the routine removes blank/whitespace-only entries (using System.SysUtils.Trim at 0x00403268) from Receivers, ReceiverDeps, ccReceivers, and ccReceiverDeps. The tokenizedReceivers collection is not passed through that same blank-item cleanup loop.

Added native_receiver_collections.build_tokenized_receivers_fallback() as a pure helper over already-decoded strings. It preserves whitespace and does not mutate input collections; blank cleanup remains a separate native step and is not guessed here. The helper is not wired into the live request path.

## 2026-11-30 — Writer audit coverage and recipient source-shape diagnostics

Native GetDocFieldIndex enumerates the Word Fields collection, resolves each Word field against the active-field list, and calls FillTextField / FillMSWFields as part of field classification. FillTextField itself is a MIME/type dispatcher: it reads XML-field metadata and delegates non-text or unsupported paths to FillImageField; it is not proof of a direct text setter. This is why Linux diagnostics must include actual Writer text-field portions and their containing paragraph, not bookmarks/custom properties alone.

The metadata-only Writer direction audit now also records allowlisted page-style direction/header/footer flags and traverses enabled page-style header/footer text regions. This matters because letter templates can place recipient and registration fields in header/footer areas rather than the body. Reports use anonymous page-style indexes and table-cell ordinals; they do not emit page-style names, table-cell names, paragraph text, field presentation, or field values. The audit records page-style and paragraph writing mode/alignment, run locale/font/direction metadata, and whitelisted EMWAT field identity.

Added receiver_shape_audit.py as a separate privacy-safe diagnostic over already-decoded request values. For only Receivers, ReceiverDeps, ccReceivers, ccReceiverDeps, and optional tokenizedReceivers, it returns lengths/counts and shape flags (spaces, repeated spaces, edge whitespace, tabs/newlines, dagger and plus counts); it never returns or retains source strings. Binary values are reported only by byte length. This can later distinguish source-value whitespace/encoding issues from Writer shaping/layout without logging recipient identities.

Both diagnostics and their focused fake-object tests are authored but not run. Neither is connected to document mutation or production logging.
### CC collection first-item handling

Additional control-flow inspection of ShowRecAndCcOptionForm at 0x004D1B30 establishes a distinct post-cleanup rule:

- ReceiverDeps (+0x94) is trimmed for blank items but does not have a subsequent unconditional first-item removal in this routine.
- ccReceivers (+0x98) is trimmed for blank items; if it remains nonempty, native removes item index 0.
- ccReceiverDeps (+0x9C) follows the same trim-then-remove-index-zero sequence.
- The corresponding first-item removal is not present in the Receivers (+0x8C) or ReceiverDeps (+0x94) cleanup loops.

Added `drop_native_cc_collection_first_item()` to model only the proven post-trim removal. It accepts an already-cleaned collection, preserves all remaining values exactly, and does not infer whether the removed entry is a UI placeholder, aggregate, or other sentinel. The helper is not connected to runtime.

## Metadata-only payload-shape audit — 2026-11-30

A separate diagnostic now summarizes decoded field payload shapes without exposing field identity or content:

- It emits only source ordinal, normalized encoding category, MIME family, decoded text/binary kind, byte/character lengths, an image-declared Boolean, and whether an external parameter is present.
- It intentionally does not emit the field ID, complete MIME type, external parameter name (including `signData`), field value, or payload bytes.
- Base64 decoding continues to produce opaque bytes. No UTF-8 conversion, image decoding, splitting, concatenation, anchor placement, or Writer insertion is inferred.
- This diagnostic can establish whether a decoded field is byte-shaped and whether the schema declares an image family; it cannot prove the native meaning of those bytes. A synthetic fixture with both Base64 text and image payloads plus native call-path evidence remains required.
- The Writer direction audit now also refuses to stringify non-scalar Locale components, closing a secondary metadata-leak path.

The audit is diagnostic-only and is not wired into the production request path. Focused tests are authored; no manual Almas validation is claimed.


## CI verification — 2026-11-30

- The initial Python run exposed two test defects; both were fixed in commit `544c7cd` (correct raw-byte fixture and strict scalar-only Locale rendering).
- Python bridge run `46417146016` passed: 245 passed, 3 skipped, 77 subtests passed.
- LibreOffice UNO integration run `46417146036` passed, including adapter unit and real UNO roundtrip.
- CI success does not replace testing against the user's actual Almas template and Linux desktop. The new payload audit remains diagnostic-only and is not connected to production field writes.


## 2026-11-30 — Native SetFieldValue encoding branches re-traced

The archived native-analysis artifact `14201844295` was downloaded and the complete TD32 procedure for `SetFieldValue` at `0x004BFDB0` was inspected directly.

- The procedure compares the field's `encryption` attribute against two distinct constants and has three separate paths: URL-decoded input, Base64-specific conversion, and direct text assignment.
- The URL-decoding branch begins at `0x004BFDEB` and uses the native URL/string helper sequence (`0x00455314`, `0x00401348`, `0x00403268`, `0x004012F8`, `0x00401488`, `0x00401350`). This is consistent with the previously recovered `+` → space and percent-decoding behavior.
- The Base64 branch begins at `0x004BFE52`: it calls `0x00455108`, then `0x004735D0`, then assigns the returned value through the field interface. `0x004735D0` is a wrapper around `0x004738CC`. This is a separate native conversion pipeline, not the direct equivalent of treating the result of Python `base64.b64decode()` as opaque bytes.
- The fallback branch passes the original field value to the native setter without either conversion.
- The current artifact does **not** by itself prove the semantic type/character encoding of the Base64 result for every field family, nor whether image callers later reinterpret that result as binary/container data. The helper's internal stream/string operations need more caller-context and fixture evidence before changing Linux decoding.
- Therefore the current Linux behavior (Base64 → bytes) remains intentionally unchanged for now. Do not convert Base64 values globally to UTF-8 strings, and do not infer image payload handling from this generic setter alone.

### Consequence for next implementation

The next native trace should follow the Base64 branch's callers into `FillTextField`, `FillImageField`, `FillMSWFields`, and `AddImagesToDoc`, separating ordinary text fields from image/external-parameter fields. A synthetic fixture pair containing Base64 non-ASCII text and image bytes is still required. This is a newly verified native control-flow observation, not a confirmed runtime fix.


## 2026-12-01 — Registration-field destination audit refinement

- Extended `native_word_field_alignment.py` to report the recovered `FillImageField` destination branch for each XML field ID against the ordered Word custom-property keys recovered in the Word field map (kept separate from LibreOffice's imported property inventory).
- The report distinguishes `custom_document_properties` from `field_result_text`; the four recipient/CC IDs remain on the field-result path even if a same-named custom property exists.
- It marks `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate` as candidates for the native component-reversal branch, but explicitly reports that the +0xF0 gate still requires the verified post-filter runtime key set. It does not claim the transform is active.
- Added a synthetic regression case covering registration number, a registration date whose property key does not match the field ID, and the Receivers exception.
- This remains a metadata/audit improvement, not a production field write. No matching real DOC/CFB + wordConfig fixture, Word-vs-Writer rendering comparison, or live Almas run was available; no test execution or CI run is claimed.
