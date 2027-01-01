# StrToAlign managed-string field layout refinement — 2026-12-28

## Source and reproducibility

- Exact source head for this trace: `e3dfbb36facc7957ad8d34688ea72d9ed36797ce`.
- Workflow run: `52227863176`, completed successfully.
- Artifact: `18022842084` (`emwat-signature-strtoalign-range-trace`).
- Main trace: `StrToAlign-procedure.md`; helper traces: `helper-00401348.md`, `helper-00401240.md`, `helper-00401350.md`, plus `runtime-helper-package-imports.md`.

## Newly resolved managed-string helpers

The exact callsite and package-import evidence in this artifact establishes:

- `0x00401240` → IAT `0x0062ED38` → `rtl230.bpl!@System@@UStrAsg`: UnicodeString assignment.
- `0x00401350` → IAT `0x0062ECB0` → `rtl230.bpl!@System@@UStrFromWStr`: WideString-to-UnicodeString conversion.
- `0x00401348` is a distinct thunk through IAT `0x0062ECB4`; its target is outside the file-backed image and the current package-import report did not request that IAT slot. Its exact symbol is deliberately left unresolved.

## Refined 0x20-byte dynamic-array element layout

The procedure repeatedly addresses records as `base + index*0x20`. Its writes and helper calls establish:

| Offset | Observed operation | Safe interpretation |
|---|---|---|
| `+0x00` | helper `0x00401348` → `UStrFromLStr` | UnicodeString populated from AnsiString |
| `+0x04` | helper `0x00401348` → `UStrFromLStr` | second UnicodeString populated from AnsiString |
| `+0x08` | `UStrAsg` | UnicodeString field |
| `+0x0C` | `UStrAsg` | second UnicodeString field |
| `+0x10` | direct 32-bit getter result store | 32-bit scalar |
| `+0x14` | direct 32-bit getter result store | second 32-bit scalar |
| `+0x18` | byte store; constant `2` in one branch, otherwise helper-derived | byte field/flag; semantic name unresolved |
| `+0x19` | byte store; constant `6` in one branch, otherwise helper-derived | byte field/flag; semantic name unresolved |
| `+0x1C` | `UStrFromWStr` | UnicodeString field populated from WideString |

The two scalar values at `+0x10` and `+0x14` are returned by distinct interface calls at the corresponding field-index path. The byte fields at `+0x18/+0x19` are also written by direct or helper-derived values. No semantic names are assigned to these fields. The complete BPL import crosswalk proves `0x00401348` targets `rtl230.bpl!UStrFromLStr`, so the first two fields are not generic unknown managed values: they are UnicodeString destinations populated from AnsiString sources.

## Consequence for ProcessWords

The call boundary remains:

- `ProcessWords.EAX`: current `TWordViwer`.
- `ProcessWords.EDX`: selected temporary path from the per-field `TStringList`.
- `ProcessWords.ECX`: dynamic-array object produced by `StrToAlign`.

This confirms the 32-byte records are passed intact to the native caption rasterizer alongside the selected staged path. It does not yet identify which record fields determine text fragments, alignment, coordinates, font or signer identity.

## Next trace

The prior workflow only requested a small subset of runtime IAT slots. The workflow has now been updated to include `0x0062ECB4`, `0x0062ED38`, `0x0062ECB0`, `0x0062ED20`, `0x0062ECDC`, and `0x0062EC10` in the Delphi BPL package-import crosswalk. This should resolve the remaining helper identities where they are package imports, rather than relying on thunk displacement or naming guesses.

No production mapping or Writer graphic mutation was changed. No package or release was built.


## Follow-up import resolution (run 52228449185)

The rerun on this document's source head completed successfully and resolves the remaining first-field helper:

- `0x00401348` → IAT `0x0062ECB4` → `rtl230.bpl!@System@@UStrFromLStr`.
- `0x00401240` → IAT `0x0062ED38` → `rtl230.bpl!@System@@UStrAsg`.
- `0x00401350` → IAT `0x0062ECB0` → `rtl230.bpl!@System@@UStrFromWStr`.

Call-site pairing in `StrToAlign` shows `0x00401348` populates offsets `+0x00` and `+0x04`; `0x00401240` populates `+0x08` and `+0x0C`; `0x00401350` populates `+0x1C`. Therefore the five managed-string fields are all UnicodeString destinations, but their source string encodings differ:

- `+0x00/+0x04`: AnsiString → UnicodeString.
- `+0x08/+0x0C`: UnicodeString assignment.
- `+0x1C`: WideString → UnicodeString.

The new caller crosswalk also finds `ProcessWords` reading an element's `+0x1C` field at `0x004C5095`. This is direct evidence that the final string field is consumed by the raster routine, but the complete ProcessWords record-consumption trace is still required before assigning meanings to other fields. The next trace workflow now adds the complete ProcessWords procedure and call-boundary evidence.

## ProcessWords trace expansion

The helper caller scan for `0x00401240` shows a ProcessWords call at `0x004C5095` targeting the per-record `+0x1C` string slot with `UStrAsg`. This proves ProcessWords assigns that slot; the source string and semantic purpose are not yet visible in the bounded caller window. The same 0x20-byte record's `+0x1C` member is therefore explicitly manipulated inside ProcessWords, not merely carried as opaque array data. This does not yet identify its semantic label or the purpose of the other record members.

The trace workflow was expanded in commit `26166dd8b13ae72a6ce134a942eb332797d66528` to capture the complete `ProcessWords` procedure beginning at `0x004C4DBC`, its callers, and helper `0x00403230`. The next artifact will allow each array-member read to be paired with the producer writes in `StrToAlign`.
