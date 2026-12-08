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

## Confirmed Word field-result setter and separate +0x64 diagnostic

FillImageField first queries TWordViwer+0x64 by field key:
- 0x004BC42B: ContainsKey on the +0x64 TDictionary.
- 0x004BC45E: GetItem on the same map.
- 0x004BC463: reads TDocumentCProperty.Index at +0x04.

If the key is found, the routine emits the CustomDocumentProperties[index]
diagnostic at 0x004BC4BB–0x004BC4CA and jumps to the epilogue at 0x004BC5EF.
This is an early-return diagnostic/classification path. It does not execute
Field.Get_Result or Range.Set_Text and is not proof of a custom-property write.

When the +0x64 map does not take that early return, the routine reaches one
native text setter through two control-flow paths.

### Direct path (+0xFC == -1)

At 0x004BC584–0x004BC5B9:
1. 0x004BC592 prepares the string temporary from the parent FillTextField
   frame through helper 0x00401358.
2. 0x004BC595 pushes the prepared string argument before the Get_Result call.
3. 0x004BC5A8 calls Wordxp.Field +0x40.
4. 0x004BC5B6 calls +0x20 on the returned Range interface.
5. The log at 0x004BC5BE follows the write.
6. 0x004BC5CD–0x004BC5D8 calls Field +0x38 with -1.

### Additional pre-write path (+0xFC != -1)

At 0x004BC4EF–0x004BC582 the routine performs additional interface calls
at +0x2F0 and +0x2EC, then converges on the same text setter sequence:
- 0x004BC51D prepares the string;
- 0x004BC533 calls Field +0x40;
- 0x004BC541 calls returned Range +0x20;
- the path then joins the Field.Result.Text diagnostic and lock operation.

The TD32 FillImageField signature types the receiver at [ebp-0x1c] as its
Wordxp._Document first argument. The Office 10 WordXP.pas crosswalk resolves
+0x2F0 as _Document.Unprotect (before the text write) and +0x2EC as
_Document.Protect (after the text write). The Unprotect password argument comes from TWordViwer+0x100. The Protect
argument positions are resolved from the stack order: TWordViwer+0xFC is
Protect.Type, the local OleVariant at [EBP-0x48] is Protect.NoReset, and
TWordViwer+0x100 is Protect.Password. The value/initialization semantics of
the NoReset temporary and the owning-field producer for +0xFC/+0x100 remain
open; helper 0x00403550 is included in the expanded runtime trace.

## Word XP vtable crosswalk

The pinned Office 10 WordXP.pas import unit declares Field and Range in the
same order as the BPL's Wordxp.Field IID. After seven inherited COM slots:
- Field +0x40 = Get_Result, returning a Range interface.
- Range +0x20 = Set_Text, accepting a WideString.
- Field +0x38 = Set_Locked, accepting WordBool.

The string is pushed before Get_Result and remains on the stack for the
subsequent Range.Set_Text call. The -1 argument to Field +0x38 is True.

Full slot arithmetic, imported interface declarations, and disassembly:
[Word XP Field/Range setter trace](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).

The +0x64 diagnostic and native text setter are separate branches. Do not
treat the former as a property write. +0xFC is an observed branch discriminator;
TDocumentCProperty.Index is a separate value.

## Important correction to the latest format-string trace

Run `48026784743` succeeded and produced the requested procedure artifacts. However, the added targets `0x004CCB38`, `0x004CCB44`, `0x004CCB60`, `0x004CCB6C`, `0x004CCB80`, `0x004CCB90`, and `0x004CCBA0` did **not** decode as valid Delphi string literals: their output is binary/code-like garbage. Therefore this run does not resolve the exact format strings used to construct `TDocumentCProperty.Index` and `Prop`. The run's success must not be reported as successful decoding of those constants.

The useful confirmed diagnostic literals are instead the correctly decoded strings at `0x004BC82C` and `0x004BC8A8`, both in the earlier FillImageField string inventory already included in the artifact.

## Implications for Linux Writer mapping

The native control flow contains one confirmed plain-text field-result setter and a separate custom-property-index diagnostic path:

1. The +0x64 map hit reads TDocumentCProperty.Index, logs CustomDocumentProperties[index], and returns without a setter.
2. The normal text route calls Field.Get_Result → Range.Set_Text(value) → Field.Set_Locked(True).
3. When the viewer +0xFC condition selects the alternate route, the routine calls `_Document.Unprotect(Password)`, performs the same `Range.Set_Text` operation, then calls `_Document.Protect(Type, NoReset, Password)`. The method identities and argument positions are resolved from the imported Office 10 `_Document` interface; the semantic value of the `NoReset` temporary remains open.
3. The `+0x64` map and its `Index` are part of selecting the branch; this must not be conflated with the separate `+0x68` WordConfig field map or `+0x6C` TwinField map.
4. The Linux implementation must represent the confirmed Word field-result write separately from the existing Writer custom-property update. Do not treat the +0x64 log as authorization to write a UNO custom property.
5. The Linux adapter now has a rollback-capable explicit `XTextRange` batch update primitive in addition to the custom-property update path. It requires caller-supplied stable, non-overlapping ranges; no field-to-range discovery or production request integration is enabled. The service must not select a destination from field-name similarity or enumeration order.

## Current Writer-side implementation boundary

The current adapter method apply_word_config_text_fields() is a custom-property-only pipeline. It is not yet the Linux equivalent of the now-proven native Word Field.Result.Text setter. Its path is:

1. `build_word_config_text_updates()` decodes selected text fields using an explicit source-field-index to target-property-name mapping.
2. `as_custom_property_update_mapping()` converts those entries into a custom-property mapping.
3. `apply_custom_property_updates()` calls `set_custom_document_properties()` on existing UNO user-defined document properties.
4. The adapter then calls `refresh_writer_text_fields()` so imported Writer `DOCPROPERTY` results can refresh.

The strict setter validates that every target property already exists, captures prior values, and attempts rollback after a partial failure. It does not create properties, infer target names, or write a Writer text range directly. The `writer_fields.py` helper only refreshes imported text fields. Consequently, the adapter now exposes two separate low-level mechanisms: a controlled **custom-property update + field refresh** path, and a rollback-capable **explicit XTextRange replacement** path. The latter is not yet wired to EditWord requests; an evidence-backed field-index-to-Writer-range registry and matching fixtures are still required.

Evidence: `python/src/emwat_linux/libreoffice_adapter.py` (`apply_word_config_text_fields`, `apply_custom_property_updates`), `word_config_updates.py`, `writer_properties.py`, `writer_fields.py`, and `tests/test_word_config_updates.py`.

## Next reverse-engineering tasks

1. Resolve the value/producer semantics for `TWordViwer+0xFC/+0x100` and the `Protect.NoReset` temporary using helper `0x00403550` and class-field references.
2. Correct the PE string decoder's target-address handling for the `0x004CCBxx` constants; verify section mapping and Delphi UnicodeString header/pointer interpretation before retrying.
3. Build a fixture-backed Word field-index → Writer XTextRange registry and connect it to the request path only after the same-template mapping is proven.
4. Add real UNO roundtrip tests for range replacement, formatting preservation, empty values, Persian text, and failure rollback; keep unknown entries untouched.

## Validation boundary

This is static reverse-engineering evidence from the supplied native binary. It does not prove that the current Linux service applies WordConfig values to Writer, nor that all Almas templates use either branch in the same way. Live Almas roundtrip and physical printer/scanner acceptance remain untested.


## Setter identity correction

The exact Word XP imported interface declarations resolve the callsites: `Field +0x40 = Get_Result`, `Range +0x20 = Set_Text`, `Field +0x38 = Set_Locked`, `_Document +0x2F0 = Unprotect`, and `_Document +0x2EC = Protect`. The value argument is pushed before `Get_Result` and consumed by `Range.Set_Text`. The alternate path wraps the text setter in document protection calls; the direct path locks the field afterward. See [the type-library crosswalk](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).
