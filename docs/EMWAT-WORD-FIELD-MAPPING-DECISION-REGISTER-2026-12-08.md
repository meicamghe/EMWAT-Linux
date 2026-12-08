# EMWAT Word field mapping — authoritative decision register (2026-12-08)

## Snapshot and authority

- Repository: `meicamghe/EMWAT-Linux`
- Working branch: `release/offline-test-baseline-20261205`
- Audited base commit: `d3cfe35abab18db3fbe24249f10fb16a7b80716b`
- Related pull request: [#12](https://github.com/meicamghe/EMWAT-Linux/pull/12) — open; do not merge as part of this investigation.
- This register is a navigation and decision document. Detailed evidence remains in the linked trace reports. Static disassembly is not a live Almas/Word/LibreOffice acceptance test.

## Decision summary

**Do not enable automatic WordConfig-to-Writer field writes yet.** The bridge has explicit, guarded Writer property-update primitives, but the complete semantic target map and the upstream/native setter dataflow are not established for all field families.

This is not a claim that no Writer write API exists. It means the caller must currently provide a fixture-backed mapping; the bridge must not invent it from field names, XML order, Word COM ordinals, or UNO enumeration order.

## Confirmed implementation surface

| Area | Current status | Boundary |
|---|---|---|
| Request parsing | Implemented | Parses and retains WordConfig XML and field attributes |
| Per-field decoding | Implemented | Applies the field's `encryption` metadata, including URL-encoded and Base64 forms |
| Field catalog / twin parsing | Implemented | Preserves field IDs, duplicates, metadata and the U+2020 (`†`) twin delimiter |
| Explicit text update builder | Implemented | `build_word_config_text_updates()` decodes selected text fields using caller-supplied source-index → target-name mapping; rejects image, external-parameter and unsupported MIME inputs |
| Writer custom-property setter | Implemented as an explicit adapter operation | Updates caller-named custom properties with preflight/rollback safeguards |
| Writer field refresh | Implemented | Refreshes imported Writer text fields after property updates; does not itself assign values or discover targets |
| Automatic Almas field mapping | **Not complete** | No universal, fixture-verified map for all fields |
| Request service integration | **Not complete for WordConfig writes** | Parsing/preservation does not mean the service applies every incoming field to Writer |
| Live Almas roundtrip | Not yet proven | Requires a sanitized matching DOCX + exact request WordConfig + expected result |

Primary implementation files:
- `python/src/emwat_linux/word_config.py`
- `python/src/emwat_linux/word_fields.py`
- `python/src/emwat_linux/word_config_updates.py`
- `python/src/emwat_linux/writer_properties.py`
- `python/src/emwat_linux/writer_fields.py`
- `python/src/emwat_linux/libreoffice_adapter.py`

## Native reverse-engineering facts

### Separate index and dictionary domains

Do not collapse these structures:

- `TWordViwer +0x64`: `TObjectDictionary<UnicodeString,TDocumentCProperty>`; its object layout has `Index` at `+0x04` and `Prop` at `+0x08`.
- `TWordViwer +0x68`: `TDictionary<UnicodeString,TXmlWordConfigField>`; object layout has `Index` at `+0x04`, `Field` at `+0x08`.
- `TWordViwer +0x6C`: `TDictionary<UnicodeString,TXmlWordConfigTwinField>`; object layout has `Index` at `+0x04`, two names at `+0x08/+0x0C`, and `Field` at `+0x10`.

`AddCustomDocPropertiesToDic` at `0x004D1454` populates `+0x68` and `+0x6C`, including splitting twin names on U+2020. It does **not** show insertion into `+0x64`. The routine at `0x004D1148` is `TWordViwer.Destroy` according to VMT/RTTI evidence, not the XML dictionary population method.

Evidence:
- [Dictionary lifecycle](TWORDVIEWER-FIELD-DICTIONARY-LIFECYCLE-2026-12-08.md)
- [Delphi field-object layouts and custom-property split](DELPHI-FIELD-OBJECT-LAYOUTS-AND-CUSTOM-PROPERTY-SPLIT-2026-12-08.md)
- [Document-property map consumers](TWORDVIEWER-DOCUMENT-PROPERTY-MAP-CONSUMERS-2026-12-08.md)

### Text dispatch and setter boundary

- `FillTextField` sends empty descriptors and `text/plain` descriptors to `FillImageField`; non-empty descriptors that are not `text/plain` skip that call.
- This is a dispatch fact only. The currently recovered `Field.Result` / returned-interface calls in `FillImageField` are getter-shaped at the observed callsites. The exact COM setter and complete input-value-to-setter flow are not yet proven.
- `SetFieldValue` at `0x004BFDB0` is a decoding/normalization helper for URL-encoded/Base64/default UnicodeString values; it is not the final Word/Writer COM setter.
- The current strongest lead for the `+0x64` map producer is `FillPrintDocFields` at `0x004CB638`: it constructs `TDocumentCProperty` objects on several branches. The final dictionary insertion dispatch still needs to be followed, including possible indirect/VMT calls.

Evidence:
- [Plain-text mapping boundary](PLAIN-TEXT-FIELD-MAPPING-BOUNDARY-2026-12-08.md)
- [FillTextField call-chain reassessment](FILLTEXTFIELD-CALLCHAIN-REASSESSMENT-2026-12-08.md)
- [FillImageField COM/dataflow boundary](FILLIMAGEFIELD-COM-DISPATCH-DATAFLOW-BOUNDARY-2026-12-08.md)
- [SetFieldValue native trace](WORD-SETFIELDVALUE-NATIVE-TRACE-2026-12-08.md)

### Date / registration-number compatibility

- The native special fields are `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate`.
- The transform reverses slash/hyphen-separated components, preserving delimiters; it is not a locale-aware date parser.
- The native `+0xF0` gate is enabled when a remaining `TDocumentCProperty` key equals `RtlDate` case-insensitively **after both** `FillPrintOptionForm` and `FillPrintDocFields` have run.
- The Python compatibility predicate is covered by regression tests but is not wired into Writer mutation pending a matching fixture.
- `letterId` remains distinct from `LetterRegistrationNo`. No global date reversal is allowed.

Evidence:
- [GetDocFieldName filter sequence and +0xF0 gate](GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md)
- `python/src/emwat_linux/native_field_value_transforms.py`
- `python/tests/test_native_field_value_transforms.py`

## Conflicting/stale documentation policy

The following newer reports are authoritative where they conflict with older wording:

1. `FILLTEXTFIELD-CALLCHAIN-REASSESSMENT-2026-12-08.md` and `FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md` supersede the old `text/plain` branch paragraph in `WORD-FIELD-INDEX-AND-FILL-CALLFLOW-2026-12-05.md`.
2. `TWORDVIEWER-FIELD-DICTIONARY-LIFECYCLE-2026-12-08.md` and `DELPHI-FIELD-OBJECT-LAYOUTS-AND-CUSTOM-PROPERTY-SPLIT-2026-12-08.md` supersede the stale `0x004D1148 = AddXmlWordConfigFieldsToDic` interpretation. It is the destructor.
3. `GETDOCFIELDNAME-FILTER-SEQUENCE-AND-F0-GATE-2026-12-08.md` supersedes earlier descriptions of the `+0xF0` condition and timing.
4. `PROJECT-STATUS.md` is a historical 2026-11-28 checkpoint, not the current release status.

Do not delete historical reports; preserve them as evidence history and link to the correcting addenda.

## Active parallel validation snapshot

At the time this register was prepared for commit, the latest observed branch head was `d3cfe35abab18db3fbe24249f10fb16a7b80716b`.

For that head:
- Python bridge transport: success — [run 48018955569](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955569)
- GTK desktop smoke test: success — [run 48018955495](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955495)
- Linux Debian package build/install/upgrade/remove: success — [run 48018955371](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955371)
- Ubuntu 26.04 offline installer: in progress at last poll — [run 48018955377](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955377); bundle build and test-image preparation had completed, network-disabled installation and artifact upload were pending.
- WordViewer runtime-map trace: in progress at last poll — [run 48018949856](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018949856); full procedure/caller/pointer trace completed, class/dictionary insertion scan was underway, followed by focused disassembly output and artifact upload.

A previous completed regression run recorded in the gate report passed **371 tests, 10 skipped, 359 subtests**, and Native C++ **5/5**. This is not a claim that all tests for the newer head have completed.

## Next execution order

1. Finish and inspect artifact from run `48018949856`: read all `FillPrintDocFields` constructor sites and identify whether/how the `+0x64` dictionary insertion occurs. Resolve indirect/VMT dispatch before naming it.
2. If `FillPrintDocFields` inserts into `+0x64`, document the key/value/index source and removal/reconciliation semantics; if not, follow constructor pointer references and the remaining LoadDocument loop without assuming the producer.
3. Resolve WordXP type-library interfaces for `Field +0x40`, returned interface `+0x20`, `Field +0x38`, and document-interface `+0x2F0/+0x2EC`; identify a setter only when the receiver, slot and input value are all established.
4. Complete current offline installer run and inspect the uploaded artifact; keep LibreOffice external (already installed on target), and preserve optional user-supplied `fonts/` installation behavior.
5. For actual Writer mapping, obtain one sanitized DOCX and its exact matching WordConfig from the same Almas request. Build an explicit fixture table of field ID, twin members, MIME/encoding, Word destination, Writer destination, expected visible value and roundtrip result.
6. Only after fixture-level tests pass, connect the explicit update builder to the request/service path. Add regression tests for duplicate IDs, empty values, special recipient/CC fields, twin fields, image/signature fields, and the gated date/number transforms.

## Release boundary

This register does not approve PR merge, claim complete Almas compatibility, or claim physical printer/scanner acceptance. Keep the existing working service/offline installer baseline intact. Do not bundle LibreOffice. Do not add Wine as a dependency or workaround.
