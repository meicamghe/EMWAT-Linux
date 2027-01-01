# VCL230 TBitmap stream-read boundary — 2026-12-30

## Provenance

- Parent source head: `ac03d698554019f83e202af15815477a4aaf2358`.
- ImageEnIO/VCL workflow run: `52726615313` (all 19 analysis/upload steps succeeded).
- Artifact: `18231217883`.
- Relevant artifact files:
  - `VCL230-graphics-VMT-slots.md`
  - `VCL230-internal-50977328.md`
  - `VCL230-internal-50977A28.md`
  - `VCL230-TBitmap-slot-38-target-50977C98.md`
  - `VCL230-TBitmap-slot-6C-target-50978410.md`

## TBitmap VMT candidate and slot +0x5C

The package-local VMT resolver reports a candidate at `0x5096C698` under the `TBitmap` class-name section:

- class-name pointer field: `0x5096C660`;
- self pointer matches the candidate VMT;
- instance size: `0x44`;
- parent VMT header resolves to `TGraphic`;
- slot `+0x5C` contains `0x50977328`.

This is a strong raw-layout/class-RTTI candidate, but the report labels it an **unverified VMT candidate** because the package does not provide the TD32 method symbols needed to prove source-level method identity. Do not silently upgrade this to a TD32-confirmed VMT or exact method name.

## Slot +0x5C wrapper

At `0x50977328`:

1. EDX is saved as the stream receiver and EAX as the bitmap receiver.
2. It calls the first virtual method on the stream object, consistent with retrieving stream size.
3. It calls `0x50966464`, independently resolved as `TStream.GetPosition`.
4. It subtracts current position from the earlier returned value.
5. It calls `0x50977A28` with bitmap (EAX), stream (EDX), and remaining byte count (ECX).

The caller at `0x50976F28` rewinds the same stream through `0x5096646C = TStream.SetPosition(Int64)` before dispatching bitmap slot `+0x5C`.

## Downstream header validation at 0x50977A28

The disassembly in `VCL230-internal-50977A28.md` shows:

- if the remaining-byte count is zero, it initializes an empty 0x54-byte local record and calls `0x5097734C`;
- otherwise it reads exactly `0x0E` (14) bytes from the stream through `0x509664AC`;
- it compares the first 16-bit word with `0x4D42` (little-endian bytes `BM`);
- on mismatch it calls the VCL error helper `0x50970C28`;
- on match it passes the remaining count minus 14, the original stream, and the 14-byte header to `0x50977474`.

This is strong evidence for a BMP-file-header-consuming bitmap stream reader. The common Delphi semantic candidate is `TBitmap.ReadData(TStream)` / a LoadFromStream implementation path, but the exact published method name is **not** proven by TD32 in this package artifact. The downstream helper `0x50977474` has been added to the next trace run and its behavior remains pending.

## Important format boundary for the signature investigation

The application-side SignData raster path separately calls `TImageEnIO.SaveToFileJpeg(WideString)`. The VCL stream reader above explicitly checks a BMP file signature. Therefore:

- do not assume the JPEG produced by ImageEnIO is passed unchanged into this TBitmap stream reader;
- there must be a format-conversion boundary, a distinct stream source, or another reader path if both observations participate in the same rendering flow;
- the `.jpg` filename suffix alone is not proof of the actual bytes written;
- do not change the Linux decoder or force BMP/JPEG conversion until the exact stream producer and consumer are joined.

## Separate bitmap slot +0x6C path

The `+0x6C` target `0x50978410` and the slot `+0x5C` stream reader remain separate VMT dispatch paths. The current trace does not prove that the slot `+0x6C` resize/state path consumes the same stream or is the operation that invokes the slot `+0x5C` reader on the same receiver. Keep their callframes separate.

## Next bounded probes

A follow-up ImageEnIO workflow commit `131c90fa9c7bcbeb757474a228370ccbaef72769` extends the package-local trace target list to include:

- `0x50976F18`
- `0x50976F28`
- `0x50977328`
- `0x50977474`

The new run was queued when this note was written. Inspect its artifact before assigning semantics to `0x50977474`. Then locate the actual BMP stream producer and test whether the ImageEnIO JPEG path crosses a conversion stage before VCL consumption.

No production renderer/decoder change, package, installer, merge, or Release is made by this trace.
