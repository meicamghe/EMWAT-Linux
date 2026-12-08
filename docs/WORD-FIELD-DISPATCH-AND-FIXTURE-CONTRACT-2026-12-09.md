# Word field dispatch and fixture contract — 2026-12-09

## Status

Documentation-only continuation of the native Word field-writing audit. This note consolidates the checked-in evidence from:

- `WORD-SETFIELDVALUE-NATIVE-TRACE-2026-12-08.md`
- `WORD-TO-WRITER-MAPPING-IMPLEMENTATION-GATE-2026-12-08.md`
- `WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md`
- `FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md`
- `TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md`
- `FILLIMAGEFIELD-COM-DISPATCH-DATAFLOW-BOUNDARY-2026-12-08.md`
- `WORD-DOCUMENT-PROTECTION-FALLBACK-TRACE-2026-12-08.md`

No production source, runtime mapping, installer, service configuration, date transform, or save-back behavior is changed by this note.

## 1. Confirmed native plain-text write path

For an empty descriptor or a descriptor equal to `text/plain`, `FillTextField` dispatches to `FillImageField`.

The confirmed native plain-text operation is:

1. `Wordxp.Field.Get_Result` (Field vtable byte offset `+0x40`) returns a Range interface.
2. `Wordxp.Range.Set_Text(value)` (Range vtable byte offset `+0x20`) writes the prepared string.
3. `Wordxp.Field.Set_Locked(True)` (Field vtable byte offset `+0x38`) locks the field.
4. When the current protection type is not `wdNoProtection (-1)`, the write is bracketed by `_Document.Unprotect(Password)` and `_Document.Protect(Type, EmptyParam, Password)`.

The type-library crosswalk and callsite dataflow prove the setter. `SetFieldValue` at `0x004BFDB0` remains a separate XML-model value decoder for ordinary, URL-encoded, and Base64 inputs; it is not the Word COM writer.

## 2. Important non-equivalent branches

### The +0x64 map

`TWordViwer+0x64` is a `UnicodeString -> TDocumentCProperty` dictionary. Its producers include `FillPrintOptionForm` and `FillPrintDocFields`. The latter constructs objects with an integer `Index` and string-like `Prop` member.

When `FillImageField` finds a key in this dictionary, it retrieves `TDocumentCProperty.Index`, emits the custom-property-index diagnostic, and returns before the direct `Field.Result.Text` setter.

This proves a separate custom-property-related dispatch branch, but does **not** prove that this routine writes a custom property. Do not equate its `Index` with XML field order, Word Fields collection order, or UNO custom-property enumeration.

### The +0x68 and +0x6C maps

Keep the XML WordConfig dictionary (`+0x68`) and twin-field dictionary (`+0x6C`) separate from `+0x64`. The active-field array (`+0x60`) and the `+0xE8/+0xEC` print-processing arrays are also separate index domains. In particular, the byte link from a `+0xE8` record into `+0xEC` is not a Word Field or UNO index.

### Non-empty descriptors other than text/plain

The observed `FillTextField` path does not dispatch these descriptors through the empty/text/plain `FillImageField` branch. Do not route unknown descriptor types into the text setter by default.

### Nonzero flags and linked-object processing

The print-processing path has a nonzero-flag branch that follows a linked record/object and indirect interface calls. Its complete interface contract is unresolved. Preserve the field unchanged until the vtable methods and value flow are identified.

## 3. Fixture contract required before production mapping

A sanitized real DOCX and the exact matching `wordConfig` are required. The fixture must record one row per target field and preserve raw inputs, not only normalized labels.

| Fixture attribute | Required evidence |
|---|---|
| DOCX field code | Exact `Field.Code.Text` |
| Extracted property key | Exact token parsed from `DOCPROPERTY` |
| XML field descriptor | Exact `wordConfig.fields[i]` entry and index |
| Prepared value | Raw value, encoding marker, decoded value |
| Print record | `+0xE8` key, flag, descriptor/value and link byte |
| Linked record | Referenced `+0xEC` record, if any |
| +0x64 map state | Key present/absent, `Index`, `Prop` |
| Native result | Final field text, lock state, document protection state |
| Writer target | Actual UNO bookmark/range or custom-property name |
| Roundtrip result | Save, export DOCX, close, reopen, compare |

Sensitive document contents and credentials must be removed. Preserve field names, field codes, descriptors, and structure because those are the evidence needed to derive the mapping.

## 4. Required fixture tests

| ID | Case | Expected safe behavior |
|---|---|---|
| F01 | Exact DOCPROPERTY key | Resolve by extracted key, not collection position |
| F02 | Key differs only by case | Case-insensitive match |
| F03 | Duplicate keys in the +0xE8 print-record scan | First matching record wins in that list scan; do not generalize this to dictionaries |
| F04 | Duplicate key insertion into the +0x64 dictionary | Native Add rejects an already-present key; do not model this dictionary as a first-match list |\n| F05 | Missing key | Explicit NOT_FOUND; never index zero |
| F05 | Empty descriptor | Follow proven text/plain dispatch only when the corresponding native field is established |
| F06 | Descriptor = text/plain | Use text-result path for a proven mapped field |
| F07 | Unknown non-empty descriptor | Leave unchanged |
| F08 | +0x64 key exists | Do not fall through to direct text write; custom-property semantics require separate proof |
| F09 | +0x64 key absent | Direct text result path only for a proven matching Word field |
| F10 | Nonzero print flag | Do not emulate linked-object branch until its interface contract is known |
| F11 | Protected document | Verify Writer UNO behavior on a sanitized protected fixture before translating protection semantics |
| F12 | Save/export/reopen | Value and field structure survive roundtrip; unknown fields remain unchanged |

## 5. Linux adapter implementation boundary

The Linux adapter's rollback-compensated UNO `XTextRange` primitive and separate custom-property path are reusable primitives, not a complete field-dispatch implementation.

Production integration still needs:
1. a verified mapping from the exact WordConfig field descriptor to the actual Word field/property;
2. a verified equivalent Writer UNO target;
3. a dispatcher that preserves the native branch distinctions above;
4. save/export/reopen tests against the fixture;
5. regression tests proving unknown and ambiguous fields remain unchanged.

Do not infer a UNO target from an integer index. Resolve by field/property names and fixture behavior.

## 6. Project constraints retained

- Keep `letterId` separate from `LetterRegistrationNo`.
- Do not enable global date-component reversal. Preserve only the existing narrowly gated transform until its exact runtime key gate is fixture-proven.
- Do not alter the Almas-side separate-save behavior as part of this field-writing investigation.
- Do not weaken the bridge's parent-origin security validation.
- Do not change installer dependencies, LibreOffice bundling policy, optional local-font behavior, or service startup while investigating field mapping.
- No production code change is authorized by the static evidence alone.

## Exit criteria

The field-mapping phase is complete only when every supported fixture field has a reproducible native branch, a named Writer destination, and a passing save/export/reopen test. Any field lacking one of those proofs remains unsupported and unchanged.
