# Native custom-document-property index map used by Word field refresh — 2026-12-28

## Scope and evidence

This note records the new exact-head native trace from:
- XML/signature trace workflow run `52239363377`, artifact `18029135350`, head `d432f0aa974a619dd8329c6ce5dc1b6a55e99346`.
- Word field print-refresh trace workflow run `52239363292`, artifact `18027362719`, same head.

The trace is limited to the native `TWordViwer.docCustomDocumentProperties` dictionary and its use by `FillImageField` / `FillPrintDocFields`. It does not assign signer identity or connect a signData segment to a Writer graphic.

## Confirmed object and field layout

The WordViewer RTTI field table identifies `docCustomDocumentProperties` at `TWordViwer +0x64`. Its generic type is `TDictionary<System.UnicodeString, TDocumentCProperty>`.

The `TDocumentCProperty` VMT at `0x004B05A8` reports instance size `0x1C`. Its RTTI field table names:
- `Index` at object offset `+0x04`.
- `Prop` at object offset `+0x08`.

The native `FillImageField` path reads `[returned TDocumentCProperty + 0x04]`, matching the RTTI `Index` field. The meaning and concrete type of `Prop` at `+0x08` remain unresolved. The bounded reference scan did not identify further `TDocumentCProperty` field accesses.

## Dictionary lookup semantics: follow bodies, not TD32 labels

The TD32 decorations for generic dictionary methods are not reliable semantic names in this region. The machine-code bodies establish the relevant behavior:

- `0x004D3DF8` checks whether a UnicodeString key resolves to a non-negative bucket index. Although TD32 decorates it as `ContainsValue`, the body delegates to `0x004D348C` / `0x004D33DC` and tests the resulting key bucket index.
- `0x004D34B0` resolves the same key bucket and returns the stored `TDocumentCProperty` object from the dictionary bucket. Its TD32 decoration says `SetItem`, but its body performs a lookup/read in this call path.
- The returned object is dereferenced at `+0x04` to obtain `Index`.

These descriptions are based on the decoded bodies and call-site data flow, not the decorated method names.

## Consumers

### `FillImageField` — `0x004BC30C`

1. The input field-name string at the procedure argument record's `+0x0C` is converted to the native UnicodeString form.
2. The routine reads the viewer dictionary at `viewer +0x64`.
3. It calls `0x004D3DF8` with that key and exits the dictionary-backed branch when the key is absent.
4. It calls `0x004D34B0` with the key, receives a `TDocumentCProperty` object, and reads `Index` from object offset `+0x04`.
5. That index is forwarded into an indirect call through slot `+0x2F0` on the interface receiver held at local `[EBP-0x1C]`.

The interface IID/type behind that receiver is not established by this trace. Therefore slot `+0x2F0` is deliberately left unnamed. It must not be relabelled as a Word CustomDocumentProperties method based only on the nearby dictionary field name.

A separate branch checks viewer offset `+0xFC`; when it is not `-1`, it passes that value and a prepared string through slot `+0x2EC` on the same local interface receiver. The method name and the relationship between this branch's value and the dictionary's `Index` remain unresolved.

### `FillPrintDocFields` — `0x004CB638`

The print-refresh routine independently reads `viewer +0x64`, checks a UnicodeString key through `0x004D3DF8`, retrieves its `TDocumentCProperty` object through `0x004D34B0`, and reads the object's `Index` at `+0x04`. The resulting index is passed into a subsequent formatting/helper sequence. This independently confirms that the dictionary is a field-key-to-property-index lookup used by both field writing and print refresh.

## What this establishes — and what it does not

Established:
- A native per-viewer dictionary maps UnicodeString keys to `TDocumentCProperty` objects.
- Each retrieved object exposes an `Index` field at offset `+0x04`.
- Both `FillImageField` and `FillPrintDocFields` use the dictionary lookup and consume that index.
- The dictionary is part of the native Word field/custom-property handling path, separate from the signData image staging list.

Not established:
- The semantic meaning or type of `TDocumentCProperty.Prop`.
- The IID or method name for the `+0x2F0` / `+0x2EC` receivers.
- Whether the dictionary key is a signer identifier, a signData parameter, or an image occurrence key.
- Any mapping from the returned property index to a Word InlineShape or LibreOffice Writer graphic anchor.
- Any authorization to mutate Writer graphics.

The production adapter must therefore remain fail-closed. This lookup is a useful native field-key/property-index bridge, but it is not the missing same-document signer/image/Writer-anchor join.

## Related trace notes

- [CaptionItem and same-invocation signText selection](WORD-CAPTIONITEM-SIGNTEXT-NESTED-SELECTION-TRACE-2026-12-28.md)
- [Paragraphs-rooted dispatch versus the proven Range.Get_InlineShapes path](WORD-PARAGRAPHS-ROOTED-0164-DISPATCH-SEPARATION-2026-12-28.md)
- [Native descriptor/index and image-field dispatch trace](WORD-FIELD-TO-IMAGE-DESCRIPTOR-CROSSWALK-2026-12-26.md)
