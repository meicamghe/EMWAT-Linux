# Word CaptionItem selection and signText join trace

Date: 2026-12-28  
Source: successful `EMWAT signature XML field trace` artifact `18026805423`, generated from the branch workflow at commit `0e706573e42907c4f7b0157f0c3336b7c887b175`. The artifact was inspected after the workflow completed.

## Scope and correction

The TD32 decorated symbol for `0x004C19C0` is `TWordViwer.GetCaptionItemFont(TCaptionItem, TDirection)`. However, the runtime call-frame trace and the earlier IXMLFieldType crosswalk identify `[EBP+8]` as the field-item interface used for the native configuration reads (`+0xC0` parameter identifier, `+0xB8` separator, `+0xB4` encryption). The decorated `TCaptionItem` parameter name and this interface receiver have not yet been reconciled at the ABI/type level. Do not equate the `[EBP+8]` receiver with the separate 0x20-byte `TCaptionItem` record described below.

## 1. Caption-item entry and fallback

At `0x004C1A0A–0x004C1A0F`, the routine dereferences `[EBP+8]`, loads its first dword, and dispatches through slot `+0x50` on that value. In the native field-item crosswalk this is the same receiver family used for the `signData` configuration access. If that value is null and the viewer field at `[ESI+0xF4]` is also null, control takes the fallback path at `0x004C1A21–0x004C1A82`, ending in a call to `TWordViwer.GetXmlFieldInfo` at `0x004BCA88`.

The call is reached from this null-data condition; it is the XML-field information path, not the normal JPEG creation call. The exact semantic name of the `+0x50` property is not established by this trace.

## 2. signData branch

At `0x004C1AEB–0x004C1B01`, the routine again loads the first dword from `[EBP+8]`, obtains the field-item parameter identifier through that receiver's slot `+0xC0`, and compares it with the literal at `0x004C2718`, recovered as exactly `signData`.

- Equality copies the viewer field at `[ESI+0xF4]` into a local string (`0x004C1B08–0x004C1B16`).
- Non-equality obtains a different value through that same receiver's slot `+0x50` (`0x004C1B18–0x004C1B20`).
- The routine then obtains the configured separator through slot `+0xB8` and the encryption value through slot `+0xB4`; these are part of the same field-item configuration path.

This proves a `signData`-keyed IXMLFieldType configuration branch. It does not prove that `[ESI+0xF4]` is a signer ID or that the selected string is already a resolved image path.

## 3. Separate signText lookup and comparison

A distinct lookup begins at `0x004C1D63`:

1. The routine reads the viewer-held interface at `[ESI+0x40]`, calls slot `+0xC0`, then obtains a count-like value through slot `+0xAC`.
2. It enumerates entries by index through slot `+0xC0`; from each entry it obtains a string through slot `+0xAC`.
3. That string is compared with the literal at `0x004C287C`, recovered as exactly `signText` (`0x004C1DC1–0x004C1DD4`).
4. For a matching entry, a nested value is obtained through slot `+0xB4`. It is compared with a value obtained through the field-item receiver at `[EBP+8]` via slot `+0xAC` (`0x004C1E16–0x004C1E64`).
5. On equality, the routine traverses nested collections using slots `+0xC4` and `+0xC0`; it checks a leaf value through slot `+0x50`. A non-null leaf marks the match flag and stores the current outer index (`0x004C1E6A–0x004C2043`).

This is stronger than simple co-residence: the native routine explicitly compares a value associated with a matching `signText` entry against a property of the current field-item receiver, then requires a non-null nested leaf. The comparison occurs within the same `GetCaptionItemFont` invocation. However, the semantic name of the compared property and nested collection elements is not resolved here. Do not label the compared value as signer name, signer ID, FieldId, or image index without a type/RTTI crosswalk.

## 4. Transition from caption item to raster work

After the match state is produced, the routine iterates a temporary list-like object at `[EBP-0x24]`:

- It obtains the collection count and indexed entries.
- It checks each entry with a helper before processing it.
- When the caption/signText match flag is set, it calls `StrToAlign` (`0x004C2EFC`) at `0x004C2156`.
- It then calls `EmbedTextToImage` (`0x004C436C`) at `0x004C2186`, passing the selected entry and receiving a result.
- The routine uses the returned result in subsequent bounds/array operations and stores a word-sized value in its generated array.

Separately, `Createtiff.PrintWordDoc` (`0x004C17CC`) creates a `.jpg` output through its image-save call and reports `image file created.`. The caller path and the downstream `ProcessWords` trace establish a rasterization stage, but this alone does not join a particular output file to a particular Word inline shape.

## 5. Keep the Word field writer distinct

`FillImageField` (`0x004BC30C`) is a separate Word-field update routine. Its signature explicitly accepts a WordXP `_Document`, a WordXP `Field`, a UnicodeString, a `TStringList`, and an additional flag. It has branches that:
- read field code/text and inspect document properties;
- write a value to a CustomDocumentProperties collection in one branch;
- otherwise use the Word field result range and set text;
- lock the field and emit field/image diagnostics.

`FillTextField` (`0x004BC980`) delegates to `FillImageField` under its empty-descriptor or `text/plain` branch. This is not the same operation as `Range.Get_InlineShapes → InlineShapes.AddPicture`.


## 6. TCaptionItem RTTI record layout

The concrete `TXmlWordConfigTwinField` RTTI contains a separate `TCaptionItem` record definition with size `0x20` and these named fields. The `GetCaptionItems` routine (`0x004C2B20`) copies eight dwords into a local record and initializes/copies it using the `TCaptionItem` type information at `0x004B08AC`; this is the record-array data structure, not the `[EBP+8]` IXMLFieldType configuration receiver:

| Offset | RTTI field name |
|---:|---|
| `0x00` | `fontNameRTL` |
| `0x04` | `fontNameLTR` |
| `0x08` | `fontStyleRTL` |
| `0x0C` | `fontStyleLTR` |
| `0x10` | `fontSizeRTL` |
| `0x14` | `fontSizeLTR` |
| `0x18` | `Align` |
| `0x19` | `VAlign` |
| `0x1C` | `Text` |

This establishes the record's declared layout and explains the `0x20` dynamic-array stride used by caption-item processing. It is not evidence that the field-item interface at `[EBP+8]` is this record. Do not interpret `Text`, `Align`, or any font field as a signer identity.

## Consequence for Linux

The trace now identifies a concrete native selection predicate worth reproducing in tests: `signText` entry match → compare its nested value with the current `TCaptionItem` property → require a non-null nested leaf. This can guide a read-only evidence model, but must not be used to assign a signer or mutate a Writer graphic until the property types and same-document Word anchor association are proven.

Keep production image application fail-closed. No existing Writer graphic was changed by this analysis. No package or release artifact was built.
