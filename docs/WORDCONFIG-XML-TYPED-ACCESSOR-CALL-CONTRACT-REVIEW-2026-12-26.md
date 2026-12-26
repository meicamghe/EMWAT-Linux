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


## Concrete interface tables — collection and field item are distinct

The completed `interface-tables.md` artifact identifies two separate
WordConfigRequestXML interfaces:

- `IXMLFieldsType`: VMT `0x00474E04`, interface VTable `0x00474CBC`,
  interface offset `0x70`.
- `IXMLFieldType`: VMT `0x004751E4`, interface VTable `0x00475084`,
  interface offset `0x50`.

The same slot displacement cannot be interpreted without the concrete
interface pointer.

### IXMLFieldsType collection VTable

| Slot | Target | Confirmed target |
|---|---:|---|
| `+0xAC` | `0x0044B648` | XMLRTL `TXMLNodeCollection.GetCount` |
| `+0xB0` | `0x0044B650` | XMLRTL `TXMLNodeCollection.GetNode` |
| `+0xC0` | `0x00478338` | collection-side method; body/call contract still under review |
| `+0xC4` | `0x004783DC` | collection-side method; body/call contract still under review |
| `+0xC8` | `0x00478444` | TD32-labelled `Get_Id`; VMT-dispatched helper at `+0x20` |

This places the standalone `Get_Id` procedure at `0x00478444` in the
`IXMLFieldsType` table at `+0xC8`; it is not a direct target in the
`IXMLFieldType` property table. Its VMT helper and returned-value contract
still do not prove equivalence with either XML `id` or optional `fieldId`.

### IXMLFieldType item VTable

| Slot | Target procedure | Observed body shape |
|---|---:|---|
| `+0xAC` | `Set_Id` — `0x004784B8` | attribute-node/value extraction path for `id` |
| `+0xB0` | `Set_Mimetype` — `0x004785E8` | attribute-node/value extraction path for `mimetype` |
| `+0xB4` | `Set_Encryption` — `0x00478730` | attribute-node/value extraction path for `encryption` |
| `+0xB8` | `Set_Separator` — `0x00478880` | attribute-node/value extraction path for `separator` |
| `+0xBC` | `Set_Concator` — `0x004789C8` | attribute-node/value extraction path for `concator` |
| `+0xC0` | `Set_ParamId` — `0x00478B10` | attribute-node/value extraction path for `paramId` |
| `+0xC4` | `Set_IsNew` — `0x00478C50` | attribute-node/value extraction path for `IsNew` |
| `+0xC8` | `Get_Mimetype` — `0x00478568` | calls XMLRTL `TXMLNode.SetAttribute` with literal `id` |
| `+0xCC` | `Get_Encryption` — `0x004786A4` | calls XMLRTL `TXMLNode.SetAttribute` with literal `mimetype` |
| `+0xD0` | `Get_Separator` — `0x004787F0` | calls XMLRTL `TXMLNode.SetAttribute` with literal `encryption` |
| `+0xD4` | `Get_Concator` — `0x0047893C` | calls XMLRTL `TXMLNode.SetAttribute` with literal `separator` |
| `+0xD8` | `Get_ParamId` — `0x00478A84` | calls XMLRTL `TXMLNode.SetAttribute` with literal `concator` |
| `+0xDC` | `Get_IsNew` — `0x00478BC8` | calls XMLRTL `TXMLNode.SetAttribute` with literal `paramId` |
| `+0xE0` | `0x00478D04` | not yet body-traced |

The first seven entries are read-like from their attribute-node/value
extraction path despite their TD32 `Set_*` names. The next six entries
are setter-shaped at the observed callsite despite their `Get_*` names.
This remains a disassembly-based body-shape observation, not a fully proven
property ABI or runtime value contract.

### LoadDocument callsite classification

The previous shorthand that listed `LoadDocument` displacements
`+0xAC`, `+0xC4`, and `+0xC0` together obscured their interface types:

- `0x004B7963`: `IXMLFieldsType` collection `+0xAC` — `GetCount`.
- `0x004B79A4`: `IXMLFieldsType` collection `+0xC4` — target
  `0x004783DC`.
- `0x004B79AF`: retrieved `IXMLFieldType` item `+0xAC` — read-like
  `id` attribute-node path.
- `0x004B79E0`: `IXMLFieldType` item `+0xC0` — read-like `paramId`
  attribute-node path.

Likewise, `GetCaptionItemFont` uses `IXMLFieldType` item slot `+0xC0`
for the signData parameter path, then item slots `+0xB8` and `+0xB4`
for separator and encryption. These slot identities are grounded in the
field-item VTable, not in displacement alone.

The parser remains conservative: XML `id`, optional `fieldId`, and the
native interface property are kept distinct until a same-document runtime
fixture proves their relationship. `signText` image matches are recorded
only for an exact explicit `fieldId` attribute; no Start/End marker-derived
fallback is permitted. No signer identity or Writer graphic is inferred
from field order, image order, or numeric suffixes.


## GetCaptionItemFont callsite-level property use (2026-12-26)

The full procedure trace for
`TWordViwer.GetCaptionItemFont` (`0x004C19C0–0x004C2B1F`) confirms
the first group of calls on the field-item interface:

| Callsite | Interface slot | Observed use |
|---|---|---|
| `0x004C1AF3` | `IXMLFieldType +0xC0` | obtains the field's `paramId`; compares it with the literal `signData` |
| `0x004C1B2B` | `IXMLFieldType +0xB8` | obtains the configured separator used in segment processing |
| `0x004C1B76` | `IXMLFieldType +0xB4` | obtains the configured encryption value passed into the native decode helper |
| `0x004C1C1B` | `IXMLFieldType +0xB8` | obtains separator again for the next processing pass |
| `0x004C1C52` | `IXMLFieldType +0xB4` | obtains encryption again for the next processing pass |

These item-interface slots reach the read-like attribute-node/value
extraction bodies described above: `+0xC0` → `Set_ParamId`,
`+0xB8` → `Set_Separator`, and `+0xB4` → `Set_Encryption`.
The native 0x400 length gate and subsequent call to `0x004C17CC`
remain independently confirmed.

The same procedure also has later `+0xC0` calls at
`0x004C1D6F`, `0x004C1D9A`, and `0x004C1DEC` through the object at
`[ESI+0x40]`. Those are not automatically the same field-item interface
as the `[EBP+8]` parameter used at `0x004C1AF3`. The later code retrieves
a collection-side object and then dispatches through another interface
before reaching `+0xAC` item calls. Keep these call chains separate until
the full `LoadDocument`/collection transition trace confirms each pointer.

This callsite evidence supports the parameter/separator/encryption
extraction path; it does not identify which signData segment belongs to
which signer or Writer graphic.


## Addendum — completed collection-method bodies (2026-12-26)

The successful trace run for commit `a428b8090e9c455186679fed0f14a63266ac7652` resolves the previously open WordConfig `IXMLFieldsType` collection methods:

- Collection VTable `0x00474CBC`, interface offset `0x70`:
  - `+0xAC` → XMLRTL `TXMLNodeCollection.GetCount` (`0x0044B648`).
  - `+0xB0` → XMLRTL `TXMLNodeCollection.GetNode` (`0x0044B650`).
  - `+0xC0` → `TXMLFieldsType.Insert` (`0x004783DC`).
  - `+0xC4` → `TXMLFieldsType.Add` (`0x00478338`).
  - `+0xC8` → collection-side `TXMLFieldType.Get_Id` wrapper (`0x00478444`); this is not the single-item `IXMLFieldType +0xAC` accessor.
- `LoadDocument` (`0x004B7724`) confirms the object transitions at the call sites:
  - `0x004B7963`: collection `+0xAC` obtains the collection count.
  - `0x004B79A4`: collection `+0xC4` calls `Add`, returning a field-item interface.
  - `0x004B79AF`: the returned field-item interface then receives `+0xAC`.
  - `0x004B79E0`: collection `+0xC0` calls `Insert(index)`, returning a field-item interface; `0x004B79EE` then invokes that item's `+0xAC`.
- The body at `0x00478444` calls a virtual helper at `+0x20` and returns through an interface helper. Its TD32 name is `Get_Id`, but its placement is the collection interface's `+0xC8`; do not equate its result to a field-item `Id`, optional XML `fieldId`, or signer identity.
- The WordConfig `IXMLFieldType +0xE0` thunk at `0x00474F1D` resolves to `0x00478D04`, labelled `TXMLOptionalattributesType.AfterConstruction`. Its body calls the generic XML helper `0x0044B4C0`; it is not evidence of another field-property getter or a string-valued accessor.

A separate interface path remains deliberately open: `GetCaptionItemFont` uses `[ESI+0x40]` with the WordRequestXML `IXMLFieldsType` VTable (`0x00617360`), not the WordConfig collection VTable above. Its `+0xC0` calls must be resolved against that WordRequest VTable and target body before assigning collection semantics. The same displacement across these two interfaces is not interchangeable.
