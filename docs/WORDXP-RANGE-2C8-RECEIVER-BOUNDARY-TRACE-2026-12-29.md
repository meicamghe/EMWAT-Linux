# WordXP Range +0x2C8 receiver-boundary trace

Date: 2026-12-29  
Evidence source: GitHub Actions artifacts produced on PR #81 HEAD
`18d8b323d4852f7cdf1a646cab4db7810b2ce0fa`.

## Confirmed WordXP wrapper methods

TD32 symbol and procedure traces identify three `TWordDocument.Range` wrappers:

- `0x00431400`: `TWordDocument.Range()` (no explicit Variant arguments).
- `0x00431454`: `TWordDocument.Range(OleVariant)`.
- `0x004314D0`: `TWordDocument.Range(OleVariant, OleVariant)`.

The one-argument wrapper at `0x00431454` obtains its document interface, pushes the Variant result storage and argument, then dispatches through interface VMT displacement `+0x2C8` at `0x0043149A`.

The two-argument wrapper at `0x004314D0` similarly dispatches through `+0x2C8` at `0x00431519`, passing both Variant arguments. The wrapper signatures and the argument setup are consistent with the Range overloads, but the raw slot itself is not a universal semantic identifier.

## GetXmlFieldInfo callsite boundary

Inside `TWordViwer.GetXmlFieldInfo` (`0x004BCA88–0x004BFC17`), a separate indirect call uses displacement `+0x2C8`:

```asm
004BE8D6  lea      eax, [ebp - 0x28]
004BE8D9  push     eax
004BE8DA  mov      eax, dword ptr [ebp - 4]
004BE8DD  push     eax
004BE8DE  mov      eax, dword ptr [eax]
004BE8E0  call     dword ptr [eax + 0x2c8]
```

At method entry, `[EBP-4]` receives the incoming EDX register (`004BCABC mov [ebp-4], edx`). Therefore the call receiver is the method's incoming EDX argument. This is a stronger register-level fact than describing it merely as a local object.

The current artifact does **not** prove that this incoming EDX argument is the same interface type as the `TWordDocument` receiver used by the Range wrappers. A displacement match alone cannot establish that identity. The caller-side argument setup and interface construction must be traced before labeling this as `Range`, `InlineShapes`, or another WordXP property.

## Consequence for the signature-image investigation

- Keep the two `TWordDocument.Range` overloads as confirmed WordXP wrapper paths.
- Keep the `GetXmlFieldInfo` call at `0x004BE8E0` as a distinct, unresolved receiver path.
- Do not use `+0x2C8` alone to assign Word Range Start/End bounds or an InlineShape anchor.
- Do not change Writer graphic placement based on this slot match.
- Next evidence required: trace all callers of `GetXmlFieldInfo`, recover the exact EDX argument at each call, then match the resulting interface type/VMT to the WordXP typelib and Range bounds.

## Related confirmed test evidence on this HEAD

- Signature/Writer mapping focused suite: 147 passed.
- LibreOffice UNO integration suite: 56 passed, including real Writer round-trip, cached IncludePicture handling, and independent two-signer anchor tests.

These tests validate current adapter contracts and synthetic/fixture behavior; they do not prove that the native Almas Word producer's runtime object at `0x004BE8E0` is a Range object or that a production signature image is correctly placed.

## Artifact provenance

- Workflow run `52602649650`: `emwat-signature-strtoalign-range-trace`, artifact `18180675111`.
- Workflow run `52602653526`: `emwat-wordxp-com-helper-trace`, artifact `18178952571`.
- PR head SHA: `18d8b323d4852f7cdf1a646cab4db7810b2ce0fa`.
