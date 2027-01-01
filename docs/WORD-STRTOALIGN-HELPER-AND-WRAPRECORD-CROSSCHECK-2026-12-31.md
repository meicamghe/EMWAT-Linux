# StrToAlign / ProcessWords helper and WrapRecord cross-check — 2026-12-31

Run: `52945419371`; job: `163921683389`; successful completion on PR #81 head `64d390d0e4465a9851bd256649a55bbcdeffc58c`.
Artifact metadata only: `18322460370`, 806,974 bytes, SHA-256 `7ca73b1ba3ac11c8a3beae558d7ac43b281bee34f86058a8e204d60f9680982c`. The payload was not downloaded or inspected.

## Bounded trace additions

- ProcessWords helper targets were traced with bounded caller inventories. The selected helper addresses have varying direct-reference counts; those counts alone do not assign semantic names or prove runtime use on a particular SignData input.
- The text-measure helper reference scan returned zero matches; the text-extent helper reference scan returned one match.
- StrToAlign pointer-reference scan returned zero matches in the bounded PE scan.
- Type-info pointer-reference scans returned: StrToAlign dynarray 7; TCaptionItem dynarray 10; FieldsList dynarray 4; ImgFieldsList dynarray 4.
- TCaptionItem static type-table and debug type-table pointer scans returned zero.
- WordXP Range/TextFrame slot inventory: 85 callsites in the selected range.
- WrapRecord producer at `0x004C468C`: one matching TD32 procedure and one direct caller in the bounded scan.
- Character-class helper target `0x00403220`: zero matching TD32 procedure signatures, three bounded direct callsites, and a PE target boundary record.
- WrapText dynarray type-info pointer-reference scans: `0x004B0B00` = 7, `0x004B0C10` = 4, `0x004B0C48` = 5.

## Interpretation limits

This closes the planned static inventory stage for this run, not the renderer's complete semantic contract. It does not prove final line breaks, bidi shaping, glyph order, output pixel parity, or how a real Almas signature image is attached in Writer. The existing evidence that native WrapText callsites pass a 16-bit code unit to a byte-width CharInSet helper remains a caller/callee-width mismatch finding; the zero TD32 signature match does not overturn the RTL import identification. Type-info pointer counts are not record-layout or runtime dataflow proof.

No artifact payload, raw document body, or image bytes were inspected. No production rasterizer or Writer mutation behavior changed.
