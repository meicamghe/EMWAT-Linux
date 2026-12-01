# Scanner frame geometry validation — 2026-12-01

## Scope

The SANE adapter previously validated frame dimensions inline in the hardware-backed scan path. This change extracts that arithmetic into a pure helper so malformed dimensions, row stride, channel count, integer overflow and the 1 GiB allocation ceiling can be tested without a physical scanner.

## Contract

- Only 8-bit grayscale (one channel) and RGB (three channels) are accepted by the current adapter.
- Width and height must be positive and representable by the public 32-bit image dimensions.
- Row bytes (width × channels) must be representable by size_t.
- The supplied stride must be at least one pixel row; row padding is allowed and preserved.
- Stride × height must not exceed 1 GiB.
- Invalid input throws ScannerError before the pixel buffer reserves memory.
- The helper validates declared geometry only. It does not prove that a device emits the declared number of bytes; the read loop still enforces exact frame length and rejects overrun/short reads.

## Validation cases added

Valid grayscale and padded RGB; zero/negative dimensions or stride; unsupported channel counts; undersized stride; row multiplication overflow; height/total-size overflow; 1 GiB ceiling; width beyond the public 32-bit image representation.

## Evidence boundary

These are hardware-independent contract tests. They do not prove physical scanner compatibility, ADF/duplex operation, multipage handling, interactive cancellation, or preview/editor integration. The adapter still intentionally rejects multi-frame scans and supports one complete 8-bit Gray/RGB frame only.
