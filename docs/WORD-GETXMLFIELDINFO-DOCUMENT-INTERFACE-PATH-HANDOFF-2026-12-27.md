# GetXmlFieldInfo document-interface path hand-off (2026-12-27)

## Evidence

- Word field-refresh workflow run: `52079402179`, completed successfully on source head `48ab57efa8000126d525f3d7cc94f0f84a71ecb6`.
- Artifact: `17963308359` (`emwat-word-field-refresh-trace`).
- Relevant trace files:
  - `procedure-004BCA88-GetXmlFieldInfo.md`
  - `procedure-004C19C0-GetCaptionItemFont.md`
  - `callers-004BCA88-GetXmlFieldInfo.md`
  - `runtime-helper-and-consumer-windows.md`

## Receiver lineage is now narrowed to WordXP _Document

The two direct `GetXmlFieldInfo` call sites inside `GetCaptionItemFont` establish the receiver passed in EDX:

- `0x004C1A7D`: EDX is loaded from `[ESI+0x48]`, then EAX is the current `TWordViwer` instance before the call at `0x004C1A82`.
- `0x004C2324`: the same `[ESI+0x48]` member is passed in EDX before the call at `0x004C2329`.

The `[ESI+0x48]` member is the distinct WordXP document interface already identified in the `TWordViwer` layout. `GetXmlFieldInfo` saves entry EDX at `[EBP-0x04]`. The local interface at `[EBP-0x0C]` is then obtained from that saved document receiver:

- `0x004BE8DA–0x004BE8E6`: loads `[EBP-0x04]` and invokes its interface VTable slot `+0x2C8`; the out-interface result is stored in `[EBP-0x0C]`.

This corrects the earlier open question about whether `[EBP-0x0C]` was an XML field interface: the call-site provenance shows that it is returned by a method on the WordXP `_Document` receiver, not directly by the `IXMLFieldType` parameter.

## Generated path strings reach this returned document-owned interface

The existing TStringList loop reads the path entries and converts each UnicodeString to WideString through `0x00401358` (`rtl230.bpl!@System@@WStrFromUStr`).

At `0x004BED42–0x004BED77`:

1. The current list item is converted to WideString.
2. The resulting WideString is passed to the interface returned by `_Document` slot `+0x2C8`, through that interface's slot `+0x164`.
3. The returned interface is then called through slot `+0x34`.

Other operations on the same local interface include calls through `+0x17C` and `+0x88`; the exact methods and returned interface IID are still unresolved.

The same saved `_Document` receiver also appears at `+0x2EC` and `+0x2F0` in this procedure. Those two methods have already been independently resolved as the WordXP document protection/unprotection calls. This is supporting receiver-type evidence, not a basis for naming `+0x2C8`.

## What is and is not established

Established:

- `GetXmlFieldInfo` receives the WordXP `_Document` interface through EDX at its known callers.
- `_Document` slot `+0x2C8` returns the local interface stored at `[EBP-0x0C]`.
- Each generated signature path string is passed into that returned interface through slot `+0x164`; a returned interface is subsequently called through `+0x34`.

Still unresolved:

- The exact Office 10 `_Document` member name represented by slot `+0x2C8`.
- The IID/type of the interface returned by `+0x2C8`.
- The exact member represented by returned-interface slot `+0x164`, and the meaning of the subsequent `+0x34` call.
- Whether this operation writes a custom document property, a different document collection, a Word field result, or a picture reference.
- The final same-document Word picture and Writer graphic-anchor association.

Do not label slot `+0x2C8` as `CustomDocumentProperties` (or any other property) until the exact Office 10 typelib member order and returned IID are matched. Do not infer picture insertion or signer identity from the path hand-off alone.

## Next trace target

Resolve the Office 10 `_Document` member at `+0x2C8` against the exact WordXP typelib, then resolve the returned interface's IID/VTable around `+0x164`, `+0x17C`, `+0x88`, and `+0x34`. Follow the returned interface to its concrete storage semantics before changing Writer graphic handling.

No production code was changed. No Linux package or release was built.


## Superseding Office 10 typelib resolution (2026-12-27)

The unresolved-member section above is superseded by the exact Office 10 WordXP type-library and caller-frame crosswalk:

- `_Document` slot `+0x2C8` is `Document.Range(Start, End): Range`, IID `0002095E-0000-0000-C000-000000000046`.
- The path-bearing call at `0x004BED60` is `Range.Get_InlineShapes`, slot `+0x164`, returning `InlineShapes` IID `000209A9-0000-0000-C000-000000000046`.
- The returned collection call at `0x004BED74` is `InlineShapes.AddPicture`, slot `+0x34`; its result is an `InlineShape` IID `000209A8-0000-0000-C000-000000000046`, subsequently selected through slot `+0x8C`.
- The path WideString is the staged `FileName`; the three optional OleVariant parameters are initialized with `EmptyParam`.

This confirms the later path-bearing call as Word picture insertion and supersedes the earlier caution that the operation might be a custom-property or generic document-collection update. The older `0x004BE6C7` path-bearing call remains a distinct, unresolved callsite and must not be conflated with `0x004BED60/0x004BED74`.

Still open: exact semantics of the successful Start/End bounds (including the `StrToAlign` outputs and the second-bound receiver), whether every path entry produces exactly one InlineShape in real Almas documents, and the same-document Writer TextFrame/graphic anchor identity. No production Writer mutation or signer assignment is enabled.
