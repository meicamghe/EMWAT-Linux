# WordXP COM helper bounded inventory — 2026-12-31

Run: `52945419302`; job: `163921683036`; completed successfully on PR #81 head `64d390d0e4465a9851bd256649a55bbcdeffc58c`.
Artifact metadata: `18320649442`. Payload was not downloaded or inspected.

## Observed bounded inventory

- Indirect-slot callsites: 293.
- Candidate VMTs: 500.
- Interface entries: 168.
- RTTI hits: 128.
- Module-wide slot callsites in the selected range: 27.
- Numerous candidate helper bodies each have one matching TD32 procedure; many selected candidate addresses have zero bounded direct callers.

The workflow explicitly preserves raw bytes as authoritative. Decoded strings and GUIDs are candidate interpretations only. These counts do not establish which helper is invoked by the live signature path, argument values, COM interface identity, or per-entry image ordering.

## Consequence for signature investigation

This trace does not close the same-document `signData` segment → Word InlineShape → Writer graphic anchor join. Do not infer semantic use from candidate counts. Keep `letterImages` separate from `signData`, and keep production Writer graphic mutation fail-closed until exact occurrence/anchor identity is proven with a privacy-safe fixture.

No artifact payload, raw document body, or image bytes were inspected.