# Writer Persian/RTL validation matrix — 2026-12-01

Status: validation plan grounded in the existing metadata-only direction audit; no formatting mutation is introduced here.

## What the current audit actually observes

inspect_writer_text_direction() records an allowlist of Writer metadata:

- Paragraph style category (familiar built-in labels are retained; custom style names are redacted), alignment, writing mode, margins and first-line indent.
- Run locale, script-specific font names, weight, posture and character writing mode.
- Recognized EMWAT custom-field identity for the supported field names.
- Body paragraphs, table cells, text frames, and enabled page-style header/footer regions.
- Anonymous structural locations and page-style ordinals; custom paragraph style names are collapsed to `custom`, not emitted verbatim.

summarize_emwat_field_directions() projects recognized EMWAT field runs together with their containing paragraph properties, run properties, field services, and location.

This is diagnostic metadata only. It does not read the displayed field result, alter paragraph direction, apply fonts, or prove that the rendered letter matches Word.

## Do not conflate these properties

- ParaAdjust=RIGHT is paragraph alignment; it is not proof of RTL writing direction.
- WritingMode / WritingMode2 describe writing direction metadata; values must be interpreted from the actual UNO enum/property.
- CharLocale and script-specific font properties describe run metadata; they do not prove glyph shaping or correct visual output.
- A field's run properties and its containing paragraph properties are separate. Do not normalize one based on the other.
- Header/footer/page-style metadata is separate from body paragraphs and table cells.

## Required fixture matrix

Use an anonymized template with known expected output. Record only metadata and visual pass/fail; never commit letter contents or signature data.

| Area | Cases | Required verification |
|---|---|---|
| Body paragraphs | Persian RTL, English LTR, mixed Persian/Latin | paragraph writing mode, alignment, run locale and visual order |
| Recipient fields | Receivers, ReceiverDeps, ccReceivers, ccReceiverDeps | field run identity, surrounding paragraph direction, punctuation and ordering |
| Registration fields | LetterRegistrationDate, LetterRegistrationNo, ProduceDate | digits, separators, field refresh and alignment |
| Tables | Persian cells, mixed-script cells, numeric columns | cell paragraph direction, column alignment, border/layout stability |
| Headers/footers | enabled left/right/shared regions | correct region enumeration and rendered placement |
| Text frames | captions and positioned text | frame paragraph direction and anchor stability |
| Fonts | Persian-capable font and fallback | shaping, joining, diacritics, baseline and line wrapping |
| Save/reopen | DOCX and legacy DOC/CFB round trips | no direction/font loss after export and reopen |

## Implementation gates

1. Capture metadata from the actual anonymized template before any mutation.
2. Compare Writer metadata with the intended Word behavior using screenshots or a controlled visual fixture.
3. Identify the smallest field- or template-specific correction supported by that evidence.
4. Apply formatting through a dedicated operation; do not make the metadata audit mutate documents.
5. Re-run the metadata audit and a visual export/reopen test.
6. Verify that mixed-direction punctuation, dates, numeric identifiers and signature blocks remain stable.

## Fail-closed rules

- Missing UNO properties are reported as unavailable; do not substitute guessed defaults.
- Unknown enum/object values must not be stringified into potentially sensitive representations.
- Unknown field names are not promoted to known EMWAT fields.
- A right-aligned paragraph must not be automatically changed to RTL.
- No global template rewrite or mass field formatting is permitted without a verified fixture and before/after evidence.

## Current status

The audit and projection are present on the parent branch, with unit tests covering RTL metadata, mixed fa/en run locales, enabled header inspection, and non-disclosure of paragraph text. The next missing proof is a real template rendered through Writer and compared with the corresponding Word output. No such end-to-end visual equivalence is claimed by this document.


## Follow-up coverage — 2026-12-01

The unit-test fixture now exercises both previously untested traversal paths: a Writer TextTable with a cell paragraph and a TextFrame with a paragraph. Assertions cover the anonymous cell/frame locations, RTL paragraph metadata, table/frame counters, and non-disclosure of private cell/frame names and paragraph text. These are mocked UNO-object contract tests; they do not replace a real Writer template/rendered-output comparison. The new tests have not been executed in this session.


## Additional Writer traversal regression coverage

The test suite now covers enabled split left/right headers and footers in addition to the shared header path, plus nested tables inside text frames. These are metadata-only traversal checks; they do not compare rendered Persian output or establish visual parity with Word.


## CI fixture correction — 2026-12-01

The first full Python Bridge run for the split header/footer traversal test exposed a fixture expectation error, not an audit defect: `VariantDocument` inherited the standard fake body paragraph from `FakeDocument`, but the expected location set listed only the six page-style regions. The audit correctly retained the body paragraph. The test now includes `body/item[0]` while continuing to assert all six enabled header/footer regions. The original run had 251 passing tests, 3 skipped, 77 passing subtests, and this one failing assertion. A corrected CI run is pending.


## Corrected fixture CI result — 2026-12-01

The corrected Python Bridge run for commit `7a6e12d2e14e8acbb77473ec5803a7cac5c1f741` passed: 252 tests passed, 3 skipped, and 77 subtests passed. The test now includes the inherited body paragraph as well as all six enabled page-style header/footer regions. [Python workflow run](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46595198334). The separate LibreOffice UNO integration run for the same commit is still in progress; no rendered Persian/Word parity is claimed from the unit tests.
