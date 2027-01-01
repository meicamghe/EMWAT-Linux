# Native signData descriptor and explicit signText fieldId join (2026-12-27)

## Result

The native signData path uses `WordConfigRequestXML.IXMLFieldType` as its descriptor receiver. The same-document `signText` association is key-based:

`IXMLAttributeType.type == "signText"` **and** `IXMLAttributeType.fieldId == IXMLFieldType.id`.

This is an explicit XML attribute comparison in the native code, not an inference from image order, array position, suffix, payload size, or visual location.

## Descriptor provenance and pointer hand-off

1. `GetDocFieldIndex` calls the `GetXmlFieldInfo` overload at `0x004BFC18–0x004BFD34`. The selected `TXmlWordConfigField` record contains an `IXMLFieldType` interface pointer at offset `+0x08`; the selected `TXmlWordConfigTwinField` record contains its `IXMLFieldType` pointer at offset `+0x10`. Both record layouts are decoded by the Delphi RTTI probe.
2. The output interface pointer is copied into `GetDocFieldIndex` local `[EBP-0x1C]` and passed unchanged to `AddImagesToDoc` at `0x004C0A5D`.
3. `AddImagesToDoc` is declared with a final `WordConfigRequestXML.IXMLFieldType` parameter. It uses that exact pointer as the receiver at `0x004C0452`, then forwards the same pointer to `GetCaptionItemFont` at `0x004C048C`.
4. No `QueryInterface`, `IntfCast`, or pointer adjustment occurs between this hand-off and the `GetCaptionItemFont` receiver calls. The callee's TD32 first-parameter label `TCaptionItem` is inconsistent with the caller's typed `IXMLFieldType` parameter; the pointer provenance and interface slot behavior support the `IXMLFieldType` view.

Interface/class identity:
- Interface: `WordConfigRequestXML.IXMLFieldType`, IID `cbe7001d-902b-4edd-80a7-048e49c6bbd6`.
- Interface VTable: `0x00475084`; interface offset `0x50`.
- Implementing class: `WordConfigRequestXML.TXMLFieldType`; actual class VMT `0x0047518C` (the address `0x004751E4` shown in an earlier crosswalk is the first virtual-slot address, not the class VMT).
- RTTI record proof: `TXmlWordConfigField.Field` at `+0x08` and `TXmlWordConfigTwinField.Field` at `+0x10` are both `IXMLFieldType`.

## Why the TD32 `Set_*` names behave as getters here

The interface VTable slots used by the signData path are labelled with `Set_*` names in TD32, but the actual implementations read XML attributes and copy the values into caller-provided `var AnsiString` buffers. The bodies do not consume the caller's local string as a value to write into the XML node.

| IXMLFieldType slot | TD32 implementation label | Observed attribute/output |
|---|---|---|
| `+0xAC` | `Set_Id` (`0x004784B8`) | Reads `id` into caller's `var AnsiString` |
| `+0xB0` | `Set_Mimetype` (`0x004785E8`) | Reads `mimetype` into caller's `var AnsiString` |
| `+0xB4` | `Set_Encryption` (`0x00478730`) | Reads `encryption` into caller's `var AnsiString` |
| `+0xB8` | `Set_Separator` (`0x00478880`) | Reads `separator` into caller's `var AnsiString` |
| `+0xC0` | `Set_ParamId` (`0x00478B10`) | Reads `paramId` into caller's `var AnsiString` |

The method bodies retrieve the named XML attribute through the XML node/attribute helpers, obtain its UnicodeString value, then call the RTL `LStrFromUStr` helper to write it into the caller's AnsiString variable. The helper thunk is `0x004012F8`; its package import is `rtl230.bpl!@System@@LStrFromUStr` at IAT `0x0062ECDC`.

This resolves the earlier apparent getter/setter mismatch: the TD32 labels say `Set_*`, but the call convention and implementation body show output-by-reference attribute reads. The earlier statement that these calls were proven setters is withdrawn.

Consequences in the native call path:
- `AddImagesToDoc` calls `IXMLFieldType +0xB0`, receives `mimetype`, and compares it with `image/*`.
- `GetCaptionItemFont` calls `+0xC0`, receives `paramId`, and compares it with `signData`.
- It calls `+0xB8` and `+0xB4` to obtain `separator` and `encryption`.
- It calls `+0xAC` to obtain the descriptor's `id` for the signText join below.

## Exact signText item selection by fieldId

`GetCaptionItemFont` enumerates the root document's captions collection and checks each item:

1. The item receiver is the `WordConfigRequestXML.IXMLAttributeType` interface, IID `92cdc3b4-c798-4e73-9738-c8623901bfaf`, VTable `0x004757B8`, interface offset `0x50`. Its implementing class is `WordConfigRequestXML.TXMLAttributeType`, actual class VMT `0x004758B4` (the earlier address `0x0047590C` is the first virtual-slot address, not the class VMT).
2. The item call at `+0xAC` dispatches to `TXMLAttributeType.Set_Type_` at `0x0047901C`. Despite the TD32 `Set_` label, the body reads the XML `type` attribute into a `var AnsiString`; the caller compares it case-insensitively with literal `signText`.
3. For an item whose `type` is `signText`, the call at `+0xB4` dispatches to `TXMLAttributeType.Set_FieldId` at `0x00479284`. Its body reads the XML `fieldId` attribute into a `var AnsiString`.
4. The current `IXMLFieldType` descriptor's `+0xAC` call obtains its `id` attribute. The code compares that value with the signText item's `fieldId` using the native `CompareText` helper.
5. The matching signText item index is retained in local `[EBP-0x2A]`.

Therefore the native same-document join is:

```text
signText item where
    type == "signText"
    and fieldId == current IXMLFieldType.id
```

This is the required explicit fieldId/signText metadata relation. It is independent of the order of images or the position of a graphic.

## Path-list hand-off after the key match

- When `IXMLFieldType.paramId == signData`, the native code splits/decodes the signData segments, calls `Createtiff.PrintWordDoc`, and adds the resulting temporary paths to a `TStringList`.
- The same list is passed to `ProcessWords`, then into `FillMSWFields`; the viewer's `+0xEC` records retain the list and are linked to `+0xE8` records selected by parsed Word `DOCPROPERTY` keys.
- `FillImgFldsForPrint` enumerates Word Fields, parses each `Field.Code`/`Range.Text`, matches the property key case-insensitively, selects the matching `+0xE8` record, and follows its link to the corresponding `+0xEC` `TStringList`.
- The native `GetXmlFieldInfo` consumer iterates that list from `Count - 1` down to zero. Each path is used in the Word range/InlineShapes insertion path. Between pictures, the code selects the returned InlineShape and calls `Selection.InsertAfter` with a space plus U+200F RIGHT-TO-LEFT MARK.
- At the `GetCaptionItemFont` call site `0x004C2156`, the code passes the matched signText item index from `[EBP-0x2A]` in `EDX`, the current path-list index `EBX` in `ECX`, the viewer in `EAX`, and an output-string pointer on the stack.
- In the `StrToAlign` prologue, `EBX := EDX` (the matched signText item index) and local byte `[EBP-0x05] := CL` (the path-list index). The function uses `EBX` to select the matched signText item from the root captions collection and uses `[EBP-0x05]` in subsequent nested collection/property calls. Thus the two indices are used together to select path-specific metadata under the already fieldId-matched signText item.
- This proves a native fieldId → signText item → path-index metadata hand-off. The exact semantic names of the nested properties and the mapping from each processed path to its final Word InlineShape/Writer graphic occurrence remain unresolved.

## Exact Word picture insertion boundary

The path-list consumer in `GetXmlFieldInfo` is now proven to use the Word picture API, not merely a generic Range dispatch:

1. `_Document.Range(Start, End)` returns the Range receiver.
2. `Range.Get_InlineShapes` uses Range IID `0002095E-0000-0000-C000-000000000046`, method index 82, slot `+0x164`.
3. The returned `InlineShapes` collection uses IID `000209A9-0000-0000-C000-000000000046`; slot `+0x34` is method index 6, `AddPicture(FileName, LinkToFile, SaveWithDocument, Range)`.
4. The returned `InlineShape` uses IID `000209A8-0000-0000-C000-000000000046`; slot `+0x8C` is method index 28, `Select`.

The native loop supplies the generated JPEG path as `FileName`, uses `EmptyParam` for the three optional arguments, and selects the inserted InlineShape. Between image insertions it adds a space plus U+200F RIGHT-TO-LEFT MARK. Exact call-frame and interface crosswalk evidence is in `WORD-GETXMLFIELDINFO-RANGE-RECEIVER-CALLFRAME-2026-12-27.md`.

## Writer-side validation and remaining boundary

The Writer inspector now identifies a graphic anchor in a TextFrame by comparing the graphic anchor's text story and start range with the exact end range of the named custom TextField. Two signer pairs and two graphics in one real LibreOffice TextFrame were validated, with a second same-text decoy frame. Focused tests also ensure that extra unassociated graphics make the mapping ambiguous.

Validation on code commit `13ef349e62a03e9aa16cd91095e3690624f612c1`: 121 focused tests passed (run `52102953506`); 54 LibreOffice 26.2.7.3 UNO integration tests passed (run `52102953442`). Later commits on this branch only update documentation, workflow instrumentation, and probe scope.

Still unresolved:
- The exact native path-list index to resulting Word InlineShape occurrence mapping, including the effect of the fixed RTL separator and range updates.
- Whether those separators and exact field-end anchors survive the Word-to-Writer conversion unchanged.
- The final one-to-one join from each native path/InlineShape to a particular Writer graphic anchor.

The `text_frame_field_end_anchor` result remains review-only and is rejected by the staged update builder. No production Writer graphic mutation is enabled. No Debian package, Ubuntu offline installer, or final release package was built.

## Trace provenance

- Delphi RTTI record layout: run `52103806088`, artifact `17974211445`, source head `a4f46b375c0dfbe96564a2bd896b402f57adc36` (`TXmlWordConfigField` / `TXmlWordConfigTwinField` fields).
- XML field/attribute method and caller trace: run `52101899305`, artifact `17973895541`, source head `da931fa80beb18cdfa9f9a23b83e57dfde66e459` (`xml-dom-thunk-callers-0044B488.md`, fieldId/type attribute paths).
- XML property accessor/import trace: run `52094715698`, artifact `17970722702`, source head `4abf5942288deac1861e79703f1b8af3d631da6d (field property bodies and RTL package import crosswalk).
- Writer integration validation: run `52102953442`; focused contract validation: run `52102953506`.

## 2026-12-29 StrToAlign index-domain crosswalk: source child vs compacted output

The complete `StrToAlign` body resolves the loop-index roles without assigning unverified XML property names:

- `GetCaptionItemFont` passes the already fieldId-matched signText item index `[EBP-0x2A]` in EDX and the current temporary-path-list index EBX in ECX at `0x004C2156`.
- `StrToAlign` saves EDX into EBX and CL into `[EBP-0x05]`. EBX selects the matched signText item from the root captions collection; `[EBP-0x05]` selects the path-specific nested collection beneath that item.
- The nested collection count is retained in `[EBP-0x0E]`. Its original child loop index is `[EBP-0x0B]`; the destination index in the compacted `TCaptionItems` array is `[EBP-0x0C]`.
- The empty-text branch at `0x004C3202` jumps to the source-index increment at `0x004C3C48`, without incrementing the compacted output index. The non-empty branch writes a 0x20-byte `TCaptionItem` at the compacted index and increments both indices at `0x004C3C45–0x004C3C48`.

Therefore there are four distinct index domains: matched signText item index, path-list/segment index, original child index, and compacted caption-array index. Linux `source_child_index` must represent the original child index, not the segment index or compacted array index. This closes the native index semantics; it does not yet prove how the serialized XML fragment's nested tree maps to the path-indexed interface collection, nor which resulting Word InlineShape/Writer graphic corresponds to each path.

The VMT crosswalk identifies `TXMLCaptionType.Get_Item(Integer)` at class VMT slot `+0x3C` (target `0x0047A52C`). The path-indexed interface call at `StrToAlign` slot `+0xC4` is consistent with this collection getter, but the exact interface-slot-to-class-method bridge and nested property names remain unassigned until the active XML interface trace completes. No production behavior was changed.
