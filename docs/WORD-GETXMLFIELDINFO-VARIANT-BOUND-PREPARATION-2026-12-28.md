# GetXmlFieldInfo Variant bound preparation and Paragraphs-rooted dispatch — 2026-12-28

## Source evidence

- StrToAlign/Range-bound workflow run: 52233538995 (run #95), completed successfully.
- Artifact: 18024642753, `emwat-signature-strtoalign-range-trace`.
- Source HEAD: `370690607e2d161f5602689a5cd5b00f4f428d7a`.
- Primary trace: `GetXmlFieldInfo-procedure.md`.
- Helper traces: `helper-004034E8.md`, `helper-00403490.md`, `helper-00403498.md`, `helper-00403560.md`, `helper-00403570.md`, `helper-00403578.md`.

## Runtime helper identities

The helper import crosswalk resolves the following exact Delphi RTL functions:

| VA | IAT | Runtime import |
|---|---|---|
| `0x004034E8` | `0x0062F3B4` | `System.Variants.OleVarFromInt` |
| `0x00403490` | `0x0062F3E0` | `System.Variants.VarCopy` |
| `0x00403498` | `0x0062F3DC` | `System.Variants.VarToInteger` |
| `0x00403560` | `0x0062F378` | `System.Variants.VarSub` |
| `0x00403570` | `0x0062F370` | `System.Variants.VarCmpNE` |
| `0x00403578` | `0x0062F36C` | `System.Variants.VarCmpGT` |

These are import-thunk identities, not names guessed from call-site displacement.

## Variant logic immediately before the Paragraphs-rooted interface call

At `GetXmlFieldInfo`:

1. `0x004BE490` constructs a Variant integer 1 into `[EBP-0x428]` using `OleVarFromInt`.
2. `0x004BE49E` compares `[EBP-0x28]` against that value using `VarCmpNE`; equality branches to the no-operation path at `0x004BE80B`.
3. `0x004BE4B3` similarly constructs Variant integer 1 into `[EBP-0x438]`.
4. `0x004BE4C1` compares `[EBP-0x38]` against 1; equality also branches to `0x004BE80B`.
5. `0x004BE4D5` copies `[EBP-0x38]` into `[EBP-0x448]` using `VarCopy`.
6. `0x004BE4E3` subtracts `[EBP-0x28]` from that copy using `VarSub`.
7. `0x004BE4F9` constructs Variant integer 1 into `[EBP-0x458]`.
8. `0x004BE505` tests whether the difference is greater than 1 using `VarCmpGT`; non-positive comparison result branches to `0x004BE80B`.
9. `0x004BE513` and `0x004BE51C` convert the two original Variants `[EBP-0x38]` and `[EBP-0x28]` to integers using `VarToInteger`.
10. Those integer values are passed with receiver `[EBP-0x0C]` to its vtable slot `+0x180` at `0x004BE528`.

This establishes that the Paragraphs-rooted nested interface operation is gated by two Variant values, both compared against 1, and by their difference being greater than 1. It also establishes the exact conversion and subtraction operators used before slot `+0x180`.

## What remains unproven

- The producer and semantic names of `[EBP-0x28]` and `[EBP-0x38]` remain unresolved. Do not rename them Start/End or assign paragraph/character semantics solely from the arithmetic.
- The IID and concrete WordXP interface type held in `[EBP-0x0C]` at `0x004BE528` remain unresolved. Slot `+0x180` is therefore not assigned a method name.
- This call occurs before the later explicit `Document.Range(Start, End)` at `0x004BE8E0`; it is not that Range call.
- This trace does not establish a second AddPicture callsite or a generated-path-to-Writer-anchor mapping.

The explicit later Range and its confirmed AddPicture call remain separately documented. Writer graphic mutation remains disabled pending same-document path/field/InlineShape/anchor proof.
