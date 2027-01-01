# WordXP COM Variant Dispatch: Get_InlineShapes Label vs AttachedTemplate Descriptor — 2026-12-26

## Scope and evidence

This note records the completed GitHub Actions run for commit `3e127126c0f6669081a88038d0f07a0b28038823`:

- Workflow: `EMWAT WordXP COM helper trace`
- Run: `51996464292`
- Artifact: `emwat-wordxp-com-helper-trace`
- Input binary: `analysis-input/EmwatMethods.bpl1`

The procedure body for `TWordDocument.Get_InlineShapes` is TD32-bounded at `0x0042CA50–0x0042CAE3`. The four helper addresses below are linker import thunks, not standalone Delphi procedure bodies.

## Import-thunk resolution

The thunk instructions and the Delphi BPL `.idata` package-descriptor crosswalk (`tools/scan_bpl_package_imports.py`) establish these mappings:

| Thunk VA | IAT slot VA | Imported symbol |
|---|---:|---|
| `0x00403510` | `0x0062F3A0` | `rtl230.bpl!System.Variants.VarFromDisp` |
| `0x00403488` | `0x0062F3E4` | `rtl230.bpl!System.Variants.DispInvoke` |
| `0x00403480` | `0x0062F3E8` | `rtl230.bpl!System.Variants.VarClr` |
| `0x00403528` | `0x0062F394` | `rtl230.bpl!System.Variants.OleVarFromVar` |

The workflow's first generic PE import-directory output reported `0x0062F3A0` as not found. The authoritative Delphi BPL `.idata` package-descriptor scan resolves that package IAT slot to `VarFromDisp`. A separate generic PE import-directory parse can produce a different table and must not be substituted for the BPL package import descriptors. The WordXP helper workflow now invokes the same package-specific scanner and preserves the generic PE view only as a labelled diagnostic.

Other XML runtime imports resolved in the same artifact:

- `0x006302EC`: `xmlrtl230.bpl!Xml.Xmldoc.TXMLNode.GetAttributeNodes`
- `0x006302D0`: `xmlrtl230.bpl!Xml.Xmldoc.TXMLNode.SetAttribute`
- `0x006302C4`: `xmlrtl230.bpl!Xml.Xmldoc.TXMLNode.GetChildNodes`

## Exact Get_InlineShapes-labelled call sequence

Within `TWordDocument.Get_InlineShapes`:

1. `0x0042CA73` calls `0x0042ABA0` to obtain the wrapped document interface into the local at `[ebp-0x14]`.
2. `0x0042CA7E` calls thunk `0x00403510`. Immediately before the call, EDX contains that interface and EAX points to the local variant at `[ebp-0x10]`. The imported `VarFromDisp` symbol identifies this as constructing a Variant from an IDispatch interface.
3. `0x0042CA99` calls thunk `0x00403488`; its imported target is `DispInvoke`. The call is supplied with the local variant, a call descriptor at `0x0042CACC`, and four values from the caller-provided argument record.
4. `0x0042CAB9` calls thunk `0x00403480`; its imported target is `VarClr`, clearing the local variant during cleanup.
5. The adjacent thunk `0x00403528` resolves to `OleVarFromVar`; it is not called by this particular bounded Get_InlineShapes body.

## Descriptor layout and a stronger symbol/dispatch mismatch

The bytes are consistent with the documented Delphi `TCallDesc` prefix: `CallType`, `ArgCount`, `NamedArgCount`, followed by `ArgTypes`; the zero-terminated member name follows the argument-type bytes. Embarcadero documents those fields in [System.TCallDesc](https://docwiki.embarcadero.com/Libraries/Alexandria/en/System.TCallDesc). Microsoft documents the matching Automation invoke flags in [IDispatch::Invoke](https://learn.microsoft.com/en-us/windows/win32/api/oaidl/nf-oaidl-idispatch-invoke).

| Descriptor VA | Prefix | ArgTypes | Embedded member | Interpretation |
|---|---|---|---|---|
| `0x0042CACC` | `04 01 00` | `0C` | `AttachedTemplate` | `DISPATCH_PROPERTYPUT`, one argument, no named arguments |
| `0x0042CA3C` | `01 00 00` | none | `AttachedTemplate` | `DISPATCH_METHOD`, zero arguments, no named arguments |

The `0x0042CA50` body passes the first descriptor to `DispInvoke` with a parameter block based on the caller-provided `ESI` record. Its descriptor therefore describes a one-argument property put to `AttachedTemplate`, not an `InlineShapes` property get. This is a stronger mismatch than the name string alone.

The adjacent symbol `TWordDocument.Set_AttachedTemplate` at `0x0042C9B0` passes the second descriptor (method call, zero arguments) to `DispInvoke`, then converts the result Variant to an OleVariant through `OleVarFromVar` and writes it through its `ESI`-supplied pointer. That implementation shape also does not match a straightforward property setter. Separately, `TWordDocument.Get_AttachedTemplate` at `0x0042C958` uses a direct interface call at `[vtable + 0x154]`.

Thus three adjacent TD32 labels and their dispatch/argument behavior do not form a self-consistent getter/setter pair. The next step is to map these procedure addresses to the actual `TWordDocument` class/interface VMT slots and inspect the imported type-library declarations or equivalent RTTI before assigning source-level method names.

## What this proves—and what it does not

- The WordXP wrapper obtains an `IDispatch`-backed Variant and uses Delphi's `DispInvoke` machinery for late-bound COM dispatch.\n- The call descriptor passed by the `Get_InlineShapes`-labelled body is a one-argument `DISPATCH_PROPERTYPUT` to `AttachedTemplate`; this contradicts the symbol label and blocks an `InlineShapes` interpretation until reconciled.\n- The neighboring `Set_AttachedTemplate`-labelled body instead dispatches a zero-argument method named `AttachedTemplate` and copies the returned Variant to its supplied output pointer; this also needs VMT/type-library reconciliation.
- The call descriptor at `0x0042CACC` begins with these bytes and text:\n\n```text\n04 01 00 0c 41 74 74 61 63 68 65 64 54 65 6d 70 6c 61 74 65 00\n                  A  t  t  a  c  h  e  d  T  e  m  p  l  a  t  e\n```\n\nThe embedded member-name text is `AttachedTemplate`, despite the TD32 symbol label `TWordDocument.Get_InlineShapes`. The descriptor's exact RTL field layout and the meaning of the leading bytes still need to be checked against the matching Delphi RTL; however, because this pointer is passed directly to `DispInvoke`, the mismatch is strong evidence that this body must not yet be described as an `InlineShapes` property getter. The adjacent symbol index independently lists `Get_AttachedTemplate` at `0x0042C958` and `Set_AttachedTemplate` at `0x0042C9B0`. The next discriminating trace is to compare their dispatch descriptors and call-site argument/result handling. Until that is done, do not infer `InlineShapes`, `AddPicture`, or `InsertPicture` from the `Get_InlineShapes` symbol name.
- The body does not contain a direct `call [vtable + displacement]` for this operation.
- This trace does not prove that the operation inserts, replaces, or persists a signature image, and it does not establish a mapping from `signData` segments to Writer graphics.
- No Writer image mutation is justified by this evidence.

## Next trace

Decode the `TCallDesc` data at `0x0042CACC` using the Delphi RTL call-descriptor layout from the matching RTL version, then trace the argument/result Variant lifecycle and the caller-side use of the returned value. Keep member-name identification tied to the descriptor's actual encoded data, not inferred from the wrapper name or a VTable offset.

## Root XML document interface: complete method-slot crosswalk (2026-12-27)

The LoadDocument IntfCast at 0x004B7939 stores IID 12f16c52-65a9-4a8d-b52b-8b9945407aa3 at TWordViwer+0x40. The exact IID entry in the generated Delphi interface tables identifies TXMLWorddocumentType, VMT 0x00474074, interface VTable 0x00473F28, IOffset 0x50. This is the root XML-document interface, not the fields collection itself.

The VTable non-IUnknown slots map to the following thunk targets and TD32-bounded implementation bodies. Method labels below are actual BPL symbols, not names inferred from slot offsets.

| Root interface slot | Thunk | Implementation | TD32 symbol |
|---:|---:|---:|---|
| +0xAC | 0x00473D81 | 0x00477584 | TXMLWorddocumentType.Set_Status |
| +0xB0 | 0x00473D89 | 0x004776C4 | TXMLWorddocumentType.Set_ViewMode |
| +0xB4 | 0x00473D91 | 0x0047780C | TXMLWorddocumentType.Get_Settings |
| +0xB8 | 0x00473D99 | 0x004778C8 | TXMLWorddocumentType.Get_Fields |
| +0xBC | 0x00473DA1 | 0x00477980 | TXMLWorddocumentType.Get_Optionalattributes |
| +0xC0 | 0x00473DA9 | 0x00477A34 | TXMLWorddocumentType.Get_Requestedtypes |
| +0xC4 | 0x00473DB1 | 0x00477B00 | TXMLPermissionType.Get_AllowPrint |
| +0xC8 | 0x00473DB9 | 0x0047763C | TXMLWorddocumentType.Get_ViewMode |
| +0xCC | 0x00473DC1 | 0x00477780 | TXMLWorddocumentType.Get_Permission |

The thunk performs interface-pointer adjustment (add eax, -0x50) and jumps to the implementation. The three slots previously singled out (+0xAC, +0xC0, +0xC4) are only a subset of the root interface nine non-IUnknown methods.

### XML property names and returned interface identities

- Get_Settings reads the XML property name at 0x004778A0 and casts the returned node interface using the IID at 0x004778B8. The interface table contains TXMLSettingsType, IID e65cee08-bf03-4c26-b182-c36692386a5e; the raw constant crosswalk is retained in the CI artifact for byte-level confirmation.
- Get_Fields reads the property name at 0x0047795C and casts using the IID at 0x00477970. The interface table independently identifies TXMLFieldsType / IXMLFieldsType, IID 390ad4ca-ed8f-4420-adc5-3fd8b419a94e, VTable 0x00474CBC, IOffset 0x70. The exact property-string/IID byte crosswalk is being captured by the expanded workflow rather than assumed from the symbol.
- The procedure symbol Get_Requestedtypes at 0x00477A34 reads the UTF-16LE property name optional-attributes at 0x00477AC8 and passes IID bytes at 0x00477AF0 to IntfCast. Those bytes decode to b45cd017-bc56-4543-af3f-78feb12719d8, which the interface table maps to TXMLOptionalattributesType. The symbol name, XML property name, and returned interface type do not agree semantically; preserve this discrepancy instead of renaming the method or treating it as the requested-types collection.
- The procedure symbol TXMLPermissionType.Get_AllowPrint at 0x00477B00 reads the UTF-16LE property name requested-types at 0x00477B94 and casts with IID bytes at 0x00477BB4. Those bytes decode to db55766a-d3ce-41fe-9c3d-e7a5b299f22d, mapped by the interface table to TXMLRequestedtypesType. Its placement in the root document VTable and its TD32 owner symbol are both preserved as observed; this is not enough to rename the method or claim it is a permission getter.

The root Get_Optionalattributes and Get_Settings / Get_Fields property and IID constants are being extracted from the BPL in the expanded WordXP helper artifact. Until those bytes and their exact interface-table matches are available, no inferred child-interface mapping is promoted to a verified result.

### Consequence for signature-image tracing

The root interface is now distinguishable from the nested fields collection. The next exact boundary is the Get_Fields return value and its IXMLFieldsType collection methods, followed by the TXMLFieldType item interface (cbe7001d-902b-4edd-80a7-048e49c6bbd6). This narrows the XML-side route to field items, but does not establish that a particular field item is a signData segment, a Word image field, or a Writer graphic. No image mutation or signer identity assignment is justified by this crosswalk.

## Correction: root-interface symbols do not name the XML child property (2026-12-27)

The expanded helper artifact decodes the referenced constants and exposes a systematic mismatch between several TD32 method symbols and the actual XML property/IID pair passed to IntfCast. The previous subsection's symbol-name-based labels for Get_Settings / Get_Fields / Get_Optionalattributes / Get_Requestedtypes must not be used as the property crosswalk. The verified procedure-address crosswalk is:

| TD32 implementation symbol | XML property UTF-16LE | IID passed to IntfCast | Interface-table class |
|---|---|---|---|
| TXMLWorddocumentType.Get_Settings (0x0047780C) | permission | 98be10e5-1f57-4bd5-a26d-9206ac14dfc5 | TXMLPermissionType |
| TXMLWorddocumentType.Get_Fields (0x004778C8) | settings | e65cee08-bf03-4c26-b182-c36692386a5e | TXMLSettingsType |
| TXMLWorddocumentType.Get_Optionalattributes (0x00477980) | fields | 390ad4ca-ed8f-4420-adc5-3fd8b419a94e | TXMLFieldsType |
| TXMLWorddocumentType.Get_Requestedtypes (0x00477A34) | optional-attributes | b45cd017-bc56-4543-af3f-78feb12719d8 | TXMLOptionalattributesType |
| TXMLPermissionType.Get_AllowPrint (0x00477B00; root VTable slot +0xC4) | requested-types | db55766a-d3ce-41fe-9c3d-e7a5b299f22d | TXMLRequestedtypesType |

Therefore the root VTable symbol labels and XML child-property semantics are not interchangeable. The procedure symbol Get_Fields does not, in this observed implementation, fetch the XML property named fields; it fetches settings and casts to TXMLSettingsType. The property fields is reached by the body whose TD32 symbol is Get_Optionalattributes. Preserve both labels in reports and use the raw property bytes plus IID/interface-table match for semantic interpretation.

Two additional root procedures still need their literal crosswalk:

- Get_ViewMode at 0x0047763C calls helper 0x0044B4C0 with key pointer 0x004776B4; the current artifact decodes that pointer as status. This is another symbol/property mismatch.
- Set_ViewMode at 0x004776C4 writes through helper 0x0044B488 using key pointer 0x0047776C. Get_Permission at 0x00477780 calls helper 0x0044B4C0 with key pointer 0x004777F8. The expanded helper workflow now captures both constants; their values are not assigned here before that artifact is available.

### Fields collection to item boundary

The interface table identifies IID 390ad4ca-ed8f-4420-adc5-3fd8b419a94e as IXMLFieldsType / TXMLFieldsType, VTable 0x00474CBC, IOffset 0x70. Its tail slots +0xC0, +0xC4, and +0xC8 point respectively to the bounded bodies at 0x00478338 (TXMLFieldsType.Add), 0x004783DC (TXMLFieldsType.Insert), and 0x00478444 (TD32 symbol TXMLFieldType.Get_Id). The 0x00478444 body calls an internal interface slot +0x20 and then IntfCast with a GUID pointer at 0x004784A8. The new helper artifact explicitly decodes the Add/Insert/Get_Id GUID constants so the returned item interface can be matched byte-for-byte to IXMLFieldType rather than assumed from the method label.

This is now the most direct XML route to validate: root procedure 0x00477980 reads property fields and casts to IXMLFieldsType; the collection's Get_Id path then appears to return a typed field item. The returned IID remains pending byte-level confirmation from the expanded artifact. Do not yet equate the collection lookup key with signText, signData segment ID, or Writer anchor identity.

## Verified IXMLFieldsType collection-to-item IID chain (2026-12-27)

The successful WordXP helper artifact now decodes all three GUID constants referenced by the TXMLFieldsType collection procedures. Each raw 16-byte value is exactly cbe7001d-902b-4edd-80a7-048e49c6bbd6, the IID recorded for IXMLFieldType / TXMLFieldType:

| IXMLFieldsType VTable slot | TD32 body | Symbol | IntfCast IID at | Decoded IID |
|---:|---:|---|---:|---|
| +0xC0 | 0x00478338 | TXMLFieldsType.Add | 0x004783CC | IXMLFieldType |
| +0xC4 | 0x004783DC | TXMLFieldsType.Insert | 0x00478434 | IXMLFieldType |
| +0xC8 | 0x00478444 | TXMLFieldType.Get_Id (TD32 symbol) | 0x004784A8 | IXMLFieldType |

This is a byte-verified collection-to-item interface boundary: the root procedure at 0x00477980 reads XML property fields and IntfCasts to IXMLFieldsType (IID 390ad4ca-ed8f-4420-adc5-3fd8b419a94e); the IXMLFieldsType tail methods above all return an interface whose IID is IXMLFieldType. The +0xC8 body receives an input through EDX, calls the collection's internal +0x20 method, and casts that result to IXMLFieldType. The TD32 label Get_Id is preserved, but the exact key semantics are not inferred solely from the symbol.

The IXMLFieldType interface table then exposes the per-item configuration accessors, including Mimetype, Encryption, Separator, Concator, ParamId, and IsNew. This is the XML-side object that carries the metadata used by the native signData decoder. It does not yet prove the corresponding Word Field object or Writer anchor.

Implementation distinction: Python WordField.field_id is read from the XML field node's id attribute. It is not read from the separate TXMLAttributeType.Get_FieldId getter, whose getter/setter key mismatch is documented in WORDXP-XML-ATTRIBUTE-RUNTIME-IMPORT-TRACE. Keep XML field id, XML attribute fieldId, native paramId, signText metadata, Word Field identity, and Writer anchor identity as separate values unless the native call chain explicitly connects them.

## Remaining root string-property constants resolved (2026-12-27)

The same successful artifact resolves the remaining two key constants and confirms the getter/setter symbol mismatch:

| TD32 body | Symbol | XML property key | Operation observed |
|---:|---|---|---|
| 0x00477584 | TXMLWorddocumentType.Set_Status | status | setter path via 0x0044B488 |
| 0x0047763C | TXMLWorddocumentType.Get_ViewMode | status | getter path via 0x0044B4C0 |
| 0x004776C4 | TXMLWorddocumentType.Set_ViewMode | viewMode | setter path via 0x0044B488 |
| 0x00477780 | TXMLWorddocumentType.Get_Permission | viewMode | getter path via 0x0044B4C0 |

Thus Get_ViewMode reads status, while Get_Permission reads viewMode; the method symbols do not describe the property keys in these two getter bodies. The raw UTF-16LE constants are authoritative for the observed key, and the TD32 names remain source-symbol labels only. The prior note that the latter two constants were pending is superseded by this verified artifact.
