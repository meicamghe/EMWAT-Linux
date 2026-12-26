# WordConfig XML typed accessor call-contract review — 2026-12-26

## Scope and artifact

Reviewed the completed signature XML trace artifact from workflow run `51907952078`, head
`6ce8103b4b5cb889adc82d943da0fa85bce1a83a`. The artifact includes complete procedure bodies
for the WordConfigRequestXML `TXMLFieldType` methods and thunk/IAT target resolution.

This is a static-binary review only. It does not change the Linux adapter or authorize Writer
graphic mutation.

## Confirmed call-contract distinction

The TD32 symbol index labels the following procedures as typed property getters:

- `Get_Id` — `0x00478444`
- `Get_Mimetype` — `0x00478568`
- `Get_Encryption` — `0x004786A4`
- `Get_Separator` — `0x004787F0`
- `Get_Concator` — `0x0047893C`
- `Get_ParamId` — `0x00478A84`
- `Get_IsNew` — `0x00478BC8`

However, symbol names alone are not sufficient to assert the runtime behavior of these methods.

### Get_Id

The body at `0x00478444` dispatches through the XML interface at VMT offset `+0x20`,
then converts/assigns the returned value through helper `0x00401430`. This body is structurally
different from the other listed property methods. Its exact attribute name and conversion
contract still require the matching interface-slot and helper resolution before treating it as
proof that the parser's `field_id` is the native `IXMLFieldType.Id`.

### Other typed property methods

The bodies for `Get_Mimetype`, `Get_Encryption`, `Get_Separator`, `Get_Concator`,
`Get_ParamId`, and `Get_IsNew` call thunk `0x0044B4C0` with a property-name string and
a local variant-like value.

The trace resolves `0x0044B4C0` through IAT `0x006302D0` to
`xmlrtl230.bpl!TXMLNode.SetAttribute`. The adjacent thunk `0x0044B4B0` resolves to
`TXMLNode.GetAttribute`. This creates a material discrepancy between the TD32 getter
symbol labels and the observed call target in these method bodies.

Do not silently relabel the thunk, assume a reversed import mapping, or claim these bodies
read the attributes. Resolve the relevant XML interface vtable layout, imported routine
identities, and compiler calling convention against the actual WordConfigRequestXML binary
before using these methods as semantic proof. The corresponding WordRequestXML unit should
be cross-checked independently rather than assumed equivalent.

## Consequences for Linux field parsing

- The XML parser's `id` attribute remains a syntactic XML attribute used by the current
  implementation; its equivalence to the native `IXMLFieldType.Id` is not yet proven.
- The optional `fieldId` attribute remains separate metadata and must not be conflated
  with `id` or the native property.
- Do not change parser behavior or field matching based only on the TD32 getter names.
- Preserve the no-mutation gate: no image-to-Writer assignment by field order, image order,
  signer label, or enumeration index.

## Signature work that remains valid

The separate native `signData` path evidence remains: configured segments are decoded,
materialized to a temporary path, and consumed by the caption/ImageGear path. This review
does not invalidate that independent payload-path evidence. It only narrows the confidence
that may be placed in the typed XML property-accessor labels.

## Next trace slice

1. Resolve the actual interface vtable slot used by `Get_Id` and identify helper
   `0x00401430` from the exact import table.
2. Resolve why the other getter-labelled procedures call the `SetAttribute` thunk.
3. Compare the WordConfigRequestXML and WordRequestXML interface definitions and binary
   method bodies, including all caller-side dispatch offsets.
4. Only then decide whether `field_id`, `paramId`, `mimetype`, `encryption`,
   `separator`, and `concator` are correctly sourced by the current parser.
5. Keep the two-signature mapping tied to same-document `fieldId`/`signText` metadata
   and exact Word/Writer anchors. Do not infer signer identity from technical field labels
   or image order.

## Build/release boundary

No final Linux package or release build is authorized. Continue source analysis, focused
unit tests, and non-release validation only.
