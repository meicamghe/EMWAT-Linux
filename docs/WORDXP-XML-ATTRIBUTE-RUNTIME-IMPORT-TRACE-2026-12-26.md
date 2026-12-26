# WordXP XML Attribute Runtime Import Trace — 2026-12-26

## Scope

This note records the completed WordXP COM-helper and explicit-FieldId CI artifacts for head `3e127126c0f6669081a88038d0f07a0b28038823`. It does not claim that the Linux signature-image defect is fixed. The trace is limited to the supplied `EmwatMethods.bpl1` binary and its TD32/PE metadata.

## Runtime import resolution

The bounded helper disassembly shows that the WordXP helper addresses are import thunks, not standalone implementations:

| Thunk | IAT slot | Resolved import |
|---|---:|---|
| `0x00403510` | `0x0062F3A0` | `rtl230.bpl!System.Variants.VarFromDisp` |
| `0x00403488` | `0x0062F3E4` | `rtl230.bpl!@System@Variants@@DispInvoke$qp8TVarDatarx8TVarDatap16System@TCallDescpv` |
| `0x00403480` | `0x0062F3E8` | `rtl230.bpl!@System@Variants@@VarClr$qqrr8TVarData` |
| `0x00403528` | `0x0062F394` | `rtl230.bpl!@System@Variants@@OleVarFromVar$qqrr8TVarDatarx8TVarData` |
| `0x0044B488` | `0x006302EC` | `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@GetAttributeNodes$qqrv` |
| `0x0044B4C0` | `0x006302D0` | `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@SetAttribute$qqrx20System@UnicodeStringrx17System@OleVariant` |
| `0x0044B4D8` | `0x006302C4` | `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@GetChildNodes$qqrv` |
| `0x00401430` | `0x0062EC40` | `rtl230.bpl!@System@@IntfCast$qqrr44System@%DelphiInterface$17System@IInterface%x44System@%DelphiInterface$17System@IInterface%rx5_GUID` |

The authoritative crosswalk for Delphi BPL package thunks is the package descriptor walk in `.idata`, produced by `tools/scan_bpl_package_imports.py`; the ordinary PE import-directory/pefile `entry.address` view is a separate diagnostic and must not be treated as the BPL package IAT map. The completed signature-XML artifact (run `51998979859`, artifact `17932396004`) records the package-descriptor mappings below. The WordXP helper workflow now invokes the same package-table parser and labels its generic PE import view as non-authoritative for BPL thunk resolution.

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

1. Re-run the WordXP COM helper workflow and verify the `.idata` package-descriptor crosswalk for the listed helper thunks; keep the generic PE import-directory diagnostic separate.
2. Resolve the XML helper call semantics with receiver/interface evidence, then trace the exact metadata producer into the `GetXmlFieldInfo` / image-field consumer path.
3. Continue the same-document metadata-to-anchor crosswalk before changing Linux Writer image placement.

## Full TD32 getter/setter body cross-check (2026-12-27)

The successful FieldId DOM crosswalk artifact provides complete TD32 procedure bodies for both XML modules. It confirms the asymmetry at the call-site level in both modules:

| Module | Getter body | Getter key pointer | Setter body | Setter key pointer |
|---|---:|---:|---:|---:|
| WordConfigRequestXML | 0x00479200 | 0x00479278 = UTF-16LE type | 0x00479284 | 0x0047932C = UTF-16LE fieldId |
| WordRequestXML | 0x0061AFD0 | 0x0061B048 = UTF-16LE type | 0x0061B054 | 0x0061B0FC = UTF-16LE fieldId |

Both getter bodies call 0x0044B4C0 with the key pointer resolving to type. Both setter bodies call 0x0044B488 to obtain attribute-node access, then pass the fieldId key pointer through the subsequent interface calls. This repeats the same getter/setter key mismatch in two independently compiled XML modules.

The exact conclusion is limited: the getter implementation passes the literal type to helper 0x0044B4C0, while the setter implementation passes fieldId to its attribute-node mutation path. The getter's returned value is not thereby proven to be the semantic FieldId, and the helper 0x0044B4C0 is not assigned a source-level XML method name by this evidence alone. The discrepancy remains open until the helper receiver and XML node implementation are traced.

The artifact also shows that the literal keys are embedded as UTF-16LE data immediately before their associated TD32 procedure bodies. This is stronger than interpreting the generic PE import-directory table, but it does not resolve whether a producer or wrapper normalizes the two names elsewhere.

### Implementation guardrail

Do not use the Get_FieldId getter result as a trusted signer or image identity merely because the TD32 symbol says Get_FieldId. Do not replace the setter key, or change any XML field interpretation, based on this mismatch. Keep the XML attribute, interface property, native signText comparison, and Writer anchor identities as separate evidence domains until a same-document producer/consumer chain proves their equivalence.
