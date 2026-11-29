# GDI+ import / wrapper / interface-dispatch reconciliation — 2026-11-29

## Why this addendum exists

Run #77 added a better callsite scan and constructor-provenance evidence. A second inspection of both Run #77 artifacts and the earlier GDI+ wrapper artifact exposed a more specific problem: the PE import thunks are now mapped unambiguously, but several TD32 procedure labels/signatures and their native-call bodies do not agree. Consequently, the earlier operation-level Save/SaveAdd narrative must be treated as an ABI/control-flow hypothesis, not a fully closed interface-slot crosswalk.

This is static analysis of `analysis-input/EmwatMethods.bpl1`; it is not a live trace.

## 1. PE thunk mapping (authoritative for the thunk destination)

The import-slot artifact and the actual six-byte `FF 25 <IAT VA>` thunk bytes agree:

| Thunk VA | IAT VA | Imported API |
|---|---:|---|
| `0x00481C5C` | `0x006307DC` | `gdiplus.dll!GdipDisposeImage` |
| `0x00481C64` | `0x006307D8` | `gdiplus.dll!GdipSaveImageToFile` |
| `0x00481C6C` | `0x006307D4` | `gdiplus.dll!GdipSaveImageToStream` |
| `0x00481C74` | `0x006307D0` | `gdiplus.dll!GdipSaveAdd` |
| `0x00481C7C` | `0x006307CC` | `gdiplus.dll!GdipSaveAddImage` |

The PE thunk bytes directly jump through those IAT addresses. The TD32 names at the same VAs are displaced relative to these imports (for example, TD32 labels `0x00481C5C` as SaveImageToFile although its IAT destination is DisposeImage). For this narrow question, the PE import descriptor plus thunk bytes outrank TD32 names.

## 2. Wrapper-body contradictions

The TD32 symbol index labels these bodies as TGPImage Save/SaveAdd overloads, but the native calls do not consistently match the named signature:

| Wrapper VA / TD32 label | Native call in body | PE-resolved API | Status |
|---|---|---|---|
| `0x004908AC` Save(UnicodeString, CodecInfo, EncoderParameters) | `0x00481D14` | `GdipImageRotateFlip` | Signature/body mismatch |
| `0x004908E4` Save(IStream, ImageFormat, EncoderParameters) | `0x00481C64` | `GdipSaveImageToFile` | Needs ABI reconciliation |
| `0x00490950` Save(IStream, CodecInfo, EncoderParameters) | `0x00481C6C` | `GdipSaveImageToStream` | Candidate stream save; parameter identity still needs proof |
| `0x004909B4` Save(UnicodeString, ImageFormat, EncoderParameters) | `0x00481C6C` | `GdipSaveImageToStream` | Signature/body mismatch |
| `0x00490A18` SaveAdd(IGPImage, EncoderParameters) | `0x00481C64` | `GdipSaveImageToFile` | Strong argument-shape mismatch |
| `0x00490A84` SaveAdd(EncoderParameters) | `0x00481C7C` | `GdipSaveAddImage` | Strong argument-shape mismatch |

The `0x00490A18` body converts an image-interface argument via `0x00401320`, obtains native handles, and passes three values (base image, second image-like value, encoder parameters) to the thunk. That shape resembles `GdipSaveAddImage`, not `GdipSaveImageToFile` (whose second argument is a filename). Conversely, the one-parameter TD32 label at `0x00490A84` reaches `GdipSaveAddImage` while its body obtains two interface-derived values plus the base handle. These are not safe to reconcile by merely swapping symbol names.

The interface-table artifact also contains adjustor thunks in table `0x00485B08` leading to both `0x00490A18` and `0x00490A84`; this establishes that both wrappers are represented in a candidate TGPImage-related table, not that either is the method used by the five SeparateImages callsites.

## 3. What the five SeparateImages callsites support

The machine-level argument setup supports these *operation hypotheses*:

| Site | Observed setup | ABI/control-flow interpretation | Confidence boundary |
|---|---|---|---|
| `0x004A0470` / slot `+0x48` | base image, output-path-like value, codec/config object | initial image-save operation candidate | Actual table entry and wrapper target not proven |
| `0x004A04BA` / slot `+0x70` | image plus GUID-like global; return retained as count | frame-count/dimension query candidate | Exact method unresolved |
| `0x004A04F9` / slot `+0x74` | image, GUID-like global, loop index | matches SelectActiveFrame argument shape | Exact slot target not yet tied to a verified live table |
| `0x004A0507` / slot `+0x5C` | base image, next image, encoder-parameter interface | matches SaveAdd(image, encoder-parameters) call shape | Wrapper body at the matching TD32 label contradicts the PE API target |
| `0x004A0568` / slot `+0x58` | base image plus encoder-parameter interface, after encoder value 20 is set | final SaveAdd/Flush candidate | Exact slot target not yet tied to a verified live table |

The earlier document's proposed initial Save → per-page SaveAddImage → final SaveAdd(Flush) ordering remains a useful hypothesis because the calls' argument shapes and loop/finally positions fit it. It is **not** considered proven until the object pointer at each callsite is traced to the actual table and each table slot resolves to a wrapper whose native API and arguments agree.

## 4. Candidate table limitation

Run #77 provides candidate tables at `0x004846C0`, `0x00484B70`, and `0x00485B08`. Their extents and adjustor thunks differ. The table at `0x00485B08` includes entries targeting Save/SaveAdd/SelectActiveFrame wrappers, but its visible contiguous run ends before the highest SeparateImages displacements. The table at `0x00484B70` spans more entries but its adjustor thunks lead to a different set of method bodies. Constructor return adjustment (+0x14) alone does not identify which interface pointer is loaded at `[EBP-0x0C]` and `[EBP-0x10]`.

Do not assign the five callsites to a table by matching only table length, method names, or the `-0x18` adjustor thunk pattern. The next proof must follow the constructor's interface assignment/query path, the exact pointer stored in each local, and the vtable pointer loaded immediately before each indirect call.

## 5. Next extraction targets

1. Trace `0x00401320` and the native-handle/interface conversion helpers used by wrappers `0x00490A18` and `0x00490A84`.
2. Decode the full constructor `0x0048FF60` and all helper calls after the `+0x14` pointer adjustment; identify the concrete interface subobject and the pointer written to each local.
3. Recover raw DWORDs at the candidate interface metadata/table pointer (including the previously noted `0x0062EEA0` candidate) and prove the pointer is actually installed in the constructed object.
4. Resolve the exact code targets for `+0x48/+0x58/+0x5C/+0x70/+0x74` from that verified table, then reconcile each wrapper body against the PE import table and calling convention.
5. Only after those steps, promote the TIFF Save/SaveAdd/Flush sequence from hypothesis to confirmed static call graph. Runtime multipage TIFF output and live Almas acceptance remain separate gates.

## 6. Implementation boundary

No Linux runtime code was changed. The known encoder configuration (LZW compression value 2 and MultiFrame value 18; final value 20 candidate for Flush) is retained as static evidence, not runtime acceptance. Frame count/order, TIFF byte parity, file finalization, and Almas consumption still require a real fixture and live test.
