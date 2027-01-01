# GetXmlFieldInfo document Range and AddPicture anchor — 2026-12-28

## Source

- Repository: `meicamghe/EMWAT-Linux`
- Feature branch: `fix/signature-sign-data-path-contract-20261219`
- XML/Word field trace workflow: `52252633982`
- Trace head: `0ec97246d1a2d4a30df033f53f666b20c0f4ef13`
- Artifact: `18032544691` (`emwat-signature-xml-trace`)
- Primary evidence: `range-addpicture-arguments/GetXmlFieldInfo-complete.md`, `range-addpicture-arguments/GetCaptionItemFont-complete.md`, `word-inline-shapes-consumer-slots.md`.

## Typed receiver and range construction

The `GetXmlFieldInfo` prologue stores:

- EAX (`TWordViwer` self) at `[EBP-0x4C]`;
- EDX (WordXP document interface) at `[EBP-0x04]`;
- ECX (the additional interface argument) at `[EBP-0x08]`;
- the `IXMLFieldType` stack interface separately at `[EBP+0x1C]`;
- the accepted-path `TStringList` at `[EBP+0x10]`.

The EDX receiver at `[EBP-0x04]` is the WordXP document interface: the same receiver is dispatched through slot `+0x2EC` for `_Document.Protect` in the same procedure. Before picture insertion, the procedure invokes that document interface through slot `+0x70` (callsites include `0x004BCF63`, `0x004BD69E`, and `0x004BE056`) and stores the returned interface in local `[EBP-0x0C]`.

The returned `[EBP-0x0C]` object is then used as a Word Range receiver:

- slot `+0x164` returns the Range's InlineShapes collection;
- slot `+0x34` invokes InlineShapes.AddPicture with the current path from the accepted-path list;
- slot `+0x8C` invokes InlineShape.Select on the returned InlineShape.

The receiver type and returned Range interface establish that slot `+0x70` is a range-producing call on the WordXP document interface. A separate `TWordDocument.Get_Fields` wrapper at `0x0042B55C` dispatches to underlying `_Document` slot `+0x80`, so `+0x70` is not the Fields collection. `_Document.Range(Start, End)` is the current high-confidence method-name candidate, but the exact slot-to-name crosswalk is being checked against the `TWordDocument.Range` overload wrappers at `0x00431400`, `0x00431454`, and `0x004314D0`.

The exact numeric Start/End values and their relationship to a particular Word Field.Result range are still being traced; do not treat the Range as a proven signer-specific field anchor yet.

## AddPicture and accepted path-list join

The later `GetCaptionItemFont → GetXmlFieldInfo` call at `0x004C2329` passes the exact `TStringList` local `[EBP-0x24]` as the callee's `[EBP+0x10]` collection parameter. The AddPicture loops enumerate that same list through Count (`+0x14`) and Item (`+0x0C`).

The path supplied to AddPicture is therefore the same native temp path that:

1. was written from an accepted signData segment;
2. was passed to ProcessWords;
3. was used as the output filename for TImageEnIO.SaveToFileJpeg.

This establishes the native file path and Word insertion API chain, but not the exact field-specific range bounds.

## What remains open

- Resolve the values and provenance used to construct the `_Document.Range` Start/End bounds at each of the three callsites.
- Identify which branch/range corresponds to each target Word field and each inserted InlineShape.
- Build a same-document fixture mapping Word InlineShape/Range to Writer graphic anchor.
- Establish signer identity only through explicit same-document field metadata and verified anchor association. Accepted-path order, image order, or XML child index remain insufficient.

No Writer graphic mutation is authorized by this static trace. The Linux adapter should remain fail-closed until the range-to-Writer-anchor join is proven. No final Linux package, offline installer, or release is built.