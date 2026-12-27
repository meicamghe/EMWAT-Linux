# Word Range +0x164: type-library slot-order contradiction (2026-12-27)

## Correction to the earlier slot claim

The earlier revision of this note incorrectly placed Get_LanguageIDFarEast at +0x164 and treated Get_InlineShapes as WordRange member 81. The extracted Library string map does not support that exact mapping.

In EmwatMethods-Strings.txt, the WordRange declaration block begins at line 131745. The ordered member list starts at line 131746 with Get_FormattedText. The independently established WordXP.Range slots place Get_Text and Set_Text at +0x1C and +0x20, so Get_FormattedText is member 3. Counting the declaration list from there:

- Get_LanguageIDFarEast at line 131786 is member 43, not member 83.
- CheckSynonyms at line 131826 is member 83.
- With seven IUnknown/IDispatch base entries, member 83 would map to +0x164.
- Get_InlineShapes appears later in a separate symbol-name block (line 131988) but is absent from the ordered WordRange declaration block at lines 131745–131839. It cannot be assigned a vtable ordinal from that symbol-name occurrence alone.

This is a candidate ordinal calculation from the extracted declaration order, not a final semantic assignment: the exact Office10 WordXP.pas interface declaration and runtime receiver IID still need to be cross-checked.

Microsoft documents Range.CheckSynonyms as a parameterless method that displays the Thesaurus dialog. That signature does not match the native +0x164 call frame, which passes a WideString path and an output-interface location. Therefore +0x164 must NOT be named CheckSynonyms either. The mismatch is evidence that at least one premise remains unresolved (receiver IID/type, declaration-order source, or call-frame interpretation).

## Native call-frame evidence

In GetXmlFieldInfo (0x004BCA88–0x004BFC17):

1. At 0x004BE8E0, a receiver is called at slot +0x2C8 with two OleVariant bounds; the output interface is stored in local [EBP-0x0C]. The independently traced TWordDocument.Range wrapper uses this slot and returns a Range-shaped interface.
2. The signature-list item is retrieved by index at 0x004BED26–0x004BED38.
3. At 0x004BED3C, the proven WStrFromUStr helper converts the list's UnicodeString item to WideString.
4. At 0x004BED60, slot +0x164 is called on local [EBP-0x0C], with the WideString and an output-interface location.
5. At 0x004BED74, slot +0x34 is called on the returned interface, with no explicit arguments.

The same local is used as receiver for +0x164 at 0x004BE979 and 0x004BE9BC, and for +0x88 at 0x004BEC45 and 0x004BEC92, with different argument/result layouts. Local [EBP-0x0C] is initialized at 0x004BCF22 and assigned through the Document.Range call at 0x004BE8E0; the decoded body shows no intervening explicit reassignment before the path call. This supports the Range-shaped provenance, but the apparent method-signature mismatch prevents naming the slot.

## Picture insertion cross-check

Microsoft's Word object model defines Range.InlineShapes as a read-only property returning an InlineShapes collection. InlineShapes.AddPicture is a collection method with FileName, LinkToFile, SaveWithDocument, and Range arguments. The native +0x164 frame is not a direct match for that four-argument AddPicture signature, and the slot ordinal is not proven to be Range.InlineShapes.

Sources:
- https://learn.microsoft.com/en-us/office/vba/api/word.range.checksynonyms
- https://learn.microsoft.com/en-us/office/vba/api/word.range.inlineshapes
- https://learn.microsoft.com/en-us/office/vba/api/word.inlineshapes.addpicture

## Conclusion and next target

Keep the native path-string hand-off as proven:
signData TStringList item → WideString conversion → call on the Range-shaped local → returned interface → slot +0x34.

Do not label +0x164 as InlineShapes, AddPicture, CheckSynonyms, InsertFile, or any other method until the exact runtime receiver IID and the actual Office10 WordXP interface declaration/signature are matched. The returned interface's IID and +0x34 member remain unresolved.

This is documentation-only. No production code, Writer graphics, or image mappings were changed. No Debian package, Ubuntu offline installer, or release artifact was built.
