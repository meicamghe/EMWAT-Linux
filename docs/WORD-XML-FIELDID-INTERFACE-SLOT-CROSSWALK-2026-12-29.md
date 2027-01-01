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


## Exact-head TWordViwer root XML interface and Range/InlineShapes path — 2026-12-29

- Successful exact-head XML trace: run `52490411935`, artifact `18133170268`, source head `b8e66cdd5567b44211b88e514102ae81e2858038`. All analysis steps 1–30 completed and the corrected artifact upload succeeded.
- The `TWordViwer +0x40` field is populated through the root document XML interface cast. The call-site IID at `0x004B8348` decodes to `12f16c52-65a9-4a8d-b52b-8b9945407aa3`, matching `IXMLWorddocumentType` implemented by `TXMLWorddocumentType` (interface VTable `0x00473F28`, IOffset `0x50`). This confirms the root XML document interface type for that field; it is not the individual `IXMLFieldType` passed separately to `GetXmlFieldInfo`.
- The root interface's VTable slot `+0xB8` dispatches to `TXMLWorddocumentType.Get_Fields` implementation `0x004778C8`. That accessor obtains a child-node interface, then invokes the IntfCast helper with a second GUID at `0x00477970` to return the fields collection. The exact GUID at `0x00477970` and the import identity of helper `0x00401430` were not decoded in this artifact; do not identify the returned collection IID from the slot alone.
- In `GetXmlFieldInfo`, the first `Document.Range` bound is prepared from `Field.Result.End + 1`; the other bound is read through the separately supplied XML field interface and adjusted by `-0x2A`. Both integer values are converted through `rtl230.bpl!System.Variants.OleVarFromInt` (`0x004034E8`) before the Word document Range wrapper is invoked at `0x004BE8E0` through interface slot `+0x2C8`. The two bounds therefore cross the WordXP boundary as OleVariant values; the XML accessor's semantic property name remains unresolved.
- The returned Range is then used to obtain `InlineShapes` through slot `+0x164`. The accepted-path list item is fetched, converted from UnicodeString to WideString through `rtl230.bpl!System.WStrFromUStr` (`0x00401358`), and passed to the subsequent InlineShapes insertion wrapper at slot `+0x34` (the workflow's WordXP crosswalk identifies this call as `InlineShapes.AddPicture`). This grounds the native file-path-to-Word insertion sequence and the fact that the path is sourced from the accepted-path list, not directly from the raw XML payload at this point.
- The artifact's call sequence does not independently recover all optional `AddPicture` arguments or the exact COM typelib declaration behind wrapper slot `+0x34`. It also does not establish that the inserted InlineShape is the same Writer graphic later matched to a signer anchor. Keep the existing fail-closed Writer association policy.
- No production code, parser, or Writer graphic mutation changed. The evidence narrows the remaining gap to the exact XML bound property/IID and the same-document Word InlineShape-to-Writer graphic association, not the mere existence of a native AddPicture call.


## Cross-class accessor-label inversion corroborated on TXMLFieldType — 2026-12-29

The completed exact-head XML trace artifact `18133170268` adds a useful independent cross-check for the earlier FieldId warning. In the WordConfigRequestXML `IXMLFieldType` interface, the concrete wrappers and caller ABI establish that:

- Slot `+0xB8` targets the TD32-labelled `TXMLFieldType.Set_Separator` body (`0x00478880`). `GetCaptionItemFont` receives its returned string and passes it to `System.Pos` as the SignData separator.
- Slot `+0xB4` targets the TD32-labelled `TXMLFieldType.Set_Encryption` body (`0x00478730`). `GetCaptionItemFont` consumes its returned string as the per-segment encoding selector.
- Both implementation bodies use `TXMLNode.GetAttributeNodes` (`0x0044B488`) and read an attribute-node value through interface slot `+0x50`.
- Conversely, the bodies labelled `TXMLFieldType.Get_Separator` (`0x004787F0`) and `Get_Encryption` (`0x004786A4`) call `TXMLNode.SetAttribute` (`0x0044B4C0`).

The receiver identity is grounded, not inferred from slot numbers: `TWordViwer.AddImagesToDoc` is the direct caller of `GetCaptionItemFont`, its decorated signature includes `WordConfigRequestXML.IXMLFieldType`, and the callee performs `System.IntfAddRef` on the same stack argument before dispatching slots `+0xB8` and `+0xB4`.

This demonstrates the same *kind* of decorated-name versus effective-body mismatch previously observed in the FieldId path, now on the concrete `TXMLFieldType` separator/encryption properties. Keep three layers separate in future traces: (1) COM interface slot and IID, (2) TD32 decorated method label, and (3) effective behavior of the implementation body plus caller's parameter/return usage. For the SignData caller, `+0xB8` is the delimiter getter in effective behavior and `+0xB4` is the encoding getter in effective behavior, despite their `Set_*` TD32 labels.

This does not prove that every XML class or every property has the same inversion; do not generalize beyond the traced methods. No production parser or XML behavior changed.


## Exact-head completion of Word image-field and Range trace — 2026-12-29

- Successful workflow: `52490411935`; artifact: `18133170268`; source head: `b8e66cdd5567b44211b88e514102ae81e2858038`. All 30 analysis stages completed and the corrected artifact upload succeeded.
- The full `GetXmlFieldInfo` trace and bounded callsite scan confirm the Word Document Range acquisition at `0x004BE8E0` dispatches through the WordXP document interface slot `+0x2C8`, with two prepared Variant arguments. The first Variant is constructed from the matched field result's end plus one. The second comes from a distinct XML field-interface path and is adjusted before the call; its exact XML property semantics remain unresolved.
- The same artifact enumerates Word InlineShapes methods and the surrounding image-field consumers. It does not complete the cross-document identity join from a particular accepted signData file to a particular Word InlineShape and then to a Writer graphic anchor. The existing fail-closed association rule remains mandatory.
- A `TDocumentCProperty` VMT/type-info candidate at `0x004B05A8` was observed (reported instance size `0x1C`). However, the dedicated field-reference scan returned zero usable TD32 method references for its own fields; the large procedure index is dominated by generic collection specializations over `TDocumentCProperty`. This is not sufficient to infer its field schema or assign the generic collection methods to the Word Range/InlineShape contract.
- The XML trace's success establishes analysis and artifact publication only. No production parser, XML mapping, Word/Writer graphic association, or mutation behavior changed.
