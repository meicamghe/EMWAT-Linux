# Plain-text field mapping boundary — 2026-12-08

## Purpose

This note consolidates the currently authoritative static evidence for the
plain-text path and resolves contradictory descriptions left in older notes.
It does not change production code or claim a completed Writer mapping.

## Authoritative dispatch result

The corrected procedure trace in
`FILLTEXTFIELD-CALLCHAIN-REASSESSMENT-2026-12-08.md` is authoritative for
`TWordViwer.FillTextField` at `0x004BC980`:

- An empty descriptor takes the call to `FillImageField`.
- A descriptor equal to `text/plain` under Delphi `CompareText` also takes
  the call to `FillImageField` (comparison result zero; conditional jump is
  not taken).
- A non-empty descriptor that is not equal to `text/plain` skips that call.

This corrects the older paragraph in
`WORD-FIELD-INDEX-AND-FILL-CALLFLOW-2026-12-05.md` that states the opposite
for `text/plain`. That older paragraph must not be used to decide MIME routing.

## What this does not prove

The call destination is a dispatch fact, not proof that the invoked routine
writes text. In the current `FillImageField` trace, the observed Word
`Field.Result` / `Range.Text` operations are getter-shaped; no confirmed
BSTR text setter or complete input-value-to-setter dataflow has been recovered.
The routine also has a custom-document-property branch. The exact COM
interface identity and write destination remain unproven.

The name `FillTextField` must not be interpreted as evidence that its body
contains a general-purpose Word text setter. Likewise, the MIME predicate
`DecodedWordField.uses_native_text_field_path` is currently a descriptor
classification only; it is not an implemented Writer destination.

## Current bridge boundary

The current service parses and retains `wordConfig`, and the decoder applies
per-field `encryption` metadata (`urlencoded` or `base64`). These are
upstream request/model operations. They do not perform a Writer mutation.

`writer_fields.py` currently refreshes imported Writer text fields after
properties have changed; it does not locate a target or assign the incoming
value. The custom-property mapping utilities are inventory/analysis helpers,
not an automatic field writer.

Therefore, the current verified path ends at:

1. request parsing and preservation of field XML;
2. per-field value decoding;
3. native-side field/descriptor discovery and dispatch evidence;
4. independent Writer custom-property inspection and field refresh helpers.

The missing link is the exact destination binding plus a proven write operation
for each supported field class.

## Conflicting index domains to preserve

Do not collapse these into one integer or assume positional parity:

- Word Fields collection index (one-based in the native scan);
- XML `wordConfig.fields` ordinal;
- native custom-property descriptor index;
- `TDocumentCProperty` map's stored index;
- internal `+0xE8/+0xEC` field-association arrays;
- Writer UNO property enumeration/index.

The U+2020 twin delimiter is retained as a two-name descriptor, but neither
half may be assumed to be the final Writer target without a matching fixture.

## Required proof before enabling writes

For each representative sanitized Almas request/template pair:

1. Capture the matching DOCX and exact `wordConfig` from the same request.
2. Enumerate Word custom properties by exact name and value/type, preserving
   native order; separately enumerate Writer-imported custom properties.
3. Identify the corresponding Word Field code, result range, or custom
   property for each XML field ID.
4. Trace the exact native COM setter (or upstream document-preparation writer)
   and the value passed to it.
5. Apply the same mapping in UNO by exact semantic target, not assumed index.
6. Reopen/export and verify visible text, formatting, bookmarks, images,
   signatures, duplicate IDs, empty values, and twin fields.
7. Keep special date/number transforms behind the existing native gate and
   prove the post-filter `RtlDate` condition with the same fixture.

## CI state observed during this audit

Branch: `release/offline-test-baseline-20261205`

Observed branch HEAD: `5bd0061ca4bef6e82f5c80b19ea5f6a3e9ff8d0e`.

The push-triggered `trace-wordviewer-runtime-maps` run
`48016754810` completed with conclusion `failure`; the GitHub API returned
no job records or artifacts for that run. It is not evidence of a successful
runtime-map extraction. The workflow definition itself includes a broad
parallel trace and a later aggregation step; rerun/debug it before relying on
its expected outputs.

No production field mapping was enabled and no live Almas, Word, or
LibreOffice document regression was performed in this audit.

## Non-regression constraints

- Keep `letterId` distinct from `LetterRegistrationNo`.
- Do not globally reverse date components.
- Do not infer Writer target indices from Word or XML ordering.
- Do not change text/image MIME dispatch based only on function names.
- Do not claim full EMWAT field support until exact field fixtures pass.
