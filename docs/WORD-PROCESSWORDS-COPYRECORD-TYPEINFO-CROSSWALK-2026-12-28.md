# ProcessWords CopyRecord helper crosswalk — 2026-12-28

## Source evidence

- Workflow: EMWAT signData StrToAlign and Word Range-bound trace, run 52230800007.
- Artifact: emwat-signature-strtoalign-range-trace, artifact 18024376239.
- Source commit: 8f2e79ec635341b05598d1b35e86e7f7f4d47514.
- Job completed successfully, including helper and caller traces.

## Exact helper identity

The helper at `0x004013D0` is a one-instruction thunk:

```asm
004013D0  jmp dword ptr [0x0062EC70]
```

The package-import crosswalk identifies IAT `0x0062EC70` as:

`rtl230.bpl!@System@@CopyRecord$qqrv`

Therefore `0x004013D0` is Delphi RTL `System.CopyRecord`, not a bespoke EMWAT array-index or pointer helper. The trace also shows the adjacent RTL thunks for DynArrayLength/High and related helpers; their adjacency does not change this identity.

## ProcessWords callsites

Three calls in `ProcessWords` use this helper:

| Call VA | EAX before call | EDX before call | ECX before call | Evidence |
|---|---|---|---|---|
| `0x004C5016` | destination address in the 32-byte-stride array | source address in the same array, at a different computed index | type-info pointer `[0x004B08AC]` | record-copy operation within the 32-byte layout array |
| `0x004C5064` | array element address | same computed array element address | type-info pointer `[0x004B08AC]` | same-record CopyRecord call; do not infer a semantic move from it |
| `0x004C5278` | destination address in the 12-byte-stride array | address of local record `[EBP-0xC0]` | type-info pointer `[0x004B0C80]` | copies a local record into the 12-byte-stride working array |

The caller trace shows the 32-byte array address calculation as `base + index*0x20` (implemented as index*4 then *8). The third call uses `base + index*0x0C`. This is independent confirmation of two different record types/layouts handled by CopyRecord.

## What this establishes

- `0x004013D0` has an exact RTL identity: `System.CopyRecord`.
- The first two calls operate on records in the 32-byte-stride ProcessWords array.
- The third call copies a local record into a 12-byte-stride array.
- Managed-record copying is delegated to the Delphi RTL helper; the call is not a custom image operation.

## What remains unresolved

- The symbolic type names and complete field declarations behind type-info pointers `0x004B08AC` and `0x004B0C80` are not decoded by this helper trace alone.
- The business meaning of the 32-byte record's strings, scalar values, and byte flags remains unproven.
- The helper identity does not establish signer identity, signature-to-field association, or Writer graphic-anchor mapping.
- No production Writer graphic mutation is enabled by this finding.

## Next proof step

Resolve both type-info structures from their exact data addresses, including managed-field tables and record sizes, then compare those declarations with the observed `StrToAlign` construction and `ProcessWords` consumption. Keep the two record types separate; do not transfer the 32-byte field semantics to the 12-byte working record.
