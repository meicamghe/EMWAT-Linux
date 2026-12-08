# Word field destination-labelled branches — FillImageField COM trace (2026-12-08)

## Evidence source

- Repository: `meicamghe/EMWAT-Linux`
- Branch: `release/offline-test-baseline-20261205`
- Native module: `EmwatMethods.bpl1`
- Procedure: `TWordViwer.FillImageField`, VA `0x004BC30C–0x004BC97F`
- Dispatch wrapper: `FillTextField`, VA `0x004BC980–0x004BCA87`
- Trace workflow: [run 48026784743](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48026784743), completed successfully.
- Artifact: `emwat-wordviewer-runtime-maps`, ID `16152286689`, SHA-256 `4164e3cf710ce6824d74dc60deedaa19fee595b2e5d1d9d6fb88d4f67b54a654`.

The artifact's procedure disassembly and decoded literal strings are the evidence. Workflow success means the extraction completed; it does not mean every requested string target decoded correctly.

## Confirmed dispatch

`FillTextField` checks the field descriptor and calls `FillImageField` when the descriptor is empty or equals `text/plain`. A non-empty descriptor unequal to `text/plain` skips that call. This establishes that plain-text Word fields enter the same downstream writer routine; it does not by itself identify the setter.

## Destination-labelled branches in FillImageField

`FillImageField` first uses the field name to query `TWordViwer+0x64` (the `TDocumentCProperty` map):

- `0x004BC42B`: key lookup in the `+0x64` map via `0x004D3DF8` (body-confirmed ContainsKey).
- `0x004BC45E`: retrieves the `TDocumentCProperty` object via `0x004D34B0` (body-confirmed GetItem).
- `0x004BC463`: reads object `Index` at `+0x04`.

The routine has a separate +0x64 custom-property-index diagnostic path and two execution paths that converge on one proven Word field-result text setter. The exact WordXP interface declarations now resolve the COM slots and string argument flow:

### A. +0x64 CustomDocumentProperties index diagnostic (not a setter)

When the field key exists in TWordViwer+0x64, FillImageField retrieves the
TDocumentCProperty object, reads Index at +0x04, emits the diagnostic below
at 0x004BC4BB–0x004BC4CA, and jumps to the epilogue at 0x004BC5EF. This path
does not call Field.Get_Result or Range.Set_Text. It records/reports the
custom-property index; it does not prove a CustomDocumentProperties write.
The diagnostic is:

```
"%s" field value stored in CustomDocumentProperties[%d]
```

The diagnostic is referenced at 0x004BC82C. The early jump to 0x004BC5EF is the decisive control-flow fact: no subsequent text setter or custom-property setter is executed on this path.

**Not yet proven:** the exact WordXP type-library member names corresponding to the COM vtable slots, the exact source of the value argument, and whether `Prop` is used as the property name, an intermediate key, or a separate discriminator in every producer branch. Do not assign names to the vtable slots from offsets alone.

### B. Field.Result.Text setter

When the +0x64 map does not take the early-return path, FillImageField can
reach the text-result setter. The direct path at 0x004BC584–0x004BC5B9
prepares a string, calls Field.Get_Result at +0x40, then calls Range.Set_Text
at +0x20 with the prepared string. The alternate pre-write path at
0x004BC4EF–0x004BC582 performs extra interface calls first, then converges
on the same setter sequence at 0x004BC51D–0x004BC544. The diagnostic is:

```
field value stored on Field.Result.Text area.
```

The literal is referenced at `0x004BC8A8`; the log call occurs at `0x004BC5BE–0x004BC5CA`. The routine then invokes another field-interface method at `+0x38` with `-1`, followed by the diagnostic `field locked.` at `0x004BC910`.

The type-library crosswalk proves the actual assignment: Field +0x40 = Get_Result, returned Range +0x20 = Set_Text. The BSTR is pushed before Get_Result and remains for the subsequent Set_Text call. After the log, Field +0x38 is called with -1; the imported declaration identifies this as Set_Locked(True).

## Important correction to the latest format-string trace

Run `48026784743` succeeded and produced the requested procedure artifacts. However, the added targets `0x004CCB38`, `0x004CCB44`, `0x004CCB60`, `0x004CCB6C`, `0x004CCB80`, `0x004CCB90`, and `0x004CCBA0` did **not** decode as valid Delphi string literals: their output is binary/code-like garbage. Therefore this run does not resolve the exact format strings used to construct `TDocumentCProperty.Index` and `Prop`. The run's success must not be reported as successful decoding of those constants.

The useful confirmed diagnostic literals are instead the correctly decoded strings at `0x004BC82C` and `0x004BC8A8`, both in the earlier FillImageField string inventory already included in the artifact.

## Implications for Linux Writer mapping

The native control flow contains one confirmed plain-text field-result setter and a separate custom-property-index diagnostic path:

1. The +0x64 map hit reads TDocumentCProperty.Index, logs CustomDocumentProperties[index], and returns without a setter.
2. The normal text route calls Field.Get_Result → Range.Set_Text(value) → Field.Set_Locked(True).
3. When the viewer +0xFC condition selects the alternate pre-write route, additional +0x2F0/+0x2EC interface calls occur before the same Range.Set_Text operation; their exact receiver/semantics remain open.
3. The `+0x64` map and its `Index` are part of selecting the branch; this must not be conflated with the separate `+0x68` WordConfig field map or `+0x6C` TwinField map.
4. The Linux implementation must represent the confirmed Word field-result write separately from the existing Writer custom-property update. Do not treat the +0x64 log as authorization to write a UNO custom property.
5. The existing guarded Writer update APIs remain usable as low-level mechanisms, but the service must not select a destination from field-name similarity or enumeration order.

## Current Writer-side implementation boundary

The current adapter method apply_word_config_text_fields() is a custom-property-only pipeline. It is not yet the Linux equivalent of the now-proven native Word Field.Result.Text setter. Its path is:

1. `build_word_config_text_updates()` decodes selected text fields using an explicit source-field-index to target-property-name mapping.
2. `as_custom_property_update_mapping()` converts those entries into a custom-property mapping.
3. `apply_custom_property_updates()` calls `set_custom_document_properties()` on existing UNO user-defined document properties.
4. The adapter then calls `refresh_writer_text_fields()` so imported Writer `DOCPROPERTY` results can refresh.

The strict setter validates that every target property already exists, captures prior values, and attempts rollback after a partial failure. It does not create properties, infer target names, or write a Writer text range directly. The `writer_fields.py` helper only refreshes imported text fields. Consequently, the existing explicit Writer API covers a controlled **custom-property update + field refresh** path; a separate controlled Writer text-range/field update API and evidence-backed target mapping are still required for the native Field.Result.Text route.

Evidence: `python/src/emwat_linux/libreoffice_adapter.py` (`apply_word_config_text_fields`, `apply_custom_property_updates`), `word_config_updates.py`, `writer_properties.py`, `writer_fields.py`, and `tests/test_word_config_updates.py`.

## Next reverse-engineering tasks

1. Resolve the WordXP COM interface vtables for the document `+0x2F0/+0x2EC` calls and field `+0x40/+0x38` calls using the exact type library/interface inheritance and argument order.
2. Trace the value source passed to each COM call, including the `TDocumentCProperty.Prop` field and the actual field text/value object.
3. Correct the PE string decoder's target-address handling for the `0x004CCBxx` constants; verify section mapping and Delphi UnicodeString header/pointer interpretation before retrying.
4. Build separate fixture-backed Writer mapping records for CustomDocumentProperties and Field.Result.Text. Keep unknown entries untouched.
5. Add regression tests for both branches, including empty values, Persian text, duplicate field names, and roundtrip serialization.

## Validation boundary

This is static reverse-engineering evidence from the supplied native binary. It does not prove that the current Linux service applies WordConfig values to Writer, nor that all Almas templates use either branch in the same way. Live Almas roundtrip and physical printer/scanner acceptance remain untested.


## Setter identity correction

The exact Word XP imported interface declarations resolve the callsite:
Field +0x40 = Get_Result, Range +0x20 = Set_Text, and Field +0x38 =
Set_Locked. The value argument is pushed before Get_Result and consumed by
Range.Set_Text. See
[the type-library crosswalk](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).
