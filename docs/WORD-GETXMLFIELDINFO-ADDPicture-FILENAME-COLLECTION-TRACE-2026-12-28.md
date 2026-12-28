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

The evidence establishes a string-list-shaped indexed collection: `+0x14` behaves as Count, `+0x0C` returns a UnicodeString item, and that item is converted to WideString before being passed as the AddPicture filename in both loops. This narrows the parameter to a path-string collection, but does **not** establish its concrete Delphi class/interface name or prove whether each path was created by ProcessWords, by the earlier signData temp-file writer, or by another producer.

## Caption-path callsites and the unresolved formal-argument join

`GetCaptionItemFont` (`0x004C19C0–0x004C2B1F`) calls `GetXmlFieldInfo` at two callsites:

- `0x004C1A82`
- `0x004C2329`

Both callsites prepare multiple stack arguments before the direct call. The value at `[EBP+0x10]` in `GetCaptionItemFont` is also forwarded in EDX to `FillMSWFields` at `0x004C2294`, and a value from the caller frame is pushed among the arguments prepared for each `GetXmlFieldInfo` call. However, the pre-call interface dispatches and the open-array lowering in the `GetXmlFieldInfo` prologue mean that the exact mapping from each caller-frame slot to the callee's formal `[EBP+0x10]` collection parameter has not yet been reconciled. Therefore this trace does not yet prove that the collection enumerated for AddPicture is the accepted signData path list, the ProcessWords output list, or any particular caller-local object.

Within `GetCaptionItemFont`, the accepted temporary-path loop index (`EBX`) and the byte passed as the second index-like argument to `StrToAlign` (`[EBP-0x2A]`) remain separate. This trace does not collapse those values into a signer index or Word/Writer field ordinal.

## What this proves and what remains open

### Proven

- Native Word receives a filename string sourced from an indexed collection item.
- That string is passed to the actual Office 10 `Range.Get_InlineShapes → InlineShapes.AddPicture` sequence.
- The returned InlineShape is selected through its typed WordXP interface.
- The collection is the same parameter forwarded into both `GetXmlFieldInfo` invocations from `GetCaptionItemFont`.

### Not proven

- The concrete runtime type and producer/population site of the `[EBP+0x10]` collection.
- Whether its items are raw signData staging paths, ProcessWords output paths, previously prepared image paths, or a mixture.
- Whether a particular AddPicture call corresponds to a particular signData segment, XML signText child, signer, or Word field.
- The corresponding LibreOffice Writer graphic and its exact document anchor.
- Native rasterization parity or correct two-signer image association.

## Next trace targets

1. Recover the concrete collection type from the caller-side parameter declaration and construction/assignment path; follow the value from `GetDocFieldIndex → AddImagesToDoc → GetCaptionItemFont → GetXmlFieldInfo`.
2. Trace the producer of every item returned by the collection's `Item(index)`, including the exact path passed to `ProcessWords` and any resulting path written back into the collection.
3. Capture one document invocation with the collection item, generated output file, AddPicture filename, resulting InlineShape/Range anchor, and independently measured Writer graphic anchor.
4. Repeat the complete crosswalk independently for each signer in a two-signer letter.

No production Writer graphic mutation is enabled. No signer identity is inferred from collection order, path index, image order, size, or technical twin labels. Package-producing workflows remain intentionally skipped; no final Linux package or release is created.
