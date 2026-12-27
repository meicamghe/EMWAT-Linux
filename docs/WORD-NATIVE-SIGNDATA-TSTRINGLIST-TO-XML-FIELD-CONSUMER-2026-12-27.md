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

No signer identity is inferred from segment order, list order, image index, field ordinal, or payload size. No production code was changed; Writer graphic mutation remains fail-closed. No Linux package or release was built.


## Exact field-key matching and callback hand-off (artifact 17963861056)

The completed Word field-refresh trace for source commit `2eb6ee4` provides the full TD32 body of two previously targeted routines.

### CollectFieldsSets is a first-match zero-result comparison scan

`CollectFieldsSets` is exactly `0x004CB5E4–0x004CB637` (84 bytes):

- It obtains the dynamic-array length from viewer member `+0xE8` through helper `0x004013E0`.
- It initializes the result byte to `0xFF`, the no-match sentinel.
- It walks records from index zero upward.
- Each record is 16 bytes; the first managed-string pointer is loaded from `viewer+0xE8 + index*16`.
- The candidate key is compared with the caller-supplied key through helper `0x00403248`; its zero return is treated as a match. The thunk resolves through IAT `0x0062F2F4`, but the exact imported RTL symbol and its case/locale semantics are not yet established.
- A zero comparison result stores the current index and exits immediately.
- If no record matches, the function returns `0xFF`.

This confirms the Word-field-to-record association is comparison-key-based and first-match, not Word Fields enumeration order. Until the imported comparison routine is identified, do not call the comparison case-sensitive or case-insensitive. It also exposes a collision risk: duplicate keys resolve to the first record; the routine itself does not reject duplicates. The helper is an imported thunk; the new CI trace now resolves the package import behind IAT `0x0062F2F4` so the comparison semantics can be named only after that result is inspected.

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
