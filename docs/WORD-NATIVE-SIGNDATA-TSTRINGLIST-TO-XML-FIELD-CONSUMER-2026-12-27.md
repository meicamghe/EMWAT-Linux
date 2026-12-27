# Native signData TStringList consumption in GetXmlFieldInfo (2026-12-27)

## Source evidence

- Source head: `739f987c1ad05ee022f87fb4884cc91a4ec02474`.
- Word field-refresh workflow run: `52078296324`, completed successfully; artifact `17963482728`.
- Trace files:
  - `procedure-004C009C-FillMSWFields.md`
  - `procedure-004CCBBC-PostFillPrintDocFieldsConsumer.md` (TD32 resolves this VA to `WordAppDocumentBeforeClose`)
  - `procedure-004BCA88-GetXmlFieldInfo.md`
  - `procedure-004CB5E4-CollectFieldsSets.md`

## Corrected procedure identity at 0x004CCBBC

TD32 resolves `0x004CCBBC–0x004CCDC7` as:

`TWordViwer.WordAppDocumentBeforeClose(TObject, Wordxp._Document)`

It is not a generic post-print helper. `FillImgFldsForPrint` calls it at `0x004CCF8F`, passing the selected field-record index in EAX/EBX, the current field-loop byte in EDX, and the caller frame address on the stack.

The helper reads the selected `TWordViwer+0xE8` record and follows its link byte at record offset `+0x0C` into the corresponding `+0xEC` record. It then obtains the selected Word Fields collection item through the caller's typed `Wordxp.Fields` receiver and calls `GetXmlFieldInfo` at `0x004CCCC9`. This establishes the transition from the selected field record into XML field preparation.

## Exact TStringList item-consumption loop in GetXmlFieldInfo

The `GetXmlFieldInfo` TD32 signature identifies its stack argument at `[EBP+0x10]` as the `System.Classes.TStringList` parameter passed from the `+0xEC` record.

The body contains a concrete loop over that same object:

1. `0x004BE533`: checks whether `[EBP+0x10]` is non-null.
2. `0x004BE53D–0x004BE542`: calls the object's VMT slot `+0x14`; the result is tested as a count.
3. `0x004BE64E–0x004BE69A`: iterates from count-1 down to zero. The receiver is exactly `[EBP+0x10]`; index is passed in EDX and an output string location in ECX to virtual slot `+0x0C`.
4. `0x004BE69D–0x004BE6A9`: converts/copies the returned string through helper `0x00401358`.
5. `0x004BE6B4–0x004BE6DB`: passes the resulting string into further XML-object operations through the local interface at `[EBP-0x0C]`; the first operation uses slot `+0x164`, followed by calls on the returned interface at `+0x30` and `+0x88`.
6. The loop continues until all entries in the input list have been processed. A parallel branch later in the same routine repeats the same Count and indexed-item retrieval pattern around `0x004BEC D3–0x004BED 74` (addresses without spaces: `0x004BECD3–0x004BED74`).

The receiver type, count call, indexed EDX argument, and output-string ECX argument establish that native code reads individual strings from the staged `TStringList`. Since the list was populated in `GetCaptionItemFont` with paths returned by `Createtiff.PrintWordDoc`, these are the next concrete consumers of the native-generated temporary path entries. The exact RTL 23 method names for virtual slots `+0x14` and `+0x0C` are not independently named by the current package descriptor; this document therefore records the receiver and call signature rather than overclaiming the method names.

## What this proves — and what remains open

Proven chain:

`signData segment → Createtiff.PrintWordDoc temporary path → TStringList.Add → ProcessWords → TImageEnIO.SaveToFileJpeg → FillMSWFields per-field TStringList → GetXmlFieldInfo Count/indexed-string loop → XML object operations`.

This is the first direct evidence that the actual generated path strings, not just the list pointer, are read inside the XML field preparation routine.

Still not proven:

- Which exact interface and property receive each indexed path string; the local object at `[EBP-0x0C]` and its slot `+0x164` need an exact receiver IID/VTable crosswalk.
- Whether that XML entry becomes a Word field result, picture, or another native descriptor.
- Which specific Word field result or picture consumes each generated JPEG.
- The same-document mapping from that Word consumer to the Writer graphic anchor.

Signer identity is linked only through the explicit same-document XML key join described below; it is not inferred from segment order, list order, image index, field ordinal, or payload size. No production code was changed; Writer graphic mutation remains fail-closed. No Linux package or release was built.


## Exact field-key matching and callback hand-off (artifact 17963861056)

The completed Word field-refresh trace for source commit `2eb6ee4` provides the full TD32 body of two previously targeted routines.

### CollectFieldsSets is a first-match zero-result comparison scan

`CollectFieldsSets` is exactly `0x004CB5E4–0x004CB637` (84 bytes):

- It obtains the dynamic-array length from viewer member `+0xE8` through helper `0x004013E0`.
- It initializes the result byte to `0xFF`, the no-match sentinel.
- It walks records from index zero upward.
- Each record is 16 bytes; the first managed-string pointer is loaded from `viewer+0xE8 + index*16`.
- The candidate key is compared with the caller-supplied key through helper `0x00403248`; its zero return is treated as a match. The BPL package-import crosswalk resolves this thunk through IAT `0x0062F2F4` to `rtl230.bpl!@System@Sysutils@CompareText$qqrx20System@UnicodeStringt1`. Therefore this key match uses Delphi `CompareText` semantics (case-insensitive UnicodeString comparison), not a bytewise or case-sensitive comparison.
- A zero comparison result stores the current index and exits immediately.
- If no record matches, the function returns `0xFF`.

This confirms the Word-field-to-record association is comparison-key-based and first-match, not Word Fields enumeration order. The comparison is case-insensitive; do not assume locale-invariant behavior beyond the imported `CompareText` routine's documented semantics. It also exposes a collision risk: duplicate keys resolve to the first record; the routine itself does not reject duplicates. The imported comparison identity is now resolved by the package-import crosswalk. The separate helper `0x004013E0` used to obtain the `+0xE8` dynamic-array bound is still pending its adjacent IAT mapping.

### WordAppDocumentBeforeClose is the bridge into GetXmlFieldInfo

The full body at `0x004CCBBC–0x004CCDC7` is TD32-named `TWordViwer.WordAppDocumentBeforeClose(TObject, Wordxp._Document)`. It:

1. Receives the selected `+0xE8` record index in the low byte of EAX.
2. Reads that record's link byte at offset `+0x0C`.
3. Uses the link byte to select a corresponding `+0xEC` record.
4. Reads the associated metadata/list fields, including the `TStringList` pointer at `+0x08` and the managed string pointer at `+0x0C`.
5. Calls a method on a local object through VTable slot `+0x38`, passing the selected record data.
6. Calls `GetXmlFieldInfo` at `0x004CCCC9` with that selected record's `TStringList` as its stack argument.

The callback name indicates a document-close event path; it must not be mislabeled as a generic post-print routine. The actual field-key selection occurs earlier in `FillImgFldsForPrint → CollectFieldsSets`; this callback then forwards the selected per-field record into XML-field preparation.

### Indexed path-string read and unresolved receiver

Inside `GetXmlFieldInfo`, the per-item loop reads each list string with:

- list count: VTable slot `+0x14`;
- indexed item: VTable slot `+0x0C`, with index in EDX and output string location in ECX;
- string conversion/copy helper: `0x00401358`;
- downstream local-object call: VTable slot `+0x164`, followed by slot `+0x34` on the returned/local interface.

The call sequence proves the path string is handed into a downstream object operation. It does not yet identify that receiver's IID, the property/member represented by `+0x164`, or the final Word picture/result consumer.

### Safety boundary

Do not use the first-match behavior as signer identity. Duplicate keys, missing metadata, and the still-unresolved path-to-picture/Writer-anchor mapping must remain fail-closed. No production code was changed.


## Runtime import crosswalk refinement (artifact 17963911217)

The exact import map now resolves two previously anonymous helper thunks:

- `0x00403248 → IAT 0x0062F2F4 → rtl230.bpl!@System@Sysutils@CompareText`. This confirms the field-key scan is case-insensitive at the Delphi UnicodeString comparison layer. It returns zero for a match; the caller stops on the first zero result.
- `0x00401358 → IAT 0x0062ECAC → rtl230.bpl!@System@@WStrFromUStr`. The indexed TStringList value is converted from UnicodeString to WideString before the downstream interface call at slot `+0x164`.

The thunk at `0x004013E8` resolves to `@System@@DynArrayHigh` through IAT `0x0062EC64`. The separate call at `0x004013E0` in `CollectFieldsSets` uses the adjacent thunk/IAT and is being resolved separately; do not conflate the two.


## Superseding finding — downstream consumer is Word InlineShapes.AddPicture (2026-12-27)

The previously unresolved `+0x164 → +0x34` sequence is now resolved by the exact Office 10 WordXP typelib and the native call-site stack. The receiver at `0x004BE8E0` is `Document.Range(Start, End)` (Word `Range`, IID `0002095E-0000-0000-C000-000000000046`); its `+0x164` method is `Range.Get_InlineShapes`; the returned `InlineShapes` interface (IID `000209A9-0000-0000-C000-000000000046`) is called at `+0x34`, which is `InlineShapes.AddPicture(FileName, LinkToFile, SaveWithDocument, Range)`. The path from the signData TStringList is the `FileName` argument. See [`WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md`](WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md). This proves native Word picture insertion but not the exact Word Range/Field → Writer graphic-anchor crosswalk; do not activate graphic mutation until that final join is established.

## Explicit IXMLFieldType ↔ signText fieldId join

The selected XML descriptor is `WordConfigRequestXML.IXMLFieldType`, carried from the `TXmlWordConfigField.Field` record through `GetDocFieldIndex` and `AddImagesToDoc` into `GetCaptionItemFont`. The TD32 `Set_*` interface labels used at slots `+0xAC/+0xB0/+0xB4/+0xB8/+0xC0` behave as var-AnsiString attribute readers in this path: `id`, `mimetype`, `encryption`, `separator`, and `paramId` respectively.

`GetCaptionItemFont` enumerates the signText metadata items. For each item, `IXMLAttributeType +0xAC` returns its `type` attribute; the code compares it case-insensitively with `signText`. For a signText item, `IXMLAttributeType +0xB4` returns its `fieldId`; the code compares that value case-insensitively with the current `IXMLFieldType.id` from `+0xAC`.

This establishes the explicit signer-metadata join: `type == signText && fieldId == currentField.id`. The matching signText item index is then passed to `StrToAlign` alongside the path-list index. At call site `0x004C2156`, `EDX` carries the matched signText item index and `ECX` carries the path-list index; `StrToAlign` stores them separately and uses both in nested collection/property lookups. The detailed interface/IID and call-boundary evidence is in `WORD-SIGNDATA-IXMLFIELDTYPE-RECEIVER-PROVENANCE-2026-12-27.md`.

This closes the native field-to-signText metadata association. It does not yet close the path-index → resulting Word InlineShape → Writer graphic-anchor occurrence mapping. No graphic mutation is enabled.
## Superseding Range-bound source resolution — Field.Result.End

The native path consumer's Range construction now has a stronger receiver crosswalk. In `GetXmlFieldInfo`, the interface saved at `[EBP-0x08]` is supplied by `Wordxp.Fields.Item(index)` at both relevant caller sites (`GetCaptionItemFont` `0x004C2316–0x004C2329`; `WordAppDocumentBeforeClose` `0x004CCCB0–0x004CCCC9`). On that typed Word `Field` receiver, slot `+0x40` is `Field.Get_Result`; on the returned Word `Range`, slot `+0x34` is `Range.Get_End`. Therefore the numeric `n` subsequently used to stage the direct `_Document.Range` arguments is exactly `Field.Result.End`.

The code stages `n+1` and `n-0x2A` as OleVariants. Matching the direct call's stack layout with the generated `TWordDocument.Range` wrapper at `0x004314D0` establishes the formal order: `Start = n+1`, `End = n-0x2A`, where `n = Field.Result.End`. This is a reversed pair (Start is 43 greater than End). Microsoft documents the API order as `Range(Start, End)`; whether Word normalizes this particular reversed call to a collapsed insertion point, and at which position, still requires runtime confirmation. Do not silently normalize it in Linux code. This supersedes any earlier suggestion that the value was `Field.Result.Start - 42` or that this specific Range-bound value came from the separate `Document.Paragraphs/TabStops` traversal.

Evidence and exact call frames: `WORD-GETXMLFIELDINFO-RANGE-RECEIVER-CALLFRAME-2026-12-27.md`.
## Exact multi-segment insertion iteration

The final Word picture insertion loop at `0x004BECD3–0x004BEE09` confirms that the per-field `TStringList` is consumed from the last item to the first:

- `0x004BECD3–0x004BECDE`: obtains `TStringList.Count`, then initializes `EBX = Count - 1`; zero-count exits.
- `0x004BED2E–0x004BED36`: reads `Strings[EBX]` from the same list and converts the item to `WideString`.
- `0x004BED60`: invokes `Range.Get_InlineShapes` on the previously constructed Word Range.
- `0x004BED74`: invokes `InlineShapes.AddPicture` with that path and the three optional parameters prepared as `EmptyParam`.
- `0x004BED8F`: selects the returned InlineShape through its typed `Select` slot.
- The loop then performs the native separator operation and decrements `EBX` at `0x004BEE08` before continuing at `0x004BECE7`. The separator call frame is `Document/interface slot +0x20 → returned interface slot +0x3C → returned interface slot +0x144` with the literal at `0x004BFA0C`; exact receiver IIDs and member names for those three calls remain unresolved. Do not name the final call `Selection.TypeText` or `Range.InsertAfter` from the displacement alone, even though those are plausible API-level candidates.

This establishes reverse list traversal for the native Word insertion sequence. It is **not** a signer identity rule: Linux must not assign signer identities from reverse path order, list ordinal, InlineShape ordinal, or Writer graphic enumeration. The exact per-path-to-Writer-graphic occurrence join remains open.
## Multi-segment writer update guard

Because the native Word loop inserts a field's `TStringList` from last item to first, but the DOCX/Writer graphic occurrence order is not yet proven to preserve or reverse that sequence, `build_staged_writer_graphic_updates` now fails closed for more than one staged segment per config field. A single-segment field is accepted by the helper only at its sole ordinal zero and only with one exact `twin_end_anchor_offset` candidate. The production adapter still does not call this helper; this guard is defensive and does not enable automatic image mutation.

Regression validation on code commit `c06542d1bb6ccc6215c0c53cbeef9bc60fad7f1d`: focused signature/image contract suite **124 passed** (`52122646058`).