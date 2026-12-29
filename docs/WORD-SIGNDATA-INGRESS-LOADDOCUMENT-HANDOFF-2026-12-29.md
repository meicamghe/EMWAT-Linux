# Native signData ingress → TWordViwer.LoadDocument hand-off — 2026-12-29

Source evidence:
- Exact PR-head trace commit: `74ab6f40f135d6422dad887a5310005a4169d0ec`.
- XML trace run `52572742659`, artifact `18167717182`, including the complete TD32 body for `TWordViwer.LoadDocument` at `0x004B7724–0x004B8A83`.
- ImageEnIO trace run `52572742647`, artifact `18166628665`.
- StrToAlign/Range trace run `52572742621`, artifact `18166387651`.

## 1. Connector key extraction and call frame

In `TScanDocument.PerformMethod` (`0x005EE82C–0x005EEB47`, module `Winapi.MMSystem`), the dictionary keys are read independently:
- `wordConfig` at `0x005EE874–0x005EE880`, stored in local `[EBP-0x4]`.
- `wordBody` at `0x005EE8BE–0x005EE8CA`, stored in `[EBP-0x8]`.
- `letterImages` at `0x005EE901–0x005EE90D`, stored in `[EBP-0xC]`.
- `signData` at `0x005EE917–0x005EE923`, stored in `[EBP-0x10]`.

At `0x005EE949–0x005EE961`, the caller prepares a call to `0x004B7724`:
- EAX = `[EBP-0x4]` (the `wordConfig` lookup result).
- EDX = `[EBP-0x8]` (the `wordBody` lookup result).
- ECX = `[EBP-0xC]` (the `letterImages` lookup result).
- Stack arguments, in push order: `[EBP-0x10]` (`signData`), `[EBP-0x14]+4`, and the output address `&[EBP-0x20]`.

The TD32 procedure label for `0x004B7724` lists only one UnicodeString formal parameter. That label is incomplete for this call ABI: the complete procedure prologue saves EAX, EDX, and ECX, and its body reads the stack argument at `[EBP+0x10]`. Do not rely on the shortened TD32 formal list to discard the additional arguments.

## 2. LoadDocument separates letterImages from signData

The complete `TWordViwer.LoadDocument` prologue at `0x004B773B–0x004B7741` saves:
- EAX to `[EBP-0x18]` (the viewer instance).
- EDX to `[EBP-0x1C]` (the `wordBody` argument).
- ECX to `[EBP-0x20]` (the `letterImages` argument).

The `signData` stack argument is read at `0x004B7907` and passed to helper `0x00401250` with destination address `self + 0xF4` prepared at `0x004B78FF–0x004B790A`. The exact helper thunk is `jmp [0x0062ED30]`; the package IAT map resolves that slot to `rtl230.bpl!@System@@LStrAsg`, the Delphi AnsiString assignment helper. Thus the value is stored as an AnsiString at viewer offset `+0xF4`, not merely passed through an unidentified generic setter. The TWordViwer field-layout trace independently identifies this offset as `SignData`. This is the concrete connector-to-viewer hand-off and establishes the native storage representation at this boundary.

Separately, the saved `letterImages` value `[EBP-0x20]` is passed as EDX to `Createtiff.SeparteImages` at both `0x004B7A9C` and `0x004B7ABD` (mutually exclusive branches). The branch also supplies a separate output local at `[EBP-0x8]`; the second branch first prepares an additional argument from `[EBP-0x4]`.

Therefore:
- `signData` is stored as an AnsiString in the viewer's `+0xF4` SignData member by `@System@@LStrAsg`.
- `letterImages` is consumed by the separate `SeparteImages` extraction path.
- They are not interchangeable ingress values and should remain separate in the Linux bridge.

## 3. Connection to the native signData processing branch

In `GetCaptionItemFont` (`0x004C19C0–0x004C2B1F`):
- The method checks viewer member `[ESI+0xF4]` at `0x004C1A18`.
- It reads the XML field-item parameter identifier through interface slot `+0xC0` at `0x004C1AF3`, then compares the result with the literal at `0x004C2718` (`signData`) using helper `0x004012D8`.
- On the matching signData branch, it copies viewer member `[ESI+0xF4]` into local `[EBP-0x8]` at `0x004C1B08–0x004C1B16`. The alternate branch obtains the value through the field-item interface's slot `+0x50`. This read-side path therefore consumes the same AnsiString member written by `LoadDocument`.
- The selected value is then processed through the subsequent native decode/segment path. The native `0x400` length gate and temporary-file staging at `0x004C17CC` remain established by the earlier trace.

This closes the previously open ingress link: the connector's `signData` dictionary value reaches the viewer's `SignData` member, and the native `GetCaptionItemFont` routine consults that member when processing the `signData` field-item case.

## 4. What this does not prove

This finding does **not** yet prove:
- the byte encoding of every accepted signData segment or parity of the Linux decoder with the native decoder;
- a one-to-one mapping between each staged temporary file, each JPEG emitted by `ProcessWords`, and each filename enumerated by `GetXmlFieldInfo`;
- the exact Word Range / InlineShape to Writer graphic-anchor association;
- successful physical Almas end-to-end signature display on Ubuntu.

The independent `letterImages → SeparteImages → CreateImageFile/PrintWordDoc` path must not be used as a substitute for the `signData → GetCaptionItemFont → ProcessWords` path. Its output has not been proven to be the signature JPEG list.

## 5. Validation on the same PR head

On `74ab6f40f135d6422dad887a5310005a4169d0ec`:
- XML field trace run `52572742659`: success; all 34 trace/upload steps completed.
- ImageEnIO helper crosswalk run `52572742647`: success; all 16 trace/upload steps completed.
- StrToAlign/Range trace run `52572742621`: success; all 9 trace/upload steps completed.
- Signature image contract tests run `52572742823`: success.
- Python bridge run `52572742712`: success; artifact `18167316212` contains the test log, which reports 576 tests passed and 20 skipped because optional LibreOffice dependencies were unavailable in that test environment.
- LibreOffice UNO integration run `52572742672`: success.
- Debian package and Ubuntu 26.04 offline installer runs `52572742637` and `52572742628`: skipped by design.

No production code was changed. No package, installer, Release, or merge was performed.
