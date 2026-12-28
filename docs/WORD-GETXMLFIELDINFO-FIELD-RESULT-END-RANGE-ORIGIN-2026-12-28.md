# GetXmlFieldInfo: Field.Result.End provenance and separation from StrToAlign — 2026-12-28

## Scope

This note records the exact native origin of the numeric value used to construct the Document.Range arguments in GetXmlFieldInfo. It also separates that Word Range calculation from the distinct StrToAlign routine. The analysis is static and does not change production behavior.

## Evidence

Source artifact: GitHub Actions run 52123261648, artifact 17981566842, source head d5e97de6a16946d569a1a3c5ad8c6f22b1c67ad1.

Procedure: GetXmlFieldInfo, VA 0x004BCA88–0x004BFC17, from the same trace artifact.

At 0x004BE81B–0x004BE835:

1. 0x004BE81B: load [EBP-0x08] and push it as receiver.
2. 0x004BE81F: call receiver vtable slot +0x40. With the typed WordXP Field receiver in this path, this is Field.Get_Result; it returns a Word Range interface into [EBP-0x4C0].
3. 0x004BE829–0x004BE832: push that returned Range and call slot +0x34.
4. The Office 10 WordXP Range interface order maps slot +0x34 to Range.Get_End. The resulting numeric value is stored at [EBP-0x60].

The same value is then used immediately:

- 0x004BE83A–0x004BE848: [EBP-0x60] + 1 is converted to an OleVariant in [EBP-0x28].
- 0x004BE877–0x004BE887: [EBP-0x60] - 0x2A is converted to an OleVariant in [EBP-0x38].
- 0x004BE8D1–0x004BE8E0: both values are passed to the saved Word document receiver at slot +0x2C8, the two-bound Document.Range(Start, End) wrapper established by the WordXP dispatch crosswalk.

Thus the numeric base is directly derived from Field.Result.End, not from a guessed fixed offset relative to Field.Result.Start. The native call supplies the bounds in the order Start = n + 1, End = n - 42, where n = Field.Result.End. This is a reversed pair at the call boundary; the exact normalization behavior is a Word runtime question and must be measured with the Windows diagnostic script before assigning a semantic interpretation to the resulting Range.

## Important separation: StrToAlign is not the Range-bound producer

The same run separately traces StrToAlign at 0x004C2EFC–0x004C436B. Its caller in GetCaptionItemFont is 0x004C2156. The body reads WordConfig XML objects through the viewer's XML document interface and fills layout/configuration records. It is not the code that computes n, calls Field.Get_Result, reads Range.End, or calls Document.Range.

The earlier call-site note for StrToAlign remains useful for understanding the separate configuration/index path, but it must not be used as evidence for the Word Range bounds. The Range-bound provenance is in GetXmlFieldInfo.

## Consequences and remaining work

- The native Range input formula is now source-backed: Field.Result.End + 1 and Field.Result.End - 42.
- This does not yet explain why the native code requests a reversed range or how Word normalizes it.
- The subsequent picture insertion path is separately established in the companion crosswalk: Document.Range → Range.InlineShapes → InlineShapes.AddPicture → InlineShape.Select.
- The exact relationship between that Word InlineShape and the final Writer graphic anchor remains unproven.
- No signer identity is inferred from list order, image order, ordinal, payload size, or technical marker names.
- Production Writer graphic mutation remains disabled.

## Validation boundary

The cited trace workflow completed successfully on the exact source head listed above. This is a static-analysis artifact, not a live Microsoft Word execution. The Windows-only tools/trace_word_reversed_range.ps1 diagnostic is intended to measure Word's runtime Range values on an unsaved temporary document. It has not been executed by this analysis.