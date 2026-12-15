# Printer and scanner compatibility contracts from the legacy binary — 2026-12-15

## Scope and evidence

This note records static PE/TD32 findings from the parallel reverse-engineering workflow for `analysis-input/EmwatMethods.bpl1`. It is an implementation guide, not proof that every runtime branch was exercised. The source artifacts include procedure traces, import-table resolutions, and caller scans. Direct-call scans do not resolve every VMT/interface callback, and some procedure traces are partial.

## Word/document print path

### Confirmed symbols and call structure

- `@Createtiff@PrintWordDoc` at VA `0x004C17CC`, module `ScanRequestXML`, is a print entry wrapper. Its trace creates a thread-like object and invokes a virtual method; the named worker is `@Createtiff@THidePrintingThread@Execute` at `0x004A0E88` in `EmwatDocPrintHandlerUnit`.
- `TWordViwer.WordAppDocumentBeforePrintBGPrint` is a caller/callback candidate found in the shared helper trace. This is a separate Word event route and must not be collapsed into the TIFF worker without further callback evidence.
- The PE import table includes VCL printer interfaces (`Vcl.Printers.TPrinter`, including `BeginDoc`, `EndDoc`, `NewPage`, `GetCanvas`, and `Refresh`) and Winspool APIs (`OpenPrinterA/W`, `GetPrinterA`, `EnumPrintersA/W`, `ClosePrinter`).
- The import/caller trace for `EnumPrintersA` identifies the IAT slot, but no direct CALL was found for that exact slot. Indirect calls, VMT dispatch, and callbacks are not covered by direct-call scanning.
- The legacy printer configuration helper `Zanprinter.SetPrinterForTiffout` at `0x0047D238` reads Windows registry/configuration state. Its trace references the uninstall key for `zvprt50`, `ZVPsrc\\configure.ini`, and `GAMPrinterSetup.exe`; related helpers also reference `save.ini`, `general.ini`, and `image.ini`.

### Linux implementation consequence

The Linux product must not attempt to run `GAMPrinterSetup.exe`, emulate the Windows registry, or bundle a Windows printer driver. The offline base now packages a **driverless CUPS/IPP stack** (`cups-daemon`, `cups-client`, `cups-core-drivers`, `cups-filters-core-drivers`, `cups-ipp-utils`, `python3-cups`, and `system-config-printer`) rather than the full `cups` metapackage. This keeps PDF/IPP and common driverless raster/PCL paths while avoiding Ghostscript's mandatory `fonts-urw-base35` dependency, in line with the no-bundled-fonts constraint. Legacy vendor PPD filters are not included in this minimal offline base and may need separate device-specific installation. The compatibility layer should map the observed printer operations to the host print system:

- enumerate printers from CUPS;
- query the selected/default printer and capabilities;
- submit rendered PDF/PS jobs through CUPS;
- preserve page range, orientation, paper size, copies, and color/duplex settings where supported;
- return clear errors when no printer or no compatible capability exists.

The current user test “print to PDF” proves one PDF route only. It does not prove physical printer enumeration, queue selection, driver options, or real-device output.

## Image acquisition and image printing

### Confirmed acquisition call sequence

The direct procedure trace for `TfrmImageTools.InsertPicture` at `0x0050A29C` shows this sequence:

1. Calls `TIEWia.GetRoot` through thunk `0x004B0104`.
2. If a WIA root is available, calls `TImageEnMIO.SelectAcquireSource` through thunk `0x004B0124`, passing the byte stored at global `0x0050A410`.
3. Calls `TImageEnMIO.Acquire` through thunk `0x004B012C`.
4. Reads the ImageEn view's image count, applies multi-selection/sort operations when the editor mode requires them, then continues with the application's image/document handling.

The static byte at `0x0050A410` is `1`, but its `TIEAcquireApi` enum meaning is not resolved. Do not hardcode it as a particular scanner API. The separate `TfrmImageTools.ScanPicture` symbol at `0x0050A298` is a one-byte `ret` stub in this binary; it is not the active acquisition path.

### Confirmed ImageEn package imports

The executable imports ImageEn package methods from `PKIECtrl23.bpl`, including:

- `TImageEnMIO.SelectAcquireSource` (IAT `0x00630D88`, thunk `0x004B0124`);
- `TImageEnMIO.Acquire` (IAT `0x00630D84`, thunk `0x004B012C`);
- `TImageEnMIO.PrintImage` (IAT `0x00630D70`, thunk `0x004B0154`);
- `TImageEnMView.GetImageCount`, `GetMultiSelectedImages`, and `GetMultiSelectedImagesCount` (IATs `0x00630DE0`, `0x00630DB8`, `0x00630DB4`).

The image-tools panel's `DoPrintingPanel` method at `0x0050A698` calls the ImageEn print-image path for pages/images and uses the image-view component to determine selected images. `TfrmImageTools.DoPrinting` at `0x0050A534` checks the image count/selection and dispatches print behavior.

A symbol called `iewia` at `0x00624F4C` is only an 8-byte procedure that decrements a global counter and returns. It is not the acquisition implementation. The actual acquisition entry points found in the package import table are `SelectAcquireSource` and `Acquire`; `TIEWia.GetRoot` is another imported helper. Do not mistake the tiny `iewia` routine for the complete WIA scanner path.

### Linux implementation consequence

Use a native SANE acquisition backend (with device discovery, source selection, resolution/color/page-size options, multi-page capture, cancellation, and clear permission/device-busy errors). Keep the ImageEn-like document model separate from the acquisition backend so imported images and scanned images use the same downstream page/image pipeline.

Image print preview and image print output should use the same CUPS rendering path as Word/document print wherever possible. Do not route all images through a separate proprietary printer implementation.

## Scan command / multi-page response contract

### Confirmed static structures

- `TScanCommand.GetNextPage` at `0x004F2558` is in module `FaxRecipientsRequestXML`.
- Its next-page extension table at global `0x0062A7F0` contains four entries: null, `.tif`, `.jpg`, and `.bmp`.
- `TScanCommand.HasError` at `0x004F2A94` reads the request state and writes a state/result code after checking the response object's result. `TScanCommand.LoadRequestXML` and `VerifyConstraints` are separate stages.
- `TScanCommand.DoRequest` at `0x004F22E4` and `DoNewScan` at `0x004F22AC` are distinct paths. The multi-page response is not just a loop over arbitrary filenames; it carries state and response-object information between calls.
- Result-image classes include `TResultImage.GetScanFilePath` and `TSetOfMultiPageImages.GetScanFilePath`. The latter confirms a distinct multi-page image container contract.
- The static state-table file notes that relocated/runtime-initialized pointers may be unavailable; table contents must be validated against runtime behavior before hardcoding numeric state values.

#### Separate ImageGear scanner-preview route

The legacy binary also has a distinct GEAR32PD/ImageGear route, separate from the ImageEn image-tools acquisition path:

- Imports include `IG_scan_source_select`, `IG_scan_pages`, `IG_image_is_valid`, `IG_page_count_get`, `IG_load_FD`, `IG_save_FD`, `IG_save_file`, and `IG_image_delete`.
- `TfrmGScanPreview.Scan` iterates intermediate page files and uses ImageGear load/save file-descriptor operations, then deletes temporary image handles.
- `TGearImgProc.ScanToFile` validates the Gear image handle and persists it through `IG_save_file`.
- `TfrmGScanPreview.Save_Tiff_MultyPages` contains page-count/save branches and literals `_New.tif`, `.jpg`, `.tif`, and `SaveEditedImages1/2/3`; exact filename composition and final output semantics still need runtime validation.

The two Windows routes must remain distinct in the compatibility analysis:
1. ImageGear-backed scan preview and multi-page TIFF/result handling.
2. ImageEn-backed `TfrmImageTools.InsertPicture` for direct image acquisition/import and ImageEn image printing.

The native Linux SANE backend is already implemented with bounded simplex ADF batching, ordered 8-bit planar RGB assembly, cancellation/error handling, and explicit duplex rejection. Its current pixel model accepts 8-bit grayscale and RGB; it does not yet cover 1-bit/4-bit or indexed/palettized 8-bit output. These are documented compatibility gaps, not reasons to copy the Windows ImageGear/ImageEn APIs.

## Linux implementation consequence

The native scanner bridge should preserve:
- a scan-job/session ID across page requests;
- ordered page index and end-of-document state;
- explicit image format per page (at minimum TIFF/JPEG/BMP compatibility where legacy callers expect these);
- multi-page TIFF support as a single scan result plus per-page access;
- deterministic temporary-file ownership and cleanup;
- separate single-page and multi-page result objects;
- cancellation and error states that cannot be mistaken for a successful final page.

The Linux implementation should use its own stable internal state model and serialize the captured legacy contract at the HTTP/XML boundary. Do not copy raw Delphi object offsets or pointer-table numeric values into Python/C++ code.

## Required tests before claiming parity

### Printing
1. Enumerate zero, one, and multiple CUPS queues.
2. Select default and non-default queue.
3. Print a one-page and multi-page Writer letter to PDF.
4. Print a scanned/image page to PDF.
5. Exercise page range, orientation, paper size, copies, and unavailable-printer errors.
6. Verify real physical printer output when a device is available.

### Scanning
1. Discover no device, one device, and multiple SANE devices.
2. Scan one page to TIFF/JPEG/BMP.
3. Scan multiple pages and verify ordering and final-page signaling.
4. Cancel during acquisition.
5. Test device-busy and permission-denied conditions.
6. Verify no temporary files or result ownership leaks after success, cancellation, or error.
7. Reopen the returned scan result in Almas and verify the image bytes and page count.

## Explicit non-goals

- Do not use Wine.
- Do not bundle Windows printer setup utilities or drivers.
- Do not emulate Windows registry keys.
- Do not assume WIA is the only scanner route; ImageEn's actual package acquisition methods are the strongest import-table evidence.
- Do not claim hardware parity from PDF-only smoke tests.
