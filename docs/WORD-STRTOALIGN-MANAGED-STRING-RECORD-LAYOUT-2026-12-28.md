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
| `+0x00` | helper `0x00401348` assignment | managed value; exact type/helper unresolved |
| `+0x04` | helper `0x00401348` assignment | second managed value; exact type/helper unresolved |
| `+0x08` | `UStrAsg` | UnicodeString field |
| `+0x0C` | `UStrAsg` | second UnicodeString field |
| `+0x10` | direct 32-bit getter result store | 32-bit scalar |
| `+0x14` | direct 32-bit getter result store | second 32-bit scalar |
| `+0x18` | byte store; constant `2` in one branch, otherwise helper-derived | byte field/flag; semantic name unresolved |
| `+0x19` | byte store; constant `6` in one branch, otherwise helper-derived | byte field/flag; semantic name unresolved |
| `+0x1C` | `UStrFromWStr` | UnicodeString field populated from WideString |

The two scalar values at `+0x10` and `+0x14` are returned by distinct interface calls at the corresponding field-index path. The byte fields at `+0x18/+0x19` are also written by direct or helper-derived values. No semantic names are assigned to these fields.

## Consequence for ProcessWords

The call boundary remains:

- `ProcessWords.EAX`: current `TWordViwer`.
- `ProcessWords.EDX`: selected temporary path from the per-field `TStringList`.
- `ProcessWords.ECX`: dynamic-array object produced by `StrToAlign`.

This confirms the 32-byte records are passed intact to the native caption rasterizer alongside the selected staged path. It does not yet identify which record fields determine text fragments, alignment, coordinates, font or signer identity.

## Next trace

The prior workflow only requested a small subset of runtime IAT slots. The workflow has now been updated to include `0x0062ECB4`, `0x0062ED38`, `0x0062ECB0`, `0x0062ED20`, `0x0062ECDC`, and `0x0062EC10` in the Delphi BPL package-import crosswalk. This should resolve the remaining helper identities where they are package imports, rather than relying on thunk displacement or naming guesses.

No production mapping or Writer graphic mutation was changed. No package or release was built.
