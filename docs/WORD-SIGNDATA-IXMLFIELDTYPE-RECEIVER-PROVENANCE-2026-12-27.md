# Native signData descriptor hand-off and runtime receiver mismatch (2026-12-27)

## Proven call boundary

AddImagesToDoc at 0x004C0410 has a TD32 declaration whose final parameter is named WordConfigRequestXML.IXMLFieldType. Its body loads that stack argument into ESI, calls slot +0xB0 on it at 0x004C0452 with an output-string location, copies the returned string, and compares it with image/*. If the branch proceeds, it pushes the same ESI pointer as the first stack argument to GetCaptionItemFont at 0x004C048C.

GetCaptionItemFont's TD32 declaration names its first stack parameter TCaptionItem, not IXMLFieldType. Its prologue preserves EDX and ECX as register parameters, while the first stack parameter is at [EBP+0x08]. That [EBP+0x08] value is used as a vtable receiver at slots +0x50, +0xC0, +0xB8, and +0xB4. The +0xC0 result is compared with literal signData. The same pointer value ESI from AddImagesToDoc is therefore passed into a callee whose debug type describes it as TCaptionItem.

GetDocFieldIndex calls the overloaded GetXmlFieldInfo at 0x004C07B3 and passes an output location at [EBP-0x1C]. The overload at 0x004BFC18–0x004BFD34 selects a TXmlWordConfigField record, copies a pointer from record offset +0x08 or +0x10 into that output location via the RTL IntfCopy thunk (0x00401428 → rtl230.bpl!@System@@IntfCopy), and copies the selected record index from +0x04. GetDocFieldIndex later forwards the same [EBP-0x1C] value to AddImagesToDoc at 0x004C0A5D.

This proves a key-selected managed interface/object pointer is carried from GetXmlFieldInfo through GetDocFieldIndex and AddImagesToDoc into GetCaptionItemFont. It does NOT, by itself, prove the runtime IID or concrete class of the pointer.

## Why the runtime IID is still unresolved

The static interface tables currently show:

- WordConfigRequestXML.IXMLFieldType: IID cbe7001d-902b-4edd-80a7-048e49c6bbd6; interface VTable 0x00475084; IOffset 0x50. Its +0xB0/+0xB4/+0xB8/+0xC0 slots route to setter thunks (Set_Mimetype, Set_Encryption, Set_Separator, Set_ParamId), not the getter pattern seen at the AddImagesToDoc/GetCaptionItemFont call sites.
- WordRequestXML.IXMLFieldType: IID d9fbc309-e026-431e-a640-0b7476f0ef44; interface VTable 0x00617704; IOffset 0x50. Its +0xB0/+0xB4/+0xB8 slots are also setter thunks; +0xC0 is Get_Mimetype. This still does not explain the complete call pattern.
- WordConfigRequestXML.IXMLCaptionType: IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d; interface VTable 0x004765BC; IOffset 0x70. Its +0xB0/+0xB4/+0xB8 slots route to XMLNodeCollection operations, not the claimed mimetype/encryption/separator getters.

Therefore the previous assertion that the direct signData receiver was conclusively IXMLFieldType is withdrawn. The previous TXMLCaptionType direct-receiver hypothesis is also not established by its interface VTable. The observed getter calls may use another interface view, a class/object VMT, or an incompletely identified interface type.

## TCaptionItem and font-stage evidence

GetCaptionItems at 0x004C2B20 copies eight 32-bit words (32 bytes) from an input item into a local block. It then constructs a VCL TFont instance through class reference 0x0062FB64 at 0x004C2B6B; the Delphi package import map identifies 0x0062FB64 as Vcl.Graphics.TFont. The routine populates font attributes and stores the resulting object in its dynamic-array result.

This proves TFont objects participate in caption/font preparation. It does not prove that the exact TCaptionItem pointer passed to GetCaptionItemFont is one of those TFont instances. Do not equate TCaptionItem with TFont, TXMLItemType, or an XML interface until the dynamic-array element layout and call-frame join are recovered.

## What is proven about signData processing

- The same selected pointer returned from GetXmlFieldInfo is forwarded through GetDocFieldIndex and AddImagesToDoc into GetCaptionItemFont.
- AddImagesToDoc reads a string from receiver slot +0xB0 and compares it with image/*.
- GetCaptionItemFont reads a string from receiver slot +0xC0 and compares it with signData.
- In the signData branch, the code processes accepted segments with Createtiff.PrintWordDoc and appends the resulting temporary paths to the TStringList later consumed by ProcessWords.
- The exact runtime IID/class behind the receiver and the semantic names of its +0x50/+0xB0/+0xC0/+0xB8/+0xB4 slots remain unresolved.

## Next trace targets

1. Resolve the exact interface/object stored in TXmlWordConfigField offsets +0x08 and +0x10 for the signData branch, including its IID and interface offset.
2. Recover the runtime VTable pointer used at AddImagesToDoc +0xB0 and GetCaptionItemFont +0x50/+0xC0/+0xB8/+0xB4. Distinguish an interface VTable from a class VMT.
3. Decode the 32-byte TCaptionItem input/output element layout and determine how it relates to the TFont objects created by GetCaptionItems.
4. Only then assign property names to the slots and continue the Word Range +0x164 / returned-interface +0x34 trace.

Static trace provenance: workflow run 52094715698, artifact 17970722702 (source head 4abf5942288deac1861e79703f1b8af3d631da6d), supplemented by workflow run 52096714330, artifact 17970328653 (source head 698fc427029507c712ecc2b34ba708f31c6cf5eb).

Documentation-only. No production code, signature mappings, Writer graphics, or document content were changed. No package or final installer was built.
## Separation from the ProcessWords font-rendering stage

The direct-call scan shows GetCaptionItems (0x004C2B20) is called by ProcessWords at 0x004C54B9 and ResizeBitmapCanvas at 0x004C4AED. It is not a direct caller of GetCaptionItemFont. Its TFont construction therefore belongs to the downstream raster/font-layout path and must not be used to assign the runtime type of GetCaptionItemFont's [EBP+0x08] receiver.

Keep these as separate boundaries: (a) AddImagesToDoc → GetCaptionItemFont, where the runtime receiver identity is unresolved; and (b) ProcessWords/ResizeBitmapCanvas → GetCaptionItems, which constructs TFont objects for the raster stage.
## Invalid class-VMT tail probe rejected

A targeted probe attempted to read +0xA8..+0xE0 as class VMT slots for TXMLFieldType, TXMLCaptionType, TXMLCaptionsType, and TXMLItemType. The results are not valid method pointers: for example TXMLFieldType VMT 0x004751E4 has reported instance size 0x5C, and +0xB0/+0xB4 read values beginning with x86 `E9` relative-jump instruction bytes (e.g. `0xFD6217E9`), not executable pointer addresses. Similar code-byte patterns appear for the other classes.

These tail values are outside the inspected class VMT structure and are discarded. They do not identify the GetCaptionItemFont receiver. The workflow has been corrected to inspect only the class VMT heads; the runtime receiver must be resolved from its actual interface/object pointer provenance and a valid VTable, not by reading beyond the class VMT.

Static artifact: workflow run 52101899305, artifact 17973895541, source head `da931fa80beb18cdfa9f9a23b83e57dfde66e459`. No method names or receiver IID are inferred from this invalid tail probe.