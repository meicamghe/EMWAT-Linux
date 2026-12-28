# Word Range +0x164 call-site audit after the complete XML trace

Date: 2026-12-28

Source: GitHub Actions run 52229042799, artifact emwat-signature-xml-trace, source commit 26166dd8b13ae72a6ce134a942eb332797d66528. The XML workflow completed successfully. This note distinguishes confirmed receiver/call-frame facts from unresolved COM member names.

## 1. Receiver provenance is confirmed

In GetXmlFieldInfo (0x004BCA88–0x004BFC17), at 0x004BE8E0, the code calls the saved WordXP _Document receiver at slot +0x2C8, with three output pointers. The call's output interface is stored in local [EBP-0x0C].

The earlier WordXP wrapper crosswalk establishes that _Document.Range(var Start: OleVariant; var End: OleVariant) is the two-argument Range-producing member at this receiver slot. Thus the local [EBP-0x0C] is a Range-shaped WordXP interface produced by Document.Range. This receiver provenance is stronger than the old TD32 symbol label and does not depend on the name of the caller.

## 2. Slot +0x164 has multiple observed argument shapes

The complete trace contains six calls on the same Range-shaped receiver at slot +0x164:

| Call VA | Observed explicit arguments after receiver | Immediate result use |
|---|---|---|
| 0x004BE5C4 | two output-pointer addresses | returned object local queried at +0x28; another output is used as a count |
| 0x004BE607 | integer 1, output pointer | returned object queried at +0x30; second output object queried at +0x88 |
| 0x004BE6C7 | WideString path, output pointer | returned object receives a no-explicit-argument call at +0x34 |
| 0x004BE979 | output-pointer address | returned object queried at +0x28; count controls a loop |
| 0x004BE9BC | integer 1, output pointer | returned object queried at +0x30; second output object queried at +0x88 |
| 0x004BED60 | WideString path, output pointer | returned object receives a no-explicit-argument call at +0x34 |

The repeated call shape at 0x004BE6C7 and 0x004BED60 confirms that a path string read from the signature TStringList reaches a Range-shaped receiver and produces another interface object. It does not by itself identify the member as InlineShapes.AddPicture.

The other call shapes also show that +0x164 is used for more than a single conventional AddPicture call. The returned interface's IID and exact VTable mapping for slots +0x28, +0x30, +0x34, and +0x88 remain required before naming the member or its returned object.

## 3. The TD32 Get_InlineShapes wrapper is not evidence of this call

The wrapper at 0x0042CA50–0x0042CAE3 is labelled TWordDocument.Get_InlineShapes, but its body:

- obtains a default WordXP interface through 0x0042ABA0;
- converts it with VarFromDisp;
- invokes generic DispInvoke using descriptor 0x0042CACC;
- uses a descriptor already cross-checked as the AttachedTemplate property-put dispatch descriptor;
- has no typed InlineShapes receiver call or direct AddPicture call.

Therefore this wrapper's TD32 name is not accepted as proof of InlineShapes acquisition. The symbol search finds only this wrapper and an unrelated ImageEn UI TfrmImageTools.InsertPicture; neither establishes the signature insertion path.

## 4. Decision and next proof obligation

Do not label Range slot +0x164 as Range.InlineShapes, InlineShapes.AddPicture, or any other named Word member yet. Do not map the returned interface's +0x34 call to InlineShape.Select without its IID and typelib slot crosswalk.

Next trace must identify:
1. the exact Office10/WordXP interface IID returned by Document.Range and the actual slot order for the observed receiver;
2. the IID returned by each +0x164 call and the exact members at +0x28, +0x30, +0x34, and +0x88;
3. the argument types and output ownership for each overload/dispatch path;
4. whether the path-bearing call is a picture insertion operation and how its result maps to the specific Word Field key and then the LibreOffice Writer graphic anchor.

Until those are proven, the production signature-image mapping remains unchanged.
