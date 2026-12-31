# WordConfig/WordRequest XML FieldId accessor mismatch — 2026-12-26

## Scope

This note records a bounded binary observation from `analysis-input/EmwatMethods.bpl1`. It does not claim that an XML `fieldId` value is a valid signer identity or that it can be joined to a `signData` segment or Writer graphic.

## Direct procedure evidence

Two distinct Delphi XML families expose TD32-labelled `TXMLAttributeType.Get_FieldId` and `Set_FieldId` procedures:

| XML family | Procedure | VA | Literal pointer passed to helper | UTF-16LE literal |
|---|---|---:|---:|---|
| WordConfigRequestXML | `Get_FieldId` | `0x00479200` | `0x00479278` | `type` |
| WordConfigRequestXML | `Set_FieldId` | `0x00479284` | `0x0047932C` | `fieldId` |
| WordRequestXML | `Get_FieldId` | `0x0061AFD0` | `0x0061B048` | `type` |
| WordRequestXML | `Set_FieldId` | `0x0061B054` | `0x0061B0FC` | `fieldId` |

The strings are UTF-16LE literals in the PE image, not inferred from symbol names.

### Getter body shape

Both `Get_FieldId` procedures:
- prepare an output string;
- call `0x0044B4C0` with the literal pointer shown above;
- return the helper-produced value through the output parameter.

In both families, the literal is `type`, not `fieldId`.

### Setter body shape

Both `Set_FieldId` procedures:
- call `0x0044B488` to obtain the XML node/attribute access path;
- build the property-name string from the `fieldId` literal;
- invoke the resulting interface through displacement `+0x50`;
- pass the value to the string assignment helper.

This is consistent across WordConfigRequestXML and WordRequestXML.

## Implementing-class interface-table evidence

The completed explicit FieldId trace for commit `3e127126c0f6669081a88038d0f07a0b28038823` also recovered the Delphi implementing-class interface-table records:

| XML family | Implementing class VMT | Interface IID | Interface VTable | IOffset |
|---|---:|---|---:|---:|
| WordConfigRequestXML | `0x0047590C` | `92cdc3b4-c798-4e73-9738-c8623901bfaf` | `0x004757B8` | `0x50` |
| WordRequestXML | `0x00617F58` | `67c5cace-0d06-461e-aa10-84ab03139f47` | `0x00617E0C` | `0x50` |

These are two distinct IIDs and two distinct interface VTables. The artifact's generic VTable dump sampled only the first 20 entries (`+0x00` through `+0x4C`); it did not map the `Get_FieldId` / `Set_FieldId` procedure bodies to their actual interface slots. The IID-to-source-interface names and the accessor slot indices therefore remain unresolved. Do not treat the IIDs alone as proof that either interface is `IXMLAttributeType` without the matching `tkInterface` RTTI/type-library declaration.

## What this proves — and what it does not

1. The TD32 symbol label `Get_FieldId` is not a reliable description of the attribute read performed by its body: the body passes the literal `type`.
2. The corresponding `Set_FieldId` body explicitly uses the literal `fieldId`.
3. The getter/setter pair is asymmetric in both XML families.
4. The direct-caller scan found no direct immediate CALL sites for these getters/setters inside TD32-bounded procedures. This is bounded negative evidence only; it does not rule out interface/VMT dispatch, indirect calls, or unindexed modules.
5. This does not prove whether the getter's body is a generated-wrapper defect, a symbol/type-library naming mismatch, or a deliberate legacy quirk. The actual interface slot and runtime behavior still need to be resolved.
6. This does not establish equivalence between:
   - the XML `fieldId` attribute,
   - the WordConfig `IXMLFieldType.Id` property used by the native caption/signText path,
   - any `signText` node value,
   - a decoded `signData` segment,
   - or a Writer graphic/anchor.

## Consequence for Linux implementation

Keep the existing fail-closed policy:
- Do not treat the `Get_FieldId` return as explicit `fieldId` evidence until the receiver interface and runtime result are proven.
- Do not synthesize identity from XML `id`, technical Start/End names, numeric suffixes, image order, or segment ordinal.
- Keep `signText` joins as diagnostic candidates only.
- Do not mutate Writer graphics until the same-document native field → payload segment → Word anchor → Writer graphic crosswalk is established.

## Next proof targets

1. Resolve the exact IXMLAttributeType interface/VTable and map the `Get_FieldId` and `Set_FieldId` slots in each XML family.
2. Trace the imported/helper implementations behind `0x0044B4C0` and `0x0044B488` far enough to confirm their XML DOM getter/setter contracts.
3. Find the native consumer of the relevant `IXMLFieldType.Id` value and compare it with the `signText` node lookup in the same document.
4. Use a paired native capture to validate the actual attribute/value on a document containing multiple signers.



## Independent rerun confirmation — 2026-12-27

A fresh explicit FieldId trace completed successfully on the same source head ca27d7ca0b5523fd455b67715be04324867d1974 (run 52064214409, artifact 17957148481, emwat-explicit-fieldid-contract). The rerun emitted full procedure bodies for both copies of the generated XML class:

- WordResponseXML.TXMLAttributeType.Get_FieldId at 0x00479200 still passes the literal at 0x00479278 to the generic XML getter 0x0044B4C0; that literal is type.
- WordResponseXML.TXMLAttributeType.Set_FieldId at 0x00479284 still passes the literal at 0x0047932C through the DOM setter path 0x0044B488; that literal is fieldId.
- The parallel GScanPreview.WordRequestXML.TXMLAttributeType copy repeats the same behavior at 0x0061AFD0 (getter literal type) and 0x0061B054 (setter literal fieldId).
- The artifact's interface table lists the same IID cbe7001d-902b-4edd-80a7-048e49c6bbd6 for the two module-local TXMLAttributeType implementations. This is a class/interface-table observation, not proof that the two objects share runtime identity or that the accessor slots are resolved.

This independent rerun confirms the accessor-body asymmetry is reproducible in both module copies. It does not resolve the actual IXMLAttributeType slot mapping, the helper's runtime DOM semantics, or any signer/image identity relationship. The fail-closed Linux policy remains unchanged.


## Exact PR-head rerun — 2026-12-29

The PR-head FieldId DOM trace completed successfully on `c0c6de53b71ccecb0de59fd36d168cee80bea9da` (workflow run `52454822964`, artifact `18115454616`). The full procedure bodies independently reproduce the same four accessor contracts:

- WordConfigRequestXML getter `0x00479200–0x00479283` calls `0x0044B4C0` with the UTF-16LE literal `type`.
- WordConfigRequestXML setter `0x00479284–0x0047933B` calls `0x0044B488`, then uses the UTF-16LE literal `fieldId` and an indirect call at interface displacement `+0x50`.
- WordRequestXML getter `0x0061AFD0–0x0061B053` repeats the `type` getter path.
- WordRequestXML setter `0x0061B054–0x0061B10B` repeats the `fieldId` setter path and the `+0x50` indirect call.

The same run also emitted seven generic VMT-address inspection reports for XML classes. Those reports are **not valid implementing-class VMT resolutions**: their alleged self-pointer, method-table, class-name, parent, and instance-size values are not internally consistent with a Delphi VMT (for example, several values point into nearby method bodies or produce implausible instance sizes). Their slot listings must not be used to assign accessor methods or infer an interface layout. This is a rejected/invalid candidate set, not new positive VMT evidence.

Accordingly, the exact interface slot mapping and helper runtime DOM semantics remain open. The repeated getter/setter asymmetry is confirmed; no signer identity, payload association, or Writer graphic mapping is inferred.


## Exact PR-head FieldId rerun — 2026-12-31

The explicit FieldId contract workflow completed successfully on PR head `7872b78df4d34ee82a999a43c33b466d125c6159` (run `52907863435`, artifact `18307190247`). It independently emitted complete traces for the same four accessors and reproduced the existing mismatch:
- WordConfigRequestXML getter `0x00479200–0x00479283`: helper `0x0044B4C0`, literal `type`.
- WordConfigRequestXML setter `0x00479284–0x0047933B`: helper `0x0044B488`, literal `fieldId`, followed by indirect interface calls at displacements `+0x10` and `+0x50`.
- WordRequestXML getter `0x0061AFD0–0x0061B053`: same `type` getter key.
- WordRequestXML setter `0x0061B054–0x0061B10B`: same `fieldId` setter key and corresponding indirect interface calls.

The caller scanner reports zero *direct* callsites for these accessor bodies, while the generic DOM helper scans report 123 references to `0x0044B488` and 42 to `0x0044B4D8`. Those broad helper counts do not identify a specific object or prove absence of indirect/virtual callers. The rerun therefore reproduces the key asymmetry but does not resolve the concrete interface slot map or runtime DOM behavior. The existing requirement for a focused write-then-read XML fixture remains.

No FieldId normalization, parser behavior change, signature mapping, or production code change is justified by this artifact.

## Exact PR-head FieldId DOM rerun — 2026-12-31 (`fe441325c0a7333aeab86600c6993d89f532ac36`)

The FieldId DOM contract crosswalk completed successfully on this exact PR head (run `52909201199`) and uploaded artifact `18305729901` (120,863 bytes). The separate explicit FieldId trace also completed successfully (run `52909201221`). This confirms that the bounded analysis workflows executed and preserved their outputs on the current head; it does not, by itself, establish new accessor semantics. The previously documented getter literal `type` versus setter literal `fieldId` asymmetry remains the evidence-backed observation. The actual interface-slot mapping, runtime DOM write-then-read behavior, and any relationship to signature-image identity remain unresolved pending review of the new artifact and a focused same-document fixture. No parser normalization or production behavior change is justified by workflow success alone.
