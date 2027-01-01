# LoadDocument boundary and 0x004B8A84 procedure identity correction — 2026-12-30

## Confirmed procedure boundary

The completed TD32 procedure artifact for `TWordViwer.LoadDocument` identifies its exact range as:

- `0x004B7724–0x004B8A83`
- size `0x1360` bytes
- next procedure begins immediately at `0x004B8A84`

The symbol index and full procedure trace identify `0x004B8A84` as:

`TWordViwer.OnTmrAutoSave(TObject)`, range `0x004B8A84–0x004BB3AF`.

Therefore `0x004B8A84` is **not** inside `LoadDocument`; it is the entry point of the auto-save timer handler. Any earlier note that assigns an `image/tif` special handler to `0x004B8A84` is withdrawn and must not be used as evidence for the letter-image viewer or TIFF navigation.

## What remains established

- `LoadDocument` receives the document-load payload and contains the separate `letterImages` processing handoff to `Createtiff.SeparteImages` at its traced call sites.
- `Createtiff.SeparteImages` contains a Word-to-TIFF conversion branch through `THidePrintingThread.Execute` and a separate per-item output branch.
- The procedure identity correction above does not change those independently traced facts.

## What is not established

This correction does not identify the actual downstream TIFF reader, the consumer of the output from `SeparteImages`, whether the TIFF is multipage, or the UI handlers for the user's left/right image arrows. The page navigation routines found in scanner preview and image tools must not be assigned to the letter viewer without a direct caller/resource/receiver join.

## Next bounded probes

1. Trace the exact return/output object from `SeparteImages` through the caller in `LoadDocument` and the next consumer.
2. Locate the letter-viewer form resource and its navigation controls independently of `TfrmGScanPreview`, `TfrmSimpleImageEditor`, and `TfrmImageTools`.
3. Connect the reader's page-count/current-page state to its left/right event handlers before modeling multipage TIFF behavior in Linux.

Static analysis/documentation only. No production code, package, installer, merge, or Release changed.
