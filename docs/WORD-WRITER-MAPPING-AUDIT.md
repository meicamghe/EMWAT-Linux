# Word ↔ Writer property alignment audit

`audit_writer_property_alignment()` compares Word CustomDocumentProperties
captured in native enumeration order with Writer's UNO custom-property
metadata. It reports exact, case-sensitive name intersections and unmatched
names, plus names observed on Writer `DocInfo.Custom` text fields.

This is an inventory aid, not an automatic mapping:
- exact-name intersection is a candidate, not proof of semantic equivalence;
- Word COM and UNO enumeration order are not assumed equivalent;
- no property values, letter text, or image data are read;
- case-only candidates are reported only when the case-folded name is unique on both sides; they remain review hints, never automatic mappings;
- ambiguous case-fold collisions are omitted rather than guessed;
- no positional matching or fuzzy matching is performed.

Validate candidates against anonymized real templates and field-result behavior
before enabling writes for any mapped EMWAT field.


## Runtime wiring boundary — 2026-11-20

The current request path parses `wordConfig` and retains its field nodes, but it does **not** yet apply those fields to Writer:

1. `parse_editword_request()` decodes and parses `wordConfig`, while preserving `signData` as opaque text.
2. `EditWordDocumentService.process()` passes the resulting request to `DocumentCoordinator`.
3. `LibreOfficeAdapter.open_document()` opens the input document and explicitly documents that request config is not applied.
4. `decode_word_fields()`, `build_word_custom_property_field_maps()`, `inspect_writer_document()`, and `apply_custom_property_updates()` are available as separate analysis/adapter operations, but the current service does not compose them into an automatic mapping-and-write step.

Therefore the green UNO roundtrip proves document open/close/export and the synthetic response path; it does not prove that an incoming Almas `wordConfig` populates all corresponding Writer fields. Do not describe the current integration as a complete EMWAT document-editing workflow.

### Safe next integration gate

Before enabling automatic field writes, obtain a sanitized real Word fixture plus its matching `wordConfig` and expected output. Establish, for that fixture:

- the actual Word custom-property enumeration order used by the native implementation;
- the corresponding Writer custom-property names and order after import;
- exact field-to-property associations, including twin identifiers and empty values;
- URL-encoded text, Base64 image bytes, MIME types, and external `signData` bindings;
- visible field refresh behavior after updates;
- output roundtrip equivalence for text, images, bookmarks, and signatures.

Until this fixture exists, keep property updates explicit and exact-name-only. Do not auto-create properties, infer positional alignment from Writer metadata order, or guess `signData` concatenation.


## Indexed signer catalog ordering hardening — 2026-11-23

The indexed signer-slot audit now records each recognized field's actual
input position in a single pass. This preserves repeated occurrences of an
identical field ID in their original order and avoids the previous repeated
`field_ids.index()` scan (quadratic behavior on large catalogs). This is still
structural evidence only: duplicate IDs remain visible for investigation, no
missing field is synthesized, and no Word-to-Writer mapping is inferred.
A regression test covers an interleaved duplicate signer field.


## Native field pipeline evidence updates — 2026-12-08
- [TWordViwer +0x64 consumer inventory](TWORDVIEWER-DOCUMENT-PROPERTY-MAP-CONSUMERS-2026-12-08.md): adds the confirmed `GetDocFieldName`, `FillPrintOptionForm`, and destructor cleanup path while keeping the map producer unresolved.
- [LoadDocument Word-field enumeration and image/TIFF handler](LOADDOCUMENT-WORD-FIELD-ENUMERATION-AND-IMAGE-TIF-HANDLER-2026-12-08.md): separates the Word `Fields` scan and `image/tif`/base64 handler from the unresolved `+0x64` document-property map producer.
- [GetDocFieldName filter sequence and +0xF0 gate](GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md): corrects the native gate to equality with `RtlDate` after both `FillPrintOptionForm` and `FillPrintDocFields`; the pure predicate and regression tests were corrected accordingly.

The following follow-up notes supersede earlier control-flow assumptions and
separate configuration lookup, value normalization, object layout, and
document access. The dictionary lifecycle note also corrects the stale TD32
label at `0x004D1148`: VMT/RTTI metadata identifies it as `TWordViwer.Destroy`,
not `AddXmlWordConfigFieldsToDic`.

- [FillTextField control-flow correction](FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md):
  `text/plain` and empty descriptors reach `FillImageField`.
- [FillImageField COM/dataflow boundary](FILLIMAGEFIELD-COM-DISPATCH-DATAFLOW-BOUNDARY-2026-12-08.md):
  current callsites show access/dispatch shapes, not a proven generic text
  setter.
- [TWordViwer dictionary lifecycle](TWORDVIEWER-FIELD-DICTIONARY-LIFECYCLE-2026-12-08.md):
  distinguishes the `+0x64` document-property object map from the
  `+0x68` configured-field map and `+0x6C` twin-field map.
- [Delphi field-object layouts and custom-property split](DELPHI-FIELD-OBJECT-LAYOUTS-AND-CUSTOM-PROPERTY-SPLIT-2026-12-08.md):
  records exact VMT field offsets for `TDocumentCProperty`,
  `TXmlWordConfigField`, and `TXmlWordConfigTwinField`; also documents
  the U+2020 twin-name split and confirms that AddCustomDocPropertiesToDic
  fills only `+0x68` and `+0x6C`, not the still-unresolved `+0x64` map.
- [WordConfig XML field attributes](WORDCONFIG-XML-FIELD-ATTRIBUTES-AND-WRITER-INPUTS-2026-12-08.md):
  records the generated `Id`, `Mimetype`, `Encryption`, `Separator`,
  `Concator`, `ParamId`, and `IsNew` property surface.
- [SetFieldValue encoding role](SETFIELDVALUE-ENCODING-AND-CALLER-ROLE-2026-12-08.md):
  documents conditional `urlencoded` / `base64` transforms and confirms
  this helper is not the final document writer.

These updates are static reverse-engineering evidence only, with one pure
compatibility predicate corrected against the decoded native branch. The
predicate remains disconnected from Writer mutation. No automatic production
field mapping was enabled and no live Word/Almas/Ubuntu/LibreOffice regression
was run. Keep `letterId` separate from `LetterRegistrationNo`, and do not
enable global date reversal based on these findings.

## Plain-text dispatch and mapping boundary — 2026-12-08
- [Plain-text field mapping boundary](PLAIN-TEXT-FIELD-MAPPING-BOUNDARY-2026-12-08.md): consolidates the corrected `text/plain` dispatch, clarifies that no general Word/Writer text setter is proven, records the current bridge wiring boundary, and lists the fixture-level proof required before enabling writes.


## Native +0x64 producer resolution — 2026-12-08

The latest static trace resolves the `TDocumentCProperty` map producer: `FillPrintOptionForm` and `FillPrintDocFields` insert key/object pairs into `TWordViwer+0x64`. It also corrects the actual body semantics of the generic lookup helpers: `0x004D3DF8` is ContainsKey, `0x004D34B0` is GetItem, and `0x004D3B78` is Add, despite the stale TD32 labels. This advances the Native map lifecycle but does not establish a general Word COM text setter or a complete UNO mapping. See [the producer and generic method-semantics correction](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).
