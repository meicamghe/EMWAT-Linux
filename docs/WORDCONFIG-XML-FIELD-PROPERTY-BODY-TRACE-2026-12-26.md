# WordConfig IXMLFieldType Property-Body Trace — 2026-12-26

## Scope

This note records the completed TD32 procedure traces from the `emwat-signature-xml-trace` workflow. It is a reverse-engineering observation only; it does not change signature payload parsing, signer identity, Writer object association, or graphic mutation behavior.

## Confirmed procedure identities

The WordConfigRequestXML `TXMLFieldType` procedures are present at these VAs:

| Property | Getter | Setter |
|---|---:|---:|
| Id | `0x00478444` | `0x004784B8` |
| Mimetype | `0x00478568` | `0x004785E8` |
| Encryption | `0x004786A4` | `0x00478730` |
| Separator | `0x004787F0` | `0x00478880` |
| Concator | `0x0047893C` | `0x004789C8` |
| ParamId | `0x00478A84` | `0x00478B10` |
| IsNew | `0x00478BC8` | `0x00478C50` |

The WordRequestXML unit contains parallel Encryption/Separator/Concator getter/setter implementations at `0x0061A6F0`, `0x0061A77C`, `0x0061A83C`, `0x0061A8CC`, `0x0061A988`, and `0x0061AA14`.

## Important implementation anomaly — do not normalize away

The getter bodies for Mimetype, Encryption, Separator, Concator, ParamId, and IsNew each prepare a local result buffer and call the thunk at `0x0044B4C0`. The import crosswalk resolves that thunk to `xmlrtl230.bpl!TXMLNode.SetAttribute` (IAT `0x006302D0`), not `GetAttribute`. The adjacent `0x0044B4B0` thunk resolves to `TXMLNode.GetAttribute` (IAT `0x006302D8`). The Id getter at `0x00478444` instead dispatches through the object VMT at displacement `+0x20`.

This is a material mismatch between the Delphi property getter names/signatures and the imported XML helper observed in their bodies. It is **not** sufficient evidence to rename the methods, infer the XML attribute values, or change the Python WordConfig parser. Possible explanations (including import/thunk attribution, interface ABI details, or unusual generated implementation) remain unresolved. The current trace does not prove that the getter result equals the XML `id`, `mimetype`, `encryption`, `separator`, `concator`, `paramId`, or `isNew` attribute value.

The direct-call xref scan reports no direct immediate CALL references to these property methods; expected VMT/interface dispatches are not covered by that scan. The known `LoadDocument` and `GetCaptionItemFont` indirect call sites therefore need to be correlated with a validated interface table and runtime fixture, not inferred from slot offsets alone.

## Signature-path implications

- Keep the existing distinction between the WordConfig XML `id` attribute and optional `fieldId` metadata. This trace does not establish their equivalence.
- Do not map either property value to a signer or to a signData segment.
- Do not infer the two signers from image order, image index, field labels, or payload length.
- Keep signData staging and the no-mutation gate unchanged until a same-document fixture proves the exact field-to-anchor-to-graphic association.

## Next evidence required

1. Reconstruct the relevant interface VTable from a correctly bounded PE/interface-table record, including the inherited slots and the exact implementation target for each property.
2. Resolve the actual XML import table entries independently from the thunk names and verify the callee ABI for `GetAttribute` versus `SetAttribute`.
3. Trace the full indirect-call register/stack state at the `LoadDocument` and `GetCaptionItemFont` call sites.
4. Compare a known WordConfig XML fixture with runtime property values from the same document. Only then update parser semantics or field-to-signature mapping.

No Writer graphic mutation or release/package build is authorized by this research note.


## Later interface-table crosswalk correction (2026-12-26)

The TD32-labelled `Get_Id` procedure at `0x00478444` is not a direct
target in the WordConfigRequestXML `IXMLFieldType` item VTable. The completed
interface-table artifact places it at `IXMLFieldsType` collection slot
`+0xC8`. The item-interface read-like `id` path is instead the
`IXMLFieldType` slot `+0xAC`, which targets TD32-labelled
`Set_Id` at `0x004784B8`.

Consequently, do not treat `Get_Id=0x00478444` as proof that the XML
`id` attribute or optional `fieldId` is the native field-item identity.
The `IXMLFieldsType` and `IXMLFieldType` tables, their object pointers,
and their callsites must be analyzed separately. See the later
`WORDCONFIG-XML-TYPED-ACCESSOR-CALL-CONTRACT-REVIEW-2026-12-26.md`
and the final crosswalk in the artifact review.


## Addendum — collection dispatch correction (2026-12-26)

The new successful `LoadDocument` trace resolves the collection-side targets: WordConfig `IXMLFieldsType +0xC0` is `TXMLFieldsType.Insert` (`0x004783DC`), and `+0xC4` is `TXMLFieldsType.Add` (`0x00478338`). `+0xAC` and `+0xB0` remain the XMLRTL collection count and node accessors. The collection's `+0xC8` target `0x00478444` is labelled `Get_Id`, but is not the single-field `IXMLFieldType` item accessor. `LoadDocument` callsites `0x004B79A4` and `0x004B79E0` now classify as Add and Insert(index), respectively; the subsequent `+0xAC` calls are made on the returned field-item interfaces.

The previously untraced WordConfig field-interface `+0xE0` target resolves through thunk `0x00474F1D` to `0x00478D04`, labelled `TXMLOptionalattributesType.AfterConstruction`. The body is a lifecycle/helper path through `0x0044B4C0`, not another property getter. No XML `id`/optional `fieldId` equivalence or signer identity is established by this target.

Do not transfer these WordConfig collection meanings to `GetCaptionItemFont`: its `[ESI+0x40]` receiver is associated with the distinct WordRequestXML `IXMLFieldsType` VTable at `0x00617360`. Its `+0xC0` target remains to be body-traced separately.
