# GetXmlFieldInfo second Range bound: XML owner-document receiver narrowed (2026-12-27)

## Source evidence

- Native XML trace workflow run: `52080699472`.
- Artifact: `17964329719`, files `interface-tables.md`, `xmlrtl-package-imports.md`, `xmlrtl-helper-0044B5D0.md`, and `WordViewer-image-field-consumer-4BCA88.md`.
- Procedure: `GetXmlFieldInfo`, `0x004BCA88–0x004BFC17`.
- Trace source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`.

## Parameter and call-frame boundary

The TD32 signature identifies an `IXMLFieldType` parameter. In the procedure body, the receiver at `0x004BE857` is loaded from `[EBP+0x1C]`. The code prepares a numeric/result local at `[EBP-0x60]` and an interface-result local at `[EBP-0x4C4]`.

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

## Exact identity of the first interface call

The `IXMLFieldType` interface table in `interface-tables.md` gives:

- IID: `cbe7001d-902b-4edd-80a7-048e49c6bbd6`.
- Interface VTable: `0x00475084`.
- Slot `+0x40`: thunk `0x00474F8D`, which adjusts the receiver by `-0x50` and jumps to `0x0044B5D0`.
- The exact thunk trace `xmlrtl-helper-0044B5D0.md` resolves `0x0044B5D0` through IAT `0x00630248` to `xmlrtl230.bpl!TXMLNode.GetOwnerDocument`.

The official Delphi XML API contract declares `TXMLNode.GetOwnerDocument: IXMLDocument`. Therefore the first call returns an **IXMLDocument** interface, not an `IXMLNodeCollection`, Word object, or Writer anchor.

References:
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLDoc.TXMLNode.GetOwnerDocument
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNode

## Second call: explicit unresolved mismatch

The second virtual call at `0x004BE86F` is made on the interface returned by `GetOwnerDocument`, through slot `+0x2C`. The output/result local `[EBP-0x60]` is then adjusted by `0x2A` and passed into helper `0x004034E8`. The separate runtime import crosswalk maps `0x004034E8` to `rtl230.bpl!VarToUStr`; it is **not** `OleVarFromInt`.

There is a material unresolved ABI/type mismatch:

- In the `IXMLFieldType` implementation table, inherited slot `+0x2C` resolves to the `TXMLNode.GetLocalName` thunk.
- `IXMLDocument` descends from `IXMLNode`, so that inherited slot should be compatible with the same base-interface member.
- `GetLocalName` is documented as returning a string, while this call frame's result local is adjusted as a 32-bit value before a Variant-to-UnicodeString helper is invoked.

Until the exact returned-interface vtable and safecall result layout are independently matched, do not name slot `+0x2C` or assign semantics to the resulting value. In particular, do not call it `Count`, `End`, or a character offset merely from the subsequent subtraction.

## Updated bound lineage

- **Start** (`[EBP-0x28]`): matched primary-footer Word Field's `Field.Result.End + 1`.
- **End candidate** (`[EBP-0x38]`): `IXMLFieldType.GetOwnerDocument` → returned `IXMLDocument` → unresolved slot `+0x2C` result → subtract `0x2A` → `VarToUStr` conversion.

This narrows the source of the second Range argument to the XML owner-document interface associated with the selected field node, but its exact value/type remains unresolved. It does not establish a Writer frame/graphic or a final image-to-anchor identity.

## Safety and implementation decision

Do not translate this value directly into a Writer text offset. Do not select a Writer frame or graphic by collection ordinal. Keep production graphic mutation disabled until the returned-interface slot and ABI are resolved and a same-document fixture proves the Word Range/InlineShape to Writer anchor relationship.

No production application code was changed. No Linux package or release was built.
