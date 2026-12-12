# Delphi field-object layouts and custom-property key splitting — 2026-12-08

Target: `EmwatMethods.bpl1`, TD32-backed static analysis artifacts from the
December 8 reverse-engineering batch. This note records object layouts and the
construction path in `TWordViwer.AddCustomDocPropertiesToDic`. It does not
claim a completed Word/UNO writer mapping.

## 1. Confirmed instance layouts from Delphi VMT field tables

### `TDocumentCProperty`

- VMT: `0x004B05A8`
- Instance size: `0x1C`
- Field table declares:
  - `Index` at instance offset `+0x04`
  - `Prop` at instance offset `+0x08`

The object is the value type of the `TObjectDictionary<UnicodeString,TDocumentCProperty>`
held by `TWordViwer` at `self+0x64`. The type and runtime semantics of
`Prop` are not inferred from its field name alone.

### `TXmlWordConfigField`

- VMT: `0x004B068C`
- Instance size: `0x10`
- Field table declares:
  - `Index` at `+0x04`
  - `Field` at `+0x08`

### `TXmlWordConfigTwinField`

- VMT: `0x004B0774`
- Instance size: `0x18`
- Field table declares:
  - `Index` at `+0x04`
  - `Field1Name` at `+0x08`
  - `Field2Name` at `+0x0C`
  - `Field` at `+0x10`

These names and offsets are present in the Delphi class field tables; they are
stronger evidence than interpreting the offsets from use-sites alone.

## 2. `AddCustomDocPropertiesToDic` construction path

Procedure: `TWordViwer.AddCustomDocPropertiesToDic` at
`0x004D1454–0x004D1807`.

Observed flow:

1. Reads the custom document-properties collection through the interface
   stored at `self+0x40`; enumerates its count and each indexed item.
2. Extracts a property name string for the current ordinal
   (`self` local ordinal at `[ebp-0x14]`).
3. Searches that name for the one-character delimiter stored at
   `0x004D1768`. The string inventory decodes this character as U+2020
   (`†`).
4. If the delimiter is found and both extracted sides are non-empty:
   - allocates the twin-field object through class reference at
     `[0x004B071C]`;
   - writes ordinal to object `+0x04`;
   - writes the extracted property value to `+0x10`;
   - writes the two name components to `+0x08` and `+0x0C`;
   - inserts the object into `self+0x6C` using dictionary `Add`
     at `0x004D68D4`.
5. Otherwise:
   - allocates the regular field object through class reference at
     `[0x004B0634]`;
   - writes ordinal to `+0x04`;
   - writes the property value to `+0x08`;
   - inserts the object into `self+0x68` using dictionary `Add`
     at `0x004D531C`.

The class-reference addresses are used as allocator inputs; the instance
layouts above identify the resulting object classes. The exact meaning of the
two halves of a delimiter-separated property name remains a domain-level
question; preserve both strings rather than guessing which is the canonical
field ID.

### LoadDocument call context

`LoadDocument` at `0x004B7724` is the only direct caller of
`AddCustomDocPropertiesToDic` found in the TD32-bounded call-site scan.
It invokes the method at `0x004B7994`, passing the loaded document wrapper.
Immediately afterward, `LoadDocument` separately enumerates another
collection through the interface at `self+0x40` using vtable offset
`+0xC4`. This confirms that custom-document-property dictionary setup is
part of document loading, but it does not establish that the subsequent
collection loop populates the `+0x64` map.

## 3. Important dictionary boundary

This procedure populates only:

- `self+0x68`: `TDictionary<UnicodeString,TXmlWordConfigField>`
- `self+0x6C`: `TDictionary<UnicodeString,TXmlWordConfigTwinField>`

It does **not** show an insertion into:

- `self+0x64`: `TObjectDictionary<UnicodeString,TDocumentCProperty>`

The `+0x64` map's producer remains unresolved. Its value class layout is now
known (`Index` and `Prop`), but neither the producer nor the precise
meaning/type of `Prop` has been established. Do not treat the three maps as
interchangeable or merge their index domains.

## 4. Implications for the next trace

- Trace the creator/populator of `TDocumentCProperty` and all insertions into
  `self+0x64`; direct call-site scans of the generic dictionary's
  `Add`/ `AddOrSetValue` wrappers alone did not identify a producer.
- Follow `GetDocFieldIndex` and `FillPrintDocFields` separately. The former
  performs configuration lookups; the latter also removes entries from the
  document-property map. Do not assume their indices are interchangeable.
- Recover the schema meaning of the U+2020 twin-name split from real,
  sanitized `wordConfig` samples before implementing it.
- Keep `letterId` separate from `LetterRegistrationNo`; no global date
  reversal or automatic field mapping follows from this object-layout result.

## Evidence boundary

Static disassembly and Delphi TD32/VMT metadata only. No live Word, Almas,
LibreOffice, Ubuntu, or printer/scanner regression was run. No production
field-mapping code was changed.


## +0x64 producer correction — 2026-12-08

The producer for `TDocumentCProperty` is resolved by the extended dictionary-helper trace: `FillPrintOptionForm` and `FillPrintDocFields` both call the body-confirmed Add wrapper at `0x004D3B78`. The latter contains four insertion callsites, three of which allocate and populate a new `TDocumentCProperty` in the decoded branches. The prior "producer remains unresolved" statement is superseded. Generic helper TD32 labels also require correction; see [the detailed method-semantics report](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).
