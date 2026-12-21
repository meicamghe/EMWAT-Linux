# SignData decoded-segment path contract — 2026-12-16

## Confirmed native chain

The current native trace establishes this sequence:

1. `TWordViwer.LoadDocument` stores the outer `signData` argument separately from `letterImages`.
2. `TWordViwer.GetCaptionItemFont` selects the caption item whose parameter key is `signData`.
3. It splits the outer value using the delimiter supplied by the caption-item record.
4. Each segment is decoded according to that caption item's encoding selector (`base64` or `urlencoded`) and passed through `SetFieldValue`.
5. The resulting UnicodeString is passed to `EmbedTextToImage`, converted through a WideString/AnsiString/PChar path, and consumed by the ImageGear `IG_load_file(path)` import.

The last point is decisive: **the decoded segment is a filename/path consumed by ImageGear, not the raw bytes of the image file.** The helper `PrintWordDoc` at `0x004C17CC` adds the supplied segment string to a `TStringList`; it is not evidence that Linux should write the decoded bytes as a JPG.

Sources:
- [WORDCONFIG-SIGNDATA-RESOLUTION-2026-11-28.md](WORDCONFIG-SIGNDATA-RESOLUTION-2026-11-28.md), especially “Outer SignData is split and decoded per caption-item metadata” and “Decoded SignData segment is consumed as an ImageGear filename”.
- [WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md](WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md), especially “GetCaptionItemFont: confirmed SetFieldValue consumer”, “signData image-list and AddImageToDoc evidence”, and the image output/helper sections.
- [WINDOWS-LIVE-WORD-CAPTURE-2026-12-16-1625.md](WINDOWS-LIVE-WORD-CAPTURE-2026-12-16-1625.md).

## Paired capture facts

The 2026-12-16 sanitized capture has two decoded segments with lengths 21,992 and 7,454 bytes. Both exceed the currently documented 0x400 threshold. The values themselves are not committed. These lengths do not prove that the bytes are image-file contents; they are only lengths of the decoded segment representation.

The capture also has:
- two user-confirmed signer inline images in the live Word document;
- a populated sender image field and signer-0 image field in WordConfig;
- an empty signer-1 WordConfig image field;
- no `letterImages` outer parameter;
- no `finalWordBody.bin`.

Consequently, segment-to-signer and segment-to-Word-field identity remain unresolved.

## Linux implementation boundary

`word_external_parameters.py` is a bounded parser/decoder only. Its returned bytes are an opaque representation of the decoded segment string. They must not be:
- written directly to `.jpg` or `.png` files;
- passed to Writer graphic insertion as image bytes;
- assigned to sender/signer fields by segment order, field index or byte length;
- treated as the separate `letterImages` input.

Before implementing staging, the paired native fixture must establish:
1. the actual path encoding and conversion semantics;
2. the Windows-side path producer, path grammar and file lifetime;
3. the exact caption-item field name associated with each segment;
4. the native Word field/result destination selected for each image;
5. the expected final Word document and its two signer-image identities.

The Linux equivalent then needs request-scoped staging that preserves the path contract, image decode/format behavior, caption rasterization, DPI metadata, and field-aware insertion. The separate `letterImages` TIFF/LZW/GAM-print path must remain distinct.

## Code documentation correction

The decoder's module, segment and function docstrings now explicitly state that the decoded segment is a path/string candidate, not an image-file byte buffer. No runtime image handling or field mapping was added by this documentation correction.
