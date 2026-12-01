# PE VA file-backed mapping safety — 2026-12-01

`tools/trace_pe_target.py` previously used the larger of `VirtualSize` and `SizeOfRawData` to decide whether an RVA mapped to a file offset. That can incorrectly translate a zero-filled virtual tail into unrelated bytes after the section's raw data.

The mapper now accepts only offsets strictly inside `SizeOfRawData`, rejects addresses below the image base, and checks the resulting raw offset against the input blob length.

`tools/test_trace_pe_target.py` covers a valid file-backed address, a virtual-only tail, an address below the image base, and a raw offset beyond the input blob.

Run from the repository root:

```bash
python -m pytest -q tools/test_trace_pe_target.py
```

Changes are isolated on `work/pe-va-file-backed-mapping-2026-12-01`. Tests have not been executed here, and no BPL handler semantics are inferred.