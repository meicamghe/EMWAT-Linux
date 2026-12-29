# Word XP Field.Result.Text setter — type-library crosswalk (2026-12-08)

## Executive result

The native TWordViwer.FillImageField routine **does write plain text into a Word field result**. The previously reported “getter-shaped only” interpretation is superseded.

The decisive evidence is the exact Office XP/Word 10 imported interface declaration in WordXP.pas, cross-checked against the BPL's Wordxp.Field IID and the actual FillImageField call sequence:

- Wordxp.Field +0x40 is Get_Result and returns a Range interface.
- Range +0x20 is Set_Text.
- Wordxp.Field +0x38 is Set_Locked; the call passes -1, i.e. True.

Thus the sequence is Field.Get_Result → Range.Set_Text(value) → Field.Set_Locked(True).

## Type-library source and identity cross-check

Reference source: [WordXP.pas, webSAMS repository, pinned commit](https://github.com/rfriedr1/webSAMS/blob/2c0f5a5b8aa0197261403e6740d3b8109eb8dac3/delphi-code/Worddriver/WordXP/WordXP.pas)

- The file header states it was generated on 2003-12-11 from C:\Program Files\Microsoft Office\Office10\MSWORD.OLB.
- The checked-in BPL's RTTI identifies Wordxp.Field with IID 0002092F-0000-0000-C000-000000000046, matching the imported unit.
- The imported unit declares Range with IID 0002095E-0000-0000-C000-000000000046 and Field with IID 0002092F-0000-0000-C000-000000000046.
- COM vtable byte offsets include the seven inherited IUnknown/IDispatch slots (0x00–0x18); the first interface-declared method is at +0x1C.

## Exact slot calculation from the imported declarations

### Wordxp.Field

| Byte offset | Imported declaration | Result |
|---:|---|---|
| +0x1C | Get_Application | WordApplication |
| +0x20 | Get_Creator | Integer |
| +0x24 | Get_Parent | IDispatch |
| +0x28 | Get_Code | Range |
| +0x2C | Set_Code | Range input |
| +0x30 | Get_Type_ | WdFieldType |
| +0x34 | Get_Locked | WordBool |
| +0x38 | Set_Locked | WordBool input |
| +0x3C | Get_Kind | WdFieldKind |
| +0x40 | Get_Result | Range interface |
| +0x44 | Set_Result | Range input |

### Wordxp.Range

| Byte offset | Imported declaration | Result |
|---:|---|---|
| +0x1C | Get_Text | WideString |
| +0x20 | Set_Text | WideString input |
| +0x24 | Get_FormattedText | Range |
| +0x28 | Set_FormattedText | Range input |

These positions are derived by counting each declared safecall method in order after the seven inherited COM slots, not by guessing from the method names.

### Wordxp._Document protection slots

The same imported unit resolves the extra document-interface calls in
FillImageField. The TD32 symbol for FillImageField explicitly types its first
interface argument as Wordxp._Document, and the receiver used at +0x2F0/+0x2EC
is the corresponding parent-frame local at [ebp-0x1c].

After the seven inherited COM slots, the _Document declaration places:
- +0x2EC = Protect(Type_: WdProtectionType; var NoReset: OleVariant;
  var Password: OleVariant);
- +0x2F0 = Unprotect(var Password: OleVariant).

This identifies the extra pre-write sequence by method slot, not just by
log wording:
1. +0x2F0 calls _Document.Unprotect before the text-result write.
2. +0x2EC calls _Document.Protect after the text-result write.

The Unprotect callsite pushes the address of TWordViwer+0x100 as its
by-reference password argument, matching the imported declaration.

The Protect callsite argument positions are resolved from the stack order:
- `TWordViwer+0xFC` is passed as `Type_`;
- the local OleVariant temporary at `[EBP-0x48]` is passed as `NoReset`;
- `TWordViwer+0x100` is passed by reference as `Password` (the same field used by `Unprotect`).

The expanded PE import trace resolves helper `0x00403550` to IAT `0x0062F380`, imported as `@System@Variants@EmptyParam$qqrv`. It initializes the local OleVariant with Delphi's `EmptyParam` sentinel, i.e. the optional `NoReset` argument is passed as missing/omitted, not as a Boolean and not as a copy of the password. The caller keeps `TWordViwer+0x100` on the stack as the separate `Password` argument. The `+0xFC` owner is also resolved: `RollBackOriginalOptions` calls `_Document.Get_ProtectionType` at `_Document` slot `+0x13C` and stores the result into `TWordViwer+0xFC`. The `+0x100` password is an OleVariant created from a UnicodeString via `OleVarFromUStr` (`0x00403520` → IAT `0x0062F398`). The expanded string trace resolves the first attempt at `0x004CACD8` as `gamsign` and the fallback at `0x004CAD90` as `Gam7.5.`. The procedure logs `Document UnProtected. (1st)` and `Document UnProtected. (2nd)` after the corresponding attempts. These are native hard-coded fallback values; do not generalize them as user passwords. See [the full protection fallback trace](WORD-DOCUMENT-PROTECTION-FALLBACK-TRACE-2026-12-08.md).

The control-flow result is nevertheless clear: the +0xFC != -1 path brackets
the same Field.Get_Result / Range.Set_Text operation with Unprotect and
Protect; the +0xFC == -1 path goes directly to the text setter.

## Native callsite proof

Artifact: workflow run [48026784743](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48026784743), artifact 16152286689, file procedure-004BC30C.md.

Procedure: TWordViwer.FillImageField, VA 0x004BC30C–0x004BC97F.

### Direct text-result branch (+0xFC == -1)

At 0x004BC584–0x004BC5B9:

1. 0x004BC592 prepares a string temporary from the parent FillTextField frame ([parent EBP+8]+8) via helper 0x00401358.
2. 0x004BC595 pushes the prepared string argument before the Get_Result call.
3. 0x004BC5A8 invokes Wordxp.Field +0x40 with an output interface temporary: this is Field.Get_Result.
4. 0x004BC5B6 invokes Range +0x20 on the returned Range interface. The earlier pushed string remains the Set_Text argument: this is Range.Set_Text(value).
5. The log at 0x004BC5BE (“field value stored on Field.Result.Text area.”) follows the text setter.
6. 0x004BC5CD–0x004BC5D8 pushes -1 and calls Wordxp.Field +0x38, which is Field.Set_Locked(True).

The earlier trace note missed the string argument because it was pushed before the Get_Result call, rather than immediately before the Range.Set_Text vtable call. The WordXP.pas method order resolves the second call as a setter.

### Additional pre-write path (+0xFC != -1)

The alternate path at 0x004BC4EF–0x004BC582 calls `_Document.Unprotect`, performs `Field.Get_Result → Range.Set_Text(value)`, then calls `_Document.Protect`. It jumps to the shared diagnostic after the setter. The shared block then calls Field.Set_Locked(True), so both direct and protection-wrapped paths lock the field after writing. Protect.NoReset is initialized by `EmptyParam` and therefore represents an omitted optional COM argument.

### Separate +0x64 map diagnostic path

When the field key is found in TWordViwer+0x64, the routine retrieves TDocumentCProperty.Index and emits the CustomDocumentProperties[index] diagnostic at 0x004BC4BB–0x004BC4CA, then jumps to the epilogue at 0x004BC5EF. This branch does **not** execute the Field.Get_Result/Range.Set_Text calls. The diagnostic proves that the index is reported/classified as a custom-property index; it is not proof that this routine writes the custom property.

## Document protection calls in the alternate path

The same Office 10 `_Document` interface declaration resolves the additional calls in the pre-write path:

| Vtable byte offset | Imported `_Document` method | Callsite |
|---:|---|---|
| `+0x2EC` | `Protect(Type, var NoReset, var Password)` | `0x004BC577` |
| `+0x2F0` | `Unprotect(var Password)` | `0x004BC504` |

The slot calculation uses the seven inherited `IUnknown/IDispatch` entries followed by the declared `_Document` methods. In the native call sequence:

1. `0x004BC4F5–0x004BC504` passes the address at `TWordViwer+0x100` as the `Unprotect.Password` argument, then invokes `_Document.Unprotect`.
2. The same branch performs `Field.Get_Result → Range.Set_Text(value)`.
3. `0x004BC549–0x004BC577` passes `TWordViwer+0xFC` as `Protect.Type`, a local temporary at `[EBP-0x48]` as `Protect.NoReset`, and the address at `TWordViwer+0x100` as `Protect.Password`, then invokes `_Document.Protect`.

The expanded PE import trace resolves helper `0x00403550` to IAT `0x0062F380`, imported as `@System@Variants@EmptyParam$qqrv`. It initializes the local OleVariant with Delphi's `EmptyParam` sentinel, so the optional `NoReset` argument is passed as missing/omitted, not as a Boolean. The caller keeps `TWordViwer+0x100` on the stack as the separate `Password` argument. `RollBackOriginalOptions` calls `_Document.Get_ProtectionType` at slot `+0x13C` and stores it in `TWordViwer+0xFC`. The `+0x100` Password OleVariant is created from a UnicodeString constant via `OleVarFromUStr` (`0x00403520` → IAT `0x0062F398`); the exact literal is pending targeted string decode.

The direct `+0xFC == -1` path does not call Unprotect or Protect; it performs the text setter and reaches the shared Field.Set_Locked(True) block. The alternate path performs Unprotect, the same text setter, Protect, then reaches that same shared Field.Set_Locked(True) block.
## Dispatch and value preparation

FillTextField calls the nested FillImageField when the descriptor is empty or equals text/plain. Therefore the confirmed Range.Set_Text path is the native plain-text route for those dispatched fields.

SetFieldValue at 0x004BFDB0 remains a separate XML-model decoding routine. It normalizes urlencoded/base64 payloads; it is not itself the Word COM writer. The actual text handed to Range.Set_Text is prepared in the nested helper from the parent FillTextField frame. Full upstream mapping from every XML field ID/value to the correct Word field is still a distinct task.

## Consequences for EMWAT-Linux

1. A native Word plain-text setter is now proven; the earlier statement that no text setter had been found is superseded.
2. The current Linux Writer adapter still only updates explicitly mapped existing UNO custom document properties and refreshes imported fields. It does not yet implement the corresponding direct Writer text-field/range update.
3. Do not equate TDocumentCProperty.Index or the +0x64 map with the +0x68 WordConfig field map or +0x6C TwinField map.
4. Do not treat the CustomDocumentProperties[index] log as proof of a property write.
5. The Linux adapter exposes a controlled, rollback-compensated UNO `XTextRange` update API. Its real UNO bookmark-range test now passes a save/export/reopen roundtrip (run `48037082073`). The remaining implementation step is the evidence-backed WordConfig-field-index → actual Writer field/range registry and production request integration. Keep unknown fields unchanged.

## Validation boundary

This is static type-library and disassembly proof for the native setter. It does not yet prove the full wordConfig.fields[i] → Wordxp.Field association for every Almas template, nor the equivalent LibreOffice target for every field. Real Almas roundtrip and physical printer/scanner acceptance remain untested.


## WordXP late-bound helper identity crosswalk — 2026-12-29

A new exact-head WordXP COM helper artifact (run 52567954917, artifact emwat-wordxp-com-helper-trace) resolves the previously generic Delphi runtime thunks used by the document-level TWordDocument.Get_InlineShapes wrapper:

| Local thunk | Import/IAT target | Verified imported routine | Meaning at the call site |
|---|---|---|---|
| `0x00403488` | `0x0062F3E4` | `System.Variants.DispInvoke` | Generic late-bound IDispatch invocation helper |
| `0x00403510` | `0x0062F3A0` | `System.Variants.VarFromDisp` | Converts the incoming dispatch interface to a Variant |
| `0x00403528` | `0x0062F394` | `System.Variants.OleVarFromVar` | Converts Variant to OleVariant for the invocation frame |
| `0x00403480` | `0x0062F3E8` | `System.Variants.VarClr` | Clears the temporary Variant |

In TWordDocument.Get_InlineShapes (0x0042CA50–0x0042CAE3), the wrapper obtains the document interface through 0x0042ABA0, converts it with VarFromDisp, then calls DispInvoke with a four-DWORD argument/descriptor structure at [ESI] and a descriptor/data pointer at 0x0042CACC. Cleanup uses VarClr. This proves a generic late-bound dispatch path, not a direct statically named COM vtable call.

**Boundary:** this crosswalk identifies the runtime helper mechanics only. The exact dispatch member ID/name and the four-DWORD call-descriptor semantics at 0x0042CACC have not yet been decoded; therefore this evidence does not independently prove the Word InlineShapes property DISPID or connect this document-level wrapper to the separate Range-scoped Range.Get_InlineShapes → InlineShapes.AddPicture call in GetXmlFieldInfo. Do not merge those two paths or infer their target equivalence.