# Word FillImageField result-text boundary (2026-12-27)

## Scope

This note records a bounded static-analysis crosswalk from the completed XML field-contract artifact on PR head `2bea60f1da1e3cbe303890a79a92e04cd008990a`. It distinguishes the routine named `FillImageField` from an actual Word picture insertion API. This is analysis of the captured Windows binary, not a runtime trace of an Almas letter.

Evidence:
- Workflow run `52071895279`, artifact `17961790045`, completed successfully on `2bea60f1da1e3cbe303890a79a92e04cd008990a`.
- `FillImageField`: `0x004BC30C–0x004BC97F`, complete 1,652-byte decode.
- `FillTextField`: `0x004BC980–0x004BCA87`, 232/264 bytes decoded.
- `GetXmlFieldInfo`: `0x004BCA88–0x004BFC17`.
- Literal table `native-image-field-literals.md`.

## Confirmed FillImageField behavior

The procedure's own call sequence and literals establish two result-storage paths:

1. **Custom document property path**: it looks up the current field name/value in the viewer's `+0x64` document-property dictionary, prepares the diagnostic format string `"%s" field value stored in CustomDocumentProperties[%d]`, and calls the diagnostic logger. This branch is a property-value path; the log text alone is not proof of a Word picture insertion.
2. **Word Field result-text path**: it obtains the supplied Word `Field` result through Field slot `+0x40` (WordXP typelib: `Field.Result`), then obtains the returned Range and calls Range slot `+0x20` (WordXP typelib: `Range.Set_Text`). It emits the literal `field value stored on Field.Result.Text area.`, then calls Field slot `+0x38` (`Field.Set_Locked`) with True and logs `field locked.`.

The alternate branch temporarily calls `_Document.Unprotect` / `_Document.Protect` around the same result-text write. The direct branch writes the result text without that protection transition.

## Why the name is misleading for image placement

- `FillImageField` does not call Word `InlineShapes.AddPicture`, `Shapes.AddPicture`, or another identified picture-insertion method in its decoded body.
- The TD32-labelled `TWordDocument.Get_InlineShapes` wrapper at `0x0042CA50` remains unusable as insertion evidence: its generic `DispInvoke` descriptor was independently cross-identified with `AttachedTemplate`, and the direct-call scan found no external callers.
- The separate native `signData` caption path rasterizes a bitmap and writes a JPEG output through ImageEnIO. The current trace does not join that output path to the exact Word `Field` passed to `FillImageField`.
- The print-refresh chain later invokes `Fields.Update`, but that does not prove which field type consumes a particular generated image path.

Accordingly, do not treat the procedure name, the `image[%d] added.` log, or a `Field.Result.Text` assignment as proof that a Word picture was inserted. The exact field code/type and the consumer that turns the generated raster path into a displayed Word image remain open.

## Native DOCPROPERTY parsing is a separate operation

The helper at `0x004BC170`, despite its TD32 name `FindFieldInActivefields`, checks and parses the literal `DOCPROPERTY` in a field-code string. Its decoded body uses the exact UTF-16LE constant at `0x004BC23C`. This helper is part of Word field-code/property-name handling; it is not an image insertion helper and does not establish a signer-to-image mapping.

## Linux consequence

Keep the Linux stages separate:

- decode and stage accepted `signData` segments;
- keep native caption rasterization as a distinct transformation to be reproduced;
- identify the exact Word field code/result that consumes each native output;
- join that field to the same-document Writer graphic anchor using measured, unambiguous evidence.

Until the last two joins are proven, `LibreOfficeAdapter._apply_staged_signature_graphics` must remain fail-closed. No signer identity may be inferred from array order, payload size, technical twin suffixes, or image position.

## Guardrails

- Static-analysis documentation only; no application behavior changed.
- No Writer graphic mutation enabled.
- No Debian package, Ubuntu offline installer, or final release built.
- PR #81 remains Draft/open/unmerged pending explicit authorization.
