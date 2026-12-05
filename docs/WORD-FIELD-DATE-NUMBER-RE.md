# EMWAT Word registration date / letter number reverse engineering

## Confirmed native behavior

The recovered Word-viewer trace identifies a special transformation path in
`FillImageField`: when the internal viewer flag at offset `+0xF0` is enabled,
`FindWindowExtd` is applied only to these exact field identifiers:

- `LetterRegistrationDate`
- `LetterRegistrationNo`
- `ProduceDate`

The helper scans the string, separates slash and hyphen delimiters from the
components, then rebuilds the sequence in reverse order while preserving the
delimiters. This is a component-order reversal, not a calendar parser or
locale-aware date formatter. Example: `1405/09/30` becomes `30/09/1405`.

The exact source of the viewer flag `+0xF0` has not yet been mapped to a
request parameter or `wordConfig` setting. Therefore the transformation must
remain opt-in and must not be enabled by guessing.

## Code carried forward

`python/src/emwat_linux/native_field_value_transforms.py` contains a pure,
isolated implementation of the recovered helper and an explicit flag gate.
Its tests cover the three exact IDs, slash/hyphen/mixed separators, empty
components, and the disabled-by-default behavior.

This module is intentionally not called by `LibreOfficeAdapter`,
`build_word_config_text_updates`, or document-open flow. The current adapter
requires an evidence-backed source-index-to-Writer-target mapping and does not
apply parsed `wordConfig` automatically.

## Other native field-pipeline facts

- `GetDocFieldIndex` extracts active Word `DOCPROPERTY` identifiers and
  resolves them through the single/twin XML descriptor maps.
- Twin descriptors use the dagger-delimited pair; native lookup returns the
  opposite member and then scans Word's Fields collection for its partner.
- The parser-side setter recognizes the exact XML attribute `concator`.
  The spelling `concater` is not an established alias. Do not normalize it.
- A field's position in `wordConfig.fields` is not, by itself, proof of its
  target Writer custom property or text-field result. Do not infer mappings
  from enumeration order.

## Required next reverse-engineering evidence

1. Obtain one sanitized real failing DOC/DOCX and the exact corresponding
   captured `wordConfig` request for that document.
2. Record the three raw field values and their exact field IDs, including
   attributes such as `encryption`, `concator`, `concater`, and any setting
   that could control the viewer flag.
3. Trace the write/read of viewer offset `+0xF0` back to its constructor or
   request/configuration assignment; do not assume it is a date-format option.
4. Inspect the same document in Microsoft Word and LibreOffice and compare the
   actual field codes, custom properties, and displayed results.
5. Only after the flag and target mapping are established, add an integration
   test and wire the transform at the verified point in the field pipeline.

## Verification status

- Native component-reversal algorithm: recovered from disassembly.
- Isolated Python helper and unit tests: present in this branch; CI result
  must be checked after this commit.
- Viewer-flag source: unresolved.
- Real DOC/DOCX + matching `wordConfig` fixture: not available in this audit.
- Writer property/text-field mapping for the three IDs: unresolved.
- Microsoft Word vs LibreOffice template regression: not yet performed.

Do not mark registration date or letter number as fixed until the last three
items have evidence-backed passing tests.
