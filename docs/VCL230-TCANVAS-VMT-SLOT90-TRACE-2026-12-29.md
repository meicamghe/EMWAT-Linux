# VCL230 TCanvas VMT and virtual draw slot — 2026-12-29

## Source and exact binary

The result comes from the original VCL230 package extracted by the PR #81 ImageEnIO helper workflow, artifact `emwat-signData-imageenio-helper-crosswalk` for head `b102b76c196869cd79a41085186e49999408c923`. The package has no usable TD32 procedure symbols, so this note relies on PE section mapping, class-name RTTI, VMT self pointers, parent-header pointers, and package-import resolution.

## TCanvas VMT candidate

The VCL230 scan found one strong `TCanvas` VMT candidate:
- VMT method-table base: `0x50969D60`
- The class-name reference and VMT self pointer match this candidate.
- The reported instance size is plausible for the class.
- Parent field value: `0x50968D18`.

The `TCustomCanvas` candidate has method-table base `0x50968D70`. Its VMT header begins at `0x50968D18` because the Delphi VMT header is 0x58 bytes before the method-table base. Thus the `TCanvas` parent field points to the `TCustomCanvas` VMT header, not to the method-table base.

The `TCustomCanvas` parent field is `0x50BEDEFC`. The VCL230 package import table resolves that IAT slot to `@System@Classes@TPersistent@`. The resulting class chain is consistent with:

`TCanvas -> TCustomCanvas -> TPersistent`

This resolves the prior false-negative parent check: treating the parent field as a method-table-base pointer made a valid candidate appear unverified.

## Virtual method used by ProcessWords

The native `ProcessWords` callsite at `0x004C559F` dispatches through the canvas VMT slot `+0x90`. In the VCL230 `TCanvas` candidate, that slot points to:

`0x509705D4`

The target is inside the VCL230 executable section and has a normal Delphi method prologue. The VCL230 package imports include GDI text APIs such as `ExtTextOutW`, `GetTextExtentPoint32W`, `GetTextMetricsW`, and `TextOutA`; their presence alone does not identify which one this target calls.

No TD32 procedure name is available for this VCL230 target. Therefore the method is recorded as **TCanvas VMT slot +0x90 target at 0x509705D4**, not yet as `TextOut` or `TextRect`.

## Next verification

The ImageEnIO analysis workflow now has a targeted step to disassemble the VCL230 targets from `TCanvas` slots `+0x90`, `+0x6C`, `+0x38` and selected `TBitmap` slots, then crosswalk any indirect import calls. The result must establish the actual GDI call sequence before assigning a semantic method name.

No production renderer change is justified by this VMT result alone. Pixel rendering, RTL shaping, and the final Writer anchor mapping remain separate checks.
