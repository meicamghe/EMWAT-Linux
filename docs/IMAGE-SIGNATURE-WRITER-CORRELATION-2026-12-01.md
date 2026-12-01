# Image and signature to Writer correlation — 2026-12-01

Status: analysis contract; no insertion implementation or template compatibility claim.

## Existing evidence that can be composed

The current branch contains three independent, read-only views:

1. audit_native_add_images_routes() mirrors only the recovered exact, case-insensitive MIME sentinel image/* in native AddImagesToDoc. It distinguishes fields outside that gate, external-parameter unresolved fields, inline binary candidates, and inline text unresolved fields.
2. audit_image_field_anchor_candidates() compares image field identifiers (full identifier and dagger-separated twin members) with Writer bookmarks, named ranges, sections, tables, frames, graphics, indexes, custom-property names, and DocInfo.Custom field references. Matching is exact and case-sensitive.
3. audit_native_signature_end_fields() classifies already-resolved active-field names against the native case-sensitive signature-end exclusion rule. XML field IDs are not assumed to be the active names.

These views answer different questions. Their output must not be collapsed into a single matched/insertable Boolean. The new image_writer_correlation.py composes the route and anchor reports into one source-ordered row per input field; it preserves duplicate IDs, keeps non-image rows, exposes only metadata, and hard-codes insertion_status as not_proven. It does not yet join signature-end classifications because active-field-name resolution is a separate unresolved input.

## Important boundaries

- A MIME-gate match does not prove that the field is an image payload accepted by the whole application.
- An inline binary candidate does not prove a valid image codec, correct image dimensions, signature identity, or insertion position.
- An external parameter such as signData remains unresolved until request assembly and byte ownership are proven. Presence is distinct from content: an explicitly present empty `paramId` remains an external-parameter route and must not be treated as inline payload. Do not treat the parameter name as the payload.
- A Writer structural-name intersection is only a candidate. It does not prove that the Word field is anchored there or that Writer's structure has equivalent placement semantics.
- The signature-end exclusion rule applies to resolved active-field names. Do not apply it directly to raw XML IDs without the resolution step.
- No audit may expose payload bytes, decoded field values, customer document text, or external parameter contents.

## Correlation sequence to implement next

1. Preserve original source order and duplicate field IDs.
2. Produce the native image route report without changing field values.
3. Produce the Writer structural candidate report from the same anonymized template session.
4. Join reports only by exact source field identity and ordinal where both are available; report unmatched and ambiguous rows separately.
5. Keep active-field-name resolution as a separate input and apply signature-end classification only after that resolution.
6. Require a manually verified template fixture before selecting any Writer insertion target.
7. Only then implement insertion behind a separate adapter operation with rollback on failure.

## Correlation module and test coverage

The new correlate_image_routes_with_writer_candidates() operation joins the existing route and Writer-candidate audits without selecting an anchor. Its unit tests cover source ordering, duplicate IDs, non-image rows, external-parameter unresolved status, payload non-disclosure, and invalid catalog input. These tests have been added but have not been executed in this session. The route audit and the shared `external_parameter_bindings()` helper now preserve the absent-versus-present-empty `paramId` distinction. A parser-level regression test covers an explicitly empty attribute alongside a truly absent attribute.

## Required test cases before insertion work

- Exact image/* and case variants pass the recovered gate; image/png, image/jpeg, whitespace-padded values, and missing MIME do not.
- External-parameter fields remain unresolved when `paramId` is present, including when its value is the empty string; only an absent attribute permits inline routing.
- Inline binary candidates expose only byte count, never payload bytes.
- Twin identifier members remain separately attributable; matching stays case-sensitive.
- Multiple candidate anchors remain multiple candidates; no priority is invented.
- Duplicate source IDs preserve source order.
- Active signature-end classification is tested independently from XML field parsing.
- An absent or ambiguous anchor must fail closed without modifying the Writer document.

## Acceptance evidence still required

- An anonymized real DOC/CFB or DOCX template and corresponding EMWAT field metadata.
- A trace proving how the original Word implementation resolves image/signature fields to document ranges or shape anchors.
- A Writer integration test that inserts one known image at one verified location, saves/reopens the document, and verifies placement and dimensions.
- A signature fixture that distinguishes signature-start, signature-body, and signature-end fields without publishing signature data.
- A rollback test proving that failed insertion leaves the document unchanged.

Until these gates pass, report this work as field routing and anchor correlation analysis, not image/signature insertion support.


## MIME comparison regression — 2026-12-01

The correlation tests now explicitly distinguish the native exact sentinel comparison from generic MIME detection: `IMAGE/*` matches case-insensitively, while whitespace-padded ` image/* ` and subtype `image/png` do not. All rows retain `insertion_status=not_proven`; a MIME match remains routing evidence, not proof of an image insertion operation. The new test has not been executed in this session.


## Per-field correlation regression coverage

A regression now interleaves two image fields with an ordinary text field and gives each image a distinct exact-name Writer candidate. The test verifies source-order preservation, no candidate leakage between rows, and the unchanged `not_proven` insertion status. It remains a structural-name correlation test, not proof of Writer image insertion semantics.


## Resolved active-field signature-end correlation — 2026-12-01

The correlation API now accepts an optional mapping from source field ordinal to a separately resolved active Word field name. Only supplied resolved names are passed through the recovered native signature-end predicate. Each output row reports `unresolved`, `excluded`, or `not_excluded`; the resolved name itself is not copied into the report. Raw XML field IDs are never implicitly treated as active-field names.

The mapping validates integer source ordinals, bounds, and nonblank string values. Tests cover unresolved raw IDs, an explicitly resolved signature-end name, a resolved non-end name, and malformed mappings. This is classification only: it does not resolve Word fields, alter Writer content, or prove image/signature insertion. Tests have been added but not executed.


## Regex end-anchor compatibility

The signature-end predicate now uses Python `match` with the already anchored `^...$` expression rather than `fullmatch`. This preserves the .NET `Regex.IsMatch` end-anchor behavior, where `$` may match immediately before a final newline, while the default dot still does not cross an embedded newline. A regression test covers both cases. This is a narrow regex-compatibility correction; it does not change the requirement to resolve the active Word field name first. Tests have not been executed.


## CI validation update — 2026-12-01

The corrected signature-end correlation and regex-compatibility changes passed the Python Bridge workflow at commit `954f00b4804afa265a76868b314d4fcbf1809b44`: 265 tests passed, 3 skipped, and 77 subtests passed. [Workflow run](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46593926234). This verifies the metadata-only correlation and regex contract, not actual Writer image/signature insertion.



## Empty external-parameter presence regression — 2026-12-01

The separate privacy-safe payload-shape audit now treats `external_parameter_present` as an attribute-presence fact (`is not None`), not a truthiness test. An explicitly present empty parameter is therefore distinct from an absent parameter. Regression coverage compares empty-string and absent values while retaining the metadata-only output boundary. This does not resolve the external parameter's meaning or payload ownership, and no insertion behavior is inferred. Tests have been added but not executed in this authoring environment.
