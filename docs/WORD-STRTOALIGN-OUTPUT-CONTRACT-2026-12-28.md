# StrToAlign output contract — 2026-12-28

## Scope and evidence

This note records the successful exact-head trace from workflow run `52267244328`, artifact `18039680442`, analyzed against source head `34f2ef772e374665d12fdc808ba0d9904d71af6b`.

Primary evidence files in the artifact:
- `StrToAlign-procedure.md`
- `GetCaptionItemFont-procedure.md`
- `GetCaptionItemFont-StrToAlign-callsite.md`
- `TCaptionItem-field-refs.md`
- `TCaptionItem-record-typeinfo-raw.md`

## Confirmed call contract

`GetCaptionItemFont` calls `StrToAlign` at `0x004C2156` after locating a matching `signText` XML child:

- EAX is the current viewer instance (saved by StrToAlign as its viewer receiver).
- EDX is the matched `signText` XML-child index (saved as the field/config index).
- ECX is the current accepted staged-path index (saved from CL).
- The caller also passes an output dynamic-array location on the stack. The returned array is then supplied to `ProcessWords` at `0x004C2259`, together with the current staged path.

These are two independent indices. Neither is a signer identity, Word Field ordinal, Writer field ordinal, or graphic identity.

## What StrToAlign actually builds

The procedure spans `0x004C2EFC–0x004C436B` (5,232 bytes; all bytes decoded in the artifact). Its body traverses XML-backed caption/config collections and writes records into the caller-provided dynamic array. The record stride is `0x20` bytes. The field writes corroborate the TCaptionItem record layout already recovered from RTTI:

| Record offset | Stored value |
|---|---|
| `+0x00` | RTL font name |
| `+0x04` | LTR font name |
| `+0x08` | RTL font style |
| `+0x0C` | LTR font style |
| `+0x10` | RTL font size |
| `+0x14` | LTR font size |
| `+0x18` | horizontal alignment byte |
| `+0x19` | vertical alignment byte |
| `+0x1C` | caption text string |

Representative direct writes:
- Alignment bytes: `0x004C334B–0x004C3380` and `0x004C3A84` / `0x004C3B31`.
- Font-size fields: `0x004C35CE`, `0x004C3629`, `0x004C394C`, `0x004C39D7`.
- Caption text: `0x004C3C0E–0x004C3C40`.
- The procedure keeps a record-slot counter and an XML-child counter in separate locals (`[EBP-0x0C]` and `[EBP-0x0B]`). They are advanced at the loop tail, but this trace alone does not establish a general compacting rule or a stable ordinal relationship to Word/Writer fields. Do not use either counter as signer or graphic identity.

The caller consumes the resulting caption array in `ProcessWords`; that routine performs the subsequent bitmap/caption rendering work.

## Explicit non-findings

- `StrToAlign` is not a Word `Document.Range` or `Range` constructor. Its traced body is building caption metadata records; no Word Range interface dispatch is established in this procedure.
- The accepted staged-path index and matched `signText` XML-child index are not interchangeable. The internal record-slot and XML-child counters are local iteration state, not Word/Writer ordinals.
- This trace does not establish a payload-segment-to-Word-Range-to-Writer-graphic mapping.
- It does not establish signer identity.
- It does not authorize production Writer graphic mutation.

## Remaining range/anchor work

The caller's range-related path remains separate from the caption-array builder. The source of the second native `Document.Range(Start, End)` bound, the runtime semantics of the resulting range, and the same-document Word InlineShape-to-Writer graphic anchor crosswalk still require evidence. Preserve the existing fail-closed behavior until those are measured from a paired fixture.

No runtime code, production image mutation, package, offline installer, or release is changed by this documentation-only trace note.


## Exact PR-head rerun — 2026-12-29

The StrToAlign/Range-bound workflow completed successfully on PR source head
`25120ba19acb018cfd56f8ebcee3bb0b763d3b3e`:

- Workflow run: `52452583027`.
- Artifact: `18116651966` (`emwat-signature-strtoalign-range-trace`).
- The artifact decodes the complete `StrToAlign` body, 5,232/5,232 bytes, and re-emits the `GetCaptionItemFont` callsite and `GetXmlFieldInfo` range/picture body.
- The record RTTI again exposes `TCaptionItem` as a 0x20-byte record with the names and offsets listed above. The string helper `0x00401240` resolves to `rtl230.bpl!@System@@UStrAsg`; `0x00401350` resolves to `rtl230.bpl!@System@@UStrFromWStr`. The `0x00401348` target remains outside the file-backed PE mapping and is not assigned a semantic name here.
- The current artifact retains the mutually exclusive AddPicture branches: the existing-Range path at `0x004BE6C7` and the fallback Document.Range path at `0x004BE8E0`, followed by the separate insertion call at `0x004BED74`. The branch guard and the fallback bound calculation remain as previously documented; the first branch's Range producer and runtime Range normalization remain unresolved.

This is an exact-head static trace confirmation, not a runtime Word capture. It does not resolve the path-list item to signer identity or to a Writer graphic anchor, and it does not justify enabling production Writer mutation.
