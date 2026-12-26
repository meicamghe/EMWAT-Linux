# WordXP XML root-interface dispatch correction — 2026-12-27

This note records the root `TXMLWorddocumentType` interface and its child-interface dispatch using completed TD32 traces, raw BPL constants, and exact IID matches. Procedure symbols are retained as symbols; they are not treated as semantic property names.

## Root interface identity

- IID: `12f16c52-65a9-4a8d-b52b-8b9945407aa3`
- Class: `TXMLWorddocumentType`
- VMT: `0x00474074`
- Interface VTable: `0x00473F28`
- IOffset: `0x50`
- `LoadDocument` stores this interface at `TWordViwer+0x40` through the Delphi RTL `System.IntfCast` import. It is the root document interface, not the fields collection.

## Root VTable: symbol versus actual XML property

The raw property strings and IID bytes are the semantic evidence. Several TD32 labels do not match the XML property key read by the implementation.

| VTable slot | Implementation | TD32 symbol | Actual XML property | IID / return type |
|---:|---:|---|---|---|
| +0xAC | `0x00477584` | `TXMLWorddocumentType.Set_Status` | `status` (setter) | N/A |
| +0xB0 | `0x004776C4` | `TXMLWorddocumentType.Set_ViewMode` | `viewMode` (setter) | N/A |
| +0xB4 | `0x0047780C` | `TXMLWorddocumentType.Get_Settings` | `permission` | `98be10e5-1f57-4bd5-a26d-9206ac14dfc5` — `TXMLPermissionType` |
| +0xB8 | `0x004778C8` | `TXMLWorddocumentType.Get_Fields` | `settings` | `e65cee08-bf03-4c26-b182-c36692386a5e` — `TXMLSettingsType` |
| +0xBC | `0x00477980` | `TXMLWorddocumentType.Get_Optionalattributes` | `fields` | `390ad4ca-ed8f-4420-adc5-3fd8b419a94e` — `TXMLFieldsType` |
| +0xC0 | `0x00477A34` | `TXMLWorddocumentType.Get_Requestedtypes` | `optional-attributes` | `b45cd017-bc56-4543-af3f-78feb12719d8` — `TXMLOptionalattributesType` |
| +0xC4 | `0x00477B00` | `TXMLPermissionType.Get_AllowPrint` | `requested-types` | `db55766a-d3ce-41fe-9c3d-e7a5b299f22d` — `TXMLRequestedtypesType` |
| +0xC8 | `0x0047763C` | `TXMLWorddocumentType.Get_ViewMode` | `status` (getter) | String-valued |
| +0xCC | `0x00477780` | `TXMLWorddocumentType.Get_Permission` | `viewMode` (getter) | String-valued |

The table deliberately preserves the symbol/body discrepancies. In particular, the body labelled `Get_Fields` reads `settings`, while the body labelled `Get_Optionalattributes` reads `fields`. Likewise, the body labelled `Get_Permission` reads `viewMode`. Do not use TD32 symbol names as substitutes for observed property keys.

## Verified fields collection-to-item IID chain

The actual `fields` property is read by procedure `0x00477980`, whose TD32 symbol is `TXMLWorddocumentType.Get_Optionalattributes`. It IntfCasts to `IXMLFieldsType` / `TXMLFieldsType`:

- IID: `390ad4ca-ed8f-4420-adc5-3fd8b419a94e`
- VMT: `0x00474E04`
- Interface VTable: `0x00474CBC`
- IOffset: `0x70`

The collection procedures all cast the returned child to the exact `IXMLFieldType` IID `cbe7001d-902b-4edd-80a7-048e49c6bbd6`:

| IXMLFieldsType slot | Procedure | TD32 symbol | IID constant |
|---:|---:|---|---:|
| +0xC0 | `0x00478338` | `TXMLFieldsType.Add` | `0x004783CC` |
| +0xC4 | `0x004783DC` | `TXMLFieldsType.Insert` | `0x00478434` |
| +0xC8 | `0x00478444` | `TXMLFieldType.Get_Id` (TD32 label) | `0x004784A8` |

Each referenced 16-byte constant decodes to `cbe7001d-902b-4edd-80a7-048e49c6bbd6`, the interface-table IID for `IXMLFieldType`. The collection-to-item interface boundary is therefore byte-verified. The `+0xC8` symbol label is preserved, but its input/key semantics are not inferred from that label alone.

The item interface carries configuration accessors used by the native `signData` decoder, including `Mimetype`, `Encryption`, `Separator`, `Concator`, `ParamId`, and `IsNew`.

## Keep the identifiers separate

The following values remain distinct unless a traced producer/consumer explicitly joins them:

- XML field-node `id` (the value exposed as Python `WordField.field_id`)
- XML attribute `fieldId` (separate getter/setter path with the documented key mismatch)
- native `paramId` (used to select the `signData` parameter)
- `signText` metadata
- Word `Field.Code.Text` / native `FieldsList` descriptor
- Writer field anchor and cached graphic

The XML collection/item chain establishes access to field configuration; it does not prove that XML `id` equals a signData segment identifier, nor does it associate a segment with a Word field range or Writer graphic.

## Signature-image constraints

- Keep `signData` and `letterImages` as separate data paths.
- Do not infer signer identity from order, index, payload length, technical twin labels, or visual position.
- Do not mutate Writer graphics until a same-document metadata → payload → Word field/anchor → Writer graphic crosswalk is proven.
