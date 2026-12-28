# WordXP Document-level Fields and InlineShapes Dispatch Trace — 2026-12-28

## Scope and evidence

This note records a second, document-level COM collection path discovered in the successful WordXP COM helper trace. It is deliberately kept separate from the already-confirmed insertion sequence:

`Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture`.

Evidence source: GitHub Actions WordXP COM helper trace run `52233538986`, artifact `18024522828`, source analysis input `analysis-input/EmwatMethods.bpl1`. The artifact includes the complete TD32-bounded procedures listed below and the direct call-site scans.

## Confirmed wrapper procedures

### `TWordDocument.Get_Fields`

Procedure `0x0042B55C–0x0042B5B9`:

1. Calls the local document-interface acquisition helper `0x0042ABA0`, storing the returned interface in `[EBP-0x04]`.
2. Pushes that interface as the receiver.
3. Dispatches through receiver vtable displacement `+0x80` at `0x0042B58D`.
4. Cleans up the returned interface in the exception-safe exit path.

The TD32 procedure name is `@Wordxp@TWordDocument@Get_Fields`. The WordXP type-information index records `_Document` IID `0002096B-0000-0000-C000-000000000046`. This is a document-level Fields collection getter, not `Fields.Item`, `Field.Code`, or a Range operation.

### `TWordDocument.Get_InlineShapes`

Procedure `0x0042CA50–0x0042CAE3`:

1. Calls the same document-interface acquisition helper `0x0042ABA0`, storing the returned interface in `[EBP-0x14]`.
2. Converts/initializes the interface dispatch receiver in `[EBP-0x10]` through helper `0x00403510`.
3. Stages four arguments from the wrapper's input record `[ESI+0x00..0x0C]`.
4. Calls the Delphi dispatch helper `0x00403488` at `0x0042CA99`, with the method-name literal at `0x0042CACC`.
5. Releases the temporary dispatch and document interface on exit.

The TD32 procedure name is `@Wordxp@TWordDocument@Get_InlineShapes`. The call shape is a late-bound/document-level getter through the `TWordDocument` wrapper; it is not the earlier `Range.Get_InlineShapes` call at `0x004BED60`.

## Important separation of paths

There are now two independently evidenced InlineShapes acquisition paths:

| Path | Receiver | Evidence | Meaning |
|---|---|---|---|
| Document collection getter | WordXP `_Document` via `TWordDocument.Get_InlineShapes` | `0x0042CA50`, dispatch helper at `0x0042CA99` | Document-level InlineShapes collection |
| Range collection getter | WordXP `Range` returned by `Document.Range(Start,End)` | `0x004BED60` | InlineShapes collection scoped to a specific Range |

The previously proven picture insertion remains specifically:

`Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName, EmptyParam, EmptyParam, EmptyParam) → InlineShape.Select`.

This document-level getter does **not** prove that the document collection getter is used for the insertion call, nor does it establish a signer-specific image association.

## What this trace does not prove

- It does not identify which document-level InlineShape corresponds to a particular signData segment.
- It does not map a Word InlineShape to a LibreOffice Writer Graphic anchor.
- It does not establish signer identity, field identity, or image order.
- It does not justify mutating any Writer graphic.
- A vtable displacement is not assigned a semantic method name without the receiver/interface and call signature evidence.

## Consequence for the Linux bridge

The Linux implementation must preserve the distinction between document-wide InlineShapes enumeration and Range-scoped insertion. A future mapping must be built from explicit same-document field metadata and exact range/anchor evidence. If the mapping is missing, duplicated, or ambiguous, the image-to-anchor association remains empty and no graphic mutation occurs.
