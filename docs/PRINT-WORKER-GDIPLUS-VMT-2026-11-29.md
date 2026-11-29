# Print Worker / GDI+ VMT follow-up — 2026-11-29

## Scope and evidence

Source artifact: `emwat-closure-next-print-worker.zip`, produced by Run #77 (workflow run `46189425303`). This is static PE/TD32 analysis of `analysis-input/EmwatMethods.bpl1`; it is not a runtime trace.

## Confirmed SeparateImages indirect-call sites

The scanner found five indirect calls in `TCreateTiff.SeparateImages` (procedure begins at `0x004A0148`):

| VA | Operand | Immediate context |
|---|---|---|
| `0x004A0470` | `[ebx+0x48]` | after image/frame field setup; followed by a call through another object at `+0x1C` |
| `0x004A04BA` | `[ecx+0x70]` | return value saved in EBX |
| `0x004A04F9` | `[edi+0x74]` | passes ESI as an argument |
| `0x004A0507` | `[edi+0x5C]` | occurs in the frame loop; ESI is incremented immediately after |
| `0x004A0568` | `[ecx+0x58]` | occurs after a prior `+0x20` call and before subsequent property/configuration calls |

These offsets are call-site displacements, not method names. They must not be equated with GDI+ Save/SaveAdd APIs without proving the dynamic object's interface pointer and table ownership.

## GDI+ wrapper identities and native calls

TD32 symbols identify the following wrapper bodies:

- `0x004908AC`: `TGPImage.Save(UnicodeString, IGPImageCodecInfo, IGPEncoderParameters)`
- `0x004908E4`: `TGPImage.Save(IStream, IGPImageFormat, IGPEncoderParameters)`
- `0x00490950`: `TGPImage.Save(IStream, IGPImageCodecInfo, IGPEncoderParameters)`
- `0x004909B4`: `TGPImage.Save(UnicodeString, IGPImageFormat, IGPEncoderParameters)`
- `0x00490A18`: `TGPImage.SaveAdd(IGPImage, IGPEncoderParameters)`
- `0x00490A84`: `TGPImage.SaveAdd(IGPEncoderParameters)`
- `0x00490AE8`: `TGPImage.SelectActiveFrame(GUID, UINT)`

The wrapper bodies show native calls at these addresses:

| Wrapper | Native call target |
|---|---|
| `0x004908AC` | `0x00481D14` |
| `0x004908E4` | `0x00481C64` |
| `0x00490950` | `0x00481C6C` |
| `0x004909B4` | `0x00481C6C` |
| `0x00490A18` | `0x00481C64` |
| `0x00490A84` | `0x00481C7C` |
| `0x00490AE8` | `0x00481C74` |

The earlier IAT crosswalk labels `0x00481C64`, `0x00481C6C`, `0x00481C74`, and `0x00481C7C` as GDI+ SaveImageToFile, SaveImageToStream, SaveAdd, and SaveAddImage respectively. There is an apparent semantic mismatch between some Delphi wrapper symbols/signatures and those native-call labels (notably `0x00490A18` calling `0x00481C64`). Do not silently normalize this discrepancy: revalidate the import thunks/IAT slots and calling conventions before treating the crosswalk as final.

## Interface-table interpretation

The artifact contains three candidate method tables:

- `0x004846C0`: 17 contiguous entries at 4-byte intervals, followed by interface metadata.
- `0x00484B70`: 29 contiguous entries, with many adjustor thunks of the form `add eax,-0x18; jmp <TGPImage method>`.
- `0x00485B08`: 22 contiguous entries, also using `-0x18` adjustor thunks.

The `0x00484B70` entries include thunks leading to Save/SaveAdd/SelectActiveFrame overloads, among other TGPImage methods. This supports a TGPImage-related interface-table interpretation, but it does not yet prove which of the three tables is installed in each live object at the five SeparateImages call sites. Table ownership and interface subobject offset must be established from constructor writes and object-pointer provenance.

## Current conclusion

- Confirmed: five SeparateImages indirect-call sites and their exact displacements.
- Confirmed: Delphi wrapper symbols for the Save, SaveAdd, and SelectActiveFrame overloads.
- Confirmed: each wrapper's native call target as listed above.
- Not yet proven: callsite-to-table ownership, mapping of the five SeparateImages slots to specific wrapper methods, runtime ordering of initial Save / subsequent SaveAdd / finalization, TIFF frame order, and encoder parameter values.
- No Linux runtime behavior should be changed from this static evidence alone.

## Next reverse-engineering steps

1. Trace constructor `0x0048FF60` and interface-query/assignment helpers to identify which interface table is stored in each SeparateImages local.
2. Decode the full adjustor-thunk sequences around `0x004849A9` and `0x00485979`, not only the initial entries, and map each method-table index to its target symbol.
3. Reconcile native-call target addresses `0x00481C64/6C/74/7C` with the actual IAT slots and imported DLL names; preserve any symbol/import mismatch as an explicit finding.
4. Recover the encoder parameter structures passed to the wrappers and the control-flow path around the first/last frame.
5. Only then assert Save → SaveAdd → finalization order; retain live Almas and Windows-vs-Linux output comparison as separate acceptance gates.


## Constructor/object provenance clue (additional pass)

In `TCreateTiff.SeparateImages`, the local at `[EBP-0x0C]` is initialized at `0x004A03DE–0x004A03F4`:

- `EAX = 0x00484728` (class/interface metadata reference used by the TGPImage constructor path)
- `call 0x0048FF60` (TD32 symbol: `TGPImage@$bctr`)
- returned EAX is moved to EDX and adjusted with `sub edx,-0x14` (i.e. add `0x14`)
- adjusted pointer is stored through `0x00401428` into the local at `[EBP-0x0C]`.

A second construction path begins at `0x004A040E` and uses the same constructor/class reference for the local at `[EBP-0x10]`. This is useful object-provenance evidence, but it does not by itself identify the installed method table: the candidate table windows contain differing thunk-adjustment values and lengths, and the observed `+0x48/+0x58/+0x5C/+0x70/+0x74` calls still need a consistent interface-subobject/table explanation. Keep the table-to-object mapping unresolved until the constructor's complete interface-query/assignment behavior and the pointed-to vtable are reconciled.


## Import/wrapper reconciliation correction — 2026-11-29

A follow-up comparison of Run #77 and the earlier GDI+ artifact resolves the PE thunk destinations but exposes wrapper ABI contradictions. The actual mapping is `481C5C=GdipDisposeImage`, `481C64=GdipSaveImageToFile`, `481C6C=GdipSaveImageToStream`, `481C74=GdipSaveAdd`, `481C7C=GdipSaveAddImage`. Some TD32 names and wrapper bodies disagree; in particular the TD32-labelled `TGPImage.SaveAdd(IGPImage, IGPEncoderParameters)` body at `0x00490A18` reaches `GdipSaveImageToFile` despite an image/image/encoder-parameter argument shape. The five SeparateImages sites now have ABI-level operation hypotheses (initial save, frame query, SelectActiveFrame, SaveAdd(image), final Flush), but the installed table and wrapper/API agreement are not proven. The complete audit is `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`. No runtime change.

## Correction — PE export and interface-table resolution (2026-11-29)

The earlier mismatch warning is superseded. PE export-directory parsing proves `0x0064AF00` is inside the PE Export Address Table (EAT), not an IGPImage VMT. The EAT provides the correct wrapper names; TD32 procedure labels were misaligned. Wrapper bodies and native API destinations are consistent: `0x00490A18` is Save(UnicodeString, IGPImageFormat, IGPEncoderParameters) → GdipSaveImageToFile; `0x00490A84` is SaveAdd(IGPImage, IGPEncoderParameters) → GdipSaveAddImage; `0x00490AE8` is SaveAdd(IGPEncoderParameters) → GdipSaveAdd. The verified TGPImage VMT at `0x00484780` points to interface table `0x00484704`; its entry gives vtable `0x00484678` and interface offset `0x14`, matching the constructor adjustment in SeparateImages. The five slot cells are `+0x48=0x004846C0`, `+0x70=0x004846E8`, `+0x74=0x004846EC`, `+0x5C=0x004846D4`, and `+0x58=0x004846D0`. Three Save-related slots now map to exact wrappers and GDI+ imports; +0x70/+0x74 thunk targets are being directly confirmed. Full corrected crosswalk: `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`. No runtime change.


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

## 2026-11-29 — Printer queue API boundary

The analyzed BPL imports Winspool EnumPrintersA/W, OpenPrinterA/W, GetPrinterA, EnumJobsW and ClosePrinter for printer/job inspection. No StartDocPrinter, WritePrinter or SetPrinter import was found. The BPL configures GAM driver INI and inspects queue state; no job-submission path is proven in this module. THidePrintingThread consumes JobFinishes.GAM (stale removal, 10 ms polling, 30 s + 2 s/page); producer remains external/unproven.

## 2026-11-29 — GAM installer discovery boundary

`InstallZanPrinter` (0x0047CC6C) only probes GetPrinterName and returns 0 when present or 2 when absent. `GetZanInstallDir` (0x0047CC94), called by TCreateTiff.SeparteImages after a missing printer check, examines registry/install state, waits up to 300×100 ms for the printer to register, and invokes SetPrinterForTiffout after success. Its fallback installer launch uses helper 0x0040275C; command strings/verb are not yet decoded. This does not identify the JobFinishes.GAM producer.

