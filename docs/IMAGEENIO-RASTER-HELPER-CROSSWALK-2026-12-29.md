# ImageEnIO and raster-helper crosswalk — 2026-12-29

## Source and scope

- Repository workflow: `EMWAT signData ImageEnIO helper crosswalk`
- Successful run: `52452582960`
- Artifact: `18115557653` (`emwat-signData-imageenio-helper-crosswalk`)
- Trace commit: `25120ba19acb018cfd56f8ebcee3bb0b763d3b3e`
- This is a static PE/import/VMT crosswalk. It is not a Linux runtime test and does not establish pixel parity or a signer-to-Writer-Graphic association.

## Confirmed call and import boundaries

- The trace records the native `ProcessWords` image-processing path and its `TImageEnIO` / `TImageEnMIO` import references separately from the `letterImages` path.
- The import reference at `0x00630D74` is reached from the `0x004B014E` thunk region for the `TImageEnMIO.LoadFromFileAuto` candidate.
- The import reference at `0x00630EC8` is reached from `0x004B030E` for the `TImageEnIO.SaveToFileJpeg` candidate.
- The constructor reference at `0x00630ED0` is found at `0x004B02FE`. These are import-reference crosswalks; they should not be treated as proof of the complete object lifecycle by themselves.
- `0x00404654` resolves through the IAT to `vcl230.bpl!TBitmap.GetCanvas`.
- `0x0040454C` resolves through the IAT to `vcl230.bpl!TBrush.SetStyle`.
- The string table independently contains the `Tahoma`, `bold`, `italic`, `underline`, and `strikeout` caption-style literals, and the `signData` and `letterImages` request keys. These strings are not evidence that body-letter font properties are applied.

## Important negative results

- The bounded class-name/VMT scan did not recover a verified VMT candidate for `TImageEnIO`, `TImageEnMIO`, `TStringList`, or `TStrings`.
- It also did not recover verified VMT candidates for `TBitmap`, `TCanvas`, or `TFont`. Individual imported VCL methods such as `TBitmap.GetCanvas` can still be resolved, but that does not supply the missing class-wide VMT/method map.
- Therefore, do not infer unresolved `TStrings`/ `TStringList` method names from virtual-slot offsets alone.
- The trace does not prove exact JPEG raster output, font metrics, DPI behavior, anti-aliasing, or Windows/Linux pixel parity.
- It does not connect a decoded `signData` segment to a particular signer identity or Writer graphic anchor.

## Pipeline separation retained

- `signData` remains the caption/raster pipeline: decoded segment staging, ImageEn loading, caption processing, and JPEG output.
- `letterImages` remains a separate image-generation/decoder path (including TIFF-related work); it must not be conflated with the signature JPEG pipeline.
- The `EmbedTextToImage` helper is not promoted to the primary signature rasterizer by this trace.

## Safe implementation boundary

No production Writer graphic mutation or signer assignment is enabled by these findings. Continue to require an exact same-document payload/field/anchor crosswalk and explicit signer metadata. Do not associate images by array order, image size, index, visual position, or proximity. The unresolved VMT/helper mappings remain trace targets rather than guessed production semantics.


## Exact PR-head rerun — 2026-12-29 (run 52453105632)

- The expanded ImageEnIO workflow completed successfully across all 12 analysis steps and uploaded artifact `18117115453` from exact code head `e5dea4a2a37a6b88f296bd46659bfdc81068ddc7`.
- The rerun separately traced the `letterImages` path and native `signText` / `letterImages` decoder references, and completed the additional import-reference and caption/wrapping-record scans.
- The full TD32 procedure `@Createtiff@SeparteImages` at `0x004A0148–0x004A0A67` was decoded (2,336/2,336 bytes; 897 instructions). It iterates a source collection, performs per-item object/interface operations, and follows a distinct TIFF-oriented image generation path. This reinforces that `letterImages` is separate from the signData caption-to-JPEG path. The virtual slots in that routine are not assigned semantic method names where the interface/VMT evidence is insufficient.
- The expanded scans still do not provide a verified class VMT/method map for `TImageEnIO`, `TImageEnMIO`, `TStringList`, `TStrings`, `TBitmap`, `TCanvas`, or `TFont`. Candidate VMT-like addresses and large slot dumps are not treated as verified class identities; some are explicitly labelled unverified or have inconsistent RTTI/header evidence.
- Accordingly, the earlier bounded negative result remains: imported helper references can be traced, but unresolved virtual slots must not be renamed by guesswork. No new proof of exact raster output, DPI/font parity, signer identity, or Writer anchor association was obtained.

## Exact PR-head workflow rerun — 2026-12-29 (run 52453820086)

- The ImageEnIO helper crosswalk workflow completed successfully on PR head `3c2f2c642fcac347e27358d58e6846c19c3d6194`.
- GitHub uploaded artifact `18116327394` (`emwat-signData-imageenio-helper-crosswalk`, 449,250 bytes). The artifact is retained until 2027-03-29.
- This confirms that the static analysis workflow executed successfully against the current PR head. A successful trace job is not itself proof of Windows/Linux pixel parity, exact font metrics, DPI behavior, or signer-to-Writer-anchor mapping; those boundaries above remain open until the artifact is reviewed and same-document fixtures establish them.
- This rerun does not authorize production Writer graphic mutation, PR merge, or package/release generation.
