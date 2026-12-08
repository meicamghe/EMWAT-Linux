# FillTextField → FillImageField call-chain reassessment — 2026-12-08

## Purpose

This addendum corrects an interpretation in `WORD-SETFIELDVALUE-NATIVE-TRACE-2026-12-08.md`. It is based on the checked-in TD32/Capstone artifacts for `EmwatMethods.bpl1`, especially:

- `004BC980-td32.md` — `FillTextField`
- `004BC30C-td32.md` / `procedure-004BC30C.md` — `FillImageField`
- `extended-00403248.md` — RTL thunk resolution for the string comparison helper

No production code or field mapping is changed.

## Confirmed correction: the `text/plain` branch does call `FillImageField`

At `0x004BCA06`, `FillTextField` calls `0x00403248` after passing the descriptor-derived string and the constant at `0x004BCA70` (`text/plain`). The thunk trace resolves `0x00403248` to:

```asm
00403248  jmp dword ptr [0x62f2f4]
; rtl230.bpl!@System@Sysutils@CompareText(UnicodeString, UnicodeString)
```

The result is tested at `0x004BCA0B`:

```asm
004BCA06  call 0x403248
004BCA0B  test eax, eax
004BCA0D  jne  0x4bca16
004BCA0F  push ebp
004BCA10  call 0x4bc30c
```

Delphi `CompareText` returns zero for an equal comparison. Consequently, when the descriptor type compares equal to `text/plain`, execution falls through to the call at `0x004BCA10` to `FillImageField`. A non-equal comparison skips that call. The empty-descriptor branch at `0x004BC9CB` also calls `FillImageField`.

**Correction:** the earlier statement that the `text/plain` branch in `FillTextField` does not call `FillImageField` is reversed. The static trace shows that it does.

## What this establishes — and what it does not

1. `FillTextField` is a dispatcher/guard around `FillImageField` for the empty-descriptor and `text/plain` cases.
2. `FillImageField` is therefore not safely classifiable as image-only from its symbol name. It participates in the text/plain path.
3. `FillImageField` checks the field identifier against the viewer's custom-document-property dictionary (calls to `0x004D3DF8` and `0x004D34B0`). Its disassembly contains separate custom-property and Word Field/Result interface paths.
4. The trace still does **not** prove the precise COM setter slot or the complete mapping of every text field ID. The indirect calls inside the Word interfaces must be resolved from the actual interface/type-library declarations or a reliable runtime trace before naming a setter.

## Next static-analysis steps

1. Trace the `Field` interface call at `0x004BC533` (vtable offset `+0x40`) and the returned interface call at `0x004BC541` (offset `+0x20`), preserving the exact interface types and argument order.
2. Resolve the `Locked` property check at `0x004BC5D8` (offset `+0x38`) and follow the dataflow into the write operation.
3. Resolve the custom-property branch around `0x004BC504` / `0x004BC577` (document-interface offsets `+0x2F0` / `+0x2EC`) separately from the Field/Result path.
4. Reconcile these branches with the XML descriptor lookup in `GetDocFieldIndex` and `FillMSWFields`; do not infer IDs from collection order.
5. Keep `letterId` separate from `LetterRegistrationNo`; do not enable global date reversal.

## Evidence boundary

This is static disassembly evidence from the checked-in BPL analysis artifacts. It does not establish runtime behavior in the installed Almas/EMWAT environment, nor does it authorize a production mapping change. The COM setter identity and complete field-ID map remain open.
