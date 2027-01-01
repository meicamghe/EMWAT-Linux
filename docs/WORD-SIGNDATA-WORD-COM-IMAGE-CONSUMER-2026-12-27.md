# Word signData image consumer: native COM dispatch crosswalk (2026-12-27)

## Scope

This note follows the JPEG paths produced by `GetCaptionItemFont/ProcessWords` into the native Word-facing consumer. It records exact call sites and argument flow, but does not yet assign method names to the late-bound COM slots.

Evidence source: completed XML trace workflow run `52065417864`, artifact `17958596861`, especially `WordViewer-image-field-consumer-4BCA88.md`, `procedure-004CCDC8.md`, `native-image-field-literals.md`, and `word-picture-interface-slots.md`.

## Sign-field selection during print refresh

`FillImgFldsForPrint` (`0x004CCDC8–0x004CD153`) iterates the Word `Fields` collection:

- `Fields.Count` is read at `0x004CCE15`.
- `Fields.Item(index)` is read at `0x004CCE55`.
- `Field.Code` is obtained at `0x004CCE63`, then `Range.Text` at `0x004CCE71`.
- The extracted field-code text is passed to `FindFieldInActivefields` at `0x004CCE8D`.
- It is also tested by `TRegEx.IsMatch` through thunk `0x004B032C` at `0x004CCEA5`.

The exact regex literal at `0x004CD094` is:

`^sign.*end[0-2]?[0-9]?$`

The matching branch skips that field in this loop. Non-matching fields proceed through the field-list/twin-field logic and can reach `FillTextField` at `0x004CCF04` or `0x004CCF5B`. After the collection loop, the routine calls `Fields.Update` at `0x004CCFBB` (receiver typed as Word `Fields`, no input args, Long result).

## JPEG path handoff into GetXmlFieldInfo

The `TWordViewer` class field table names `+0xE8` as `FieldsList`, `+0xEC` as `ImgFieldsList`, and `+0xF4` as `SignData`. `GetCaptionItemFont` reads `SignData` from `[ESI+0xF4]` and constructs a local `TStringList` of temporary output paths. That local list is passed to `GetXmlFieldInfo` and is the collection consumed by the loop below. The current trace does not yet prove that this local list is the same object as the persistent `TWordViewer+0xEC ImgFieldsList` member.

`GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`) receives the image-path `TStringList` in its stack argument at `[EBP+0x10]`. In the caller `GetCaptionItemFont`, this list is constructed at local `[EBP-0x24]`, populated with the temporary paths returned by `0x004C17CC`, and passed through the call's stack arguments. A separate local dynamic array at `[EBP-0x10]` is cleared by `DynArrayClear` thunk `0x004013F8` and queried by `DynArrayHigh` thunk `0x004013E8`; it is not the path list. The code reads the path-list count at `0x004BE542` and retrieves indexed path strings through its item accessor at `0x004BE69A`.

For each path, the code copies the path into a local string and makes an indirect COM call at `0x004BE6C7`:

- Receiver: interface pointer held in `[EBP-0x0C]`.
- Input: the path string from the image-path collection.
- Output: interface pointer stored in `[EBP-0x4A8]`.
- Follow-up: calls slot `+0x34` on that returned interface at `0x004BE6DB`.

The same receiver/slot family appears earlier in the loop at `0x004BE5C4` and `0x004BE607`, with output interface temporaries `[EBP-0x464]` and `[EBP-0x46C]`. The exact interface type and method names for `+0x164` and the returned object's `+0x28/+0x30/+0x34` calls remain unresolved. The WordXP wrapper named `TWordDocument.Get_Paragraphs` uses document-interface slot `+0x70` (wrapper VA `0x0042B3EC`). Since the `[EBP-0x04]` receiver in this routine is the Word document interface passed from `TWordViewer+0x48`, this makes a `Document.Paragraphs` return type a candidate for `[EBP-0x0C]`. It is not accepted as a final type crosswalk: another TD32-labelled WordXP wrapper, `Get_InlineShapes`, was independently shown to dispatch to `AttachedTemplate` rather than an InlineShapes getter. In addition, the subsequent `+0x164` call's path-string argument does not fit an obvious Paragraphs collection member. Therefore the exact runtime interface and method remain unresolved; this is not a resolved AddPicture mapping.

The routine then obtains another interface chain from `[EBP-0x04]` using slots `+0x20` and `+0x3C` at `0x004BE71C` and `0x004BE72D`. It invokes slot `+0x144` on the resulting interface at `0x004BE740`, passing the literal at `0x004BFA0C`, decoded as a space followed by U+200F RIGHT-TO-LEFT MARK. Immediately after that operation, it logs `image[%d] added.` at `0x004BE76C`.

This is the first direct trace evidence connecting a generated JPEG path to a Word-facing COM object operation followed by the native “image added” diagnostic. It is strong evidence of an image-placement stage, but the current evidence does **not** justify naming slot `+0x164` as `InlineShapes.AddPicture`, `Shapes.AddPicture`, or any other specific method. Likewise, the RTL-marker call at `+0x144` is not yet assigned a method name.

## Important distinctions

- The path passed to the `+0x164` call comes from the image-path collection populated upstream by the native caption/raster path.
- The COM object returned from `+0x164` is retained long enough for a further `+0x34` call; it is not simply a fire-and-forget string setter.
- `Fields.Update` is a separate print-refresh operation. Its presence does not itself identify the insertion method or field-to-image association.
- The regex is a sign-field classifier used by the print-refresh routine; it is not proof of signer identity.
- No evidence here maps a particular JPEG path to a signer, Word Field identity, or LibreOffice Writer anchor.

## Next proof targets

1. Verify the runtime interface identity behind `[EBP-0x04]` and the interface returned by its `+0x70` getter; reconcile the provisional `Document.Paragraphs` crosswalk with the path-bearing `+0x164` call.
2. Resolve the interface returned by the `[EBP-0x04] +0x20` and then `+0x3C` sequence, including the `+0x144` RTL-marker call.
3. Crosswalk the returned interface's `+0x34` call and the RTL-marker interface's `+0x144` call against the Office XP typelib.
4. Only then bind each generated JPEG path to the exact Word field/result and same-document Writer anchor. Keep signer identity unknown unless explicit same-document signer metadata and the exact field-anchor association are both established.

## Guardrails

- Static-analysis only; no Word automation or image mutation was executed.
- Linux Writer graphic mutation remains disabled until exact native-to-Writer mapping is proven.
- No Debian package, Ubuntu offline installer, or final release was built.
- PR #81 remains Draft/open/unmerged until explicit authorization.


## Later exact Word picture-insertion crosswalk — scoped to the 0x004BED60 callsite (2026-12-27)

A subsequent Office 10 WordXP type-library and stack-frame crosswalk resolves a separate call sequence in the same `GetXmlFieldInfo` procedure:

`0x004BE8E0` obtains `Document.Range(Start, End)`; `0x004BED60` calls `Range.Get_InlineShapes` at Range slot `+0x164`; `0x004BED74` calls `InlineShapes.AddPicture` at collection slot `+0x34`; and `0x004BED8F` calls `InlineShape.Select` at slot `+0x8C`. The exact Office 10 WordXP.pas declarations give method indices 82, 6, and 28 respectively. The caller pre-stages AddPicture's hidden return interface, three optional OleVariant arguments, and the WideString FileName below the getter's separate output-interface argument.

This later evidence supersedes the earlier generic conclusion that no picture-insertion method had been identified anywhere in the signature path, but it is scoped to the `0x004BED60/0x004BED74` callsite. It does **not** automatically resolve the earlier path-bearing call at `0x004BE6C7` (followed by `+0x34` at `0x004BE6DB`) described above. That earlier callsite has a different instruction address and stack frame and must be traced independently rather than silently treated as the same AddPicture operation.

The native picture-insertion boundary is therefore established for the later callsite, while the earlier COM path, the per-path/field semantic join, and the same-document Writer anchor association remain open. No signer identity is inferred and production Writer graphic mutation remains disabled.
