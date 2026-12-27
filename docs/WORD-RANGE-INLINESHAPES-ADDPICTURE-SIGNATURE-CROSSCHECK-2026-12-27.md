# Word Range InlineShapes/AddPicture signature cross-check — 2026-12-27

## Purpose
Cross-check the native `GetXmlFieldInfo` call frame against the public Word object model before assigning a name to the Range vtable slot.

## Microsoft Word object model contracts
- `Range.InlineShapes` is a read-only property returning an `InlineShapes` collection:
  https://learn.microsoft.com/en-us/office/vba/api/word.range.inlineshapes
- `InlineShapes.AddPicture` is a method on the `InlineShapes` collection, not a method on `Range`. Its signature is `AddPicture(FileName, LinkToFile, SaveWithDocument, Range)`, returning an `InlineShape`:
  https://learn.microsoft.com/en-us/office/vba/api/word.inlineshapes.addpicture
- The Word PIA metadata exposes the same signature:
  https://learn.microsoft.com/en-us/dotnet/api/microsoft.office.interop.word.inlineshapes.addpicture?view=word-pia

## Native call-frame comparison
In the native `GetXmlFieldInfo` trace:
1. `Document.Range(Start, End)` is strongly matched to the `_Document+0x2C8` dispatch.
2. The returned Range-shaped interface is held in `[EBP-0x0C]`.
3. At `0x004BED60`, that Range-shaped receiver itself is invoked at vtable slot `+0x164` with a generated image-path WideString and an output-interface local.
4. The returned interface is then invoked at slot `+0x34` at `0x004BED74`, with no new explicit argument pushed between those calls.

The native call frame therefore does **not** directly match the documented `Range.InlineShapes` getter (a read-only collection property), and it does **not** directly match the documented four-argument `InlineShapes.AddPicture` signature on the collection. This does not rule out an intermediate Automation dispatch, a different Range method, or an adapter object; it rules out naming these two calls as the conventional getter/AddPicture pair without further evidence.

## Decision
Keep both slot names unresolved. The correct next step is a precise WordXP/Office10 type-library member-order and DISPID crosswalk for the Range IID `0002095E-0000-0000-C000-000000000046`, followed by identification of the returned interface's IID and slot `+0x34`. No Linux image-to-Writer mutation should be enabled based on this call frame alone.

## Superseding correction — stacked AddPicture arguments were prepared before the getter

The earlier call-frame objection missed the caller's deliberate stack staging. The `+0x164` Range call receives only its top output-interface argument. The path and AddPicture optionals are pre-pushed below that output argument so they remain on the stack for the immediately following `InlineShapes.AddPicture` call.

Exact instruction order in `GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`):

1. `0x004BECF0`: push hidden result-interface output `[EBP-0x10]` for the later AddPicture function result.
2. `0x004BECF6–0x004BED25`: initialize three OleVariant temporaries with `EmptyParam` and push them in reverse formal-parameter order: Range `[EBP-0x518]`, SaveWithDocument `[EBP-0x528]`, LinkToFile `[EBP-0x538]`.
3. `0x004BED26–0x004BED36`: retrieve the current TStringList item by index and convert it to WideString.
4. `0x004BED47–0x004BED4D`: push that WideString as AddPicture's first formal argument, FileName.
5. `0x004BED4E–0x004BED60`: initialize/push only the output-interface argument for `Range.Get_InlineShapes`, push the Range receiver `[EBP-0x0C]`, and call slot `+0x164`. The getter consumes its own output argument; the lower pre-staged AddPicture arguments remain pending on the stack.
6. `0x004BED6B–0x004BED74`: push the returned InlineShapes receiver `[EBP-0x544]` and call slot `+0x34`. At this point the stack contains exactly FileName, LinkToFile, SaveWithDocument, Range, and the hidden InlineShape result pointer expected by AddPicture.
7. `0x004BED89–0x004BED95`: the returned InlineShape `[EBP-0x10]` is called through slot `+0x8C`, which maps to `InlineShape.Select`.

Office 10 WordXP.pas generated from MSWORD.OLB confirms the exact member indices and IIDs:
- Range IID `0002095E-0000-0000-C000-000000000046`: method index 82 is `Get_InlineShapes`; `0x1C + 82*4 = +0x164`.
- InlineShapes IID `000209A9-0000-0000-C000-000000000046`: method index 6 is `AddPicture(FileName, LinkToFile, SaveWithDocument, Range): InlineShape`; `0x1C + 6*4 = +0x34`.
- InlineShape IID `000209A8-0000-0000-C000-000000000046`: method index 28 is `Select`; `0x1C + 28*4 = +0x8C`.

Therefore the direct call sequence is confirmed: `Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, EmptyParam, EmptyParam, EmptyParam) → InlineShape.Select`. The earlier claim that the call frame did not match the conventional getter/AddPicture pair is withdrawn; it failed to account for the pre-staged arguments that intentionally survive the getter call.

This closes the native Word picture-insertion boundary. It does not close the final Writer-side anchor identity mapping.