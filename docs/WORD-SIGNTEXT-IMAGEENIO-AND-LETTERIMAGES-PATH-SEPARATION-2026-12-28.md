# Native signText ImageEnIO and letterImages path separation (2026-12-28)

## Scope and evidence

This note records the successful static trace artifact from workflow run 52263789110
(artifact `emwat-signData-imageenio-helper-crosswalk`, head
`adc4862cbbeea9a3d884a638b473cf1b5aee727c`). It distinguishes the signText
caption rasterization path from the independent letterImages file-generation path.
It does not claim Linux rasterization parity or a Writer anchor crosswalk.

## signText / ProcessWords ImageEnIO path

The TD32-bounded `ProcessWords` procedure is `0x004C4DBC–0x004C57D4`.
Its callsites establish the following concrete ImageEnIO operations:

- `0x004C4EC5 → 0x004B02FC`: the thunk resolves through IAT `0x00630ED0`
  to `PKIECtrl23.bpl!TImageEnIO.Create(TComponent)`. The caller obtains the
  instance and stores it at `[EBP-0x50]`.
- `0x004C4EE2 → 0x004B031C`: the thunk resolves through IAT `0x00630EC0`
  to `TImageEnIO.SetAttachedBitmap(TBitmap)`. The receiver is the instance
  at `[EBP-0x50]`; the bitmap argument is prepared by the preceding
  `0x00404614` call and held at `[EBP-0x28]`.
- `0x004C5668 → 0x004B0304`: the thunk resolves through IAT `0x00630ECC`
  to `TIOParamsVals.SetDpi(Integer)`. The receiver is the ImageEnIO
  `IOParams` object reached through `[EBP-0x50]+0x1E4`; the DPI value is
  supplied from `[EBP+8]` (the ProcessWords parameter).
- `0x004C5684 → 0x004B030C`: the thunk resolves through IAT `0x00630EC8`
  to `TImageEnIO.SaveToFileJpeg(WideString)`. The receiver is
  `[EBP-0x50]`; the destination path is the WideString at `[EBP-0xE4]`,
  prepared immediately before the call.

The procedure also invokes the Delphi dynamic-method dispatcher at
`0x004C4F02` with `SI=-20` and a string/path argument. This note does not
assign a method name to that dynamic dispatch: the exact class VMT/dynamic
method mapping is not part of this artifact's proof.

Consequently, native ImageEnIO JPEG output is directly established. This is
stronger than inferring JPEG from a temporary filename suffix. It still does
not prove which individual decoded signData segment becomes which Writer
graphic, nor does it provide a Linux ImageEnIO-equivalent rasterizer.

## Independent letterImages file-generation path

The distinct `letterImages` path calls `CreateImageFile` at
`0x004A0C96`. Its helper `0x004A0A68–0x004A0BA7` is named
`Createtiff.PrintWordDoc` in TD32 and performs these operations:

- creates a stream using the VCL file-stream constructor with mode `0xFF00`;
- obtains the supplied UnicodeString's byte length and buffer;
- writes that buffer through the stream vtable at `+0x10`;
- closes/releases the stream on normal and exception paths.

This helper is a raw string-buffer-to-file write. It is not the ImageEnIO
`SaveToFileJpeg` call and does not, by itself, establish TIFF or JPEG encoding.
The two data paths must remain separate in the Linux bridge.

## Implementation boundary

- Keep `signData` decoding/staging separate from `letterImages` extraction.
- Do not interpret the `.jpg` staging suffix as proof of JPEG bytes.
- Native ImageEnIO confirms the Windows caption output is JPEG, but Linux still
  needs a validated rasterization implementation and same-document fixture
  evidence for segment → Word Range/InlineShape → Writer graphic anchor.
- Keep production Writer graphic mutation fail-closed until that crosswalk is
  demonstrated. Do not infer signer identity from ordering, indices, sizes,
  or technical twin labels.

## 2026-12-28 consumer-path follow-up

The later `GetXmlFieldInfo` and `SeparteImages` traces add a candidate consumer for the independent `letterImages` path:

- `SeparteImages` (`0x004A0148`) builds a temporary path list from the `letterImages` input, then constructs a per-image XML field collection. It calls `CreateImageFile` for intermediate payload files and also uses the separate `CreateTiff.TiffOut` / GAM virtual-printer worker path with `.tif` output; the LoadDocument field loop compares MIME against `image/tif`.
- `LoadDocument` passes the returned XML image-field collection to the root XML document interface at `+0x68`.
- On the no-signData branch, `GetCaptionItemFont` calls `GetXmlFieldInfo` (`0x004BCA88`) using a TStrings-like filename list and an XML field interface. This is consistent with the collection produced by `SeparteImages` being consumed for Word picture insertion.

The exact collection → viewer virtual slot `+0x38` → `GetXmlFieldInfo` filename-list join remains pending the current VMT crosswalk. Treat this as a candidate letterImages-to-AddPicture path, not a fully closed mapping. The `.jpg` intermediate suffix is not proof of JPEG encoding; the final letterImages field path is associated with TIFF/`image/tif` and must remain distinct from the signText ImageEnIO JPEG path.

The signText path also has a narrowed source-pixel boundary: `ProcessWords` calls `0x00404614`, whose thunk resolves through IAT `0x0062FAA0` to `vcl230.bpl!TBitmap.Create`, attaches that TBitmap to ImageEnIO, and draws caption text. No direct `TBitmap.LoadFromFile/LoadFromStream` or `TImageEnIO.LoadFromFile` call is identified in its direct call graph. The exact bitmap/canvas helper semantics are still under VMT review; do not assume the caption JPEG contains the original signer bitmap.


## Correction — native source image is loaded before caption rendering (2026-12-28)

The later exact dynamic-method crosswalk in `WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md` supersedes any earlier statement in this document that the staged file is not loaded by `ProcessWords`. At `0x004C4EFE`, the code dispatches dynamic method ID `-20` on the `TImageEnIO` instance with the current path as a WideString. The RTL dispatcher thunk resolves to `@System@@CallDynaInst`; the ImageEn dynamic-method signature crosswalk identifies this call as `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean`. It occurs after `TBitmap.Create` and `TImageEnIO.SetAttachedBitmap(TBitmap)`, and before caption drawing and `SaveToFileJpeg`. Therefore the source file at the accepted signData path is loaded into the attached bitmap before the caption overlay; the output JPEG is then saved to that same path. The earlier conclusion that the bitmap was merely a fresh caption canvas with unresolved source pixels is withdrawn.

This correction establishes the native input-load stage, not Linux ImageEnIO parity, pixel-identical rendering, signer identity, or the accepted-path occurrence → Word InlineShape → Writer graphic-anchor mapping. Production Writer mutation remains fail-closed.


## 2026-12-29 exact-head recheck of the independent letterImages writer

The ImageEnIO helper crosswalk run `52525992353` completed successfully on code head `c2c235695de4d5bc7669056288d6cc96d3b96050` and emitted artifact `18145409209`. Its TD32 procedure dump independently rechecks `CreateImageFile` (`0x004A0BA8–0x004A0E87`) and `Createtiff.PrintWordDoc` (`0x004A0A68–0x004A0BA7`): the latter constructs a VCL file stream with mode `0xFF00`, obtains the input UnicodeString length and data pointer, writes the bytes through the stream's virtual `+0x10` method, and releases the stream on normal and exception paths. This confirms the helper is a raw UnicodeString-buffer file writer, not an ImageEnIO encoder. The caller prepares a separate `.jpg`-suffixed intermediate path, but the suffix does not encode or validate the payload format. Keep this path separate from `signData → LoadFromFileAuto → ProcessWords → SaveToFileJpeg`. This is a static native-code trace, not a Linux runtime test or evidence that the two paths share payloads.
