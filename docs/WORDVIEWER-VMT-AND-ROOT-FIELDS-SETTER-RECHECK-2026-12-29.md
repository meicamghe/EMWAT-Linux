# TWordViewer VMT slot and root Fields setter recheck — 2026-12-29

## Provenance

- PR: #81
- Source head: `61325236ced51068954e523046f6bff2c7db4d56`
- Workflow: `EMWAT TWordViewer VMT slot trace`
- Run: `52458967125`
- Artifact: `18117654268` (`emwat-twordviewer-vmt-slot-trace`)
- Artifact SHA-256: `331a74e2be79085ff02b24cacb7db4bdf205a5a14491578cd7968053f0c2216e`

This is a static PE/TD32 boundary recheck. It is not a runtime COM/Word capture.

## Concrete VMT slot result

The workflow inspected:

- candidate concrete-class VMT address `0x004B10A4`;
- alternate parent-VMT candidate `0x0062EEA4`;
- the exact raw value at candidate VMT slot `+0x38`, `0x0F7C0000`.

The exact raw slot value `0x0F7C0000` was passed independently to both the TD32 procedure tracer and the PE target-boundary tracer. The TD32 procedure tracer reported **zero matching procedures**. Therefore this run does not establish a valid code-backed `TWordViwer` method at slot `+0x38`.

Do not substitute `0x004C31F0` for the raw slot value. The earlier candidate `0x004C31F0` lies inside the already identified `StrToAlign` procedure and is an interior instruction using its established stack frame; it is not an ordinary method entry. The current workflow explicitly traces the raw VMT slot value instead.

The alternate parent VMT address was inspected, but this run alone does not establish the class ancestry or a receiver-method join. Do not assign a semantic method name to either candidate from the address alone.

### Additional rejection signal from the independent VMT dump

The independent address dump for candidate `0x004B10A4` (artifact `18120388706`) also reports:

- the nominal `VMT-0x04` Destroy slot points to `0x004D1148`, whose exact TD32 symbol is `TWordViwer.AddXmlWordConfigFieldsToDic`, not a destructor-named procedure;
- the positive slots `+0x00..+0x5C` decode to values such as `0x0000000E`, `0x00100000`, `0x1EE40000`, and `0x0F7C0000`, rather than mapped executable method entries;
- the exact `+0x38` value remains unmapped.

The candidate does pass the header checks used by the inspector (self-pointer equality, plausible instance size, and a class-name pointer), but these method-slot contradictions mean it is **not a validated concrete VMT**. Treat the class-name/header match as a candidate-discovery clue only. In particular, do not interpret `0x004D1148` as a destructor or use this table to infer any virtual method slot. The next trace must independently recover the live class VMT pointer from a verified constructor/object instance and validate the slot array against executable PE/TD32 entries.


## Root Fields setter recheck

The workflow also inspected candidate helper `0x0044B568`, used in the existing LoadDocument root-Fields setter hypothesis, with:

- a TD32 procedure trace;
- a bounded PE target/call-boundary trace;
- a direct-caller scan.

Results:

- TD32 procedure matches: **zero**;
- direct callsites to `0x0044B568`: **zero**.

The address is therefore not confirmed as a directly called procedure by this evidence. It may be an interior/shared-code target, an incorrectly recovered address, or a call path requiring a different boundary; this run does not distinguish those possibilities.

## Impact on the Linux implementation

- Keep the `letterImages` consumer-to-viewer-method join provisional.
- Do not infer signer identity, image identity, or Writer anchor identity from this VMT slot.
- Keep production Writer graphic mutation fail-closed.
- The independent signData path remains distinct from the `letterImages` TIFF path. Its `TImageEnIO` dynamic call at selector `-20` is not yet named; do not identify it as `LoadFromFileAuto` until the matching `PKIECtrl23.bpl` dynamic-method metadata or a runtime trace confirms the method.
- The native caption rasterizer and exact Word Range/Writer anchor association remain open.

## Next bounded targets

1. Recover the actual class VMT pointer from a verified constructor/object instance rather than selecting a nearby candidate address.
2. Validate each candidate slot's raw target against the PE image mapping and TD32 procedure starts before assigning a method name.
3. Trace the root Fields setter from a verified caller and follow its actual call target; do not promote `0x0044B568` without a caller/procedure match.
4. Only then resume the `letterImages` consumer join.

No runtime behavior, production Writer mutation, package, offline installer, or Release was changed by this trace.
