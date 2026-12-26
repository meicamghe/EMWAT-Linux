# WordXP XML root-interface dispatch correction — 2026-12-27

This note corrects the interpretation of the `TXMLWorddocumentType` interface thunks using the completed TD32 procedure traces and the raw constants decoded by the WordXP COM helper workflow.

## Evidence boundary

- The root document interface is IID `12f16c52-65a9-4a8d-b52b-8b9945407aa3`, implemented by `TXMLWorddocumentType`, VMT `0x00474074`, interface VTable `0x00473F28`, IOffset `0x50`.
- The thunk addresses in the root VTable are interface entry points. Several jump to complete TD32 procedure bodies.
- The property-name strings and IID constants below are read directly from the BPL at the referenced VAs. The IID-to-class association is an exact GUID match in the generated interface tables.
- Do not infer a source-level method name from a thunk displacement alone. In particular, some TD32 procedure labels conflict with the property and IID actually used by the body.

## Root document getters and their runtime behavior

| Root-interface thunk/body | TD32 symbol / observed body | Property string read by body | Returned interface IID | Exact implementing class |
|---|---|---|---|---|
| `0x00473DA9 -> 0x00477A34` | `TXMLWorddocumentType.Get_Requestedtypes`; body reads property | `optional-attributes` | `b45cd017-bc56-4543-af3f-78feb12719d8` | `TXMLOptionalattributesType` |
| `0x00473DB1 -> 0x00477B00` | TD32 label says `TXMLPermissionType.Get_AllowPrint`; body instead reads property and IntfCasts | `requested-types` | `db55766a-d3ce-41fe-9c3d-e7a5b299f22d` | `TXMLRequestedtypesType` |
| `0x004778C8` (root getter implementation) | `TXMLWorddocumentType.Get_Fields` | `fields` | `390ad4ca-ed8f-4420-adc5-3fd8b419a94e` | `TXMLFieldsType` |
| `0x0047780C` | `TXMLWorddocumentType.Get_Settings` | `settings` | `e65cee08-bf03-4c26-b182-c36692386a5e` | `TXMLSettingsType` |
| `0x00477980` | `TXMLWorddocumentType.Get_Optionalattributes` | `optional-attributes` | `b45cd017-bc56-4543-af3f-78feb12719d8` | `TXMLOptionalattributesType` |
| `0x00477780` | `TXMLWorddocumentType.Get_Permission` | `permission` | No interface cast in this body; it returns the XML node/property result | Not resolved as a child interface here |
| `0x0047763C` | `TXMLWorddocumentType.Get_ViewMode` | `view-mode` | N/A; string-valued getter | N/A |
| `0x00477584` | `TXMLWorddocumentType.Set_Status` | `status` | N/A; setter | N/A |

### Important correction

The TD32 symbol label at `0x00477B00` is `TXMLPermissionType.Get_AllowPrint`, but the body at that address constructs the key `requested-types` and passes IID `db55766a-d3ce-41fe-9c3d-e7a5b299f22d` to `System.IntfCast`. That IID maps exactly to `TXMLRequestedtypesType`. The body-level evidence therefore does **not** support calling this an AllowPrint getter. Keep the symbol/body discrepancy explicit until the class/VMT dispatch is independently reconciled.

Likewise, the procedure symbol `TXMLWorddocumentType.Get_Requestedtypes` at `0x00477A34` reads `optional-attributes` and returns the `TXMLOptionalattributesType` IID. The runtime property and IID are the stronger evidence for the returned object; do not normalize the naming discrepancy away.

## Field collection path

`TXMLWorddocumentType.Get_Fields` at `0x004778C8` reads the `fields` child and casts it to IID `390ad4ca-ed8f-4420-adc5-3fd8b419a94e`, an exact match for `TXMLFieldsType` (VMT `0x00474E04`, interface VTable `0x00474CBC`, IOffset `0x70`).

The collection's observed TD32 methods include:
- `TXMLFieldsType.Add` at `0x00478338`
- `TXMLFieldsType.Insert` at `0x004783DC`

`Add` obtains a child node and IntfCasts it using IID bytes at `0x004783CC`; `Insert` obtains a child interface and IntfCasts using IID bytes at `0x00478434`. The collection methods alone do not prove signer identity or image mapping. Continue resolving those returned IIDs against the interface table and follow the resulting `TXMLFieldType` accessors.

## Signature-image implication

This XML interface work establishes how the document's `fields` collection is obtained. It does not establish that a field's `Id` equals a `signData` segment ID, nor does it associate a signData payload with a Word anchor or a LibreOffice graphic. Those associations remain unknown unless explicit same-document metadata and the complete producer/consumer path prove them.

Keep `signData` and `letterImages` as separate data paths. Do not mutate Writer images or infer signer identity from collection order, index, payload size, or image position.
