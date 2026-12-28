# Native ProcessWords signData path to JPEG output — 2026-12-28

## Source and reproducibility

- Repository: `meicamghe/EMWAT-Linux`
- Feature branch: `fix/signature-sign-data-path-contract-20261219`
- ImageEnIO helper trace workflow: `52253252748`
- Trace head: `d4ef925e6bfd400eb6c6b1d03b96f1c9c64fcfde`
- Artifact: `18031209624` (`emwat-signData-imageenio-helper-crosswalk`)
- Key files: `ProcessWords-call-boundary.md`, `callers-004B02FC.md`, `callers-004B0304.md`, `callers-004B030C.md`, `callers-004B031C.md`, `helper-004B02FC.md`, `helper-004B0304.md`, `helper-004B030C.md`, `helper-004B031C.md`.

Static x86/Delphi evidence only; this does not establish a Writer graphic anchor or a runtime signer identity.

## Accepted signData path list is the source of the ProcessWords path

In `GetCaptionItemFont` (`0x004C19C0–0x004C2B1F`):

1. A `TStringList` object is created and stored in local `[EBP-0x24]` (constructor call at `0x004C1AC2–0x004C1AC7`, VMT pointer `0x0062F810`).
2. The routine enumerates the signData metadata, decodes accepted segments, and calls native temp-file helper `0x004C17CC` for accepted payloads. The native minimum-size gate is decoded length `>= 0x400`.
3. On successful temp-file creation, the returned path is added to that `TStringList` through the list's `Add` method (slot `+0x3C`).
4. The list is enumerated with Count (`+0x14`) and indexed Strings (`+0x0C`). The path for the current accepted-path index is fetched at `0x004C224B`.
5. That path is passed to `EmbedTextToImage` at `0x004C2186`, then fetched for the same accepted-path index again and passed to `ProcessWords` at `0x004C2259`. The caption-record array returned by `StrToAlign` is passed separately in ECX.

The accepted-path index and original signText source-child index remain distinct. Neither is a signer identity or a Word/Writer field ordinal.

## EmbedTextToImage is a GEAR32PD resolution probe, not the caption renderer

The native routine named `EmbedTextToImage` (`0x004C436C–0x004C4653`) does not use its dynamic-array caption parameter in the decoded body. Instead, it probes and normalizes the image resolution for the same path:

1. Converts the input UnicodeString path to WideString.
2. Calls `GEAR32PD.DLL!IG_load_file` through thunk `0x004AFE88` (IAT `0x00630D34`).
3. Calls `GEAR32PD.DLL!IG_image_resolution_get` through thunk `0x004AFF08` (IAT `0x00630CF4`), receiving the image resolution metadata and a format/unit discriminator.
4. For discriminator values 2 and 4, divides the detected resolution by one of two 80-bit floating-point constants (`0x004C4590` or `0x004C459C`) and converts the result to an integer. It rejects a detected value above `0xE10` and returns zero on invalid/error paths.
5. Calls `GEAR32PD.DLL!IG_image_resolution_set` through thunk `0x004AFF10` (IAT `0x00630CF0`) with a fixed mode value of 3 and the normalized dimensions/resolution values.
6. Deletes the temporary GEAR image handle through `GEAR32PD.DLL!IG_image_delete` (thunk `0x004AFEB8`, IAT `0x00630D1C`).
7. Writes the detected/normalized scalar to the caller's output pointer. `GetCaptionItemFont` passes that scalar as the extra stack argument to `ProcessWords`.

The method name is misleading in this path: the decoded body is an image-resolution probe/normalizer, not the routine that draws caption text. The actual caption layout and drawing work is in `ProcessWords`. The two 80-bit conversion constants are being decoded from raw bytes separately; their numeric values are not assumed here.

## Exact native input loader: TImageEnIO.LoadFromFileAuto

The helper previously left unnamed at `0x00401140` is now cross-identified:

- Its thunk target is IAT `0x0062EDB8`.
- The exact BPL `.idata` package-descriptor walk maps that slot to `rtl230.bpl!@System@@CallDynaInst`.
- The callsite at `0x004C4EFE` has `SI=0xFFEC` (dynamic method ID `-20`), EAX=`TImageEnIO`, and EDX=the WideString path.
- The method's dynamic signature and argument match ImageEn's official declaration: `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean; dynamic`.

This is a dynamic-method crosswalk, not a guess from the routine name. ImageEn documents that `LoadFromFileAuto` determines the file format from the file contents rather than relying on the filename extension ([official ImageEn method reference](https://www.imageen.com/help/index.php?topic=TImageEnIO.LoadFromFileAuto&m=12)). The native code therefore reads the staged file by content, then later writes JPEG output to the same path.

## Native caption text is measured and drawn onto the bitmap

The same `ProcessWords` body contains the actual caption overlay path; it is not merely a format conversion:

- `0x004C51DB–0x004C51E7` initializes per-line/per-position accumulators before traversing the caption records.
- `0x004C5259` calls the native text-layout helper `0x004C49EC` with the selected caption record and width/layout inputs. Its trace shows construction and traversal of `TWrapRecord`, `TLine`, and `TStrPart`-shaped records; the precise field names/geometry contract of every member is not yet fully crosswalked.
- For each text part, `0x004C54B9` calls `GetCaptionItems` (`0x004C2B20`) with the current `TCaptionItem`, direction, and scale. The typed consumer chooses the RTL/LTR font name, style, and size; empty font names default to Tahoma and a zero size defaults to 8.
- The returned font is applied to the bitmap canvas through `TCanvas.SetFont` thunk `0x00404574`.
- Text measurement uses `TCustomCanvas.TextWidth` thunk `0x00404564` and `TCustomCanvas.TextHeight` thunk `0x0040455C` on that same canvas.
- The canvas is obtained from the bitmap through `TBitmap.GetCanvas` thunk `0x00404654`.
- At `0x004C559F`, the code dispatches through the canvas vtable at `+0x90`. The receiver is the `TCanvas` returned by `TBitmap.GetCanvas`; the register/stack argument layout is X in EDX, Y in ECX, and the caption WideString on the stack. This is a high-confidence cross-identification as `TCanvas.TextOut(X, Y, Text)`.
- The same loops branch on `TCaptionItem.Align` at `+0x18` and `VAlign` at `+0x19` to calculate the text placement. The vertical branches distinguish top (4), middle (5), and bottom (6); horizontal branches distinguish right (1), center (2), and left (3).

The text-layout helper `0x004C468C` also classifies individual UTF-16 code units with RTL `CharInSet` thunk `0x00403220` at two callsites. The exact BPL import is `rtl230.bpl!@System@Sysutils@CharInSet`. Its two 32-byte `TSysCharSet` masks at `0x004C49AC` and `0x004C49CC` decode to:
- ASCII letters `A–Z` and `a–z`;
- ASCII letters plus digits `0–9` and space.

Embarcadero defines `TSysCharSet` as a set of `AnsiChar`; the WideChar overload of `CharInSet` still checks membership in that ANSI-character set ([CharInSet reference](https://docwiki.embarcadero.com/Libraries/Alexandria/en/System.SysUtils.CharInSet), [TSysCharSet reference](https://docwiki.embarcadero.com/Libraries/Florence/en/System.SysUtils.TSysCharSet)). Therefore Unicode code points above `U+00FF` cannot be members of either mask. The helper's exact downstream grouping effect on Persian/Arabic captions and contextual shaping is not yet validated with a runtime fixture; do not assume that the native word segmentation is Unicode-category-aware.

This closes another important part of the native pipeline: accepted signData is loaded into a bitmap, the caption metadata is converted into direction-specific font settings, text dimensions are measured, and the caption is drawn onto the bitmap before the JPEG save. The exact wrapping-record geometry and pixel-level parity still require a dedicated crosswalk/runtime fixture; this trace does not justify claiming pixel-identical Linux rendering.

## ProcessWords uses the same path for its JPEG output argument

`ProcessWords` (`0x004C4DBC–0x004C5CDB`) receives:

- EAX: viewer/object argument;
- ECX: `TCaptionItems` caption-record array;
- EDX: current path string;
- stack `[EBP+8]`: scalar returned by `EmbedTextToImage`, used as the DPI/resolution parameter.

At entry, EDX is saved as `[EBP-0x1C]`. The image I/O sequence is:

1. `0x004C4EC5`: constructs `TImageEnIO` through thunk `0x004B02FC`.
2. `0x004C4ED4`: constructs a `TBitmap`.
3. `0x004C4EE2`: calls `TImageEnIO.SetAttachedBitmap` through thunk `0x004B031C`, attaching that bitmap.
4. `0x004C4EF0`: converts the current path string `[EBP-0x1C]` from UnicodeString to WideString through `rtl230.bpl!@System@@WStrFromUStr`.
5. `0x004C4EFE`: calls helper `0x00401140` with the `TImageEnIO` object and converted path. The helper is an RTL dynamic-method dispatcher: thunk `0x00401140` jumps through IAT `0x0062EDB8`, which the exact BPL `.idata` package-descriptor crosswalk resolves to `rtl230.bpl!@System@@CallDynaInst`. Immediately before the call, the native code loads `SI=0xFFEC` (dynamic method ID `-20`), EAX is the `TImageEnIO` instance, and EDX is the WideString path. This matches the official ImageEn declaration `function LoadFromFileAuto(const FileName: WideString): Boolean; dynamic;`. The method analyzes file contents instead of trusting the extension, so the native `.jpg` temp suffix is not required for input format detection.
6. `0x004C5668`: calls `TIOParamsVals.SetDpi` through thunk `0x004B0304`, passing the same scalar received at `[EBP+8]` from the `EmbedTextToImage` result.
7. `0x004C5676`: converts the original path string `[EBP-0x1C]` to WideString again.
8. `0x004C5684`: calls `TImageEnIO.SaveToFileJpeg` through thunk `0x004B030C`, with EAX pointing to the same `TImageEnIO` instance and EDX holding that converted path.

Therefore the native SaveToFileJpeg output filename is exactly the same path string that ProcessWords received from the accepted-path list. The code uses that same path for the JPEG output argument; this establishes path identity, not filesystem overwrite semantics.

## The same TStringList is passed to the later GetXmlFieldInfo/AddPicture invocation

The later `GetCaptionItemFont → GetXmlFieldInfo` call at `0x004C2329` passes the exact local `TStringList` from `[EBP-0x24]` as the callee's `[EBP+0x10]` collection parameter. Stack balance at that call maps the preceding open-array bound/data arguments separately, with the third stack argument being `[EBP-0x24]`.

Inside `GetXmlFieldInfo`, the two native AddPicture loops enumerate that same list:

- Count through slot `+0x14`;
- indexed UnicodeString item through slot `+0x0C`;
- UnicodeString-to-WideString conversion through `WStrFromUStr`;
- `Range.Get_InlineShapes` then `InlineShapes.AddPicture` with the converted path.

This closes the native file-path chain:

`accepted signData segment → native temp path → GetCaptionItemFont TStringList → ProcessWords → TImageEnIO.SaveToFileJpeg(same path) → GetXmlFieldInfo same TStringList → Word InlineShapes.AddPicture`.

## Still unresolved

- Exact `EmbedTextToImage` return-value meaning and how it derives the DPI/resolution scalar.
- Pixel-level parity of ImageEn's JPEG encoder and VCL text rendering when reproduced on Linux.
- Whether the two AddPicture loops execute in mutually exclusive branches or represent distinct insertion passes.
- Which AddPicture InlineShape/Range anchor corresponds to each Writer graphic in a same-document fixture.
- Explicit signer identity and field association. Path order, accepted-path index, XML child index, and image order are not signer identity.

The Linux adapter should continue to preserve raw staged signData bytes separately from any future rasterized JPEG output. This trace establishes the native output path behavior, but it does not authorize destructive in-place replacement of raw staged assets or any Writer graphic mutation. No final Linux package, offline installer, or release is built.
