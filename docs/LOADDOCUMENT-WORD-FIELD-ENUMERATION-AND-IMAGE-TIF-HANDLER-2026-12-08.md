# LoadDocument Word-field enumeration and image/tif handler — 2026-12-08

## Scope

This note separates the Word `Fields` collection scan in
`TWordViwer.LoadDocument` from the `TDocumentCProperty` map at
`self+0x64`. The two were easy to conflate because they both run during
document loading.

## Confirmed LoadDocument sequence

The decoded path in `LoadDocument` (`0x004B7724`) shows:

| VA | Operation | Evidence |
|---|---|---|
| `0x004B79CF` | `call [ecx+0xC4]` | Retrieves a Word collection through the Document interface |
| `0x004B79E0` | `call [esi+0xC0]` | Retrieves an indexed item from that collection |
| `0x004B79EE` | `call [ecx+0xAC]` | Reads the item's Type-like string property |
| `0x004B7A07` | `CompareText` | Compares the value with the UTF-16 string `image/tif` at `0x004B83C0` |
| `0x004B7A58` | `call 0x004B8A84` | Enters the special image/custom-field handler on the matching branch |

The same region reads further properties through interface slots
`+0xB4`, `+0xC4`, and `+0xB8`, and compares values against the
UTF-16 strings `Is "Payam-e-Dowlat" Request function: ` at
`0x004B83E0` and `Go to "Payam-e-dowlat" functions` at
`0x004B843C`. The exact COM property names for these vtable slots are not
yet proven.

## Handler at 0x004B8A84

The handler is not `GetDocFieldIndex`; that label was only a temporary
filename used during exploration. Its decoded body:

- Receives the viewer object and a field-related argument.
- Uses the Word Document interface stored at `self+0x40`.
- Reads multiple custom-property-like values through interface slots
  `+0xAC` and `+0xB0`, comparing them with string constants around
  `0x004BA350`–`0x004BA3A8`.
- Initializes/fills two viewer-owned arrays at `self+0xE8` and
  `self+0xEC` through helper `0x004013F8`, using data rooted at
  `0x004B0FDC` and `0x004B1014`.
- The nearby string inventory includes `base64`, `[Create TIFF]:`, and
  `view`, consistent with the image/TIFF conversion path.

This is a separate image/custom-field processing path. The current trace does
not show it inserting into `self+0x64`.

## Boundary with the document-property map

The `+0x64` map remains a
`TObjectDictionary<UnicodeString,TDocumentCProperty>`. The new generic
symbol inventory identifies its `Add`, `AddOrSetValue`, `SetItem`,
`DoAdd`, and `RehashAdd` methods. Direct call-site scans found:

- `SetItem` (`0x004D34B0`): two direct callsites, in
  `FillImageField` (`0x004BC45E`) and `FillPrintDocFields`
  (`0x004CB880`).
- `ContainsValue` (`0x004D3DF8`): six direct callsites, all in
  `FillImageField` and `FillPrintDocFields`.
- `Add` (`0x004D3B38`), `AddOrSetValue` (`0x004D3D3C`), and
  `RehashAdd` (`0x004D34F8`): no direct callsites in the TD32-bounded
  scan.
- `DoAdd` (`0x004D3564`): one internal call from dictionary
  `Grow` at `0x004D3377`.

`FillPrintDocFields` constructs `TDocumentCProperty` objects on branches
after `ContainsValue` returns false (class reference `0x004B0550` at
`0x004CB8EA`, `0x004CBD1C`, and `0x004CC582`). This makes
`FillPrintDocFields` the strongest current candidate for seeding or
reconciling the `+0x64` map, but the complete post-construction path must be
read before claiming that it performs the insertion. The exact Add dispatch
may be indirect/VMT-based and is not captured by direct-call scans.

## Next trace

1. Read the complete `FillPrintDocFields` body around the three
   `TDocumentCProperty` constructor sites and identify the insertion call.
2. Resolve the generic dictionary Add dispatch and any indirect/VMT target.
3. Only then identify the true initial producer for `+0x64`.
4. Keep this image/TIFF path separate from ordinary text fields and the
   `RtlDate` special-field gate.

## Evidence boundary

Static TD32/PE disassembly and string decoding only. No live Word, Almas, or
LibreOffice document test was performed. No production field mapping was
changed.