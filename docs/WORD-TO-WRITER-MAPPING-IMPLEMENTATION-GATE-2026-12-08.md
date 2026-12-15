# Native Word-to-Writer mapping gate — 2026-12-08

## Purpose

Record the current authoritative boundary between the proven native Word text setter and the still-unproven Almas field-ID-to-Writer destination map. This is a documentation-only checkpoint. No production code, runtime mapping, date conversion, or package behavior is changed.

## Proven native dispatch

The evidence-backed call chain is:

1. `FillTextField` calls `FillImageField` when the descriptor is empty or compares equal to `text/plain`.
2. `FillImageField` obtains its caller-supplied key and checks the `TWordViwer+0x64` dictionary.
3. If the key is present, it retrieves `TDocumentCProperty.Index`, emits the `CustomDocumentProperties[index]` diagnostic, and returns early. This branch does not execute the `Field.Result.Text` setter.
4. If the key is absent, and the Word Field argument is non-null, it prepares the value and executes:
   - `Wordxp.Field.Get_Result` at vtable byte offset `+0x40`;
   - `Wordxp.Range.Set_Text(value)` at `+0x20`;
   - `Wordxp.Field.Set_Locked(True)` at `+0x38`.
5. When the document protection type is not `wdNoProtection (-1)`, the setter is bracketed by `_Document.Unprotect(Password)` and `_Document.Protect(Type, EmptyParam, Password)`. The direct unprotected branch skips those calls.

The setter identity is established by the Office 10 WordXP.pas interface declarations cross-checked against the BPL IIDs and native callsite stack data. See `WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md`.

## Important data-structure separation

- `TWordViwer+0x60`: active-field string array.
- `TWordViwer+0x64`: `UnicodeString -> TDocumentCProperty` map, populated by `FillPrintOptionForm` and `FillPrintDocFields`.
- `TWordViwer+0x68`: XML WordConfig field dictionary.
- `TWordViwer+0x6C`: twin-field dictionary.

The `+0x64` map's generic operations are body-confirmed as Add, ContainsKey and GetItem despite misleading TD32 labels. The `DOCPROPERTY` parser extracts a property-name token from a Word field code before `FillPrintDocFields` looks it up in this map.

## What this does and does not establish

**Established:** the native text/plain path has a real Word Field.Result.Text setter; map membership selects an early-return custom-property-index diagnostic path versus the direct Field.Result.Text write path.

**Not established:** the semantic identity of every map key, the meaning/source of every `TDocumentCProperty.Prop` and `Index` across all construction branches, the complete `wordConfig.fields[i]` to Word Field association, or the equivalent Writer UNO destination for any individual Almas template.

The map's `Index` must not be assumed to be the same index domain as XML field order, Word Fields collection order, or LibreOffice UNO custom-property enumeration. Resolve by property names and real fixture evidence, not positional parity.

## Linux implementation gate

The Linux adapter already has a rollback-compensated UNO `XTextRange` update primitive and a separate custom-property path. Do not wire either to guessed field IDs. The next implementation step requires a sanitized real DOCX and its exact matching `wordConfig`, plus expected output values. Use that fixture to identify:
1. the actual field codes/names and `DOCPROPERTY` tokens;
2. the corresponding Word field or custom-property destination;
3. the native branch selected for each key;
4. the equivalent LibreOffice UNO bookmark/range or custom-property target;
5. save/export/reopen behavior and preservation of unknown fields.

Unknown or ambiguous fields must remain unchanged.

## Project-owner constraints

- Keep `letterId` separate from `LetterRegistrationNo`.
- Do not enable global date-component reversal. Preserve the existing narrowly gated special transform until its exact runtime key gate is proven.
- Do not add native fallback passwords to general configuration, logs, or installer behavior.
- Keep production mapping and live runtime behavior unchanged until fixture-backed tests pass.

## Evidence references

- `WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md`
- `FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md`
- `WORD-ACTIVE-FIELD-INDEX-AND-DOCPROPERTY-PARSER-2026-12-08.md`
- `TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md`
- `WORD-DOCUMENT-PROTECTION-FALLBACK-TRACE-2026-12-08.md`


## 2026-12-12 — current implementation and regression-test update

The Linux code now contains a rollback-compensated UNO `XTextRange` update primitive in `writer_fields.py`. The UNO integration workflow includes a real Writer bookmark text replacement followed by DOCX/DOC export and reopen verification. This proves the low-level Writer range operation and persistence through the tested Writer conversion path; it does not prove which Almas WordConfig field belongs to which Writer range.

The custom-property update path remains a separate operation. It applies only exact, unique existing Writer custom-property/text-field matches and refreshes the document fields after a successful batch. A new regression test covers `LetterRegistrationDate`, `LetterRegistrationNo`, and the distinct `letterId` using WordConfig fields that omit both `mimetype` and `encryption` attributes. This closes a parser/test-shape gap; it does not resolve the user's real template if its Writer candidates remain ambiguous.

The direct native `Field.Result.Text` branch is still not wired to a guessed Writer target. The current gate remains: identify one exact target from a sanitized paired DOCX + WordConfig fixture, verify writable `Content` support, then test save/export/reopen. Preserve unknown fields and keep ambiguous targets unchanged. Do not globally reverse date components.
