# Generic SANE option inventory — 2026-12-01

## Scope

`SaneScannerBackend::inspect_options(device_id)` exposes a bounded, read-only inventory of backend option descriptors. It is intentionally separate from `ScannerCapabilities`: the latter contains only the small set of generic mode/source/resolution fields currently understood by the application.

Each inventory row retains:
- one-based option index and exact backend option name;
- raw SANE type, unit, and constraint-kind integer values;
- active, soft-detect, and soft-select flags;
- a read status (`not_readable`, `readable`, `read_error`, `malformed`, or `truncated`);
- validated numeric range/quantization, bounded numeric word-list values, or bounded string-list values where available.

No current option value is copied into the returned object. For eligible scalar/string descriptors, `SANE_ACTION_GET_VALUE` is used only to establish whether the option can currently be read. Discovery never calls `SANE_ACTION_SET_VALUE`.

## Bounds and unknown handling

- At most 4,096 descriptors are inspected. The 4,097th descriptor is checked only as a sentinel; if present, `complete=false` communicates that the inventory is a prefix, not a complete list.
- At most 4,096 entries are traversed in one constraint list, with an aggregate cap of 65,536 retained/traversed constraint entries across the complete inventory.
- At most 256 string values are retained per option; aggregate retained string payload is capped at 4 MiB. Each option name or string value must terminate within 256 bytes.
- Descriptor value buffers are bounded; numeric values require a SANE word-sized descriptor and string values are limited to 256 bytes.
- Recognized constraint kinds with missing pointers or incompatible descriptor types are marked `malformed`.
- A non-readable, failed read, malformed descriptor, or truncated list is not interpreted as an unsupported feature.

The inventory preserves raw backend metadata rather than translating option names into ADF/duplex claims. `complete=false` or any row with `truncated`/ `malformed` status must remain unknown for semantic feature detection.

## Safety boundary

SANE returns descriptor and constraint pointers owned by its backend. Application-side bounds limit traversal and allocation but cannot independently prove that backend-owned pointers reference valid memory; the implementation relies on the SANE API contract and still requires sanitizer testing against representative backends.

The inventory is diagnostic metadata, not a scan workflow. It does not change scanner settings, select a feeder, start a scan, infer page count, prove ADF readiness, or prove duplex support. ADF/duplex normalization requires a reviewed backend-specific mapping plus fixtures or hardware evidence.

## Validation status

The implementation and public data contract are committed on the feature branch. A follow-up branch adds aggregate inventory budgets (65,536 constraint entries and 4 MiB of retained string data) so the per-descriptor limits cannot multiply into hundreds of megabytes across a large option table. A follow-up source review corrected the resolution-capability collector and now marks missing or type-incompatible range constraints as malformed instead of treating them as readable metadata. Hardware-independent SANE API mock tests were added for valid range/word-list/string-list metadata, missing or incompatible constraints, failed value reads, fixed-point range conversion, and the 4096-descriptor bound with its 4097th sentinel lookup; they are registered as the `sane_option_inventory` CTest target. An aggregate-budget regression case was added for 17 numeric word-list descriptors: the first 16 consume the 65,536-entry budget and the final row is explicitly marked truncated. Native compilation, execution of these tests, ASan/UBSan, and physical-device validation have not been run in this authoring environment. No workflow was manually dispatched; pushes under `native/**` are configured to trigger `native-core.yml` automatically, but its run result has not been verified here.


## Aggregate string-byte regression

A mock inventory regression now exercises 65 string-list descriptors with 256 values of 255 bytes each. It asserts the aggregate retained payload remains within 4 MiB (16,448 values × 255 bytes = 4,194,240 bytes; the next 255-byte value is rejected because only 64 bytes remain), the final descriptor is marked truncated, and earlier descriptors remain intact. The test is authored but has not been compiled or run; this is not physical-scanner validation.
