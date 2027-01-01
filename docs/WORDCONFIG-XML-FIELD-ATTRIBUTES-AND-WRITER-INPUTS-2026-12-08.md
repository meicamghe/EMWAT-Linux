# WordConfig XML field attributes and writer inputs — 2026-12-08

## Recovered XML field interface surface

The TD32 class-procedure inventory contains the generated
`Wordconfigrequestxml.TXMLFieldType` accessors in the EMWAT BPL. The
published getter/setter pairs establish these XML field properties:

| XML property | Getter VA | Setter VA | What the interface proves |
|---|---:|---:|---|
| `Id` | `0x00478444` | `0x004784B8` | Field identifier |
| `Mimetype` | `0x00478568` | `0x004785E8` | Content/type descriptor |
| `Encryption` | `0x004786A4` | `0x00478730` | Encryption/encoding descriptor |
| `Separator` | `0x004787F0` | `0x00478880` | Separator configuration |
| `Concator` | `0x0047893C` | `0x004789C8` | Concatenation configuration |
| `ParamId` | `0x00478A84` | `0x00478B10` | Parameter identifier |
| `IsNew` | `0x00478BC8` | `0x00478C50` | New-field flag |

The related `GScanPreview.TXMLFieldType` has the first six corresponding
properties (Id, Mimetype, Encryption, Separator, Concator) in its own
generated class. The exact property names are TD32 procedure symbols, not
inferred from arbitrary strings.

## How these attributes relate to the native field pipeline

- `FillTextField` compares the descriptor to `text/plain`; the corrected
  control-flow report proves the matching descriptor dispatches to
  `FillImageField`.
- `SetFieldValue` separately compares the configured encoding marker to
  `urlencoded` and `base64` and transforms the value conditionally.
- `GetXmlFieldInfo` has a short overload that resolves configured and twin
  field entries through separate dictionaries, and a long overload that
  accepts the generated `IXMLFieldType` interface.
- Therefore `Id`, `Mimetype`, `Encryption`, `Separator`, and
  `Concator` are independent inputs to field interpretation. A bridge must
  not collapse all of them into one generic `type` property.

The XML accessor inventory alone does not establish which exact XML element
or attribute name is serialized in every template version, nor does it
prove that every field consumes every attribute. Those relationships must
be mapped through the long `GetXmlFieldInfo` overload and its callers.

## Writer implementation guidance

Preserve the following values in the intermediate field model even when a
particular field type does not use all of them:

```text
id
mimetype
encryption
separator
concator
paramId
isNew
```

Apply `urlencoded` / `base64` transformations only when the corresponding
field configuration says so. Apply separator/concator behavior only in the
specific field aggregation path that consumes it. Keep twin-field aliases
separate from ordinary fields.

Do not infer that `mimetype=text/plain` bypasses `FillImageField`; it does
not in the observed dispatcher. Do not infer that reaching
`FillImageField` means the value has been assigned to Word.

## Evidence boundary

Static TD32 symbol inventory and disassembly only. Runtime XML serialization,
all template variants, actual Almas field values, and LibreOffice UNO
equivalence remain untested. No production code or mapping changed.


## Correction — TD32 accessor names are not attribute-value proof (2026-12-20)

The focused response-XML trace found that several procedure bodies pass a
different UTF-16 attribute literal from the TD32 getter name. For example,
the procedure symbol `TXMLFieldType.Get_ParamId` at `0x00478A84` passes
the literal `concator`, while the setter symbol `Set_ParamId` at
`0x00478B10` passes `paramId`. Similar one-property shifts appear in
the Mimetype, Encryption, Separator, Concator and IsNew getter bodies.

Accordingly, the table above is an inventory of TD32 accessor symbols only.
It must not be used as proof that an indirect interface slot reads the
same-named XML attribute. The exact interface vtable entry and its concrete
implementation must be resolved first. The captured WordConfig fixture's
literal `paramId="signData"` remains a fixture fact; it does not by itself
prove which getter implementation the native long `GetXmlFieldInfo`
overload invokes.

A new parallel trace now locates the Delphi VMT for `TXMLFieldType` and
dumps its interface table and method slots, with bounded reads. Its artifact
must be reviewed before updating the native property-to-interface map.


The same shifted literal pattern was independently checked in the
`GScanPreview.Wordrequestxml.TXMLFieldType` class for the four shared
getter symbols: Get_Mimetype passes `id`, Get_Encryption passes
`mimetype`, Get_Separator passes `encryption`, and Get_Concator passes
`separator`. This cross-module repetition makes a one-off disassembly
labeling accident less likely, but still does not identify which generated
interface implementation is reached at each `GetXmlFieldInfo` callsite.


## Follow-up — concrete IXMLFieldType slots resolved (2026-12-20)

The interface table is now decoded. For `WordConfigRequestXML.IXMLFieldType`,
VMT `0x004751E4` implements interface VTable `0x00475084` (IOffset
`0x50`). The property-reading slots are established by their thunk targets
and the actual body behavior:

| Interface slot | Target body | Attribute read |
|---|---:|---|
| `+0xB0` | `0x004785E8` | `mimetype` |
| `+0xB4` | `0x00478730` | `encryption` |
| `+0xB8` | `0x00478880` | `separator` |
| `+0xBC` | `0x004789C8` | `concator` |
| `+0xC0` | `0x00478B10` | `paramId` |
| `+0xC4` | `0x00478C50` | `IsNew` |
| `+0xC8` | `0x00478568` | `id` |

Thus `GetXmlFieldInfo+0x004BE6DB` calling interface slot `+0x34`
does not read `paramId`; it reaches
`xmlrtl230.bpl!TXMLNode.GetNodeName` through helper `0x0044B5B8`.
The same interface's slot `+0x164` reaches
`xmlrtl230.bpl!TXMLNode.CreateChildNode` through helper `0x0044B500`.
The actual `paramId` reader is `+0xC0`. The TD32 procedure labels for
these generated accessors are shifted/misleading, so body literals and
interface thunks—not symbol names alone—are the reliable evidence.


## Interface-vtable crosswalk — 2026-12-20

The parallel Delphi VMT/interface trace (workflow run
[50611103279](https://github.com/meicamghe/EMWAT-Linux/actions/runs/50611103279),
artifact `17360355730`) now identifies the `TXMLFieldType` interface
vtable candidate at `0x00475084`. Slots 43–49 point to procedures
whose TD32 symbols are `Set_Id`, `Set_Mimetype`, `Set_Encryption`,
`Set_Separator`, `Set_Concator`, `Set_ParamId`, and `Set_IsNew`.
Slots 50–55 point to procedures whose TD32 symbols are
`Get_Mimetype`, `Get_Encryption`, `Get_Separator`, `Get_Concator`,
`Get_ParamId`, and `Get_IsNew`.

This is a method-address crosswalk, not yet a semantic getter/setter
crosswalk. The six TD32-labelled `Get_*` bodies call
`TXMLNode.SetAttribute(UnicodeString, OleVariant)` through import thunk
`0x0044B4C0` / IAT `0x006302D0`, using the shifted attribute literals
`id`, `mimetype`, `encryption`, `separator`, `concator`, and
`paramId`. They are setter-shaped at that callsite. The TD32 names alone
therefore do not prove that these interface slots are getters. Reconcile
the full return/value flow and interface RTTI before changing the Linux
parser.

The `Get_Id` procedure at `0x00478444` was not found in any of the 128
entries scanned in this interface vtable, although `Set_Id` is present at
slot 43. Its separate XML-node/helper path remains unresolved. Do not
infer a getter slot for it.

The `GetXmlFieldInfo` call at `0x004BE6DB` is now separately resolved:
interface slot `+0x34` is inherited `IXMLNode.GetNodeName`, not
`Get_ParamId`. The preceding class VMT slot `+0x164` resolves to
`TXMLNode.CreateChildNode`. This node-name/child-node work does not
establish the staged SignData path association.


### Import-thunk semantic correction

The exact IAT resolution shows that `IXMLFieldType` slot `+0x34`
reaches `rtl230.bpl!TXMLNode.GetNodeName()` through IAT
`0x00630254`; it does not reach FindNamespaceDecl. The preceding
class-VMT slot `+0x164` reaches
`rtl230.bpl!TXMLNode.CreateChildNode(IDOMNode)`.

Additionally, the six TD32-labelled `Get_*` bodies at the mapped
addresses call `TXMLNode.SetAttribute(UnicodeString, OleVariant)`
through `0x0044B4C0` / IAT `0x006302D0`, with the shifted literals
`id`, `mimetype`, `encryption`, `separator`, `concator`, and
`paramId`. These bodies are therefore setter-shaped at that callsite;
their labels alone do not prove getter semantics. Keep the interface
slot-to-procedure map separate from the semantic interpretation until
the full return/value flow is resolved.
