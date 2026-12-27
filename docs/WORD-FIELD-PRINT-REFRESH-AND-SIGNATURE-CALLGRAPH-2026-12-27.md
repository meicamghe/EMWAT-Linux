# Word field refresh and native signature image call graph — 2026-12-27

## Evidence source

This note is based on the completed 26-step artifact `emwat-signature-xml-trace` (workflow run `52050770361`, artifact `17952348563`, source commit `db385fd605c19a435eb8f7ef7514af5cbcc35154`). The artifact includes TD32-bounded procedure bodies, direct-call xrefs, pointer scans, and interface-displacement scans for the addresses cited below. The conclusions are limited to the scanned BPL.

## Finding 1 — print-time field preparation is a real call path

The trace establishes the following direct-call chain:

```text
TWordViwer.BGPrintWithGamPrintOptions  0x004C5FF8
  └─ TWordViwer.GetFieldIndexInList    0x004CB1B4
       └─ FillImgFldsForPrint          0x004CCDC8
            ├─ GetXmlFieldInfo         0x004BCA88
            ├─ FillTextField           0x004BC980
            ├─ FillImageField          0x004BC30C (through FillTextField)
            └─ CollectFieldsSets       0x004CB5E4 (field-set lookup)
```

Byte-level callsite evidence:

- `BGPrintWithGamPrintOptions` calls `GetFieldIndexInList` at `0x004C6F3F`, `0x004C773A`, `0x004C7DE6`, and `0x004C8682`.
- `GetFieldIndexInList` calls `FillImgFldsForPrint` at `0x004CB361`.
- `FillImgFldsForPrint` calls `GetXmlFieldInfo` at `0x004CCE8D`; it then selects a branch that calls `FillTextField` at `0x004CCF04` or `0x004CCF5B`.
- `FillTextField` dispatches empty and `text/plain` descriptors to `FillImageField`, as documented in the earlier control-flow correction.
- `FillImgFldsForPrint` receives a Word `Fields` interface and makes indirect calls through that receiver's slots `+0x28`, `+0x38`, and `+0x40`. This is direct evidence that the print-time path enumerates/queries Word field objects. The exact member names for those collection slots are not assigned here without the matching `WordXP.pas` Fields interface declaration crosswalk.

This is a native print-preparation/field-refresh path. It is **not** evidence that the code invokes the Word `Fields.Update` method: no such method call has been identified in this trace. The earlier broad symbol search for `Update` included unrelated Excel wrappers and must not be used to claim a Word Fields.Update call.

## Finding 2 — native image preparation is a separate branch

A second direct-call chain is independently established:

```text
TWordViwer.GetDocFieldIndex             0x004C0550
  └─ TWordViwer.AddImagesToDoc           0x004C0410
       └─ TWordViwer.GetCaptionItemFont  0x004C19C0
            ├─ FillMSWFields             0x004C009C
            ├─ GetXmlFieldInfo           0x004BCA88
            └─ 0x004C17CC                temporary-file helper
```

Evidence:

- `GetDocFieldIndex` calls `AddImagesToDoc` at `0x004C0A5D`.
- `AddImagesToDoc` calls `GetCaptionItemFont` at `0x004C048C`.
- `GetCaptionItemFont` calls `FillMSWFields` at `0x004C2294` and `GetXmlFieldInfo` at `0x004C1A82` and `0x004C2329`.
- `GetCaptionItemFont` calls `0x004C17CC` twice on its staged/decoded data path. The helper's output remains a temporary file; the suffix does not prove its actual raster format.
- `FillMSWFields` obtains a Word Field through the supplied Fields interface and calls that Field interface at `+0x30`. The previously verified WordXP type-library crosswalk identifies Field slot `+0x30` as `Field.Type`. It also builds internal field-list records; this is metadata/field registration, not proof of final picture insertion.

The call graph ties native caption/signature preparation to a concrete Word Field collection and a per-field native image helper. It still does not identify a proven Word picture insertion API or prove the temporary file is rendered as the final signature image.

## Finding 3 — keep these identities and operations separate

The evidence now distinguishes:

1. XML field item/configuration (`IXMLFieldType`, including `paramId`, separator, encryption, and mimetype);
2. Word `Fields` collection and Word `Field` COM objects;
3. the native `TCaptionItem` / `signData` processing path and its temporary file;
4. the print-time field-preparation path;
5. the Linux Writer field anchor and cached graphic.

No direct trace yet joins a particular decoded `signData` segment or generated output file to one exact Word `Field` and then to one exact Writer anchor. The current Linux implementation must therefore keep graphic mutation disabled when that crosswalk is missing. Do not infer signer identity from ordering, array index, image size, suffix, or technical twin labels.

## Remaining proof targets

- Resolve the exact WordXP `Fields` collection slots `+0x28`, `+0x38`, and `+0x40` from the exact interface declaration and correlate the item returned by the collection with the field code/result.
- Trace the concrete field-code read and check whether the image-bearing field code is `INCLUDEPICTURE` (or another field type) whose result contains the generated temporary-file path.
- Trace the ImageGear object receiver and exact load/process/save methods in `GetCaptionItemFont`; distinguish source `signData`, helper output, and `SaveToFileJpeg` output.
- Find the consumer that turns the generated file path into the displayed Word image. Do not use the TD32 `Get_InlineShapes` label: its call descriptor was independently decoded as an `AttachedTemplate` property-put, not an InlineShapes getter.

## Validation and workflow status

The source artifact's XML trace job completed successfully on `db385fd...`. A new focused workflow, `.github/workflows/emwat-signature-word-field-refresh-trace.yml`, has been added on the PR branch to re-run the print-refresh and native-image call graph against the current head. At the time this note was written, no workflow run for the new head had been returned by the GitHub Actions run query; this note does not claim that new workflow has passed.

No package/release workflow is requested or enabled by this work. PR #81 remains Draft/open and unmerged.
