# Native Word field index and fill call-flow — 2026-12-05

## Evidence inputs

This note is based on the checked-in `analysis-input/EmwatMethods.bpl1` and the archived TD32/Capstone outputs from the 2026-12-01 Word analysis runs:

- `emwat-word-field-pipeline` (artifact 15467540277)
- `emwat-word-field-mapping` (artifact 15467201854)
- `emwat-word-custom-property-pipeline` (artifact 15467156479)
- `emwat-word-image-field-path` (artifact 15466272294)

All addresses below are virtual addresses in the supplied BPL image. These are static findings, not a live Word/Almas run. Some traces contain undecoded bytes; each decoded-byte count is retained as a limitation.

## Recovered method identities

| VA range | TD32 method | Evidence / boundary |
|---|---|---|
| `0x004BB81C–0x004BC16F` | `TWordViwer.GetDocFieldName` | 2,388-byte procedure; 1,317 decoded bytes |
| `0x004BC170–0x004BC277` | `TWordViwer.FindFieldInActivefields` | 264-byte procedure; 196 decoded bytes |
| `0x004BC2C4–0x004BC309` | `TWordViwer.FillField` | 70/70 bytes decoded |
| `0x004BC30C–0x004BC97F` | `TWordViwer.FillImageField` | 1,652-byte procedure; 960 decoded bytes |
| `0x004BC980–0x004BCA87` | `TWordViwer.FillTextField` | 264-byte procedure; 232 decoded bytes |
| `0x004BCA88–0x004BFC17` | `TWordViwer.GetXmlFieldInfo` | 12,688-byte procedure; 11,984 decoded bytes |
| `0x004BFC18–0x004BFD34` | `TWordViwer.GetXmlFieldInfo` (index/descriptor resolver overload) | 285-byte procedure; 285 decoded bytes |
| `0x004C009C–0x004C02EB` | `TWordViwer.FillMSWFields` | 592-byte procedure; 505 decoded bytes |
| `0x004C02EC–0x004C040D` | `TWordViwer.FillTwinFields` | 290/290 bytes decoded |
| `0x004C0410–0x004C054F` | `TWordViwer.AddImagesToDoc` | 320-byte procedure; 196 decoded bytes |
| `0x004C0550–0x004C1793` | `TWordViwer.GetDocFieldIndex` | 4,676-byte procedure; 2,363 decoded bytes |
| `0x004D1148–0x004D1453` | `TWordViwer.AddXmlWordConfigFieldsToDic` | 780-byte procedure; 537 decoded bytes |
| `0x004D1454–0x004D1807` | `TWordViwer.AddCustomDocPropertiesToDic` | 948-byte procedure; 681 decoded bytes |

The method names are taken from the TD32 symbol records. Do not infer semantic equivalence from similar names: `FillField`, `FillTextField`, `FillImageField`, and `FillMSWFields` are distinct routines.

## Key correction: FillField is not the Word field writer

The complete 70-byte body of `FillField` (`0x004BC2C4`) only:

1. Reads the current element count from `TWordViwer+0x60`.
2. Grows that internal array.
3. Stores the supplied UnicodeString at the next slot.
4. Returns the Boolean byte passed in its local argument area.

No Word COM field object is accessed in this body, and the TD32 direct-call scan found no direct callers. Therefore the method name alone does not establish that it writes `Word.Field.Result.Text` or a LibreOffice equivalent. Do not use this routine as evidence for a Writer update implementation.

## GetDocFieldIndex and the Word Fields collection

The `GetDocFieldName` procedure calls `GetDocFieldIndex` at `0x004BBB2B`. The latter obtains the Word Fields collection count through its interface, initializes a one-based field index, and iterates collection items. The trace then reads field-associated strings, checks the active-field list through `FindFieldInActivefields`, and resolves the resulting identifier through the `GetXmlFieldInfo` resolver.

The observed path distinguishes at least these separate values:

- the current Word Fields collection index;
- the active-field/name string derived from the Word field;
- the XML-config descriptor/index returned by the resolver;
- the custom-property dictionary index used by the native fill branch.

These must not be collapsed into one positional index.

A regular-expression check uses the exact pattern `^sign.*end[0-2]?[0-9]?$`. On the matching branch the code emits the diagnostic `field[%d]: "%s" skiped by business.` and takes a different path. This is a branch-specific skip, not proof that all signer/image fields are globally ignored; image insertion has a separate path through `AddImagesToDoc` and `FillImageField`.

The `GetDocFieldIndex` trace contains three calls to `FillMSWFields` (`0x004C0955`, `0x004C0C0E`, and `0x004C0E12`) under different branches. It also calls `FillTwinFields` and `AddImagesToDoc` in the twin/image branch. The method is 4,676 bytes but only 2,363 bytes were decoded in the archived trace; exact argument semantics and all exceptional branches remain open.

## What FillMSWFields records

The body of `FillMSWFields` writes two linked internal collections rooted at `TWordViwer+0xE8` and `TWordViwer+0xEC`. Both use eight-byte entry strides. The first collection records the supplied field-name/value-like string and a byte discriminator; the second stores a companion entry and, for one branch, an interface object created from the passed field collection. The first collection also stores the companion index at entry offset `+0x0C`.

This is an internal Word-field inventory/association step, not a verified LibreOffice Writer operation. `FillImgFldsForPrint` later reads the arrays at `+0xE8` and `+0xEC`, so preserve them as separate native index domains. The full method has 87 bytes not decoded in the archived trace.

## FillTextField dispatches to FillImageField conditionally

The `FillTextField` body (`0x004BC980`) calls `FillImageField` in two observed cases:

- when its incoming field-kind/interface argument is null; or
- when the field descriptor's MIME string does not compare equal to `text/plain`.

When the descriptor is `text/plain`, this routine does not call `FillImageField` on that branch. The trace does not justify claiming that `FillTextField` itself writes a plain-text Word field in the displayed body; the remaining text application path must be followed through its caller and related routines.

## FillImageField destination rules and special transforms

The `FillImageField` body confirms the already-modeled native branch:

- `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps` bypass the custom-property dictionary and use the Word field result-text path.
- Other IDs can use `CustomDocumentProperties[index]` when the runtime custom-property index is present; otherwise the Word field result-text path is used.
- The internal `+0xF0` flag gates the component-reversal helper for exactly `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate`.

The image-field trace is only 960/1,652 decoded bytes. The earlier helper and string evidence support the destination classification, but the remaining bytes and every argument/COM slot still need a complete caller-aware trace before porting behavior.

## Practical impact for the Linux bridge

1. Keep the existing native destination classifier and date/number gate as read-only compatibility models.
2. Do not wire `FillField` as a Writer setter; its complete body does not do that.
3. Do not equate `FillMSWFields`'s internal array indices with WordConfig field indices or Writer property positions.
4. Continue mapping the plain-text path separately from the non-`text/plain` image path.
5. Keep twin-field resolution separate from signer-image insertion and from the external `signData` caption path.
6. A sanitized DOCX plus the exact same request's `wordConfig` is still required to establish the actual Writer-side destination for a failing template.

## Remaining reverse-engineering targets

- Decode the remaining `GetDocFieldIndex` and `FillImageField` bytes and verify all control-flow targets, especially the twin lookup and exception/abort branches.
- Trace the plain-text branch after `FillTextField` and identify the concrete Word Field COM setter used for text.
- Trace the caller of `FillField` through indirect/VMT references; the direct-call scan alone is not sufficient.
- Recover the exact `FillMSWFields` argument meanings and the relation between its two arrays and the native print-time field lookup.
- Keep the Word COM path separate from any proposed UNO/Writer mapping until a matching fixture confirms field identity and result behavior.


## Direct-call graph refinement — parallel run 47526101427

The new parallel trace added direct-call xrefs for the field helpers. These xrefs refine the earlier method-body analysis without resolving indirect/VMT calls:

| Target | Direct callers observed | Evidence |
|---|---|---|
| `FillTextField` (`0x004BC980`) | `GetXmlFieldInfo` at `0x004BCB1E`, `0x004BCB38`, `0x004BE89C`, `0x004BE8B6`; `GetDocFieldIndex` at `0x004C0937`, `0x004C0BEF`, `0x004C0DF3`; `FillImgFldsForPrint` at `0x004CCF04`, `0x004CCF5B` | `emwat-parallel-word-text-field-dispatch` artifact |
| `FillImageField` (`0x004BC30C`) | `FillTextField` at `0x004BC9CB` and `0x004BCA10` | Same artifact |
| `FillField` (`0x004BC2C4`) | No direct immediate CALL xrefs in TD32-bounded procedures | Same artifact; indirect/VMT calls remain outside this scan |
| `FillMSWFields` (`0x004C009C`) | `GetDocFieldIndex` at `0x004C0955`, `0x004C0C0E`, `0x004C0E12`; `GetCaptionItemFont` at `0x004C2294` | Same artifact |
| `FillTwinFields` (`0x004C02EC`) | `GetDocFieldIndex` at `0x004C0A17` | Same artifact |
| `AddImagesToDoc` (`0x004C0410`) | `GetDocFieldIndex` at `0x004C0A5D` | Same artifact |

### Interpretation and limits

- The direct-call graph confirms that `FillTextField` is a dispatch/helper used by both field discovery/resolution and the print-field pass. Its own body calls `FillImageField` only when the descriptor argument is null or the descriptor MIME is not `text/plain`; the ordinary `text/plain` branch does not call that image routine.
- This still does **not** identify a standalone plain-text Writer/Word setter. The text/plain application step must be resolved from the surrounding COM/property operations and indirect calls. Do not equate the helper name with a proven text write.
- `FillImgFldsForPrint` invokes `WordAppDocumentBeforeClose` at `0x004CCF8F`. That callback reads the paired internal arrays at `TWordViwer+0xE8/+0xEC` and calls `GetXmlFieldInfo` at `0x004CCCC9`. This establishes participation in the field association/finalization path, but does not by itself prove a document save or a write to `Field.Result.Text`.
- `FillMSWFields` also has a direct caller in `GetCaptionItemFont`; do not assume all of its records originate only from the main `GetDocFieldIndex` pass.
- All xref scans list direct immediate CALL instructions in TD32-bounded procedures. Indirect COM/VMT calls, callbacks registered dynamically, and unbounded code/data references are not covered.

### Next trace targets

1. Decode the exact COM interface slots and arguments surrounding the two `FillTextField` callsites in `FillImgFldsForPrint`.
2. Trace the `text/plain` path through the caller's custom-property and Word Field object operations; identify the actual setter only from its COM dispatch/slot and call arguments.
3. Resolve the `WordAppDocumentBeforeClose` callback's role relative to `BeforeSave`, `BeforeClose`, and the print pass; retain its current status as an association callback until the event-registration/consumer path proves more.
4. Extend the caller scan beyond direct CALLs to VMT/interface slots and event registration references.
