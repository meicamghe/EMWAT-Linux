# WordXP Range overload and GetXmlFieldInfo slot +0x2C8 reconciliation — 2026-12-29

## Provenance

- PR #81 exact source head: `b77cc9f00c4afd93ec2edf822cc3c96d20f0a80f`.
- Workflow: `EMWAT WordXP document dispatch trace`, run `52601302692`.
- Job: `162767619952`, completed successfully.
- Artifact: `18179525828`, `emwat-wordxp-dispatch-trace`.
- Artifact SHA-256: `7209c90a1fda5c5f5d579f72c3229a416e8678f9fd9e6600f2c24aba14bfb6b3`.

This is static wrapper/dispatch evidence only. No document payloads or signature images were captured.

## TWordDocument.Range overload wrappers

The TD32 symbol table identifies two overloads:

- `0x00431454`: `Wordxp.TWordDocument.Range(OleVariant)`, procedure range `0x00431454–0x004314CF`.
- `0x004314D0`: `Wordxp.TWordDocument.Range(OleVariant, OleVariant)`, procedure range `0x004314D0–0x0043154F`.

Both wrappers prepare/copy their OleVariant argument(s), obtain the underlying document interface through the `TWordDocument` wrapper, and dispatch through interface VMT displacement `+0x2C8`.

For the two-argument overload at `0x004314D0`, EDX and ECX are preserved into local argument storage before the indirect call. This establishes that the Delphi wrapper exposes a two-OleVariant Range overload and forwards both arguments through the same interface slot. It does **not** by itself establish the runtime meaning, units, inclusivity, or exact Word COM target of the two arguments.

The one-argument and two-argument overloads share the same displacement. A slot displacement alone is not a method identity.

## Important collision inside GetXmlFieldInfo

The same artifact's batched slot scan finds a call at `0x004BE8E0`, inside `TWordViwer.GetXmlFieldInfo`:

```asm
004BE8D6  lea      eax, [ebp - 0x28]
004BE8D9  push     eax
004BE8DA  mov      eax, dword ptr [ebp - 4]
004BE8DD  push     eax
004BE8DE  mov      eax, dword ptr [eax]
004BE8E0  call     dword ptr [eax + 0x2c8]
```

This is a distinct call site whose receiver is the local interface at `[EBP-4]` in `GetXmlFieldInfo`. It must not be relabelled as the `TWordDocument.Range` wrapper merely because the displacement is also `+0x2C8`. The current artifact does not establish that the receiver is the Word document interface or that this call constructs the Range used by `InlineShapes.AddPicture`.

The artifact's direct-call scan reports no direct call references to wrapper entrypoints `0x00431454` or `0x004314D0`. That is a non-finding limited to direct immediate CALL references in TD32-bounded procedures; indirect dispatch or unbounded call paths are not excluded.

## Consequence for the signature image investigation

This narrows the wrapper ABI but does not close the missing native-to-Writer mapping:

1. The WordXP wrapper layer has a two-OleVariant `TWordDocument.Range` overload.
2. The `GetXmlFieldInfo` `+0x2C8` call is not yet proven to be that wrapper or that Range constructor.
3. The actual runtime values passed as Range bounds, their source fields, and Word's resulting InlineShape occurrence remain unverified.
4. A same-document fixture is still required to correlate Word Field.Code/Field.Result bounds, actual Range arguments, InlineShape identity/anchor, and the imported Writer graphic anchor.

Do not infer Range semantics from the shared VMT displacement. Keep production graphic mutation fail-closed. No renderer, decoder, or production adapter behavior was changed. PR #81 remains Draft/open; no merge, package, installer, or release was performed.


## Superseding receiver-identity correction — 2026-12-29

The provisional statement above that the `GetXmlFieldInfo` receiver at `[EBP-0x04]` was not yet proven to be the Word document interface is superseded by the later full call-frame reconciliation recorded in `WORDXP-RANGE-2C8-RECEIVER-BOUNDARY-TRACE-2026-12-29.md` and `WORD-GETXMLFIELDINFO-RANGE-RECEIVER-CALLFRAME-2026-12-27.md`.

The `GetXmlFieldInfo` prologue stores EDX at `[EBP-0x04]`; at `0x004BE8E0` that exact receiver is dispatched through `_Document` slot `+0x2C8`. The same receiver is used for `_Document.Protect` elsewhere in the procedure, and the `TWordDocument.Range` wrappers dispatch the underlying `_Document` interface through the same slot. Thus the `0x004BE8E0` call is a `_Document.Range` call. The old uncertainty about whether this receiver was an unrelated interface is withdrawn.

This does not resolve the second Range-bound value: the separate `[EBP+0x1C]` XML-interface path remains distinct from the `Field.Result.End + 1` Start-bound source. Nor does it establish Word's runtime normalization of the resulting range or the final Word InlineShape-to-Writer graphic occurrence join. The Windows diagnostic remains necessary for runtime Range behavior.


## Superseding correction — numeric Range-bound source withdrawn (2026-12-30)

The earlier sentence in this note that describes the first Range bound as `Field.Result.End + 1` is withdrawn. The later exact procedure crosswalk records the nested path:

```text
_Document.Paragraphs
  → Paragraphs.Get_TabStops
  → TabStops.Get_Parent
  → Paragraph.Get_Range
  → unresolved Range/interface calls
```

The remaining `+0x28`, `+0x88`, and `+0x28` calls have not been identified sufficiently to name the scalar at `[EBP-0x60]`. The prior `Field.Get_Result → Range.Get_End` interpretation of the `[EBP-0x08]` call is not retained as final evidence because it conflicts with the later receiver crosswalk and requires fresh exact-head caller/receiver reconciliation.

The direct call at `0x004BE8E0` remains a `_Document.Range` dispatch through slot `+0x2C8`; the two integer OleVariants are derived from `n+1` and `n-0x2A`. Formal Start/End order and the effective Word insertion position remain unresolved. Do not use the former `Field.Result.End` attribution to build a Writer anchor mapping or change production behavior.
