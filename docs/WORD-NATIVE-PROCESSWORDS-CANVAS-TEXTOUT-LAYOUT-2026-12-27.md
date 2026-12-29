# Native ProcessWords: confirmed Canvas.TextOut and caption raster layout (2026-12-27)

## Evidence

Source binary trace artifact `17960888363`, workflow run `52071890591`, source head `2bea60f1da1e3cbe303890a79a92e04cd008990a`:

- `ProcessWords-call-boundary.md`, procedure `0x004C4DBC–0x004C57D3`.
- `GetCaptionItemFont-call-boundary.md`, call site `0x004C2259`.
- `helper-00404564.md`, `helper-0040455C.md`, `helper-00404574.md`, and `helper-00404654.md`, exact VCL BPL import thunks.

## Canvas method at VMT +0x90

The dispatch at `0x004C559F` can now be identified with high confidence as `TCanvas.TextOut(X, Y, Text)` from the receiver and argument ABI, rather than from a guessed symbol:

1. `TBitmap.GetCanvas` is called at `0x004C5594`; the returned Canvas object is in EAX.
2. The code reads its VMT into ESI at `0x004C559D`.
3. Immediately before the indirect call, ECX is restored from the stack as the first integer coordinate; EDX is loaded from `SI` as the second coordinate.
4. The caption string is pushed as the single stack argument at `0x004C555D` and remains on the stack through this call.
5. The call is `call dword ptr [esi + 0x90]` at `0x004C559F`.

This matches Delphi register-convention `TCanvas.TextOut(X, Y, Text)`: Canvas self in EAX, X/Y in ECX/EDX, and UnicodeString on the stack. The same loop calls the exact imported `TCustomCanvas.TextWidth(UnicodeString)` and `TextHeight(UnicodeString)` methods before placing the text. Therefore the native caption rasterizer is confirmed to draw text onto the bitmap Canvas, not merely to measure it.

## Confirmed rendering inputs and placement logic

- A new VCL `TBitmap` is created at `0x004C4ED4` and attached to `TImageEnIO` with `SetAttachedBitmap` at `0x004C4EE2`.
- Canvas font is assigned through exact import `TCanvas.SetFont(TFont)` at `0x004C50E0`.
- The loop extracts caption fragments from the in-memory caption structure and measures each fragment using `TextWidth` and `TextHeight`.
- It computes horizontal placement from the measured width, the current row/cell boundaries, a ten-pixel inset, and a per-item alignment/placement mode byte at caption-layout record offset `+0x18`.
- It computes vertical placement from measured height and the row's available height; one branch applies a floating-point scale factor read from constant `0x004C5BA4`.
- It draws each fragment through `TCanvas.TextOut` at `0x004C559F`, then increments the current horizontal position by the measured text width.
- The row/column loops update per-item layout extents using helper `0x004D2EB4`.
- Finally, `TImageEnIO.SaveToFileJpeg(WideString)` writes the composed bitmap at `0x004C5684`.

This is a concrete native caption-rendering algorithm and narrows the Linux parity work to font resolution, canvas metrics, line/row layout, alignment, and raster output.

## Output path boundary

`GetCaptionItemFont` constructs the object at `[EBP-0x24]` using class reference `[0x0062F810]` at `0x004C1AC2`. The package-import crosswalk identifies that class reference as `System.Classes.TStringList`. Later, the method obtains a string from the list through slot `+0x0C` at `0x004C224B`, with index EBX and output pointer `[EBP-0x10C]`; the same list's count is queried through slot `+0x14`.

The list is populated in the same method: after each accepted segment is passed to `Createtiff.PrintWordDoc` at `0x004C1BD9` (or `0x004C1CAA` in the second branch), the returned temporary-path string in `[EBP-0x0C]` is added to the `TStringList` through slot `+0x3C` at `0x004C1C01` / `0x004C1CD2`. Later, the indexed list item is passed in EDX to `ProcessWords` at `0x004C2259`; `ProcessWords` forwards it to `TImageEnIO.SaveToFileJpeg`.

This establishes the concrete path chain: accepted signData segment → `Createtiff.PrintWordDoc` temporary path → `TStringList.Add` → `TStringList.Strings[index]` → `ProcessWords` → `SaveToFileJpeg`. The exact semantic type/format of the temporary-path value and its eventual Word consumer are still unresolved. It is not the text value written by the separately traced Word `Field.Result.Text` path.

## Scope limits

This trace does not establish:
- exact font-family/size/style source or font fallback behavior;
- exact semantic names for caption layout record fields;
- how the resulting JPEG path is consumed by Word as a picture;
- a same-document join from this JPEG to a Writer graphic anchor;
- signer identity.

Keep Linux Writer graphic mutation fail-closed until those joins are proven. No application code was changed. No package or release was built.


## Superseding source-load and Word insertion crosswalk (2026-12-28)

The earlier scope-limit statements above that the bitmap source or Word picture consumer were not identified are superseded by later exact traces:

- `ProcessWords` calls ImageEn dynamic method ID `-20` at `0x004C4EFE` through the RTL dispatcher `@System@@CallDynaInst`, with the `TImageEnIO` receiver and accepted signData path. The exact method name is **unresolved**: the external `PKIECtrl23.bpl` dynamic-method table is not present in the available analysis inputs. Do not name this call `LoadFromFileAuto`; the separately observed `TImageEnMIO.LoadFromFileAuto` import belongs to a different class. The call's position before caption drawing is established, but the operation's precise load semantics require the matching package metadata or runtime trace.
- The same accepted-path `TStringList` local is passed from `GetCaptionItemFont` to `GetXmlFieldInfo` at `0x004C2329`. `GetXmlFieldInfo` enumerates that list and passes each path to the proven `Document.Range → Range.Get_InlineShapes → InlineShapes.AddPicture` sequence at `0x004BED60/0x004BED74`.

This closes the native signData path-to-Word-AddPicture chain at the file/list level. It does not prove pixel-identical Linux rasterization, the exact successful Range bounds for each image, one-to-one behavior in every real Almas document, or the Word InlineShape/Range → Writer graphic anchor association. Signer identity remains dependent on explicit same-document metadata and exact anchor association. Keep production Writer mutation fail-closed.


## ImageEnIO / VCL helper crosswalk follow-up (2026-12-29)

The expanded ImageEnIO workflow (run `52473939823`, artifact `18123883918`) independently confirms the following imported methods:

- `0x004B02FC`: `PKIECtrl23.bpl!TImageEnIO.Create`;
- `0x004B031C`: `PKIECtrl23.bpl!TImageEnIO.SetAttachedBitmap`;
- `0x004B030C`: `PKIECtrl23.bpl!TImageEnIO.SaveToFileJpeg`;
- `0x004B0304`: `PKIECtrl23.bpl!TIOParamsVals.SetDpi`;
- `0x00404614`: `vcl230.bpl!TBitmap.Create`;
- `0x00404654`: `vcl230.bpl!TBitmap.GetCanvas`;
- `0x00404574`: `vcl230.bpl!TCanvas.SetFont`.

The `ProcessWords` dynamic call remains distinct: `SI=0xFFEC` is passed to `rtl230.bpl!@System@@CallDynaInst` at `0x004C4F02`. The expanded VMT scan finds no class-name-derived VMT candidate for `TImageEnIO`, `TImageEnMIO`, `TStringList`, or `TStrings` in the supplied BPL1. Therefore the dynamic selector `-20` still has no defensible method name, and the exact VMT targets for the list Count/Item/Add calls remain unverified.

The separate import at `0x004B014C` is explicitly `PKIECtrl23.bpl!TImageEnMIO.LoadFromFileAuto`. It belongs to `TImageEnMIO`, not `TImageEnIO`, and is not evidence for the `ProcessWords` selector-`-20` call. The earlier retraction of the `LoadFromFileAuto` attribution remains in force.

The native drawing boundary remains as previously established: TBitmap → Canvas, SetFont, TextWidth/TextHeight, TextOut, and SaveToFileJpeg. The current trace does not provide the external `PKIECtrl23.bpl` / `vcl230.bpl` VMT metadata needed to name every dynamic Canvas/List slot. Do not emulate those calls from guessed VMT offsets.
