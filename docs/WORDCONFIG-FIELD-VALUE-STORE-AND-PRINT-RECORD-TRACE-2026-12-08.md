# WordConfig field-value storage and print-record trace — 2026-12-08

## Result

The native value path has two distinct layers:

1. **WordConfig object storage** — values are decoded and assigned to `TXmlWordConfigField` objects.
2. **Word/COM document operations** — a separate downstream path consumes those values and the Word field/custom-property map. The methods below do not themselves prove a Word COM text setter.

## GetFieldValue — 0x004BFD38

- Reads from `TWordViwer+0x68`, the `UnicodeString -> TXmlWordConfigField` dictionary.
- Copies the requested key string and calls dictionary helpers at `0x004D559C` and `0x004D4C54`.
- On a positive membership result, retrieves the field object and writes the returned pointer to the caller's output slot.
- Direct caller observed in the trace: `TWordViwer` constructor at `0x004D0958`, in a five-item loop.

The body traces now confirm that `0x004D559C` behaves as `ContainsKey(UnicodeString)` and `0x004D4C54` behaves as `GetItem(UnicodeString)`, despite their TD32 `ContainsValue` and `SetItem` labels. `GetXmlFieldInfo` uses the same helpers on +0x68 and then reads the returned field object's `Index` at `+0x04`. The corresponding +0x6C TwinField map uses `0x004D6B54` (ContainsKey) and `0x004D620C` (GetItem); `GetXmlFieldInfo` reads the TwinField object's `Prop` at `+0x08` and compares it with the current field name. See [the full +0x68/+0x6C dictionary correction](WORDCONFIG-DICTIONARY-HELPER-SEMANTICS-2026-12-08.md).

## SetFieldValue — 0x004BFDB0

- Receives a `TXmlWordConfigField` object and a value string.
- Branches on the field's encoding metadata.
- Handles the URL-encoded and Base64 conversion paths before assigning the normalized string back to the field object.
- No Word COM `Field.Result`, `Range.Text`, or document-interface call appears in this procedure.

Direct callers observed:
- `GetDocFieldIndex` (three sites)
- `GetCaptionItemFont` (two sites)
- `ShowRecAndCcOptionForm` (five sites)

This is a WordConfig field-object value setter/normalizer, not proof of a Word document text setter.

## StoreFieldValuesForPrint — 0x004BFF1C

- Operates on a field object passed by the caller, not a Word COM `Field` interface.
- Reads a field property through an indirect getter at vtable offset `+0xB4`.
- Compares the returned encoding metadata against the strings `urlencoded` (`0x004C0068`) and `base64` (`0x004C008C`); these are encoding labels, not MIME types.
- Uses conversion/string-list helper paths and, on the applicable branch, calls a field-object vtable slot at `+0x68` with the resulting string.
- It does not call Word Field/Range vtable methods in the decoded body.

Direct callers observed: six callsites inside `TWrapRecord.LineCount`, at `0x004D2A29`, `0x004D2ADD`, `0x004D2B4B`, `0x004D2C16`, `0x004D2C84`, and `0x004D2D4F`. Each call passes a different field-object address within the wrap record (offsets `+0xB4`, `+0xC4`, `+0xD4`, and `+0xE4` are visible in the callsites).

The follow-up trace has now decoded `TWrapRecord.LineCount`, the +0x68/+0x6C dictionary helpers, and both encoding strings. `TWrapRecord.LineCount` calls `StoreFieldValuesForPrint` six times for field objects held at offsets including `+0xB4`, `+0xC4`, `+0xD4`, and `+0xE4`.

## Relationship to the +0x64 document-property map

Do not merge these structures:

- `+0x68`: `TXmlWordConfigField` dictionary; used by `GetFieldValue` and the WordConfig decode/normalization layer.
- `+0x64`: `TDocumentCProperty` dictionary; populated by `FillPrintOptionForm` and `FillPrintDocFields`, keyed by parsed Word `DOCPROPERTY` names.
- `+0x60`: active-field string array; `FillField` appends, `AddFieldInActivefields` checks membership, and `FindFieldInActivefields` extracts the `DOCPROPERTY` token.

The native field pipeline therefore has a WordConfig field object, a print-record preparation layer, and a separate Word document custom-property map. Numeric indices from these structures must not be conflated.

## Current proof boundary

Confirmed:
- WordConfig field values are decoded and stored in `TXmlWordConfigField` objects.
- Print-record preparation processes those field objects through `StoreFieldValuesForPrint`.
- The +0x64 Word custom-property map has separate, body-confirmed producers and lookup helpers.

Not yet proven:
- The exact encoding strings at `0x004C0068` and `0x004C008C` are confirmed as `urlencoded` and `base64`.
- The semantic names of the `TXmlWordConfigField` getters/setters at vtable offsets `+0xB4` and `+0x68`.
- The exact source and type of `TDocumentCProperty.Prop`.
- The WordXP COM interface names/directions for the document slots `+0x2F0/+0x2EC`.
- A general-purpose assignment to Word `Field.Result.Text` or `Range.Text`.
- A complete automatic WordConfig-to-Writer mapping.

## Evidence

- Field value storage trace: [workflow run 48024259209](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48024259209), artifact `16150059956`.
- Expanded +0x68/+0x6C, TWrapRecord and encoding trace: [workflow run 48025095329](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48025095329), artifact `16153285193`.
- Active-field parser and DOCPROPERTY trace: [workflow run 48022106631](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48022106631), artifact `16150825738`.
- +0x64 dictionary method semantics: [workflow run 48019989084](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48019989084), artifact `16149367266`.

