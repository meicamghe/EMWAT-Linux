# Word Fields collection and field-code read crosswalk — 2026-12-27

## Evidence source

- GitHub Actions workflow: **EMWAT Word field print-refresh trace**
- Run: `52061933561` (completed successfully on source head `a502f9870e7d368418750f4238aaa020fccdc63a`)
- Artifact: `emwat-word-field-refresh-trace`, artifact ID `17955829614`
- Procedure: `FillImgFldsForPrint`, VA range `0x004CCDC8–0x004CD153`
- Evidence file: `procedure-004CCDC8-FillImgFldsForPrint.md`

The statements below are limited to the decoded instructions in that artifact and the already established WordXP type-library crosswalk for `Field` and `Range`.

## Confirmed collection and field-code dataflow

Within `FillImgFldsForPrint`:

1. At `0x004CCE15`, the code calls the supplied Word `Fields` interface at displacement `+0x28`, passing an output pointer. The returned small integer is used as the collection loop bound. This establishes the collection's count accessor in this call context.
2. At `0x004CCE55`, the code calls the same `Fields` interface at displacement `+0x38`, passing the current one-based loop index and an output interface pointer. The returned interface is then used as a Word `Field` object.
3. At `0x004CCE63`, the returned `Field` interface is called at displacement `+0x28`. The WordXP typelib crosswalk identifies `Field +0x28` as `Field.Code`; its result is a `Range` interface.
4. At `0x004CCE71`, the returned `Range` interface is called at displacement `+0x1C`. The WordXP typelib crosswalk identifies `Range +0x1C` as `Range.Text`. The resulting field-code text is passed onward to the native helper at `0x004BC170`.

The instruction sequence therefore establishes this dataflow without relying on displacement-only naming:

```text
Word Fields.Count  (+0x28)
  -> Word Fields.Item(index) (+0x38)
       -> Word Field.Code (+0x28)
            -> Word Range.Text (+0x1C)
                 -> native field-code processing (0x004BC170)
```

The `Fields.Count` and `Fields.Item(index)` labels above are supported by the output-pointer and argument dataflow: the first result is consumed as the loop bound; the second receives the index and returns the interface subsequently used as a Word Field. The latter is then independently corroborated by the known WordXP `Field.Code` and `Range.Text` typelib slots.

## Newly confirmed collection refresh call

At the end of `FillImgFldsForPrint`, after iterating the Fields collection and passing field-code text to native processing, the code calls the same typed Fields receiver at `+0x40` (VA `0x004CCFBB`). The call has one output pointer and no explicit method arguments; the returned 32-bit value is stored in a local. Together with the Fields interface IID, and the same receiver's Count and Item calls, this matches Word's documented `Fields.Update()` signature and return type. This is the first evidence-bounded assignment of `Fields +0x40` to `Fields.Update` in this code path.

The `FillPrintDocFields` occurrences at `+0x40` must not be conflated with it: those calls are on an individual `Field` object and are `Field.Result` by the separate WordXP Field interface crosswalk.

## Print event path

The new artifact also traces `WordAppDocumentBeforePrint` (`0x004CDC2C–0x004CE02F`) and `WordAppDocumentBeforePrintBGPrint` (`0x004CE030–0x004CF157`). The first procedure is partially decoded (649 of 1,028 bytes), so its full behavior is not claimed. In the decoded part it obtains document-associated interfaces, makes a no-argument `+0x40` call on one returned interface, then obtains another collection-like interface, reads a count at `+0x28`, and iterates items. Exact interface identity and the final loop member names remain unresolved. The BGPrint event procedure is only partially decoded (2,149 of 4,392 bytes) and begins with a document/member identity guard; it is not used to assign additional Word API names.

## Still unresolved

- The collection call at `0x004CCFBB` through `Fields +0x40` is now cross-identified as `Fields.Update` with high confidence. The receiver is the procedure's typed `Wordxp.Fields` parameter; the call has no explicit input arguments and writes a 32-bit return value. The Word Fields interface is IID `00020930-0000-0000-C000-000000000046`. Microsoft's Word object model documents `Fields.Update` as a no-argument method returning a Long, with zero meaning no field-update errors. The adjacent `Count` (+0x28) and indexed `Item` (+0x38) calls in the same receiver context independently anchor the receiver as the Fields collection.
- This assignment is receiver-specific: in `FillPrintDocFields`, calls at `0x004CB99D`, `0x004CBDCF`, `0x004CC0CD`, `0x004CC1D8`, and `0x004CC635` use displacement `+0x40` on a Word `Field` object returned by a collection lookup. The established WordXP typelib crosswalk identifies that separate receiver's `+0x40` as `Field.Result`, not `Fields.Update`.
- The extracted `Range.Text` is proven to be field-code text, but this artifact alone does not classify the specific image-bearing field code as `INCLUDEPICTURE` or another field type.
- The field-code string is not yet joined to a particular decoded `signData` segment, generated image file, or exact Writer anchor.
- No signer identity is inferred from collection order or index, and Writer graphic mutation remains disabled pending the same-document crosswalk.

## Follow-up

The dedicated workflow has been extended to trace `FillPrintDocFields` and `WordAppDocumentBeforePrint` by their TD32 symbol names, and to include the Word Field/Range code-text displacements in the indirect-call scan. The new workflow revision must complete successfully on its own exact head before its results are treated as validated.

## Source references

- Word `Fields` interface IID and member catalogue: [Microsoft Learn — Fields interface](https://learn.microsoft.com/en-us/dotnet/api/microsoft.office.interop.word.fields?view=word-pia).
- `Fields.Update` signature and return semantics: [Microsoft Learn — Fields.Update method](https://learn.microsoft.com/en-us/office/vba/api/word.fields.update).
- `Field.Result` and `Field.Code` object model: [Microsoft Learn — Field object](https://learn.microsoft.com/en-us/office/vba/api/word.field).
- New exact-head trace run: [GitHub Actions run 52063251196](https://github.com/meicamghe/EMWAT-Linux/actions/runs/52063251196), artifact ID `17957890324`, artifact digest `sha256:15ba6ee45ba1f4c94c8c3cb171f07b29a9db4263159ac497387eff79513dd937`.
