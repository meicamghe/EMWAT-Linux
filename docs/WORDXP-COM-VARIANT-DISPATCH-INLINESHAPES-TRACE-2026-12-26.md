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
