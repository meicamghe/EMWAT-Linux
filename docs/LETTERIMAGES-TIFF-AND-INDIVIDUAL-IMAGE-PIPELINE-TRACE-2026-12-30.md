# letterImages TIFF and individual-image pipeline trace — 2026-12-30

## Scope and evidence

This note records the bounded static trace of the separate `letterImages` ingress. It is not a trace of `signData`, and it does not enable Writer graphic mutation.

Primary artifact: ImageEnIO helper crosswalk workflow run `52680575398`, artifact `18211582315`, source head `020739e46b473951cf3e5d281f65e645e435d5fc`.

## Separate ingress

`TScanDocument.PerformMethod` (`0x005EE82C`) reads `letterImages` and `signData` from different dictionary keys into different locals and passes them as separate arguments to `LoadDocument`. They must not be merged into one decoder or image collection.

## TIFF conversion branch

TD32 identifies `0x004A0148–0x004A0A67` as `Createtiff.SeparteImages(AnsiString)`.

Within that routine:

- `0x004A02B8` calls `0x004A0E88`.
- TD32 identifies `0x004A0E88–0x004A1A9F` as `Createtiff.THidePrintingThread.Execute`.
- The caller tests the returned Boolean and reports the conversion error on the false branch.
- Constants referenced by the routine include `CreateTiff.TiffOut` (`0x004A06A8`), `.tif` (`0x004A071C`), `Error occured during Convert Word Document to Tiff.` (`0x004A09C0`), and `Tiffout function succeed.` (`0x004A0A34`).

Together these establish a Word-to-TIFF conversion path in the `letterImages` processing routine. They do **not** by themselves establish that the generated TIFF is multipage, how page count is represented, or which UI controls navigate its pages.

## Individual-image conversion branch

The same `SeparteImages` routine also parses/collects the incoming image items and iterates the resulting collection. Its item-processing path reaches `CreateImageFile` (`0x004A0BA8–0x004A0DCB`).

- `CreateImageFile` constructs/uses a per-item processing path and calls `PrintWordDoc` at `0x004A0C96`.
- The `PrintWordDoc` helper is TD32-labelled `Createtiff.PrintWordDoc(UnicodeString)`. The separate procedure trace in `WORD-SIGNTEXT-IMAGEENIO-AND-LETTERIMAGES-PATH-SEPARATION-2026-12-28.md` resolves it as a raw string-buffer-to-file writer: it constructs a VCL file stream with mode `0xFF00`, obtains the UnicodeString byte length and data pointer, writes the buffer through the stream virtual method at `+0x10`, then releases the stream. It is not an ImageEnIO encoder. The exact payload/container format remains unproven.
- The output suffix constant used by `CreateImageFile` is `.jpg` at `0x004A0DE8`.
- The caller checks generated output paths with a file-existence helper before accepting the item collection.

The trace therefore supports a separate per-item image-file path alongside the TIFF conversion path. The exact input encoding/container contract remains unresolved. In particular, the `.jpg` suffix does not prove that the bytes are JPEG-encoded.

## What remains open

1. Whether the TIFF output contains multiple pages and how its page index/count are exposed.
2. The downstream reader and UI event handlers for the left/right arrows.
3. Whether separately generated `.jpg` files are shown as an image sequence, embedded into the document, or used in another display path.
4. The exact payload/container format written by `PrintWordDoc` and how that file is subsequently consumed.
5. The corresponding Linux display behavior and fixture parity.

Do not infer page navigation or image ordering from the loops in `SeparteImages`; those loops describe processing order, not necessarily presentation order.

## Non-goals and safety

- No changes to the `signData` decoder or signature-to-anchor mapping.
- No production code changes.
- No package, installer, release, or merge.
- No signer identity or image-to-signer association inferred from list order.


## 2026-12-31 required coverage: image-only and multiple-image letters

A letter is not guaranteed to contain ordinary body text or a single image. The validation model must include these distinct document classes:

- Text letter: ordinary body text, optionally accompanied by images.
- Mixed letter: body text plus one or more independent images.
- Image-only letter: the visible letter content is itself one full-page image or a sequence of page images; an empty or nearly empty text body is not a reason to classify the document as empty.
- Multi-image letter: multiple independent image items, potentially with ordering and page semantics that must be observed from the native consumer rather than inferred from collection order.
- TIFF candidate: a Word-to-TIFF conversion branch exists, but multipage status and page-navigation semantics are not established by the current static trace.

The existing SeparteImages trace proves collection/item processing and a TIFF conversion branch. It does not yet prove the exact display consumer, image ordering, page count, or whether the .jpg-suffixed per-item file contains JPEG bytes. Do not use filename extension as a format detector.

### Linux acceptance requirements

1. Preserve every independent letterImages item; do not flatten multiple items into one assumed image.
2. Preserve item identity and source order as separate fields; do not use a compacted-success index as the source identity.
3. Detect actual image format from bytes/content and reject unsupported or malformed content with a diagnostic tied to the item index.
4. Support image-only documents without requiring body text or a text field to be present.
5. If the native result is a multi-page TIFF, preserve page count and page order; do not assume one TIFF equals one page.
6. Keep this route independent from signData staging/rasterization and signature-to-Writer-anchor mapping.
7. Validate one image, multiple images, image-only, mixed text/image, and multipage TIFF fixtures in one-document and multi-document sessions.

### Evidence still required

- A controlled Windows fixture with image-only content and a controlled fixture with at least two independent letterImages items.
- Per-item structural inventory from ingress through the final display/print consumer.
- Actual file signatures (magic bytes) or decoder results for generated .jpg-suffixed intermediates.
- TIFF page count and the exact page-selection/navigation consumer.
- Matching Linux Writer snapshots that report graphic count, dimensions, anchor type, and page association without collecting image bytes or body text.

Until those traces and fixtures exist, image-only and multi-image support must be marked unverified, not unsupported and not complete.
