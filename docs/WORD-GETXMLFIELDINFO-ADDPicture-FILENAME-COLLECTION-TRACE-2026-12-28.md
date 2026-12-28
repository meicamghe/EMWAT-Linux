# GetXmlFieldInfo AddPicture filename collection trace — 2026-12-28

## Source and reproducibility

- Repository: `meicamghe/EMWAT-Linux`
- Feature branch: `fix/signature-sign-data-path-contract-20261219`
- Trace workflow: `52248991050`
- Trace head: `d7f9fe7c399b0c98bdd22354b2fd7e6043282156`
- Workflow conclusion: success; all 31 steps completed.
- Artifact: `18031027661` (`emwat-signature-xml-trace`).
- Independent confirmation on the later PR head:
  - Workflow: `52251699912`
  - Head: `356de87a0ee576904f1b2770e06fc32e0fab8d86`
  - Artifact: `18030999187` (`emwat-word-field-refresh-trace`)
  - Files: `procedure-004BCA88-GetXmlFieldInfo.md`, `runtime-helper-and-consumer-windows.md`, and `native-string-runtime-imports.md`.
- Relevant files in the primary artifact:
  - `range-addpicture-arguments/GetXmlFieldInfo-complete.md`
  - `range-addpicture-arguments/GetCaptionItemFont-complete.md`
  - `procedure-004C0410.md` (`AddImagesToDoc`)
  - `procedure-004C0550.md` (`GetDocFieldIndex`)
  - `twordviewer-field-refs.md`
  - `viewer-interface-field/viewer-field-40-48-read-write.md`

The traces are static x86/Delphi analysis. They are not a same-document runtime capture and do not establish a Writer graphic anchor.

## Confirmed AddPicture filename dataflow inside GetXmlFieldInfo

In `TWordViwer.GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`), the loop at `0x004BECD3–0x004BEE0C` uses the parameter stored at `[EBP+0x10]` as an indexed collection:

1. `0x004BE53D–0x004BE547`: the collection at `[EBP+0x10]` is queried through vtable slot `+0x14`; the returned integer is tested as a count.
2. `0x004BE695–0x004BE69A`: the same collection is queried through slot `+0x0C` with the current zero-based index. This is the indexed string getter path.
3. `0x004BE69D–0x004BE6A9`: the returned UnicodeString is passed through RTL thunk `0x00401358`. The package-import crosswalk resolves this thunk to `rtl230.bpl!@System@@WStrFromUStr`, producing the WideString used for the Word automation call.
4. `0x004BE6B4–0x004BE6C0`: the converted WideString is prepared as the filename argument.
5. `0x004BE6C5–0x004BE6CD`: calls WordXP Range.Get_InlineShapes (slot `+0x164`) on the Range held at `[EBP-0x0C]`.
6. `0x004BE6D2–0x004BE6DE`: calls InlineShapes.AddPicture (slot `+0x34`) with the prepared filename and the optional OleVariant arguments.
7. `0x004BE6E3–0x004BE6EE`: queries the collection count again and controls the indexed loop; the returned InlineShape is also selected through slot `+0x8C` before subsequent processing.

The method identities are cross-checked against the Office 10 WordXP typelib used by this project. The conversion thunk is cross-checked against the Delphi BPL package-import table. These are not inferred from TD32 names or displacement alone.

The same `[EBP+0x10]` collection is enumerated again in a second AddPicture loop:

- `0x004BED2E–0x004BED36`: indexed item retrieval through slot `+0x0C`.
- `0x004BED3C–0x004BED42`: the returned UnicodeString is converted through the same `0x00401358` thunk.
- `0x004BED5A–0x004BED66`: obtains the Range InlineShapes collection.
- `0x004BED6B–0x004BED77`: calls InlineShapes.AddPicture (slot `+0x34`) with that converted path.
- `0x004BED7C–0x004BED87`: rechecks Count and controls this second indexed loop.
- `0x004BED89–0x004BED95`: selects the returned InlineShape through slot `+0x8C` when the loop continues.

Thus the same string-list-shaped parameter participates in two distinct native AddPicture loops at `0x004BE6C7` and `0x004BED74`. The two loops are separate call paths within `GetXmlFieldInfo`; do not collapse them into one insertion event or assume they represent duplicate pictures without a runtime fixture.

The collection's concrete producer and type are resolved by the later caller-side stack trace below: it is the `TStringList` created in `GetCaptionItemFont` at `0x004C1AC2–0x004C1AC7`, populated with accepted signData temporary paths, and passed at `0x004C2329`. The two loops therefore consume the accepted signData path list, not an unidentified path collection. The subsequent ProcessWords/JPEG trace proves that each path is also the output filename passed to `TImageEnIO.SaveToFileJpeg`; see [the closed native path-chain trace](WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md).

## The AddPicture receiver Range is created through Document.Paragraphs

The receiver used by the AddPicture calls is the interface local `[EBP-0x0C]`. It is initialized once at the start of the first Word object chain and is later passed as the receiver for `Range.Get_InlineShapes` at `0x004BED60`.

The first call in that chain is now cross-identified:

- `GetXmlFieldInfo` calls `[DocumentVTable+0x70]` at `0x004BCF65`, with the output interface pointer `[EBP-0xEC]`.
- The TD32-named wrapper `TWordDocument.Get_Paragraphs` at `0x0042B3EC` independently calls the same interface slot `+0x70` at `0x0042B41D`. This establishes that the slot is `_Document.Paragraphs`, and `[EBP-0xEC]` is the returned Paragraphs collection.
- The caller then invokes slot `+0x40` on the returned Paragraphs interface, with an index value `1` and an output interface pointer prepared on the stack. The exact member name and returned interface type are unresolved.
- Slot `+0x38` on that returned interface is called with an output interface pointer and no explicit input value. Its exact member/type is unresolved.
- Slot `+0x30` on the next returned interface is called with index value `1` and an output interface pointer. Its exact member/type is unresolved.
- Slot `+0x28` on that returned interface is called with an output interface pointer and no explicit input value. It returns the final interface stored in `[EBP-0x0C]`.
- The later `Range.Get_InlineShapes` call at `0x004BED60` uses that exact final local as its Range receiver.

The first method is identified as `_Document.Get_Paragraphs` by the native TD32 wrapper `TWordDocument.Get_Paragraphs` at `0x0042B3EC`, which calls the same document slot `+0x70` at `0x0042B41D`. This is direct evidence from the target binary.

**Important type-library mismatch:** a publicly available 2003-generated `WordXP.pas` copy in `rfriedr1/SAMS` places `_Document.Get_Paragraphs` at `+0x74`, `Get_Fields` at `+0x84`, and `Get_Content` at `+0xC4`; the target binary's named wrappers call the corresponding members at `+0x70`, `+0x80`, and `+0xDC`. That source is therefore not a valid vtable crosswalk for this binary's `_Document` interface and is explicitly not used to name the intermediate slots.

The final target is proven to be a Word Range because the subsequent `+0x164` call matches `Range.Get_InlineShapes` in the Office 10 Range crosswalk. The intermediate methods `+0x40/+0x38/+0x30/+0x28` remain unresolved, so the final target is not yet proven to be the first paragraph's whole range, a particular word/character, a field, or a bookmark. Do not infer the final anchor from the literal index values alone.

Static source: `analysis-input/EmwatMethods.bpl1`, Git blob SHA `9b1943c6f9bef982e93bb635f7db6ef732e56d36`; `GetXmlFieldInfo` procedure trace artifact `18030343343`; WordXP wrapper symbol index artifact `18031560938`.

## Caption-path callsites and exact path-list argument mapping

`GetCaptionItemFont` (`0x004C19C0–0x004C2B1F`) calls `GetXmlFieldInfo` at two callsites:

- `0x004C1A82`: an earlier/preflight invocation. Its stack argument mapping is separate and is not used as evidence for the accepted signData path list.
- `0x004C2329`: the later image-field invocation, after the accepted path list has been created and populated.

At the later callsite, stack balance resolves the callee's collection argument exactly:

1. `GetCaptionItemFont` creates a `TStringList` at `0x004C1AC2–0x004C1AC7`, storing the object in local `[EBP-0x24]`.
2. Each accepted temporary path produced by the native segment writer is added to that list through its `Add` method (slot `+0x3C`); the list is then iterated with Count (`+0x14`) and indexed Strings (`+0x0C`).
3. Before the direct `GetXmlFieldInfo` call at `0x004C2329`, the caller leaves six stack arguments after the preceding interface dispatch consumes its own three arguments. In order at the callee these map to:
   - `[EBP+0x08]`: dynamic-array bound/count;
   - `[EBP+0x0C]`: dynamic-array data pointer;
   - `[EBP+0x10]`: the exact caller local `[EBP-0x24]` — the same `TStringList` of accepted temporary image paths;
   - `[EBP+0x14]`, `[EBP+0x18]`, and `[EBP+0x1C]`: the remaining caller arguments.
4. The `GetXmlFieldInfo` AddPicture loops enumerate that `[EBP+0x10]` list. Thus the filenames supplied to `InlineShapes.AddPicture` come from the same `TStringList` populated with accepted native signData temporary paths.

The `[EBP+0x10]` collection is therefore no longer merely a string-list-shaped candidate: its concrete object provenance is the `TStringList` created and populated by `GetCaptionItemFont` before the `0x004C2329` invocation. The earlier `0x004C1A82` call remains a distinct preflight invocation.

## Word Range receiver for AddPicture

The `GetXmlFieldInfo` EDX receiver is the WordXP document interface (stored at `[EBP-0x04]`); the same receiver uses slot `+0x2EC` for `_Document.Protect`. The routine obtains a Word Range into local `[EBP-0x0C]` through the document's range-producing slot `+0x70` (call sites include `0x004BCF63`, `0x004BD69E`, and `0x004BE056`). That Range is the receiver for:

- Range.Get_InlineShapes at `+0x164`;
- InlineShapes.AddPicture at `+0x34`;
- InlineShape.Select at `+0x8C`.

The high-confidence interpretation of the document slot `+0x70` is `_Document.Range(Start, End)`, based on the typed document receiver, optional argument shape, and returned Range interface. The exact numeric bounds and their relationship to the target Word Field.Result range are not yet established. See [the document Range/AddPicture anchor trace](WORD-GETXMLFIELDINFO-DOCUMENT-RANGE-ADDPICTURE-ANCHOR-2026-12-28.md).

## What this proves and what remains open

### Proven

- Native Word receives a filename string sourced from an indexed item in the exact `TStringList` created by `GetCaptionItemFont`.
- That list contains the accepted signData temp paths.
- `ProcessWords` receives each same path and passes it as the `SaveToFileJpeg` output filename.
- `GetXmlFieldInfo` enumerates that same list and passes each path to the Office 10 `Range.Get_InlineShapes → InlineShapes.AddPicture` sequence.
- The returned InlineShape is selected through its typed WordXP interface.
- The path-level chain is therefore closed from accepted signData segment to Word AddPicture filename.

### Not proven

- Whether the two AddPicture loops execute in mutually exclusive branches or represent distinct insertion passes.
- The exact intermediate interface names and method semantics in the Document.Paragraphs → Range chain used to obtain `[EBP-0x0C]`.
- Which AddPicture/InlineShape corresponds to each Word field and each Writer graphic anchor.
- Native rasterization parity at pixel level, including caption geometry and fonts.
- Explicit signer identity and correct two-signer image association. No list order or index is a signer identity.

## Remaining trace targets

1. Resolve the exact image-loader contract at `0x00401140`, plus the GEAR resolution conversion constants and returned scalar semantics.
2. Recover the precise Word Range numeric bounds and the resulting InlineShape anchor for a target field.
3. Capture one same-document runtime fixture with the generated file, AddPicture filename, resulting InlineShape/Range anchor, and independently measured Writer graphic anchor.
4. Repeat the full anchor and explicit-identity crosswalk independently for each signer in a two-signer letter.

No production Writer graphic mutation is enabled. No signer identity is inferred from collection order, path index, image order, size, or technical twin labels. Package-producing workflows remain intentionally skipped; no final Linux package or release is created.
