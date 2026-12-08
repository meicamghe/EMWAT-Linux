# WordConfig dictionary helper semantics — +0x68 and +0x6C — 2026-12-08

## Result

The +0x68 and +0x6C generic dictionaries have the same kind of TD32 label/body mismatch already found in the +0x64 dictionary. The caller argument flow and decoded method bodies establish the following roles.

## +0x68 — TXmlWordConfigField dictionary

| VA | TD32 label | Body-confirmed behavior | Evidence |
|---|---|---|---|
| `0x004D4C30` | `GetItem(UnicodeString)` | Hash / initial bucket calculation | Calls comparer hash slot `+0x10`, masks to bucket capacity |
| `0x004D4C54` | `SetItem(UnicodeString,TXmlWordConfigField)` | `GetItem(UnicodeString)` | Resolves key and returns bucket value pointer from offset `+0x08` |
| `0x004D559C` | `ContainsValue(TXmlWordConfigField)` | `ContainsKey(UnicodeString)` | Takes the string key, probes the bucket table and returns `index >= 0` |
| `0x004D552C` | `ContainsKey(UnicodeString)` | `AddOrSetValue(UnicodeString,TXmlWordConfigField)` | Has key and value arguments; updates the existing bucket or inserts into a free bucket |
| `0x004D54E0` | `AddOrSetValue(UnicodeString,TXmlWordConfigField)` | `TryGetValue(UnicodeString,out TXmlWordConfigField)` | Returns a Boolean and writes the found value pointer or nil to the output slot |
| `0x004D531C` | `Remove(UnicodeString)` | `Add(UnicodeString,TXmlWordConfigField)` | Duplicate-key guard; when the key is absent it calls `DoSetValue` to insert. Direct caller is `AddCustomDocPropertiesToDic` at `0x004D1635` |
| `0x004D52DC` | `Add` | Not used by the observed application insertion callsite; do not infer semantics from the TD32 label alone | No direct CALL xrefs from the scanned TD32 procedures |

The `GetFieldValue` body at `0x004BFD38` calls:
- `0x004D559C` with the field-name key — body behavior is ContainsKey.
- `0x004D4C54` with the same key — body behavior is GetItem.
- It stores the returned `TXmlWordConfigField` pointer into the caller's output slot.

This confirms the +0x68 read path; it is not a call to ContainsValue followed by SetItem despite the TD32 labels.

## +0x6C — TXmlWordConfigTwinField dictionary

| VA | TD32 label | Body-confirmed behavior | Evidence |
|---|---|---|---|
| `0x004D61E8` | `GetItem(UnicodeString)` | Hash / initial bucket calculation | Calls comparer hash slot `+0x10`, masks to bucket capacity |
| `0x004D620C` | `SetItem(UnicodeString,TXmlWordConfigTwinField)` | `GetItem(UnicodeString)` | Resolves key and returns bucket value pointer from offset `+0x08` |
| `0x004D6B54` | `ContainsValue(TXmlWordConfigTwinField)` | `ContainsKey(UnicodeString)` | Takes the string key, probes the bucket table and returns `index >= 0` |
| `0x004D6AE4` | `ContainsKey(UnicodeString)` | `AddOrSetValue(UnicodeString,TXmlWordConfigTwinField)` | Has key and value arguments; updates the existing bucket or inserts into a free bucket |
| `0x004D6A98` | `AddOrSetValue(UnicodeString,TXmlWordConfigTwinField)` | `TryGetValue(UnicodeString,out TXmlWordConfigTwinField)` | Returns a Boolean and writes the found value pointer or nil to the output slot |
| `0x004D68D4` | `Remove(UnicodeString)` | `Add(UnicodeString,TXmlWordConfigTwinField)` | Duplicate-key guard; when the key is absent it calls `DoSetValue` to insert. Direct caller is `AddCustomDocPropertiesToDic` at `0x004D15C6` |
| `0x004D6894` | `Add` | Not used by the observed application insertion callsite; do not infer semantics from the TD32 label alone | No direct CALL xrefs from the scanned TD32 procedures |

The +0x6C map is the TwinField map and remains distinct from both +0x68 and +0x64.


## Producer and consumer callsites

`TWordViwer.AddCustomDocPropertiesToDic` at `0x004D1454` populates both dictionaries:
- `0x004D1635`: `EAX = self+0x68`, `EDX = key`, `ECX = TXmlWordConfigField object`, then calls the body-confirmed Add wrapper `0x004D531C` (TD32 label Remove).
- `0x004D15C6`: `EAX = self+0x6C`, `EDX = key`, `ECX = TXmlWordConfigTwinField object`, then calls the body-confirmed Add wrapper `0x004D68D4` (TD32 label Remove).

`TWordViwer.GetXmlFieldInfo` at `0x004BCA88` consumes both maps:
- `+0x68`: `0x004D559C` (ContainsKey), then `0x004D4C54` (GetItem); the returned field object has its `Index` read at `+0x04`.
- `+0x6C`: `0x004D6B54` (ContainsKey), then `0x004D620C` (GetItem); the returned TwinField object's `Prop` at `+0x08` is compared with the current field name.

The +0x68 and +0x6C producer/consumer roles are therefore distinct from the +0x64 map's `FillPrintOptionForm` / `FillPrintDocFields` producers.


## Corrected WordConfig value path

1. `GetFieldValue` looks up the field object in `+0x68` using body-confirmed ContainsKey/GetItem helpers.
2. `SetFieldValue` normalizes URL-encoded or Base64 content and assigns the decoded string to the field object.
3. `StoreFieldValuesForPrint` reads the field object's encoding metadata through its getter-shaped `+0xB4` call. The constants at `0x004C0068` and `0x004C008C` decode to `urlencoded` and `base64`.
4. The applicable branch calls the field-object `+0x68` slot with the resulting string; this is a field-object property assignment, not a Word COM Field/Range setter.
5. `TWrapRecord.LineCount` calls `StoreFieldValuesForPrint` six times for field objects held at record offsets including `+0xB4`, `+0xC4`, `+0xD4`, and `+0xE4`.

This completes the WordConfig object-storage/print-record portion. It does not complete the downstream Word document COM write or the Writer mapping.

## Boundaries

- Do not merge `+0x68` (WordConfig fields), `+0x6C` (TwinFields), and `+0x64` (`TDocumentCProperty` document map).
- The helper labels above are body semantics for these exact instantiations and VAs; do not generalize them to unrelated dictionaries.
- The exact meaning of every `TDocumentCProperty.Prop` value and the document-interface slots `+0x2F0/+0x2EC` remains open.
- No general-purpose Word `Field.Result.Text` or `Range.Text` setter has been proven.
- The current Writer APIs remain explicit-mapping update primitives; automatic all-field mapping is not yet established.

## Evidence

- Extended WordConfig/dictionary/print-record trace: [run 48025095329](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48025095329), artifact `16153285193`.
- Field value storage trace: [run 48024259209](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48024259209), artifact `16150059956`.
- +0x64 map producer and method semantics: [run 48019989084](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48019989084), artifact `16149367266`.

