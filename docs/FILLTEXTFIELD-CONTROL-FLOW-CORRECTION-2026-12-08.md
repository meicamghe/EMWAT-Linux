# FillTextField control-flow correction — 2026-12-08

## Purpose

This note resolves a contradiction between:
- `WORD-TEXT-WRITER-TRACE-2026-12-08.md`, which says the `text/plain` branch bypasses `FillImageField`;
- `FILLTEXTFIELD-CALLCHAIN-REASSESSMENT-2026-12-08.md`, which says it calls `FillImageField`.

The checked-in TD32 procedure bytes settle this specific control-flow question.

## Evidence

Source: workflow artifacts generated from `analysis-input/EmwatMethods.bpl1`:
- artifact `15467201854`, file `004BC980-td32.md`;
- artifact `15467540277`, file `procedure-004BC980.md`;
- artifact `15467156479`, file `extended-00403248.md`;
- artifact `15467540277`, file `field-processing-strings.md`.

In `FillTextField` at VA `0x004BC980`:

```asm
004BC9FE  mov      eax, dword ptr [ebp - 0x24]
004BCA01  mov      edx, 0x4bca70
004BCA06  call     0x403248
004BCA0B  test     eax, eax
004BCA0D  jne      0x4bca16
004BCA0F  push     ebp
004BCA10  call     0x4bc30c
004BCA15  pop      ecx
```

The string at `0x004BCA70` is `text/plain`. The thunk at `0x00403248` resolves through the IAT to `rtl230.bpl!System.Sysutils.CompareText(UnicodeString, UnicodeString)`. Equal strings produce zero; therefore the `jne` is not taken when the descriptor compares equal to `text/plain`, and execution calls `FillImageField` at `0x004BC30C`.

There is also an unconditional `FillImageField` call for the empty-descriptor path at `0x004BC9CB`.

## Corrected conclusion

- `FillTextField` calls `FillImageField` for an empty descriptor and when the descriptor type compares equal to `text/plain`.
- For a non-equal, non-empty descriptor, it skips that call.
- The statement in `WORD-TEXT-WRITER-TRACE-2026-12-08.md` that the `text/plain` branch bypasses `FillImageField` is incorrect and must not be used.
- This call-graph correction does **not** prove that `FillImageField` performs a plain-text assignment for every field. The routine contains multiple branches (custom-document-property and Word Field/Result paths), and the exact COM interface semantics and value dataflow still need resolution.
- In particular, a call to `FillImageField` is not, by itself, proof of a setter. Do not infer a production WordConfig-to-Writer mapping from this control-flow fact.

## Evidence boundary / next work

This is static disassembly evidence only. No live Almas/Word runtime trace or Ubuntu/LibreOffice acceptance test was performed, and no production code or field mapping was changed.

Next, resolve the called interface methods and their argument/dataflow in `FillImageField`, then trace the caller context in `GetDocFieldIndex` and `FillMSWFields`. Keep `letterId` separate from `LetterRegistrationNo`; do not enable global date reversal.
