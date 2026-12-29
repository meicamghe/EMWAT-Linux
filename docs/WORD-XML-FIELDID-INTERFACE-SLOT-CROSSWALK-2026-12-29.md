# IXMLAttributeType FieldId interface-slot crosswalk — 2026-12-29

## Scope and provenance

This note records the exact-head explicit FieldId trace for PR #81:

- Commit: `605626b2f1874d5465027f30a9f9e7aff7629b53`
- Workflow: `EMWAT explicit FieldId contract trace`
- Run: `52456180995` (completed successfully)
- Artifact: `18117696227` (`emwat-explicit-fieldid-contract`)
- Source image: `analysis-input/EmwatMethods.bpl1`

The trace includes the implementing-class interface-table records, interface vtable entries, thunk destinations, and complete accessor procedure bodies. It is distinct from the earlier generic VMT-candidate scan.

## Resolved interface dispatch slots

The interface-table records identify the relevant interface as `IXMLAttributeType` in each XML family. Offsets below are byte offsets in the interface VTable, not offsets in the implementing class VMT.

| XML family | Interface IID | Interface VTable | Interface offset | Accessor | Interface slot | Thunk | Procedure target |
|---|---|---:|---:|---|---:|---:|---:|
| WordConfigRequestXML | `92cdc3b4-c798-4e73-9738-c8623901bfaf` | `0x004757B8` | `0x50` | `Set_FieldId` | `+0xB4` | `0x00475611` | `0x00479284` |
| WordConfigRequestXML | same | `0x004757B8` | `0x50` | `Get_FieldId` | `+0xCC` | `0x00475641` | `0x00479200` |
| WordRequestXML | `67c5cace-0d06-461e-aa10-84ab03139f47` | `0x00617E0C` | `0x50` | `Set_FieldId` | `+0xB4` | `0x00617C75` | `0x0061B054` |
| WordRequestXML | same | `0x00617E0C` | `0x50` | `Get_FieldId` | `+0xC8` | `0x00617C9D` | `0x0061AFD0` |

The thunk bodies adjust the interface pointer by `-0x50` and jump to the corresponding TD32-labelled accessor body. The interface vtable records and procedure targets agree in both module copies.

## Accessor body semantics remain asymmetric

The resolved slots dispatch to the same procedure bodies whose string literals were already identified:

| XML family | Getter body | Getter literal | Setter body | Setter literal |
|---|---:|---|---:|---|
| WordConfigRequestXML | `0x00479200` | `type` | `0x00479284` | `fieldId` |
| WordRequestXML | `0x0061AFD0` | `type` | `0x0061B054` | `fieldId` |

Therefore, the interface method named `Get_FieldId` dispatches to a body that passes the literal `type` to helper thunk `0x0044B4C0`; the `Set_FieldId` body passes the literal `fieldId` through helper thunk `0x0044B488` and then an indirect interface call at `+0x50`. The interface slots now lead to those exact bodies. The initial import interpretation was incomplete; the later XMLRTL package-IAT trace resolves the relevant helper thunks: `0x0044B4C0` → `xmlrtl230.bpl!TXMLNode.SetAttribute(UnicodeString, OleVariant)` through IAT `0x006302D0`, and `0x0044B488` → `xmlrtl230.bpl!TXMLNode.GetAttributeNodes()` through IAT `0x006302EC`. In the body labelled `Get_FieldId`, the call at `0x0047923B` (and its WordRequestXML copy at `0x0061B00B`) therefore dispatches `SetAttribute` with literal `type` and a local Variant pointer; it is not a direct `GetAttribute` call. In the body labelled `Set_FieldId`, the call at `0x004792A9` (and copy at `0x0061B079`) obtains the attribute-node collection, then uses literal `fieldId` and a further node-interface slot `+0x50`. This resolves the package import names but leaves the exact `+0x50` node operation and end-to-end getter/setter behavior to be reconciled; do not normalize the interface names or claim a correct roundtrip from this static trace alone.

## Interface identity discrepancy to reconcile

An earlier 2026-12-27 artifact note reported the same IID `cbe7001d-902b-4edd-80a7-048e49c6bbd6` for both module-local `TXMLAttributeType` implementations. The current exact-head interface-table trace instead reports distinct IIDs:

- WordConfigRequestXML: `92cdc3b4-c798-4e73-9738-c8623901bfaf`
- WordRequestXML: `67c5cace-0d06-461e-aa10-84ab03139f47`

The current artifact also records distinct TypeInfo addresses and module/unit names. Do not silently merge these identities. The slot-to-body mapping above is supported by the current interface-table records and thunk targets; the historical shared-IID assertion is now a discrepancy requiring raw TypeInfo/type-library reconciliation.

The interface-table trace reports the class VMT/interface-table structures and matching interface VTable addresses. A separate generic VMT report labels its candidate unverified; this note does not rely on that generic candidate's method-slot guesses. It relies on the explicit interface-table record plus the per-slot thunk and procedure-body crosswalk.

## Implementation boundary

This resolves the interface dispatch offsets for the two FieldId accessors, but it does not resolve the XML helper's runtime DOM semantics or establish any identity relationship between:

- XML `fieldId`;
- `IXMLFieldType.Id` used in the native caption/signText path;
- a `signText` node;
- a decoded `signData` segment;
- a Word Range/InlineShape;
- or a LibreOffice Writer graphic/anchor.

Keep Linux joins diagnostic-only unless independently proven by same-document evidence. Do not infer signer identity from field order, image order, numeric suffixes, payload size, or technical Start/End marker names. Production Writer graphic mutation remains fail-closed.

## Next proof targets

1. Reconcile the two historical IID reports against raw TypeInfo and the source type-library declarations.
2. Trace the helper targets behind `0x0044B4C0` and `0x0044B488` to establish exact DOM getter/setter behavior.
3. Compare the XML attribute value with the native `IXMLFieldType.Id` consumer and same-invocation `signText` lookup.
4. Obtain paired multi-signer native captures before changing any payload-to-graphic association.


## Exact-head XMLRTL import resolution addendum — 2026-12-29

- Workflow step `Resolve XML interface helper imports` completed successfully in run `52485330694`; artifact `18129442314` contains the PE thunk and package-IAT crosswalk. The overall run later failed in the separate LoadDocument shell step; this import-resolution step itself succeeded.
- The package import table identifies IAT `0x006302D0` as `TXMLNode.SetAttribute(UnicodeString, OleVariant)`, `0x006302EC` as `TXMLNode.GetAttributeNodes()`, and `0x006302C4` as `TXMLNode.GetChildNodes()`. The helper thunk mappings above agree with these package names.
- This changes the interpretation boundary: the procedure labelled `Get_FieldId` does not directly invoke `GetAttribute`; its helper call is `SetAttribute("type", Variant)`. The procedure labelled `Set_FieldId` obtains the attribute-node collection and selects `fieldId` before an unresolved node-interface call. The getter/setter labels, literals, and underlying XML operations are therefore not a simple symmetric property pair.
- No production XML parser behavior or Linux payload join was changed. A same-document native capture and a verified node-slot +0x50 contract are still required before relying on FieldId as a signText/signData join key.


## Separate Delphi class-VMT snapshot crosscheck — 2026-12-29

The exact-head XML VMT artifact from run `52487425507` (artifact `18132015091`, source head `8a0ec932e4c9206fe80e849145fc3f6a56e9a76f`) also exposed several **class VMT** entries with exact TD32 symbol matches:

- `TXMLAttributeType` (WordConfigRequestXML) class VMT `0x004758B4`, slot `+0x3C` -> `0x00478F7C`, `TXMLAttributeType.Get_Id`.
- `TXMLCaptionType` (WordConfigRequestXML) class VMT `0x004766AC`, slot `+0x3C` -> `0x0047A52C`, `TXMLCaptionType.Get_Item`.
- `TXMLCaptionsType` (WordConfigRequestXML) class VMT `0x00476310`, slot `+0x3C` -> `0x0047A1EC`, `TXMLCaptionsType.Get_Encryption`.

These are Delphi object-class VMT slots, not the COM interface vtable slots previously traced at `+0xAC` through `+0xE0`. Do not substitute a class VMT displacement for an `IXMLFieldType`, `IXMLAttributeType`, or collection interface slot. The snapshot does not resolve the remaining class VMT entries where no exact TD32 symbol was found, nor does it change the asymmetric FieldId helper interpretation above.

The XML workflow subsequently completed the Word-side image-field dispatch/COM-slot step (step 28); its `TWordViwer` interface field-assignment and Range/AddPicture reconciliation steps were still running when this addendum was written. No parser or payload/graphic join behavior changed.
