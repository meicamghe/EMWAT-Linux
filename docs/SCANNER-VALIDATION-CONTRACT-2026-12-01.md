# Native scanner validation contract — 2026-12-01

Status: documents the current SANE backend boundary and the remaining parity gates. No physical scanner test is claimed.

## Implemented native contract

The current native interface separates device discovery, capability inspection, and a single-frame acquisition operation:

- ScannerDevice: SANE device ID, vendor, model and type.
- ScannerCapabilities: discovered modes, sources, resolution range and discrete resolutions where the backend exposes them.
- ScanOptions: optional DPI, mode and source.
- ScannerBackend: list_devices(), get_capabilities(), and scan_one().
- SaneScannerBackend: SANE-backed implementation with a per-operation SANE session and serialized access.

The implementation validates option availability before setting values, rejects invalid DPI, bounds capability enumeration, accepts the supported 8-bit Gray/RGB frame forms, checks dimensions/stride/byte-count limits (1 GiB maximum), and cancels/cleans up on acquisition failure. It also rejects a SANE frame whose `last_frame` flag is false: returning only the first plane/frame would silently truncate a multi-frame scan while claiming a complete page. The rejection is factored into `require_single_scan_frame(bool)` and directly covered by the hardware-independent native contract test.

The generic native unit test uses a fake backend. It verifies the interface shape, device enumeration, capabilities, one-frame result, and propagated failures. It does not exercise SANE hardware or a real vendor backend.

## Windows behavior that must not be guessed

The reverse-engineered Windows scanner paths use ImageGear and separate preview/editor orchestration. Raw integer arguments passed to IG_scan_pages have not been mapped to feeder, duplex, color, or source semantics. Do not map SANE values to those integers by name or numeric similarity.

The recovered design keeps discovery, acquisition, page delivery, image/page storage, preview/editor, and export as separate services. The current scan_one API is a deliberately narrower first slice.

## Validation matrix

| Layer | Test | Evidence required |
|---|---|---|
| Build | Native build with SANE headers/library | compiler and linker success on supported distro |
| Fake backend | discovery/capability/single-frame/failure | existing native unit test |
| No-device host | empty device list and clean error paths | run on host without attached scanner |
| Flatbed hardware | Gray and RGB at multiple DPIs | model/backend IDs, effective options, dimensions and output checksums |
| Source selection | supported source options | capability listing and successful selected-source scan |
| ADF | multi-page feeder acquisition | explicit multi-frame API and page ordering evidence |
| Duplex | front/back ordering and failure behavior | physical duplex device test; no assumption from option names |
| Cancellation | cancel during blocking acquisition | UI-to-backend cancellation contract and resource cleanup |
| Partial failure | failure after one or more pages | partial result semantics and no silent page loss |
| Image handoff | scanned page into image document/editor | real integration test with pixel and metadata checks |
| Export | single- and multi-page save/reopen | page count, dimensions, color model and DPI round trip |

## Next engineering steps

1. Keep the existing single-frame API stable while adding an explicit acquisition-session abstraction for page events and cancellation.
2. Model multi-frame results as an ordered sequence with explicit complete, cancelled, and failed terminal states.
3. Ensure a partial ADF result is not silently reported as a complete scan.
4. Add fake-session tests for start, page delivery, cancellation, terminal failure and cleanup before adding hardware-dependent code.
5. Add optional hardware tests only when a scanner is available; record exact SANE backend/device identity and effective options.
6. Do not advertise ADF, duplex, multi-page, interactive cancellation, or universal scanner compatibility until the corresponding matrix rows pass.

## Current non-claims

- No physical scanner model has been validated in this work.
- ADF and duplex are not implemented as a proven parity feature. A multi-frame SANE sequence is now rejected by `scan_one()` rather than silently returning its first frame.
- The current fake-backend test is not a SANE integration test.
- The one-frame API is not a replacement for the complete ImageGear preview/editor workflow.


## Fixed-point resolution hardening — 2026-12-01

The SANE_TYPE_FIXED resolution path no longer applies SANE_FIX directly to an arbitrary finite DPI value. It now converts through a checked signed 16.16 helper, rejects non-finite/non-positive/out-of-range values before rounding, and verifies the rounded integer remains representable. Hardware-independent native tests cover 300 DPI, the maximum signed 16.16 value, zero, infinity, NaN and 32768 DPI. The CMake file already registers `tests/test_scanner.cpp` as the `scanner_backend_contract` CTest target. These code/test changes have not been compiled or executed in this session; no physical scanner behavior is claimed.


## SANE option ordering — 2026-12-01

The scan configuration sequence now applies mode and source before the requested resolution. SANE backends may reload option descriptors or reset dependent values after mode/source changes; setting DPI first could therefore be silently overridden by a later option change. The backend now sets mode, then source, then resolution, and reads back the effective DPI after configuration. This ordering is a defensive implementation decision; a vendor-device matrix is still required to prove behavior across physical scanners. No hardware validation is claimed.


## String-option truncation guard — 2026-12-01

Before copying SANE `mode` or `source` strings into the backend-provided option buffer, the adapter now rejects empty values, embedded NUL bytes, and values that cannot fit with a terminating NUL. This prevents a caller-supplied value such as an embedded-NUL string from being silently interpreted by the C API as a different, truncated option. A hardware-independent helper contract and native test cases cover exact-fit, too-small, empty, zero-sized, and embedded-NUL inputs. These tests have been added but not compiled or executed in this session.


## Scanner device-ID C-string validation — 2026-12-01

SANE's `sane_open` accepts a NUL-terminated device name. A caller-provided C++ string containing an embedded NUL would otherwise be truncated by `c_str()`, potentially opening a different device than the full identifier represented. Added a shared hardware-independent validator that rejects empty and embedded-NUL device IDs before session initialization/open, with a second defensive check at the SANE handle boundary. Native unit cases cover a normal ID, an empty ID, and an embedded-NUL ID. Tests have been added but not compiled or executed.


## Scan cancellation lifetime guard — 2026-12-01

After a successful `sane_start`, a scope guard now owns the active scan lifetime. Any exception before the SANE end-of-frame status—including parameter-read failures, unsupported frame formats, invalid dimensions, allocation failures, malformed read lengths, device read errors, and rejected multi-frame scans—causes `sane_cancel` before the handle is closed. The guard is marked complete only after `SANE_STATUS_EOF`; post-frame image validation therefore does not attempt to cancel a completed scan. This closes the previous manual-cancel coverage gap and centralizes cancellation without changing the supported one-frame Gray8/RGB8 contract. The native tests were not compiled or executed in this session; physical scanner validation remains outstanding.


## CI validation update — 2026-12-01

The GitHub Actions Native Image Core run for source commit `740f2a1696f6d8ae8488eabb10f1b5e9519b9a69` passed both jobs: the normal CMake build/CTest and the AddressSanitizer + UndefinedBehaviorSanitizer build/CTest. All four native test targets passed in each configuration, including `scanner_backend_contract`. This validates the hardware-independent contract and compilation only; no physical scanner, ADF, duplex, or multipage device test was performed. [Workflow run](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46593436822).


## Axis-specific DPI metadata

Axis-specific SANE readback is now preserved independently. If a device exposes only `x-resolution` or only `y-resolution`, the missing axis remains unknown instead of being populated with the available axis value. The common `resolution` option is used for both axes only when neither axis-specific option is available. Hardware-independent tests cover asymmetric, single-axis, common, and unknown readback. This avoids inventing image metadata; physical scanner validation remains outstanding.


## Axis-specific DPI CI result — 2026-12-01

The Native Image Core workflow for commit `368743e4c327e818d2f57c437e0a0006c578805b` passed both normal and AddressSanitizer/UndefinedBehaviorSanitizer jobs. All four CTest targets passed in each job, including the scanner backend contract tests covering asymmetric, one-axis-only, common, and unknown DPI readback. This is hardware-independent CI evidence; no physical scanner was attached. [Workflow run](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46594909870).


## Frame geometry validation extraction — 2026-12-01

The hardware-backed scan path now delegates width, height, channel-count, row-byte, stride and total-byte validation to the pure resolve_scan_frame_geometry() helper. It rejects non-positive or unrepresentable dimensions, channel counts other than one or three, arithmetic overflow, undersized row stride, and frames above the existing 1 GiB bound before allocating the pixel buffer. Valid row padding remains preserved. The read loop uses the validated total byte count and still rejects both overrun and incomplete frames.

Hardware-independent native test cases cover valid Gray and padded RGB geometry, zero/negative inputs, unsupported channels, insufficient stride, row-size overflow, 32-bit image-dimension bounds and total-size limits. The Native Image Core workflow on code commit c9effad81280d89ccba621a950b132ab019d9a42 passed both the normal and ASan/UBSan jobs. All four CTest targets passed in each configuration, including scanner_backend_contract. This is hardware-independent CI evidence only; it is not a physical scanner result. Workflow run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/46596197363. See docs/SCANNER-FRAME-GEOMETRY-VALIDATION-2026-12-01.md.
