# XMLRTL helper and schema-access crosswalk — 2026-11-28

## Scope

Run 30 reconciles the generated scanner XML accessors by machine-level argument flow rather than TD32 procedure labels. Several TD32 names are demonstrably stale or shifted; do not infer getter/setter direction from the symbol alone.

Evidence: scanner artifacts `15253432241`, `15253908265`, `15252222043`; procedures `0x004EA94C`, `0x004EAA08`, `0x004EAAD8`, `0x004EAB58`, `0x004EAC2C`, `0x004EACB0`, `0x004EAD84`, `0x004EAE08`, and `0x004EA760`.

## Confirmed XMLRTL helper identities

| Helper VA | Identity | Machine-level evidence |
|---|---|---|
| `0x0044B498` | `IXMLNode.HasAttribute` wrapper | Called with node + attribute name; AL is tested as Boolean before the read path |
| `0x0044B488` | `IXMLNode.GetAttribute` wrapper | Called only after HasAttribute succeeds; returns a Variant used by the typed conversion path |
| `0x0044B4C0` | `IXMLNode.SetAttribute` wrapper | Called with node, attribute name and the converted value in the setter-shaped path; matches the XMLRTL SetAttribute contract |

These identities match the public `Xml.XMLIntf.IXMLNode` contracts: HasAttribute tests for an attribute, GetAttribute reads an OleVariant, and SetAttribute writes an OleVariant. References: [HasAttribute](https://docwiki.embarcadero.com/Libraries/Alexandria/en/Xml.XMLIntf.IXMLNode.HasAttribute), [GetAttribute](https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNode.GetAttribute), [SetAttribute](https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNode.SetAttribute).

`0x0044B4D8` is the child-node navigation path, not a plain attribute getter: the call obtains a child-node collection/interface, then the caller looks up the named child `constraints` through the returned list interface (slot `+0x10`). This is consistent with `IXMLNode.ChildNodes` and `IXMLNodeList` name/index access. The exact low-level thunk split between the property getter and list lookup remains to be verified from the helper body.

`0x0044B508` remains a separate output-property helper used by `Get_ForceSinglePageFiles`; its default/variant conversion semantics are not yet proven. Do not treat the zero stack argument as proof of the absent-attribute default.

## Corrected property direction and names

- `0x004EA94C` contains the literal `constraints` and follows the ChildNodes/list lookup path. Despite its TD32 label `TXMLConstraintsType.Get_ColorDepth`, its body is the root `Constraints` child navigation accessor.
- `0x004EAA08` reads the `colorDepth` attribute: HasAttribute → GetAttribute → Variant/integer conversion. Despite its TD32 `Set_ColorDepth` label, the body is a getter.
- `0x004EAB58` reads `minResolution` using the same HasAttribute/GetAttribute/conversion pattern; its TD32 `Set_MinResolution` label is misleading.
- `0x004EACB0` reads `maxResolution` using the same pattern; its TD32 `Set_MaxResolution` label is misleading.
- `0x004EAE08` reads `maxFileSize` using the same pattern; its TD32 `Set_MaxFileSize` label is misleading.
- `0x004EAAD8`, `0x004EAC2C`, and `0x004EAD84` use the `minResolution`, `maxResolution`, and `maxFileSize` names in a value-in/name-out call pattern to `0x0044B4C0`, matching SetAttribute rather than a getter. Their TD32 `Get_*` labels are misleading.

## Numeric absent-value behavior

The four numeric getter bodies (`0x004EAA08`, `0x004EAB58`, `0x004EACB0`, `0x004EAE08`) explicitly branch on HasAttribute. If absent, their zero-initialized result is returned without GetAttribute or conversion. If present, GetAttribute is read and converted to integer; empty or malformed values are not silently defaulted to zero.

`MaxFileSize` remains KiB (`<< 10`) before comparison with `TStream.Size` bytes.

## Remaining XMLRTL gates

1. Disassemble the bodies at `0x0044B488`, `0x0044B498`, `0x0044B4C0`, `0x0044B4D8`, and `0x0044B508` directly to close exact thunk-to-IXMLNode vtable dispatch and exception/Variant ownership.
2. Resolve the `ForceSinglePageFiles` default and its XML attribute string.
3. Recover the complete root and output schema and runtime XML examples; do not serialize based on names alone.
4. Map the `none`, `jpg`, `yes`, and `no` literals to their exact properties only after tracing each branch to its originating getter.

## Run 2 — exact scanner XML attribute inventory (2026-11-28)

The corrected pointer-targeted extraction from parallel closure run [46181620053](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181620053), artifact `15278225825`, resolves the literal attribute names used by the scanner XML accessors:

- `forceSinglePageFiles` at `0x004EA87C`
- `constraints` at `0x004EA9E0`
- `colorDepth` at `0x004EAAC0`
- `minResolution` at `0x004EAC10`
- `maxResolution` at `0x004EAD68`
- `maxFileSize` at `0x004EAEC0`

The symbol inventory identifies `TXMLOutputType.Get_ForceSinglePageFiles` at `0x004EA760` and `Set_ForceSinglePageFiles` at `0x004EA7A8`. The setter's caller checks `HasAttribute` for `forceSinglePageFiles` at `0x004EA7DB`. This closes the spelling and method locations, but not the getter's absent-attribute default or the setter's exact conversion/serialization behavior. A follow-up trace of both method bodies is running in workflow `46181854187`; do not infer a Boolean default from the property name or from the setter's presence check.

The initial corrected schema-string run sampled `0x004EA9F8`, which is not a valid attribute-name pointer and produced undecodable bytes. It is intentionally not interpreted as a schema value. The other six names above were recovered from their actual immediate references in the accessor bodies.


## Run 3 — ForceSinglePageFiles getter/setter body trace (2026-11-28)

Workflow [46181854187](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181854187), XMLRTL artifact `15277553145`, confirms the full method bodies:

- Getter `TXMLOutputType.Get_ForceSinglePageFiles` is `0x004EA760–0x004EA7A7`. It initializes a local/default value with `push 0`, calls helper `0x0044B508` with global `0x004E9BD8` and string pointer `0x004EA790`, then passes the result through helper `0x00401448`.
- Setter `TXMLOutputType.Set_ForceSinglePageFiles` is `0x004EA7A8–0x004EA8A7`. It first references the literal `no` at `0x004EA86C`, then checks `HasAttribute` for `forceSinglePageFiles` at `0x004EA7DB`; on the present branch it reads the attribute with `GetAttribute` and converts the value through an interface call at `+0x50` before storing the result.
- The setter's absence branch skips the attribute read and conversion. The getter's zero-initialized local is evidence for a candidate false/zero default, but the semantics of helper `0x0044B508`, conversion helper `0x00401448`, and string pointer `0x004EA790` have not yet been resolved. Do not declare the default false until those helpers are traced.

A follow-up run now includes raw helper traces for `0x0044B508`, `0x00401448`, and `0x00401250`, plus the actual string pointer `0x004EA790`. Its output will determine whether zero is the effective absent-attribute default and what the `no` literal controls. Until then the property spelling and control-flow shape are confirmed, but its full Boolean serialization contract remains partially open.


## Correction — TD32 ForceSinglePageFiles getter label is not body-validated (2026-11-28)

The helper-level trace from workflow [46182085889](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46182085889), XMLRTL artifact `15277857978`, invalidates the earlier tentative interpretation of `0x004EA760` as a Boolean getter:

- `0x0044B508` is an import thunk to `xmlrtl230.bpl!@Xml@Xmldoc@TXMLNode@RegisterChildNode`.
- `0x004EA790` is the string `constraints`.
- `0x00401448` is an import thunk to `rtl230.bpl!@System@TInterfacedObject@AfterConstruction`.
- The body at `0x004EA760` pushes zero as an argument, calls `RegisterChildNode` for `constraints`, then calls `AfterConstruction`. This is structurally a child-node registration/construction path, not a Boolean conversion. The TD32 label `TXMLOutputType.Get_ForceSinglePageFiles` is therefore stale or incorrectly associated and must not be used as proof of the property's getter or default.
- The setter at `0x004EA7A8` remains independently body-confirmed to reference `no`, check the `forceSinglePageFiles` attribute, read it when present, and convert/store the result. The helper at `0x00401250` did not resolve to a file-backed module in this artifact, so the initial `no` comparison semantics remain open.

**Superseding conclusion:** the ForceSinglePageFiles attribute name and setter path are confirmed; the getter/default remains unresolved. The previous statement that the getter's `push 0` suggested a false default is withdrawn. Resolve the actual getter through VMT/property metadata and its true callsites, and identify the `0x00401250` import target before implementing serialization. The separate `constraints` child-node constructor path must not be mistaken for that getter.


## IAT follow-up instrumentation correction (2026-11-28)

Review of run [46182337714](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46182337714), artifact `15277939670`, found two analysis-output defects rather than a resolved import identity:

- `scan_pe_import_thunks.py` compared against escaped textual byte sequences (`b"\\\\xff\\\\x25"` / `b"\\\\xff\\\\x15"`) instead of the actual x86 opcodes `FF 25` / `FF 15`. The earlier "No FF 25/FF 15" result is therefore invalid and is withdrawn.
- `trace_import_and_callers.py` wrote its detailed Markdown report to `bpl-analysis/EmwatMethods-import-and-caller-trace.md`, while the workflow redirected only its one-line "Wrote ..." stdout message into the artifact. The prior artifact did not contain the actual import lookup report.

Both tools and the workflow capture were corrected on the work branch. The next closure run will re-scan the IAT slot `0x0062ED30` with real opcode bytes and include the full import descriptor/caller report in the artifact. Until that rerun is inspected, the target of `0x00401250` remains unresolved; the `no` comparison semantics and ForceSinglePageFiles getter/default remain open. No runtime behavior was changed.


## ForceSinglePageFiles output/default semantics — cross-callsite correction (2026-11-28)

The corrected IAT thunk scan in run [46182994432](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46182994432), XMLRTL artifact 15277829081, confirms 0x00401250 is the exact JMP [IAT] thunk at 0x00401250 → slot 0x0062ED30. The standard PE import-descriptor parser does not name that slot; its on-disk DWORD is 0x00231F32, outside the analyzed image. A dedicated Delphi .idata package-import scanner has been added; its output is pending.

More importantly, the callsite argument flow resolves the helper's behavior independently of the unresolved package symbol:

- At 0x004EA7CF, the body at 0x004EA7A8 passes EAX = ESI (the method's output-string address) and EDX = 0x004EA86C (literal no) to 0x00401250 before checking HasAttribute(forceSinglePageFiles). This is a default output-string assignment, not a comparison against no.
- The same thunk is called at 0x004B790A after EAX is set to TWordViwer + 0xF4 and EDX to a UnicodeString input parameter, which independently matches Delphi @UStrAsg (destination address in EAX, source string in EDX). The 0x004EA7A8 call is therefore ABI-consistent with UnicodeString assignment.
- If the XML attribute is absent, the method leaves the output string as no. If present, it reads the attribute and follows a Variant/interface-to-string conversion path before replacing the output.
- The TD32 label on 0x004EA7A8 says Set_ForceSinglePageFiles, but its argument flow and body are getter-shaped (hidden output string). The TD32-labelled 0x004EA760 body registers the constraints child node and is not this Boolean/string getter.

**Updated conclusion:** the absent-attribute default for forceSinglePageFiles is the string no, not a Boolean false inferred from push 0; the literal no is not compared. Exact import module/symbol identity and accepted non-default lexical values remain to be closed. No runtime serialization behavior has been changed.


## Exact import resolution — supersedes the ABI-only @UStrAsg hypothesis (2026-11-28)

The corrected Delphi BPL package-import scan in run 46183230174, XMLRTL artifact 15278367576, resolves IAT slot 0x0062ED30 directly:

- Descriptor module: rtl230.bpl.
- FirstThunk slot: 0x0062ED30 (descriptor 1, entry 76).
- Import lookup symbol: @System@@LStrAsg$qqrr27System@%AnsiStringT$us$i0$%x27System@%AnsiStringT$us$i0$%.

This supersedes the earlier ABI-only hypothesis of @UStrAsg. The exact helper is Delphi @LStrAsg (AnsiString assignment), not UnicodeString assignment. Therefore the 0x004EA7CF call assigns the literal no to an AnsiString output buffer before checking HasAttribute(forceSinglePageFiles). The default is the AnsiString value no when the attribute is absent. When present, the getter-shaped body reads the attribute and converts the Variant/interface result into the output string.

The same @LStrAsg thunk is called at 0x004B790A with EAX = TWordViwer + 0xF4 and EDX = a stack-sourced string value. This confirms the SignData field at TWordViwer+0xF4 is assigned through the AnsiString helper; treat its storage as AnsiString unless a separate field/type trace disproves it.

The TD32 label mismatch remains: 0x004EA7A8 is getter-shaped despite the Set_ForceSinglePageFiles name; 0x004EA760 registers the constraints child node despite the Get_ForceSinglePageFiles name. Accepted non-default lexical values and full property-registration metadata remain open. No runtime behavior changed.


## Follow-up: ForceSinglePageFiles string-output contract (2026-11-28)

Evidence: XMLRTL lane from parallel closure run [46184004625](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46184004625), artifact `emwat-closure-next-xmlrtl` (artifact ID `15279400408`).

- IAT slot `0x0062ED30`, reached by thunk `0x00401250`, resolves to `rtl230.bpl!@System@@LStrAsg` (AnsiString assignment). It is not a string comparison helper.
- In the TD32-labelled `Set_ForceSinglePageFiles` body at `0x004EA7A8`, the incoming reference-string is first assigned the literal `no`; the body then checks for the `forceSinglePageFiles` attribute. If present, it reads the attribute and assigns the resulting string through the XML/interface accessor path. This proves an absent-attribute string output/default of `no` for this routine; it does not, by itself, prove Boolean parsing, accepted lexical alternatives, or the complete property registration contract.
- `0x004EA760` remains the body that registers child node `constraints` through `xmlrtl230.bpl!TXMLNode.RegisterChildNode`, followed by `TInterfacedObject.AfterConstruction`. The stale TD32 `Get_ForceSinglePageFiles` label must not be treated as the actual getter.
- The correct implementation boundary is to preserve the raw XML string and the proven absent-attribute default where the matching request/response contract requires it; do not coerce arbitrary values to booleans until a real XML fixture and caller contract establish the accepted values.

No runtime behavior was changed from this static result.

## Final package-import resolution — 2026-11-29

The latest helper trace alone could not resolve `0x00401250` because the target is in the relocated package import table. This is closed by the earlier dedicated BPL .idata package-import artifact: workflow `46184004625`, artifact `15279400408`, file `bpl-package-imports-0062ED30.md`. Descriptor 1 identifies module `rtl230.bpl`; IAT `0x0062ED30` resolves to `@System@@LStrAsg` (AnsiString assignment).

Consequently, `0x004EA7A8` is a getter-shaped routine with EDX as the output AnsiString address. It initializes that output to literal `no`, then checks `forceSinglePageFiles`; if present, it reads/converts the attribute and replaces the output. If absent, the value remains AnsiString `no`. The TD32 Set label is stale. The adjacent `0x004EA760` routine registers the `constraints` child and calls AfterConstruction; its TD32 Get label is stale. This supersedes the older unresolved-default paragraphs above. Do not coerce the default to Boolean.

## Final XMLRTL helper/accessor crosswalk — 2026-11-29

- `0x0044B488`: `TXMLNode.GetAttributeNodes`
- `0x0044B498`: `TXMLNode.HasAttribute`
- `0x0044B4C0`: `TXMLNode.SetAttribute`
- `0x0044B4D8`: `TXMLNode.GetChildNodes`
- `0x0044B508`: `TXMLNode.RegisterChildNode`

ForceSinglePageFiles:
- `0x004EA7A8` is getter-shaped despite the TD32 Set label. EDX is the output AnsiString address; IAT `0x0062ED30` resolves to `rtl230.bpl!@System@@LStrAsg`, which initializes output to literal `no`. If attribute `forceSinglePageFiles` exists it is read/converted; if absent, output remains AnsiString `no`.
- `0x004EA8A8` is setter-shaped despite TD32 Get_Constraints; it calls SetAttribute with key `forceSinglePageFiles`.
- `0x004EA760` registers child `constraints` and calls AfterConstruction.
This supersedes prior same-day conflicting interpretations. Preserve the default as text, not Boolean.

