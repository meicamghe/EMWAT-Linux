# GetXmlFieldInfo AddPicture filename collection trace — 2026-12-28

## Source and reproducibility

- Repository: `meicamghe/EMWAT-Linux`
- Feature branch: `fix/signature-sign-data-path-contract-20261219`
- Trace workflow: `52248991050`
- Trace head: `d7f9fe7c399b0c98bdd22354b2fd7e6043282156`
- Workflow conclusion: success; all 31 steps completed.
- Artifact: `18031027661` (`emwat-signature-xml-trace`).
- Relevant files in the artifact:
  - `range-addpicture-arguments/GetXmlFieldInfo-complete.md`
  - `range-addpicture-arguments/GetCaptionItemFont-complete.md`
  - `procedure-004C0410.md` (`AddImagesToDoc`)
  - `procedure-004C0550.md` (`GetDocFieldIndex`)
  - `twordviewer-field-refs.md`
  - `viewer-interface-field/viewer-field-40-48-read-write.md`

The trace is static x86/Delphi analysis. It is not a same-document runtime capture and does not establish a Writer graphic anchor.

## Confirmed AddPicture filename dataflow inside GetXmlFieldInfo

In `TWordViwer.GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`), the loop at `0x004BECD3–0x004BEE0C` uses the parameter stored at `[EBP+0x10]` as an indexed collection:

1. `0x004BECD3–0x004BECD8`: obtains the collection interface and calls its `+0x14` slot to get the item count.
2. `0x004BED2C–0x004BED33`: calls the same interface's `+0x0C` slot with the current zero-based index and receives an item interface/value.
3. `0x004BED36–0x004BED42`: passes the returned value through RTL helper `0x00401358`, producing the string held at `[EBP-0x53C]`.
4. `0x004BED47`: pushes that string as the filename argument for the next Word call sequence.
5. `0x004BED60`: calls WordXP Range.Get_InlineShapes (slot `+0x164`) on the Range held at `[EBP-0x0C]`.
6. `0x004BED74`: calls InlineShapes.AddPicture (slot `+0x34`) with the prepared filename and three optional OleVariant arguments already initialized as EmptyParam.
7. `0x004BED8F`: calls InlineShape.Select (slot `+0x8C`) on the returned InlineShape when another iteration follows.

The method identities are cross-checked against the Office 10 WordXP typelib used by this project. They are not inferred from TD32 names or displacement alone.

This establishes that the AddPicture filename is the string representation of an item returned by the collection passed at `[EBP+0x10]`. It does **not** by itself establish the collection's concrete Delphi class/interface name, nor prove that each item is a ProcessWords-produced JPEG or a staged signData path.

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
