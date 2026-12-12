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

## Newly recovered flag condition

Static analysis of `GetDocFieldName` confirms that the flag is derived
from the runtime `TDocumentCProperty` dictionary stored at
`TWordViwer+0x64`. `GetDocFieldName` calls `FillPrintOptionForm` and then
`FillPrintDocFields`, sets the `+0xF0` flag to false, and enumerates the
current dictionary keys. It sets the flag to true if **any key compares equal
to `RtlDate` under Delphi `System.SysUtils.CompareText`** (case-insensitive
comparison).

This check occurs before the later `ShowRecAndCcOptionForm` and
`CostumizeRecAndCC` calls, so those recipient/CC operations do not determine
the flag. `AddCustomDocPropertiesToDic` populates separate structures at
`+0x68` and `+0x6C`; those are not the `+0x64` dictionary used by this
gate. The `+0x64` keys are populated by the print-option form and document
field passes, so they are not interchangeable with LibreOffice's imported
custom-property names.

Important limits:

- The caller must provide the post-filter runtime key set, not the original
  `wordConfig` IDs and not LibreOffice's imported custom-property list.
- The exact business association of every key removed by
  `FillPrintOptionForm` is not fully established.
- This is not a general date-format setting and must not be inferred from a
  Boolean in `wordConfig`.

The isolated helper now includes
`should_enable_native_special_field_transform(property_keys)`, which mirrors
this condition and is covered by tests. It is not connected to document-open,
field population, or Writer mutation.

The diagnostic inventory now reports unique exact-name
WordConfig-to-custom-property candidates separately from Writer text-field
structure candidates. This avoids positional joins, but remains diagnostic
only; it does not prove that the native `+0x64` dictionary uses the same
names or authorize a Writer update.

## Code carried forward

`python/src/emwat_linux/native_field_value_transforms.py` contains the pure
component-reversal helper, the recovered key-set gate, and an explicit
opt-in application function. No production call site derives or enables the
gate yet.

The native field-destination analysis separately establishes that the four
recipient/CC identifiers (`Receivers`, `ReceiverDeps`, `ccReceivers`,
`ccReceiverDeps`) use Word `Field.Result.Text`. Other fields in the
`FillImageField` branch use `CustomDocumentProperties[index]` when their
exact ID exists in the runtime dictionary; otherwise they fall back to
`Field.Result.Text`. This is a Word-side destination classification, not a
verified LibreOffice target mapping.

## Other native field-pipeline facts

- `GetDocFieldIndex` extracts active Word `DOCPROPERTY` identifiers and
  resolves them through the single/twin XML descriptor maps.
- `AddCustomDocPropertiesToDic` pairs Word custom-property entry `i` with
  `wordConfig.fields[i]`; the original unsplit Word property name remains
  the dictionary key, and the XML `id` is a separate identity.
- Twin descriptors use the dagger-delimited pair; native lookup returns the
  opposite member and then scans Word's Fields collection for its partner.
- The parser-side setter recognizes the exact XML attribute `concator`.
  The spelling `concater` is not an established alias. Do not normalize it.
- Word's property enumeration order is not proven equivalent to LibreOffice's
  imported property order. Do not use equal counts or index order alone as a
  production Writer mapping.

## Required next reverse-engineering evidence

1. Obtain one sanitized real failing DOC/DOCX and the exact corresponding
   captured `wordConfig` request for that document.
2. Record the three raw field values and their exact field IDs, plus the
   post-filter Word property key set (metadata only).
3. Reconstruct the `FillPrintOptionForm` key-removal behavior for that exact
   template and verify the resulting `+0xF0` gate.
4. Inspect the same document in Microsoft Word and LibreOffice and compare the
   actual field codes, custom properties, and displayed results.
5. Establish the exact Writer target for each field before wiring the
   transform into the Linux document path.

## Verification status

- Native component-reversal algorithm: recovered from disassembly.
- Native `+0xF0` gate condition: recovered to post-filter runtime keys; the
  exact key set for the user's affected template remains unverified.
- Isolated Python helper and gate tests: updated in this branch; CI result
  must be checked after this commit.
- Real DOC/DOCX + matching `wordConfig` fixture: not available in this audit.
- Writer property/text-field mapping for the three IDs: unresolved.
- Microsoft Word vs LibreOffice template regression: not yet performed.

Do not mark registration date or letter number as fixed until the exact
template key set, Writer target mapping, and real round-trip regression pass.

## Linux gate correction — 2026-12-10

The first Linux draft incorrectly used LibreOffice's custom-property inventory
as a proxy for the native `TDocumentCProperty (+0x64)` key set. The complete
`GetDocFieldName` trace shows that it calls `FillPrintDocFields`, which
enumerates Word Fields, before checking that dictionary for the exact
`RtlDate` key and setting the viewer's `+0xF0` flag.

The Linux gate now uses the positive evidence subset available from actual
Writer `DocInfo.Custom` text fields (`catalog.text_fields[].custom_property_name`).
A bare custom document property named `RtlDate` is insufficient; the
corresponding document field must also exist. If LibreOffice does not expose
that field as `DocInfo.Custom`, the gate remains off rather than guessing.
Exact, unambiguous custom-property updates remain separate from this gate.

Regression tests cover both cases: a bare `RtlDate` property does not activate
the transform, while an actual `DocInfo.Custom` field named `RtlDate` does.
This aligns the positive gate with the native Word Fields collection without
claiming the entire native dictionary has been reproduced. It does not by
itself resolve the blank date/number report on the Almas fixture.

## Separate print-handler content-control path

The parallel Word-print trace also resolved `TEmwatDocPrintHandler`'s
`SetCCValueForMain`, `SetCCValueForArchive`, and `SetCCValueForSelected`
procedures. These paths parse Word `DOCPROPERTY` field codes and route only
the recipient/CC identifiers `Receivers`, `ReceiverDeps`, `ccReceivers`, and
`ccReceiverDeps` into their corresponding content-control collections. They
are a separate print-handler path and do not establish the target mapping for
`LetterRegistrationDate` or `LetterRegistrationNo`. Keep them separate from
`TWordViwer.GetDocFieldIndex` / `FillMSWFields` when interpreting the Almas
letter diagnostic.

## Native RtlDate gate dataflow — 2026-12-10

`TWordViwer.GetDocFieldName` (`0x004BB81C`) calls `FillPrintOptionForm`
(`0x004D1808`) and then `FillPrintDocFields` (`0x004CB638`) before scanning
the `+0x64` dictionary for `RtlDate`. `FillPrintDocFields` iterates the Word
Fields collection and populates the dictionary from document field names.
When `RtlDate` is found, the viewer's `+0xF0` flag is set. This is a document
field-presence gate, not a global instruction to reverse all dates.

The Linux `WriterDocumentCatalog` currently exposes names for imported
`DocInfo.Custom` fields, not every possible Word field-code type. The gate
therefore uses those names only as positive evidence; it does not infer a
missing native key from the general custom-property list.
