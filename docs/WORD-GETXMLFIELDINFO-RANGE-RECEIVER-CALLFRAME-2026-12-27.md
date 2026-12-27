# GetXmlFieldInfo Range receiver call-frame correction — 2026-12-27

## Source
- Trace source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`
- XML trace artifact: `17964329719`, workflow run `52080699472`
- Procedure: `GetXmlFieldInfo`, `0x004BCA88–0x004BFC17`

## Confirmed receiver provenance
At `0x004BE8E0`, `GetXmlFieldInfo` calls `_Document+0x2C8` with two OleVariant-like arguments and an output-interface local. The corresponding `TWordDocument.Range(var Start: OleVariant; var End: OleVariant)` wrapper at `0x00431519` calls the same slot on the same default `_Document` interface. This is a strong direct match for `Document.Range(Start, End)`.

The returned interface is stored in local `[EBP-0x0C]`. The later call sites `0x004BE979`, `0x004BE9BC`, `0x004BEC45`, `0x004BEC92`, and `0x004BED60` load that same local as receiver before dispatch. Thus these calls are made on the Range-shaped returned interface, not on an independently acquired InlineShapes collection.

## Exact path-string call frame
At `0x004BED60`:
- `[EBP-0x53C]` is populated from a TStringList item by `WStrFromUStr` at `0x004BED42`.
- The resulting WideString is pushed at `0x004BED4D`.
- An output-interface local address `[EBP-0x544]` is prepared and pushed at `0x004BED54`.
- The receiver `[EBP-0x0C]` is pushed at `0x004BED5A`.
- The call is made through receiver vtable slot `+0x164` at `0x004BED60`.
- The returned interface in `[EBP-0x544]` is then called through slot `+0x34` at `0x004BED74`, with no additional explicit argument pushed between the two calls.

This is direct evidence that a path WideString is passed to a method on the Range-shaped receiver at slot `+0x164`, which returns another interface that is then invoked at slot `+0x34`. It is not evidence that slot `+0x164` is the InlineShapes property getter, nor that the call is `InlineShapes.AddPicture`.

## Repeated +0x164 pattern
The same Range receiver uses +0x164 at:
- `0x004BE979`, with output-interface and scalar output locals, followed by returned-interface +0x28 at `0x004BE98D`.
- `0x004BE9BC`, with an integer literal `1` and output-interface local, followed by returned-interface +0x30 at `0x004BE9D0`.
- `0x004BED60`, with the generated path WideString and output-interface local, followed by returned-interface +0x34 at `0x004BED74`.

The call signatures differ by supplied arguments and subsequent returned-interface methods. They may be overloads on a shared COM interface or generic dispatch wrappers; the exact method names cannot be assigned from the displacement alone.

## Correction to prior interpretation
Do not describe the proven path as `Range → InlineShapes → AddPicture`. What is proven is:
`Document.Range(Start, End) → Range-shaped receiver slot +0x164(path WideString, out interface) → returned interface slot +0x34()`.

The WordXP typelib method order / interface IID mapping must be used to identify these slots and returned interfaces. Keep Linux image mutation fail-closed until the method identity and Writer-anchor join are established.
