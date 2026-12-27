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

## Still unresolved

- The collection call at `0x004CCFBB` through `Fields +0x40` receives an output pointer but has no additional explicit argument. Its exact member name is not assigned here.
- This trace does not establish that `Fields +0x40` is `Fields.Update`; no such claim is made.
- The extracted `Range.Text` is proven to be field-code text, but this artifact alone does not classify the specific image-bearing field code as `INCLUDEPICTURE` or another field type.
- The field-code string is not yet joined to a particular decoded `signData` segment, generated image file, or exact Writer anchor.
- No signer identity is inferred from collection order or index, and Writer graphic mutation remains disabled pending the same-document crosswalk.

## Follow-up

The dedicated workflow has been extended to trace `FillPrintDocFields` and `WordAppDocumentBeforePrint` by their TD32 symbol names, and to include the Word Field/Range code-text displacements in the indirect-call scan. The new workflow revision must complete successfully on its own exact head before its results are treated as validated.
