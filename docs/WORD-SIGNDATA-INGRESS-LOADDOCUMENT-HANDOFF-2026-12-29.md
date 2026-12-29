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


## 6. New PR-head evidence: UnicodeString → WideString at the AddPicture filename boundary

A fresh Word field refresh trace was run on the current PR head `ca066569bcb2da7cd77b0eb9d9d39af5e06c4b1a`:
- Workflow run `52579634234` (success), artifact `18169603084` (`emwat-word-field-refresh-trace`).
- Its `native-string-runtime-imports.md` maps IAT address `0x0062ECAC` to `rtl230.bpl!@System@@WStrFromUStr`.
- The thunk at `0x00401358` begins with `jmp dword ptr [0x0062ECAC]`; it is therefore the Delphi runtime UnicodeString-to-WideString conversion helper, not a signature decoder or an image-byte transform.
- In `GetXmlFieldInfo`, the indexed string is obtained through the list interface slot `+0x0C` at `0x004BE69A`. EDX then carries that string into `0x00401358` at `0x004BE6A9`, with EAX pointing at the destination local `[EBP-0x4A0]`. The resulting WideString is pushed as the first argument for the Word Range / InlineShapes path beginning at `0x004BE6AE` and continuing through `Range.Get_InlineShapes` / `InlineShapes.AddPicture` at `0x004BE6C7` / `0x004BE6DB`.

This tightens the filename boundary: the string-list item is converted from Delphi UnicodeString to WideString before it is handed to the Word automation picture-insertion path. It supports the expected wide/BSTR-style COM string boundary, but it does **not** prove that the path names a valid JPEG, that the JPEG contains the expected signer pixels, or that LibreOffice's Writer adapter creates the corresponding visible graphic. Do not treat this conversion thunk as a signData payload decoder.

The same run's additional field-refresh windows preserve the separate count/indexed-read pattern: Count is dispatched through slot `+0x14`, indexed retrieval through slot `+0x0C`, and the returned string is converted before the picture insertion call. These are observed interface dispatches; the class identity of the list receiver is still not established by this trace alone.

## 7. Current-head validation snapshot

The new evidence above was produced on `ca066569bcb2da7cd77b0eb9d9d39af5e06c4b1a`, not on the older `74ab6f4` head listed in section 5. On the current head, the latest observed workflow state is:
- Word field print-refresh trace run `52579634234`: success; artifact `18169603084`.
- WordXP COM helper trace run `52579634087`: success; artifact `18169187204`.
- Explicit FieldId contract trace run `52579636485`: success; artifact `18170146038`.
- WordXP document dispatch trace run `52579634137`: success; artifact `18168333591`.
- TWordViewer VMT slot trace run `52579634131`: success; artifact `18167379478`; its concrete-class slot dump still contains unresolved/non-file-backed slot targets, so it does not close the parent/VMT dispatch question.
- Signature image contract tests run `52579634096`: success.
- Python bridge run `52579634120`: success.
- LibreOffice UNO integration run `52579636535`: success.
- XML field trace run `52579634280`, ImageEnIO helper crosswalk run `52579636661`, and StrToAlign/Range-bound trace run `52579634092` were still in progress at the time of this snapshot; their results must be recorded only after completion.
- Debian package and Ubuntu 26.04 offline installer runs `52579634069` and `52579637115`: skipped by design.

No production code was changed. No package, installer, Release, or merge was performed.


## 8. SetFieldValue helper identity correction: distinguish URL decoding from string widening and Base64 sizing

The complete XML trace artifact `18168798732` (run `52579634280`) contains the full TD32-bounded bodies and direct callers for `0x00455314`, `0x00455108`, and `0x004735D0`. Reinspection requires a more precise account of both SetFieldValue branches:

- The raw UTF-16LE constants at `0x004BFEE8` and `0x004BFF0C` are exactly `urlencoded` and `base64`, respectively (artifact `raw-string-constant-layouts.md`). `SetFieldValue` compares its field-property string against these two values at `0x004BFDE2` and `0x004BFE49`, so the two branches can now be named by their actual property keys rather than inferred labels.
- The `urlencoded` branch calls `0x00455314` at `0x004BFE00`. Although TD32 labels the routine `Emwatutils.UrlEncode`, its machine code is URL-form decoding: it recognizes percent-escaped byte pairs and sends the plus character through a replacement-string path. The exact replacement bytes at `0x00455454` are not established in the current artifact. Its result is passed through `0x00401348`, then `0x00403268`, then `0x004012F8` and `0x00401488` before final assignment through `0x00401350`. This establishes a URL-decoding property branch, but not that it is the external signData payload decoder.
- `0x00455108` is explicitly TD32-labelled `Emwatutils.StringToWideString` (module `EmailUtil`), not a Base64 or image decoder. Its body takes an AnsiString in EAX, a code-page-like 16-bit argument in DX, and a WideString output location in ECX. It obtains the source byte length, calls helper `0x00402908` for the required wide-character length, allocates/sets the output length through `0x004012F0`, and when non-empty calls `0x00402908` again to perform conversion into the output buffer. The API identity behind `0x00402908` is not named by this artifact, so this note does not claim a specific Windows API or exact code-page behavior beyond the observed call shape and TD32 routine label.
- The `base64` branch calls `0x00455108` at `0x004BFE64`, then calls `0x004735D0` at `0x004BFE6F`. TD32 identifies `0x004735D0` as `Base64.CalcEncodedSize`; its bounded body is a 10-byte wrapper that calls `0x004738CC`. This is a Base64 sizing helper, not a decoder. The subsequent call at `0x00401348` consumes the result. The exact semantic reason this branch calculates an encoded size in this field-value path remains unresolved; importantly, this trace does not show a Base64 decode operation in this branch.
- The same `StringToWideString` helper is also called by `CreateImageFile` (`0x004A0C59`), `EmbedTextToImage` (`0x004C43B9`), and `TGetEmwatVersion.PerformMethod` (`0x005EEF77`). These independent callsites reinforce that it is a general string conversion utility, not a signData-specific decoder.

This supersedes the earlier wording that described `0x00455108` as an unspecified conversion and left open a possible decoder interpretation. It also narrows the prior correction: only `0x00455314` is the URL-form decoder; `0x00455108` is string widening, and `0x004735D0` is Base64 encoded-size calculation. Neither of the latter two establishes the external signData segment decoder. The separate signData ingress and downstream segment processing remain the relevant path to trace.


