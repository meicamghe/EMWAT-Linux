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
5. `0x004C4EFE`: calls helper `0x00401140` with the `TImageEnIO` object and converted path. The exact method/loader contract behind this helper is still unresolved; do not rename it to LoadFromFileAuto without proof.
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

- Exact helper contract at `0x00401140` (input image load/decode method and any flags).
- Exact `EmbedTextToImage` return-value meaning and how it derives the DPI/resolution scalar.
- Whether the two AddPicture loops execute in mutually exclusive branches or represent distinct insertion passes.
- Which AddPicture InlineShape/Range anchor corresponds to each Writer graphic in a same-document fixture.
- Explicit signer identity and field association. Path order, accepted-path index, XML child index, and image order are not signer identity.

The Linux adapter should continue to preserve raw staged signData bytes separately from any future rasterized JPEG output. This trace establishes the native output path behavior, but it does not authorize destructive in-place replacement of raw staged assets or any Writer graphic mutation. No final Linux package, offline installer, or release is built.
