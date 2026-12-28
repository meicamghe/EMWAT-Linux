# GetXmlFieldInfo: Field.Result.End provenance and separation from StrToAlign — 2026-12-28

## Scope

This note records the exact native origin of the numeric value used to construct the Document.Range arguments in GetXmlFieldInfo. It also separates that Word Range calculation from the distinct StrToAlign routine. The analysis is static and does not change production behavior.

## Evidence

Source artifact: GitHub Actions run 52123261648, artifact 17981566842, source head d5e97de6a16946d569a1a3c5ad8c6f22b1c67ad1.

Procedure: GetXmlFieldInfo, VA 0x004BCA88–0x004BFC17, from the same trace artifact.

## Evidence and reconciliation of two call paths

Source artifact for the focused trace: GitHub Actions run 52123261648, artifact 17981566842, source head d5e97de6a16946d569a1a3c5ad8c6f22b1c67ad1. Procedure range: GetXmlFieldInfo, VA 0x004BCA88–0x004BFC17.

The focused trace at 0x004BE81B–0x004BE835 identifies a WordXP-shaped call sequence: a receiver at [EBP-0x08] is called at +0x40, the returned Range-shaped interface is called at +0x34, and an integer is stored at [EBP-0x60]. However, the wider native call-frame analysis in WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md identifies a separate two-bound lineage in this same large routine/overload family:

- Start ([EBP-0x28]): the matching primary-footer Word Field is selected by parsing Field.Code.Text as DOCPROPERTY; Field.Get_Result returns a Range; Range.Get_End supplies the integer; native code adds 1.
- End ([EBP-0x38]): a distinct stack interface argument at [EBP+0x1C] is called through +0x40; the returned interface is then called through +0x2C; the resulting integer is reduced by 0x2A. Its exact IID and member semantics remain unresolved.

These call paths must not be collapsed into one value merely because the focused trace stores an integer in [EBP-0x60] and shows nearby arithmetic. GetXmlFieldInfo has overloaded signatures, and the receiver/argument provenance differs by call site. The safe current conclusion is: Field.Result.End is the proven source of the Start bound (+1); the End bound is supplied by a distinct XML-interface path (-0x2A), not yet semantically identified. The precise relationship between the focused trace's [EBP-0x60] and the two locals must be revalidated against the exact call-frame/overload before making a stronger statement.

The native Word Range is passed to Document.Range(Start, End), then Range.InlineShapes and InlineShapes.AddPicture. The native input bounds may form a reversed pair, but do not claim both are n+1 and n-42. Word runtime normalization remains to be measured with Microsoft Word using the Windows diagnostic script.

## Important separation: StrToAlign is not the Range-bound producer

The same run separately traces StrToAlign at 0x004C2EFC–0x004C436B. Its caller in GetCaptionItemFont is 0x004C2156. The body reads WordConfig XML objects through the viewer's XML document interface and fills layout/configuration records. It is not the established producer of either Document.Range bound; the first bound is sourced from a matching Word Field.Result.End, while the second follows a distinct XML-interface path.

The earlier call-site note for StrToAlign remains useful for understanding the separate configuration/index path, but it must not be used as evidence for the Word Range bounds. The Range-bound provenance is in GetXmlFieldInfo.

## Consequences and remaining work

- Only the Start-bound source is semantically identified: the matching Word Field.Result.End plus 1. The End-bound value comes from a distinct, not-yet-identified XML-interface path and is adjusted by -0x2A. Do not write this as `Field.Result.End - 42`; that would falsely assign the same source to both bounds.
- This does not yet explain why the native code requests a reversed range or how Word normalizes it.
- The subsequent picture insertion path is separately established in the companion crosswalk: Document.Range → Range.InlineShapes → InlineShapes.AddPicture → InlineShape.Select.
- The exact relationship between that Word InlineShape and the final Writer graphic anchor remains unproven.
- No signer identity is inferred from list order, image order, ordinal, payload size, or technical marker names.
- Production Writer graphic mutation remains disabled.

## Validation boundary

The cited trace workflow completed successfully on the exact source head listed above. This is a static-analysis artifact, not a live Microsoft Word execution. The Windows-only tools/trace_word_reversed_range.ps1 diagnostic is intended to measure Word's runtime Range values on an unsaved temporary document. It has not been executed by this analysis.

## Correction — bound formula wording (2026-12-28)

The earlier summary bullet in this document that described both bounds as `Field.Result.End + 1` and `Field.Result.End - 42` was inaccurate and is superseded. Only the Start bound is sourced from the matching Word Field.Result.End (+1). The End bound is derived from a distinct interface argument at `[EBP+0x1C]`, through slots `+0x40` and `+0x2C`, then adjusted by `-0x2A`; its exact IID and member semantics remain unresolved. The numeric adjustment does not establish that the source value is the same Field.Result.End. The Word runtime interpretation/normalization remains untested.
