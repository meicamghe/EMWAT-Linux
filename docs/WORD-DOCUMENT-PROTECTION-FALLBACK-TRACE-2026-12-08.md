# Word document protection fallback trace — 2026-12-08

## Scope and evidence

This note records the protection wrapper used by the native EMWAT Word field-writing path. It is static reverse-engineering evidence from `EmwatMethods.bpl1`, not a live Word/Almas acceptance test.

- `TWordViwer.FillImageField`: `0x004BC30C–0x004BC97F`
- `TWordViwer.RollBackOriginalOptions`: `0x004CA4B0–0x004CB107`
- `TWordViwer.ProtectDocument`: `0x004C9EA8`
- Trace run: [48044264334](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48044264334)
- Artifact: `16160593415`, `emwat-wordviewer-runtime-maps`

## Confirmed viewer fields and COM arguments

| Field / local | Confirmed meaning | Evidence |
|---|---|---|
| `TWordViwer+0xFC` | Current Word document `ProtectionType` value | `RollBackOriginalOptions` calls `_Document.Get_ProtectionType` at vtable `+0x13C` and stores the result at `+0xFC` |
| `TWordViwer+0x100` | Password as `OleVariant` | Passed by reference to `_Document.Unprotect` and `_Document.Protect`; initialized via `OleVarFromUStr` |
| local `[EBP-0x48]` in `FillImageField` | `Protect.NoReset` optional argument | `0x00403550` → IAT `0x0062F380` → `@System@Variants@EmptyParam$qqrv` |

The `Protect` call is `Protect(Type, NoReset, Password)`. `NoReset` is not a Boolean value in this path: it is initialized with Delphi `EmptyParam`, which represents an omitted optional COM argument. The same `+0x100` password field is used by `Unprotect` and `Protect`.

The imported Office 10 `WordXP.pas` declaration confirms:
- `_Document.Get_ProtectionType` at vtable `+0x13C`;
- `_Document.Protect` at `+0x2EC`;
- `_Document.Unprotect` at `+0x2F0`.

## Hard-coded password attempts

`RollBackOriginalOptions` converts two UnicodeString constants to OleVariant via `OleVarFromUStr` (`0x00403520` → IAT `0x0062F398`):

1. First attempt: `gamsign` at `0x004CACD8`.
2. Fallback attempt: `Gam7.5.` at `0x004CAD90`.

The native routine has distinct diagnostics:
- `Document UnProtected. (1st)` at `0x004CAD28`;
- `Document UnProtected. (2nd)` at `0x004CADAC`;
- `Unprotect1` at `0x004CAD6C`.

These are hard-coded legacy fallback values in the analyzed BPL. They are not user-provided passwords and must not be generalized to arbitrary documents.

## Protection mode and observed branches

- `wdNoProtection = -1`.
- The current Word `WdProtectionType` enum defines `wdAllowOnlyReading = 3`; Microsoft documents this value in the [WdProtectionType reference](https://learn.microsoft.com/en-us/office/vba/api/word.wdprotectiontype).
- After the native routine's protection guard passes, it writes `3` to `TWordViwer+0xFC`, calls `Protect(3, EmptyParam, Password)`, and emits `Document Protected in read only mode.` (`0x004CAFDC`).
- When the original protection type is `-1`, `FillImageField` takes the direct `Field.Get_Result → Range.Set_Text(value)` path.
- When `+0xFC != -1`, `FillImageField` calls `Unprotect(Password)`, performs the same `Range.Set_Text(value)`, then calls `Protect(Type, EmptyParam, Password)`. Both paths converge on `Field.Set_Locked(True)`.

The routine also emits `DocProtectionType:`, `Doc is protected?`, `Has Gam Protection:`, `Doc must be protected:`, `hidden`, and `Hidden_Customizable`. The exact Boolean gate that decides when to enter the read-only protection branch is not yet fully mapped. Preserve this as an open item; do not infer the guard from the string names alone.

## Linux implementation boundary

The Linux adapter now has a rollback-compensated explicit UNO `XTextRange` update primitive and a separate custom-property update path. Neither currently reproduces the complete native protection lifecycle automatically. Before adding document-protection handling, verify with a sanitized fixture whether Writer can update the relevant protected document through UNO, and whether the native fallback protection mode is required for the Almas roundtrip.

Do not add the hard-coded native passwords to general-purpose configuration or logs. If a fixture proves they are required for a supported template, isolate them behind a narrowly scoped compatibility component and tests.

## Remaining work

1. Trace the exact condition chain around `Doc is protected?`, `Has Gam Protection`, `Doc must be protected`, `hidden`, and `Hidden_Customizable`.
2. Test the behavior against a sanitized protected DOCX and its matching WordConfig.
3. Compare Writer UNO edits and exported DOCX behavior before implementing any protection-mode translation.
