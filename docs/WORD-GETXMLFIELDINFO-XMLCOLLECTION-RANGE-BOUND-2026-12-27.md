# GetXmlFieldInfo second Range bound: XML collection receiver narrowed (2026-12-27)

## Source evidence

- Native XML trace workflow run: `52080699472`.
- Artifact: `17964329719`, file `interface-tables.md` and `WordViewer-image-field-consumer-4BCA88.md`.
- Procedure: `GetXmlFieldInfo`, `0x004BCA88–0x004BFC17`.
- Trace source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`.

## Parameter and call-frame boundary

The TD32 signature identifies an `IXMLFieldType` parameter. In the procedure body, the receiver at `0x004BE857` is loaded from `[EBP+0x1C]`. The preceding code prepares a numeric output local at `[EBP-0x60]` and clears an interface output local at `[EBP-0x4C4]`.

The relevant instructions are:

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
004BE882  call     0x4034e8             ; rtl230 OleVarFromInt
```

## Exact identity of the first interface call

The `IXMLFieldType` interface table in `interface-tables.md` gives:

- IID: `cbe7001d-902b-4edd-80a7-048e49c6bbd6`.
- Interface VTable: `0x00475084`.
- Slot `+0x40`: thunk `0x00474F8D`, which adjusts the receiver by `-0x50` and jumps to `0x0044B5D0`.
- The XMLRTL package import crosswalk maps the corresponding jump thunk to `xmlrtl230.bpl!TXMLNode.GetCollection` (IAT `0x00630248`).

The official Delphi XML interface contract confirms that `TXMLNode.GetCollection` returns `IXMLNodeCollection`; `IXMLNode.Collection` is that same property. The returned interface is therefore an XML node collection, not a Word object and not a Writer anchor.

References:
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLDoc.TXMLNode.GetCollection
- https://docwiki.embarcadero.com/Libraries/Alexandria/en/Xml.XMLIntf.IXMLNode.Collection
- https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNodeCollection

## What the second call proves—and what it does not

The second virtual call at `0x004BE86F` is made on the interface returned by `GetCollection`, through slot `+0x2C`. The output local `[EBP-0x60]` is the numeric result consumed immediately afterward; the native code subtracts `0x2A` and converts the result to an OleVariant used as the `End` bound for the later Word `Document.Range(Start, End)` call.

The exact member name for returned-interface slot `+0x2C` is **not assigned here**. `IXMLNodeCollection` descends from `IXMLNode`, so its inherited vtable slots must be respected; the `Count` property must not be inferred from the fact that the receiver is a collection. The slot's exact interface declaration/order and returned numeric semantics remain the next narrow target.

## Updated bound lineage

- **Start** (`[EBP-0x28]`): matched primary-footer Word Field's `Field.Result.End + 1`.
- **End** (`[EBP-0x38]`): `IXMLFieldType.GetCollection` → returned `IXMLNodeCollection` → unresolved slot `+0x2C` numeric result → subtract `0x2A`.

This materially narrows the source of the second Range bound to the XML collection associated with the selected field node. It does not yet establish the exact semantic value, the corresponding Writer frame/graphic, or the final image-to-anchor identity.

## Safety and implementation decision

Do not translate this numeric Word Range bound directly into a Writer text offset. Do not select a Writer frame or graphic by collection ordinal. Keep production graphic mutation disabled until the returned-interface slot is named from its exact interface contract and a same-document fixture proves the Word Range/InlineShape to Writer anchor relationship.

No production application code was changed. No Linux package or release was built.
