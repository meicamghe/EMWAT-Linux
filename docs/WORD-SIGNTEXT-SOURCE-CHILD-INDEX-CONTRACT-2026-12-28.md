# signText source-child index contract correction — 2026-12-28

## Why this correction was made

The native `GetCaptionItemFont → StrToAlign → ProcessWords` call frame carries distinct index-like values:

- `ECX=EBX`: current accepted-path/TStringList loop index.
- `EDX=byte [EBP-0x2A]`: the independently selected signText/XML child index passed into `StrToAlign`.

The same trace records that the original XML child slots are preserved, while empty `Text` children are omitted from the compact non-empty caption array. Therefore an accepted signData path ordinal must not be used as a substitute for the original signText child index.

Evidence:
- [StrToAlign dual-index call boundary](WORD-STRTOALIGN-DUAL-INDEX-CALL-BOUNDARY-2026-12-28.md)
- [CaptionItem and same-invocation signText selection](WORD-CAPTIONITEM-SIGNTEXT-NESTED-SELECTION-TRACE-2026-12-28.md)
- [ProcessWords record and raster contract](WORD-STRTOALIGN-PROCESSWORDS-LOWERCASE-AND-RASTER-RECORD-2026-12-28.md)

## Code correction

The read-only selector in `word_assets.py` is now named `select_sign_text_caption_item_for_source_child` and accepts only `source_child_index`. It validates the stored original child index and does not accept or infer an accepted-segment ordinal.

The focused test keeps an empty child at original index 0 and a non-empty child at original index 1. It verifies that index 0 remains empty and index 1 selects the second child. This makes the distinction explicit and prevents callers from accidentally using accepted-path order as caption-child identity.

## Safety boundary

This is a metadata-selection contract correction only. It does not assign signer identity, connect a decoded signData segment to a JPEG, identify a Word InlineShape, or select a Writer graphic. No rasterization or production Writer graphic mutation was added. The adapter remains fail-closed.
