# GetXmlFieldInfo AddPicture branch reconciliation — 2026-12-30

## Why this correction exists

The older note `WORD-GETXMLFIELDINFO-ADDPicture-FILENAME-COLLECTION-TRACE-2026-12-28.md` described the two AddPicture call paths as two distinct loops without fully recording their enclosing control-flow split. The completed exact-head XML artifact for PR #81 head `e5117e344f727bbcc2724859bc3319c1fc4127f7` shows that these call paths are **mutually exclusive alternatives**, not two sequential insertion passes in one execution.

## Branch evidence

In `TWordViwer.GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`):

- The first path is reached through the branch beginning around `0x004BE522`. Its AddPicture sequence is:
  - `0x004BE5C4`: Range.Get_InlineShapes (slot `+0x164`).
  - `0x004BE6C7`: another Range.Get_InlineShapes call (slot `+0x164`) in the path-list loop.
  - `0x004BE6DB`: InlineShapes.AddPicture (slot `+0x34`).
  - The path exits the branch through the control flow reaching `0x004BEEf3` (after local cleanup).
- Earlier conditional branches at `0x004BE4A3`, `0x004BE4C6`, and `0x004BE50A` jump to `0x004BE80B`, bypassing the first path and entering the alternative path.
- The alternative path constructs the Word `_Document.Range` at `0x004BE8E0`, then:
  - `0x004BED60`: Range.Get_InlineShapes (slot `+0x164`).
  - `0x004BED74`: InlineShapes.AddPicture (slot `+0x34`).
  - `0x004BED89–0x004BED95`: selects the returned InlineShape through slot `+0x8C` when the loop continues.

The two AddPicture sites therefore belong to different control-flow arms. They must not be interpreted as two sequential insertions of each accepted path in a single invocation. The earlier note's statement that the same list participates in two distinct loops is structurally true, but its wording omitted the branch exclusivity and could be misread as two passes executed one after another.

## Index-order caution

The alternative path's loop at `0x004BECD3–0x004BEE0C` reads Count through collection slot `+0x14`, initializes `EBX = Count - 1`, retrieves the indexed item through slot `+0x0C`, and decrements EBX. That path therefore visits indices in descending order.

Do not generalize this descending order to the other branch: the first path has a separate loop and its own index/control flow. Neither loop direction establishes signer identity or semantic correspondence between a SignData segment and a Writer graphic.

## Stable conclusions

- The accepted-path list remains the filename source for the native AddPicture boundary, as independently established by the caller/callee TStringList trace.
- Each branch uses a Word Range/InlineShapes/AddPicture path, but the branches are alternatives.
- Exact runtime branch selection, resulting InlineShape occurrence, and same-document Writer graphic anchor association remain unproven.
- No production renderer, decoder, staging gate, or Writer graphic mutation was changed.
