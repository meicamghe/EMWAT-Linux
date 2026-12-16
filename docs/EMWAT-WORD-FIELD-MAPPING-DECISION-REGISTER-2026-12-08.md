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
| Writer text-range setter | Implemented as an explicit adapter operation | `apply_word_config_text_ranges()` applies decoded text to caller-supplied UNO `XTextRange` objects with preflight and rollback compensation; no automatic target discovery |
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
- The Office 10 WordXP.pas crosswalk resolves the call sequence as `Field.Get_Result` (+0x40) → `Range.Set_Text(value)` (+0x20) → `Field.Set_Locked(True)` (+0x38). This is the proven native plain-text setter for empty and `text/plain` descriptors.
- `SetFieldValue` at `0x004BFDB0` is a decoding/normalization helper for URL-encoded/Base64/default UnicodeString values; it is not the final Word/Writer COM setter.
- The `+0x64` producer is resolved: `FillPrintOptionForm` and `FillPrintDocFields` both insert `TDocumentCProperty` objects. `FillPrintDocFields` has four insertion callsites; `FillPrintOptionForm` has one. The wrapper at `0x004D3B78` inserts via `DoSetValue` and behaves as Add despite its TD32 Remove label. See [the full body-level correction](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).
- `FillImageField` has two destination-labelled branches after consulting `TWordViwer+0x64`: one diagnostic names `CustomDocumentProperties[index]` and returns early; the other executes the proven `Field.Result.Text` setter. The `+0x64` diagnostic is not proof of a custom-property assignment. Earlier probes at `0x004CCB38`–`0x004CCBA0` were not valid string starts; exact `Index`/`Prop` format strings remain open. See [native write destination branches](WORD-FIELD-WRITE-DESTINATION-BRANCHES-2026-12-08.md) and [Word XP type-library setter trace](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).

Evidence:
- [Word document protection fallback trace](WORD-DOCUMENT-PROTECTION-FALLBACK-TRACE-2026-12-08.md)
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

## Completed CI and artifacts

All five workflows completed successfully for audited code head `d3cfe35abab18db3fbe24249f10fb16a7b80716b`:

- Python bridge transport: success — [run 48018955569](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955569)
- GTK desktop smoke test: success — [run 48018955495](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955495)
- Linux Debian package build/install/upgrade/remove: success — [run 48018955371](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018955371)
- Ubuntu 26.04 offline installer: success — [run 48025106932](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48025106932). The job validated scripts/systemd, built the dependency-complete bundle, prepared a test image with the pre-existing LibreOffice Writer, installed in a clean container with networking disabled, and uploaded the artifact.
  - Artifact: `emwat-linux-offline-ubuntu-26.04-amd64`
  - Artifact ID: `16152246292`
  - Size: 147,748,994 bytes (~141 MiB)
  - Downloaded and inspected: 229 Debian packages; zero `libreoffice*.deb` packages; SHA256SUMS verification passed.
  - ZIP SHA-256: `8db533364a3d9ffc757087efe69b060055dcb32e935c8c82da16beb6e3883740`
  - [Open run and download artifact from the Actions page](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48025106932)
- WordViewer runtime-map trace: success — [run 48018949856](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018949856). Full procedure/caller/pointer tracing, class/dictionary insertion scan, runtime string decoding, focused disassembly output, and artifact upload all completed.
  - Artifact: `emwat-wordviewer-runtime-maps`
  - Artifact ID: `16149810237`
  - Size: 124,713 bytes
  - [Open trace run and inspect/download its artifact](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48018949856)

The extended trace artifact has been downloaded and inspected. It resolves the `+0x64` producer and the actual Add/ContainsKey/GetItem body semantics. It does not resolve the final Word COM setter or the full input-value-to-setter flow; workflow success is not proof of those remaining semantic conclusions.

### Important target compatibility check — LibreOffice UNO ABI

The downloaded offline artifact was inspected directly. It includes `python3-uno` but no `libreoffice*.deb` packages, as intended. However, the packaged `python3-uno` requires exactly:

```
libreoffice-core (= 4:26.2.7.3-0ubuntu0.26.04.1)
or libreoffice-core-nogui (= 4:26.2.7.3-0ubuntu0.26.04.1)
```

The installer deliberately aborts if the target's installed core does not match. The CI test passed because its test image was prepared with a matching Writer/core package snapshot; this does not establish compatibility with every Ubuntu 26.04 desktop installation. A previously recorded project test environment had LibreOffice 26.2.6.3, which would not satisfy this artifact's 26.2.7.3 exact dependency if that is still the target version. Verify the target's actual installed version before using this archive; do not bypass the guard or bundle LibreOffice silently.

See [offline bundle ABI compatibility](UBUNTU-26.04-OFFLINE-BUNDLE.md#libreoffice--python3-uno-abi-compatibility).

A previous completed regression run recorded in the gate report passed **371 tests, 10 skipped, 359 subtests**, and Native C++ **5/5**. This count belongs to that recorded run and is not inferred from the five workflow statuses above.

## Next execution order

1. Trace the COM source semantics for the four `FillPrintDocFields` insertion branches and the `FillPrintOptionForm` branch. Record exactly where each key string, `Index`, and `Prop` value originates; do not infer COM property names from stack locals.
2. Resolve WordXP type-library interfaces for `Field +0x40`, returned interface `+0x20`, `Field +0x38`, and document-interface `+0x2F0/+0x2EC`; identify a setter only when the receiver, slot, and input value are all established.
3. Resolve the WordXP vtable members and input-value sources in both `FillImageField` destination branches; correct the `0x004CCBxx` string decoding before claiming `Index`/`Prop` format semantics.
4. Resolve the target LibreOffice / `python3-uno` ABI mismatch before using the current offline archive. The artifact includes `python3-uno` requiring exact LibreOffice core version `4:26.2.7.3-0ubuntu0.26.04.1`; the target's previously recorded LO version was 26.2.6.3. Keep LibreOffice out of the bundle; rebuild against the actual target package version or plan an explicitly approved matching offline LO update.
5. For actual Writer mapping, obtain one sanitized DOCX and its exact matching WordConfig from the same Almas request. Build an explicit fixture table of field ID, twin members, MIME/encoding, native key, `Index`, `Prop`, Word destination, Writer destination, expected visible value and roundtrip result.
6. Only after fixture-level tests pass, connect the explicit update builder to the request/service path. Add regression tests for duplicate IDs, empty values, special recipient/CC fields, twin fields, image/signature fields, and the gated date/number transforms.

## Release boundary

This register does not approve PR merge, claim complete Almas compatibility, or claim physical printer/scanner acceptance. Keep the existing working service/offline installer baseline intact. Do not bundle LibreOffice. Do not add Wine as a dependency or workaround.


## Latest native-map resolution — 2026-12-08

The previously open `+0x64` producer task is closed at the static-analysis level. `FillPrintOptionForm` and `FillPrintDocFields` both insert `TDocumentCProperty` entries. The old TD32 labels for the relevant generic helpers are misleading: `0x004D3B78` = Add, `0x004D3DF8` = ContainsKey, and `0x004D34B0` = GetItem by body behavior. The remaining reverse-engineering work is the exact COM interface/property semantics and the final text setter/value dataflow, not discovery of the +0x64 producer. See [the detailed correction](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).


## Active-field parser resolution — 2026-12-08

The new trace also resolves the active-field helper boundary: `+0x60` is a dynamic array of strings; `FillField` appends to it; `AddFieldInActivefields` checks membership; and `FindFieldInActivefields` extracts the property-name token from a Word `DOCPROPERTY` field-code string (or returns the input unchanged when no `DOCPROPERTY` token exists). `FillPrintDocFields` uses that normalized token as the key in `+0x64`. `FillImageField` consumes its caller-supplied key and reads the mapped `Index`; it does not itself call the parser. See [the active-field parser and COM boundary report](WORD-ACTIVE-FIELD-INDEX-AND-DOCPROPERTY-PARSER-2026-12-08.md).


## +0x68 / +0x6C dictionary and print-value resolution — 2026-12-08

The WordConfig/TwinField maps are now body-traced:
- `AddCustomDocPropertiesToDic` populates `+0x68` and `+0x6C` through the Add-like wrappers at `0x004D531C` and `0x004D68D4` (both carry TD32 Remove labels but require a missing key and call DoSetValue).
- `GetXmlFieldInfo` consumes `+0x68` through `0x004D559C` (ContainsKey) and `0x004D4C54` (GetItem); the returned field object's `Index` is read at `+0x04`.
- `GetXmlFieldInfo` consumes `+0x6C` through `0x004D6B54` (ContainsKey) and `0x004D620C` (GetItem); the returned TwinField object's `Prop` at `+0x08` is compared with the current field name.
- `SetFieldValue` normalizes URL-encoded/Base64 values into WordConfig field objects. `StoreFieldValuesForPrint` checks the encoding labels `urlencoded` and `base64`; `TWrapRecord.LineCount` invokes it six times.
- These are WordConfig object-storage and mapping operations, not proof of a Word COM text setter.

See [the full +0x68/+0x6C helper report](WORDCONFIG-DICTIONARY-HELPER-SEMANTICS-2026-12-08.md) and [the print-record value trace](WORDCONFIG-FIELD-VALUE-STORE-AND-PRINT-RECORD-TRACE-2026-12-08.md).


## Confirmed native plain-text setter — 2026-12-08

The Office 10 WordXP.pas import declaration resolves the previously
unidentified COM slots in FillImageField:
- Wordxp.Field +0x40 = Get_Result (returns Range);
- Wordxp.Range +0x20 = Set_Text (takes the prepared WideString);
- Wordxp.Field +0x38 = Set_Locked (called with -1 / True).

The string argument is pushed before Get_Result and consumed by Range.Set_Text.
The empty/text/plain FillTextField dispatch therefore has a confirmed native
plain-text writer. The +0x64 map hit that logs
CustomDocumentProperties[index] returns early; it is not proof of a custom
property write. The remaining gaps are full XML field ID/value-to-Word.Field
association, exact semantics of the extra +0x2F0/+0x2EC calls, and the
equivalent UNO Writer target mapping. See
[the type-library setter trace](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).


## Superseding correction — native setter and protection callsites (2026-12-08, branch head 0d61bd0)

This addendum supersedes the earlier wording above that described the FillImageField calls as getter-shaped or the native text setter as unresolved. The Office 10 WordXP.pas IID/vtable crosswalk and the BPL callsite establish:

- `Wordxp.Field +0x40 = Get_Result`, returning a Range interface.
- `Wordxp.Range +0x20 = Set_Text`, consuming the prepared WideString.
- `Wordxp.Field +0x38 = Set_Locked(True)`.
- The empty and `text/plain` FillTextField dispatches reach this setter sequence.
- A hit in the separate `TWordViwer+0x64` map logs `CustomDocumentProperties[index]` and returns early; that branch is not a custom-property setter.
- The alternate route calls `_Document.Unprotect` (+0x2F0), performs the same text write, then calls `_Document.Protect` (+0x2EC). The Protect argument positions are known: Type is +0xFC, NoReset is the local OleVariant at [EBP-0x48], Password is +0x100. `0x00403550` resolves to `@System@Variants@EmptyParam$qqrv`, so NoReset is the omitted optional-argument sentinel. `RollBackOriginalOptions` reads `_Document.Get_ProtectionType` at slot `+0x13C` into +0xFC. The password OleVariant uses `gamsign` first and `Gam7.5.` as fallback. A separate branch protects with Type 3 and logs read-only mode; Word's enum maps 3 to `wdAllowOnlyReading`.

The Linux adapter's explicit rollback-compensated UNO `XTextRange` primitive and real bookmark save/export/reopen test establish that a low-level Writer range can be written. They do not establish the Almas field-ID-to-Writer-range mapping, nor do they connect the request path to automatic range writes. Keep automatic application disabled until a sanitized DOCX, its exact matching WordConfig, expected native output, explicit target registry, and negative preservation tests are available.

The expanded protection-producer trace run `48042989421` completed successfully (artifact `16157899993`); the aligned string-probe trace `48044264334` also completed (artifact `16160593415`). It resolves `gamsign` as the first password attempt and `Gam7.5.` as the fallback, and confirms the later `Protect(3, EmptyParam, Password)` branch logs read-only protection. The exact boolean gate involving `hidden` / `Hidden_Customizable` remains to be mapped. For implementation head `6e34e06`, the five core workflows (Python bridge, GTK desktop, LibreOffice UNO, Debian package, Ubuntu 26.04 offline installer) all completed successfully. CI success is not live Almas acceptance.


## New paired Windows capture evidence — 2026-12-16

The sanitized live Word capture is recorded in
[WINDOWS-LIVE-WORD-CAPTURE-2026-12-16-1625.md](WINDOWS-LIVE-WORD-CAPTURE-2026-12-16-1625.md).
It confirms two signer inline images and two decoded signData segments, but
does not establish the segment-to-field/image association. The existing
no-guessing decision remains unchanged: automatic Writer signature insertion
is not eligible until a paired fixture captures the actual native insertion
target and expected final Word output.
