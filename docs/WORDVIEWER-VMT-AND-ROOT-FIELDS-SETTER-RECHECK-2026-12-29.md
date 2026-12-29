# TWordViewer VMT slot and root Fields setter recheck — 2026-12-29

## Provenance

- PR: #81
- Initial source head: `61325236ced51068954e523046f6bff2c7db4d56`
- Initial workflow: `EMWAT TWordViewer VMT slot trace`
- Initial run: `52458967125`
- Initial artifact: `18117654268` (`emwat-twordviewer-vmt-slot-trace`)
- Follow-up source head: `677a6d3c2eee88ba31a342e510c02a5af82055b2`
- Follow-up workflow run: `52470527238`
- Follow-up artifact: `18122868414` (`emwat-twordviewer-vmt-slot-trace`)

This is a static PE/TD32 boundary analysis. It is not a runtime COM/Word capture.

## Concrete class VMT and constructor dispatch

The inspector candidate is `0x004B10A4`. Its negative-offset fields include:

- self-pointer field at `VMT-0x58 = 0x004B104C`, containing `0x004B10A4`;
- method-table pointer `0x004B15E0`;
- field-table pointer `0x004B112E`;
- class-name pointer `0x004B15F6`, whose shortstring is `TWordViwer`;
- instance size `0x11C`;
- parent pointer `0x0062EEA4`.

The follow-up constructor trace adds an independent receiver/class-reference check. In `LoadDocument` at `0x004B78E4–0x004B78E9`, the code loads the dword at `0x004B104C` into EAX, sets DL to 1, and calls `0x004D0D24`. This is the Delphi class-constructor dispatch shape. The loaded class reference is therefore `0x004B10A4`, matching the VMT self-pointer and the class metadata above.

The published method table at `0x004B15E0` independently names:

- `Create` at `0x004D0D24`;
- `Destroy` at `0x004D1148`.

The `LoadDocument` class-constructor call corroborates the method-table `Create` target. Accordingly, the earlier statement that `0x004B10A4` was merely an unvalidated class-name/header candidate is superseded: the class-reference, self-pointer, class metadata, and constructor call now agree that `0x004B10A4` is the concrete `TWordViwer` class VMT pointer.

### Remaining VMT slot discrepancy

The raw positive slot values from `+0x00` through `+0x5C` still do not decode as ordinary mapped PE/TD32 procedure starts. In particular, slot `+0x38` is `0x0F7C0000`, which is not mapped to a file-backed PE procedure. This does **not** invalidate the independently corroborated class VMT pointer; it means the positive-slot interpretation/target remains unresolved and no semantic method name may be assigned to that raw value yet.

There is also a symbol-name conflict:

- the published method table names `0x004D1148` as `Destroy`;
- the TD32 procedure index labels the same address `TWordViwer.AddXmlWordConfigFieldsToDic`.

The current trace does not resolve that conflict. The new workflow therefore traces the full procedure and direct callers at `0x004D1148`, alongside the method-table Create target `0x004D0D24`. Do not choose either name as the implementation truth until the procedure body/callers and method-table dispatch are reconciled.

A separate procedure at `0x004D08B4` is TD32-labelled `$bctr` and has a direct caller in `ShowRecAndCcOptionForm`; it is not the published `Create` target. Keep its semantics unnamed.

## Follow-up procedure-body reconciliation (run 52472958899)

The follow-up artifact `18125135446` adds the procedure body for the published method-table Destroy target:

- The class method table still names `0x004D1148` as `Destroy`.
- TD32 still labels the procedure at that exact address `TWordViwer.AddXmlWordConfigFieldsToDic`.
- The procedure body releases/clears multiple owned fields and subobjects (including instance offsets `+0x74`, `+0x8C` through `+0x9C`, and `+0x64` through `+0x6C`), then runs the final self-cleanup path. This body shape is consistent with the published Destroy role, not with a routine that adds XML dictionary entries.
- The direct-call scan finds no direct CALL xrefs to `0x004D1148`; that is compatible with a destructor reached through VMT dispatch and does not disprove the method-table entry.

The evidence therefore supports the method-table name `Destroy` and indicates that the TD32 symbol label at `0x004D1148` is misleading/stale. Keep the distinction explicit: the method-table entry and cleanup body support destructor semantics; the TD32 name is not accepted as the semantic method name.

The same run confirms that the `+0x38` raw value `0x0F7C0000` remains unmapped, so the separate positive-slot discrepancy is still open. The class-reference/Create path remains independently corroborated by `LoadDocument` loading `[0x004B104C]` and calling `0x004D0D24` with `DL=1`, matching the method-table `Create` entry.

## Root Fields setter recheck

The workflow inspected candidate helper `0x0044B568`, used in the existing LoadDocument root-Fields setter hypothesis, with:

- a TD32 procedure trace;
- a bounded PE target/call-boundary trace;
- a direct-caller scan.

Results from the prior run:

- TD32 procedure matches: **zero**;
- direct callsites to `0x0044B568`: **zero**.

The address is therefore not confirmed as a directly called procedure by this evidence. It may be an interior/shared-code target, an incorrectly recovered address, or a call path requiring a different boundary; this run does not distinguish those possibilities.

## Impact on the Linux implementation

- Keep the `letterImages` consumer-to-viewer-method join provisional until the `Destroy` symbol conflict and relevant virtual slot dispatch are resolved.
- Do not infer signer identity, image identity, or Writer anchor identity from this VMT analysis.
- Keep production Writer graphic mutation fail-closed.
- The independent signData path remains distinct from the `letterImages` TIFF path. Its `TImageEnIO` dynamic call at selector `-20` is not yet named; do not identify it as `LoadFromFileAuto` until the matching `PKIECtrl23.bpl` dynamic-method metadata or a runtime trace confirms the method.
- The native caption rasterizer and exact Word Range/Writer anchor association remain open.

## Next bounded targets

1. Reconcile the published `Destroy` method-table entry at `0x004D1148` with its TD32 label and traced procedure body/callers.
2. Resolve why the positive slot array, especially `+0x38`, does not map to ordinary PE/TD32 procedure starts despite the corroborated class VMT pointer.
3. Trace the root Fields setter from a verified caller and follow its actual call target; do not promote `0x0044B568` without a caller/procedure match.
4. Only then resume the `letterImages` consumer join.

No runtime behavior, production Writer mutation, package, offline installer, or Release was changed by this trace.


## Root interface identity from LoadDocument IntfCast (2026-12-29)

The completed XML trace run `52473940144`, artifact `18126085911`, decodes the GUID constant at `0x004B8348` used by the `LoadDocument` IntfCast:

- Raw bytes: `52 6c f1 12 a9 65 8d 4a b5 2b 8b 99 45 40 7a a3`.
- IID: `12f16c52-65a9-4a8d-b52b-8b9945407aa3`.
- Interface: `IXMLWorddocumentType` in `WordConfigRequestXML`.
- Implementing class: `TXMLWorddocumentType`, VMT `0x00474074`, interface VTable `0x00473F28`, IOffset `0x50`.

This is the interface assigned to `TWordViwer +0x40` by the LoadDocument path. The same field is subsequently read through interface slots `+0xAC` and `+0xC4`. These slot entries are adjustment thunks at `0x00473D81` through `0x00473DB1`; their underlying implementation targets are being traced separately. Do not assign property names to the slots until those implementation bodies are cross-checked.

This root-document interface is distinct from the WordXP `Field` interface and the `IXMLFieldType` argument used by `GetXmlFieldInfo`; it does not change the already-proven accepted-path-list → ProcessWords → AddPicture filename identity.



## Exact PR-head VMT recheck — run 52534221743 (2026-12-29)

The exact-head rerun on `b1f1cf2e1828f7455beb4326acd8749e35963787` uploaded artifact `18149921882` (`emwat-twordviewer-vmt-slot-trace`). It reconfirms:

- Concrete `TWordViwer` VMT candidate: `0x004B10A4`, instance size `0x11C`, class name `TWordViwer`, Destroy method-table entry at `0x004D1148`.
- Its raw `+0x38` slot value remains `0x0F7C0000`, which is outside the file-backed PE image and has no exact TD32 procedure entry. The slot is not semantically resolved.
- The additional purported rebased parent-VMT candidate `0x00632A22` is rejected: its decoded self/parent/slot words are ASCII-like data (`System...` / method-signature bytes), not a coherent Delphi VMT header. It must not be used to rebase the `+0x38` target.
- Therefore the correct conclusion remains unresolved external/invalid slot target, not a recovered parent interface or method. The `+0x38` receiver path in `GetCaptionItemFont` remains open; no new signer or image association follows from this scan.

The parallel WordXP document-dispatch rerun on the same head completed successfully (run `52534221832`, artifact `18151070606`). It reconfirms the distinction between the document-level `TWordDocument.Get_InlineShapes` wrapper and the Range-scoped `Range.Get_InlineShapes → InlineShapes.AddPicture` insertion path. It does not identify a signer-specific InlineShape or a Writer anchor.

The WordXP COM helper rerun also completed successfully (run `52534224173`, artifact `18149578796`); its bounded wrapper and indirect-slot scans did not establish a new semantic target for the unresolved TWordViewer `+0x38` slot. These are static analysis reruns, not Linux runtime validation.
