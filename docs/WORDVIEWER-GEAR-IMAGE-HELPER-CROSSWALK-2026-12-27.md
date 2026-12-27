# WordViewer / ImageProcessing GEAR image-helper crosswalk (2026-12-27)

## Evidence

Binary trace artifact `17960888363`, workflow run `52071890591`, source head `2bea60f1da1e3cbe303890a79a92e04cd008990a`:

- `helper-004C436C.md`: method body `0x004C436C–0x004C4580`.
- `EmbedTextToImage-helper-extended-004AFE88.md` and `EmbedTextToImage-helper-extended-004AFEB8.md`: IAT-backed GEAR thunk identities.
- `EmbedTextToImage-helper-callers-004AFE88.md`, `...004AFEB8.md`, `...004AFF08.md`, `...004AFF10.md`: direct call-site inventory.

## Exact GEAR thunk identities

The PE IAT mapping identifies these calls:

- `0x004AFE88` → `GEAR32PD.DLL!IG_save_file` (IAT `0x00630D34`).
- `0x004AFEB8` → `GEAR32PD.DLL!IG_image_delete` (IAT `0x00630D1C`).
- `0x004AFF08` → `GEAR32PD.DLL!IG_image_resolution_set` (IAT `0x00630CF4`).
- `0x004AFF10` → `GEAR32PD.DLL!IG_IP_color_promote` (IAT `0x00630CF0`).

## Calls inside the WordViewer method

Within `0x004C436C–0x004C4580`:

1. A native decoder/helper at `0x00455108` processes the incoming value and returns an intermediate value used by the next GEAR call.
2. `IG_save_file` is called at `0x004C43C7`.
3. If the returned status allows continuation, `IG_image_resolution_set` is called at `0x004C43EE` with six stack arguments, including five local output/input values populated by the preceding GEAR operation.
4. A unit-dependent conversion branch adjusts four numeric values using one of two floating-point constants at `0x004C4590` and `0x004C459C`.
5. `IG_IP_color_promote` is called at `0x004C44D7` with six stack arguments.
6. The intermediate image handle is released through `IG_image_delete` at `0x004C44E0`.
7. The method stores a resulting numeric value through its caller-provided output pointer and reports an error through the application's logging helper when the GEAR operation fails.

The direct call-site scan also shows `IG_image_delete` called from `TGearImgProc.PaintCanvas`, `TGearImgProc.NotifyEditor`, `TGearImgProc.SavePage`, and scanner-preview methods. Thus this thunk is a shared image-resource lifecycle operation, not a Word-specific picture-insertion API.

## Boundary relative to the signature raster path

This is a distinct GEAR image-processing branch. It proves that WordViewer/ImageProcessing code performs GEAR save/validation, resolution adjustment, color promotion, and image-handle cleanup. It does **not** prove that this branch consumes the JPEG emitted by `ProcessWords`, inserts a picture into Word, or maps a signature field to a Writer graphic anchor.

Keep the two paths separate until a caller/data-flow join is found:

- `ProcessWords`: VCL `TBitmap` canvas → `TImageEnIO.SetAttachedBitmap` → `SaveToFileJpeg`.
- GEAR helper: decoder/intermediate value → GEAR save/resolution/color operations → image-handle cleanup.

No signer identity or Word-to-Writer anchor mapping is established. No application code was changed. No package or release was built.
