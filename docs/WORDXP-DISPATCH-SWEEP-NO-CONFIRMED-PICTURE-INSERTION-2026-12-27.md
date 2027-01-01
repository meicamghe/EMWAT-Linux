# WordXP dispatch sweep: no confirmed InlineShapes picture insertion path (2026-12-27)

## Evidence

Completed WordXP document-dispatch workflow run `52075875799`, artifact `17962806608`, source head `dc016e795cdb596344d2baf69c03fed20bc988f0`.

Relevant artifact files:

- `wordxp-wrapper-symbols.md`: wrapper symbol inventory searched for TWordDocument, TWordField, TWordFields, InlineShapes, AddPicture, and InsertPicture.
- `procedure-0042CA50.md`: complete 148-byte `TWordDocument.Get_InlineShapes` wrapper.
- `procedure-0050A29C.md`: complete `TfrmImageTools.InsertPicture` method.
- `all-module-document-slots-2ec-2f0.md`: all-module indirect-call inventory for document vtable displacements +0x2EC and +0x2F0.

## Results

1. The wrapper inventory contains `TWordDocument.Get_InlineShapes` at `0x0042CA50`, but no confirmed `InlineShapes.AddPicture` or Word `Shapes.AddPicture` wrapper.
2. The `Get_InlineShapes` body does not perform a typed InlineShapes interface call. It obtains a default dispatch interface, converts it with `VarFromDisp`, then calls the generic `DispInvoke` helper with descriptor pointer `0x0042CACC`.
3. That descriptor pointer matches the previously decoded `AttachedTemplate` property-put dispatch descriptor used by the `Set_AttachedTemplate` wrapper at `0x0042C9B0`. Therefore the TD32 `Get_InlineShapes` label is not reliable evidence that this wrapper returns InlineShapes.
4. The only `InsertPicture` symbol in the searched wrapper inventory is `TfrmImageTools.InsertPicture` at `0x0050A29C`. Its receiver and method body belong to the ImageEnMView image-tools UI, not the WordXP `_Document` or `InlineShapes` COM API.
5. The all-module +0x2EC/+0x2F0 sweep continues to show the WordXP `_Document.Protect`/`Unprotect` calls in `FillImageField`; slot matches on unrelated receivers were kept separate and not attributed to Word document methods.

## Consequence

The latest complete WordXP wrapper sweep still does not identify a native Word picture-insertion call. The native `ProcessWords` TBitmap/ImageEnIO raster path and the Word field-result text path therefore remain separate evidence chains. Do not treat the `Get_InlineShapes` TD32 symbol or ImageEnMView's `InsertPicture` as proof that the generated signature JPEG is inserted into Word.

The next useful target is the actual consumer of the JPEG path passed to `TImageEnIO.SaveToFileJpeg`, including any field code or document data structure that later references that path.

No application code was changed. No package or release was built.


## Superseding finding — native AddPicture call proven (2026-12-27)

The earlier conclusion above was correct for the wrapper sweep in isolation but is superseded by the subsequent direct call-site + exact Office 10 typelib crosswalk in [`WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md`](WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md). `GetXmlFieldInfo` calls `_Document.Range(Start, End)` at `0x004BE8E0`, then `Range.Get_InlineShapes` at `0x004BED60`, then `InlineShapes.AddPicture` at `0x004BED74`. The actual picture insertion was inside `GetXmlFieldInfo`, not the misleading `TWordDocument.Get_InlineShapes` generic dispatch wrapper discussed above. The exact WordXP typelib IIDs and slot indices prove the receiver/member chain. The resulting Word Range-to-Writer anchor identity is still unresolved; keep Linux graphic mutation disabled.
