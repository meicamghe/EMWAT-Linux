# TWordViwer class metadata and constructor-call reconciliation — 2026-12-29

## Evidence provenance

- Repository: `meicamghe/EMWAT-Linux`
- PR: #81, branch `fix/signature-sign-data-path-contract-20261219`
- Workflow: `EMWAT TWordViewer VMT slot trace`, run `52583379621`, conclusion `success`.
- Artifact: `18170677681`, `emwat-twordviewer-vmt-slot-trace`.
- The workflow checked out the PR merge ref `b2fce75afe7973ae5518965a1ccdf41894c3233b`, which merges PR head `571bbe50d236e85f3cf41315f99626a78375fefa` with base `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`. Treat this as merge-ref trace evidence, not a workflow run on the branch-head SHA alone.

## Concrete class metadata

The inspection at `0x004B10A4` yields a coherent class metadata candidate:

- Self pointer: `0x004B10A4`.
- Class-name shortstring: `TWordViwer`.
- Instance size: `0x11C`.
- Parent VMT pointer: `0x0062EEA4`.
- The field table contains the named member `SignData`; the prior field-layout crosswalk places it at instance offset `+0xF4`.

This supports using `0x004B10A4` as the concrete TWordViwer class metadata/VMT candidate for the bounded layout crosswalk. It does not resolve its parent class: inspection of `0x0062EEA4` yields implausible raw metadata values and is not accepted as a verified parent VMT.

## Constructor call-site reconciliation

The class method-table bytes associate the published `Create` entry with target `0x004D0D24`. The TD32 procedure label at that address is `@Wordviewer@TWordViwer@$bdtr$qqrv`, which conflicts with the published method-table name. The machine-code call shape and body must therefore take precedence over the mangled label:

- `LoadDocument` calls `0x004D0D24` at `0x004B78E9`, after loading `DL=1` and class reference `[0x004B104C]` into EAX.
- The body at `0x004D0D24` tests DL and, when nonzero, reserves the allocation frame and calls the runtime allocation helper before saving the returned instance pointer. It then initializes instance members, including configuration flags and multiple object/list members.
- Consequently, this call is consistent with the class allocation/constructor path despite the contradictory TD32 `$bdtr` label. Do not identify it as a destructor solely from that label.
- A separate routine at `0x004D08B4` has the TD32 label `$bctr` and is directly called from `ShowRecAndCcOptionForm` at `0x004D1B63`. Its body receives an existing instance in EAX and initializes/refreshes members; it is not the allocation call made by `LoadDocument`.

The two addresses are distinct lifecycle paths and must not be conflated when reasoning about the LoadDocument viewer instance.

## Unresolved VMT slot and implementation boundary

The concrete class metadata candidate still reports slot `+0x38 = 0x0F7C0000`. That target is outside the file-backed PE image and has no TD32 procedure range. The candidate parent metadata at `0x0062EEA4` and the attempted rebased candidate remain invalid/unverified. This trace therefore does **not** resolve the `+0x38` interface dispatches used by `GetXmlFieldInfo` / `WordAppDocumentBeforeClose`.

No receiver type or method name is assigned to those dispatches. The established `signData → TWordViwer.SignData (+0xF4)` ingress remains valid, but this VMT result does not close the segment → rasterized JPEG → Word InlineShape → Writer graphic occurrence mapping.

No production code was changed. No package, installer, Release, or merge was performed.
