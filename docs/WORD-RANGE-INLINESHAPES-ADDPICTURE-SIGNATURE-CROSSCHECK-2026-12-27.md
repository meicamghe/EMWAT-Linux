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
