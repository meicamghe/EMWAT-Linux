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

## Caller-side uncertainty and a rejected shortcut

The caller at `GetCaptionItemFont+0x78` (`0x004C1A38`) performs an indirect call through slot `+0x38` on the object stored at `[EBP-0x18]`, with an output-interface local at `[EBP-0x3C]` and an integer argument. That output local is later passed as `GetXmlFieldInfo`'s stack receiver candidate at `[EBP+0x1C]`.

The class/interface identity of `[EBP-0x18]` and the returned IID at `[EBP-0x3C]` remain unresolved. The TD32 symbol `TXMLCaptionType.Get_Item` at `0x0047A52C` is **not** enough to identify this indirect call: its direct-caller scan found no direct CALL xrefs, and its decoded body does not visibly consume the mangled integer argument. Do not equate it with the `+0x38` call without a VMT/receiver crosswalk.

The decisive next step remains identifying the actual receiver VTable and output IID at `0x004C1A38`; only then can the WordXP Field candidate be accepted or rejected.

## Implementation boundary

The WordXP `Range.InlineShapes.AddPicture` insertion path and same-document DOCPROPERTY-to-signData path association remain separately proven by the existing native trace. This candidate only narrows the TextFrame/Range boundary. It does not identify a Writer frame or graphic by ordinal, image size, technical suffix, or visual position.

No production application code was changed. No Linux package or release was built.
