# Native ImageEnIO raster-output call chain (2026-12-27)

## Evidence and scope

This note records a bounded static crosswalk from completed workflow run `52071890591`, artifact `17960888363` (`imageenio-helper-crosswalk`), analyzed against PR #81 source head `2bea60f1da1e3cbe303890a79a92e04cd008990a`.

Relevant procedure: `ProcessWords`, `0x004C4DBC–0x004C57D3` (call-boundary artifact `ProcessWords-call-boundary.md`). The nearby routine at `0x004C4D64–0x004C4DB7` is a separate helper called by `ProcessWords`, not the `ProcessWords` entry point. ImageEnIO package import thunks are at `0x004B02FC`–`0x004B032C`.

## Exact package method identities

The Delphi BPL package import descriptor/IAT crosswalk identifies:

- `0x004B02FC` → `PKIECtrl23.bpl!TImageEnIO.Create(TComponent)` (IAT `0x00630ED0`).
- `0x004B031C` → `PKIECtrl23.bpl!TImageEnIO.SetAttachedBitmap(TBitmap)` (IAT `0x00630EC0`).
- `0x004B030C` → `PKIECtrl23.bpl!TImageEnIO.SaveToFileJpeg(WideString)` (IAT `0x00630EC8`).
- Nearby `0x004B0304` is `TIOParamsVals.SetDpi(Integer)` (IAT `0x00630ECC`), not an image loader.

These are package-import identities, not names guessed from the wrapper addresses.

## ProcessWords call-site sequence

The decoded call boundary gives this concrete sequence:

1. At `0x004C4EC0–0x004C4EC5`, the code loads the ImageEnIO class reference from `[0x00630ED8]` and constructs a new `TImageEnIO` instance through `0x004B02FC`. The returned instance is saved at `[EBP-0x50]`.
2. At `0x004C4ECD–0x004C4EE2`, it constructs a VCL `TBitmap` instance (class reference `[0x0062FB48]`) and passes that object to `TImageEnIO.SetAttachedBitmap` on the same IO instance.
3. At `0x004C567B–0x004C5684`, it loads the output path held in `[EBP-0xE4]` into EDX and calls `TImageEnIO.SaveToFileJpeg` on the same `[EBP-0x50]` instance.
4. The IO object is then freed by the procedure's cleanup path.

This proves that `ProcessWords` creates an ImageEnIO object, attaches a bitmap, and saves a JPEG to a path supplied by its caller. It is the strongest direct evidence so far for the native caption-raster output stage.

## Resolved caller-supplied output-path origin

A later completed trace of `GetCaptionItemFont` (workflow run `52075875816`, artifact `17962702059`) resolves the source of the path passed to `ProcessWords`:

- `[0x0062F810]` is the imported `System.Classes.TStringList` class reference used to construct the object at `0x004C1AC2`.
- Accepted signData segments are passed to `Createtiff.PrintWordDoc` at `0x004C1BD9` / `0x004C1CAA`, which returns a temporary-path string.
- That path is added to the TStringList at `0x004C1C01` / `0x004C1CD2`.
- The indexed string is retrieved from the same list at `0x004C224B` and passed to `ProcessWords` at `0x004C2259`.

See `docs/WORD-NATIVE-SIGNDATA-TO-PROCESSWORDS-TEMP-PATH-CHAIN-2026-12-27.md` for the complete call-boundary sequence. Thus the destination is a generated temporary path returned by the native segment transformation, not an arbitrary path assembled by ProcessWords.

## What this does not prove

- The decoded boundary does not by itself prove the bitmap's pixel contents or which exact `TBitmap` producer populated it. The bitmap is constructed and attached; its full producer/assignment path still needs to be followed.
- It does not prove that the saved JPEG path is subsequently consumed by Word as a picture. The separately traced `FillImageField` writes text to `Field.Result.Text` or document properties; that is not an identified picture insertion API.
- It does not establish a one-to-one mapping between a `signData` segment, a `signText` caption child, a native JPEG output, a Word field, and a Writer graphic anchor.
- It does not establish signer identity.

## Next trace targets

1. Trace the `TBitmap` instance created around `0x004C4ED4`: all writes to the object, the source `TWord`/caption data, and the pixel/rendering call that populates it.
2. Trace the caller of `ProcessWords` and the origin of its output-path argument `[EBP-0xE4]`; distinguish generated path from any Word field result text.
3. Find the native consumer of that JPEG path in the Word field/print path, including any field code or document property that causes Word to render it.
4. Only then attempt a same-document join to the Writer graphic anchor.

## Linux safety boundary

Do not change `LibreOfficeAdapter._apply_staged_signature_graphics` yet. The staged `signData` bytes are input to a transformation, not necessarily the final Writer image bytes: native `ProcessWords` explicitly attaches a `TBitmap` and writes a new JPEG. Reproducing or bypassing that transformation without identifying the bitmap producer risks displaying raw source bytes or the wrong raster. Keep Writer graphic mutation fail-closed until the native bitmap/output and document-anchor crosswalk are both proven.

No application code was changed. No package or release was built. PR #81 remains Draft/open/unmerged.


## Superseding source-load and Word insertion crosswalk (2026-12-28)

The earlier scope-limit statements above that the bitmap source or Word picture consumer were not identified are superseded by later exact traces:

- `ProcessWords` calls ImageEn dynamic method ID `-20` at `0x004C4EFE`; the RTL dispatcher is `@System@@CallDynaInst`, and the dynamic signature crosswalk identifies it as `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean`. It loads the accepted signData temporary path into the attached bitmap before caption drawing. The same path is subsequently passed to `TImageEnIO.SaveToFileJpeg`.
- The same accepted-path `TStringList` local is passed from `GetCaptionItemFont` to `GetXmlFieldInfo` at `0x004C2329`. `GetXmlFieldInfo` enumerates that list and passes each path to the proven `Document.Range → Range.Get_InlineShapes → InlineShapes.AddPicture` sequence at `0x004BED60/0x004BED74`.

This closes the native signData path-to-Word-AddPicture chain at the file/list level. It does not prove pixel-identical Linux rasterization, the exact successful Range bounds for each image, one-to-one behavior in every real Almas document, or the Word InlineShape/Range → Writer graphic anchor association. Signer identity remains dependent on explicit same-document metadata and exact anchor association. Keep production Writer mutation fail-closed.
