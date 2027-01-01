# Word Range AddPicture OleVariant placeholder helper — 2026-12-28

## Source evidence

- GitHub Actions run: 52233534266 (run #93), completed successfully.
- Artifact: 18025257308, `emwat-signature-strtoalign-range-trace`.
- Source HEAD: `370690607e2d161f5602689a5cd5b00f4f428d7a`.
- Trace files: `helper-00403550.md`, `helper-callers-00403550.md`, and `GetXmlFieldInfo-procedure.md`.

## Exact helper identity

The helper at `0x00403550` is a one-instruction import thunk:

```asm
00403550  jmp dword ptr [0x0062F380]
```

The package-import crosswalk resolves IAT `0x0062F380` to:

`rtl230.bpl!@System@Variants@EmptyParam$qqrv`

Therefore calls to `0x00403550` initialize an OleVariant as Delphi `EmptyParam`. This is an exact import identity, not an inference from the destination stack slot.

## Confirmed AddPicture argument preparation

At the confirmed `GetXmlFieldInfo` callsite:

- `0x004BECF6`: initialize `[EBP-0x518]` using EmptyParam.
- `0x004BED08`: initialize `[EBP-0x528]` using EmptyParam.
- `0x004BED1A`: initialize `[EBP-0x538]` using EmptyParam.
- `0x004BED26–0x004BED36`: retrieve the selected TStringList path into `[EBP-0x540]`.
- `0x004BED36–0x004BED42`: convert that path to WideString `[EBP-0x53C]`.
- `0x004BED60`: call `Range.Get_InlineShapes`.
- `0x004BED74`: call `InlineShapes.AddPicture` with FileName and the three initialized EmptyParam OleVariants, plus the hidden InlineShape result output.

This closes the optional-argument contract for the one receiver-proven AddPicture callsite. It does not resolve the receiver IID at the earlier Paragraphs-rooted `0x004BE6C7` callsite; that path remains unclassified.

## Scope and limits

- No claim is made that the earlier `0x004BE6C7` call is AddPicture.
- No per-segment-to-Word-InlineShape-to-Writer-anchor mapping is established by this helper result.
- Production Writer graphic mutation remains disabled.
- No signer identity is inferred from image order, segment order, payload size, index, or technical marker suffix.
