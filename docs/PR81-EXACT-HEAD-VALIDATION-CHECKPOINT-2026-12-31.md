# PR #81 exact-head validation checkpoint — 2026-12-31

## Revision identity

- Repository: `meicamghe/EMWAT-Linux`
- PR: [#81](https://github.com/meicamghe/EMWAT-Linux/pull/81)
- Branch: `fix/signature-sign-data-path-contract-20261219`
- Exact checked HEAD: `3dcf12e426ef332a3445382901a43ee4f40ca31c`
- PR state at check: open, Draft, mergeable, not merged.
- This checkpoint is a status record only; it does not change runtime behavior.

## Exact-HEAD CI results

The following workflow runs were returned for the exact PR HEAD above:

| Workflow | Run | Result |
|---|---:|---|
| Signature image contract tests | 52916321556 | success — 147 passed |
| Python bridge transport + diagnostics | 52916321578 | success — 576 tests, 20 skipped; diagnostics 18 passed |
| LibreOffice UNO integration | 52916321618 | success — 56 tests |
| WordXP document dispatch trace | 52916321548 | success |
| WordXP COM helper trace | 52916321569 | success |
| Word field print-refresh trace | 52916321619 | success |
| Explicit FieldId contract trace | 52916321639 | success |
| TWordViewer VMT slot trace | 52916321610 | success |
| FieldId DOM crosswalk | 52916321603 | success |
| ImageEnIO helper crosswalk | 52916321600 | in progress at checkpoint |
| XML field contract trace | 52916321636 | in progress at checkpoint |
| StrToAlign / Word Range-bound trace | 52916321724 | in progress at checkpoint |
| Debian package workflow | 52916321613 | skipped by design |
| Ubuntu 26.04 offline installer | 52916321755 | skipped by design |

The 20 bridge-lane skips are optional GTK and LibreOffice integration tests because those dependencies are not installed in that Python-only job. The dedicated UNO lane independently passed all 56 tests. Do not combine these lanes into a single undifferentiated pass count.

## Active trace positions at checkpoint

- ImageEnIO run `52916321600`, job `163825589168`: 8 of 20 steps completed; active at “Cross-check ImageEnIO package import references”. Later stages include the separate `letterImages` generation path, native decoders, and VCL/ImageEnIO dispatches.
- XML field run `52916321636`, job `163825589929`: 7 of 36 steps completed; active at “Enumerate Word inline-picture methods”. Later stages include `TDocumentCProperty` layout, IXMLFieldType accessors, signData temp-file helper and Word image-field consumers.
- StrToAlign run `52916321724`, job `163825590896`: 6 of 11 steps completed; active at “Trace record, Variant, and OleVariant helpers”.

Earlier same-day trace runs completed and uploaded artifacts:
- ImageEnIO run `52915931959`: artifact `18309179328`, 631,370 bytes.
- StrToAlign run `52915931979`: artifact `18309896096`, 806,974 bytes.
- XML field run `52915932002`: intermediate artifact `18309337725`, 29,607 bytes; the overall run was still in progress at the last poll.

Artifact availability/upload success is not semantic review. The payloads above have not been independently inspected in this checkpoint; no conclusions about record layouts, method identities, or dataflow are drawn from artifact names or sizes.

## Interpretation and remaining implementation gate

- The 147 focused tests, 576 bridge tests (20 skipped), 18 diagnostics tests, and 56 dedicated UNO tests are exact-HEAD results for `3dcf12e`.
- Passing tests validate the existing synthetic contracts and UNO behaviors. They do not establish a real Almas signature-image end-to-end result, image-only letter support, multi-image letter ordering, or native rasterizer pixel parity.
- The native `signData` and `letterImages` inputs remain separate routes. Do not reuse the SignData decoder for `letterImages`.
- Production-equivalent rasterization and exact same-document SignData segment → Word InlineShape → Writer graphic-anchor association remain unproven. Keep Writer graphic mutation fail-closed.
- The source-image resolution preflight, caption rasterization, final JPEG encoding, and letterImages TIFF path must remain distinct in the analysis.
- The existing synthetic ambiguity and multi-segment rejection behavior must not be relaxed without real same-document fixture evidence.

## Guardrails

No runtime production behavior, package, offline installer, merge, or Release was created or authorized by this checkpoint. Continue analysis, tests, and documentation only. Do not include private service endpoints or document body/image bytes in diagnostics.
