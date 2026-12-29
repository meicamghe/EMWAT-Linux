# ProcessWords wrap-record and line-metric boundary — 2026-12-29

## Provenance

- PR: #81, branch `fix/signature-sign-data-path-contract-20261219`
- Source head analyzed: `605626b2f1874d5465027f30a9f9e7aff7629b53`
- ImageEnIO/helper trace: run `52456180985`, artifact `18117461992`
- StrToAlign/Range-bound trace: run `52456181001`, artifact `18117691652`
- These are static PE/TD32 and call-boundary analyses, not a Linux rendering test.

## Newly bounded native layout evidence

The helper artifact includes a TD32 field-reference report for `TWrapRecord`:

- `LineCount`: procedure `0x004D2948–0x004D2E77` (size `0x530`).
- `reset`: `0x004D2E78–0x004D2E84`; it reads the dynamic-array field at record offset `+0x08` and passes it to the RTL dynamic-array cleanup helper.
- `TotalHieght` (native symbol spelling): `0x004D2E88–0x004D2EB0`; it initializes the 32-bit field at `+0x00` and initializes dynamic-array fields at `+0x04` and `+0x08` through RTL array helpers.
- The report shows a compact record with at least three fields at offsets `0x00`, `0x04`, and `0x08`. It does not provide a complete source-level type declaration or semantic element types for the dynamic arrays.

The native `ProcessWords` procedure calls helper `0x004D2EB4` six times while accumulating three separate 16-bit local totals:

- `0x004C529C` → adds AX to local `[EBP-0x3E]`
- `0x004C52B4` → adds AX to local `[EBP-0x40]`
- `0x004C52CC` → adds AX to local `[EBP-0x42]`
- `0x004C560B` → adds AX to local `[EBP-0x44]`
- `0x004C5622` → adds AX to local `[EBP-0x46]`
- `0x004C5639` → subtracts AX from local `[EBP-0x42]`

At each call, EAX is formed from a base pointer in `[EBP-0x18]` plus a three-word-stride index (`index * 12`). The helper body at `0x004D2EB4` calls `TWrapRecord.reset` and then multiplies the returned EAX value by the 32-bit value at the record's offset `+0x00`. The current evidence does not establish a safe semantic name for the helper's return value or for the three accumulator locals.

## Relationship to rasterization

This is additional evidence that native caption placement uses structured per-line/per-wrap records and multiple accumulated measurements, rather than only a single flat text-width calculation. The ProcessWords call boundary separately establishes use of:

- `TCanvas.TextWidth` and `TCanvas.TextHeight` for caption fragments;
- a Canvas virtual dispatch at `0x004C559F` with X/Y-like integer arguments and a UnicodeString argument (the TextOut-signature crosswalk is recorded in the existing rasterization note);
- the native ImageEnIO JPEG save stage.

Together these constrain the Linux parity implementation: it must reproduce the native line/wrap layout and its intermediate measurements, not merely draw each caption string at an arbitrary position.

## Explicit limits

- The field scan does not recover the complete `TWrapRecord` declaration or dynamic-array element types.
- `0x004D2EB4` is not assigned a semantic method name beyond its exact instructions and call contract.
- The three accumulator locals are not renamed to width, height, ascent, descent, or alignment metrics without further proof.
- This trace does not establish pixel-identical raster output, font substitution behavior, DPI parity, or a signer-to-Writer-graphic association.
- No production code was changed. Writer graphic mutation remains fail-closed. No package, installer, or Release was built.

## Next bounded targets

1. Recover the complete `TWrapRecord` RTTI/type record and dynamic-array element type information.
2. Trace the producer of the record array passed to `0x004D2EB4`, including initialization and writes to offsets `+0x00/+0x04/+0x08`.
3. Reconcile each accumulator local in `ProcessWords` with its exact branch/coordinate role, without naming it from use alone.
4. Only after the native layout is understood, implement and fixture-test an equivalent Linux line-wrap/raster stage.


## Newly reviewed line-wrap producer: `0x004C49EC`

The same helper artifact contains the complete disassembly for `0x004C49EC`, which is called from `ProcessWords` at `0x004C5259`. Its call frame and body establish a concrete line-wrap construction stage:

1. It copies eight 32-bit words (32 bytes) from the caller-supplied record into a local working record, retains the caller's width limit, and initializes a caller-owned `TWrapRecord` via `TotalHieght`.
2. It calls `0x004C468C` with the working record and output wrap record. That helper builds/revises nested dynamic arrays and performs string-token comparisons; exact character/token semantics are not assigned here.
3. It iterates the resulting source line/fragment arrays. For each fragment it selects caption font state through `0x004C2B20`, applies the font to the Canvas through the exact `TCanvas.SetFont` import, then measures the fragment with exact `TCustomCanvas.TextWidth` and `TextHeight` imports.
4. It accumulates fragment widths. When a line's accumulated width exceeds the caller's width limit, it raises the native width-overflow exception path. When the cumulative line width reaches the limit, it marks a break in the output line record, extends the per-line fragment arrays, and continues building the next line.
5. For each fragment, it also accumulates height using the measured TextHeight and a separate helper call `0x004035D0`; the semantic meaning of that helper is not named here. The accumulated result is written back through the TWrapRecord base pointer.
6. The output record stores per-line/per-fragment structures; the following `ProcessWords` code consumes these arrays to calculate placement and invoke the Canvas text-drawing dispatch.

This narrows the raster parity requirements: line construction is a distinct preprocessing stage, includes token-level splitting, font selection per fragment, TextWidth/TextHeight measurements, width-limit checks, and per-line array output. A Linux implementation that merely wraps on Unicode whitespace or draws each XML caption as one string would not yet be equivalent.

### Boundaries

- The exact delimiter/token rules in `0x004C468C` are not named from the observed string-comparison calls alone.
- `0x004035D0` remains semantically unresolved.
- The eight copied dwords are a 32-byte working record, but this trace does not supply a complete source-level type declaration for it.
- This is not a pixel-parity test and does not resolve Writer anchor association or signer identity.


## Caption font selection used by the wrap pass: `0x004C2B20`

The exact helper body at `0x004C2B20` is included in artifact `18117461992`. Its call from `0x004C468C` receives the 32-byte caption-item working record, direction value, and scale factor. The body:

- constructs a VCL `TFont`;
- chooses the LTR or RTL font-name/style/size triplet according to a branch that explicitly compares the helper's direction argument with value `2`; this conflicts with the separately recovered `TDirection` RTTI mapping (RTL=1, LTR=2), so the semantic mapping at this helper call boundary is unresolved;
- applies the chosen font name and size to the TFont object;
- applies the configured style flags through the TFont style helper calls;
- uses a Tahoma fallback when the selected font name is empty;
- uses a default size of 8 when the selected size is zero;
- scales the selected integer font size by the caller-supplied floating-point factor and converts it back to an integer before assigning it.

This is the native font-selection path used before the wrapping helper measures caption fragments, not merely metadata parsing. The RTL/LTR source triplets correspond to the `TCaptionItem` fields documented in the existing RTTI crosswalk. The helper does not establish that the requested font is installed or that Linux has a metrically equivalent font; fallback/substitution and Windows/Linux metric parity remain separate test requirements.


## Direction-ordinal discrepancy — implementation remains gated (2026-12-29)

The helper-level branch described above compares its direction argument with numeric value `2` before selecting the RTL triplet. Separately, the RTTI record for `TDirection` at `0x004B09B8` names ordinal 1 `dRTL` and ordinal 2 `dLTR`, and the Linux resolver currently follows that RTTI mapping. These observations are inconsistent if the helper argument is the same `TDirection` value. The call artifact establishes that a direction-like argument is supplied, but the caller-side conversion/hidden-argument ABI has not been reconciled well enough to prove that the value reaching `0x004C2B20` is the raw enum ordinal. Therefore do not flip the production resolver to value 2 and do not claim direction parity. Keep the RTTI-based mapping as the current explicit contract, mark this helper path as unresolved, and add a focused native caller/argument trace or runtime fixture before changing behavior.


## Exact GetCaptionItems caller byte — direction contract narrowed (2026-12-29)

The direct-caller scan for `GetCaptionItems` (TD32 procedure `0x004C2B20–0x004C2DDF`, artifact `18122115888`) reports two callers: `ResizeBitmapCanvas` at `0x004C4AED` and `ProcessWords` at `0x004C54B9`. The latter callsite gives a more precise data-flow boundary:

- `ProcessWords` loads a byte with `movzx ecx, byte ptr [edx + eax*8]` at `0x004C54A6`;
- it passes that byte in ECX, a pointer to the 32-byte caption-item record in EDX, and the viewer instance in EAX to `GetCaptionItems` at `0x004C54B9`;
- inside `GetCaptionItems`, the first action saves ECX's low byte and the branch at `0x004C2B85` compares it with numeric value `2`; the two branches select different name/style/size triplets from the supplied caption-item record.

This proves that the selector originates in the first byte of an eight-byte fragment entry in the line/fragment structure consumed by `ProcessWords`. It does **not** yet prove that the byte is the raw `TDirection` enum, nor identify the owning record's field name. The `ResizeBitmapCanvas` caller independently passes a byte from another eight-byte-stride record at `0x004C4AE0`, consistent with a shared fragment/entry selector but not sufficient to name it.

The producer `0x004C468C` is called by the wrap-construction helper `0x004C49EC`; the new CI trace captures that producer so its writes to the fragment records can be checked against this exact consumer boundary. Until that producer trace or a runtime fixture maps the byte, keep the current RTTI-based `TDirection` resolver unchanged and do not claim that its ordinal contract matches this per-fragment selector.


## WrapText producer trace — per-fragment selector source narrowed (2026-12-29)

The new exact-head producer trace is run `52470527233`, artifact `18123617748`. It traces `WrapText` at `0x004C468C–0x004C49EB`; the direct TD32 caller scan finds `ResizeBitmapCanvas` at `0x004C4A34`.

The producer writes the first byte of eight-byte-stride fragment entries:

- `0x004C47D6`: initializes the current fragment selector byte to `1`;
- `0x004C4816`: writes `2` for the first fragment in the current line;
- `0x004C4882`: writes `2` for a subsequent fragment created at the observed word-splitting branch.

The `ProcessWords` consumer at `0x004C54A6` reads that first byte from the same eight-byte-stride fragment-record shape and passes it in ECX to `GetCaptionItems` at `0x004C54B9`. `GetCaptionItems` compares the byte with `2` at `0x004C2B85` before selecting one of the two font triplets.

This narrows the earlier ordinal discrepancy: the byte compared with `2` is supplied from per-fragment wrap-record metadata and is **not proven to be the raw `TDirection` RTTI ordinal**. The producer's observed writes of `1` and `2` are consistent with a fragment/line selector, but the exact semantic names for those values and the complete propagation of the caller's `TDirection` into the wrap producer remain unresolved.

Accordingly:

- retain the RTTI fact `dUknown=0, dRTL=1, dLTR=2`;
- do not equate the `GetCaptionItems` selector byte with `TDirection`;
- do not change the existing RTL/LTR resolver based on the `cmp selector, 2` branch alone;
- do not claim full native font-triplet parity until the semantic link between `TDirection`, `WrapText`, and the per-fragment selector is proven.

This supersedes the earlier wording that treated the `GetCaptionItems` comparison with `2` as a direct conflict with the raw `TDirection` enum. It does not close font selection parity.


## Exact PR-head line-height helper resolution — 2026-12-29

- Successful exact-branch StrToAlign/Range workflow: run `52583789356`, artifact `18172290819`, analyzed against branch head `6983e6a2ef2abe0a85d498e2968fe695c2fba04d`.
- The previously unresolved helper at `0x004035D0` is an import thunk through IAT `0x0062F434` to `rtl230.bpl!@System@Math@Max$qqrxixi`: Delphi `System.Math.Max(Integer, Integer)`.
- In the `ResizeBitmapCanvas`/wrap-record producer at `0x004C49EC`, the callsite `0x004C4B29–0x004C4B3A` first obtains `TCustomCanvas.TextHeight(UnicodeString)` through `0x0040455C`, places that measured height in EDX, loads the current `TWrapRecord.LineHeight` from `[EBX]` into EAX, calls `0x004035D0`, and writes the returned maximum back to `[EBX]`.
- The producer is called by `ProcessWords` at `0x004C5259`. Thus the per-fragment line-height rule is now grounded: `LineHeight := Max(LineHeight, TextHeight(fragment))`. It is not a sum of fragment heights, and no new name is inferred for the other ProcessWords accumulator locals.
- The direct-call scan also finds separate GDI+ rectangle/character-range callers of the same RTL helper; those are unrelated uses of the same generic `Max` thunk.
- This closes the helper identity and the TWrapRecord line-height accumulation rule only. It does not resolve the second-stage character classifier, Canvas draw VMT slot `+0x90`, RTL shaping, exact pixel output, or Writer occurrence mapping. No production rasterizer or Writer mutation was changed.
