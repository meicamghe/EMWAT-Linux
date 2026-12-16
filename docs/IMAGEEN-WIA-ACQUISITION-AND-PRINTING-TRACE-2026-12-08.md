# ImageEn WIA acquisition and printing trace — 2026-12-08

## Confirmed acquisition chain

The native image-insertion routine is `TfrmImageTools.InsertPicture` at `0x0050A29C`. Its call sequence includes:

1. `TIEWia.GetRoot` via import thunk `0x004B0104` → IAT `0x00630D5C` → `PKIECtrl23.bpl!@Iewia@TIEWia@GetRoot$qqrv`.
2. `TImageEnMIO.SelectAcquireSource` via thunk `0x004B0124` → IAT `0x00630D88` → `PKIECtrl23.bpl!@Iemio@TImageEnMIO@SelectAcquireSource(...TIEAcquireApi...)`. The argument is a byte loaded from global `0x0050A410`; its actual configured value/enum is not yet resolved.
3. `TImageEnMIO.Acquire` via thunk `0x004B012C` → IAT `0x00630D84` → `PKIECtrl23.bpl!@Iemio@TImageEnMIO@Acquire$qqrv`.
4. The routine then continues with ImageEn image-count / view operations and the application's post-acquisition image handling.

This is direct callsite evidence for a WIA/ImageEn acquisition path. It is stronger than import presence alone, but it does not prove which device source value is selected for every workflow.

## Confirmed ImageEn print path

`TfrmImageTools.DoPrintingPanel` at `0x0050A698` calls `TImageEnMIO.PrintImage` (thunk `0x004B0154` → IAT `0x00630D70`) repeatedly while iterating selected images. It also calls `TImageEnMView.GetImageCount` (thunk `0x004B01A4` → IAT `0x00630DE0`).

`TfrmImageTools.DoPrinting` at `0x0050A534` checks image count and multi-selection count, invokes `GetMultiSelectedImages` (`0x004B01F4`), `GetMultiSelectedImagesCount` (`0x004B01FC`), and `MultiSelectSortList` (`0x004B0204`) before printing through the view's print interface.

## Evidence artifacts

- Parallel deep follow-up workflow: [run 48046028441](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48046028441)
- Artifact: `16161467952`, `emwat-deep-imageen-acquisition.zip`
- Key traces: `procedure-0050A29C.md`, `procedure-0050A534.md`, `procedure-0050A698.md`, `import-004B0104.md`, `import-004B0124.md`, `import-004B012C-acquire.md`, `import-004B0154.md`.

## Boundary and Linux implications

- This establishes a native WIA/ImageEn acquisition route and an ImageEn print-image route.
- The scanner XML command contract is separate: `Scanrequestxml` / `TScanCommand` reads scan configuration and constraints. It should not be conflated with the WIA acquisition API.
- The Linux package's CUPS/SANE support is not yet proven to reproduce the same source-selection, multi-image, page-order, image-editing, or print-preview behavior.
- Do not implement an acquisition adapter from the single global byte at `0x0050A410` until its enum values and config producer are traced.

## Next steps

1. Resolve the `TIEAcquireApi` value stored at `0x0050A410` and its producer/config source.
2. Trace the `InsertPicture` post-acquisition image pipeline and error/cancel handling.
3. Complete the scanner XML property-name decode and compare its constraints with SANE capabilities.
4. Trace the hidden print thread / Word-GAM dispatch path separately from ImageEn's `PrintImage`.
