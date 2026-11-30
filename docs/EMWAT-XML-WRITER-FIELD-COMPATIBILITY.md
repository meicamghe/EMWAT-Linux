# EMWAT XML field-to-Writer alignment workstream

Status: diagnostic implementation added on `feat/writer-field-alignment-audit`.
No automatic field writes are enabled by this audit.

## Confirmed input contract

- The outer `EditWordDocument` method carries `wordConfig`, `wordBody`,
  `letterImages`, and `signData`.
- `wordConfig` is Base64 text containing a separate UTF-8
  `<word-document>` XML document.
- A captured request contains 180 ordered `field` nodes: 40 base fields and
  seven repeated signer families across 20 indices.
- Each field may carry its own `encryption`, `mimetype`, `paramId`,
  `separator`, `concater`, and/or `concator` metadata. These attributes
  must not be treated as global settings.
- The U+2020 dagger is the observed twin-field identifier delimiter. It is
  distinct from the external `signData` transformation attributes.
- Native traces confirm that Word CustomDocumentProperties are enumerated in
  order and associated with the corresponding `wordConfig.fields` entry by
  index. The original unsplit property name is the descriptor dictionary key.

## Parallel workstream: Writer target inventory

`writer_field_target_audit.py` compares each raw EMWAT field ID (and both
members of a twin ID) against Writer custom properties, DocInfo.Custom fields,
bookmarks, named ranges, sections, tables, frames, graphic objects, and
indexes. It preserves source order and duplicates, reports unmatched IDs,
and uses exact case-sensitive matching only.

Every match is explicitly a candidate. This is not a mapping or a mutation
engine: it does not decide which target type is correct, does not compare
enumeration positions, and never reads document text or property values.

## Parallel workstream: XML and value transformation

The existing parser preserves field order, raw field text, and raw XML
attributes. The separate decoder dispatches on each field's own
`encryption`: `urlencoded` uses plus-aware UTF-8 URL decoding, `base64`
returns bytes, and absent encoding preserves text. Optional-attribute content
uses its nested `content encryption` metadata.

The decoder must remain separate from the Writer adapter. In particular,
binary image bytes must not be coerced to text, and `paramId` fields must
not be mistaken for empty inline payloads.

## Parallel workstream: external assets

The external-parameter audit resolves exact `paramId` names against the
outer method parameter dictionary without exposing values. Inline image
signature/MIME validation is separate from external image references.
The exact `signData` splitting, separator/concater/concator grammar, image
ordering, and Writer anchor insertion remain unverified and are not guessed.

## Why automatic substitution is still gated

A name intersection does not prove semantic equivalence. Native Word paths
include distinct text-result, custom-property, twin-field, recipient/CC,
image, and print-field behaviors. A Writer template may represent those
through different structures. Therefore the audit deliberately does not
write every matching ID into a custom property.

## Required evidence to finish the compatibility implementation

1. An anonymized real `wordConfig` and its matching `wordBody` template.
2. A metadata-only Writer catalog from that exact template.
3. A controlled comparison of displayed field results before and after
   applying one known field update in the original Windows Word flow.
4. Separate representative examples for a plain text field, a twin field,
   recipient/CC options, an inline image, and an external `signData` image.
5. A round-trip check after Writer save/close to confirm the Almas-facing
   returned DOC retains the expected visible values and field structures.

No test or CI run is implied by this document. The new unit tests are pending.


## Native Word property index versus XML field ID — 2026-11-30

The recovered `AddCustomDocPropertiesToDic` path pairs the enumerated Word
`CustomDocumentProperties` item at index *i* with `wordConfig.fields[i]`.
The original Word property name is then retained as the descriptor/dictionary
key. Therefore the Word property name and XML field `id` are distinct
identities and must not be assumed equal.

Added `native_word_field_alignment.py` to report, per native index, the Word
property name, corresponding XML field ID/twin members, and exact-name
presence in Writer custom properties and `DocInfo.Custom` fields. It reports
property/XML-ID differences instead of treating them as errors. Writer matches
remain candidates; they do not establish semantic correctness or display
behavior. The audit is read-only and excludes field values.

Focused tests were added but have not been executed. No test or CI run is
implied by this change.


## Native special-field component transform — 2026-11-30

The recovered FillImageField path applies FindWindowExtd to exactly LetterRegistrationDate, LetterRegistrationNo, and ProduceDate when the internal viewer flag at offset +0xF0 is enabled. The helper reverses slash/hyphen-delimited components; e.g. 1405/09/30 becomes 30/09/1405. This is a field-specific compatibility behavior, not a general date formatter.

Added native_field_value_transforms.py with an explicit opt-in gate and tests for slash, hyphen, mixed separators, and untouched fields. The source of the native +0xF0 flag has not yet been mapped to a verified request setting, so the transform is deliberately not wired into the document path or enabled by default. Tests have not been run.


## Native XML attribute spelling check — 2026-11-30

The parser-side native XML property setter explicitly looks up the attribute name `concator`. The sample-schema audit had retained both `concater` and `concator` without distinguishing their native status. The audit now flags `concater` as a spelling present in XML but not recognized by the recovered native setter, while retaining `concator` as the observed native spelling. It does not alias, rewrite, or discard either attribute. This may explain a subset of fields whose formatting/assembly depends on that attribute, but requires confirmation against the affected field and raw request fixture.

Focused tests were updated but not executed.

## Expanded index-alignment metadata — 2026-11-30

The native Word property/XML index report now carries the corresponding XML field's metadata alongside each row: `encryption`, `mimetype`, `paramId`, `separator`, both raw `concater`/`concator` spellings, and whether inline text is present. The report still excludes field values and does not choose a Writer target. This makes the native index join useful as a field-by-field worklist while keeping the distinct Word property name, XML field ID, and Writer candidate identities visible.

Focused regression assertions were added for these metadata columns; they have not been run. External parameter values, image payload bytes, and `signData` assembly remain separate audits and are not inferred by this row extension.
The same row now also lists exact-name Writer target candidates found from each distinct identity source: the original Word property name, the XML field ID, and (for twin fields) each XML twin member. Candidate target kinds remain separate (custom properties, DocInfo.Custom fields, bookmarks, ranges, sections, tables, frames, graphics, indexes), and each candidate records which identity matched. No candidate is ranked or selected automatically.
The audit keeps twin parsing for the original Word property name separate from twin parsing for the indexed XML field ID. A Word property can be a single name while its paired XML `id` is a twin (or vice versa); the two identities and their Writer candidate matches are now reported independently.
