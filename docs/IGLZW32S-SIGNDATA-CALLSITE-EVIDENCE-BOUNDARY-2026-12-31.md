# IGLZW32S SignData callsite evidence boundary — 2026-12-31

## Purpose

This note reconciles the ImageGear extension inventory with the Word SignData procedure trace. It prevents a capability or log-string observation from being promoted into a proven codec call path.

## Findings that can be stated

1. The supplied PE analysis identifies `IGLZW32S.DLL` as an ImageGear extension with GIF read/write exports and a TIFF LZW compression procedure.
2. The binary inventory records three `IG_ext_load` callsites in `EmwatMethods.bpl` requesting the extension name `igLzw32s.Dll`. This establishes three load requests in the analyzed module, but does not, by itself, identify their caller functions or the image buffers passed to the extension.
3. The Word trace of `TWordViwer.GetCaptionItemFont` (entry `0x004C19C0`) contains diagnostic strings including `igLzw32s.Dll unloaded.`, `Image files have invalid format, Length of buffer is : %d`, `MakeImageList`, and `AddImageToDoc method called.`. These strings establish that the application contains diagnostics for those stages; strings alone do not establish the exact control-flow edges or which payload is passed to the DLL.
4. The SignData route separately establishes decoded payload bytes being written to temporary files, followed by caption processing through ImageEnIO and JPEG output. The filename-list object identity is joined to the Word `GetXmlFieldInfo` consumer. This does not establish that the temporary SignData bytes are sent to an IGLZW32S export.

## Claims explicitly not established

- That `IGLZW32S.DLL` decodes the failing SignData payload.
- That a SignData JPEG is passed to a GIF export or TIFF LZW routine.
- That the “invalid format” diagnostic is emitted by IGLZW32S rather than by application-side validation.
- That the logged buffer length is the original SignData segment length, a decoded file length, or an ImageGear callback length.
- That the three `IG_ext_load` callsites are all reached during one SignData operation.
- That the `.jpg` temporary suffix identifies the actual payload encoding.

## Required callsite closure

The next static pass must recover, for each of the three `IG_ext_load` sites:

1. the exact caller procedure and branch condition;
2. the extension-name argument and the load/unload pairing;
3. the function-pointer/registration table returned or populated by extension initialization;
4. every indirect call through the resulting ImageGear function table in the SignData path;
5. the buffer pointer, byte count, format/detection result, and return/error code at each candidate codec boundary.

Separately, the application-side “invalid format” log call must be located and its formatting argument traced backward to its defining local/field. Until that is done, no Linux decoder choice or format normalization should be based on this message.

## Corrected implementation guidance

- Keep SignData decoding, the independent `letterImages` path, and ImageGear GIF/TIFF capabilities separate.
- Do not add an IGLZW32S compatibility layer to Linux.
- Do not route every SignData payload through libtiff: libtiff is relevant to a proven TIFF/LZW representation, not as a generic signature decoder.
- Keep the Linux path fail-closed until actual payload format, native rasterization, caption geometry/DPI, and exact Writer target are independently established.

## Related traces

- `IMAGEGEAR-LZW-GIF-REVERSE-ENGINEERING.md`
- `WORD-SIGNTEXT-RASTERIZER-AND-DIRECTION-CONTRACT-2026-12-29.md`
- `SIGNDATA-DECODED-SEGMENT-PATH-CONTRACT-2026-12-16.md`
- `GETXMLFIELDINFO-REUSED-LOCAL-AND-SIGNDATA-PATH-JOIN-RECONCILIATION-2026-12-30.md`
- `LETTERIMAGES-TIFF-AND-INDIVIDUAL-IMAGE-PIPELINE-TRACE-2026-12-30.md`

## Change boundary

Documentation-only correction. No production code, package, installer, release, merge, or PR state transition.


## 2026-12-31 distinction added after rasterizer refresh

A separate exact-head trace confirms that `GetCaptionItemFont` calls `EmbedTextToImage` with the resolved image path, and that helper calls `GEAR32PD.DLL!IG_load_file`, `IG_image_resolution_get`, `IG_image_resolution_set`, and `IG_image_delete`. Its bounded behavior is resolution metadata normalization (four rational components plus unit selector), not GIF/TIFF LZW decoding and not caption drawing.

The caption drawing path is separately bounded through VCL `TBitmap/TCanvas`, `TextWidth/TextHeight`, and Canvas `+0x90 → gdi32!ExtTextOutW`; final JPEG output is through ImageEnIO. The dynamic ImageEnIO load selector `SI=0xFFEC` remains unresolved.

Therefore:
- Do not cite the GEAR `IG_load_file` call as evidence that `IGLZW32S.DLL` decoded the SignData payload.
- Do not conflate GEAR resolution metadata handling, ImageEnIO dynamic loading, and IGLZW32S extension registration.
- The three `IG_ext_load` callsites and the invalid-format diagnostic still require exact caller/reference tracing.


## 2026-12-31 exact string extraction transcription correction

The Library's `EmwatMethods-Strings.txt` extraction contains the diagnostic literal with the duplicated word: `Image files have have invalid format, Length of buffer is : %d`. Earlier text in this note normalized it to `Image files have invalid format...`; that transcription is corrected here. This does not resolve the message's caller, whether the application or IGLZW32S emits it, or the provenance/meaning of the formatted buffer length.
