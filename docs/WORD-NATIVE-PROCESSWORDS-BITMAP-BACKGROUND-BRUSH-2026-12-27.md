# ProcessWords bitmap background and brush helper (2026-12-27)

## Correction to procedure boundaries

The ImageEnIO call-boundary trace begins at `ProcessWords = 0x004C4DBC` and ends at `0x004C57D3`. The adjacent routine `0x004C4D64–0x004C4DB7` is a separate helper called by ProcessWords at `0x004C533D`; it is not the ProcessWords entry point.

Evidence: artifact `17960888363`, files `ProcessWords-call-boundary.md`, `helper-004C4D64.md`, and `callers-004C4D64.md`, workflow run `52071890591`.

## Brush setup in the helper at 0x004C4D64

The helper receives the bitmap/viewer object in EAX, a rectangle-like argument in EDX, a second value in ECX, and one stack argument. Its operations are:

1. Calls exact VCL import `TBitmap.GetCanvas` through `0x00404654`.
2. Obtains the Canvas brush through the Canvas object at offset `+0x48`.
3. Sets brush style to enum value `0` using exact import `TBrush.SetStyle` at `0x0040454C`.
4. Sets brush color from the stack argument using exact import `TBrush.SetColor` at `0x00404544`.
5. Calls an indirect method on the WordViewer instance through VMT slot `+0x6C`, passing the two register arguments.
6. Reacquires the Canvas brush and restores brush style to enum value `1`.

The only direct caller found is `ProcessWords` at `0x004C533D`, which passes `0x00FFFFFF` as the brush color. In the VCL `TBrushStyle` enumeration, values 0 and 1 correspond to solid and clear respectively. This establishes that the caption rasterization path explicitly configures a solid white brush for a viewer-specific drawing dispatch and then restores a clear brush style.

## What remains unresolved

- The WordViewer VMT `+0x6C` method has not yet been crosswalked to an exact method name/signature. Do not label it `FillRect` or `Rectangle` without resolving the receiver's VMT.
- The exact rectangle field semantics are not yet established.
- The trace does not show a complete bitmap initialization policy beyond this white-brush setup.
- It does not establish how the JPEG produced by ProcessWords is consumed by Word, or map it to a Writer graphic anchor.

## Linux parity consequence

A Linux renderer must account for the native white solid-brush setup around this drawing dispatch; using a transparent or default background may diverge. However, the drawing operation itself must not be reimplemented until the WordViewer VMT method and rectangle semantics are identified.

No application code was changed. No package or release was built.
