# Word Range +0x164 call-site audit — receiver provenance correction

Date: 2026-12-28

## Source evidence

- XML trace run 52229042799, artifact 18023547511, source commit 26166dd8b13ae72a6ce134a942eb332797d66528.
- StrToAlign/Word Range-bound trace run 52231220723 (run #87), artifact 18025195263, source commit a85a93549835dd0be34747a93ec9a9bf105a4ba6.
- WordXP COM helper trace run 52231220685 (run #414), artifact 18024077258, source commit a85a93549835dd0be34747a93ec9a9bf105a4ba6.
- Office 10 WordXP.pas generated from MSWORD.OLB (2003-12-11).

## 1. Critical receiver-provenance correction

The previous revision overgeneralized the receiver at `[EBP-0x0C]`. It is not the same interface throughout `GetXmlFieldInfo`.

- At `0x004BCF22`, `0x004BD65D`, and `0x004BDFD9`, the code initializes and stages `[EBP-0x0C]` as an output pointer while constructing a nested Word interface chain rooted in `_Document.Get_Paragraphs`.
- The same frame then uses the returned `[EBP-0x0C]` interface at `0x004BE522`, `0x004BE5C4`, `0x004BE607`, and `0x004BE6C7`. Its exact IID and concrete WordXP interface type are not yet proven from the chain.
- At `0x004BE8CC–0x004BE8E0`, the code explicitly reinitializes `[EBP-0x0C]` and fills it using the saved WordXP `_Document` receiver at slot `+0x2C8`, passing the two OleVariant bounds `[EBP-0x28]` and `[EBP-0x38]`. The WordXP crosswalk identifies this call as `_Document.Range(var Start, var End)`.
- Therefore only the later calls `0x004BE979`, `0x004BE9BC`, and `0x004BED60` are proven to use the explicit `Document.Range` receiver.

The WordXP wrapper crosswalk also establishes that `_Document.Get_Paragraphs` uses slot `+0x70` (wrapper `TWordDocument.Get_Paragraphs` at `0x0042B41D`), while `_Document.Get_Content` uses slot `+0xDC` (wrapper at `0x0042BE22`). The earlier nested chain starts at the Paragraphs getter; it must not be relabelled as Document.Content or as Document.Range.

## 2. Confirmed AddPicture callsite: 0x004BED60

The call at `0x004BED60` occurs after the explicit `Document.Range` call at `0x004BE8E0`, so its receiver provenance is established.

1. `0x004BECF0`: prepare hidden result-interface output `[EBP-0x10]`.
2. `0x004BECF6–0x004BED25`: prepare and push three OleVariant placeholders `[EBP-0x518]`, `[EBP-0x528]`, and `[EBP-0x538]`.
3. `0x004BED26–0x004BED36`: retrieve TStringList item at index EBX into `[EBP-0x540]`.
4. `0x004BED36–0x004BED42`: convert it to WideString in `[EBP-0x53C]`.
5. `0x004BED47–0x004BED4D`: push that WideString as FileName.
6. `0x004BED4E–0x004BED60`: prepare InlineShapes output, push the explicit Range receiver `[EBP-0x0C]`, call slot `+0x164`.
7. `0x004BED6B–0x004BED74`: push returned InlineShapes receiver `[EBP-0x544]`, call slot `+0x34`. The remaining stack arguments match FileName, three OleVariant arguments, and the hidden InlineShape result output.
8. `0x004BED89–0x004BED8F`: call slot `+0x8C` on returned InlineShape object `[EBP-0x10]`.

Office 10 typelib crosswalk:
- Range IID `0002095E-0000-0000-C000-000000000046`: method index 82 is `Get_InlineShapes`, slot `+0x164`.
- InlineShapes IID `000209A9-0000-0000-C000-000000000046`: method index 6 is `AddPicture(FileName, LinkToFile, SaveWithDocument, Range): InlineShape`, slot `+0x34`.
- InlineShape IID `000209A8-0000-0000-C000-000000000046`: method index 28 is `Select`, slot `+0x8C`.

Thus `0x004BED60` is confirmed as:
`Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, OleVariantArg1, OleVariantArg2, OleVariantArg3) → InlineShape.Select`.

The three OleVariant placeholders are initialized through helper `0x00403550`. The completed import-thunk trace resolves `0x00403550 → [0x0062F380] → rtl230.bpl!@System@Variants@EmptyParam$qqrv`; all three arguments are therefore Delphi `EmptyParam`. See [WORD-RANGE-ADDPicture-EMPTY-PARAM-HELPER-TRACE-2026-12-28.md](WORD-RANGE-ADDPicture-EMPTY-PARAM-HELPER-TRACE-2026-12-28.md).

## 3. Other callsites: evidence-bounded classification

| Call VA | Receiver provenance | Observed next calls | Current classification |
|---|---|---|---|
| `0x004BE5C4` | `[EBP-0x0C]` from the earlier nested Paragraphs-rooted chain; exact IID unresolved | returned object at +0x28; count-like result then controls a loop | unresolved interface/collection operation; not yet named InlineShapes |
| `0x004BE607` | same earlier nested-chain interface | staged integer 1; returned object at +0x30; follow-on object call at +0x88 | unresolved indexed-object operation |
| `0x004BE6C7` | same earlier nested-chain interface | path string and three OleVariant placeholders staged; returned object at +0x34; returned interface at +0x8C | AddPicture-shaped call sequence, but not yet proven AddPicture because the receiver IID at +0x164 is unresolved |
| `0x004BE979` | explicit `Document.Range` receiver created at `0x004BE8E0` | returned object at +0x28; count-like result | Range.Get_InlineShapes followed by count-like operation |
| `0x004BE9BC` | explicit `Document.Range` receiver | staged integer 1; returned object at +0x30; follow-on object call at +0x88 | Range-bound indexed-object operation; exact +0x88 member not named |
| `0x004BED60` | explicit `Document.Range` receiver | FileName and three OleVariant placeholders; returned object at +0x34; returned InlineShape at +0x8C | confirmed Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select |

The earlier revision's claim that `0x004BE6C7` is a second confirmed AddPicture callsite is withdrawn. Its stack shape is AddPicture-compatible, but receiver provenance is not yet closed. The `+0x34` call cannot be named by displacement and arguments alone.

## 4. Range-bound source

The explicit Range is created at `0x004BE8E0` using local OleVariants `[EBP-0x28]` and `[EBP-0x38]`. The trace shows those values are built and compared in multiple preceding field/character loops; the first bound path includes a `Field.Result.End + 1` value, while the second bound comes from a distinct XML/interface-derived path. The second bound is still unresolved; do not substitute the historical synthetic `n-42` hypothesis.

## 5. Remaining proof work

1. Resolve the nested Paragraphs-rooted interface chain that populates `[EBP-0x0C]` before `0x004BE8E0`, including each receiver IID and each +0x40/+0x38/+0x30/+0x28 member.
2. Helper `0x00403550` is resolved as `System.Variants.EmptyParam`; the three confirmed AddPicture optional arguments are closed.
3. Resolve the exact second Range bound from the XML/interface producer.
4. Preserve the exact mapping from each generated JPEG/path and matched Word field key to each resulting Word InlineShape.
5. Join each Word InlineShape to the correct Writer graphic anchor in the same document. Missing, duplicate, or ambiguous anchors must fail closed.

Signer identity must come only from explicit same-document signer metadata plus verified field anchors, never image order, segment order, payload size, ordinal, or technical marker suffix. Production Writer graphic mutation remains disabled.
