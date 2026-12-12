# Native Word SetFieldValue trace — 2026-12-08

## Scope and evidence

Read-only continuation of the Word-field reverse-engineering audit. Evidence was recovered from the checked-in `analysis-input/EmwatMethods.bpl1` and the archived TD32/Capstone outputs:

- workflow artifact `15467156479` (procedure and direct-call traces)
- workflow artifact `15467201854` (field-offset and VMT cross-checks)
- workflow artifact `15467540277` (field-processing string references)

Addresses below are BPL virtual addresses. No runtime code or production mapping was changed.

## `SetFieldValue` is not the Word/Writer COM writer

TD32 identifies:

- `TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString)`
- VA: `0x004BFDB0`
- extent: `0x004BFDB0–0x004BFF1B` (364 bytes; 305 bytes decoded)
- file offset: `.text + 0x000BF1B0`

The routine has three explicit branches keyed by exact encoding strings:

- `urlencoded` at `0x004BFEE8`
- `base64` at `0x004BFF0C`
- ordinary/default branch

The URL-encoded and Base64 branches take separate conversion/helper chains. The default branch passes the input through a UnicodeString conversion path. The procedure has no Word `Document` or Word `Field` COM parameter, makes no COM-interface/vtable call, and does not reference `CustomDocumentProperties` or `Field.Result.Text`. Its final operation converts/copies a UnicodeString to the output WideString pointer supplied on the stack. Therefore the strongest supported interpretation is **input decoding/normalization into an output string**, not writing a value into a Word field or document property.

The `TXmlWordConfigField` class layout independently supports this distinction: its published fields are `Index` (+0x04), `Field1Name` (+0x08), `Field2Name` (+0x0C), and `Field` (+0x10). It is an XML field descriptor, not a Word COM Field object.

## Direct callers

The TD32 direct-call scan found 10 calls to `SetFieldValue`:

| Caller | Call sites | Interpretation |
|---|---:|---|
| `TWordViwer.GetDocFieldIndex` | `0x004C0BA2`, `0x004C0CE4`, `0x004C0D98` | field-index/config processing |
| `TWordViwer.GetCaptionItemFont` | `0x004C1B8F`, `0x004C1C6B` | caption/font option processing |
| `TWordViwer.ShowRecAndCcOptionForm` | `0x004D1BC0`, `0x004D1CDB`, `0x004D1E52`, `0x004D1F22`, `0x004D201A` | recipient/CC option-form processing |

No direct caller is a method named `FillPrintDocFields`, and the callee body itself does not mutate Word COM state. Indirect dispatches remain a separate question.

## Relationship to the field loop

`TWordViwer.GetDocFieldIndex` at `0x004C0550` enumerates the Word `Fields` collection and performs XML-field lookup. In the relevant branches it calls `SetFieldValue`, then `FillTextField` (`0x004BC980`), and in the associated flow calls `FillMSWFields` (`0x004C009C`). The three `SetFieldValue` calls therefore belong to per-field value preparation, not proof of the final Word write.

`TWordViwer.FillPrintDocFields` at `0x004CB638` is a separate 5,508-byte method taking Word `Document` and `Fields` interfaces. It has multiple indirect COM calls and field-processing branches. Its direct callers and the exact COM setter slot still need to be traced before assigning the plain-text write to it.

`TWordViwer.GetFieldValue` at `0x004BFD38` is a dictionary read against `TWordViwer+0x68`; it is not a document writer either.

## Destination map — current evidence level

| Path / identifier | Native evidence | Safe conclusion |
|---|---|---|
| `Receivers`, `ReceiverDeps`, `ccReceivers`, `ccReceiverDeps` | `FillImageField` follows a Word `Field.Result` / returned-interface access path | Result.Text access path observed; assignment is not proven by this callsite |
| Other IDs found in runtime custom-property dictionary | `FillImageField` enters a custom-property-related interface branch with index-like arguments | Custom-property access path observed; exact member and mutation semantics unresolved |
| Other IDs absent from that dictionary | `FillImageField` falls back to Word `Field.Result.Text` and checks locked state | Result.Text fallback confirmed for this native path |
| `text/plain` branch in `FillTextField` | Equal `text/plain` and empty descriptors call `FillImageField`; non-equal non-empty descriptors skip that call | Dispatch is confirmed; final text setter remains unresolved |
| `letterId` | Project-owner clarification | Letter number; keep distinct from `LetterRegistrationNo` |
| `LetterRegistrationDate`, `LetterRegistrationNo`, `ProduceDate` | Separate native special transform gate and component-reversal helper | Do not globally transform; runtime key gate must be established |

The first three rows describe the native `FillImageField` path only. They must not be generalized to all text fields or treated as a complete field-ID-to-Writer map.

## Next decisive static-analysis target

1. Trace the COM calls inside `FillPrintDocFields` and its five direct callers.
2. Resolve the relevant Word `Field.Result` / `Result.Text` property setter dispatch (including interface slot and argument dataflow).
3. Compare that setter with the COM path in `FillImageField` and the exact `text/plain` branch in `FillTextField`.
4. Trace the three `GetDocFieldIndex` branches from XML descriptor lookup through decoded value, field index, and final destination.
5. Only then add a production field map. Do not infer identity from collection position alone; do not merge `letterId` with `LetterRegistrationNo`; do not activate date reversal globally.

## Conclusion

The candidate `SetFieldValue` has now been resolved and ruled out as the final Word-field writer: it prepares/decodes string values. Native destination selection is confirmed for the `FillImageField` path, but the plain-text `text/plain` writer and the complete field-ID-to-destination mapping remain unproven. No production mapping was added because doing so now would encode an unsupported guess.


## Additional caller cross-check for `FillPrintDocFields`

The direct-call scan resolves two callers of `FillPrintDocFields` at `0x004CB638`:

- `TWordViwer.GetDocFieldName` calls it at `0x004BB8AE`.
- `TWordViwer.GetFieldIndexInList` calls it at `0x004CB338`.

This places `FillPrintDocFields` inside the broader field-discovery/indexing workflow; its name must not be read as proof that it is exclusively a print-time operation. The method accepts Word `Document` and `Fields` interfaces and performs substantial indirect interface dispatch. The current trace does not yet resolve which dispatch is the `Field.Result.Text` setter or establish a complete plain-text ID map. The next trace must identify the exact interface/vtable method and follow its value argument, rather than infer a setter from method names or slot numbers.


## Control-flow correction — 2026-12-08

The earlier destination-map statement that `text/plain` does not call
`FillImageField` is superseded. The corrected disassembly in
[`FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md](FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md)
shows that `System.Sysutils.CompareText` equality on the `text/plain`
descriptor falls through to the call to `FillImageField`; the empty
descriptor path calls it as well.

This changes only the control-flow classification. It does not prove that
`FillImageField` writes every plain-text field, nor does it identify the
specific COM setter or establish the field-ID-to-Writer mapping. The
`SetFieldValue` classification above remains unchanged: it prepares/decodes
a string and is not itself the document writer. No production mapping change
is implied.


## Setter-evidence qualification — 2026-12-08

The subsequent call-shape audit is recorded in
[`FILLIMAGEFIELD-COM-DISPATCH-DATAFLOW-BOUNDARY-2026-12-08.md](FILLIMAGEFIELD-COM-DISPATCH-DATAFLOW-BOUNDARY-2026-12-08.md).

It narrows the wording above: the `Field +0x40` call returns an interface
which is then called at `+0x20` with getter-shaped arguments and no visible
BSTR input. The `Field +0x38` call receives literal `-1`. The custom
branch uses unresolved interface calls at `+0x2F0` and `+0x2EC`. Until
the exact WordXP interface declarations and receiver initialization are
resolved, these are access/dispatch paths—not proof of a text or custom
property setter.

Accordingly, the prior phrase "destination confirmed" must be read as
destination/access-path classification only. No general-purpose writer or
complete field-ID-to-Writer map is currently proven.


## Correction: native Word text setter now identified — 2026-12-08

The earlier statement that FillImageField did not expose a proven setter is
superseded by the Word XP type-library crosswalk. In the native plain-text
dispatch path, FillImageField calls Field.Get_Result (+0x40), then
Range.Set_Text (+0x20) with the prepared text argument, and then
Field.Set_Locked(True) (+0x38). SetFieldValue remains only the XML-model
decoder; it is not the COM setter.

The +0x64 map diagnostic labelled CustomDocumentProperties[index] returns
early and does not itself write a custom property. Full evidence:
[WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).


## Linux parity checkpoint — 2026-12-12

The native Word text path is now documented as writing the field result range (`Field.Result.Text` via `Range.Set_Text`) and then locking the field. This is distinct from merely updating a document custom property.

The current Linux compatibility stage deliberately handles only exact WordConfig-ID matches to existing Writer custom-property text fields, then refreshes Writer fields. It does not yet claim a general equivalent for every native `Field.Result.Text` destination. In particular, fields without a proven Writer target must not be written by enumeration order or guessed anchor.

To close that gap safely, the open diagnostic now records metadata-only `writer_text_field_details`: implementation/service names, property names, custom-property name when applicable, enumeration index, anchor presence/length, and safe marker kind. Marker classification covers `LetterRegistrationDate`, `LetterRegistrationNo`, `ProduceDate`, `letterId`, and `RtlDate`, without recording anchor text or values.

The diagnostic also reports presence/length for `letterId` with role `letter_number_target`; this preserves the known semantic distinction between the letter number and `LetterRegistrationNo` without assuming that either input is the other's source. The next fresh target-desktop report must be checked for:
- whether each source field is actually present and non-empty;
- whether a matching Writer text field/anchor exists;
- whether `word_config_apply_report` records the intended exact field as updated or skipped;
- whether the native `RtlDate` gate is present before any date transformation is attempted.

No general Writer range-write implementation has been enabled yet. It remains gated on a proven field-to-anchor mapping and an UNO regression test that confirms the field object remains valid after updating its result.


## 2026-12-12 — Word COM event identity cross-check

The deep Word event-sink trace confirms separate COM callbacks for:

- `WordAppDocumentBeforeClose` at `0x004CCBBC`
- `WordAppDocumentBeforeSave` at `0x004CD154`
- `WordAppDocumentBeforePrint` at `0x004CDC2C`
- `WordAppDocumentBeforePrintBGPrint` at `0x004CE030`

The event registration code stores these as distinct callback targets. `WordAppDocumentBeforeClose` calls `GetXmlFieldInfo`; it is not the `BeforeSave` handler. `BeforeSave` has its own document-state and save/cancel logic. Keep these paths separate in the Linux bridge and do not move field write-back into a close callback as a shortcut.


## 2026-12-12 — native FillImageField date/number write paths decoded

The expanded `TWordViwer.FillImageField` trace (`0x004BC30C`) recovers the exact special field IDs:

- `LetterRegistrationDate`
- `LetterRegistrationNo`
- `ProduceDate`

For these IDs, native code checks the `TDocumentCProperty` custom-document-property dictionary. When the property exists, it stores the field value there and logs `"%s" field value stored in CustomDocumentProperties[%d]`. Otherwise it writes to the Word `Field.Result.Text` area and logs `field value stored on Field.Result.Text area.`. It also detects a locked field and logs `field locked.`.

The same routine handles the recipient/CC text fields `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps` through the `Field.Result.Text` route.

### Linux parity gap identified

The current Linux `word_config_apply.py` explicitly documents that Word fields whose native destination is `Field.Result.Text` remain untouched. Its eligible update set requires `native_fill_image_field_destination(...) == "custom_document_properties"`. Therefore, when any of the three date/number fields follows the native fallback branch, Linux currently skips that field rather than writing its Writer text-field result. This is a concrete, code-backed explanation for why those fields can remain blank even when the XML value was decoded correctly.

Do not fix this by blindly setting every field or by changing date separators. The next step is to use the Writer catalog's exact anchor markers and writable field properties to identify a unique `Field.Result.Text` equivalent, report whether the native custom-property or fallback branch applies, and only then enable a narrowly scoped Writer update. Locked/ambiguous/unmapped fields must remain skipped and visible in diagnostics.

`letterId` is not one of these three native special IDs and remains a separate letter-number target.
