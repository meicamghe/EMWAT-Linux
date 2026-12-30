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
