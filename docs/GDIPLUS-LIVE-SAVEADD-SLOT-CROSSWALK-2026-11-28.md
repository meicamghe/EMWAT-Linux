# GDI+ live Save/SaveAdd slot crosswalk — 2026-11-28

## Result

The functional multipage TIFF sequence in `TCreateTiff.SeparteImages` can now be mapped to the real GDI+ APIs with high confidence by combining the PE import table, direct wrapper callsites, call arguments, and the post-loop control flow. This closes the functional Save/SaveAdd cycle; the raw Delphi RTTI/interface metadata is still not a flat VMT pointer array.

## Confirmed import thunks

| Thunk VA | PE import target |
|---|---|
| `0x00481C64` | `GdipSaveImageToFile` |
| `0x00481C6C` | `GdipSaveImageToStream` |
| `0x00481C74` | `GdipSaveAdd` |
| `0x00481C7C` | `GdipSaveAddImage` |

The PE import parser and GNU `objdump -p` agree on these IAT targets. TD32 procedure labels on the wrappers are stale/shifted in multiple places and must not override the import target or actual argument shape.

Direct wrapper callsites in artifact `15254911990`:
- `0x00490923` and `0x00490A57` call `GdipSaveImageToFile`.
- `0x0049098A` and `0x004909EE` call `GdipSaveImageToStream`.
- `0x00490ABF` calls `GdipSaveAddImage` with base image, next image, and encoder parameters.
- `0x00490AFE` calls `GdipSaveAdd` with the base image and encoder parameters.

## Live `SeparteImages` interface dispatch

At `0x004A0148`, `SeparteImages` dispatches through the `TGPImage` interface:

| Interface slot | Call-site shape | Resolved operation |
|---|---|---|
| `+0x48` at `0x004A0470` | Base image + output filename/codec configuration + encoder parameters | Initial `GdipSaveImageToFile` save; creates the multipage TIFF and writes the first frame |
| `+0x5C` at `0x004A0507` | Base image + next page image + encoder parameters, inside the page loop | `GdipSaveAddImage`; appends each subsequent frame |
| `+0x58` at `0x004A0568` | Base image + encoder parameters only, after the page loop | `GdipSaveAdd`; final `EncoderValueFlush` operation |

The argument count and register/stack shape distinguish the two SaveAdd forms. The `+0x5C` call is inside the per-page loop and passes the current page image. The `+0x58` call is after the loop, passes no new image, and follows the encoder-parameter update with value `20` (`EncoderValueFlush`).

The encoder configuration remains `EncoderCompression=2` (LZW) and `EncoderSaveFlag=18` (MultiFrame). The first frame is included by the initial Save; the first loop iteration is deliberately skipped for SaveAddImage, then subsequent pages are appended. The final SaveAdd(Flush) is issued after the loop.

## VMT/RTTI correction

`0x00484728` is the class-reference/global slot used by the constructor path; it contains the class metadata pointer `0x00484780`. The `TGPImage` interface metadata begins at `0x0047DD2C`, with related interface RTTI around `0x0047DD84`. These are Delphi class/interface metadata records, not a directly usable flat table of method implementation pointers. The functional interface slots above are resolved from their call-site ABI and control-flow role; do not claim that the raw dword dump alone is the live VMT.

## Acceptance boundary

No runtime multipage TIFF was generated in this run. A real output fixture is still required to validate frame count/order, LZW encoding, final stream/file close, and Almas acceptance before changing Linux output code.

## Run 31 — raw RTTI boundary and functional dispatch status

The class metadata dump confirms that the pointer stored in the `TGPImage` class slot leads into Delphi interface/type metadata. The bounded range at `0x0047DD84` contains interface RTTI fields and names such as `NativeHandle` / `TGdiPlusBase`; it is not a flat array of implementation pointers. The functional `SeparteImages` interface slots therefore remain mapped from call-site ABI, the matching wrapper bodies, the independently verified PE import targets, and their loop/finalization positions—not from treating raw metadata DWORDs as code pointers.

The operation-level mapping is complete enough to describe the Save/SaveAdd lifecycle, but the raw interface VTable pointer table itself is **not** fully reconstructed from the available artifacts. The pointer to the interface metadata (`0x0047DD2C`) and the RTTI candidate range (`0x0047DD84`) are known; the raw method table contents needed to map every interface slot directly to a code VA are not present in the downloaded artifact. No Linux TIFF behavior should be changed on the basis of a guessed raw table.


## Run 33 — interface VTable base candidates

The class/interface metadata provides a narrower raw-table dump target:

- TGPImage class slot: 0x00484728 + 0x28 -> interface-table metadata at 0x0047DD2C.
- The associated interface RTTI candidate begins at 0x0047DD84. Its +0x58 DWORD is 0x0062EEA0, a candidate base pointer for the TGPImage interface method table.
- TGPEncoderParameters class slot: 0x00483F4C + 0x28 -> 0x0062EE88, a separate interface-table candidate. The two candidate bases differ by 0x18 bytes; this is consistent with nearby interface tables but is not proof of their exact extent or layout.

If 0x0062EEA0 is the TGPImage interface VTable base, the observed call slots address these DWORD locations:

| Interface slot | Candidate table address |
|---:|---:|
| +0x48 | 0x0062EEE8 |
| +0x58 | 0x0062EEF8 |
| +0x5C | 0x0062EEFC |
| +0x70 | 0x0062EF10 |
| +0x74 | 0x0062EF14 |

These are calculated addresses only; the pointer values stored there were not included in the artifact and must not be guessed. A raw dump of 0x0062EE88–0x0062EF18 from the original PE would confirm or reject the candidate and expose the actual method pointers. The operation-level Save/SaveAdd mapping remains valid independently of this raw-table gap.


## Raw table extraction command

A standard-library-only dumper is available at scripts/dump_pe_va_ranges.py. It maps VAs through PE section headers and prints raw DWORDs plus nearby ANSI/UTF-16LE strings. To inspect the candidate interface tables and the worker/XML helper addresses in one pass:

    python3 scripts/dump_pe_va_ranges.py analysis-input/EmwatMethods.bpl1

Synthetic PE tests were added but have not yet been run. The raw TGPImage pointer values remain unverified until this command is executed against the original BPL.


## Run 37 — VMT tooling coverage gap

Review of `tools/resolve_delphi_vmt_slots.py` found that its hard-coded `TARGET_CLASSES` includes the image/scanner classes but omits both `TGPImage` and `TGPEncoderParameters`. Therefore the current `image-ui-and-vmt` workflow step cannot emit a direct VMT candidate/slot listing for these two GDI+ classes, even though it is named as an image/VMT lane. The class metadata and candidate interface pointer evidence in this document remain useful, but this specific automated pass does not close the GDI+ VMT.

The next local extraction command should include the class metadata and the candidate interface pointer region in one pass:

    python3 scripts/dump_pe_va_ranges.py analysis-input/EmwatMethods.bpl1 --range 0x00484700:0x300 --range 0x0047DD2C:0xA0 --range 0x0062EE88:0x90

This exposes the candidate VMT/class records around `0x00484728`, the interface metadata, and the candidate pointer region. The actual pointer values must be checked against executable PE sections and TD32 procedure boundaries before assigning method names. No code/workflow change was made here because changing `tools/**` would trigger another push workflow.


## Correction — 2026-11-29 import/wrapper audit

The operation-level Save/SaveAdd/Flush sequence described above is retained as an ABI/control-flow hypothesis, but the slot-to-wrapper mapping is not fully closed. A direct comparison of the raw PE thunk bytes, PE import descriptors, TD32 procedure labels, and wrapper bodies found disagreements. In particular, `0x00490A18` is labelled SaveAdd(image, encoder parameters) but calls `0x00481C64`, whose actual IAT target is `GdipSaveImageToFile`; the three native arguments appear image/image/encoder-parameters shaped, not image/filename/encoder-parameters. The exact five callsite-to-interface-table mapping remains open. See `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`; this correction supersedes the earlier “functional cycle complete” phrasing.

## Correction — TIFF slot ownership (2026-11-29)

The earlier “candidate table ownership unresolved” wording is superseded. The TGPImage VMT at `0x00484780` references interface table `0x00484704`; its entry specifies vtable `0x00484678` and interface subobject offset `0x14`. This matches the `+0x14` pointer adjustment in both SeparateImages constructor paths and the `-0x14` adjustor thunks. From this verified vtable: `+0x48` → `0x00490A18` Save(filename, image format, encoder parameters) → GdipSaveImageToFile; `+0x5C` → `0x00490A84` SaveAdd(image, encoder parameters) → GdipSaveAddImage; `+0x58` → `0x00490AE8` SaveAdd(encoder parameters) → GdipSaveAdd. The +0x70 and +0x74 cells are at `0x004846E8` and `0x004846EC`; their thunk targets are the last two narrow static-analysis tasks. The exact EAT-based wrapper map and evidence are in `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`.


## 2026-11-29 — Full TGPImage TIFF dispatch closure

The final parallel artifact resolves all five SeparateImages indirect slots through the verified TGPImage interface vtable at `0x00484678`:

- `+0x48` → `TGPImage.Save(UnicodeString, IGPImageFormat, IGPEncoderParameters)` → `GdipSaveImageToFile`.
- `+0x70` → `TGPImage.GetFrameCount(GUID)` → `GdipImageGetFrameCount` (wrapper `0x0049021C`, thunk `0x00481D04`, IAT `0x00630788`).
- `+0x74` → `TGPImage.SelectActiveFrame(GUID, UINT)` → `GdipImageSelectActiveFrame` (wrapper `0x00490B28`, thunk `0x00481D0C`, IAT `0x00630784`).
- `+0x5C` → `TGPImage.SaveAdd(IGPImage, IGPEncoderParameters)` → `GdipSaveAddImage`.
- `+0x58` → `TGPImage.SaveAdd(IGPEncoderParameters)` → `GdipSaveAdd`.

Constructor provenance is also closed: `0x0048FF60` converts the UnicodeString path with `rtl230.bpl!@System@@UStrToPWChar`; the false embedded-color-management flag at both SeparateImages constructor sites selects `GdipLoadImageFromFile` (not the ICM variant); the object is converted to its interface subobject with offset `0x14`; `IntfCopy` and `IntfClear` manage the interface locals. The VMT interface entry's vtable pointer and offset match this exactly.

This establishes the static native sequence: **Save(MultiFrame) → GetFrameCount → SelectActiveFrame → SaveAddImage(FrameDimensionPage) for each additional frame → SaveAdd(Flush)**. Encoder GUID/value semantics and runtime file/Almas acceptance remain separate gates. No Linux runtime implementation was changed from static evidence.

Analysis workflow run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/46226716628
Detailed evidence: `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`.



## Run 31 — TIFF codec and worker completion closure (2026-11-29)

The GDI+ TIFF path is now fully resolved at the static level. TGPImageFormat.GetTiff (0x0048ED8C) returns the TIFF codec cache interface at 0x0062B338; InitializeCodecs (0x0048EDA8) populates the BMP/JPEG/GIF/TIFF/PNG cache from the native codec FormatId GUIDs. The TIFF ImageFormat GUID is B96B3CB1-0728-11D3-9D7B-0000F81EF32E.

Encoder GUID/value map:
- EncoderSaveFlag GUID 292266FC-AC40-47BF-8CFC-A85B89A655DE: 18=MultiFrame, 23=FrameDimensionPage, 20=Flush.
- EncoderCompression GUID E09D739D-CCD4-44EE-8EBA-3FBF8BE4FC58: value 2=LZW.
- FrameDimensionPage GUID 7462DC86-6180-4C7E-8E3F-EE7333A7A483.

The complete SeparateImages dispatch is Save(filename/TIFF codec) → GetFrameCount → SelectActiveFrame → SaveAddImage per additional page → SaveAdd(Flush). This closes the static GDI+ interface/VMT/API and encoder semantics. Runtime TIFF output, Windows/Linux parity, and live Almas acceptance remain open.

The Word print worker's JobFinishes.GAM sentinel is a separate stage: FileExists polling every 10 ms, deadline 30 seconds + 2 seconds per page, then Windows-only taskkill/Spooler recovery. The sentinel producer is not in this BPL. The .tif output suffix is separate; do not conflate it with JobFinishes.GAM. Linux should use a scoped per-job CUPS/IPP completion signal rather than global spooler recovery.

Evidence: workflow run 46227178460; full crosswalk in docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md.
