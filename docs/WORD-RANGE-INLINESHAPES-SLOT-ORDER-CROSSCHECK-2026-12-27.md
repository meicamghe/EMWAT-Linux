# Word Range +0x164 vs InlineShapes: type-library slot cross-check (2026-12-27)

## Result

The native call at 0x004BED60 must not be named Range.InlineShapes or InlineShapes.AddPicture from its displacement.

The Office 10 WordXP wrapper string map in the Library file EmwatMethods-Strings.txt records the WordRange interface members in order beginning at lines 131906 onward. The sequence establishes:

- Get_Text = custom member 1
- Set_Text = custom member 2
- Get_FormattedText = custom member 3
- Set_FormattedText = custom member 4
- Get_Start = custom member 5, consistent with the independently mapped VTable slot +0x2C.
- Get_InlineShapes = custom member 81.
- Get_NextStoryRange = custom member 82.
- Get_LanguageIDFarEast = custom member 83.

With the seven IUnknown/IDispatch base entries, custom member 81 maps to +0x15C, while custom member 83 maps to +0x164. This cross-check therefore does not support interpreting +0x164 as the Range.InlineShapes getter. The member at +0x164 is also a no-argument language-ID getter in this Office10 wrapper order, inconsistent with the native call's explicit string argument and interface-result storage.

Microsoft's Word object model separately defines Range.InlineShapes as a read-only property returning an InlineShapes collection; InlineShapes.AddPicture is a collection method with FileName, LinkToFile, SaveWithDocument, and Range arguments. The native call frame at 0x004BED60 does not match that four-argument signature.

## Native call-frame evidence

In GetXmlFieldInfo (0x004BCA88–0x004BFC17):

1. 0x004BE8E0 calls _Document slot +0x2C8 with two OleVariant range bounds and stores the returned interface in local [EBP-0x0C]. The wrapper crosswalk identifies this as Document.Range(Start, End).
2. The signature-list item is retrieved by index at 0x004BED26–0x004BED38.
3. 0x004BED3C calls the proven WStrFromUStr helper, converting the list's UnicodeString item to WideString.
4. 0x004BED60 calls slot +0x164 on the Range-shaped local, passing that WideString and an output-interface location.
5. 0x004BED74 then calls slot +0x34 on the returned interface, with no explicit arguments.

The same Range-shaped receiver uses slot +0x164 at 0x004BE979, 0x004BE9BC, 0x004BEC45, and 0x004BEC92 with different argument/result layouts. Do not assign a semantic name based on displacement alone.

## Conclusion and next target

The Range.InlineShapes → InlineShapes.AddPicture interpretation is not supported by this slot/order/signature cross-check. The exact runtime receiver interface and method target at +0x164, plus the returned interface target at +0x34, remain unresolved. Keep the native path-string hand-off as proven, but do not claim a Word picture insertion API until the runtime interface IID and exact method signature are recovered.

This is documentation-only. No production code, Writer graphics, or image mappings were changed. No Debian package, Ubuntu offline installer, or release artifact was built.