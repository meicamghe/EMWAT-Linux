# TWordViwer field dictionary lifecycle and lookup — 2026-12-08

## Purpose and evidence boundary

This report follows the three dictionary-like object fields at offsets
`TWordViwer +0x64`, `+0x68`, and `+0x6C` across construction,
configuration loading, custom-document-property enumeration, lookup, and
field filling. It uses TD32 procedure boundaries and disassembly extracted
from the archived GitHub Actions artifacts for
`analysis-input/EmwatMethods.bpl1`.

It is static reverse-engineering evidence only. No live Microsoft Word,
Almas, Ubuntu, or LibreOffice execution was performed.

## Confirmed object-field lifecycle

The constructor/destructor trace for `TWordViwer` at `0x004D0D24`
initializes and later releases three distinct fields:

| TWordViwer offset | Constructor helper | Evidence-backed type |
|---|---:|---|
| `+0x64` | `0x004D4670` | `TObjectDictionary<UnicodeString,TDocumentCProperty>` |
| `+0x68` | `0x004D5C28` | `TDictionary<UnicodeString,TXmlWordConfigField>` |
| `+0x6C` | `0x004D71E0` | `TDictionary<UnicodeString,TXmlWordConfigTwinField>` |

The generic type identities are recovered from TD32 symbol names at the
corresponding dictionary methods, not guessed from the field offsets.

## Dictionary +0x64: Word custom-document-property index

The `FillImageField` body uses the dictionary at `TWordViwer +0x64`:

- `0x004D3DF8` behaves as `ContainsKey(UnicodeString)` despite the TD32 `ContainsValue` label.
- `0x004D34B0` behaves as `GetItem(UnicodeString)` despite the TD32 `SetItem` label.
- `0x004D3B78` behaves as `Add(UnicodeString,TDocumentCProperty)` despite the TD32 `Remove` label; its body inserts through `DoSetValue` when the key is absent and raises on a duplicate.
- `FillImageField` consumes a caller-supplied key, tests it with `ContainsKey`, retrieves the associated object with `GetItem`, and reads the object's `Index` at `+4`.
- `FillPrintDocFields` parses `DOCPROPERTY` field-code names, queries the map, and has four Add callsites for new `TDocumentCProperty` objects.
- `FillPrintOptionForm` adds option-form `TDocumentCProperty` entries; it visibly assigns sequential indices beginning at 1.

The XML-config population routine named
`TWordViwer.AddCustomDocPropertiesToDic` at `0x004D1454` receives an
`OleVariant` and enumerates a custom-document-properties collection:
the object at `self +0x40` is used to obtain a collection through slot
`+0xBC`, retrieve the collection count through `+0xAC`, and retrieve
individual entries through `+0xC0`. It reads each entry's name/value
properties through additional interface calls, creates configuration
objects whose fields are consumed by the `+0x68` and `+0x6C` maps,
stores an integer ordinal at object offset `+4`, and inserts those
objects into `+0x68` or `+0x6C` depending on the branch. The
disassembly does not show an insertion into the `+0x64` dictionary.

The precise COM interface names for slots `+0xBC`, `+0xAC`, and
`+0xC0` are not asserted here. The receiver's role as a custom-property
collection is strongly supported by the method name, collection-count /
item-shaped call sequence, and the surrounding document-property
enumeration; exact WordXP member names still require matching the correct
type-library interface.

## Dictionaries +0x68 and +0x6C: XML field configuration maps

The second lookup overload,
`TWordViwer.GetXmlFieldInfo(UnicodeString, out TXmlWordConfigField)`
at `0x004BFC18`, uses both dictionaries:

- At `+0x68`, TD32 identifies the helper at `0x004D559C` as
  `TDictionary<UnicodeString,TXmlWordConfigField>.ContainsValue`
  and `0x004D4C54` as its `SetItem` accessor.
- At `+0x6C`, TD32 identifies `0x004D6B54` as
  `TDictionary<UnicodeString,TXmlWordConfigTwinField>.ContainsValue`
  and `0x004D620C` as its `SetItem` accessor.
- The routine initializes the output index to `-1` and a Boolean
  out-parameter to false. The first dictionary branch returns the
  `TXmlWordConfigField` record/object index at `+4` and copies a
  string member at `+8` to an output. If that branch does not match,
  the twin-field branch performs two string comparisons against members
  at `+8` and `+0xC`, conditionally copies the opposite member, returns
  the index at `+4`, copies a member at `+0x10`, and sets the Boolean
  out-parameter true.
- This is evidence for a primary configured-field path and a secondary
  twin/alias path. It is not yet a full semantic naming of the fields'
  XML attributes because the XML interface declarations and the producer
  object layout still need a separate exact mapping.

The other overload,
`GetXmlFieldInfo(..., IXMLFieldType)` at `0x004BCA88`, is a separate
12,688-byte routine. The short overload above is called by
`GetDocFieldIndex`, `FillTwinFields`, and `FillPrintDocFields`.
Do not conflate this configuration lookup with the custom-property
dictionary at `+0x64`.

## Destruction and dictionary release — corrected identity

The procedure at `0x004D1148` was previously described here as
`AddXmlWordConfigFieldsToDic` based on a stale TD32 label and embedded
diagnostic strings. That identity is superseded by stronger Delphi class
metadata: the `TWordViwer` VMT candidate at `0x004B10A4` has its
`vmtDestroy` slot at `0x004B10A0` pointing to `0x004D1148`, and
the associated RTTI method record names the entry `Destroy`.
The routine is therefore `TWordViwer.Destroy`, not an XML dictionary
population routine.

Its observed body releases the viewer-owned dictionaries/collections,
including `+0x64`, `+0x68`, and `+0x6C`, and releases other viewer
resources. The destructor evidence proves cleanup, not XML configuration
ingestion or insertion. The actual population of the `+0x68` and
`+0x6C` maps is separately evidenced by
`AddCustomDocPropertiesToDic` at `0x004D1454`. The `+0x64` producer is separately resolved: `FillPrintOptionForm` and `FillPrintDocFields` insert `TDocumentCProperty` objects through the body-confirmed Add wrapper at `0x004D3B78`.

Do not cite `0x004D1148` as `AddXmlWordConfigFieldsToDic` or use it
as evidence of an XML-config population stage.

## Practical consequences for field mapping

1. There are at least three distinct maps with different value types;
   a single flat `fieldName -> Word field` mapping is not faithful to
   the native object model.
2. Word custom-document-property ordinals are stored in
   `TDocumentCProperty +4`; they are not the same thing as the XML
   field-config index returned by `GetXmlFieldInfo`.
3. Twin fields have a separate map and a two-name comparison path.
   A Writer implementation must preserve both names and the twin flag
   rather than silently flattening aliases.
4. The current evidence does not prove that the custom-property branch
   or Field.Result branch is a generic text setter. It identifies the
   dictionaries and the lookup/index dataflow, not every final COM
   property mutation.
5. Keep `letterId` separate from `LetterRegistrationNo`. Do not
   introduce global date reversal based on this evidence.

## Next proof obligations

- Resolve the exact WordXP interface/type-library declarations for the
  custom-property collection slots used by `AddCustomDocPropertiesToDic`
  and the document/property slots used by `FillImageField`.
- Trace the source of each `TDocumentCProperty.Index` and `Prop` member
  in the `FillPrintOptionForm` and `FillPrintDocFields` branches.
- Identify the actual XML-config population path for the `+0x68` and `+0x6C`
  maps; do not use the destructor at `0x004D1148` as evidence of population.
- Map `TXmlWordConfigField` / `TXmlWordConfigTwinField` member offsets back
  to XML attribute names through the true population path.
- Trace each `GetXmlFieldInfo` caller's input key and returned index into
  `FillTextField`, `FillImageField`, `FillTwinFields`, and
  `FillPrintDocFields`.
- Validate with sanitized matching Word templates, their exact
  `wordConfig`, and expected values before changing the native bridge.


## Clarification to avoid conflating the three maps

The `+0x64` map is a `TObjectDictionary` and is used by
`FillImageField` / `FillPrintDocFields` for `TDocumentCProperty`
objects. The separately named `AddCustomDocPropertiesToDic` routine
populates the XML field and twin-field maps at `+0x68` and `+0x6C`;
its disassembly does not show it inserting into `+0x64`. The producer
for `+0x64` remains to be located. This separation is important: the
three maps must not be described as one shared custom-property index.


### Destructor-body cross-check — 2026-12-08

A fresh complete TD32 procedure extraction around `0x004D12D0` resolves the
stale decorated name conflict. TD32 labels the procedure range
`0x004D1148–0x004D1453` as `AddXmlWordConfigFieldsToDic`, but Delphi VMT
`vmtDestroy` metadata and the associated RTTI method record identify the
same entry as `TWordViwer.Destroy`. The body is consistent with cleanup:

- It releases viewer-owned interfaces/resources, including members rooted at
  `+0x74`, `+0x8C`, `+0x90`, `+0x94`, `+0x98`, and `+0x9C`.
- At `0x004D12D0`, `0x004D12DB`, and `0x004D12E6`, it loads the maps at
  `self+0x64`, `self+0x68`, and `self+0x6C` respectively and calls the
  common cleanup helper `0x004010E8` on each.
- It then completes cleanup and returns through the destructor-style path.

Therefore the TD32 decorated name `AddXmlWordConfigFieldsToDic` at this
address is stale/misleading and must not be used to claim XML dictionary
population. The routine is the destructor. This is separate from
`AddCustomDocPropertiesToDic` at `0x004D1454`, which is the observed
population path for the `+0x68` and `+0x6C` maps. The `+0x64` producer is resolved; the remaining proof obligations are the
exact COM property/index/value sources and the final text setter semantics.

The extraction decoded 537 of 780 procedure bytes. The cleanup calls above
are in the decoded region; no claim is made about undecoded bytes.


## Producer and generic-helper correction — 2026-12-08

The producer of `TWordViwer +0x64` is now resolved: both `FillPrintOptionForm` and `FillPrintDocFields` insert `TDocumentCProperty` objects into this map. The TD32 labels on several generic dictionary methods were misleading. In particular, `0x004D3B78` behaves as Add, `0x004D3DF8` behaves as ContainsKey, and `0x004D34B0` behaves as GetItem. See [the full producer and method-semantics correction](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md). This supersedes the earlier statements in this report that the +0x64 producer was unresolved and that these consumers were ContainsValue/SetItem.


## +0x68 / +0x6C generic helper correction — 2026-12-08

The extended body trace supersedes the older TD32-label-only descriptions for the WordConfig and TwinField dictionaries:

- +0x68: `0x004D559C` behaves as ContainsKey; `0x004D4C54` as GetItem; `0x004D552C` as AddOrSetValue; `0x004D54E0` as TryGetValue. The application insertion call at `AddCustomDocPropertiesToDic` uses `0x004D531C`, whose body behaves as Add despite the TD32 Remove label.
- +0x6C: `0x004D6B54` behaves as ContainsKey; `0x004D620C` as GetItem; `0x004D6AE4` as AddOrSetValue; `0x004D6A98` as TryGetValue. The application insertion call uses `0x004D68D4`, whose body behaves as Add despite the TD32 Remove label.
- `AddCustomDocPropertiesToDic` populates +0x68 and +0x6C. It does not populate +0x64; the +0x64 producers are `FillPrintOptionForm` and `FillPrintDocFields`.

See [the full WordConfig/TwinField dictionary helper report](WORDCONFIG-DICTIONARY-HELPER-SEMANTICS-2026-12-08.md). Do not use the older TD32 names as semantic descriptions where this body-level correction applies.
