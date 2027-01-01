# SignData decoded-segment path contract — 2026-12-16

## Confirmed native chain

The native path is:

1. `TWordViwer.LoadDocument` stores outer `signData` separately from `letterImages`.
2. `TWordViwer.GetCaptionItemFont` selects the caption item whose parameter ID is exactly `signData`.
3. It splits the outer value with the caption item's delimiter and calls `SetFieldValue` for each segment using the matching field metadata.
4. `SetFieldValue` applies the configured Base64 or URL decoding and produces the decoded segment value.
5. The caller passes that value to `PrintWordDoc` (`0x004C17CC`). This helper converts the UnicodeString to AnsiString, creates a temporary `.jpg`-suffixed file with `TFileStream`, and writes the decoded bytes. The generated filename—not the decoded bytes—is then used as the ImageGear input path. ImageGear subsequently processes the image and saves the captioned output.

The decisive 2026-12-21 trace resolves IAT `0x0062F800` as `System.Classes.TFileStream`, IAT `0x0062ECDC` as `@System@@LStrFromUStr`, and IAT `0x0062ED20` as `@System@@LStrLen`. In `PrintWordDoc`, the stream is constructed in create mode and its virtual write slot `+0x10` receives the AnsiString buffer and length. Therefore **the decoded segment is image-payload data, not a filename/path**. The `.jpg` suffix is only the temporary filename suffix; it does not prove that the source payload is JPEG encoded.

Sources:
- [WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md](WORD-CAPTION-IMAGE-PIPELINE-ARTIFACT-REVIEW-2026-12-19.md), especially “Native signData payload-to-Word-field crosswalk”.
- [WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md](WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md), especially “GetCaptionItemFont: confirmed SetFieldValue consumer” and “signData image-list and AddImageToDoc evidence”.
- Workflow artifact `emwat-signature-xml-trace`, run `50771016535`, artifact `17424124120`.
- [WINDOWS-LIVE-WORD-CAPTURE-2026-12-16-1625.md](WINDOWS-LIVE-WORD-CAPTURE-2026-12-16-1625.md).

## Paired capture facts

The 2026-12-16 sanitized capture has two decoded payload segments with lengths 21,992 and 7,454 bytes. Both exceed the native 0x400 gate. The values themselves are not committed. The trace now confirms that qualifying decoded bytes are written to temporary files; the suffix does not identify the actual image encoding.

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

Remaining parity work is:
1. recover the exact temporary filename generator/path grammar and file lifetime;
2. prove the exact caption-item field and native per-field image-list association for each decoded segment;
3. reproduce caption rasterization, geometry, DPI and JPEG output behavior;
4. map the selected native Word field result to the corresponding imported Writer graphic;
5. validate both signer images in the same real document through save and reopen.

The Linux implementation now performs bounded decode and request-scoped payload-file staging. It must not pass decoded bytes directly to Writer without the remaining image-processing and field/graphic mapping steps. The separate `letterImages` TIFF/LZW/GAM-print path remains distinct.

## Code documentation correction

The decoder's module, segment and function docstrings now explicitly state that decoded segments are image-payload bytes written to private temporary files. This staging is implemented; caption rasterization and the final Writer field/graphic association remain separate and unproven.
