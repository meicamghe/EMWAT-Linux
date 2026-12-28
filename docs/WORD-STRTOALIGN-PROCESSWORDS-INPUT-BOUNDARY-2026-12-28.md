# StrToAlign and ProcessWords image/caption input boundary — 2026-12-28

## Evidence scope

This note records the completed GitHub Actions trace artifact `emwat-signature-strtoalign-range-trace` (run `52248991035`, source commit `d7f9fe7c399b0c98bdd22354b2fd7e6043282156`). It is a static native-code trace, not a live Almas document capture.

## Confirmed call boundary

In `GetCaptionItemFont`, the current accepted temp-path loop index is held separately from the original signText/XML child index. At call site `0x004C2156`:

- `EBX` is the current accepted-path loop index used to read the current path from the path list.
- `[EBP-0x2A]` is the original signText/XML child index passed as `EDX` to `StrToAlign`.
- `StrToAlign` returns a caption metadata array.
- The current path is then read again from the path list and passed in `EDX` to `ProcessWords` at `0x004C2259`; the caption array is passed in `ECX`, with the viewer/object argument in `EAX`.

The call chain is therefore:

`accepted path list item + original XML child index → StrToAlign → caption metadata array + current path → ProcessWords`

Neither ordinal is a signer identity. The accepted-path loop index must not be used as a substitute for the original XML child index.

## StrToAlign record writes

The full procedure `0x004C2EFC–0x004C436B` is decoded. In the source-child processing block, it reads XML field objects using the original child index held in `BL`, then writes values into the output caption record addressed by the independent compact output index held in `[EBP-0x0C]`.

The trace shows writes at record-relative offsets `+0x00`, `+0x04`, `+0x08`, `+0x0C`, and `+0x10`. The two values written at `+0x08` and `+0x0C` pass through the RTL `LowerCase(UnicodeString)` helper at `0x00403230`. A further value is read through the XML field interface slot `+0xB4` and stored at `+0x10`.

This is evidence of a structured caption record and normalized string fields. It is not enough to assign semantic names to every record member or to identify a signer; the interface slot semantics and complete Delphi record type must be independently cross-checked before doing so.

## ProcessWords input and processing boundary

The full `ProcessWords` body `0x004C4DBC–0x004C5CDB` is decoded. Its entry stores:

- `EAX` as the viewer/object argument,
- `EDX` as the current path string,
- `ECX` as the caption metadata array.

The procedure then constructs an image-processing object, prepares a stream/path input, traverses caption metadata, performs geometry and drawing-related operations, and calls native helper routines near its exit using the path argument. The exact identities and byte-level input/output contracts of helpers `0x004B02FC`, `0x004B031C`, `0x004B0304`, and `0x004B030C` are not established by this artifact alone. Consequently this trace does not yet prove the output encoding, whether the same path is read and overwritten, or that the resulting bytes are the JPEG passed to Word's `InlineShapes.AddPicture`.

## Relationship to Word insertion

A separate completed trace already establishes a typed WordXP sequence in `GetXmlFieldInfo`:

`Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select`

The present trace narrows the upstream input handoff into `ProcessWords`, but does not yet connect a particular ProcessWords output path to the `AddPicture` filename argument in one same-document invocation. The still-running XML-field trace is intended to resolve the intervening field and range association.

## Linux safety boundary

No new production image mutation is authorized by this static trace. The Linux adapter must continue to fail closed unless a same-document chain proves the source segment, original signText child, generated image file, Word InlineShape/Range anchor, and corresponding Writer graphic anchor. The independent `letterImages` path remains separate. No signer identity may be inferred from array order, file order, image index, size, or visual position.
