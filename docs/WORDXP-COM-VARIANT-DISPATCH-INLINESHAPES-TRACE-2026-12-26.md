# WordXP COM Variant Dispatch and InlineShapes Acquisition Trace — 2026-12-26

## Scope and evidence

This note records the completed GitHub Actions run for commit `3e127126c0f6669081a88038d0f07a0b28038823`:

- Workflow: `EMWAT WordXP COM helper trace`
- Run: `51996464292`
- Artifact: `emwat-wordxp-com-helper-trace`
- Input binary: `analysis-input/EmwatMethods.bpl1`

The procedure body for `TWordDocument.Get_InlineShapes` is TD32-bounded at `0x0042CA50–0x0042CAE3`. The four helper addresses below are linker import thunks, not standalone Delphi procedure bodies.

## Import-thunk resolution

The thunk instructions and the PE import directory establish these mappings:

| Thunk VA | IAT slot VA | Imported symbol |
|---|---:|---|
| `0x00403510` | `0x0062F3A0` | `rtl230.bpl!System.Variants.VarFromDisp` |
| `0x00403488` | `0x0062F3E4` | `rtl230.bpl!System.Variants.DispInvoke` |
| `0x00403480` | `0x0062F3E8` | `rtl230.bpl!System.Variants.VarClr` |
| `0x00403528` | `0x0062F394` | `rtl230.bpl!System.Variants.OleVarFromVar` |

The workflow's first IAT-resolution output reported `0x0062F3A0` as not found. An independent bounded parse of the same PE's normal import directory resolves that exact FirstThunk slot to `VarFromDisp`. This is an evidence-generation defect in the workflow's import reporting, not an unresolved binary import; the workflow should be hardened to derive slot addresses from each import descriptor's `FirstThunk` plus thunk index.

Other XML runtime imports resolved in the same artifact:

- `0x006302EC`: `xmlrtl230.bpl!Xml.Xmldoc.TXMLNode.GetAttributeNodes`
- `0x006302D0`: `xmlrtl230.bpl!Xml.Xmldoc.TXMLNode.SetAttribute`
- `0x006302C4`: `xmlrtl230.bpl!Xml.Xmldoc.TXMLNode.GetChildNodes`

## Exact Get_InlineShapes call sequence

Within `TWordDocument.Get_InlineShapes`:

1. `0x0042CA73` calls `0x0042ABA0` to obtain the wrapped document interface into the local at `[ebp-0x14]`.
2. `0x0042CA7E` calls thunk `0x00403510`. Immediately before the call, EDX contains that interface and EAX points to the local variant at `[ebp-0x10]`. The imported `VarFromDisp` symbol identifies this as constructing a Variant from an IDispatch interface.
3. `0x0042CA99` calls thunk `0x00403488`; its imported target is `DispInvoke`. The call is supplied with the local variant, a call descriptor at `0x0042CACC`, and four values from the caller-provided argument record.
4. `0x0042CAB9` calls thunk `0x00403480`; its imported target is `VarClr`, clearing the local variant during cleanup.
5. The adjacent thunk `0x00403528` resolves to `OleVarFromVar`; it is not called by this particular bounded Get_InlineShapes body.

## What this proves—and what it does not

- The WordXP wrapper obtains an `IDispatch`-backed Variant and uses Delphi's `DispInvoke` machinery for late-bound COM dispatch.
- The call descriptor bytes at `0x0042CACC` are the next concrete evidence needed to identify the dispatched member and argument/result contract. The wrapper's method name alone is not enough to assert that the target is `InlineShapes`, `AddPicture`, or `InsertPicture`.
- The body does not contain a direct `call [vtable + displacement]` for this operation.
- This trace does not prove that the operation inserts, replaces, or persists a signature image, and it does not establish a mapping from `signData` segments to Writer graphics.
- No Writer image mutation is justified by this evidence.

## Next trace

Decode the `TCallDesc` data at `0x0042CACC` using the Delphi RTL call-descriptor layout from the matching RTL version, then trace the argument/result Variant lifecycle and the caller-side use of the returned value. Keep member-name identification tied to the descriptor's actual encoded data, not inferred from the wrapper name or a VTable offset.
