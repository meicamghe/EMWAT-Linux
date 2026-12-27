# Native signData IXMLFieldType receiver and signText key join (2026-12-27)

## Resolution: runtime receiver is WordConfigRequestXML.IXMLFieldType

The earlier unresolved-receiver note is superseded by the field-layout and call-boundary cross-check below. The receiver passed into AddImagesToDoc/GetCaptionItemFont is the `IXMLFieldType` interface carried by the selected WordViewer field record. The TD32 parameter label `TCaptionItem` on GetCaptionItemFont does not describe the runtime pointer accurately.

### Record field provenance

The read-only Delphi RTTI probe (`undelphi-report.md`, artifact 17974211445, run 52103806088, source head a4f46b375c0dfbe96564a2bd896b402f57adc36) resolves:

- `TXmlWordConfigField` (VMT 0x004B0634, instance size 0x10): public `Field` at +0x08 has type `IXMLFieldType`.
- `TXmlWordConfigTwinField` (VMT 0x004B071C, instance size 0x18): public `Field` at +0x10 has type `IXMLFieldType`; `Field1Name` and `Field2Name` are at +0x08 and +0x0C.

`GetXmlFieldInfo` overload 0x004BFC18–0x004BFD34 selects either the ordinary field record or twin-field record. The ordinary branch copies the selected record's +0x08 interface pointer to its output via `@System@@IntfCopy` at 0x004BFC89. The twin branch compares the requested key against the record's +0x08/+0x0C names and copies its +0x10 interface pointer at 0x004BFCFF. Both record variants therefore deliver an `IXMLFieldType` interface, not a `TCaptionItem` record.

### Same-pointer hand-off

1. `GetDocFieldIndex` receives the output interface from `GetXmlFieldInfo` in local `[EBP-0x1C]`.
2. At 0x004C0A51–0x004C0A5D it pushes that exact pointer and calls `AddImagesToDoc`.
3. `AddImagesToDoc` is declared with final parameter `WordConfigRequestXML.IXMLFieldType`; its prologue loads that pointer into ESI at 0x004C0429.
4. At 0x004C0480 it pushes the same ESI pointer as the first stack argument to `GetCaptionItemFont` at 0x004C048C. No QueryInterface, IntfCast, or pointer adjustment occurs between these calls.

The interface unit is now independently confirmed by the numeric RTTI field reference. The updated Delphi probe reports `type-ref=0x00473AB4` for both `TXmlWordConfigField.Field` and `TXmlWordConfigTwinField.Field`; the recovered interface TypeInfo at `0x00473AB8` is `WordConfigRequestXML.IXMLFieldType`. This agrees with the AddImagesToDoc TD32 parameter type, unchanged pointer hand-off, and the WordConfig interface slot crosswalk:
- IID `cbe7001d-902b-4edd-80a7-048e49c6bbd6`.
- Implementing class `TXMLFieldType` in unit `WordConfigRequestXML`, class VMT base 0x0047518C (its first virtual-slot table begins at 0x004751E4). The interface TypeInfo is 0x00473AB8; the RTTI extended-field reference is 0x00473AB4.
- Interface VTable 0x00475084; IOffset 0x50.

## Correct interpretation of the interface slots

The apparent getter/setter mismatch came from treating setter calls as getters. The WordConfigRequestXML IXMLFieldType VTable crosswalk gives:

| Slot | Method | Target |
|---|---|---:|
| +0xAC | Get_Id | 0x004784B8 |
| +0xB0 | Set_Mimetype | 0x004785E8 |
| +0xB4 | Set_Encryption | 0x00478730 |
| +0xB8 | Set_Separator | 0x00478880 |
| +0xC0 | Set_ParamId | 0x00478B10 |

Call-site implications:
- `AddImagesToDoc` invokes +0xB0 with its local string buffer and then compares that same local value with `image/*`. This is a `Set_Mimetype` call; it is not evidence that +0xB0 is a getter.
- `GetCaptionItemFont` invokes +0xC0 with its local string buffer, then compares that local value with `signData`. This is `Set_ParamId`; the comparison is on the local value, not a return value from the interface.
- The +0xB8 and +0xB4 calls in the same routine are `Set_Separator` and `Set_Encryption` respectively. Their call arguments are setter inputs.
- The +0xAC call at 0x004C1E3F is `Get_Id`. Its returned field key is converted and compared with the `signText` child key using the native case-insensitive `CompareText` helper 0x00403248 at 0x004C1E5D.

This confirms the WordConfigRequestXML interface view for both ordinary and twin field records. A WordRequestXML interface view is not required to explain these call sites. No class-VMT tail data is used.

## signData path to signText key association

Within one `GetCaptionItemFont` invocation:

1. The routine sets/uses the field descriptor's `ParamId` local and takes the `signData` branch when that local equals the literal `signData`.
2. Accepted signData segments pass through `Createtiff.PrintWordDoc`; returned temporary paths are added to the invocation's local `TStringList` at 0x004C1C01 or 0x004C1CD2.
3. The routine enumerates the document's caption collection from the root document interface `[ESI+0x40]`. It selects the item whose type/name string compares equal to the literal `signText`, then compares a string property returned from that item with the current `IXMLFieldType.Get_Id` result using `CompareText`. The exact semantic name of that child-item property remains unresolved.
4. On a match, it stores the matched signText item index in `[EBP-0x2A]`. The later call to `StrToAlign` at 0x004C2156 receives both the current path-list index EBX and that matched signText index.
5. The same EBX is then used to retrieve the path from the local TStringList at 0x004C224B, and that path is passed to `ProcessWords` at 0x004C2259. The same local TStringList is then passed from this GetCaptionItemFont invocation into the later GetXmlFieldInfo call at 0x004C2329.

This is a string-key-based signText association within the same field-processing invocation, not an assumption based on image order. The exact semantic name of the signText child's compared property and the interpretation of values returned by `StrToAlign` remain separate from the proven key/index hand-off.

## Remaining boundary

Cross-stage Word insertion is now confirmed by the companion GetXmlFieldInfo trace: its `[EBP+0x10]` parameter is the same `TStringList`; it iterates from `Count-1` down to zero, retrieves each indexed WideString path, calls `Range.Get_InlineShapes` at 0x004BED60, then calls `InlineShapes.AddPicture` at 0x004BED74. The Range object is prepared earlier from `Document.Range(Start, End)` at 0x004BE8E0. Thus the signData-derived list is consumed as Word picture filenames in this branch; insertion order is reverse list-index order, but final visual order is not inferred.

Still not proven by this trace alone:
- Whether every generated path succeeds as exactly one Word InlineShape in every document case; the traced loop proves the AddPicture call sequence, not successful COM insertion for all possible inputs.
- Whether a real Almas-produced DOCX always imports into Writer with the same field-end/graphic-anchor structure as the synthetic two-signer integration fixture.
- A production-safe one-to-one mapping for multiple JPEG paths associated with one signer field. The current Linux candidate logic fails closed when the frame has multiple or unassociated graphics; review-only candidates do not authorize mutation.

## Evidence and validation

- Initial Delphi RTTI snapshot: artifact 17974211445, workflow run 52103806088, source head a4f46b375c0dfbe96564a2bd896b402f57adc36.
- Numeric field-type reference confirmation: artifact 17973887961, workflow run 52104424014, source head 4c048c11349e09c02c27e4bb5ffc1737c787ca2b; both field properties report type-ref `0x00473AB4`, matching the known `WordConfigRequestXML.IXMLFieldType` TypeInfo at `0x00473AB8`.
- Native signData/XML procedure trace: artifact 17973477518, workflow run 52103214312.
- The earlier invalid class-VMT tail probe is explicitly discarded; no receiver identity is inferred from those out-of-range values.
- Focused signature contract tests passed (122 tests) on the code containing the case-insensitive field-end comparison and multi-image fail-closed guard.
- LibreOffice UNO integration and round-trip workflow passed on the same production-code state; subsequent commits in this trace workstream have been analysis/workflow/documentation changes.

No production signature mapping or Writer graphic mutation was enabled. PR #81 remains Draft/open/unmerged. No Debian package, offline installer, or final Linux release was built.