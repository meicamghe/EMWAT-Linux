# Native signData descriptor hand-off and runtime receiver mismatch (2026-12-27)

## Proven call boundary

AddImagesToDoc at 0x004C0410 has a TD32 declaration whose final parameter is named WordConfigRequestXML.IXMLFieldType. Its body loads that stack argument into ESI, uses the same ESI value at 0x004C0450–0x004C0452, and forwards that exact ESI value to GetCaptionItemFont at 0x004C048C. GetCaptionItemFont's TD32 declaration, however, names its first parameter TCaptionItem, not IXMLFieldType.

GetDocFieldIndex calls the overloaded GetXmlFieldInfo at 0x004C07B3 and passes an output location at [EBP-0x1C]. The overload at 0x004BFC18–0x004BFD34 selects a TXmlWordConfigField record, copies a pointer from record offset +0x08 or +0x10 into that output location, and copies the selected record index from +0x04. GetDocFieldIndex later forwards the same [EBP-0x1C] pointer to AddImagesToDoc at 0x004C0A5D.

This proves a key-selected object/interface pointer is carried from GetXmlFieldInfo through GetDocFieldIndex and AddImagesToDoc into GetCaptionItemFont. It does NOT, by itself, prove the runtime IID or concrete class of that pointer.

## Why the runtime IID is still unresolved

GetCaptionItemFont dereferences its [EBP+8] parameter as a vtable receiver and calls slots +0x50, +0xC0, +0xB8, and +0xB4. The +0xC0 result is compared with the literal signData. The +0xB8 and +0xB4 calls prepare separator/encryption-related values used by the segment-processing loop.

The current interface-table evidence does not allow those calls to be assigned to IXMLFieldType merely from the AddImagesToDoc symbol declaration:

- WordConfigRequestXML.IXMLFieldType: IID cbe7001d-902b-4edd-80a7-048e49c6bbd6; VTable 0x00475084; IOffset 0x50. Its interface VTable slots +0xB0/+0xB4/+0xB8/+0xC0 route to Set_Mimetype, Set_Encryption, Set_Separator, and Set_ParamId respectively—not the getter pattern assumed in the earlier draft.
- WordRequestXML.IXMLFieldType: IID d9fbc309-e026-431e-a640-0b7476f0ef44; VTable 0x00617704; IOffset 0x50. Its +0xB0/+0xB4/+0xB8 entries are setters; +0xC0 is Get_Mimetype. This still does not fully explain the complete GetCaptionItemFont call pattern.
- WordConfigRequestXML.IXMLCaptionType: IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d; VTable 0x004765BC; IOffset 0x70. Its +0xB0/+0xB4/+0xB8 slots route to XMLNodeCollection operations, not the claimed mimetype/encryption/separator getters.

Therefore the previous assertion that the direct signData receiver was conclusively IXMLFieldType is withdrawn. The previous TXMLCaptionType direct-receiver hypothesis is also not established by its interface VTable.

## Candidate requiring a separate proof

GetCaptionItems at 0x004C2B20 returns a dynamic array of TCaptionItem values and constructs TXMLItemType instances. TXMLItemType has IID 0958d056-f66b-4b2f-b967-2fe2897409ce, VMT 0x00476AFC, interface VTable 0x00476994, and IOffset 0x50. This makes IXMLItemType a plausible candidate for the TCaptionItem receiver, but there is not yet a proven same-pointer join from GetDocFieldIndex's output to that interface. Do not treat this candidate as accepted.

## What is proven about signData processing

- The same selected pointer is passed from GetDocFieldIndex to AddImagesToDoc and then to GetCaptionItemFont.
- GetCaptionItemFont calls a receiver slot +0xC0 and compares the returned string with literal signData.
- When the signData branch is selected, the code reads separator/encryption-related values, processes accepted segments with Createtiff.PrintWordDoc, and appends the resulting temporary paths to the TStringList later consumed by ProcessWords.
- The exact runtime IID/class behind the TCaptionItem receiver and the semantic names of its +0x50/+0xC0/+0xB8/+0xB4 slots remain unresolved.

## Next trace targets

1. Resolve the runtime type and layout of TCaptionItem, including the first field/interface identity and the dynamic-array element representation.
2. Trace the selected pointer returned from GetXmlFieldInfo at 0x004BFC18 through any QueryInterface/IntfCast operations before AddImagesToDoc.
3. Recover the exact VTable/IID for the receiver used at GetCaptionItemFont's +0x50/+0xC0/+0xB8/+0xB4 calls; compare it against IXMLItemType and other XML node interfaces.
4. Only then assign property names to those slots and continue the Word Range +0x164 / returned-interface +0x34 trace.

Static trace provenance: workflow run 52094715698, artifact 17970722702 (source head 4abf5942288deac1861e79703f1b8af3d631da6d), supplemented by workflow run 52096714330, artifact 17970328653 (source head 698fc427029507c712ecc2b34ba708f31c6cf5eb).

Documentation-only. No production code, signature mappings, Writer graphics, or document content were changed. No package or final installer was built.
## TCaptionItem layout evidence

GetCaptionItems at 0x004C2B20 is declared as returning a dynamic array of TCaptionItem. Its entry copies eight 32-bit words from the input element into a local 32-byte block (0x004C2B3D–0x004C2B4A), then constructs an object through class reference 0x0062FB64 at 0x004C2B6B and populates it through several helper calls. The interface/class identity behind that class reference must be resolved from its RTTI/VMT before using it as the GetCaptionItemFont receiver.

GetCaptionItemFont's first parameter is declared TCaptionItem and is used as a vtable receiver at [EBP+0x08]. This is a concrete type/call-frame mismatch with AddImagesToDoc's TD32 final parameter name IXMLFieldType. The same pointer value is forwarded, but whether it is an interface pointer, an object pointer, or a record containing an object pointer is not yet established.

IXMLItemType (IID 0958d056-f66b-4b2f-b967-2fe2897409ce; VTable 0x00476994; IOffset 0x50) is a candidate because GetCaptionItems constructs TXMLItemType objects, but the direct runtime join from that constructor to AddImagesToDoc/GetCaptionItemFont has not been proven. Keep it as a trace target only.