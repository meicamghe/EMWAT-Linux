# FillMSWFields to FillImgFldsForPrint index join (2026-12-27)

## New exact-head evidence

- Source head: `6a929ae9b08ab966fda48742ed4634497de48923`.
- Word field-refresh workflow: `52077478553`, artifact `17962912140`, completed successfully.
- Main procedure trace: `procedure-004C009C-FillMSWFields.md`, `procedure-004CCDC8-FillImgFldsForPrint.md`, `procedure-004CB1B4-GetFieldIndexInList.md`, `procedure-004C19C0-GetCaptionItemFont.md`.
- WordXP dispatch sweep: workflow `52077478495`, artifact `17963322257`, completed successfully.

## Proven field-to-record selection

`FillImgFldsForPrint` receives the `TWordViwer` instance in `[EBP-4]` and enumerates the supplied Word `Fields` collection:

1. `0x004CCE15`: `Fields.Count` through the typed Word `Fields` interface slot `+0x28`.
2. `0x004CCE55`: `Fields.Item(index)` through slot `+0x38`.
3. `0x004CCE63`: reads the returned Word `Field.Code` through slot `+0x28`.
4. `0x004CCE71`: reads `Field.Code`'s `Range.Text` through slot `+0x1C`.
5. `0x004CCE8D`: passes the field-code text to `0x004BC170`, the native DOCPROPERTY field-code parser.
6. `0x004CCEB8`: passes the parsed key to `0x004CB5E4` (the `CollectFieldsSets` helper immediately following `GetFieldIndexInList`).
7. The returned byte index is held in `BL`. `0xFF` means no record was selected; otherwise it is used as the record index into the viewer array at `[viewer+0xE8]`.

This is a concrete join: the currently enumerated Word Field's parsed field key is resolved by the native field-set lookup, and the resulting index selects the corresponding `TWordViwer+0xE8` record. It is not inferred from Word Fields enumeration order.

## Signature-list handoff through the selected record

`FillMSWFields` at `0x004C009C` creates two per-viewer dynamic arrays:

- `[viewer+0xE8]`: 16-byte records. The code writes two managed-string fields at offsets `+0x00` and `+0x08`, a flag byte at `+0x04`, and a signed/byte link at `+0x0C`.
- `[viewer+0xEC]`: 16-byte records. For the signature-enabled branch (`[EBP+0x1C] == 1`), it stores a managed string at `+0x00`, a flag byte at `+0x04`, a newly constructed `TStringList` object at `+0x08`, and a UTF-16 string buffer at `+0x0C`.

At `0x004C01AF`, the incoming path-list object `[EBP+0x14]` is called through VMT slot `+0x1C` with an output-string argument. The returned text is passed to the newly constructed `TStringList` at VMT slot `+0x30` (`0x004C01BB`). This call shape is consistent with copying the complete `TStrings.Text` representation via GetTextStr/SetTextStr, but the exact RTL 23 VMT member names are not independently established in this artifact; do not treat the slot names as proven.

`FillImgFldsForPrint` then uses the selected `[viewer+0xE8]` record:

- `0x004CCF18`: reads its flag byte at `+0x04`.
- If the flag is zero, it passes the record's string at `+0x08` to `FillTextField`.
- If the flag is nonzero, `0x004CCF6B–0x004CCF7B` reads the link byte at `+0x0C`, uses it as an index into `[viewer+0xEC]`, and obtains the associated `TStringList` pointer at that record's `+0x08`.
- `0x004CCF7F–0x004CCF83` queries that list's Count through VMT slot `+0x14`.
- If Count is positive, `0x004CCF8F` calls `0x004CCBBC` with the selected Word-field index in `EBX` and the current per-field loop byte from `[EBP-0x11]`.

Thus the native code now establishes the following association chain:

`Word Field.Code → Range.Text → DOCPROPERTY key parser → CollectFieldsSets index → viewer+0xE8 record → viewer+0xEC link → TStringList`.

This is materially stronger than a name-only or list-order guess. It proves which signature-list object is selected for a field record. It does **not yet** prove which exact string-list element/path is used, what `0x004CCBBC` does to that element, whether the generated JPEG is inserted as a Word picture, or how the resulting picture maps to a Writer anchor.

## Next trace targets

1. Decode `0x004CCBBC`, immediately after `FillPrintDocFields`'s end at `0x004CCBBB`; it is the consumer called when the selected signature list has at least one entry.
2. Resolve `CollectFieldsSets` (`0x004CB5E4–0x004CB637`) to document the exact lookup key and its matching policy.
3. Resolve the RTL 23 `TStringList` virtual slots used for whole-text copy and Count, using the exact package/VMT rather than modern RTL slot assumptions.
4. Trace the selected list's item retrieval and follow the resulting path through `ProcessWords` output and the Word field/result or picture consumer.
5. Establish the exact same-document Writer anchor before enabling graphic mutation.

## Safety boundary

No production code was changed. No signer identity is inferred from segment order, image index, payload size, or Word Fields ordinal. No Linux package or release was built.


## Superseding follow-up — signText key and per-invocation path-index hand-off (2026-12-27)

The earlier statement that the exact list element/path-to-signText association was wholly unproven is narrowed by the later `WORD-SIGNDATA-IXMLFIELDTYPE-RECEIVER-PROVENANCE-2026-12-27.md` trace:

- The selected field record carries `WordConfigRequestXML.IXMLFieldType`; the XML `id` value returned by its +0xAC method (TD32 label `Set_Id`, body semantics `Get_Id`) is compared case-insensitively with a string property of the selected `signText` child in the same `GetCaptionItemFont` invocation. The exact child-property semantics remain unresolved.
- On a match, the child collection index is saved in `[EBP-0x2A]`.
- The current `signData` path-list index remains in `EBX`. `StrToAlign` at `0x004C2156` receives both the path-list index and the matched `signText` child index.
- The same `EBX` is subsequently used to retrieve the current path from the invocation's local `TStringList` and pass it to `ProcessWords` at `0x004C2259`.

This establishes a same-invocation, case-insensitive ID-string comparison between the selected `IXMLFieldType` and a `signText` child index, alongside the exact path-list index being processed. It is not a join based on the Word Fields collection ordinal or graphic enumeration order.

Still open: the exact semantic name of the compared `signText` child property; the full meaning of the `StrToAlign` outputs and how they contribute to Word Range Start/End; whether all path-list entries yield one corresponding InlineShape; and the same-document Writer anchor crosswalk. The older `0x004BE6C7` callsite remains separate from the later typelib-confirmed `0x004BED60/0x004BED74` AddPicture callsite.

No signer identity is inferred from segment order, payload size, or image ordinal. Production Writer mutation remains fail-closed; no package or release was built.

## Combined native field → signText → path-list chain

The XML descriptor and signText side of this chain is now resolved in `WORD-SIGNDATA-IXMLFIELDTYPE-RECEIVER-PROVENANCE-2026-12-27.md`: `GetDocFieldIndex` selects a `TXmlWordConfigField` by the document/config key; its `Field` member is `WordConfigRequestXML.IXMLFieldType`. `GetCaptionItemFont` reads that descriptor's `id` and matches a captions item whose `type` is `signText` and whose `fieldId` equals that `id` (case-insensitive).

The same `GetCaptionItemFont` invocation passes the matched signText item index and the current signData `TStringList` path index separately to `StrToAlign`. The path list is then retained in the viewer `+0xEC` record and linked to the `+0xE8` DOCPROPERTY record. `FillImgFldsForPrint` later parses the actual Word `Field.Code`, matches the DOCPROPERTY key, follows the `+0xEC` link, and passes the corresponding path list to the native Word field/image consumer.

Together, the native path now has explicit key joins at both ends: XML `IXMLFieldType.id ↔ signText.fieldId`, and Word `DOCPROPERTY key ↔ viewer +0xE8/+0xEC record`. This proves the field-level metadata/path association without relying on Word Fields enumeration order or image order. The remaining unresolved boundary is the per-path occurrence to resulting Word InlineShape and then Writer graphic anchor.