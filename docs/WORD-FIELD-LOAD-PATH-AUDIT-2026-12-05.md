# EMWAT Word field loading path audit — 2026-12-05

## Scope

Read-only audit of the current Ubuntu 26.04 bridge branch after the report
that some fields which previously loaded are now blank. This audit does not
change runtime behavior and does not include any Almas site address.

## Confirmed request path

1. `parse_editword_request` reads `wordConfig` and `wordBody`.
   - `wordConfig` is Base64-decoded and parsed as XML.
   - `wordBody` is Base64-decoded into the original Word document bytes.
   - `signData` and auxiliary parameters such as `letterImages` remain opaque
     strings at this boundary.
2. `parse_word_config` preserves every field node, its XML attributes, its
   text, duplicates, and original order.
3. `decode_word_fields` decodes each field according to its own
   `encryption` attribute. It does not choose a Writer destination.
4. `resolve_external_parameter_bindings` binds `paramId` to an exact outer
   request parameter and records presence/metadata. It intentionally does
   not split, concatenate, decode, or apply the payload.
5. `LibreOfficeAdapter.open_document` opens `wordBody` in Writer and captures
   read-only inventories. It does not automatically apply parsed WordConfig
   text fields, image fields, or external parameter payloads.
6. Text updates require an explicit field-index-to-Writer-property map via
   `apply_word_config_text_fields`. Image updates likewise require an
   explicit evidence-backed target map. Neither map is inferred during normal
   document open.

## What this establishes

- The parser tests cover preservation of field order/duplicates, URL-encoded
  text, Base64 image bytes, and exact external-parameter binding.
- The adapter tests explicitly verify that open-time inventories are
  read-only and that config fields remain unassociated when no verified
  Writer target is known.
- Therefore this branch's normal open path is not a complete implementation
  of WordConfig-to-Writer field population. It can open the Word body while
  leaving some fields unapplied.
- This is a confirmed capability gap in the current branch, but it does not
  by itself prove the cause of the user's newly observed regression. A prior
  working package may have had a different field mapping or may have relied
  on a particular template's embedded field results.

## Recovered native destination rules

The historical native trace establishes the following behavior specifically
inside `FillImageField`:

- `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps`
  bypass the custom-property dictionary and use Word `Field.Result.Text`.
- Other field IDs use `CustomDocumentProperties[index]` when the exact ID is
  present in the runtime `TDocumentCProperty` dictionary; otherwise they use
  `Field.Result.Text`. The latter path checks the Word field's locked state.
- The Python helper `native_fill_image_field_destination()` now mirrors this
  branch for an explicitly supplied key set. It is a classifier only and is
  not wired to Writer mutation.
- Word custom-property entry `i` is paired with `wordConfig.fields[i]`.
  The original unsplit Word property name is the dictionary key; the XML
  field `id` is a separate identity. This native Word index relation does
  not prove that LibreOffice imports properties in the same order.

## Native date/number transform gate

The native component-reversal behavior is limited to
`LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate`.
The source and exact condition of the internal `+0xF0` flag are now
recovered from `GetDocFieldName` at `0x004BB81C`. The method calls
`FillPrintOptionForm` at `0x004D1808`, then `FillPrintDocFields` at
`0x004CB638`, before enumerating the remaining `TDocumentCProperty`
dictionary at `self+0x64`. For each remaining key it calls Delphi
`CompareText` against `RtlDate`; when the comparison returns zero
(equal), it sets `self+0xF0` to true. Thus the gate is enabled when at
least one post-filter key equals `RtlDate` case-insensitively—not when
a key differs from it.

The pure helper `should_enable_native_special_field_transform()` now mirrors
that equality condition. Its caller must provide the key set after both
removal passes. It must not use raw XML IDs or LibreOffice custom-property
inventory as a substitute. The helper and transform remain disconnected from
document-open and Writer mutation because the affected template's post-filter
keys and actual Writer targets are not yet verified.

## Regression-isolation plan

Before changing runtime mapping:

1. Identify 2–3 exact blank field IDs and one field that still loads.
2. Obtain a sanitized failing Word document and its matching captured
   `wordConfig` (same request/session). Do not share credentials, signatures,
   personal data, or the Almas page address.
3. Compare field ID, value presence, `mimetype`, `encryption`, `paramId`,
   `separator`, `concater`, and `concator` metadata.
4. Compare the document's actual Writer custom properties, DOCPROPERTY codes,
   bookmarks/text fields, and image anchors against the read-only inventories.
5. Determine whether each blank field is:
   - absent/empty in the incoming WordConfig,
   - present but decoded incorrectly,
   - backed by an external parameter not yet applied,
   - present in Word but lacking a verified Writer destination, or
   - present in Writer but not refreshed/rendered.
6. Add a fixture-backed regression test for the exact failure before wiring
   any new mapping. Never use field enumeration position alone as proof of
   semantic mapping.

## Safety boundary

Do not enable the date/letter-number component reversal globally. The gate
condition is recovered, but the affected template's post-filter Word key set
and Writer target mapping are not. Do not guess `concater`/`concator`
equivalence or `signData` concatenation semantics.

## Current conclusion

Request parsing and field decoding are implemented; automatic population of
all WordConfig fields into Writer is not. Native Word destination selection
and the date/number gate are now modeled as isolated, tested classifiers, but
the exact LibreOffice mapping and the real Almas regression remain open.


## Historical branch cross-check — 2026-12-05

A read-only comparison was made against
`work/registration-field-destination-audit-2026-12-01` to check whether a
previous adapter implementation automatically populated WordConfig fields.
That branch's `LibreOfficeAdapter.open_document` also opened the document
without applying `request.config`; it contained document lifecycle and
Writer inspection logic, not an automatic EMWAT field-to-Writer mapping.
The current branch makes the same boundary explicit and adds Stage-A
inventories plus opt-in, explicit-map update APIs.

This comparison does not establish that every older release or user-side
working archive behaved identically. It only rules out an automatic mapping
in the inspected historical audit branch. Therefore, do not describe the
current blank fields as a regression introduced by the latest adapter change
without a known-good document/config fixture or a specific older release that
demonstrably populated those same fields.

The next decisive evidence remains a sanitized failing DOC/DOCX paired with
the exact same request's `wordConfig`, plus the identity of at least two
fields that are blank and one field that still loads.


## Additional native field-index evidence — 2026-12-05

A fresh pass over the checked-in `EmwatMethods.bpl1-strings.txt` string table found two distinct native diagnostic formats:

- `field[%d]: "%s", xmlfidx: %d, isInDoc:%s.`
- `field[%d]: "%s", xmlidx: %d, isTwin: %s, twin name: %s .`

The same string cluster contains the messages `field locked.`, `field value stored on Field.Result.Text area.`, and `"%s" field value stored in CustomDocumentProperties[%d]`. This reinforces that the native path tracks multiple index domains and has separate result-text and custom-property destinations. It is not safe to treat a Word Fields collection index, a WordConfig XML field index, and a custom-property collection index as interchangeable.

This is string-table evidence only: the exact callsite/control-flow association for each format still requires disassembly. The next static-analysis target is the data flow from `GetDocFieldIndex` through the two index variables into `FillTextField` / `FillImageField`, including the branch that marks `isInDoc` and the locked-field check. No runtime mapping was changed based on these strings.


### Native method-signature cross-check

The same BPL string/symbol inventory exposes these decorated method signatures:

- `TWordViwer.FillField(Document, IXMLFieldType, Word.Field, UnicodeString, UnicodeString)`
- `TWordViwer.FillImageField(Document, Word.Field, UnicodeString, TStringList, Boolean, Integer)`
- `TWordViwer.AddImagesToDoc(Word.Fields, Integer, Integer, UnicodeString, IXMLFieldType)`
- `TWordViwer.GetXmlFieldInfo(UnicodeString, ... out UnicodeString, out IXMLFieldType)`
- `TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString)`

This confirms the native implementation has an explicit per-field operation receiving both an XML field descriptor and a concrete Word Field COM object. The Linux adapter currently has no equivalent verified Word-Field-to-Writer-object resolver. This is a more precise target than attempting to populate every Writer object by matching names. The argument meanings and exact call ordering still require disassembly; the decorated signatures alone do not prove which arguments carry values or flags.


## Read-only OOXML inspection lane — 2026-12-05

A new diagnostic module, `python/src/emwat_linux/docx_ooxml_inspector.py`, inventories DOCX field instructions and structural identifiers without exposing document content. It reads `word/document.xml`, headers, footers, footnotes/endnotes, and `docProps/custom.xml` directly from the ZIP package without extracting files. It records complex `w:fldChar`/ `w:instrText` fields, simple `w:fldSimple` fields, bookmark names, content-control tags/aliases, and custom-property names. Displayed field results, ordinary document text, custom-property values, image bytes, and relationship targets are intentionally excluded.

This provides a reproducible next-step diagnostic when a sanitized DOCX becomes available: compare its actual OOXML field-code identifiers against the request's WordConfig IDs and the Writer structural inventory. It is not a field mapper and does not change document contents. Synthetic tests cover complex/split field instructions, simple fields, bookmarks, content controls, custom-property names, and privacy boundaries.

Limitations: a complex field instruction is reconstructed from its instruction-text fragments; field result text is not read. This inventory does not resolve nested field semantics, content-control data bindings, image relationships, or Word-to-Writer object identity. It must not be used to auto-populate fields.


## Letter number identifier clarification — 2026-12-05

The captured base WordConfig catalog contains a distinct exact identifier `letterId`; the project classification records it under `registration_metadata`. Treat `letterId` as the letter number, as clarified by the project owner. Do not silently substitute `LetterRegistrationNo` for it or treat `letterId` as a generic relationship ID. The catalog regression test now asserts this classification. This semantic clarification does not yet prove the corresponding Writer target or whether both identifiers appear in every template.

## Native field-loop diagnostics — 2026-12-05

A further scan of the BPL string table found field-loop diagnostic messages:

- `field[%d]: "%s" skiped by business.`
- `field[%d]: "%s" skiped by repeated process.`
- `field[%d]: "%s" skiped. due to exception.`
- `Field "%s" of Twin fields not found in Doc.`
- `ABORT filling and exit. twin field "%s" not found for field[%d].`
- `ABORT filling block and exit. due to unsuccessfull fill on fieldsArray[%d].`

This suggests the native pipeline has explicit business-skip, duplicate/repeat-skip, exception-skip, and twin-partner failure paths; at least one twin lookup failure can abort filling rather than merely leave one field empty. These strings are diagnostic evidence, not proof that every message belongs to the same loop or is reachable for the user's current template. The next code-level comparison should distinguish fields skipped intentionally from fields whose Writer target was never populated. Do not copy native abort behavior into the Linux bridge without confirming the precise caller and block scope.

The letterId identifier is separately clarified above as the letter number. Keep it distinct from LetterRegistrationNo until the native field-loop identity and template-specific mapping show whether both are used together.

## Native index/fill call-flow crosswalk — 2026-12-05

A focused disassembly pass now connects the previously separate field-index and field-fill routines. See [WORD-FIELD-INDEX-AND-FILL-CALLFLOW-2026-12-05.md](WORD-FIELD-INDEX-AND-FILL-CALLFLOW-2026-12-05.md) for the address-level trace and decoded-byte limits.

Important corrections:

- `FillField` at `0x004BC2C4` only appends a UnicodeString to an internal `TWordViwer+0x60` array in its complete 70-byte body. It is not evidence of a Word/Writer field setter.
- `FillTextField` at `0x004BC980` conditionally dispatches to `FillImageField` when the descriptor is not `text/plain`; plain-text handling remains a separate unresolved path.
- `GetDocFieldIndex` enumerates Word Fields and calls `FillMSWFields` in three branches. `FillMSWFields` maintains two internal arrays at `TWordViwer+0xE8` and `+0xEC`; these are not Writer property indices.
- The exact signer-like regex skip branch is now recorded. It must not be interpreted as global omission of signer images because a separate image insertion path exists.

This advances the native Word-side call-flow reconstruction but does not establish a LibreOffice UNO destination map. No production field mapping or document-open behavior was changed.
