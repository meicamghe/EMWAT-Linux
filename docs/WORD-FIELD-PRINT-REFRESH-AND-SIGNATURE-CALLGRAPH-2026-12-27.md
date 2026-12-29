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
- `FillImgFldsForPrint` receives a typed Word `Fields` interface. At `0x004CCE15`, `+0x28` returns the collection count; at `0x004CCE55`, `+0x38` takes the one-based index and returns the `Field` interface. The returned Field then exposes `Field.Code` at `+0x28`, followed by `Range.Text` at `+0x1C`.
- At the end of the same procedure, `0x004CCFBB` calls the original Fields receiver at `+0x40`, with no explicit input arguments and a 32-bit return-value output pointer. Given the typed receiver, its adjacent Count/Item calls, the Fields interface IID `00020930-0000-0000-C000-000000000046`, and Microsoft's documented no-argument `Fields.Update()` method returning Long, this is a high-confidence cross-identification as `Fields.Update`.

This is now direct evidence that the print-time path calls Word's `Fields.Update` after processing the collection. This does not establish that every updated field is an `INCLUDEPICTURE` field or that a specific staged `signData` segment becomes a particular Writer graphic.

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

- Resolve the remaining WordXP collection member used at `GetFieldIndexInList +0xDC` and correlate it with the descriptor refresh flow; do not conflate it with the now cross-identified `Fields.Update` at `FillImgFldsForPrint +0x40`.
- Trace the concrete field-code read and check whether the image-bearing field code is `INCLUDEPICTURE` (or another field type) whose result contains the generated temporary-file path.
- Trace the ImageGear object receiver and exact load/process/save methods in `GetCaptionItemFont`; distinguish source `signData`, helper output, and `SaveToFileJpeg` output.
- Find the consumer that turns the generated file path into the displayed Word image. Do not use the TD32 `Get_InlineShapes` label: its call descriptor was independently decoded as an `AttachedTemplate` property-put, not an InlineShapes getter.

## Validation and workflow status

The source artifact's XML trace job completed successfully on `db385fd...`. A new focused workflow, `.github/workflows/emwat-signature-word-field-refresh-trace.yml`, has been added on the PR branch to re-run the print-refresh and native-image call graph against the current head. At the time this note was written, no workflow run for the new head had been returned by the GitHub Actions run query; this note does not claim that new workflow has passed.

No package/release workflow is requested or enabled by this work. PR #81 remains Draft/open and unmerged.

## Follow-up crosswalk (2026-12-27)

The completed print-refresh trace on commit `2e59e49809f794c56123122469abea3806dc8ed0` is recorded in [WORD-FIELDS-COLLECTION-AND-FIELD-CODE-READ-CROSSWALK-2026-12-27.md](WORD-FIELDS-COLLECTION-AND-FIELD-CODE-READ-CROSSWALK-2026-12-27.md). It distinguishes `Fields.Update` (+0x40 on the collection receiver in `FillImgFldsForPrint`) from `Field.Result` (+0x40 on individual Field receivers in `FillPrintDocFields`). See Microsoft Learn: [Fields interface](https://learn.microsoft.com/en-us/dotnet/api/microsoft.office.interop.word.fields?view=word-pia) and [Fields.Update](https://learn.microsoft.com/en-us/office/vba/api/word.fields.update).


## WordXP wrapper-name correction — InlineShapes is not established (2026-12-27)

The follow-up artifact `emwat-wordxp-dispatch-trace` (run `52063251134`, source head `2e59e49809f794c56123122469abea3806dc8ed0`) traces the TD32-labelled `TWordDocument.Get_InlineShapes` wrapper at `0x0042CA50–0x0042CAE3`.

- The body calls the generic helper at `0x00403488` with a descriptor pointer at `0x0042CACC`; it does not make a typed `InlineShapes` interface call or a direct `AddPicture` call.
- The descriptor at `0x0042CACC` is the same descriptor independently decoded in the prior WordXP wrapper crosswalk as the `AttachedTemplate` property-put dispatch. Thus the TD32 label `Get_InlineShapes` is misleading for this body and must not be used as evidence that the native signature path acquires Word InlineShapes.
- The scan found no direct callers of this wrapper other than the wrapper-internal call from its own body; the separately named `TfrmImageTools.InsertPicture` belongs to `TImageEnMView` in the image-tools UI and is not a Word document insertion API.

This correction strengthens the existing boundary: no proven Word picture insertion API has yet been located in the traced signature path. Continue from the exact Word Field result/path and the `Fields.Update` refresh behavior; do not infer InlineShapes use from TD32 names. The artifact is trace evidence only; it does not establish a `signData` segment-to-Writer-anchor mapping.


### Dispatch helper resolution for the wrapper correction

The companion COM-helper artifact `emwat-wordxp-com-helper-trace` (run `52063754143`, completed successfully) resolves the helper thunks used by this wrapper:

- `0x00403488` jumps through IAT `0x0062F3E4` to `rtl230.bpl!@System@Variants@@DispInvoke`.
- `0x00403510` jumps through IAT `0x0062F3A0` to `rtl230.bpl!@System@Variants@@VarFromDisp`.
- `0x00403528` jumps through IAT `0x0062F394` to `rtl230.bpl!@System@Variants@@OleVarFromVar`.

Therefore the `0x0042CA50` wrapper is using Delphi's generic Variant/IDispatch invocation machinery; its TD32 name alone is not an authoritative interface contract. This is consistent with the `AttachedTemplate` dispatch descriptor cross-identification above. The helper mapping is based on the Delphi BPL package-IAT crosswalk, not the ordinary PE import directory.


## Exact-head rerun and validation — 2026-12-27

The focused trace and regression workflows were rerun against branch head `ca27d7ca0b5523fd455b67715be04324867d1974` (the source head before this documentation-only update):

- Word field print-refresh trace: run `52064214449`, completed successfully; artifact `17958006161` (`emwat-word-field-refresh-trace`). It re-emitted bounded bodies for `GetDocFieldIndex`, `AddImagesToDoc`, `GetCaptionItemFont`, `FillImageField`, `FillImgFldsForPrint`, and the related print/close event paths.
- Signature image contract tests: run `52064214392`, success.
- Python bridge transport: run `52064214396`, success.
- LibreOffice UNO integration: run `52064214395`, success.
- WordXP COM helper trace: run `52064214393`, success; artifact `17957038838`.
- FieldId DOM crosswalk: run `52064214391`, success; artifact `17957372517`.
- Explicit FieldId contract trace: run `52064214409`, success; artifact `17957148481`.
- WordXP document dispatch and expanded XML field-contract traces were still in progress at the time of this update; no completion is claimed here.
- Debian package run `52064214439` and Ubuntu offline-installer run `52064214506` were both skipped.

These results validate the code on the exact `ca27d7c` head. The follow-on commit containing this section changes documentation only; do not describe the test runs above as having executed on that later documentation commit. No final package or Release was built.


## Linux SignData staging boundary and lifecycle review — 2026-12-27

A source review of word_external_parameters.py and libreoffice_adapter.py confirms the current Linux path is a bounded staging implementation, not a signature-placement implementation:

- Outer WordConfig parameters are bound to their exact paramId references in config-field order. Repeated references remain separate bindings; the raw parameter value is accounted once for aggregate size limits.
- The signData decoder splits only on the captured separator. It supports strict Base64 decoding or URL decoding with plus-to-space behavior; concater/concator are retained as separate metadata and are not substituted for separator.
- The native minimum-size gate is represented as decoded payload length >= 0x400 bytes. Segments below that threshold are not staged.
- Staged files are created under the office session's private signature-assets directory. The directory is created with mode 0700 and checked for symlink/non-directory/group-or-other access; files are created with mkstemp and a .jpg suffix, then written as opaque decoded bytes.
- Each staged record keeps both the accepted-path segment_index and original source_segment_index. Neither is a Word Fields collection ordinal nor a Writer twin occurrence, so neither may be used as signer identity or an anchor join.
- The adapter removes the whole work_dir after a failed open cleanup path and after the document is confirmed closed and the office-process lease is released/stopped. This gives the staged payload a session-scoped lifetime.
- The staging layer does not validate or transcode the actual image format, insert a Writer graphic, or prove a Word Field-to-Writer anchor association. A .jpg suffix is only the native-compatible temporary filename convention; it is not evidence that the payload bytes are JPEG.

The fail-closed state in _apply_staged_signature_graphics remains intentional. Do not remove it or route staged bytes to apply_writer_graphic_updates until the native field-code/result and same-document anchor crosswalk is established.


## Exact PR-head rerun — 2026-12-27 (adf15da)

The following workflows have now completed against the PR head `adf15dad5822dd53209d265dfab523e44bf28ffe`:

- Word field print-refresh trace: run `52064768549`, success; artifact `17957773680` (`emwat-word-field-refresh-trace`). The rerun reproduces the collection walk: Fields.Count at `+0x28`, Fields.Item(index) at `+0x38`, Field.Code at `+0x28`, Range.Text at `+0x1C`, then native helper `0x004BC170`; the terminal collection call at `+0x40` remains the high-confidence Fields.Update mapping from the typed receiver and ABI crosswalk. Individual Field.Result calls remain separate.
- FieldId DOM crosswalk: run `52064768550`, success; artifact `17957109248`. It again traces both module-local accessor bodies and generic DOM helper callers; the key-name asymmetry remains unresolved semantically and is not a signer-identity mapping.
- LibreOffice UNO roundtrip integration: run `52064768537`, success (no artifact emitted by this workflow).
- Signature image contract tests: run `52064768577`, success.
- Python bridge transport: run `52064768539`, success.
- Debian package and Ubuntu offline-installer workflows: skipped, as required by the no-final-package guardrail.

At the time this note was written, WordXP COM helper, WordXP document dispatch, explicit FieldId, and expanded XML field-contract workflows were still running; no success is claimed for those four runs here. These are exact-head results for `adf15da`; subsequent documentation-only commits, if any, must not be described as having run these code workflows.


## Additional exact-head reruns completed — 2026-12-27

Two more focused traces completed successfully against source head `adf15dad5822dd53209d265dfab523e44bf28ffe`:

- WordXP COM helper trace: run `52064768529`, success; artifact `17958480052` (`emwat-wordxp-com-helper-trace`). It again confirms the Delphi helper bodies route through the expected rtl230 package imports: `0x00403488` → `DispInvoke` at IAT `0x0062F3E4`; `0x00403510` → `VarFromDisp` at IAT `0x0062F3A0`; `0x00403528` → `OleVarFromVar` at IAT `0x0062F394`. The package descriptor/IAT crosswalk is the evidence; ordinary PE import enumeration is not.
- Explicit FieldId contract trace: run `52064768533`, success; artifact `17957966546` (`emwat-explicit-fieldid-contract`). It reproduces both module-local getters passing the literal `type` to `0x0044B4C0`, and both setters passing `fieldId` into the `0x0044B488` DOM mutation path. This remains an accessor-body asymmetry, not proof of actual property semantics or signer identity.

At this update, the expanded XML field-contract run `52064768624` remained in progress (9/29 steps), and WordXP document-dispatch run `52064768545` remained in progress (5/9 steps). No completion is claimed for either.


## Production adapter boundary and staged-update helper audit — 2026-12-27

A direct source review on the branch confirms that the image pipeline currently has two distinct layers which must not be conflated:

1. `word_assets.build_staged_writer_graphic_updates` is a guarded candidate builder. It requires a `signData` staged segment, matching WordConfig field index and exact field ID, a unique candidate for the same (field index, accepted segment occurrence), the matching twin-end field ID, and `match_kind == twin_end_anchor_offset`. It also requires a concrete existing Writer graphic name and validates the staged payload against a recognized image format before producing an update.
2. The production `LibreOfficeAdapter._apply_staged_signature_graphics` deliberately does **not** call that builder. Even when both inventories exist, it returns `skipped_no_exact_mapping` / `signature_segment_occurrence_mapping_unverified`. Its source comment explicitly states that native accepted-path-list index has not been proven equivalent to Writer twin occurrence index, and exact anchor equality alone is insufficient to identify the corresponding image.

This confirms the current failure boundary is not a missing file write: the external payload is decoded and staged, while the production adapter intentionally withholds mutation because the native-to-Writer occurrence crosswalk is still unproven. The helper's strict candidate checks are safeguards once a crosswalk exists; they do not establish that crosswalk by themselves.

Relevant source snapshots on branch `fix/signature-sign-data-path-contract-20261219`:

- `word_assets.py`: blob `d23f0cb36131a1af823e972d9aa2502a052b577e`.
- `libreoffice_adapter.py`: blob `6610fd285611438177706b019182d050a971ef7d`.
- `test_word_assets.py`: blob `26a3792f28feab6ef28c292b729defb7fa367449`.

The regression suite includes tests for exact end-anchor candidate eligibility, rejection of range-only/wrong-occurrence candidates, image payload signature/MIME agreement, validation before UNO mutation, rollback on partial failure, and refusal of implicit or ambiguous targets. These tests validate the safety boundary; they do not replace the missing native crosswalk evidence.


## Exact PR-head print-refresh rerun — 2026-12-29

The focused workflow was rerun on PR head `25120ba19acb018cfd56f8ebcee3bb0b763d3b3e`:

- Workflow run: `52452582953` (completed successfully).
- Artifact: `18116007069`, `emwat-word-field-refresh-trace`.
- The current artifact re-emits the complete TD32-bounded `FillTextField` body (`0x004BC980–0x004BCA87`) and a bounded decode of `FillImageField` (`0x004BC30C–0x004BC97F`).
- The two direct `FillTextField → FillImageField` callsites are again present at `0x004BC9CB` and `0x004BCA10`. The first is selected when the saved local flag is zero; the second is reached from the nonzero-flag branch only after the two virtual property reads and helper comparison fail the early-exit tests. This is a conditional dispatch, not evidence that every text field is an image field.
- In the same artifact, `FillImgFldsForPrint` calls `FillTextField` at `0x004CCF04` and `0x004CCF5B`, after retrieving a Word Field from the Fields collection and extracting the field-code/range text. Its final collection call at `0x004CCFBB` remains distinct from the per-Field `Field.Result` access.
- The artifact's decoded `FillImageField` window is bounded to 960 of 1,652 bytes; this rerun is a call-path confirmation, not a new complete decode or a new proof of image-to-Writer identity.

The companion exact-head runs also completed successfully: FieldId DOM crosswalk `52452582983`, explicit FieldId contract `52452583058`, WordXP document dispatch `52452583005`, and WordXP COM helper trace `52452583006`. Their artifacts were retained for separate review. The signature contract test run `52452583107` passed 142 tests; UNO integration `52452583060` passed; Python bridge `52452582985` passed with 19 optional/integration skips and 18 diagnostics tests passed. The three longer native traces (XML field, ImageEnIO helper, and StrToAlign/Range bounds) were still running at the time of this note.

No change to the production graphic-mutation boundary follows from this rerun. It does not prove a specific staged `signData` segment → Word InlineShape → Writer graphic anchor mapping. Package-producing workflows remain skipped, and PR #81 remains Draft/open/unmerged.
