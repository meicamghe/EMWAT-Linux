# WordViewer / GEAR image-resolution helper crosswalk (2026-12-28 correction)

## Evidence

The exact IAT-backed trace from workflow run `52278177227`, artifact `18042043581`, re-resolves the helper at `0x004C436C` and its GEAR32PD imports. This supersedes the earlier import-name assignment in this document.

- `0x004C436C`: native helper called by `GetCaptionItemFont` at `0x004C2186`.
- `0x004AFE88`: GEAR thunk.
- `0x004AFF08`: GEAR thunk.
- `0x004AFF10`: GEAR thunk.
- `0x004AFEB8`: GEAR thunk.

## Corrected exact GEAR thunk identities

The executable thunk disassembly and PE IAT mapping establish:

- `0x004AFE88` → IAT `0x00630D34` → `GEAR32PD.DLL!IG_load_file`.
- `0x004AFF08` → IAT `0x00630CF4` → `GEAR32PD.DLL!IG_image_resolution_get`.
- `0x004AFF10` → IAT `0x00630CF0` → `GEAR32PD.DLL!IG_image_resolution_set`.
- `0x004AFEB8` → IAT `0x00630D1C` → `GEAR32PD.DLL!IG_image_delete`.

The earlier assignments of `IG_save_file` to `0x004AFE88`, `IG_image_resolution_set` to `0x004AFF08`, and `IG_IP_color_promote` to `0x004AFF10` are withdrawn. These were incorrect IAT crosswalks.

## Confirmed helper behavior

`0x004C436C`:
1. Processes/decodes the incoming filename value through helper `0x00455108`.
2. Calls `IG_load_file` to load the image into a GEAR image handle.
3. Calls `IG_image_resolution_get` to read image-resolution metadata.
4. Converts the returned values using the floating-point constants at `0x004C4590` (39.37) or `0x004C459C` (0.3937), depending on the resolution unit.
5. Applies the normalized resolution through `IG_image_resolution_set`.
6. Releases the image handle through `IG_image_delete`.
7. Writes a normalized numeric resolution value through the caller-provided output pointer.

This is an image-load/resolution-probe-and-normalization helper. It does **not** call `IG_save_file` or `IG_IP_color_promote` in the traced body.

## Boundary relative to the signature raster path

This helper is called before `ProcessWords` and supplies the DPI/resolution input used by the later caption rasterization. Keep it separate from the ImageEnIO output stage:

- Pre-render metadata stage: GEAR32PD `IG_load_file` → `IG_image_resolution_get` → `IG_image_resolution_set` → `IG_image_delete`.
- Caption output stage: VCL `TBitmap` → `TImageEnIO.SetAttachedBitmap` → `TIOParamsVals.SetDpi` → `TImageEnIO.SaveToFileJpeg`.

This trace does not establish a Word field consumer, signer identity, or Writer graphic anchor. No application code was changed. No package or release was built.
