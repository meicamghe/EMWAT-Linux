# Native text, image, and caption call paths — 2026-11-30

## Scope and evidence boundary

This note records static analysis of the recovered TD32/disassembly artifacts `native-field-analysis` and `native-image-field-analysis`. It is not a runtime trace of Almas or LibreOffice. Addresses below are native code addresses from those artifacts. No document values, recipient identities, image bytes, or signatures are reproduced.

## 1. SetFieldValue has three distinct input paths

Native `SetFieldValue` begins at `0x004BFDB0`. The disassembly shows separate branches for:

- URL decoding;
- Base64 conversion;
- direct assignment without either conversion.

The Base64 branch follows:

`0x004BFE52 → 0x00455108 → 0x004735D0 → 0x004738CC`

and then assigns through the field interface.

The URL-decoding branch is independently established to map literal `+` to a space and percent-decode `%HH`. Do not conflate URL decoding with Base64 conversion.

**Limit:** the helper chain does not establish one universal output type for all Base64 fields. The result can depend on the caller/field family. Do not convert every Base64 result to UTF-8, and do not assume every Base64 result is an opaque image byte array.

## 2. FillTextField dispatches special IDs through FillImageField

- `FillTextField`: `0x004BC980` (observed range through `0x004BCA87`).
- It calls `FillImageField` at `0x004BC9CB` and `0x004BCA10`.
- `FillImageField`: `0x004BC30C`.

The symbol name `FillImageField` must not be interpreted as image-only behavior. Its recovered body handles special text destinations as well as image-related work.

For `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate`, a special component-reversal transform is applied only when the previously documented viewer `+0xF0` gate is true. The transform reverses slash-/hyphen-separated components while preserving separators. The gate is derived from the post-`FillPrintOptionForm` runtime custom-property key set; it is not a generic date-format flag.

The four recipient/CC IDs (`Receivers`, `ReceiverDeps`, `ccReceivers`, `ccReceiverDeps`) bypass the custom-property dictionary branch and use Word `Field.Result.Text`. Other IDs use `CustomDocumentProperties[index]` when their exact key exists in the runtime dictionary; otherwise they use `Field.Result.Text`. The latter path checks the Word field's locked state.

## 3. AddImagesToDoc uses an exact `image/*` sentinel, not a MIME wildcard

- `AddImagesToDoc`: `0x004C0410`.
- At `0x004C0466` it calls `0x00403248` to compare the MIME string against the literal at `0x004C0510`, whose recovered UTF-16LE value is `image/*`.
- The compare helper is the previously identified `System.SysUtils.CompareText`; the branch proceeds only when the comparison returns equality. This is a case-insensitive exact sentinel comparison, not a prefix test such as `image/png` and not a general MIME wildcard matcher.
- The matching branch calls helper `0x004C19C0`.

The TD32 symbol for `0x004C19C0` is `GetCaptionItemFont`. Keep that recovered symbol name; do not rename the routine based on its broader observed behavior.

Within `0x004C19C0`, the disassembly includes:
- a `SetFieldValue` call at `0x004C1B8F`;
- another `SetFieldValue` call at `0x004C1C6B`;
- an `EmbedTextToImage` call at `0x004C2186`;
- a `FillMSWFields` call at `0x004C2294`.

This shows that the image/caption branch is a compound workflow involving field values, text embedding and a further field-fill routine. It does not yet reveal the full external parameter grammar or Writer insertion semantics.

## 4. EmbedTextToImage consumes Base64-decoded data

- `EmbedTextToImage`: `0x004C436C`.
- It calls the Base64 decoder `0x00455108` at `0x004C43B9`.
- The decoded data is then passed through image-oriented helpers at `0x004AFE88`, `0x004AFF08`, and `0x004AFF10`.
- The observed path processes image dimensions/scales and finalizes an image-helper output.

This is strong evidence for a distinct Base64-backed image/text-embedding path. It is not evidence that every Base64 field is an image, that every image field uses the same payload schema, or that `signData` follows the same path.

## 5. What the current Linux audit does and does not establish

The current Linux code has separate metadata-only audits for inline image payload signatures, external parameter references, and candidate Writer anchors. These audits are diagnostic only:

- `image_payload_audit.py` checks declared image MIME and common binary signatures; it does not insert an image.
- `external_parameter_audit.py` checks whether a `paramId` exists in the supplied method parameter mapping and reports shape/length metadata; it does not decode or assemble the value.
- `image_field_anchor_audit.py` reports exact-name structural coincidences in the Writer catalog; a match is only a candidate, not proof of an insertion anchor.
- `parse_editword_request()` retains `letterImages` and `signData` as opaque text. The captured request with empty `signData` cannot prove external signature assembly.

No production request-path wiring, Writer mutation, image insertion, service update, or target-desktop test is established by these static findings.

## 6. Next evidence needed

1. Recover a privacy-reviewed synthetic request where both inline image payload and external `signData` are non-empty, with matching `wordConfig` and original DOC/CFB structure.
2. Trace the parameter lookup and byte/string conversions from the `0x004C19C0` caller through `EmbedTextToImage`, `FillMSWFields`, and the final native image insertion helper.
3. Compare the exact field MIME values in a privacy-reviewed fixture with the native `image/*` sentinel. Do not treat arbitrary `image/*`-prefixed MIME values as entering this native branch.
4. Identify image association/order, caption text source, dimensions/scaling units, anchor type, and failure behavior.
5. Separately map the corresponding Writer graphic/frame/anchor object on an anonymized real template before enabling insertion.

## Implementation guardrails

- Preserve `letterImages` and `signData` as opaque until their exact native grammar is proven.
- Never log payload values, image bytes, signatures, recipient data, or document text.
- Do not infer image anchors from matching names alone.
- Do not reinterpret the TD32 symbol `GetCaptionItemFont` as a proven semantic name for the whole routine.
- Keep text-field destination classification separate from image insertion.
- Do not claim Almas compatibility from static disassembly or metadata-only audits.


## 7. Caption alignment is parsed separately from document paragraph direction

Additional TD32 procedures in the same artifact clarify part of the caption metadata path:

- `GetCaptionItems` at `0x004C2B20` parses a fixed-size caption-item record and evaluates multiple properties before returning a caption-item array.
- `GetImageResolution` at `0x004C2DE0` is called by the native helper `StrToAlign` at six direct call sites.
- The accepted strings and returned byte values are:
  - `right` → 1
  - `center` → 2
  - `left` → 3
  - `top` → 4
  - `middle` → 5
  - `bottom` → 6
  - unrecognized text → 0
- `StrToAlign` calls this converter for several caption properties and applies a default when one parsed value is zero.

This is evidence that caption/image layout carries explicit horizontal and vertical alignment metadata. It is **not** evidence that these values control Writer paragraph direction, recipient/CC text direction, or RTL shaping. Do not reuse the enum as a general paragraph-alignment policy.

## 8. Caption-to-field processing is an ordered, field-aware workflow

Within `GetCaptionItemFont` (TD32 symbol; routine body at `0x004C19C0`), the recovered path:

1. Iterates the caption-item collection.
2. Iterates document fields and checks candidate field identifiers against configured caption-item data.
3. For a selected field, calls `EmbedTextToImage` to prepare an embedded text/image result.
4. Uses the resulting text and selected caption item in a subsequent helper call at `0x004C4DBC`.
5. Calls `FillMSWFields` at `0x004C2294`, then calls `GetXmlFieldInfo` to continue field processing.

The precise schema of the caption-item properties, the semantics of `0x004C4DBC`, and the final Word object insertion mechanism are not fully decoded in these artifacts. Treat this as a field-aware caption workflow, not proof of the equivalent LibreOffice insertion operation.


## 9. Executable caption-alignment mapping audit

The pure helper `emwat_linux.native_caption_alignment` now records the recovered
`StrToAlign` mapping as an `IntEnum`: right=1, center=2, left=3, top=4,
middle=5, bottom=6, unknown=0. Matching is intentionally exact because the
available evidence does not establish trimming or case normalization. This
helper is diagnostic only and is not connected to Writer paragraph formatting
or document mutation. Its unit tests cover every recovered token and the
unknown fallback.
