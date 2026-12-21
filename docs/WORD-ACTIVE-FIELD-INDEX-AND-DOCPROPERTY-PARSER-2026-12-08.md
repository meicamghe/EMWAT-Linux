# Word active-field index and DOCPROPERTY parser — 2026-12-08

## Result

The active-field string array and the `TDocumentCProperty` map are separate structures:

- `TWordViwer+0x60`: dynamic array of UnicodeString values used by active-field bookkeeping.
- `TWordViwer+0x64`: dictionary `UnicodeString -> TDocumentCProperty`, populated by `FillPrintOptionForm` and `FillPrintDocFields`.

The method names for the active-field helpers are also not reliable descriptions of their bodies.

## Body-confirmed active-field helper semantics

### 0x004BC2C4 — FillField

The complete 70-byte body:
1. Reads the current dynamic-array length at `self+0x60`.
2. Grows the array by one.
3. Writes the supplied UnicodeString argument into the new final slot.

It does not call Word COM methods, set `Field.Result`, or write a Writer property. It is an append operation for the `+0x60` active-field string array.

### 0x004BC278 — AddFieldInActivefields

The complete 75-byte body:
1. Reads the `+0x60` array length.
2. Iterates its string entries.
3. Compares each entry with the supplied string using the string comparison helper.
4. Returns a Boolean indicating whether a match was found.

Its observed body is a membership test, not an append. The actual append is performed by `FillField`.

### 0x004BC170 — FindFieldInActivefields

The complete 264-byte body parses a Word field-code string:
1. Searches for the literal `DOCPROPERTY`.
2. If present, finds the double-space delimiter after the command.
3. Copies the following portion and trims it at the next single space, yielding the property-name token.
4. If `DOCPROPERTY` is absent, returns the original input string unchanged.

The decoded string constants are:
- `0x004BC23C`: `DOCPROPERTY`
- `0x004BC260`: two spaces
- `0x004BC274`: one space

Despite its TD32 name, this body is a DOCPROPERTY field-code name extractor; it does not iterate the `+0x60` array.

## How FillPrintDocFields uses the parser

At `0x004CB7E6`, `0x004CBCF1`, `0x004CC063`, and `0x004CC557`, `FillPrintDocFields` calls `FindFieldInActivefields` with a field-code-derived string and receives a normalized key string.

That key is then used against `TWordViwer+0x64`:
- `0x004D3DF8` body behavior: ContainsKey(key)
- `0x004D34B0` body behavior: GetItem(key)
- `0x004D3B78` body behavior: Add(key, TDocumentCProperty)

See [the producer and generic method-semantics report](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).

## FillImageField and the custom-property / Field.Result boundary

The `FillImageField` body at `0x004BC30C` consumes its caller-supplied string parameter as a key and queries `+0x64`. It reads the associated `TDocumentCProperty.Index` from object offset `+0x04`; the body itself does not call `FindFieldInActivefields`.

The decoded log strings include:
- `0x004BC82C`: `"%s" field value stored in CustomDocumentProperties[%d]`
- `0x004BC8A8`: `field value stored on Field.Result.Text area.`
- `0x004BC910`: `field locked.`
- `0x004BC938`: `FilTxtFld:`
- `0x004BCA70`: `text/plain`

`FillTextField` at `0x004BC980` calls `FillImageField` for an empty descriptor and when the descriptor compares equal to `text/plain`; a non-empty, non-equal descriptor skips that call. The comparison helper is `System.Sysutils.CompareText`, where equality returns zero. This confirms that `FillImageField` participates in the text/plain route, but it does not prove a setter. See [the control-flow correction](FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md).

The `CustomDocumentProperties[index]` log is emitted in the earlier `+0x64` map branch after a formatted controller/log-interface call; that branch reports the parsed field name and the associated index. Separately, the later branch reads `Field.Result` and then `Range.Text` through getter-shaped calls. When the handler's `+0xFC` index is not `-1`, it also invokes document-interface slots `+0x2F0` and `+0x2EC` around the retrieved text; both indexed and non-indexed paths then log `field value stored on Field.Result.Text area.` It finally calls the field-interface slot `+0x38` with `-1` immediately before logging `field locked.` The exact semantics/direction of the document-interface calls still require WordXP type-library confirmation.

These facts establish the native relationship between a parsed `DOCPROPERTY` key, its `TDocumentCProperty.Index`, the Word field result text, and the custom-document-property path. They do **not** by themselves identify the exact WordXP COM member names or prove a general-purpose text setter. Keep the final setter proof obligation open until the interface receiver, vtable slot, argument types, and value direction are resolved.

## Index and value boundaries

- `+0x60` active-field strings are not the `+0x64` custom-property map.
- `+0x64` values are `TDocumentCProperty` objects with `Index` at `+0x04` and `Prop` at `+0x08`.
- In the `FillPrintDocFields` constructor branches, `Index` is assigned from a local string through integer-conversion helper `0x00403498`; `Prop` is assigned from a local string through helper `0x00403528`. The string locals are built by formatting/variant helpers; the exact format constants at `0x004CCB38/`0x004CCB44/`0x004CCB60/`0x004CCB6C` are pending the current trace.
- `FillPrintOptionForm` visibly assigns one-based sequential indices beginning at 1.
- Do not assume the same index source or ordering for every `FillPrintDocFields` branch until each COM enumeration/property source is traced.
- The precise source/type/ownership of the `Prop` member remains unresolved.
- Do not equate Word COM collection indices with LibreOffice UNO enumeration order.

## Evidence

- Active-field helper traces and callers: [run 48022106631](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48022106631), artifact `16150825738`.
- Previous +0x64 producer and generic dictionary trace: [run 48019989084](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48019989084), artifact `16149367266`.
- Full `FillImageField` and `FillPrintDocFields` traces are in the runtime-map artifacts above.

## Next questions

1. Resolve the WordXP type-library signatures for document-interface `+0x2F0/+0x2EC`, Field `+0x40/+0x38`, and returned Range `+0x20`.
2. Trace the source of each `TDocumentCProperty.Index` and `Prop` member in every `FillPrintDocFields` branch.
3. Establish whether the custom-property operation is a value write, a read-back/normalization, or both under different branches. Use argument direction and type-library signatures, not log wording alone.
4. Continue searching the Almas-side request/document preparation path for the initial plain-text assignment; the analyzed BPL's observed `Field.Result.Text` accesses remain getter-shaped.
