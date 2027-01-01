# GetXmlFieldInfo Paragraphs-rooted dispatch versus Range insertion

Date: 2026-12-28  
Source: completed EMWAT Word field print-refresh trace artifact 18026585003 and the WordXP typelib/interface crosswalk already recorded for this branch.

## Finding

The early GetXmlFieldInfo calls at 0x004BE5C4 and 0x004BE6C7 use the interface local [EBP-0x0C] while it is populated from _Document.Get_Paragraphs. They are not the later proven Document.Range → Range.Get_InlineShapes path. A displacement of +0x164 on this earlier receiver must not be named Range.Get_InlineShapes.

## Receiver provenance

The full GetXmlFieldInfo procedure shows the following sequence:

1. At 0x004BCF22, IntfClear initializes local interface storage [EBP-0x0C].
2. At 0x004BCF65, the routine calls the receiver at [EBP-0x04] through slot +0x70, passing [EBP-0x0C] as the output-interface location. The same procedure repeats this pattern at 0x004BD6A0 and 0x004BE056.
3. The WordXP _Document crosswalk identifies _Document.Get_Paragraphs at slot +0x70. Thus the interface placed into [EBP-0x0C] by these calls is Paragraphs-rooted.
4. Before the later Range branch, the routine invokes [EBP-0x0C] through slots +0x180 (0x004BE528), +0x164 (0x004BE5C4, 0x004BE607, 0x004BE6C7), +0x88, and other displacements. The exact method names for these calls are not established by the Paragraphs receiver's IID and typelib crosswalk.
5. The call at 0x004BE6DB invokes slot +0x34 on an interface returned by the preceding Paragraphs-rooted +0x164 call. Because that returned interface's IID/type is not proven here, this is not enough to label the call InlineShapes.AddPicture.

## Separate, proven Range branch

Later in the same procedure, at 0x004BE8CC–0x004BE8E0, the routine clears and repopulates [EBP-0x0C] using the saved WordXP _Document receiver at slot +0x2C8, with the two Variant bounds staged at [EBP-0x28] and [EBP-0x38]. The Office 10 WordXP typelib crosswalk identifies this exact call as:

_Document.Range(Start, End) → Range

After this reinitialization, the later calls at 0x004BE979, 0x004BE9BC, and 0x004BED60 use the Range receiver at [EBP-0x0C] through slot +0x164. For this receiver, the WordXP typelib proves Range.Get_InlineShapes. The final insertion sequence is therefore:

Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, EmptyParam, EmptyParam, EmptyParam) → InlineShape.Select

The final AddPicture call is at 0x004BED74, and the returned InlineShape is selected through its proven Select method.

## Consequence

There are two distinct dispatch phases sharing the same stack-local storage:

- Before 0x004BE8E0: [EBP-0x0C] is Paragraphs-rooted; its +0x164 and returned-object +0x34 calls remain unclassified.
- After 0x004BE8E0: [EBP-0x0C] is the explicit Range returned by _Document.Range; +0x164 is Range.Get_InlineShapes, and the later +0x34 call is the proven InlineShapes.AddPicture.

This explains why slot displacement alone is insufficient to identify an Office method. Preserve this receiver boundary in future traces and Linux mapping logic. No signer identity, payload-to-graphic association, or Writer mutation is established by this note.

No production graphics were changed. No Linux package or release artifact was built.
