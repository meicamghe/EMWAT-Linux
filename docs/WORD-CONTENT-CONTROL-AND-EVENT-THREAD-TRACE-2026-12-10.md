# Word content-control and event-thread trace — 2026-12-10

## Status and evidence

Read-only reverse-engineering follow-up against the checked-in `analysis-input/EmwatMethods.bpl1`. No production source, runtime mapping, date conversion, installer, service configuration, or save-back behavior is changed by this note.

New GitHub Actions evidence:
- Run `48480132401`, job `word-print-com`, artifact `16369861902` (`emwat-parallel-word-print`).
- Run `48480132418`, job `word-printer-thread`, artifact `16369657278` (`emwat-deep-word-printer-thread`).
- Both reverse-engineering jobs completed successfully. Their sibling native-regression jobs passed: 5/5 native CTest tests and 380 Python tests passed, 11 skipped (365 subtests passed).

The artifacts contain bounded TD32/Capstone procedure traces, direct caller scans, pointer references, and event callback crosswalks. Addresses below are BPL virtual addresses.

## 1. There are two distinct Word-side field mechanisms

Do not collapse these into one mapping:

1. **Word `Fields` / DOCPROPERTY route** — the `TWordViwer` processing path already documented in `WORD-FIELD-DISPATCH-AND-FIXTURE-CONTRACT-2026-12-09.md`. This includes `FillImgFldsForPrint`, `FillTextField`, `FillImageField`, the `+0x64` custom-property map, and the separate `+0xE8/+0xEC` print metadata structures.
2. **Word Content Controls route** — `TEmwatDocPrintHandler` in module `frmWordPrintOptionUnit`, which has explicit `SetCCValueForMain`, `SetCCValueForSelected`, and `SetReceiversValueForSelected` methods.

The second route is associated with print-option/print-document preparation. It is not proof that every normal document field is a Content Control, nor that it is the missing setter for the ordinary Almas open path.

## 2. Content Control main-value dispatch

Procedure:
- Symbol: `TEmwatDocPrintHandler.SetCCValueForMain`
- VA: `0x004A90D4`
- Extent: `0x004A90D4–0x004A9463` (912 bytes; 612 bytes decoded in the bounded trace).

Evidence from the procedure:
- It enumerates the handler's collection at object offset `+0x54`.
- For each item it obtains a string-like identifier and compares it against four exact identifiers embedded in the binary:
  - `Receivers`
  - `ReceiverDeps`
  - `ccReceivers`
  - `ccReceiverDeps`
- Each identifier dispatches to a separate value source held at offsets `+0x58`, `+0x5C`, `+0x60`, or `+0x64`, respectively.
- Each branch calls `TEmwatDocPrintHandler.ForgotMe` at `0x004A8E58`, passing the selected item, its corresponding value source, and the handler instance.
- The method also invokes interface methods on the document/handler object and logs a print-document-preparation success message.

This is strong evidence for four special Content Control identifiers and their distinct value-source slots. It does **not** establish that the offsets are interchangeable with `TWordViwer`'s `+0x64`, `+0x68`, `+0x6C`, `+0xE8`, or `+0xEC` structures. They belong to a different class/module.

## 3. Selected Content Controls and recipient controls

Procedures:
- `TEmwatDocPrintHandler.SetCCValueForSelected`: `0x004A9884–0x004A9A07`.
- `TEmwatDocPrintHandler.SetReceiversValueForSelected`: `0x004A9A08–0x004A9CB7`.

The selected-CC method reads the two selected-value collections at handler offsets `+0xD4` and `+0xD8`, and builds/clears the corresponding selected-value strings at `+0x60` and `+0x64`.

The selected-recipient method combines the two recipient collections at `+0xD4` and `+0xD8`, checks each selection flag, and appends the selected values into the two strings at `+0x60` and `+0x64`. The string separator is CRLF. This path is a recipient-selection formatter, not a generic Word field writer.

## 4. Word Application event callbacks

The Word event sink registration and callback crosswalk identify these methods in `TWordViwer`:

| Event callback | VA | Evidence-level interpretation |
|---|---:|---|
| `WordAppDocumentBeforeClose` | `0x004CCBBC` | Before-close callback; uses the tracked field metadata structures and calls `GetXmlFieldInfo`. |
| `WordAppDocumentBeforeSave` | `0x004CD154` | Before-save callback; validates the callback document against the tracked document and runs the document/save-state handling path. |
| `WordAppDocumentBeforePrint` | `0x004CDC2C` | Before-print callback; accesses the tracked document and runs print preparation logic. |

The callbacks are registered from `TWordViwer.OnTmrAutoSave` (procedure range `0x004B8A84–0x004BB3AF`): the event sink object's callback slots are assigned the corresponding method addresses, with the print callback selected through a branch. This is direct event-registration evidence, not merely a name-string match.

The BeforeSave callback's presence is important for tracing document lifecycle and save-state behavior, but the current trace does not establish that it is the ordinary field-value writer. Do not move field writes into this callback based on the name alone.

## 5. FillImgFldsForPrint remains a separate metadata-driven path

Procedure:
- Symbol: `FillImgFldsForPrint`
- VA: `0x004CCDC8–0x004CD153`.

It iterates the WordConfig image-field descriptors and uses the field-name lookup plus the `+0xE8/+0xEC` structures. On a matching descriptor it chooses between the `+0xE8` route and a `+0xEC`-indexed branch; one branch checks a nested collection before invoking the Word callback/helper path. This reinforces the earlier finding that the two metadata arrays are distinct and that field dispatch depends on descriptor flags and the associated index.

This trace does not justify treating every DOCPROPERTY as a plain-text field or applying one global index mapping to Writer.

## 6. Consequences for the Linux implementation

1. Keep the existing conservative gate: do not activate generic field-name-to-UNO-range inference.
2. Keep `letterId` separate from `LetterRegistrationNo`; do not infer a rename from this print-thread evidence.
3. Do not apply a global date-component reversal. The new trace contains no evidence that would justify changing date transforms.
4. Model Content Controls as a separate document feature only if a real input fixture demonstrates that the affected Almas templates use them.
5. For a real Word/Almas fixture, capture (with privacy-safe metadata only): field type, identifier/code, whether it is a Content Control or a Word Field, descriptor flags/mimetype, custom-property key membership, and the final target range identity. Do not collect document text or custom-property values.
6. Continue to require a paired fixture from the real Almas request and the corresponding opened document before enabling any production mapping.

## 7. Remaining proof gap

These static traces clarify the native code's separate field mechanisms and event boundaries. They do not provide the live Word document's actual collection contents, the incoming Almas request for the affected template, or a verified mapping from those identifiers to LibreOffice Writer fields. Therefore the blank-field issue remains open; this note is a reverse-engineering result, not a claim of a production fix.
