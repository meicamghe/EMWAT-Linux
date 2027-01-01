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


## Exact PR-head helper/measurement rerun — 2026-12-29 (head 80785a2c)

The expanded StrToAlign/Range-bound workflow completed successfully on PR head `80785a2c970850d0d2ab42dd515439dca68826f2` (run `52455478230`, artifact `18116063408`). In addition to the complete `StrToAlign` and `ProcessWords` bodies, the artifact now includes a targeted trace of helper `0x00445B70`, its direct callers, and its subordinate helper `0x0043E210`.

### New bounded observations

- `0x00445B70` is a real procedure, not a thunk. It saves EAX as its receiver and EDX as an input reference, passes that input through the RTL string helper thunk at `0x00401420`, calls `0x0043E210` to obtain/use an interface-like object, then dispatches through the returned object's VMT displacement `+0x2CC`.
- `0x0043E210` checks receiver offset `+0x124`; when it is zero, it invokes receiver VMT displacement `+0x50`, then calls the RTL helper thunk at `0x00401428` with that stored value. The actual targets behind the RTL helper thunks are not file-backed in this image, so their runtime semantics are not assigned here.
- The direct-call scan finds four callsites for `0x00445B70`: two in `GetCaptionItemFont` (`0x004C21A1`, `0x004C21D5`) and two in `ProcessWords` (`0x004C4E11`, `0x004C4E4C`).
- At the first `ProcessWords` call, the caller invokes the returned interface's VMT displacement `+0x80`; the resulting integer is loaded with `FILD`, divided by the routine's stack argument at `[EBP+8]`, and stored as a single-precision scale value at `[EBP-8]`.
- The second `ProcessWords` call repeats the helper/interface dispatch with an additional literal argument `2`; its integer result is placed into a Variant-shaped local before the routine proceeds to ImageEn bitmap creation and caption rendering.

### Interpretation boundary

This establishes an additional native pre-render measurement/scale preparation stage and gives concrete receiver offsets and virtual dispatch sites for further ABI resolution. It does **not** identify the semantic name of the `+0x2CC` or `+0x80` methods, prove that the measured value is specifically text width/height, or resolve the underlying font metrics API. Do not implement a guessed Linux equivalent from these offsets alone.

The already-confirmed downstream sequence remains: ImageEn loads the accepted staged signData path, the attached bitmap canvas measures/draws caption text, DPI is assigned, and JPEG output is requested. The Linux rasterizer still needs a measured reference fixture and verified shaping/measurement/placement behavior. No signer identity or Writer anchor mapping is established by this helper trace.
