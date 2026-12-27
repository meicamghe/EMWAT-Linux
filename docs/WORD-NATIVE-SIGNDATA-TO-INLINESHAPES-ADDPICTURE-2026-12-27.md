# Native signData path reaches Word InlineShapes.AddPicture (2026-12-27)

## Evidence inputs

- Native procedure trace: workflow run `52080699472`, artifact `17964457274`, source commit `a0d163ea37648f27fd610098e37544c6d6eadfa3`; file `procedure-004BCA88-GetXmlFieldInfo.md`.
- WordXP dispatch trace: workflow run `52080699462`, artifact `17963524693`, source commit `a0d163ea37648f27fd610098e37544c6d6eadfa3`; files `procedure-004314D0.md` and `procedure-0042CA50.md`.
- Exact Office 10 WordXP typelib crosswalk: `WordXP.pas`, generated 2003-12-11 from `MSWORD.OLB`; independently retrieved from public repository `rfriedr1/SAMS`, commit `47cc131e99b5bb3c7ae7de57022bb2a54601516a`, path `Worddriver/WordXP/WordXP.pas`. This is the same typelib generation date as the project’s checked WordXP trace notes. The relevant interface IIDs and declaration order are listed below.

## Exact same-document Word picture insertion chain

The previous trace proved that the signature path list is enumerated by `GetXmlFieldInfo` and each path is converted from UnicodeString to WideString. The current trace closes the next COM boundary:

1. At `0x004BE8E0`, `GetXmlFieldInfo` calls the saved WordXP `_Document` receiver through slot `+0x2C8`, passing the two OleVariant arguments at `[EBP-0x28]` and `[EBP-0x38]`, and receives an interface at `[EBP-0x0C]`.
2. The exact `_Document` declaration in Office 10 WordXP.pas identifies slot `+0x2C8` as `Range(var Start: OleVariant; var End_: OleVariant): Range`. The two-argument wrapper `TWordDocument.Range(OleVariant, OleVariant)` at `0x004314D0` independently calls the same slot `+0x2C8` at `0x00431519`.
3. The returned interface is therefore Word `Range`, IID `0002095E-0000-0000-C000-000000000046`.
4. At `0x004BED60`, the code calls that Range receiver through slot `+0x164`. In the exact Range interface declaration, zero-based method index `(0x164 - 0x1C) / 4 = 82` is `Get_InlineShapes: InlineShapes`.
5. The getter returns Word `InlineShapes`, IID `000209A9-0000-0000-C000-000000000046`, into `[EBP-0x544]`.
6. At `0x004BED74`, the returned InlineShapes receiver is called through slot `+0x34`. In the exact InlineShapes declaration, zero-based method index `(0x34 - 0x1C) / 4 = 6` is `AddPicture(const FileName: WideString; var LinkToFile: OleVariant; var SaveWithDocument: OleVariant; var Range: OleVariant): InlineShape`.
7. The WideString path retrieved from the signData TStringList was pushed before the Range getter so it remains on the call stack for the subsequent `AddPicture` call. Three OleVariant temporaries are initialized immediately before this sequence and passed as the three optional AddPicture arguments. The AddPicture return interface is stored in `[EBP-0x544]`.

This is a direct, typelib-verified Word picture insertion call. It supersedes the earlier conservative statement that no picture insertion method had been identified in `GetXmlFieldInfo`. The exact chain is:

`signData segment → Createtiff.PrintWordDoc temp path → TStringList → GetXmlFieldInfo indexed path → Document.Range(Start, End) → Range.InlineShapes → InlineShapes.AddPicture(FileName, LinkToFile, SaveWithDocument, Range)`.

## Important remaining join

This proves the path is inserted into a Word InlineShape through a Word Range object. It does **not yet** prove the semantic identity of the exact Range or the corresponding LibreOffice Writer graphic anchor.

Still to establish:

- How the two OleVariant inputs at `[EBP-0x28]` and `[EBP-0x38]` are constructed, and what Word document positions they denote.
- The values and semantics of the three OleVariant AddPicture arguments (the trace shows initialized temporaries, but their default values/flags must be decoded before naming behavior such as link/embed).
- Whether the resulting InlineShape's Range/Field/anchor can be joined to the exact DOCPROPERTY field key selected earlier by `CollectFieldsSets`.
- The same-document mapping from that Word Range/InlineShape to the corresponding Writer graphic anchor, without relying on collection order, image index, or visual position.

Do not yet enable Writer graphic mutation. Keep the existing fail-closed `skipped_no_exact_mapping` behavior until the Writer-side anchor identity is proven and round-trip tested.

No production code was changed. No Linux package or release was built.
