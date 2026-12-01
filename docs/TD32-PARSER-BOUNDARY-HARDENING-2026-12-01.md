# TD32 parser boundary hardening — 2026-12-01

## Change

The shared TD32 parser now validates the image bounds and subsection-directory header before unpacking it. It rejects negative base/directory offsets, inverted or out-of-image bounds, truncated 16-byte directory headers, header sizes below the fixed header, entry sizes below 12 bytes, excessive subsection counts, and directory tables that extend beyond the supplied end bound.

This prevents malformed debug metadata from reaching unchecked struct.unpack_from calls or being treated as a valid empty/partial symbol index.

## Regression coverage

tools/test_analyze_emwat_td32.py covers a valid empty directory plus truncated headers, invalid base/offset values, undersized header/entry records, excessive entry counts, oversized headers, and truncated entry tables.

Run from the repository root:

```bash
python -m pytest -q tools/test_analyze_emwat_td32.py
```

The test file and parser change are committed on work/td32-parser-boundary-hardening-2026-12-01. The test has not been executed in this authoring environment, and the print-handler analysis workflow was not dispatched. No new BPL handler semantics are inferred by this parser-hardening change.