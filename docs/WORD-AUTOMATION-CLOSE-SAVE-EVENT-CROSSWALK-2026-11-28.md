# Word Automation close/save event crosswalk — 2026-11-28

## Evidence scope

- Binary: `analysis-input/EmwatMethods.bpl1`
- SHA-256: `6ff7d262f46ab009e3eecf20fca40cd41ec8ad937adf7bbfe2f6eddd56aaea2d`
- Size: 11,106,148 bytes
- Delphi metadata probe: workflow run `46151869334` / artifact `15266305067`; signature and lifecycle traces: run `46153034827` / artifact `15266446841`.
- Compiler identification: Delphi 10 Seattle, compiler version 30.0, Win32. Static analysis only; no live Word/Almas acceptance run is implied.

## Class metadata recovered by undelphi

### TWordApplication

Relevant instance fields:

| Offset | Field |
|---:|---|
| `+0x80` | `FOnDocumentBeforeClose` |
| `+0x88` | `FOnDocumentBeforePrint` |
| `+0x90` | `FOnDocumentBeforeSave` |
| `+0x98` | `FOnNewDocument` |
| `+0xA0` | `FOnWindowActivate` |
| `+0x118` | `FConnectionPoint` |
| `+0x124` | `FIntf` |

### TWordViwer

| Offset | Field | Observed role |
|---:|---|---|
| `+0x44` | `WordApp` | `TWordApplication` wrapper |
| `+0x48` | `EmwatDocument` | current Word `_Document` interface |
| `+0x58` | `DocWindow` | Word `_Window` interface |
| `+0x5C` | `IsSavingNow` | re-entrant save guard |
| `+0x5D` | `AnySaveRequested` | set by BeforeSave callback |
| `+0x5E` | `ReadyToClose` | busy/close gate |
| `+0x5F` | `OpenAsFree` | gates custom save/close prompts |
| `+0x79` | `IsSaveWithAutoSave` | autosave bypass flag |
| `+0xF4` | `SignData` | string consumed by caption-item path |

The constructor identified by undelphi is `TWordViwer.Create` at `0x004D0D24`; its destructor is at `0x004D1148`. TD32 labels around this region are stale/misaligned, so do not infer semantics from the decorated symbol alone.

## Event callback binding crosswalk

The code at `0x004B8C80` writes Delphi `TMethod` code/data pairs into the `TWordApplication` event fields. The data pointer is the `TWordViwer` instance.

| TWordApplication event field | Code pointer | Data pointer | Evidence |
|---|---:|---:|---|
| `FOnDocumentBeforeClose` (`+0x80`) | `0x004CD154` | `+0x84 = TWordViwer` | callback body checks `ReadyToClose` and writes the event Cancel argument |
| `FOnDocumentBeforePrint` (`+0x88`) | `0x004CE030` or `0x004D00AC` | `+0x8C = TWordViwer` | selected conditionally using `TWordViwer+0x3C` |
| `FOnDocumentBeforeSave` (`+0x90`) | `0x004CD54C` | `+0x94 = TWordViwer` | callback toggles save state, invokes Document.Save and cancels the original event |
| `FOnNewDocument` (`+0x98`) | `0x004CD9C0` | `+0x9C = TWordViwer` | field assignment; handler body still needs semantic cross-check |

This corrects several misleading TD32 names: `0x004CD154` is labelled `WordAppDocumentBeforeSave` but is assigned to the actual BeforeClose field; `0x004CD54C` is labelled `WordAppNewDocument` but is assigned to BeforeSave; `0x004CD9C0` is labelled `WordAppWindowActivate` but is assigned to NewDocument. Field layout, TMethod assignments, and callback behavior take precedence over those stale labels.

The `FOnDocumentBeforePrint` handler is selected based on `TWordViwer+0x3C` (`fBG_Printing`). The constructor reads these registry settings: `Background Priniting`, `Dont Ask Save On Print`, `Save Before Print`, and `AutoSaveInterval`. The `0x004D00AC` alternative is labelled `LoadOptions`; its exact semantic mapping is not closed.

## Confirmed BeforeClose behavior — 0x004CD154

1. The callback compares the incoming Word document interface with `TWordViwer.EmwatDocument` at `+0x48`; unrelated documents are ignored.
2. If `ReadyToClose` at `+0x5E` is zero, it writes `0xFFFF` to the event's Cancel word and exits. This is a hard busy/close gate.
3. When the gate is open, it pauses the autosave timer and queries the Word Document.Saved property through interface vtable slot `+0xD8`.
4. If the document is unsaved and `OpenAsFree` at `+0x5F` is nonzero, it displays this custom prompt:
   - Title: `ام وات`
   - Message: `محتويات اين سند تغيير كرده است. آيا مايل به ثبت تغييرات مي‌باشيد؟`
   - Yes: `موافقم`
   - No: `خیر`
   - Cancel: `انصراف`
5. The modal-result branches are explicit: result 2 (Cancel) sets the event Cancel word and aborts the close path; result 6 (Yes) prepares the SaveChanges variant with integer `-1`; the No branch prepares it with `0`.
6. The handler then sets `ReadyToClose=1` and calls the Word `_Document.Close` interface slot `+0x29C` with three Variant arguments, before releasing `EmwatDocument` and clearing `DocWindow`.
7. If the user cancels, the autosave timer is restored when it had previously been active.

The custom prompt is only entered when both conditions hold: the document is not saved and `OpenAsFree` is true. The source of `OpenAsFree` is unresolved: the all-procedure displacement scan found reads in ProtectDocument/BeforeClose/BeforeSave but no direct writes to `TWordViwer+0x5F` in this BPL. It may be initialized or set by the host/another module or through an indirect copy path; do not assume its runtime value.

## Confirmed BeforeSave behavior — 0x004CD54C

- If `IsSaveWithAutoSave` at `+0x79` is set, the custom branch is bypassed.
- Otherwise it sets `AnySaveRequested=1`, checks `IsSavingNow` and document identity, and uses `OpenAsFree` to choose the path.
- In the custom path it sets `ReadyToClose=0` and `IsSavingNow=1`, calls the Word Document.Save interface slot `+0x2BC`, and may call `TWordViwer.PrintWithGamPrintOptions` at `0x004C5E04` when the document-window condition matches `GamElectronic EMWAT`.
- It marks the Word document Saved through the paired interface slot `+0xDC`, resets the busy flags, and sets the original BeforeSave event Cancel word to `0xFFFF`. This suppresses Word's default save event after the custom handling.
- If `OpenAsFree` is false, it cancels the default save path; the code includes a permission message: `.شما دسترسي %s سند را نداريد` with title `ام وات - Gam Document` and confirmation button `تایید`.
- `TWordViwer.CostumizeRecAndCC` at `0x004D281C` is a separate save helper: it toggles `IsSavingNow`, calls Document.Save at `+0x2BC`, and restores the flag.
- `OnControlerNotify` at `0x004BB3B0` sets `IsSaveWithAutoSave=1`, sets `ReadyToClose=0`, calls `CostumizeRecAndCC`, marks the Word document Saved through slot `+0xDC`, then restores the flags. This is the controller/autosave route.

The `+0xD8` getter and `+0xDC` setter are consistent with the Word `Document.Saved` property pair. The exact external COM type behind the shared type reference `0x0062EEB4` on Close/Quit parameters remains unresolved.

## State-field cross-reference

| Field | Confirmed accesses |
|---|---|
| `IsSavingNow +0x5C` | BeforeSave `0x004CD6B5/0x004CD704`; CostumizeRecAndCC `0x004D2829/0x004D28ED` |
| `AnySaveRequested +0x5D` | BeforeSave sets at `0x004CD583`; constructor clears at `0x004D0E9B`; no internal read found in the current TWordViwer scan |
| `ReadyToClose +0x5E` | OnControlerNotify, GetDocFieldName, GetFieldIndexInList, BeforeClose and BeforeSave; it is toggled around work, so interpret as a busy gate rather than a simple user preference |
| `OpenAsFree +0x5F` | read by ProtectDocument, BeforeClose and BeforeSave; no direct write found in this BPL scan |
| `IsSaveWithAutoSave +0x79` | set/reset by OnControlerNotify at `0x004BB4EA/0x004BB538`; read by BeforeSave at `0x004CD579` |
| `SignData +0xF4` | read by GetCaptionItemFont at `0x004C1A18/0x004C1B0B`; loaded from the request in LoadDocument |

## SignData consumption point

- The native string key at `0x004C2718` decodes to ASCII `signData`.
- `TWordViwer.GetCaptionItemFont` at `0x004C1A18` compares a caption item's key with `signData`; on that branch it copies `TWordViwer.SignData` from `+0xF4` into a local string for caption-item processing.
- This proves a native consumption path for the external `signData` value. It does **not** decode the payload or establish the final rendered object; trace the caption-item consumer and its call sites next.
- The field's RTTI type reference is `0x0062EEBC`; the type name was not resolved. The copy helper pattern is consistent with a Delphi string assignment.

## COM wrapper signatures and remaining boundaries

- `TWordDocument.Close` overloads were recovered at `0x0042FF08` (no arguments), `0x0042FF7C` (SaveChanges), `0x0042FFF4` (SaveChanges + OriginalFormat), and `0x00430070` (SaveChanges + OriginalFormat + RouteDocument).
- The three optional parameters share unresolved type reference `0x0062EEB4`; the BeforeClose handler calls the underlying `_Document.Close` slot `+0x29C` with three Variant arguments.
- `TWordDocument.FOnClose` exists at `+0x70`, but its callback registration/use is not yet mapped.
- `TWordApplication.ConnectTo` at `0x0043E0FC` stores the default `_Application` interface and calls helper `0x00404FAC`; the actual connection-point IID/Advise path is not yet proven.
- No live Word/Almas round-trip has been run. Save/Discard/Cancel acceptance still needs the original Windows/Almas environment or a faithful runtime harness.


## Print integration and worker handoff — 2026-11-28

### BeforePrint selection and save-before-print policy

- `TWordViwer.Create` at `0x004D0D24` initializes and reads registry settings for `Background Priniting`, `Dont Ask Save On Print`, `Save Before Print`, and `AutoSaveInterval`. Defaults visible in the constructor are `fBG_Printing=1`, `fDontAskSaveBeforePrint=1`, and `fSaveBeforePrint=0`, then registry values can override them.
- The event-binding block at `0x004B8C80` chooses `FOnDocumentBeforePrint` based on `fBG_Printing` at `TWordViwer+0x3C`: nonzero selects `0x004D00AC` (`LoadOptions`); zero selects `0x004CE030` (`WordAppDocumentBeforePrintBGPrint`).
- `LoadOptions` calls `ProtectDocument` at `0x004C9EA8`. That method returns early when `OpenAsFree` is false. When true, `fDontAskSaveBeforePrint` and `fSaveBeforePrint` control behavior:
  - both true: save automatically through `CostumizeRecAndCC` at `0x004D281C`;
  - `fDontAskSaveBeforePrint` false and the document is unsaved: show the Yes/No prompt `آيا مايل به ذخيره تغييرات قبل از چاپ هستيد؟`; Yes invokes `CostumizeRecAndCC`;
  - if the document is already saved, no prompt/save is needed.
- The constructor's default `fDontAskSaveBeforePrint=1` and `fSaveBeforePrint=0` therefore do not imply an automatic save; registry overrides matter.

### Save-to-print connection

- The BeforeSave callback `0x004CD54C` invokes `PrintWithGamPrintOptions` at `0x004C5E04` only when its document-window condition matches `GamElectronic EMWAT`.
- `PrintWithGamPrintOptions` constructs/uses `TPrintOptions` and calls a Word document interface slot at `+0x6C`. The exact COM method name at that slot is not yet independently mapped, so do not label it `PrintOut` as a proven fact.
- This statically links a qualifying Save event to the GAM print-options path, but it does not yet prove the final printer queue/TIFF output timing.

### Worker and print-handler anchors

- `THidePrintingThread`: VMT header `0x004A0090`; Execute virtual slot target `0x004A1AA0`.
- `TEmwatDocPrintHandler`: VMT header `0x004A2298`; Execute virtual slot target `0x004A609C`; instance fields include `fWordApp +0x48`, `fWordDoc +0x4C`, `fJob +0x50`, `fDocFileName +0x68`, and `fPrintingOption +0x6C`.
- These are the next exact targets for resolving the print-worker wait condition and page-file handoff. No worker completion condition is claimed yet.


## VMT/property cross-check correction — 2026-11-28

The VMT inspection now confirms `TWordViwer.Create=0x004D0D24` and the Destroy slot `0x004D1148`. The TD32 labels around these addresses are stale; the VMT and constructor body take precedence. `TWordViwer` has no published/extended properties, so `OpenAsFree` is not exposed as a property. The `TWordDocument` property table also confirms `OnClose +0x70` and the `Saved` getter/setter wrappers at `0x0042BD94`/`0x0042BDF8`.

## 2026-11-29 — OpenAsFree/+0x5F writer located

The earlier statements that no direct write to `TWordViwer+0x5F` was found and that its host-side initialization remained unresolved are superseded. `TWordViwer.OnTmrAutoSave` writes the field at `0x004B9682`. The timer reads the document-config object at `Self+0x40`, invokes its status and view-mode getters through vtable slots `+0xAC` and `+0xB0`, compares the returned strings with two embedded constants, and writes the resulting Boolean to `Self+0x5F`. The BeforeClose and BeforeSave handlers consume this flag. Exact constant strings and the full truth table remain unresolved. This closes the writer location, not the runtime value for a specific document.

## 2026-11-29 — OpenAsFree predicate recovered

The writer of `TWordViwer+0x5F` is `OnTmrAutoSave` at `0x004B9682`. Its branch structure gives this exact predicate, with two literal values still unknown:

`OpenAsFree = (Status == K_status) OR (ViewMode == K_viewMode) OR (ViewMode is empty)`.

Status is read through the document-config object's vtable slot `+0xAC`; ViewMode through `+0xB0`. The compared literals are at `0x004BAB28` and `0x004BAB40`. The workflow `.github/workflows/emwat-word-close-bridge-next.yml` now dumps both addresses as raw bytes and candidate text; it has not yet been run on this branch. This narrows the predicate but does not establish the actual mode value for a particular Almas document.

## 2026-11-29 — Exact OpenAsFree literals and predicate

Workflow run `46232068102` / artifact `15297804603` decoded:
- `0x004BAB28`: UTF-16LE `edit`
- `0x004BAB40`: UTF-16LE `free`

The writer `TWordViwer.OnTmrAutoSave` at `0x004B9682` sets `TWordViwer+0x5F` using:

`OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode == "")`.

The flag is false only when Status is not `edit`, ViewMode is not `free`, and ViewMode is non-empty. This completes the static constant and branch predicate. It does not establish which values the live Almas config returns for each document class; capture those values before altering Linux close/save behavior.

## 2026-11-29 — OpenAsFree predicate completed

The writer at OnTmrAutoSave (0x004B9682) compares Status against UTF-16LE `edit` (0x004BAB28) and ViewMode against UTF-16LE `free` (0x004BAB40), and also treats empty ViewMode as true. Exact predicate: `OpenAsFree = (Status=="edit") OR (ViewMode=="free") OR (ViewMode=="")`. This is static logic; live Almas values for each document type still require capture.

## OpenAsFree formula and event IDs — 2026-11-29

`TWordViwer+0x5F` is written by `OnTmrAutoSave` at `0x004B9682) using:
`OpenAsFree = (Status == K_status) OR (ViewMode == K_viewMode) OR (ViewMode is empty)`.

The compared strings are at `0x004BAB28` and `0x004BAB40`; their literal values remain pending the next workflow artifact.

The event fields map to ApplicationEvents2 DISPIDs 6–9: BeforeClose (6), BeforePrint (7), BeforeSave (8), NewDocument (9). The type-library IID is `000209FE-0000-0000-C000-000000000046`; the raw connection-point IID has not been recovered from the registration code.

## OpenAsFree literal values resolved — 2026-11-29

The two constants read by `OnTmrAutoSave` are now decoded:
- `K_status = "edit"` at `0x004BAB28`.
- `K_viewMode = "free"` at `0x004BAB40`.

The exact predicate for the byte at `TWordViwer+0x5F` is:
`OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode is empty)`.

This supersedes the earlier note that the literal values were pending. The flag is still document-mode dependent; it is not a global user preference.

## Word autosave mode constants — address correction and next extraction (2026-11-29)

The latest `OnTmrAutoSave` artifact confirms the exact comparison operands in the predicate are **0x004BA350, 0x004BA368, and 0x004BA388**:

- Status is read through document-config vtable slot `+0xAC` and compared against `0x004BA350`.
- ViewMode is read through slot `+0xB0` and compared against `0x004BA368`, then separately against `0x004BA388`.
- The control flow sets `TWordViwer+0x5F` true when the status comparison matches, or when either ViewMode comparison matches; the second ViewMode comparison is the empty-string branch. This is the exact structural predicate; the three literal values are pending byte decoding.

**Correction:** the earlier candidate strings at `0x004BAB28` (`edit`) and `0x004BAB40` (`free`) are not the operands used by this branch. They must not be described as the `Status`/`ViewMode` values. The Word workflow now dumps the three actual operands at `0x004BA350`, `0x004BA368`, and `0x004BA388`; the next workflow run will settle their lexical values.

## Final correction — OpenAsFree field writer operands (2026-11-29)

The previous section in this report that assigned the OpenAsFree/+0x5F comparison to 0x004BA350/0x004BA368/0x004BA388 is incorrect and is superseded here.

The exact writer is in TWordViwer.OnTmrAutoSave at 0x004B95DE–0x004B9682:
1. Read Status through the document-config getter at vtable slot +0xAC.
2. Compare it with the UTF-16LE literal "edit" at 0x004BAB28. The branch treats a match as OpenAsFree=true.
3. If Status did not match, read ViewMode through slot +0xB0 and compare it with "free" at 0x004BAB40. A match is OpenAsFree=true.
4. If neither string matched, test the returned ViewMode value; a null/empty value also selects true.
5. Otherwise the flag is false. The final byte is written to TWordViwer+0x5F at 0x004B9682.

Thus the exact predicate is:
OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode is empty/null).

The separate strings at 0x004BA350 ("view"), 0x004BA368 ("readonly"), and 0x004BA388 ("protected") are compared earlier in the same timer for a different branch; they are not the operands that write +0x5F. The workflow now dumps both address groups to prevent this mix-up. This is a static predicate; actual Almas document status/view-mode values and Word Save/Discard/Cancel runtime behavior still need live acceptance.
