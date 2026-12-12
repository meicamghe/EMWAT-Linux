# Native Word field-to-WordConfig dataflow — 2026-12-08

## Scope and evidence

This note records a body-level reconstruction of `TWordViwer.GetDocFieldIndex` and its directly related helpers. It is based on the checked-in `analysis-input/EmwatMethods.bpl1` and the archived GitHub Actions trace artifacts:

- `emwat-parallel-word-text-field-dispatch`, run `47526101427`, artifact `15935535600`.
- `emwat-wordviewer-runtime-maps`, run `48046037731`, artifact `16162161430`.

The `GetDocFieldIndex` body at `0x004C0550–0x004C1793` is 4,676 bytes and was decoded completely in the archived trace. `FillMSWFields` (`0x004C009C`), `FillTwinFields` (`0x004C02EC`), and `AddImagesToDoc` (`0x004C0410`) also have complete procedure traces. This is static native-code evidence, not a live Microsoft Word/Almas or LibreOffice acceptance test.

## Recovered lookup sequence

For each item in the Word document's Fields collection, `GetDocFieldIndex` performs this sequence:

1. Reads the Word Fields collection count through the collection interface (`+0x28`) and iterates a one-based item index beginning at 1.
2. Retrieves the current Word Field item through the collection's item accessor (`+0x38`).
3. Reads the field-associated code/range text through the returned COM objects. The exact member names for every intermediate vtable slot are not asserted here.
4. Passes that text to `FindFieldInActivefields` (`0x004BC170`). The active-field helper resolves the field identifier from the Word field-code text; the native active-field parser recognizes `DOCPROPERTY` field codes.
5. Passes the resulting field identifier to the short `GetXmlFieldInfo` overload (`0x004BFC18`). This resolves the identifier through the XML configuration dictionaries and returns an XML configuration index plus twin metadata.
6. Uses the resolved descriptor and the current Word Field context to select the normal text/value path or the twin/image path. Several branches call `SetFieldValue`, `FillTextField`, and `FillMSWFields`.

The important relationship is therefore **Word Field code/name → active-field identifier → XML configuration dictionary lookup**. It is not a positional zip between `wordConfig.fields[i]` and the Word Fields collection.

## Exact meanings of the lookup outputs

The short `GetXmlFieldInfo` overload initializes its output index to `-1` and its twin Boolean to false.

- Primary map: it checks `TWordViwer+0x68`, whose value type is `TXmlWordConfigField`. On a match, it returns the record's `Index` at object offset `+0x04` and its configured field string at `+0x08`.
- Twin map: if the primary map misses, it checks `TWordViwer+0x6C`, whose value type is `TXmlWordConfigTwinField`. It compares the input identifier against the two names at object offsets `+0x08` and `+0x0C`; on a match it returns the opposite name, the record's `Index` at `+0x04`, the associated field string at `+0x10`, and sets the twin Boolean true.

This confirms that the returned configuration index, the active-field identifier, and the optional twin partner name are separate outputs. The index is not the Word Fields collection index and is not the custom-document-property index.

## Twin-field resolution

When the twin Boolean is true, `GetDocFieldIndex` calls `FillTwinFields` (`0x004C02EC`) with the twin partner name and the current Word Fields index.

`FillTwinFields` scans the Word Fields collection from the supplied current index, retrieves each Field item, extracts its field-code text, passes that text through `FindFieldInActivefields`, and compares the resulting identifier with the requested twin name. It returns the matching Word Fields collection index; zero is the not-found result.

The caller then passes the original and matching Word field indices into `AddImagesToDoc` (`0x004C0410`). The error path uses the native missing-twin error `Err_20006` (“Field … of Twin fields not found in Doc.”). Do not flatten the two twin names into one field ID or assume the XML configuration index is the matching Word Field index.

## The two internal MSW association arrays

`FillMSWFields` (`0x004C009C`) maintains two separate viewer-owned arrays:

- `TWordViwer+0xE8`: an eight-byte-stride record containing the supplied field-name/string value, a byte discriminator, and a companion index linking to the second array.
- `TWordViwer+0xEC`: a separate eight-byte-stride record containing an interface/object association derived from the Word Fields collection, a byte discriminator, and a dynamic UTF-16 string array in the branch that populates that payload.

The procedure uses the discriminator to decide whether it also creates the companion `+0xEC` entry. The paired indices are consumed later by `WordAppDocumentBeforeClose` and the print-field path. These are native association structures; their array positions must not be re-labelled as XML field indices or Writer positions.

`GetDocFieldIndex` has three direct calls to `FillMSWFields` under different branches. `FillMSWFields` also has a direct caller in `GetCaptionItemFont`, so not every record in these arrays necessarily originates from the main field-discovery pass.

## Distinct index domains — keep them separate

| Domain | Source | Meaning |
|---|---|---|
| Word Field index | One-based loop in `GetDocFieldIndex` | Position in the Word Fields collection |
| XML field index | `TXmlWordConfigField.Index` or `TXmlWordConfigTwinField.Index` | Configuration record index returned by `GetXmlFieldInfo` |
| Twin partner index | Return value from `FillTwinFields` | Position of the matching second Word Field |
| Custom-property index | `TDocumentCProperty.Index` in `TWordViwer+0x64` | Separate custom-document-property index |
| MSW array index | Entries in `TWordViwer+0xE8/+0xEC` | Internal native association-array positions |

No equality or ordering relationship between these domains is established by the trace.

## Writer implementation consequences

1. Do not map WordConfig fields to Writer fields by XML order, Word collection order, or UNO enumeration order.
2. Preserve exact field identifiers, XML configuration indices, descriptor kind, and both twin names as separate metadata.
3. Build any future Writer target registry from the actual DOCX field-code structure and a verified mapping to stable UNO field/range objects. A `DOCPROPERTY` code name is useful evidence, but it does not by itself prove which UNO object/range should be mutated after import.
4. The native plain-text setter is separately proven as `Field.Get_Result → Range.Set_Text(value) → Field.Set_Locked(True)`; `SetFieldValue` remains a model decoding/update routine, not that final COM setter.
5. Keep the current Writer mutation API explicit and caller-mapped. Do not wire automatic request-time writes until a sanitized DOCX, its exact matching WordConfig request, and the expected native output are available and the Writer target mapping is verified.
6. Do not conflate the long `GetXmlFieldInfo` overload at `0x004BCA88` with this short dictionary resolver. The direct-call scan shows the long overload is called by `GetCaptionItemFont` and `WordAppDocumentBeforeClose`; the main `GetDocFieldIndex` path calls the short overload at `0x004BFC18`.

## Remaining proof boundary

This trace resolves how native Word Field identifiers are found and mapped to the XML configuration dictionaries, and how twin partner fields are located in the Word Fields collection. It does not yet prove the exact UNO object/range corresponding to each field in an arbitrary imported DOCX, nor the complete semantics of every external-parameter/multi-value branch. A matching sanitized DOCX + exact request WordConfig + expected native Word output is still required before enabling automatic Writer field mutation.

## Full procedure confirmation — 2026-12-10

The complete native procedure is `TWordViwer.GetDocFieldIndex` at
`0x004C0550` (4,676 bytes). It enumerates the Word Fields collection,
reads each field's code text, applies active-field/duplicate filtering, and
resolves field configuration through the XML field-info helpers. The
signature-image branch is distinct from ordinary text filling: it classifies
signature end markers with `^sign.*end[0-2]?[0-9]?$`, calls
`FillTwinFields` (`0x004C02EC`) to find a paired field, and only then calls
`AddImagesToDoc` (`0x004C0410`).

`AddImagesToDoc` verifies the XML MIME value is `image/*` before calling
`GetCaptionItemFont` (`0x004C19C0`). That helper handles `signData` through
the viewer's `+0xF4` value, decodes separated image segments, enforces a
1,024-byte minimum per decoded segment, and writes accepted segments to
`.jpg` files. The exact final placement operation is still unresolved.

The native `FillTextField` -> `FillImageField` call path is separate from the
open-time `GetDocFieldIndex` -> `AddImagesToDoc` branch. Do not treat
`FillImageField` alone as proof of the open-time signature insertion path.
