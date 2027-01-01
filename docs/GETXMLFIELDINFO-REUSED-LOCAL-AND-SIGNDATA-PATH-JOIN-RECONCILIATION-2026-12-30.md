# GetXmlFieldInfo local-slot reuse and SignData filename-list join — 2026-12-30

## Scope and evidence

This note reconciles two recurring ambiguities in the signature-image trace:
1. the reused local `[EBP-0x60]` inside `TWordViwer.GetXmlFieldInfo`;
2. whether the filename list produced during `GetCaptionItemFont` is the same list consumed by `GetXmlFieldInfo`.

Primary exact-head evidence:
- Signature XML trace: workflow `52682303846`, artifact `18213196305`, source head `f3f7e6b3d8bb7c8bca6fa9c49302080210850325`.
- ImageEnIO helper crosswalk: workflow `52682303841`, artifact `18212851481`, same source head.
- StrToAlign/Range trace: workflow `52682303973`, artifact `18213075949`, same source head.

## Reused local `[EBP-0x60]`: distinguish the two writes

The full `GetXmlFieldInfo` body contains an earlier paragraph/interface traversal that writes `[EBP-0x60]`. That value is not the value used by the later `Document.Range` call.

At `0x004BE81F–0x004BE835`, the routine explicitly overwrites the local:
- `[EBP-0x08]` is the incoming ECX interface saved in the prologue.
- Its slot `+0x40` returns an interface into `[EBP-0x4C0]`.
- The returned interface's slot `+0x34` writes the integer into `[EBP-0x60]`.
- The following arithmetic uses this newly written value: `n+1` is materialized at `0x004BE83A–0x004BE843`; `n-0x2A` at `0x004BE877–0x004BE882`.
- Both are converted through `0x004034E8`, independently resolved as `OleVarFromInt`.
- The direct document-interface dispatch occurs at `0x004BE8E0`, slot `+0x2C8`, with those two OleVariants.

The earlier paragraph/interface chain and the later value used at the Range call must not be conflated merely because the compiler reuses the same stack slot. The exact source chain at the later site is the incoming field-like interface `[EBP-0x08]` → slot `+0x40` → returned Range-like interface → slot `+0x34`. The specific member names should only be stated where the receiver-specific WordXP typelib crosswalk is available; the integer arithmetic and overwrite are directly visible in this procedure.

The two integer values are established. Their formal Start/End assignment and Word's runtime normalization for the reversed numeric pair are kept as a separate ABI/runtime question; this note does not authorize Linux-side normalization.

## Same filename-list object reaches rasterizer and AddPicture consumer

The complete `GetCaptionItemFont` call frame at `0x004C22E0–0x004C2329` passes its local object `[EBP-0x24]` in the explicit argument frame for `GetXmlFieldInfo`. That is the same local list populated earlier in the method and passed to `ProcessWords`.

Within `GetXmlFieldInfo`, the corresponding list argument is read at `[EBP+0x10]`:
- Count is obtained through the list receiver's slot `+0x14` at `0x004BE63A–0x004BE642`.
- Indexed items are fetched through slot `+0x0C` in the reverse-index loops beginning at `0x004BE64E` and `0x004BED2E`.
- The selected UnicodeString is converted to WideString through `0x00401358` before the path-bearing Word call frame.
- The later confirmed insertion sequence is Range slot `+0x164` (`Get_InlineShapes`) → returned InlineShapes slot `+0x34` (`AddPicture`) → returned InlineShape slot `+0x8C` (`Select`).

This closes the producer/consumer object-identity join at the list level:

```text
GetCaptionItemFont local [EBP-0x24]
  ├─ ProcessWords → TImageEnIO.SaveToFileJpeg(destination path)
  └─ GetXmlFieldInfo([EBP+0x10])
       → indexed path → WideString → Range.Get_InlineShapes
       → InlineShapes.AddPicture → InlineShape.Select
```

This does not prove which successful JPEG-list entry corresponds to which SignData segment, caption child, signer, or Writer graphic anchor. Keep the following selectors distinct:
- original SignData segment ordinal;
- signText item index;
- compact successful-JPEG list index;
- original nested caption-child index;
- compacted non-empty caption-record index;
- Word InlineShape occurrence;
- Writer graphic anchor offset.

No identity or pairing may be inferred from equal indices or traversal order.

## Corrections to stale statements

- Any statement that the local JPEG list and the `GetXmlFieldInfo` filename list are unrelated or still unjoined is superseded by the call-frame join above.
- Any statement that labels the earlier paragraph-chain value in `[EBP-0x60]` as the Range-bound source is incorrect for the later `0x004BE8E0` call; that local is overwritten at `0x004BE81F–0x004BE835`.
- Any statement that the Range-bound values are already proven to be a particular Start/End pair should be treated as provisional until the exact two-argument COM stack order and Word runtime normalization are independently reconciled.

## Remaining work

1. Reconcile the direct `Document.Range` two-argument COM call frame against the exact Office 10 typelib declaration and the generated Delphi wrapper ABI.
2. Run the existing Windows Word diagnostic against a controlled fixture to observe the effective Range and InlineShape anchor for the reversed values.
3. Build a same-document fixture that records each successful JPEG path, Word InlineShape occurrence, and corresponding Writer graphic anchor; do not infer signer identity from ordering.
4. Keep production Writer graphic mutation fail-closed until that occurrence-to-anchor mapping is proven.

No production code was changed. No merge, package, installer, or Release was performed. PR #81 remains Draft/open.
