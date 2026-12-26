# WordXP XML Attribute Runtime Import Trace — 2026-12-26

## Scope

This note records the completed WordXP COM-helper and explicit-FieldId CI artifacts for head `3e127126c0f6669081a88038d0f07a0b28038823`. It does not claim that the Linux signature-image defect is fixed. The trace is limited to the supplied `EmwatMethods.bpl1` binary and its TD32/PE metadata.

## Runtime import resolution

The bounded helper disassembly shows that the WordXP helper addresses are import thunks, not standalone implementations:

| Thunk | IAT slot | Resolved import |
|---|---:|---|
| `0x00403510` | `0x0062F3A0` | unresolved by the ordinary import-table parser |
| `0x00403488` | `0x0062F3E4` | `rtl230.bpl!@System@Variants@@DispInvoke$qp8TVarDatarx8TVarDatap16System@TCallDescpv` |
| `0x00403480` | `0x0062F3E8` | `rtl230.bpl!@System@Variants@@VarClr$qqrr8TVarData` |
| `0x00403528` | `0x0062F394` | `rtl230.bpl!@System@Variants@@OleVarFromVar$qqrr8TVarDatarx8TVarData` |
| `0x0044B488` | `0x006302EC` | `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@GetAttributeNodes$qqrv` |
| `0x0044B4C0` | `0x006302D0` | `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@SetAttribute$qqrx20System@UnicodeStringrx17System@OleVariant` |
| `0x0044B4D8` | `0x006302C4` | `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@GetChildNodes$qqrv` |

The unresolved `0x0062F3A0` entry is not assigned a guessed function name. The WordXP helper workflow has been extended to inspect both ordinary and delay-load import tables and to retain the import-table provenance. Its next artifact will determine whether this slot was omitted because it is a delay import or remains unresolved.

## FieldId getter/setter body evidence

Two TD32-labelled class procedures were fully decoded in both XML modules:

- `WordConfigRequestXML.TXMLAttributeType.Get_FieldId` at `0x00479200`
- `WordConfigRequestXML.TXMLAttributeType.Set_FieldId` at `0x00479284`
- `WordRequestXML.TXMLAttributeType.Get_FieldId` at `0x0061AFD0`
- `WordRequestXML.TXMLAttributeType.Set_FieldId` at `0x0061B054`

Both getter bodies pass the UTF-16LE literal `type` to helper `0x0044B4C0`. Both setter bodies pass the UTF-16LE literal `fieldId`, call helper `0x0044B488`, then make indirect calls through the returned interface at displacements `+0x10` and `+0x50`.

The PE import map associates `0x0044B4C0` with the imported `TXMLNode.SetAttribute` symbol and `0x0044B488` with `TXMLNode.GetAttributeNodes`. The getter's TD32 label/body/import combination is therefore an unresolved semantic discrepancy, not proof that the getter returns an attribute named `fieldId`. The setter's two indirect calls are not assigned method names from their displacements alone.

## Interface-table boundary

The explicit-FieldId artifact identifies separate `TXMLAttributeType` VMT/interface-table instances in the WordConfigRequestXML and WordRequestXML modules. Their interface IIDs differ. The recovered interface table lists its slots as raw addresses and bounded thunk disassembly; it does not itself establish that a named `Get_FieldId` or `Set_FieldId` property is exposed as a corresponding interface method.

Direct immediate-call scans found no direct TD32-bounded callers of the four property bodies. This is only a bounded negative result: virtual/interface dispatch, indirect calls, and callers outside the indexed module set remain possible.

## Signature-image implications

The new evidence sharpens the XML attribute investigation but does not bridge the required chain:

`same-document XML metadata → signData segment → Word field/anchor → exact Writer graphic`.

In particular:

- XML `fieldId` is not yet proven equivalent to `IXMLFieldType.Id`, `signText`, a `signData` segment identifier, or a Writer graphic identity.
- `signData` and `letterImages` remain separate paths.
- No image mutation or signer assignment is justified by these traces.
- The fail-closed mapping policy remains unchanged: signer identity must be supported by explicit same-document metadata and an exact field-anchor association; otherwise it remains unknown.

## Next trace

1. Run the updated WordXP COM helper workflow and inspect the ordinary/delay import result for `0x0062F3A0`.
2. If still unresolved, inspect the PE import directory and raw IAT entry around `0x0062F3A0` without naming the target from neighboring thunks.
3. Resolve the XML helper call semantics with receiver/interface evidence, then trace the exact metadata producer into the `GetXmlFieldInfo` / image-field consumer path.
4. Continue the same-document metadata-to-anchor crosswalk before changing Linux Writer image placement.
