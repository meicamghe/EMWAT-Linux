# Engineering checkpoint — 2026-11-28 (PR #6)

## Repository snapshot

- Work branch: `work/parallel-closure-2026-11-28`
- Snapshot parent before this checkpoint: `81f9e62e4c14c34073bb8e35a3b2943948e7c06d`
- PR: [#6](https://github.com/meicamghe/EMWAT-Linux/pull/6), Draft/open/unmerged, targeting `feature/recovery-retention-policy`.
- No merge to the long-lived feature branch or `main` is authorized or performed here.

## Verified CI on the then-current PR head

Commit `81f9e62e4c14c34073bb8e35a3b2943948e7c06d` completed all three PR workflows successfully:

| Workflow | Run | Result |
|---|---:|---|
| Python bridge transport | [1349](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46155095455) | success |
| GTK desktop smoke test | [401](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46155095447) | success |
| Debian package lifecycle | [168](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46155095465) | success |

The earlier Python diagnostic failure on commit `adb12c4` is explained by the uploaded artifact: 337 tests completed in 11.037 seconds, with 2 shutdown-cleanup failures, 9 errors and 3 skips; the interpreter then hung on a leaked non-daemon fake serving thread. The follow-up changes fixed the socket-close-on-shutdown-error path, made `external_parameter_bindings` backward-compatible for manually constructed requests, and installed the optional pytest test extra. The subsequent Python run 1329 on `714b06f` passed. The current PR-head Python run 1349 also passed. Do not report the old diagnostic run as green.

## Current implementation facts

- GTK startup now composes the loopback-only BridgeSupervisor through `python/src/emwat_linux/deployment.py`; this supersedes older README/status wording that said the supervisor was not injected. Live Almas persistence is still not accepted.
- WordConfig external `paramId` binding preserves WordConfig order, repeated references, missing versus present-empty values, MIME/encoding metadata, and raw `separator` / `concater` / `concator` spellings. Payloads remain opaque and redacted from repr/log output.
- `signData` is stored at `TWordViwer+0xF4`, matched against caption key `signData` in `GetCaptionItemFont`, then passed toward `EmbedTextToImage` with caption-item metadata. This closes the consumer path, not the payload decoder or output parity.
- `THidePrintingThread.Execute` is a file-existence completion gate. Its stale-output deletion, timed polling, optional OS-version-specific ShellExecute fallback and final FileExists success predicate are distinct from Word's spool-queue disappearance and `JobFinishes.GAM` sentinel.
- GDI+ import evidence confirms LZW compression (EncoderCompression value 2) and multipage TIFF (EncoderSaveFlag value 18). Exact TGPImage interface slot mapping to Save / SaveAdd / final flush is still open.
- XMLRTL wrappers `0x0044B498`, `0x0044B488`, and `0x0044B4C0` map to HasAttribute, GetAttribute, and SetAttribute. The scanner numeric getters are mapped; ForceSinglePageFiles default and complete root/output schema remain open.

## New parallel analysis lane

A read-only workflow, `.github/workflows/emwat-parallel-closure-next.yml`, is being added to collect independent artifacts for:

1. XMLRTL helper bodies, callers and pointer references.
2. SignData caption parsing/rendering helpers and caption XML attribute strings.
3. Print worker helper bodies/callers and the file-wait / TIFF hand-off.

This workflow is static analysis only. Its output must be inspected and cross-checked before any behavior is implemented. It does not run the Windows binary.

## Remaining acceptance gates

1. A sanitized non-empty Windows `signData` + matching WordConfig + `letterImages` fixture and a byte-level output comparison.
2. Exact GDI+ Save / SaveAdd / finalization slot mapping and TIFF output-path producer/consumer.
3. Complete XMLRTL root/output schema and ForceSinglePageFiles default.
4. Host-side initialization of `OpenAsFree` and exact Word document close/connection-point ownership.
5. Live Almas → Writer → Save/close → HTTP response → Almas persistence, followed by reopening the saved document and checking a unique marker.
6. Real GAM printer and physical scanner acceptance; ADF Duplex remains unsupported/unaccepted.

## Documentation reconciliation

Older historical entries are retained as history, but current status must be read from this checkpoint and the latest handoff. In particular:
- GTK startup injection is implemented on this PR branch; live Almas acceptance is not.
- The previous Python CI stall is resolved and the latest Python/GTK/Debian checks on the PR head are green.
- No signData decoding, TIFF/GDI+ parity, real printer/scanner acceptance, or release readiness is claimed.
