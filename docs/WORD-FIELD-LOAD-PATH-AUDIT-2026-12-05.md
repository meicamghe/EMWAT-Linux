# EMWAT Word field loading path audit — 2026-12-05

## Scope

Read-only audit of the current Ubuntu 26.04 bridge branch after the report
that some fields which previously loaded are now blank. This audit does not
change runtime behavior and does not include any Almas site address.

## Confirmed request path

1. `parse_editword_request` reads `wordConfig` and `wordBody`.
   - `wordConfig` is Base64-decoded and parsed as XML.
   - `wordBody` is Base64-decoded into the original Word document bytes.
   - `signData` and auxiliary parameters such as `letterImages` remain opaque
     strings at this boundary.
2. `parse_word_config` preserves every field node, its XML attributes, its
   text, duplicates, and original order.
3. `decode_word_fields` decodes each field according to its own
   `encryption` attribute. It does not choose a Writer destination.
4. `resolve_external_parameter_bindings` binds `paramId` to an exact outer
   request parameter and records presence/metadata. It intentionally does
   not split, concatenate, decode, or apply the payload.
5. `LibreOfficeAdapter.open_document` opens `wordBody` in Writer and captures
   read-only inventories. It does not automatically apply parsed WordConfig
   text fields, image fields, or external parameter payloads.
6. Text updates require an explicit field-index-to-Writer-property map via
   `apply_word_config_text_fields`. Image updates likewise require an
   explicit evidence-backed target map. Neither map is inferred during normal
   document open.

## What this establishes

- The parser tests cover preservation of field order/duplicates, URL-encoded
  text, Base64 image bytes, and exact external-parameter binding.
- The adapter tests explicitly verify that open-time inventories are
  read-only and that config fields remain unassociated when no verified
  Writer target is known.
- Therefore this branch's normal open path is not a complete implementation
  of WordConfig-to-Writer field population. It can open the Word body while
  leaving some fields unapplied.
- This is a confirmed capability gap in the current branch, but it does not
  by itself prove the cause of the user's newly observed regression. A prior
  working package may have had a different field mapping or may have relied
  on a particular template's embedded field results.

## Regression-isolation plan

Before changing runtime mapping:

1. Identify 2–3 exact blank field IDs and one field that still loads.
2. Obtain a sanitized failing Word document and its matching captured
   `wordConfig` (same request/session). Do not share credentials, signatures,
   personal data, or the Almas page address.
3. Compare field ID, value presence, `mimetype`, `encryption`, `paramId`,
   `separator`, `concater`, and `concator` metadata.
4. Compare the document's actual Writer custom properties, DOCPROPERTY codes,
   bookmarks/text fields, and image anchors against the read-only inventories.
5. Determine whether each blank field is:
   - absent/empty in the incoming WordConfig,
   - present but decoded incorrectly,
   - backed by an external parameter not yet applied,
   - present in Word but lacking a verified Writer destination, or
   - present in Writer but not refreshed/rendered.
6. Add a fixture-backed regression test for the exact failure before wiring
   any new mapping. Never use field enumeration position alone as proof of
   semantic mapping.

## Safety boundary

Do not enable the isolated native date/letter-number component reversal as a
general field transform. Its native flag source and Writer target mapping are
still unresolved. Do not guess `concater`/`concator` equivalence or
signData concatenation semantics. Keep the date/number helper opt-in and
unwired until the matching request fixture establishes the gate.

## Current conclusion

Request parsing and field decoding are implemented; automatic population of
all WordConfig fields into Writer is not. The next safe code change depends on
the exact missing field IDs and a matching sanitized document/request fixture.
