# Word Range +0x164 call-site audit — corrected with staged AddPicture arguments

Date: 2026-12-28

Source evidence:
- XML trace run 52229042799, artifact 18023547511, source commit 26166dd8b13ae72a6ce134a942eb332797d66528.
- StrToAlign/Word Range-bound trace run 52230800007, artifact 18024376239, source commit 8f2e79ec635341b05598d1b35e86e7f7f4d47514.
- Office 10 WordXP.pas generated from MSWORD.OLB (2003-12-11).

## 1. Receiver provenance

In `GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`), at `0x004BE8E0`, the code calls the saved WordXP `_Document` receiver at slot `+0x2C8`, with the two Range-bound OleVariant inputs and an output interface pointer. The output is stored in local `[EBP-0x0C]`.

The WordXP wrapper crosswalk identifies `_Document.Range(var Start: OleVariant; var End: OleVariant)` at this receiver slot. Thus `[EBP-0x0C]` is the Range interface returned by `Document.Range`.

## 2. Corrected path-bearing call at 0x004BED60

The earlier call-shape-only interpretation was incomplete because it treated the stack at the getter call as if it contained only arguments for that call. The native caller deliberately pre-stages the lower arguments for the immediately following AddPicture call.

Exact order:

1. `0x004BECF0`: push hidden result-interface output `[EBP-0x10]` for the later AddPicture call.
2. `0x004BECF6–0x004BED25`: initialize three OleVariant temporaries with `EmptyParam` and push them in reverse formal-parameter order: Range `[EBP-0x518]`, SaveWithDocument `[EBP-0x528]`, LinkToFile `[EBP-0x538]`.
3. `0x004BED26–0x004BED36`: retrieve the current TStringList item by index and convert it to WideString.
4. `0x004BED47–0x004BED4D`: push that WideString as AddPicture's first formal argument, FileName.
5. `0x004BED4E–0x004BED60`: push the output-interface argument for `Range.Get_InlineShapes`, push Range receiver `[EBP-0x0C]`, and call slot `+0x164`. This getter consumes its own output argument; the lower pre-staged AddPicture arguments remain on the stack.
6. `0x004BED6B–0x004BED74`: push the returned InlineShapes receiver `[EBP-0x544]` and call slot `+0x34`. The remaining stack is exactly FileName, LinkToFile, SaveWithDocument, Range, and the hidden InlineShape result pointer expected by AddPicture.
7. `0x004BED89–0x004BED95`: call the returned InlineShape `[EBP-0x10]` through slot `+0x8C`.

The call sequence is therefore confirmed as:

`Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, EmptyParam, EmptyParam, EmptyParam) → InlineShape.Select`.

## 3. Office 10 typelib crosswalk

The exact WordXP interface member order confirms:

- Range IID `0002095E-0000-0000-C000-000000000046`: method index 82 is `Get_InlineShapes`; slot calculation `0x1C + 82*4 = +0x164`.
- InlineShapes IID `000209A9-0000-0000-C000-000000000046`: method index 6 is `AddPicture(FileName, LinkToFile, SaveWithDocument, Range): InlineShape`; slot `+0x34`.
- InlineShape IID `000209A8-0000-0000-C000-000000000046`: method index 28 is `Select`; slot `+0x8C`.

This corrects the earlier statement in this file that the path-bearing call could not be named as the conventional getter/AddPicture pair. That statement failed to account for the arguments staged below the getter's own output parameter.

## 4. Other +0x164 callsites remain distinct

The complete XML trace records six calls on the Range-shaped receiver at slot `+0x164`:

| Call VA | Observed shape | Interpretation |
|---|---|---|
| `0x004BE5C4` | two output-pointer addresses | separate call path; do not infer AddPicture |
| `0x004BE607` | integer 1 + output pointer | separate call path |
| `0x004BE6C7` | WideString path + output pointer | separate path-bearing call; not conflated with the proven later call |
| `0x004BE979` | output-pointer address | separate call path |
| `0x004BE9BC` | integer 1 + output pointer | separate call path |
| `0x004BED60` | WideString path + output pointer, with lower AddPicture args pre-staged | confirmed Range.Get_InlineShapes call followed by InlineShapes.AddPicture |

The method identity at `+0x164` is confirmed for the `0x004BED60` callsite by the stack layout and Office 10 typelib. Do not automatically assign the same semantic interpretation to every other callsite without examining its own stack staging and call sequence.

## 5. Remaining boundary

The native Word picture-insertion boundary is closed for the `0x004BED60` callsite. This does not close the final Linux/LibreOffice association:

- the exact mapping from each generated JPEG/path and matched Word field key to the resulting Word InlineShape must be preserved;
- the resulting Word InlineShape must then be joined to the correct Writer graphic anchor in the same document;
- multiple segments per field and ambiguous/missing anchors must fail closed;
- signer identity must come only from explicit same-document signer metadata and verified field anchors, never image order, segment order, payload size, ordinal, or technical marker suffix.

Production Writer graphic mutation remains disabled until that same-document crosswalk is proven.
