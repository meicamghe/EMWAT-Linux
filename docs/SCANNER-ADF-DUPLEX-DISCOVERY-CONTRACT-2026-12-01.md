# Scanner ADF and duplex discovery contract — 2026-12-01

Status: capability-discovery design boundary. No ADF, duplex, multi-page, or physical-device support is claimed by this document.

## Proven scanner backend contract

The current native SANE adapter:
- discovers devices and reports vendor/model/type;
- reads string-list options named `mode` and `source`, plus resolution constraints;
- can set supported mode/source string options and resolution;
- reads back effective X/Y or common DPI without copying an unknown axis value;
- accepts one complete 8-bit grayscale or RGB frame;
- rejects multi-frame scans rather than silently returning the first frame;
- validates dimensions, channel count, stride, arithmetic bounds, and a 1 GiB frame limit before allocation;
- owns SANE session, device handle, and scan cancellation lifetimes through scoped guards.

The public `ScannerCapabilities` currently exposes modes, sources, and resolution information only. The `scan_one()` interface is intentionally not an ADF batch API.

## Why source names alone do not prove ADF or duplex

SANE backends expose device-specific option descriptors. A source value such as `ADF` can indicate a feeder source, but it does not prove that the feeder is present, loaded, operational, or able to deliver multiple pages in the current session. Duplex controls vary by backend and may appear as a boolean option, a string-list option, or a backend-specific control. A name match alone is not sufficient evidence that the option is active, selectable, or has the expected meaning.

Do not infer duplex from the existence of an ADF source. Do not infer ADF support from a model name or marketing specification. Do not translate vendor-specific option names into a generic capability without a documented mapping and a test fixture.

## Safe descriptor-inspection contract

The next discovery layer should preserve raw, bounded option metadata without changing scanner state:

- option index and exact backend option name;
- descriptor type and unit;
- active/detect/select capability bits;
- constraint kind;
- bounded string-list values or validated numeric/word-list/range values;
- whether the option is currently readable;
- read errors as an explicit unknown state, never as false.

Inspection must:
- skip inactive or malformed descriptors;
- bound option count, string length, and constraint-list length;
- validate pointers and descriptor sizes before reading values;
- never call `SANE_ACTION_SET_VALUE` during discovery;
- retain exact backend names and values for diagnostics;
- avoid claiming semantic ADF/duplex support until a versioned backend-specific mapping is reviewed.

A generic descriptor inventory is evidence for later interpretation, not a normalized feature claim.

## Proposed capability states

For ADF and duplex, expose a tri-state result: `supported`, `unsupported`, or `unknown`.

- `supported` requires an active, readable/selectable option with a documented recognized value or control and a corresponding fixture or hardware result.
- `unsupported` requires a successful, complete descriptor inspection showing no recognized control for the selected device/backend mapping.
- `unknown` applies to inaccessible, malformed, truncated, inactive, ambiguous, or unrecognized options.

Do not collapse `unknown` into `unsupported`.

## Multi-page and duplex acquisition gates

A future batch API must not be implemented by looping `scan_one()` and assuming that the source remains loaded or that page order is preserved. It must define:
- how feeder source and simplex/duplex mode are selected and read back;
- how each SANE frame and page boundary is recognized;
- whether a backend emits front/back sides as separate frames or separate page acquisitions;
- how cancellation, jam, empty feeder, partial page, and device disconnect are represented;
- maximum page count and aggregate byte limits;
- page ordering and front/back association;
- partial-result retention and cleanup on failure.

The current `require_single_scan_frame()` guard must remain fail-closed until a separate multi-frame contract exists.

## Acceptance matrix still required

1. Flatbed single-page Gray and RGB at requested and device-default DPI.
2. ADF simplex with one page and multiple pages.
3. ADF duplex with a known front/back test pattern and verified order.
4. Empty feeder, feeder-open, jam, cancellation, disconnect, and partial-frame cases.
5. Devices with absent, inactive, read-only, malformed, and vendor-specific source/duplex options.
6. Repeated scans proving that session/device handles are closed and device settings are read back accurately.

Hardware-independent CI can validate descriptor parsing and state transitions with fixtures. It cannot prove physical feeder or duplex operation.

## Current status wording

Accurate: SANE device discovery, capability inspection for basic modes/source/resolution, and bounded single-frame Gray/RGB scanning are implemented and covered by hardware-independent tests.

Not yet proven: ADF multi-page capture, duplex, preview/editor integration, interactive cancellation UX, real-device compatibility, and parity with the Windows EMWAT scanner flow.


## Descriptor traversal hardening follow-up

The current adapter's existing lookups for `mode`, `source`, and `resolution` now stop after at most 4,096 SANE option descriptors. String-list collection inspects at most 4,096 entries and retains at most 256 values; option-name comparisons are length-bounded. Device discovery retains at most 4,096 entries, and device metadata strings are bounded to 256 bytes. Exhausting the option lookup bound fails closed for setters and yields unknown/absent readback rather than continuing an unbounded descriptor walk.

This is a defensive bound on the existing basic capability paths, not the generic descriptor inventory described above. It does not expose raw descriptor metadata, identify duplex controls, or establish that a truncated backend list is complete. The change has not yet been compiled or run in this authoring environment; it needs the native scanner CI and sanitizer matrix before integration.


## Device-list truncation behavior

Device discovery now checks the first entry beyond the 4,096-device retention limit. If another device exists, it raises an explicit `ScannerError` rather than returning a partial list that callers could mistake for a complete inventory. The check is bounded to one additional sentinel entry. This does not validate the safety or completeness of backend-owned pointer storage beyond the SANE API contract; it only prevents silent application-level truncation. Native compilation and sanitizer validation remain required.


## Generic descriptor inventory implementation

The separate `SaneScannerBackend::inspect_options()` API now exposes bounded raw option metadata through `ScannerOptionInventory`. It retains raw type/unit/constraint codes, exact option names, active/detect/select flags, bounded constraint values, and an explicit read status. It never sets an option and does not copy current option values into the result. A `complete=false` inventory is a bounded prefix, not proof that absent controls are unsupported. See `SCANNER-GENERIC-OPTION-INVENTORY-2026-12-01.md` for field and bound details.

This inventory is diagnostic evidence only. It does not normalize vendor controls into ADF/duplex features, establish feeder readiness, or implement multi-page acquisition. Native compilation, unit tests, sanitizers, and device validation remain pending.
