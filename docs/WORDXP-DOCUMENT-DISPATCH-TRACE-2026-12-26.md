# WordXP document dispatch trace — 2026-12-26

## Scope and inputs

This note records the completed WordXP wrapper trace artifact from workflow run 51994338436 (head `ab7ebd7a443f8f8767a2788e7a927b6b608abfd0`). It is a static trace of `EmwatMethods.bpl1`; it does not execute Microsoft Word or establish runtime Office behavior beyond the decoded wrapper instructions.

The scan covered TD32 symbols matching `TWordDocument`, `TWordField`, `TWordFields`, `InlineShapes`, `AddPicture`, and `InsertPicture`, plus indirect-call sites at displacements `+0x2EC` and `+0x2F0` across all indexed modules.

## Confirmed wrapper dispatch

### Document.Fields

`TWordDocument.Get_Fields` at `0x0042B55C` obtains the wrapped `_Document` interface through the constructor/helper path `0x0042ABA0`, then invokes the interface vtable at displacement `+0x80` (instruction at `0x0042B58D`). The wrapper releases the temporary interface reference on exit.

This establishes the wrapper's dispatch displacement for the document Fields property. It does **not** establish that the returned Fields collection is updated, refreshed, locked, or otherwise mutated. No `Fields.Update` operation is implied by this getter.

### Document.InlineShapes

`TWordDocument.Get_InlineShapes` at `0x0042CA50` obtains the wrapped document interface, then passes the returned interface and a four-word output/argument record through helper calls `0x00403510` and `0x00403488`. It does not contain a direct `call [vtable + displacement]` instruction in its decoded body.

The wrapper has a direct TD32 symbol, but the bounded direct-call scan found no direct callers of `0x0042CA50` in the indexed modules. This is negative evidence only: it does not rule out indirect invocation, late binding, or consumers outside the scanned modules.

### Protect / Unprotect and the +0x2EC / +0x2F0 slots

The all-module scan found `+0x2EC` and `+0x2F0` in several unrelated wrapper families. Therefore, displacement alone is not a method identity and must never be interpreted without the concrete receiver interface.

For the `TWordDocument` protection wrappers specifically:

- `Protect` overload without optional arguments dispatches through `+0x2E8` (`0x00431C12`).
- The `Protect` overload carrying an `OleVariant` argument dispatches through `+0x2EC` (`0x00431C7F`).
- The second `Protect` overload with additional arguments also dispatches through `+0x2EC` (`0x00431CFA`).
- `Unprotect` with password/arguments dispatches through `+0x2EC` (`0x00431D66`).
- `Unprotect` with an `OleVariant` argument dispatches through `+0x2F0` (`0x00431DCF`).

These are protection-related dispatches in the WordXP `_Document` wrapper path. They are not evidence for a Fields.Update method or an image insertion method. The separate +0x2EC/+0x2F0 callsites in XML interfaces and other automation wrappers must be resolved against their own receiver VTables.

## Image insertion boundary

The symbol inventory found `TWordDocument.Get_InlineShapes` but no `Wordxp.TInlineShapes.AddPicture`, `InlineShapes.AddPicture`, or WordXP `InsertPicture` wrapper in the searched symbol set. The only `InsertPicture` symbol returned by the search belongs to the unrelated image-tools UI (`TfrmImageTools.InsertPicture`).

The bounded direct-call scan likewise found no direct caller of the `Get_InlineShapes` wrapper. This does not prove Word never inserts images: it may use late-bound COM, another interface/module, an Office internal field evaluator, or a code path not represented in the indexed symbol set.

## Reconciliation with established native image pipeline

Keep the already-established native paths separate:

1. Word field lookup: `Field.Code.Text → FindFieldInActiveFields → FieldsList descriptor → ImgFieldsList link`.
2. Native image/configuration route: `AddImagesToDoc → GetCaptionItemFont → signData configuration/decode → 0x004C17CC` temporary file and ImageGear processing.
3. Text-result route: `FillImageField → Field.Get_Result → Range.Set_Text → Field.Set_Locked(True)`, with protection handling around the write.

The third path writes a Word field result/property; it is not proof of native picture insertion. The first two identify field selection and image preparation, but they still do not prove which decoded segment belongs to which Writer graphic.

## Next proof targets

- Resolve the concrete WordXP `_Document` interface VTable around `+0x80`, `+0x2E8`, `+0x2EC`, and `+0x2F0` from the exact type-library/IID evidence, not from displacement reuse.
- Resolve the concrete interface type and signature behind the `Get_InlineShapes` helper calls.
- Trace any late-bound or indirect consumer that actually mutates `InlineShapes`/a picture collection, if one exists in the remaining modules.
- Keep production Writer graphic mutation disabled until a same-document payload-to-anchor crosswalk is proven. No signer identity may be inferred from ordering, size, index, or technical twin names.
