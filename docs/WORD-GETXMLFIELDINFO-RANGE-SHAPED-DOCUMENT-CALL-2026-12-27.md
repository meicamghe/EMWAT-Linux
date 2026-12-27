# GetXmlFieldInfo WordXP Range-shaped call contract (2026-12-27)

## Evidence source

- Word field-refresh run: `52079981917`, artifact `17963689263`, source commit `7e00f1d4829336beb63cd9067fce026cee3fe4b4`.
- `procedure-004BCA88-GetXmlFieldInfo.md`, `wordxp-com-symbol-index.md`, `procedure-0042ABA0.md`, and the caller windows in the same trace set.

## Re-evaluation of _Document slot +0x2C8

The earlier hand-off note correctly established that `GetXmlFieldInfo` invokes slot `+0x2C8` on its saved WordXP `_Document` receiver and stores the returned interface at `[EBP-0x0C]`. The member name was left unresolved.

The exact call sequence at `0x004BE8DA–0x004BE8E6` is:

```asm
004BE8C9  lea      eax, [ebp - 0xc]
004BE8CC  call     0x401420
004BE8D1  push     eax
004BE8D2  lea      eax, [ebp - 0x38]
004BE8D5  push     eax
004BE8D6  lea      eax, [ebp - 0x28]
004BE8D9  push     eax
004BE8DA  mov      eax, dword ptr [ebp - 4]
004BE8DD  push     eax
004BE8DE  mov      eax, dword ptr [eax]
004BE8E0  call     dword ptr [eax + 0x2c8]
```

This is not a zero-argument property getter: two local argument values are pushed in addition to the out-interface storage and receiver.

The same binary's WordXP wrapper symbol index contains these imported Word Document overloads:

- `TWordDocument.Range(var Start: OleVariant)` at `0x00431454`.
- `TWordDocument.Range(var Start: OleVariant; var End: OleVariant)` at `0x004314D0`.

The two-argument Range overload is therefore a strong candidate for the `_Document+0x2C8` call: the call has two input slots and an out-interface result, matching Word's `Document.Range(Start, End)` shape. This is a signature/type-library cross-check, not yet a final member identification: the Range wrapper's dispatch descriptor/DISPID has not yet been compared against the exact _Document vtable slot, and the precise local argument types still need to be independently confirmed.

Do **not** relabel `+0x2C8` as `CustomDocumentProperties`. The current evidence does not support that identification.

## Follow-on path remains unresolved

After the returned interface is stored at `[EBP-0x0C]`, the signature-list loop:

1. Retrieves a TStringList item.
2. Converts it through `0x00401358` (`rtl230.bpl!@System@@WStrFromUStr`).
3. Calls the returned interface through slot `+0x164` at `0x004BED60`, passing the WideString item and an out-interface temporary.
4. Calls the returned interface through slot `+0x34` at `0x004BED74`.

This establishes a Range-shaped document call followed by a path-consuming interface call, but does not identify the exact `Range` member, the returned interface IID, or whether the operation inserts an image, writes a field, or updates a different object.

Other later callsites on the same local interface include `+0x164`, `+0x17C`, and `+0x88`; these must be crosswalked using the exact receiver IID and Office 10 type-library declarations. A slot displacement alone is not a method identity.

## Next trace

1. Trace the `TWordDocument.Range(Start, End)` wrapper at `0x004314D0` and compare its dispatch descriptor/DISPID with the imported `_Document+0x2C8` slot.
2. Identify the IID returned by the call at `0x004BE8E0`.
3. Crosswalk `+0x164` and `+0x34` against that exact returned IID; then follow the path to its terminal storage or picture operation.
4. Only after the same-document Word field and Writer anchor association are proven may Linux graphic-update behavior be enabled.

No production code was changed. No Linux package or release was built.


## Superseding confirmation (2026-12-27)

The `+0x2C8` identification is now confirmed, not merely a candidate. The same binary's `TWordDocument.Range(var Start: OleVariant; var End: OleVariant)` wrapper at `0x004314D0` calls the same `_Document` slot `+0x2C8` at `0x00431519`; the exact Office 10 `_Document` typelib declaration maps that slot to `Range(Start, End): Range`. The returned IID is `0002095E-0000-0000-C000-000000000046`. The subsequent call chain is now resolved as `Range.Get_InlineShapes` (`+0x164`) followed by `InlineShapes.AddPicture` (`+0x34`). See [`WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md`](WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md) for the full crosswalk and the remaining Writer-anchor join.
