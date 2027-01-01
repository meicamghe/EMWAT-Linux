# GetXmlFieldInfo: WordXP Field.Result.Start candidate for the second Range bound (2026-12-27)

## Why this candidate matters

The previous XML-interface hypothesis for the receiver at `[EBP+0x1C]` would, if interpreted as `IXMLFieldType`, lead through `TXMLNode.GetOwnerDocument` to `IXMLDocument.GetModified`. That produces only Boolean 0/1; subtracting 42 yields -42/-41, which cannot pass the same procedure's positive `End - Start > 0` gate when Start is a normal positive Word position.

A more coherent candidate is that `[EBP+0x1C]` is a WordXP `Field` interface.

## Exact WordXP member crosswalk

The project's `EmwatMethods-Strings.txt` Library file contains the Office 10 WordXP wrapper method declarations in order:

- `WordXP.Field`: the member sequence includes `Get_Code`, `Set_Code`, `Get_type_`, `Get_Locked`, `Set_Locked`, `Get_Kind`, then `Get_Result`. With the dual-interface base slots, `Field.Get_Result` is at VTable offset `+0x40`.
- `WordXP.WordRange`: the member sequence is `Get_Text`, `Set_Text`, `Get_FormattedText`, `Set_FormattedText`, `Get_Start`, `Set_Start`, `Get_End_`, `Set_End_`, then `Get_Font`. With the seven IUnknown/IDispatch base slots, `Range.Get_Start` is at VTable offset `+0x2C`.

Relevant source locations in the Library string dump:
- WordXP.Range method sequence: `EmwatMethods-Strings.txt`, lines 131745–131765.
- WordXP.Field method sequence: `EmwatMethods-Strings.txt`, lines 133506–133527.

The WordXP interface IIDs are:
- Field: `0002092F-0000-0000-C000-000000000046`.
- Range: `0002095E-0000-0000-C000-000000000046`.

## Native call-frame sequence

In `GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`):

```asm
004BE857  push     eax                  ; output interface storage
004BE858  mov      eax, [ebp + 0x1c]    ; receiver candidate
004BE85B  push     eax
004BE85C  mov      eax, [eax]
004BE85E  call     dword ptr [eax + 0x40]
004BE861  call     0x401478             ; CheckAutoResult
004BE866  mov      eax, [ebp - 0x4c4]   ; returned interface
004BE86c  push     eax
004BE86d  mov      eax, [eax]
004BE86f  call     dword ptr [eax + 0x2c]
004BE872  call     0x401478             ; CheckAutoResult
004BE877  mov      edx, [ebp - 0x60]    ; numeric result
004BE87a  sub      edx, 0x2a            ; minus 42
004BE87d  lea      eax, [ebp - 0x38]    ; OleVariant destination
004BE880  mov      cl, 0xfc
004BE882  call     0x4034e8             ; OleVarFromInt
```

The runtime import crosswalk resolves `0x004034E8` to `rtl230.bpl!OleVarFromInt`. Thus the second Range bound is a numeric OleVariant, not a Unicode string.

## New signature evidence: do not promote the Word Field candidate

The Library symbol dump `EmwatMethods-Strings.txt` exposes **two overloads** of `GetXmlFieldInfo`:

1. `GetXmlFieldInfo(UnicodeString, var Integer, var OleVariant, var UnicodeString, IXMLFieldType)`
2. `GetXmlFieldInfo(UnicodeString, var TXmlWordConfigField)`

The exact mangled signatures are recorded at lines 95411–95412 and repeated in the TD32 symbol table at line 115508. This is important because the stack receiver candidate at `[EBP+0x1C]` may be the final `IXMLFieldType` parameter of overload 1, not a WordXP `Field`. The current caller frame must be mapped against the selected overload and Delphi register calling convention before interpreting its VTable.

Therefore, the `WordXP Field.Result.Start - 42` interpretation below is **withdrawn as a likely mapping** and retained only as a falsifiable alternative if caller-side evidence proves the receiver is a WordXP `Field`. The slot crosswalk itself remains valid, but it does not identify this receiver.

## Candidate interpretation

If `[EBP+0x1C]` is `WordXP.Field`, then:

1. `[EBP+0x40]` is `Field.Get_Result`, returning `WordXP.Range`.
2. The returned Range's `+0x2C` is `Range.Get_Start`.
3. Native code subtracts 42 from that start position.
4. `OleVarFromInt` stores the resulting integer as the second Range-bound variant.

The candidate is therefore:

`End = selected Word Field.Result.Start - 42`.

This can be a positive document position and is consistent with the later `End - Start > 0` gate. It is substantially more plausible than the conditional `IXMLDocument.Modified - 42` interpretation.

## What is not proven yet

The receiver type at `[EBP+0x1C]` is still unresolved. The TD32 signature includes an `IXMLFieldType` parameter, but caller-side register/stack mapping indicates that this XML interface may be a separate argument (passed in ECX), while `[EBP+0x1C]` is another interface returned by a `TCaptionItem` virtual call at `0x004C1A38` (slot `+0x38`).

The next decisive step is to identify:
- the runtime type/IID returned into `[EBP-0x3C]` by the `TCaptionItem` call at `0x004C1A38`;
- whether that returned interface is exactly WordXP `Field`;
- the corresponding return-interface IID from the `+0x40` call at `0x004BE85E`.

Until that is proven, retain `Field.Result.Start - 42` as a strong, falsifiable candidate—not an accepted mapping.

## Corrected caller register map: slot +0x38 is on TWordViewer

The caller is `AddImagesToDoc` at `0x004C048C`. Its register setup immediately before the direct call to `GetCaptionItemFont` is:

```asm
004C0481  mov eax, [ebp + 0x14]
004C0484  mov eax, [eax - 4]       ; implementation-object candidate
004C0487  mov ecx, [ebp - 4]       ; direction/mode
004C048A  mov edx, edi             ; AddImagesToDoc's TWordViewer self
004C048C  call 0x004C19C0
```

The callee prologue stores EAX in ESI (its actual receiver) and EDX in `[EBP-0x18]`. At `0x004C1A43`, it dispatches slot `+0x38` on that `[EBP-0x18]` pointer. Therefore the `+0x38` receiver is the **TWordViewer instance**, not the TCaptionItem record or a TXMLCaptionType object. The TD32 procedure label's apparent class/parameter interpretation is not consistent with the caller's actual register setup.

The interface output local `[EBP-0x3C]` is then passed by the same caller into `GetXmlFieldInfo` at `0x004C1A82), as the stack interface argument corresponding to `[EBP+0x1C]` in that callee. This is the interface whose IID must be identified.

The class scan identifies a concrete `TWordViwer` VMT candidate at `0x004B10A4` (self-pointer, class-name and instance-size checks pass; instance size `0x11C`). Its parent pointer is `0x0062EEA4`. A separate direct inspection of `0x0062EEA4` produces non-code leading slots and is not sufficient to treat that address as the concrete receiver VMT; it remains an unresolved parent/external candidate.

The XML caption controls do not identify the call: `TXMLCaptionType` has `Get_Item` at VMT slot `+0x44` (target `0x0047A52C`), not `+0x38`. The trace workflow now inspects both TWordViewer candidates separately, especially `0x004B10A4`, to resolve the actual `+0x38` target. Until that result is available, the target and output IID remain unresolved.

The decisive next step is to obtain or identify the exact module image that owns TWordViewer VMT `0x0062EEA4`, then resolve slot `+0x38` and the interface IID written to `[EBP-0x3C]`. If that output is WordXP `Field`, the conditional `Field.Get_Result → Range.Get_Start → subtract 42` chain is confirmed. Until then, keep it as a strong candidate.

## Implementation boundary

The WordXP `Range.InlineShapes.AddPicture` insertion path and same-document DOCPROPERTY-to-signData path association remain separately proven by the existing native trace. This candidate only narrows the TextFrame/Range boundary. It does not identify a Writer frame or graphic by ordinal, image size, technical suffix, or visual position.

No production application code was changed. No Linux package or release was built.


## Focused VMT result: the BPL slot target is not a procedure entry

A focused trace workflow inspected the concrete class candidate and then traced the slot target as a TD32 address:

- Workflow: `EMWAT TWordViewer VMT slot trace`
- Run: `52093223149`
- Head: `44f26ea20f5927f433388cd02000803a403bb3c9`
- VMT: `TWordViwer` candidate at `0x004B10A4`
- Slot: `+0x38`
- Stored target: `0x004C31F0`

The independent TD32 procedure lookup resolves `0x004C31F0` to an interior address at offset `+0x2F4` inside `ScanRequestXML.StrToAlign`, whose procedure range is `0x004C2EFC–0x004C436B`. It is not a separate TD32 procedure entry. The BPL's candidate VMT slot therefore cannot be accepted as the runtime method invoked at `GetCaptionItemFont`'s `+0x38` call.

The caller-register trace still shows that the dispatch receiver is the `TWordViewer` pointer supplied by `AddImagesToDoc`; what remains unresolved is the runtime VMT behind that pointer. The BPL's static class candidate is insufficient, and the actual object may use a VMT from one of the executable modules that loads this package. Do not assign a method name or output IID from this slot value.

The conditional `Field.Get_Result → Range.Get_Start → subtract 42` interpretation remains unconfirmed. No production signature-image mapping was changed.
