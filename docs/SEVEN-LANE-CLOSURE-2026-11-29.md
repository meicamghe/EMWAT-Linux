# Seven-lane reverse-engineering closure — 2026-11-29

## Purpose

Run seven independent, read-only analysis lanes against the captured EmwatMethods.bpl1 PE/TD32 evidence. The workflow is an evidence-gathering tool, not a substitute for a paired Windows fixture or live Almas acceptance.

## Lanes

| Lane | Scope | Main output |
|---|---|---|
| 1. XMLRTL contracts | XML helper bodies, ForceSinglePageFiles and schema accessors | emwat-closure-next-xmlrtl |
| 2. SignData caption | Caption parsing, encoding helpers, ImageGear imports and render path | emwat-closure-next-sign-data-caption |
| 3. WordConfig field map | Field lookup, getters, encoding selectors, Base64 buffer helpers | emwat-closure-next-wordconfig-fields |
| 4. Print worker | GAM worker, JobFinishes.GAM, GDI+ wrappers and dispatch candidates | emwat-closure-next-print-worker |
| 5. SignData producer | Assignment to TWordViwer+0xF4, request handoff and upstream callers | emwat-closure-next-sign-data-producer |
| 6. Image-file lifecycle | ImageGear helper callers, image split sites, path strings and cleanup candidates | emwat-closure-next-image-file-lifecycle |
| 7. GDI+ dispatch | Interface tables, indirect slots, wrapper bodies and import slots | emwat-closure-next-gdiplus-dispatch |

## Evidence rules

- A TD32 symbol name is a search hint, not proof of a method's runtime meaning. Prefer the body, direct calls, imported API target, VMT/interface table, and call-site arguments.
- An indirect slot displacement does not identify an interface type or method without table ownership and receiver identity.
- A path-looking string does not prove file creation, upload, ownership, or cleanup. Require the producer, consumer, and deletion/retention path.
- JobFinishes.GAM is a print completion sentinel; do not equate it with a TIFF output file or a generic spool queue state.
- Keep external SignData opaque without a sanitized paired Windows fixture. Do not change runtime decoding, image placement, TIFF frame order, or printer recovery based only on static candidates.
- Preserve all artifacts, including partial outputs on failed jobs. Report each lane as passed, failed, or evidence-inconclusive; do not aggregate partial success into a green result.

## Acceptance gates after the run

1. All seven jobs complete and their artifacts are downloaded/reviewed.
2. The indirect-VMT scanner passes on both WordConfig and print-worker callers.
3. The SignData producer path is traced from request ingress to TWordViwer+0xF4.
4. The image path is traced through creation/staging, ImageGear consumption, and cleanup/retention—or explicitly marked unresolved.
5. GDI+ interface table ownership and callsite-to-wrapper mapping are proven before naming Save/SaveAdd/finalization order.
6. XMLRTL field defaults/serialization are based on helper bodies and real callers, not stale TD32 names.
7. Runtime changes require regression tests and paired Windows evidence; live Almas, physical printer/scanner, and byte-parity tests remain separate release gates.

## Current status

Workflow expansion commit: ec331aea0faf002f36aec9361c6273812271d00d. The previous CI SyntaxError was caused by an escaped-quote expression inside an f-string. The current scanner source uses a precomputed module_desc value, which avoids that parser issue. The expanded workflow still needs a completed run and artifact review. PR #6 remains Draft/open/unmerged; no runtime behavior was changed by this expansion.


## Workflow validation update — 2026-11-29

Historical Actions review:
- Run #70 and #71 passed all four original lanes and each produced four non-expired artifacts.
- Runs #72 through #76 failed before GitHub created any jobs; no artifacts were produced.
- The failure source was a YAML structure error: sign-data-producer was aligned at the workflow root instead of under jobs:. It has been corrected so GitHub recognizes all seven jobs.
- The path trigger list now includes tools/list_td32_symbols.py and bpl-analysis/EmwatMethods-import-and-caller-trace.md, both used by workflow commands.
- Repair commit: f6d8b2aa195a6e25443ff414974ee2c369f071c4.
- Run #77 (46189425303) was automatically triggered by the repair push and GitHub created all seven expected jobs. At the time of this update they were still in progress; artifacts and final job conclusions remain pending.
- The workflow_dispatch trigger remains available, but no separate manual dispatch was issued because the push-triggered validation run was already active.

The successful historical four-lane runs are useful baseline evidence only. They do not validate the three newly added lanes, and static analysis artifacts do not establish live Almas or Windows/Linux parity.
