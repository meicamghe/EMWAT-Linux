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

## The AddPicture receiver is the later Document.Range result

The local interface storage `[EBP-0x0C]` is reused for two distinct Word dispatch phases inside `GetXmlFieldInfo`; the earlier Paragraphs-rooted phase is **not** the AddPicture receiver.

1. At `0x004BCF22`, `[EBP-0x0C]` is initialized as an interface local.
2. The early call at `0x004BCF65` uses the document receiver `[EBP-0x04]` at slot `+0x70`. The TD32 wrapper `TWordDocument.Get_Paragraphs` at `0x0042B3EC` independently calls the same slot `+0x70` at `0x0042B41D`; this establishes the early Paragraphs-rooted phase.
3. That early phase performs several other interface calls through `[EBP-0x0C]`, including `+0x164`, but these are not the later AddPicture sequence. The exact intermediate interface names in this early phase remain unresolved.
4. At `0x004BE8CC–0x004BE8E0`, the routine clears and repopulates the same `[EBP-0x0C]` local by calling the saved WordXP document receiver through slot `+0x2C8`, with the two OleVariant bounds staged at `[EBP-0x28]` and `[EBP-0x38]`. The Office 10 WordXP crosswalk identifies this call as `_Document.Range(Start, End)`.
5. The later call at `0x004BED60` uses this newly returned Range local at slot `+0x164`, which the Office 10 Range crosswalk identifies as `Range.Get_InlineShapes`.
6. The returned collection is then called at `+0x34` at `0x004BED74`; with the AddPicture arguments pre-staged below the Range getter's own output pointer, this is `InlineShapes.AddPicture(FileName, EmptyParam, EmptyParam, EmptyParam)`. The returned InlineShape is selected through `+0x8C` (`InlineShape.Select`).

Thus the insertion path is:

`_Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select`.

The earlier `Document.Paragraphs` dispatch is a separate phase that reuses the same stack-local storage; it must not be used as the provenance of the Range passed to `AddPicture`. The bound-producing instructions are now narrowed further by the completed StrToAlign/Range-bound trace (workflow `52261530696`, artifact `18037680064`):

- In the AddPicture loop, `[EBP+0x10]` is queried through slot `+0x14` for a count; the loop index is held in `EBX` and an item is retrieved through slot `+0x0C`. The exact collection/interface type is still unresolved.
- Earlier in the same routine, after the interface-dispatch sequence at `0x004BE80B–0x004BE835`, the numeric value held in `[EBP-0x60]` is transformed into two separate Variant values: `[EBP-0x28]` from `value + 1`, and `[EBP-0x38]` from `value - 0x2A`. Both conversions go through `0x004034E8`, whose package import is `rtl230.bpl!@System@Variants@@OleVarFromInt`.
- Those two Variant locals are then passed to the WordXP document receiver at slot `+0x2C8`; the Office 10 crosswalk identifies that member as `_Document.Range(Start, End)`.
- The Range receiver returned by that call is then used for `Range.Get_InlineShapes` and `InlineShapes.AddPicture`.

This proves the bounds are not literal fixed constants: they are arithmetic transformations of a runtime value returned by an earlier item/property lookup. It does **not** yet establish which semantic coordinate the value represents, the exact argument-to-bound ordering under this target's dispatch convention, or the target field/bookmark. In particular, do not treat `value + 1` or `value - 0x2A` as signer identity, field ordinal, or Writer anchor without resolving the source interface and runtime fixture.

The actual values and semantic source of the two Range bounds, and their association with a particular Word field or bookmark, remain to be resolved. This does not yet identify a Writer graphic anchor or signer.

The exact Office 10 slot crosswalk and staged AddPicture stack arguments are recorded in [the Range/InlineShapes slot-order correction](WORD-RANGE-INLINESHAPES-SLOT-ORDER-CROSSCHECK-2026-12-27.md) and [the receiver-phase separation trace](WORD-PARAGRAPHS-ROOTED-0164-DISPATCH-SEPARATION-2026-12-28.md).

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


## Exact-head control-flow resolution — 2026-12-29

This addendum supersedes the earlier open question about whether the two AddPicture loops are mutually exclusive.

### Exact evidence

- Source head: `b3c1c1deee7833362ff2c91ae03dc869e9b1457b`.
- Workflow: `52290549612` — EMWAT signData StrToAlign and Word Range-bound trace, completed successfully.
- Artifact: `18049995082` — `emwat-signature-strtoalign-range-trace`.
- The artifact's `GetXmlFieldInfo-procedure.md` decodes the complete procedure: 12,688/12,688 bytes, 3,413 instructions.

### Two mutually exclusive AddPicture branches

The complete control flow distinguishes two branches:

1. **Existing-range branch — AddPicture at `0x004BE6C7`.**
   - The guard at `0x004BE49E`, `0x004BE4C1`, and `0x004BE505` enters the fallback target `0x004BE80B` when either Variant bound equals 1 or when the computed difference is not greater than 1.
   - When the guard passes, the routine enters the earlier branch. It iterates the same `[EBP+0x10]` path collection in descending index order, obtains InlineShapes from the current Range local `[EBP-0x0C]` through `+0x164`, then calls collection slot `+0x34` at `0x004BE6DB`.
   - The Office 10 WordXP typelib crosswalk identifies `+0x34` as `InlineShapes.AddPicture`; the call stages the filename and three `EmptyParam` optional arguments.
   - This branch exits the routine through `0x004BE803 → 0x004BEEF3`; it does not fall through into the fallback branch.

2. **Document.Range fallback branch — AddPicture at `0x004BED74`.**
   - The guard-failure target `0x004BE80B` obtains the first bound from the earlier interface result plus 1 and the second from a distinct interface result minus `0x2A`.
   - At `0x004BE8E0`, the document receiver calls the Office 10 `_Document.Range(Start, End)` slot `+0x2C8`, replacing the Range local `[EBP-0x0C]`.
   - The later `0x004BED60` call obtains `Range.Get_InlineShapes` through `+0x164`; `0x004BED74` calls `InlineShapes.AddPicture` through `+0x34`, again with the filename and three `EmptyParam` optional arguments.
   - This branch also iterates the same path collection from `Count - 1` down to zero and selects the returned InlineShape through `+0x8C`.

### Corrected conclusion

The two AddPicture callsites are **alternative control-flow branches**, not two sequential insertion passes in one invocation. The first branch uses the Range object already held in the local before the fallback block; the second branch explicitly obtains a new Range from `_Document.Range(Start, End)`. The first branch's Range provenance and the runtime reason for choosing either branch still require a paired Word fixture. Do not describe both calls as using the later `Document.Range` result.

Both branches consume the same accepted signData path-list argument and use the same Office 10 AddPicture method. This resolves branch exclusivity and the AddPicture method identity; it does not resolve path-index-to-InlineShape identity, signer identity, or the final Writer graphic anchor.

### Remaining proof boundary

- The semantic type and origin of the first branch's pre-existing Range receiver remain unresolved.
- The second Range bound still comes from a distinct interface path; its exact IID/member semantics and Word runtime normalization remain unresolved.
- A same-document Windows Word capture is still required to pair each path with its resulting InlineShape/anchor and compare that with the independently measured Writer graphic anchor.
- Production Writer graphic mutation remains disabled.
