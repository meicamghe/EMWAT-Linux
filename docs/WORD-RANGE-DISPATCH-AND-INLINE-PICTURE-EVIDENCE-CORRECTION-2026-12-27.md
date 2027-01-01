# Word Range dispatch and inline-picture evidence correction — 2026-12-27

## Scope and source
- Repository: `meicamghe/EMWAT-Linux`
- Branch: `fix/signature-sign-data-path-contract-20261219`
- Trace source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`
- XML trace artifact: `17964329719`, workflow run `52080699472`
- WordXP dispatch artifact: `17963524693`, workflow run `52080699462`
- Both trace jobs completed successfully on the same source head.

## Confirmed Document.Range overload correspondence
The WordXP wrapper `TWordDocument.Range(var Start: OleVariant; var End: OleVariant)` is TD32 procedure `0x004314D0–0x0043154F`. At `0x00431519`, it dispatches through slot `+0x2C8` on the default `_Document` interface obtained by `0x0042ABA0`. The one-argument overload at `0x00431454–0x004314CF` dispatches through the same slot at `0x0043149A`.

In `GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`), call `0x004BE8E0` dispatches through `+0x2C8` on the saved WordXP document receiver and supplies two local arguments plus an output-interface local. This is a strong, direct wrapper-to-call-site match for the two-argument `Document.Range(Start, End)` overload. The exact runtime IID of the returned Range interface is not independently emitted by this trace and remains to be cross-checked against the typelib interface map.

## Inline picture insertion: do not overstate
The latest XML artifact's TD32 symbol search for `get_inlineshapes`, `addpicture`, `insertpicture`, and `inlineshape` finds only:
- `0x0042CA50`, a wrapper labelled `TWordDocument.Get_InlineShapes`;
- `0x0050A29C`, `TfrmImageTools.InsertPicture`, which belongs to the ImageEn image-tools UI, not the Word document insertion path.

The body at `0x0042CA50` obtains the default interface, converts it to a variant, then invokes generic `DispInvoke` using descriptor data at `0x0042CACC`. Prior descriptor crosswalk work identifies that descriptor as an AttachedTemplate property-put descriptor, so the TD32 method label is not reliable evidence of an InlineShapes getter.

The latest `GetXmlFieldInfo` body does show a Range-shaped dispatch and later calls on a returned interface at slots `+0x164` and `+0x34`, but those receiver methods have not been identified by exact IID/typelib signature. No verified `InlineShapes.AddPicture` call is established by these artifacts. A generic Automation dispatch may still exist elsewhere, so absence from this narrow symbol/body scan is not proof the application never inserts pictures.

## TDocumentCProperty
The class VMT is `0x004B05A8`, instance size `0x1C`, with no implemented COM interface table. Its RTTI field table exposes two named members, `Index` and `Prop`. The dictionary methods traced around `0x004D348C`–`0x004D3D84` are generic `TDictionary<UnicodeString,TDocumentCProperty>` infrastructure, not proof of the semantic contents or a picture insertion API. A prior offset-reference scan found no TD32 methods directly referencing the candidate object offsets, so the value record's field semantics remain unresolved.

## Implementation consequence
Keep the Linux signature-image path fail-closed. Do not equate the generated JPEG path list with a Word InlineShape, and do not update a Writer Graphic/TextFrame anchor until a same-document Word field → JPEG → picture/range → Writer anchor association is proven. Preserve the existing `skipped_no_exact_mapping` behavior.

## Next trace targets
1. Resolve the Range return interface IID at `GetXmlFieldInfo:0x004BE8E0` using the WordXP typelib and wrapper descriptors.
2. Identify the exact receiver IID for the subsequent `+0x164` and `+0x34` calls, then crosswalk their signatures.
3. Search generic `DispInvoke` descriptor tables and dynamic Automation calls around the native path-list loop for a real `InlineShapes.AddPicture` invocation, without relying on TD32 labels alone.
4. Only then attempt a field/result/shape/Writer-anchor join.


## Superseding update — exact WordXP typelib and staged AddPicture frame (2026-12-27)

The earlier conclusion above that no verified \`InlineShapes.AddPicture\` call was established is superseded for the later callsite at \`0x004BED60/0x004BED74\`. The exact generated Office 10 \`WordXP.pas\` from \`MSWORD.OLB\` (2003-12-11) declares:

- Word \`Range\` IID \`0002095E-0000-0000-C000-000000000046\`: \`Get_InlineShapes\` is method index 82, offset \`+0x164\`.
- Word \`InlineShapes\` IID \`000209A9-0000-0000-C000-000000000046\`: \`AddPicture\` is method index 6, offset \`+0x34\`.
- Word \`InlineShape\` IID \`000209A8-0000-0000-C000-000000000046\`: \`Select\` is method index 28, offset \`+0x8C\`.

The caller pre-stages AddPicture's hidden result pointer, three optional OleVariant arguments, and the generated WideString FileName below the Range getter's own output pointer. The getter consumes its own output pointer; the lower arguments remain for the immediate InlineShapes.AddPicture call. This resolves the apparent signature mismatch noted in the original artifact review.

The confirmed later call chain is:

\`Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, LinkToFile, SaveWithDocument, Range) → InlineShape.Select\`.

This update is scoped to the \`0x004BED60/0x004BED74\` call sequence. The distinct earlier callsite at \`0x004BE6C7\` described in the Word COM image-consumer note remains separately unresolved until its own receiver and stack frame are crosswalked. Neither callsite resolution proves the final Word InlineShape-to-Writer graphic/anchor identity. Production Writer mutation remains fail-closed.

See [\`WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md\`](WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md) and [\`WORD-RANGE-INLINESHAPES-SLOT-ORDER-CROSSCHECK-2026-12-27.md\`](WORD-RANGE-INLINESHAPES-SLOT-ORDER-CROSSCHECK-2026-12-27.md) for the full member-order and stack evidence.
