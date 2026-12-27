# Word signData image preparation: ImageGear and ProcessWords boundary (2026-12-27)

## Scope and evidence

This note records a bounded re-read of the native traces already attached to the PR branch. It does not claim that a particular decoded segment is assigned to a particular Word picture or LibreOffice Writer graphic.

Relevant trace inputs:

- `procedure-004C19C0-GetCaptionItemFont.md` — `GetCaptionItemFont`, VA `0x004C19C0–0x004C2B1F`.
- `procedure-004C17CC.md` — `Createtiff.PrintWordDoc`, VA `0x004C17CC–0x004C19BF`.
- `procedure-004C4DBC.md` — `ProcessWords`, VA `0x004C4DBC–0x004C5CDB`.
- `xmlrtl-package-imports.md` — Delphi BPL package import descriptors, including ImageEnIO symbols.

These are static-analysis artifacts for the captured Windows binary, not a runtime trace of an Almas letter.

## Confirmed path segments

1. `GetCaptionItemFont` reads the configured `signData` value from the caption/field-item path. The code iterates the configured split segments and applies the native decoded-size threshold `0x400`.
2. For each accepted segment, `GetCaptionItemFont` calls `0x004C17CC` at call sites `0x004C1BD9` and `0x004C1CAA`. The helper creates a temporary file and writes the supplied decoded buffer through a stream. The generated filename uses a `.jpg` suffix, which is not evidence that the byte stream is JPEG.
3. `GetCaptionItemFont` creates a `TStringList` through the `rtl230.bpl` constructor import at IAT `0x0062F810`. The helper-produced paths are passed to a method on that list at `0x004C1C01` / `0x004C1CD2`; this establishes path collection, but this note does not assign an unverified method name to those virtual slots.
4. After caption-field processing, `GetCaptionItemFont` calls `ProcessWords` at `0x004C2259`. This is the boundary where the collected temporary-file paths are handed to the image-processing routine.
5. The `ProcessWords` trace references the ImageEnIO package class metadata/import path: it loads the IAT entry at `0x00630ED8` and passes it into helper `0x004B02FC` at `0x004C4EC0`; it then calls helper `0x004B031C` at `0x004C4EE2`. Later it calls `0x004B0304` and `0x004B030C` at `0x004C5668` and `0x004C5684`.
6. The Delphi BPL import descriptor identifies IAT `0x00630EC8` as `Imageenio.TImageEnIO.SaveToFileJpeg(WideString)`, and `0x00630ED0` as the `TImageEnIO` constructor. This identifies available package methods, not their invocation from `ProcessWords`.

## Important boundary: ImageGear is not yet a proven Word insertion API

The current artifact set does **not** show a direct call/reference to IAT `0x00630EC8` from the decoded `GetCaptionItemFont` or `ProcessWords` procedure bytes. The `0x004B02FC`, `0x004B031C`, `0x004B0304`, and `0x004B030C` helper bodies have not yet been crosswalked to their exact ImageEnIO operations. Therefore:

- Do not yet state that `ProcessWords` invokes `SaveToFileJpeg` at a particular call site.
- Do not infer the source file, intermediate raster format, or output filename from the `.jpg` suffix.
- Do not infer that the helper output is inserted into Word through `InlineShapes`; the separately traced TD32-labelled `Get_InlineShapes` wrapper was shown to use an `AttachedTemplate` dispatch descriptor, not an InlineShapes getter.
- `Fields.Update` is confirmed in the separate print-refresh path, but it does not prove which field type or image is refreshed.

## Consequence for the Linux adapter

Linux correctly keeps two operations separate:

- Decode and stage the accepted `signData` segments as opaque, session-private files.
- Mutate a Writer graphic only after a same-document native-to-Writer crosswalk proves the exact target.

The current `LibreOfficeAdapter._apply_staged_signature_graphics` intentionally returns `skipped_no_exact_mapping` when staged segments exist. The candidate builder's exact twin-end anchor checks are necessary safety conditions, but they do not prove that native accepted-segment ordinal equals Writer twin occurrence ordinal. No production image mutation is enabled by this note.

## Next trace targets

- Trace helper bodies and callers for `0x004B02FC`, `0x004B031C`, `0x004B0304`, and `0x004B030C`.
- Scan references/call sites for ImageEnIO IAT `0x00630EC8` and constructor IAT `0x00630ED0` using the Delphi BPL package-import map, not the generic PE import directory.
- Follow the path list returned from `GetCaptionItemFont` through `ProcessWords` to the exact output path and then to the Word Field result/refresh consumer.
- Only after that, compare the same document's Word field result and Writer graphic anchor offsets. Keep signer identity unknown unless explicit same-document signer metadata and exact field-anchor association are both present.

## Validation guardrails

- No source-code behavior was changed by this analysis.
- No Writer graphic mutation was enabled.
- No Debian package, Ubuntu offline installer, or final release was built.
- PR #81 remains Draft/open/unmerged until explicit authorization.
