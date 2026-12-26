# WordRequestXML field collection trace — 2026-12-26

## Scope

This note captures the WordRequestXML-specific portion of XML trace run 51994338447 (artifact `emwat-signature-xml-trace`, head `ab7ebd7a443f8f8767a2788e7a927b6b608abfd0`). It supplements, and must not be conflated with, the separate WordConfigRequestXML interface map.

## Concrete WordRequestXML targets

The trace identifies the WordRequestXML `TXMLFieldsType` VTable at `0x00617704` and the `TXMLFieldType` VTable at `0x00617704`'s associated XML interface map (field-item interface offset `+0x50`; collection interface offset `+0x70`). The same interface-relative displacement can target different methods when the concrete pointer is the collection versus an individual field item.

Newly traced WordRequestXML procedures:

- `0x0061A384`: `TXMLFieldsType.Add`
- `0x0061A428`: `TXMLFieldsType.Insert`
- `0x0061A490`: `TXMLFieldType.Get_Id`
- `0x0061A504`: `TXMLFieldType.Set_Id`
- `0x0061A5B4`: `TXMLFieldType.Get_Mimetype`
- `0x0061A634`: `TXMLFieldType.Set_Mimetype`

The collection Add/Insert bodies dispatch through the collection receiver and then construct/attach an item through a separate item interface. The item Get_Id body calls a virtual helper at item-interface displacement `+0x20`; Set_Id follows a separate attribute-node conversion/write helper chain. These bodies establish distinct concrete call paths, but do not by themselves prove the external XML attribute is semantically identical to the optional WordConfig `fieldId` attribute.

## Important distinction from WordConfigRequestXML

WordConfigRequestXML uses its own `TXMLFieldsType` and `TXMLFieldType` VTables and its own concrete procedures. Previously traced WordConfigRequestXML item accessors include the read-like `id`, `paramId`, `mimetype`, `encryption`, `separator`, and `concator` paths, with the observed TD32 labels not reliably matching body behavior.

Do not transfer a WordConfigRequestXML slot name, method address, or body interpretation to WordRequestXML merely because the interface offset or XML property name matches. Always resolve the receiver's concrete VTable first.

## Consequence for signature mapping

The presence of WordRequestXML `Get_Id/Set_Id` does not establish signer identity, image ownership, or equivalence with WordConfig's explicit `fieldId`. The existing rule remains unchanged:

- A candidate `signText`/image association requires explicit `fieldId` metadata on the same WordConfig image field.
- No fallback is permitted from ordinary XML `id`, Start/End twin markers, numeric suffixes, image order, or payload size.
- Production Writer graphic mutation remains disabled until the same-document payload-to-anchor association is independently proven.

## Next proof target

Resolve the actual XML node/attribute names and serialization semantics behind WordRequestXML `Get_Id/Set_Id`, then compare those with WordConfigRequestXML only through a shared-document fixture that preserves both request and config XML. Until then, treat the two Id contracts as separate.
