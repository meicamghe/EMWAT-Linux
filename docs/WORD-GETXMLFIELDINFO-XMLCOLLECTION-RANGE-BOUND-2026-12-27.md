# GetXmlFieldInfo second Range bound: candidate interface crosswalk and ABI contradiction (2026-12-27)

## Source evidence

- Native XML trace workflow run: `52080699472`.
- Artifact: `17964329719`, files `interface-tables.md`, `xmlrtl-package-imports.md`, `xmlrtl-helper-0044B5D0.md`, and `WordViewer-image-field-consumer-4BCA88.md`.
- Office 10 WordXP/Range crosswalk: artifact `17964457274`, procedure `GetXmlFieldInfo`.
- Procedure: `GetXmlFieldInfo`, `0x004BCA88–0x004BFC17`.
- Native source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`.

## Observed call frame

Relevant instructions:

```asm
004BE848  lea      eax, [ebp - 0x60]
004BE84B  push     eax
004BE84C  lea      eax, [ebp - 0x4c4]
004BE852  call     0x401420
004BE857  push     eax
004BE858  mov      eax, dword ptr [ebp + 0x1c]
004BE85B  push     eax
004BE85C  mov      eax, dword ptr [eax]
004BE85E  call     dword ptr [eax + 0x40]
004BE861  call     0x401478
004BE866  mov      eax, dword ptr [ebp - 0x4c4]
004BE86C  push     eax
004BE86D  mov      eax, dword ptr [eax]
004BE86F  call     dword ptr [eax + 0x2c]
004BE872  call     0x401478
004BE877  mov      edx, dword ptr [ebp - 0x60]
004BE87A  sub      edx, 0x2a
004BE87D  lea      eax, [ebp - 0x38]
004BE880  mov      cl, 0xfc
004BE882  call     0x4034e8
```

The two interface calls and the conversion are real. The exact type of the receiver at `[EBP+0x1C]` is **not yet proven from caller-to-callee stack mapping**. The TD32 signature contains an `IXMLFieldType` parameter, but that alone does not establish that this particular stack slot is that parameter.

## Candidate crosswalk if the receiver is IXMLFieldType

The `IXMLFieldType` interface table gives IID `cbe7001d-902b-4edd-80a7-048e49c6bbd6`, VTable `0x00475084`. Its slot `+0x40` thunk at `0x00474F8D` adjusts the receiver by `-0x50` and jumps to `0x0044B5D0`. The exact helper trace resolves `0x0044B5D0` through IAT `0x00630248` to `xmlrtl230.bpl!TXMLNode.GetOwnerDocument`.

The method's return interface is `IXMLDocument`, IID `395950C3-7E5D-11D4-83DA-00C04F60B2DD`. Its `Xml.XMLIntf.pas` accessor declaration order places `GetModified` at slot `+0x2C` (three `IInterface` slots followed by eight preceding accessors). `Modified` is a Boolean property.

References:
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLDoc.TXMLNode.GetOwnerDocument
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLDocument
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLDoc.TXMLDocument.Modified
- https://www.cyberforum.ru/delphi-beginners/thread977870.html (copied `Xml.XMLIntf.pas` interface declaration and accessor order)

The runtime import crosswalk in artifact `17964049692` identifies `0x004034E8` as `rtl230.bpl!OleVarFromInt`, not `VarToUStr`. Therefore, **if** the receiver is IXMLFieldType, the candidate chain is:

`IXMLFieldType.GetOwnerDocument → IXMLDocument.GetModified (Boolean) → subtract 42 → OleVarFromInt → OleVariant End candidate`.

## Contradiction that prevents accepting the candidate

The same native procedure later checks `End - Start > 0` before calling the returned header TextFrame Range's `SetRange(Start, End)`. The primary-footer Word Field path supplies Start as `Field.Result.End + 1`, a positive document position.

If the candidate above is applied literally, `GetModified` yields only `0` or `1`; subtracting `0x2A` yields `-42` or `-41`. Those values cannot satisfy the positive-range gate with a normal positive Start.

Consequently, at least one of these is still unresolved:

1. `[EBP+0x1C]` is not the `IXMLFieldType` argument, despite the function's TD32 signature containing that interface type.
2. The returned interface at `[EBP-0x4C4]` is not the standard `IXMLDocument` interface assumed by the candidate crosswalk.
3. The observed call sequence belongs to a different branch/value path than the successful Range insertion path.

Do not label the second bound `GetModified - 42` as a confirmed semantic result until this contradiction is resolved. The candidate is useful as a falsifiable cross-check, not an accepted production mapping.

## Confirmed surrounding Word path

The same procedure's separate primary-footer branch matches the actual Word `DOCPROPERTY` key, reads `Field.Result.End), and forms Start as End+1. Later, the returned header TextFrame Range receives `SetRange(Start, End)`; the same numeric variants are passed to `Document.Range(Start, End)`, whose returned Range supplies `InlineShapes.AddPicture`.

The picture insertion chain itself is typelib-verified. What remains unresolved is the successful branch's second bound and the corresponding Writer frame/graphic anchor.

## Stronger alternative: WordXP Field.Result.Start - 42

A separate Office 10 type-library crosswalk provides a more coherent candidate for the same call frame:

- WordXP `Field` slot `+0x40` is `Field.Get_Result`.
- WordXP `Range` slot `+0x2C` is `Range.Get_Start`.
- The helper at `0x004034E8` is `OleVarFromInt`.

If `[EBP+0x1C]` is a WordXP `Field` interface, the observed calls become `Field.Get_Result → Range.Get_Start → subtract 42 → OleVarFromInt`, giving `End = Field.Result.Start - 42`. This can be a positive document position and fits the later positive-range gate. The exact method order is recorded in `EmwatMethods-Strings.txt`; see also [the focused candidate trace](WORD-GETXMLFIELDINFO-WORDXP-FIELD-RESULT-START-CANDIDATE-2026-12-27.md).

This is currently the stronger candidate, but it is **not accepted as fact**: the interface IID returned into `[EBP-0x3C]` by the caller's `TCaptionItem` slot `+0x38` call is not yet resolved. The earlier `IXMLFieldType → IXMLDocument.GetModified` chain remains only a conditional crosswalk and must not be used to assign the Range bound.

## Implementation decision

Do not translate this candidate value directly into a Writer text offset. Do not select a Writer frame or graphic by collection ordinal. Keep production graphic mutation disabled until caller-to-callee parameter binding, the successful End-bound branch, and the same-document Writer anchor relationship are all proven.

No production application code was changed. No Linux package or release was built.
