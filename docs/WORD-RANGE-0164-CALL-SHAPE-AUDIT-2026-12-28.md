# Word Range +0x164 call-site audit — complete six-call classification

Date: 2026-12-28

## Source evidence

- XML trace run 52229042799, artifact 18023547511, source commit 26166dd8b13ae72a6ce134a942eb332797d66528.
- Re-run StrToAlign/Word Range-bound trace run 52231220723 (run #87), artifact 18025195263, source commit a85a93549835dd0be34747a93ec9a9bf105a4ba6.
- Office 10 WordXP.pas generated from MSWORD.OLB (2003-12-11).
- Run #87 completed successfully, including full GetXmlFieldInfo procedure trace and the helper crosswalk.

## 1. Receiver provenance

In `GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`), at `0x004BE8E0`, the code calls the saved WordXP `_Document` receiver at slot `+0x2C8`, with the two Range-bound OleVariant inputs and an output interface pointer. The output is stored in local `[EBP-0x0C]`.

The WordXP wrapper crosswalk identifies `_Document.Range(var Start: OleVariant; var End: OleVariant)` at this receiver slot. Thus `[EBP-0x0C]` is the Range interface returned by `Document.Range`.

## 2. Two path-bearing calls are AddPicture

Both `0x004BE6C7` and `0x004BED60` have the same staged-argument pattern. The caller pushes the hidden InlineShape result pointer and the three OleVariant arguments before calling Range.Get_InlineShapes. It then pushes FileName, invokes the Range getter, and immediately invokes the returned InlineShapes receiver at +0x34. The lower arguments remain on the stack and match the Office 10 AddPicture formal argument sequence. The exact OleVariant tag/value is not inferred from the stack shape.

### Callsite 0x004BE6C7

1. `0x004BE64E`: prepare hidden result-interface output `[EBP-0x10]`.
2. `0x004BE656–0x004BE68C`: prepare and push three OleVariant placeholders `[EBP-0x47C]`, `[EBP-0x48C]`, and `[EBP-0x49C]`.
3. `0x004BE68D–0x004BE69A`: retrieve TStringList item at index EBX into `[EBP-0x4A4]`.
4. `0x004BE69D–0x004BE6A9`: convert it to WideString in `[EBP-0x4A0]`.
5. `0x004BE6AE–0x004BE6B4`: push that WideString as FileName.
6. `0x004BE6B5–0x004BE6C7`: prepare InlineShapes output, push Range receiver `[EBP-0x0C]`, call slot +0x164.
7. `0x004BE6D2–0x004BE6DB`: push returned InlineShapes receiver `[EBP-0x4A8]`, call slot +0x34. Remaining stack arguments are FileName, three OleVariant values, and the hidden InlineShape result output.
8. `0x004BE6F0–0x004BE6F6`: call slot +0x8C on the returned InlineShape object `[EBP-0x10]`.

### Callsite 0x004BED60

1. `0x004BECF0`: prepare hidden result-interface output `[EBP-0x10]`.
2. `0x004BECF6–0x004BED25`: prepare and push three OleVariant values `[EBP-0x518]`, `[EBP-0x528]`, and `[EBP-0x538]`.
3. `0x004BED26–0x004BED36`: retrieve TStringList item at index EBX into `[EBP-0x540]`.
4. `0x004BED36–0x004BED42`: convert it to WideString in `[EBP-0x53C]`.
5. `0x004BED47–0x004BED4D`: push that WideString as FileName.
6. `0x004BED4E–0x004BED60`: prepare InlineShapes output, push Range receiver `[EBP-0x0C]`, call slot +0x164.
7. `0x004BED6B–0x004BED74`: push returned InlineShapes receiver `[EBP-0x544]`, call slot +0x34. Remaining stack arguments are FileName, three OleVariant values, and hidden InlineShape result output.
8. `0x004BED89–0x004BED8F`: call slot +0x8C on returned InlineShape object `[EBP-0x10]`.

For both callsites, the Office 10 typelib crosswalk gives:
- Range IID `0002095E-0000-0000-C000-000000000046`: method index 82 is `Get_InlineShapes`, slot `+0x164`.
- InlineShapes IID `000209A9-0000-0000-C000-000000000046`: method index 6 is `AddPicture(FileName, LinkToFile, SaveWithDocument, Range): InlineShape`, slot `+0x34`.
- InlineShape IID `000209A8-0000-0000-C000-000000000046`: method index 28 is `Select`, slot `+0x8C`.

Thus both path-bearing calls are confirmed as:
`Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, OleVariantArg1, OleVariantArg2, OleVariantArg3) → InlineShape.Select`.

The three OleVariant placeholders are prepared through helper `0x00403550`. Their exact variant tag/value is intentionally not called `EmptyParam` until the newly added helper trace resolves that helper's implementation and caller conventions.

## 3. The other four calls are collection/count/item consumers, not AddPicture

The remaining calls have no path-bearing FileName and do not stage the AddPicture argument sequence. Their local stack patterns instead show InlineShapes retrieval/count or indexed object retrieval.

| Call VA | Immediate surrounding sequence | Classification |
|---|---|---|
| `0x004BE5C4` | Range slot +0x164 returns object `[EBP-0x464]`; same object is called at +0x28 and result stored in `[EBP-0x60]` | InlineShapes retrieval followed by count-like call |
| `0x004BE607` | Range slot +0x164 with a lower staged integer 1; returned object `[EBP-0x46C]` is called at +0x30 with an output pointer; returned object `[EBP-0x468]` is then called at +0x88 | indexed object retrieval and follow-on call; exact +0x88 member not named here |
| `0x004BE979` | Range slot +0x164 returns object `[EBP-0x4C8]`; same object is called at +0x28 and result stored in `[EBP-0x60]` | InlineShapes retrieval followed by count-like call |
| `0x004BE9BC` | Range slot +0x164 with a lower staged integer 1; returned object `[EBP-0x4D0]` is called at +0x30 with an output pointer; returned object `[EBP-0x4CC]` is then called at +0x88 | indexed object retrieval and follow-on call; exact +0x88 member not named here |

The paired shapes `0x004BE5C4 → 0x004BE607` and `0x004BE979 → 0x004BE9BC` show the same collection/count then indexed-object pattern. Do not label their +0x88 call as Select until the exact receiver IID/member crosswalk for that returned interface is independently checked.

## 4. Corrected interpretation

The earlier audit incorrectly treated `0x004BE6C7` as a separate unresolved path-bearing call. It is now classified as a second confirmed AddPicture callsite. The six +0x164 calls therefore comprise:
- two Range.Get_InlineShapes calls that feed AddPicture (`0x004BE6C7`, `0x004BED60`);
- two collection/count retrieval calls (`0x004BE5C4`, `0x004BE979`);
- two indexed-object retrieval calls (`0x004BE607`, `0x004BE9BC`).

The two AddPicture sites iterate the same TStringList parameter at different control-flow positions and use the same returned InlineShape result local `[EBP-0x10]`. They are distinct callsites, not evidence of distinct signer identities or separate signature owners.

## 5. Remaining Linux/LibreOffice boundary

The native Word insertion method is now confirmed for both path-bearing callsites. The final Linux association remains open:

- preserve the exact mapping from each generated JPEG/path and matched Word field key to each resulting Word InlineShape;
- join each resulting shape to the correct Writer graphic anchor in the same document;
- handle multiple segments per field without relying on sequence or ordinal;
- fail closed for missing, duplicate, or ambiguous anchors;
- derive signer identity only from explicit same-document signer metadata plus verified field anchors, never image order, segment order, payload size, ordinal, or technical marker suffix.

Production Writer graphic mutation remains disabled until this same-document association is proven.
