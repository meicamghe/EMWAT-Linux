# GetXmlFieldInfo second Range bound: XML owner-document Modified flag (2026-12-27)

## Source evidence

- Native XML trace workflow run: `52080699472`.
- Artifact: `17964329719`, files `interface-tables.md`, `xmlrtl-package-imports.md`, `xmlrtl-helper-0044B5D0.md`, and `WordViewer-image-field-consumer-4BCA88.md`.
- Procedure: `GetXmlFieldInfo`, `0x004BCA88–0x004BFC17`.
- Trace source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`.

## Parameter and call-frame boundary

The TD32 signature includes an `IXMLFieldType` parameter. Caller-side stack preparation in `GetCaptionItemFont` supplies the interface local `[EBP-0x3C]` as the corresponding final stack argument; inside `GetXmlFieldInfo`, the receiver is read from `[EBP+0x1C]`.

Relevant instructions:

```asm
004BE848  lea      eax, [ebp - 0x60]
004BE84B  push     eax
004BE84C  lea      eax, [ebp - 0x4c4]
004BE852  call     0x401420             ; rtl230 IntfClear
004BE857  push     eax                  ; interface result storage
004BE858  mov      eax, dword ptr [ebp + 0x1c]
004BE85B  push     eax                  ; IXMLFieldType receiver
004BE85C  mov      eax, dword ptr [eax]
004BE85E  call     dword ptr [eax + 0x40]
004BE861  call     0x401478             ; rtl230 CheckAutoResult
004BE866  mov      eax, dword ptr [ebp - 0x4c4]
004BE86C  push     eax
004BE86D  mov      eax, dword ptr [eax]
004BE86F  call     dword ptr [eax + 0x2c]
004BE872  call     0x401478             ; rtl230 CheckAutoResult
004BE877  mov      edx, dword ptr [ebp - 0x60]
004BE87A  sub      edx, 0x2a
004BE87D  lea      eax, [ebp - 0x38]
004BE880  mov      cl, 0xfc
004BE882  call     0x4034e8
```

## Exact first interface call

The `IXMLFieldType` interface table gives:

- IID: `cbe7001d-902b-4edd-80a7-048e49c6bbd6`.
- Interface VTable: `0x00475084`.
- Slot `+0x40`: thunk `0x00474F8D`, which adjusts the receiver by `-0x50` and jumps to `0x0044B5D0`.
- `xmlrtl-helper-0044B5D0.md` resolves that thunk through IAT `0x00630248` to `xmlrtl230.bpl!TXMLNode.GetOwnerDocument`.

The method returns `IXMLDocument`. The standard interface IID is `395950C3-7E5D-11D4-83DA-00C04F60B2DD`; Embarcadero documents it as `IXMLDocument = interface(IInterface)`, not as an `IXMLNode` descendant.

References:
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLDoc.TXMLNode.GetOwnerDocument
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLDocument
- https://www.cyberforum.ru/delphi-beginners/thread977870.html (copied `Xml.XMLIntf.pas` interface declaration, including accessor order)

## Exact second interface call: IXMLDocument.GetModified

The returned `IXMLDocument` interface uses a separate vtable from `IXMLNode`. Its `Xml.XMLIntf.pas` declaration orders the property accessors as follows:

1. `GetActive`
2. `GetAsyncLoadState`
3. `GetChildNodes`
4. `GetDocumentElement`
5. `GetDocumentNode`
6. `GetDOMDocument`
7. `GetEncoding`
8. `GetFileName`
9. `GetModified`

With the three `IInterface` slots preceding these methods, slot `+0x2C` is the ninth accessor: **`IXMLDocument.GetModified`**. The official API defines `Modified` as a Boolean indicating whether the XML document has been changed.

Thus the native chain is now identified as:

`IXMLFieldType.GetOwnerDocument → IXMLDocument.GetModified → Boolean result`.

References:
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLDocument
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLDoc.TXMLDocument.Modified

## How the Boolean becomes the second Word Range argument

After `GetModified`, native code reads the result from `[EBP-0x60]`, subtracts `0x2A` (42), and calls helper `0x004034E8`. The runtime import crosswalk identifies that helper as `rtl230.bpl!VarToUStr`. The resulting Unicode string is stored at `[EBP-0x38]`.

At `0x004BE8E0`, `GetXmlFieldInfo` calls the WordXP `_Document.Range(var Start, var End)` wrapper. Based on the right-to-left stack argument order:

- **Start** (`[EBP-0x28]`): matched primary-footer Word Field's `Field.Result.End + 1`.
- **End** (`[EBP-0x38]`): Unicode-string conversion of `Boolean(IXMLDocument.Modified) - 42`.

Therefore the second bound is **not** a collection count, field ordinal, or direct character offset. The observed transformation yields a string corresponding to `-42` or `-41`, depending on the XML document's Modified flag. The precise Word interpretation of that negative string is not yet validated; do not normalize it into an ordinary Writer text offset.

## Updated decision

The native Word insertion path is now bounded by:
- Start: the matched Word field result end plus one.
- End: the XML owner document's Modified flag transformed by subtracting 42 and converting to a Unicode string.

This identifies the native inputs but still does not establish which Writer frame/graphic corresponds to the resulting Word Range or InlineShape. Do not select a Writer frame by ordinal or mutate Writer graphics based on these values. Keep production graphic mutation disabled until a same-document fixture proves the Word Range/InlineShape to Writer anchor relationship.

No production application code was changed. No Linux package or release was built.
