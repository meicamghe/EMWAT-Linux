# EMWAT scanner result-image native trace — 2026-12-12

## Scope

This document records the scanner/result-image lane from the parallel reverse-engineering artifact `16619499300`. It is reference evidence only; it does not change the Linux scanner implementation or claim physical-device acceptance.

## Native result-image object model

TD32 symbols resolve the result-image hierarchy in module `GearErrors`:

- `TResultImage` at `0x004EC8B4`, with file deletion, file-name/path, file-count, file-size, stream, image-type, location, response-name, next-file, and serial-shift methods.
- `TSetOfSinglePageImages` constructor at `0x004ED168`.
- `TSetOfMultiPageImages` constructor at `0x004ED298`.
- Both subclasses override response-file-name and scan-file-path methods.

The `TResultImage.GetScanFilePath` implementation (`0x004ED03C`) parses a numeric page suffix, bounds the resulting page number to `0..999`, and formats the suffix through the `%.3d` format constant. This is consistent with the separate `_P000`-style filename strings found in the scanner module. Do not copy this naming convention into Linux until it is compared with the actual Almas response contract.

## TScanCommand request lifecycle

The field-reference scan identifies `TScanCommand` methods and instance offsets used by its constructor, request, paging, and XML-validation paths:

- `DoRequest` at `0x004F22E4` calls `LoadRequestXML` and uses the result-image response name and image location.
- `GetNextPage` at `0x004F2558` invokes request-constraint verification and request XML loading, then creates/updates a `TResultImage` object for the next page.
- `LoadRequestXML` at `0x004F2B18` reads the request XML and sets the request state.
- `VerifyConstraints` at `0x004F2C4C` validates request properties and sets state flags consumed by `DoRequest` and `GetNextPage`.

The class has separate state bytes and references for its result image, request XML, paging, and error state. The offset scan lists the accessed fields; no Linux field-offset emulation is intended.

## Image acquisition API boundary

The native import table confirms the scanner module uses GEAR32PD functions including `IG_scan_pages`, `IG_scan_source_select`, `IG_image_is_valid`, image rotation/flip, image resolution, and save/load operations. The exact acquisition sequence and the response XML/file ownership are being traced in the remaining scanner lane.

## Linux implementation boundary

The Linux bridge should implement the observed Almas request/response contract and use Linux scanner APIs through a separate adapter. It should not reproduce Windows COM/VCL object layouts, GEAR32PD imports, or Windows-specific temporary path conventions. Real scanner acceptance remains pending until a physical device is available.


## Paging and response filename constants

The parallel image/UI artifact also decoded the scanner paging and result-path constants:

- Single-page `TResultImage.GetScanFilePath` uses the exact format `%.3d` and bounds the computed numeric suffix to `0..999`.
- Multi-page `TSetOfMultiPageImages.GetScanFilePath` uses the `_P` marker; the constructor also contains the default `_P000` token.
- `TScanCommand.GetNextPage` emits `SCAN: NextPage Requested.`; the new-document branch emits `SCAN: NewDocument.`.
- Scanner request/response constants include `success`, `error`, and `base64`, plus `<ScanDoc HasError>. ErrorXML: `. Their exact response schema and payload ownership still require the remaining XML/response-helper trace.

These filename rules are documented as native reference only. The Linux adapter should follow the actual Almas response contract rather than blindly reproduce Windows naming or object layout.


## ImageEn acquisition and print-preview call path

The completed deep ImageEn acquisition lane (`48982529774`, artifact `16620706344`) adds these concrete scanner UI calls:

- `TfrmImageTools.InsertPicture` at `0x0050A29C` selects/configures the active acquisition source, checks the acquisition state, invokes `TImageEnMIO.Acquire` (`0x004B012C`), and then updates the image-tools view.
- The import table resolves `0x00630D88` to `TImageEnMIO.SelectAcquireSource`.
- `TfrmImageTools.DoPrintingPanel` at `0x0050A698` calls `TImageEnMIO.PrintImage` (`0x004B0154`) for the current image and uses image-view dimensions/position data for print preview.
- `TfrmImageTools.DoPrinting` at `0x0050A534` validates the selected page/range before printing; `UpdatePrintPreview` at `0x0050BB90` refreshes the preview object.

This confirms the Windows scanner UI is built on ImageEn's acquisition and print-preview APIs, separate from the Almas bridge's `TScanCommand` result-image/paging contract. Linux should keep scanner acquisition and document-response packaging as separate adapters.


## Result-image format and lifecycle follow-up

The scanner result-ownership artifact `16620686734` resolves the static image-format table used by `TResultImage`:

- `.tif`
- `.jpg`
- `.bmp`

The pointer table is at `0x00628250`, with the three format strings at entries 1–3. The `TResultImage` constructor receives an image-format selector, initializes the result-file container, and is called by both `TScanCommand.GetNextPage` and the image-processing pipeline. Its API separately tracks file name/path, count, size, stream, image type, response filename, scan path, next file, and serial shifting.

The new-scan-document helper is `ScanRequestXML.NewScanDocument` at `0x004E9D5C`; `TScanCommand.VerifyConstraints` calls it when validating a request. The scanner state machine is therefore split between request validation/new-document creation and result-image file ownership/paging.

The global error table also contains the literal `Error on insert sign to word document. Exception: ` and `Err_20000` through `Err_20008`. Its exact callsite and association with the `signData` caption path are not yet proven; do not treat this string alone as proof that the scanner result-image object inserts the signature.
