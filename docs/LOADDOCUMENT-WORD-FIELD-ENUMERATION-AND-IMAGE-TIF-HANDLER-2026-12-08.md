# LoadDocument Word-field enumeration and image/TIFF handler — correction 2026-12-30

## Scope

This document preserves the earlier distinction between Word field enumeration and the document-property map, but corrects the procedure attribution previously made for the `image/tif` branch.

## Confirmed LoadDocument boundary

The exact TD32 procedure boundary for `TWordViwer.LoadDocument` is:

- `0x004B7724–0x004B8A83`
- size `0x1360` bytes

The next procedure begins at `0x004B8A84`, which is identified by the symbol/procedure trace as:

`TWordViwer.OnTmrAutoSave(TObject)`, range `0x004B8A84–0x004BB3AF`.

Therefore, the earlier statement that `0x004B8A84` is a dedicated image/TIFF custom-field handler is withdrawn. It is not part of the `LoadDocument` body.

## Earlier branch observations — retained with a narrower interpretation

The earlier disassembly note recorded the following instructions within `LoadDocument`:

| VA | Earlier observation | Current interpretation |
|---|---|---|
| `0x004B79CF` | `call [ecx+0xC4]` | Collection/interface dispatch; exact property remains unproven |
| `0x004B79E0` | `call [esi+0xC0]` | Indexed collection/interface dispatch; exact property remains unproven |
| `0x004B79EE` | `call [ecx+0xAC]` | Type-like string getter candidate |
| `0x004B7A07` | `CompareText` against `image/tif` | The comparison is observed; its full semantic consequence must be traced from the current caller/callee graph |
| `0x004B7A58` | direct call to `0x004B8A84` | The target is `TWordViwer.OnTmrAutoSave`; it must not be relabelled as a TIFF reader or image-navigation routine |

The presence of the `image/tif` string and a nearby branch does not, by itself, prove that the branch invokes a TIFF decoder, a multipage reader, or the letter viewer's left/right navigation. The call target's corrected procedure identity takes precedence over the earlier filename/semantic guess.

The same region also references strings including `Is "Payam-e-Dowlat" Request function: ` and `Go to "Payam-e-dowlat" functions`. The exact COM property names and complete behavior of these comparisons remain unresolved.

## Boundary with the document-property map

The `self+0x64` map remains separately identified as a `TObjectDictionary<UnicodeString,TDocumentCProperty>`. Earlier scans reported:

- `SetItem` (`0x004D34B0`) direct callsites in `FillImageField` (`0x004BC45E`) and `FillPrintDocFields` (`0x004CB880`).
- `ContainsValue` (`0x004D3DF8`) direct callsites in `FillImageField` and `FillPrintDocFields`.
- `Add`, `AddOrSetValue`, and `RehashAdd` had no direct callsites in the bounded TD32 scan.
- `DoAdd` (`0x004D3564`) had an internal call from dictionary `Grow` at `0x004D3377`.

`FillPrintDocFields` remains a candidate for seeding/reconciling the `+0x64` map, but its complete insertion path must be established before claiming it is the producer. This map investigation is separate from the `letterImages` and `signData` image pipelines.

## Corrected next probes

1. Trace the actual call/return semantics around the `image/tif` comparison without assuming the target at `0x004B8A84` is an image handler.
2. Follow the independently confirmed `LoadDocument` `letterImages` handoff to `Createtiff.SeparteImages`, then identify its output consumer.
3. Locate the letter-viewer form resource and navigation controls independently of scanner-preview and image-editor forms.
4. Continue the separate Word field/document-property map trace through the actual indirect dictionary insertion dispatch.

## Evidence boundary

Static TD32/PE disassembly and string decoding only. No live Word, Almas, or LibreOffice document test was performed. No production field mapping was changed. No package, installer, merge, or Release was performed.
