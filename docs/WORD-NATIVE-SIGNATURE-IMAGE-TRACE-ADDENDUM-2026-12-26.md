# Native Word signature image trace — follow-up 2026-12-26

This addendum records the completed 24-step native trace in GitHub Actions run `51987682110`, job `160738438227`, artifact `17927323260`. The trace used the checked-in `analysis-input/EmwatMethods.bpl1` and TD32 procedure bounds. Conclusions below are deliberately limited to the scanned binary/modules.


## New evidence: +0x40 assignment is an explicit interface cast

The completed signature-XML trace artifact (run `51998979859`, artifact `17932396004`) resolves helper `0x00401430` through the Delphi BPL `.idata` package-descriptor crosswalk (`tools/scan_bpl_package_imports.py`), IAT slot `0x0062EC40`, to the RTL import `@System@@IntfCast`. The generic PE import-directory view is a separate diagnostic and must not be used as a substitute for this package IAT map. This changes the interpretation of the `LoadDocument` sequence at `0x004B7936–0x004B7944`:

- `EDX` receives the XML-derived source interface held in local `[EBP-0x50]`.
- `EAX` receives the destination address `self + 0x40`.
- `ECX` receives the address `0x004B8348`, used as the IID argument to `IntfCast`.
- The helper is therefore an interface cast/store operation, not a generic property setter or a string-keyed collection assignment.

This is stronger evidence than the earlier slot-only analysis: `TWordViwer+0x40` is populated by querying/casting the source XML interface for a specific IID. The GUID at `0x004B8348` has now been decoded directly from the PE bytes as `12f16c52-65a9-4a8d-b52b-8b9945407aa3`. An exact raw-IID match in `interface-tables.md` identifies the implementing class as `TXMLWorddocumentType` (VMT `0x00474074`, interface VTable `0x00473F28`, IOffset `0x50`). Therefore `TWordViwer+0x40` is the interface queried as `TXMLWorddocumentType`; it is not the `IXMLFieldsType` collection itself. The VTable slots used by the current traces resolve directly from `0x00473F28`: `+0xAC → 0x00473D81`, `+0xC0 → 0x00473DA9`, and `+0xC4 → 0x00473DB1`. The XML workflow now traces these three concrete procedures and their bounded direct callers. Their source-level property names remain unassigned until those procedure bodies and the exact interface RTTI are reconciled. The raw UTF-16 interpretation previously printed for `0x004B8348` is invalid for this use: the address is a GUID constant, not a string.

The new workflow step `Decode TWordViwer IntfCast IID for XML interface field` decodes the 16-byte GUID and cross-references it against `interface-tables.md`. Until that artifact is available, the interface name remains unresolved. The distinct `+0x48` path and the `GetXmlFieldInfo` argument path remain separate.

## New confirmed call path detail

1. `TWordViwer.AddImagesToDoc` at `0x004C0410` receives an `IXMLFieldsType` collection and requests a node using collection slot `+0xB0` (the `GetNode` target already established in the interface map). It then passes the retrieved XML item and associated arguments to `GetCaptionItemFont` at `0x004C19C0`.
2. `GetCaptionItemFont` at `0x004C19C0` reads `paramId` from its field-item interface at `+0xC0`, compares it with the literal `signData`, reads the configured separator and encryption values, decodes candidate content, and applies the native `0x400` size gate. Payloads passing that gate are handed to `0x004C17CC` for temporary-file staging.
3. The same routine later traverses a nested XML object reachable from `[ESI+0x40]`, using repeated interface dispatches at `0x004C1D6F`, `0x004C1D9A`, `0x004C1DEC` and subsequent sites. The new trace records the concrete instruction sequences and separate collection/item VMT calls in `procedure-004C19C0.md`; it does not yet prove a stable relation between each decoded segment, a particular Word field range, and a particular cached graphic.
4. `0x004C17CC` (`Createtiff.PrintWordDoc`) creates a temporary file and writes supplied bytes. The caller supplies a `.jpg` suffix, which is not proof of payload format. Later ImageGear processing and JPEG saving are a separate transform/staging stage.
5. `FillImageField` at `0x004BC30C` remains a separate Word `Field.Result.Text` / `Range.Text` and lock/unlock path. This trace does not show it inserting or replacing an InlineShape.

## Receiver separation inside GetCaptionItemFont

A focused re-read of the complete `0x004C19C0–0x004C2B1F` procedure separates three receiver paths that must not be conflated:

1. **The field-item argument** at `[EBP+8]` is used for the native signData configuration reads. The observed calls include interface displacement `+0xC0` for the parameter identifier, `+0xB8` for the separator, and `+0xB4` for encryption. This is the path that reaches the literal comparison with `signData`.
2. **The viewer member at `[ESI+0x48]`** is passed to `GetXmlFieldInfo` at callsites `0x004C1A82` and `0x004C2329`. It is separate from the `[ESI+0x40]` traversal below.
3. **The viewer member at `[ESI+0x40]`** is dereferenced repeatedly in the nested lookup loop beginning at `0x004C1D6A`. The first observed call is through displacement `+0xC0`; the returned interface is then queried through `+0xAC`. Each iteration obtains another interface through `+0xC0`, then performs further calls through `+0xAC`, `+0xB4`, `+0xC4`, and `+0x50` on the returned objects. The loop compares values and sets a match flag; the raw callsites are present in `procedure-004C19C0.md`.

The `LoadDocument` body separately stores an XML-derived value at viewer offset `+0x40` through helper `0x00401430` at `0x004B7939`, then uses the same member in collection-like calls at `0x004B7963`, `0x004B79A4`, and `0x004B79CF`. This is a strong reason to trace the assignment helper and the string at `0x004B8348` before assigning a concrete interface name to the later `GetCaptionItemFont` receiver.

**Important boundary:** the callsite shape does not, by itself, identify the IID or prove that the `[ESI+0x40]` receiver in the nested caption loop is an `IXMLFieldsType` instance. In particular, do not name its `+0xC0` call from the TD32 method label or a slot observed on a different concrete receiver. The updated signature-XML workflow now records the `0x00401430` helper, pointer references, the `0x004B8348` and caption-string literals, and read/write references to TWordViwer offsets `+0x40` and `+0x48`.

This separates the known `signData` field-item path from the nested metadata lookup and the `GetXmlFieldInfo` path, but still does not associate a decoded segment with a specific Word field or Writer graphic.

## TDocumentCProperty correction

The new symbol inventory shows that the `TDocumentCProperty` name occurs as the value type parameter of Delphi generic dictionary/list/enumerator instantiations (for example `TDictionary<UnicodeString,TDocumentCProperty>`). The TD32 procedure list in this scan consists of those generic collection helpers; it does not expose a bounded `TDocumentCProperty` constructor/property-method set. The field-offset scan found zero bounded TD32 field accesses for this type. Therefore the previous instance-size/VMT candidate is not enough to define a property-record layout. Do not interpret offsets or assign fields to this record until a concrete allocation/initialization and read/write consumer is found.

## Word picture insertion search result

The bounded symbol and indirect-call scan found `TWordDocument.Get_InlineShapes` at `0x0042CA50`, but no direct `InlineShapes.AddPicture`, `InsertPicture`, or equivalent insertion symbol/callsite in the scanned modules. The `Get_InlineShapes` getter has no direct callers in the bounded TD32 set. This is negative evidence for the scanned code only; Word may evaluate `INCLUDEPICTURE` fields internally, or the insertion/update implementation may reside in an unscanned module or an indirect dispatch not yet resolved.

## Safety decision

- Keep production Writer graphic mutation disabled while exact segment-to-anchor association remains unproven.
- Keep duplicate/missing anchor offsets unresolved; never use UNO enumeration order as a tie-breaker.
- Do not infer signer identity or payload association from technical field names, index, ordering, byte length, or visual position.
- The two-signer UNO fixture establishes only technical field-range-to-cached-graphic association by measured document offsets. It does not identify signers and does not link decoded `signData` segments to those graphics.

## Next investigation

1. Trace the nested XML object at `[ESI+0x40]` in `GetCaptionItemFont` through its actual interface identity and concrete item/collection VTables at each dispatch.
2. Trace the decoded segment value and temporary path returned by `0x004C17CC` through ImageGear load/save to the final destination object or property.
3. Search other binaries/modules and Word's field update event path for the consumer that binds a staged image to an exact `INCLUDEPICTURE`/field anchor.
4. Only after that crosswalk exists, construct a two-signer test using explicit same-document signer metadata and exact anchor associations.

No Linux package, offline installer, or Release artifact was built or published by this trace.

## Native FillImageField and XML field-info dispatch (2026-12-27)

The successful signature XML trace artifact adds a more direct native Word field path:

- FillTextField at 0x004BC980 calls FillImageField at 0x004BC30C from two branches (call sites 0x004BC9CB and 0x004BCA10). The call is therefore part of the native per-field fill path, not merely a diagnostic or print-only helper.
- The TD32 signature for FillImageField explicitly accepts WordXP _Document and WordXP Field interface values, plus a UnicodeString, TStringList, and scalar arguments. The function makes late-bound/interface calls against the document receiver at VTable displacements +0x2F0 and +0x2EC (0x004BC504 and 0x004BC577). It also invokes methods on the supplied Field interface and returned interface objects at other displacements (+0x40, +0x20, +0x38). These displacements are recorded as call sites only; no method names are assigned without the external WordXP type-library/VTable evidence.
- The FillImageField body contains multiple validation/branch paths, then calls document dispatch methods. The current trace does not identify a direct InlineShapes.AddPicture or InsertPicture call. This supports treating FillImageField as a native image-field processing routine, but it does not yet prove which Word object/property receives the final image.
- GetXmlFieldInfo at 0x004BCA88 is a large, bounded TD32 procedure whose signature includes IXMLFieldType. Its direct callers include GetCaptionItemFont at 0x004C1A82 and 0x004C2329, GetDocFieldIndex, and FillImgFldsForPrint. The function itself also uses the Word document dispatch slots +0x2F0 and +0x2EC in its lookup/update path. Its role is XML field metadata lookup/coordination; the trace has not shown it to be the final picture insertion call.
- The previous Get_InlineShapes-labelled WordXP wrapper remains unresolved: its DispInvoke descriptor names AttachedTemplate and describes a property-put call, so its symbol name is not sufficient evidence of InlineShapes acquisition or image insertion.

### Updated investigation targets

The next CI trace now decodes the native FillImageField string/data constants (including 0x004BC6D4 through 0x004BC95C and the GetXmlFieldInfo constants around 0x004BF9A0–0x004BFBF0). The WordXP helper trace also includes TWordDocument.Get_Fields at 0x0042B55C and expands the symbol search for WordXP Fields/Field wrappers. These are intended to resolve the document-side dispatch and field collection contract; until the results are available, +0x2F0/+0x2EC remain unnamed.

### Safety boundary

Neither the FillImageField call chain nor GetXmlFieldInfo currently proves a one-to-one mapping from a decoded signData segment to a particular Word Field and Writer graphic. Keep the production Writer mutation disabled. The accepted-path segment ordinal remains distinct from Word Fields collection position and Writer twin occurrence; signer identity remains unknown unless explicit same-document metadata and exact field-anchor association agree.

## WordXP Document wrapper cross-check (2026-12-27)

The expanded WordXP helper artifact provides the body of TWordDocument.Get_Fields at 0x0042B55C. It obtains the default _Document interface through 0x0042ABA0, then invokes that interface at VTable displacement +0x80 and stores the returned interface. This is direct evidence for the wrapper's Fields-property dispatch slot; it does not name the high-offset document dispatches used elsewhere in FillImageField.

The same artifact re-traces TWordDocument.Get_InlineShapes at 0x0042CA50. That wrapper constructs a generic DispInvoke call using the descriptor at 0x0042CACC rather than calling an InlineShapes getter slot. The descriptor has already been decoded in the earlier trace as an AttachedTemplate property-put operation. Therefore the TD32 symbol Get_InlineShapes is not reliable evidence that this code acquires the InlineShapes collection.

The bounded direct-caller scan for Get_Fields at 0x0042B55C found no immediate callers. This is a bounded negative result only; virtual/indirect calls or callers outside the scanned module set remain possible.

### Implication for FillImageField

FillImageField's document receiver calls at +0x2F0 and +0x2EC remain unresolved and are distinct from the verified Fields-property slot +0x80. Do not identify either high-offset call as Fields, InlineShapes, AddPicture, or InsertPicture based on proximity or slot displacement. The WordXP helper workflow now retains the method bodies and symbol index needed to continue the exact type-library dispatch crosswalk.

## AddImagesToDoc: direct bridge between Word Fields and XML field items (2026-12-27)

The native trace now identifies AddImagesToDoc at 0x004C0410 as a direct caller of GetCaptionItemFont at 0x004C19C0 (call site 0x004C048C). Its TD32 signature includes a WordXP Fields interface and an IXMLFieldType interface parameter. Its only bounded direct caller is GetDocFieldIndex at 0x004C0A5D. GetDocFieldIndex is itself called by TWordViewer.GetDocFieldName at 0x004BBB2B.

This is the strongest native-side bridge found so far: the Word Fields collection traversal and XML field-item lookup converge in GetDocFieldIndex, which calls AddImagesToDoc; AddImagesToDoc then calls GetCaptionItemFont, the routine that selects paramId=signData, reads separator/encryption metadata, decodes segments, and hands qualifying image bytes to the temporary-file/ImageGear path.

AddImagesToDoc also calls a method on its WordXP Fields receiver at VTable displacement +0xB0 (0x004C0452), converts the returned value, and compares it with the embedded constant at 0x004C0510 before taking the GetCaptionItemFont branch. The property/method name and selector string are not assigned until the new literal-decoding artifact is available. Preserve the branch as an observed condition only; do not infer its semantic meaning from the displacement or TD32 symbol.

### What this establishes—and what it does not

- Established: GetDocFieldIndex -> AddImagesToDoc -> GetCaptionItemFont is a direct, statically bounded call chain.
- Established: AddImagesToDoc carries both a WordXP Fields interface and an IXMLFieldType interface in its declared signature.
- Not yet established: the exact identity of the Word Fields member returned at +0xB0, the meaning of the 0x004C0510 selector, or the exact argument-level association between a particular IXMLFieldType item and a particular Word Field object.
- Not yet established: which final Word object/property receives the image bytes after ImageGear processing, or how that destination maps to the Writer graphic anchor.

The latest workflow now traces AddImagesToDoc itself and decodes its selector/log literals at 0x004C04DC, 0x004C0510, and 0x004C052C, alongside the signData/signText literals. The next mapping must bind the XML field item's explicit id to the same-document Word Field selection without using collection order or technical twin names as a substitute.

## Active Word field matching stage (2026-12-27)

GetDocFieldIndex at 0x004C0550 iterates a WordXP Fields interface. Its bounded body reads the collection through VTable displacement +0x28, obtains per-item objects through +0x38, and queries additional per-item properties through +0x28 and +0x1C. It converts a string from the Word Field object and passes it to FindFieldInActiveFields at 0x004BC170. When the matching branch is taken, it obtains XML field information through GetXmlFieldInfo and later calls AddImagesToDoc at 0x004C0410.

FindFieldInActiveFields receives a UnicodeString and performs bounded string operations through helpers 0x00401398 and 0x00401388 using embedded constants at 0x004BC23C, 0x004BC260, and 0x004BC274. These constants are now included in the literal-decoding workflow. Until their exact values and the source Word Field property are confirmed, the match key is not named as a field code, bookmark, identifier, or INCLUDEPICTURE expression.

This provides a concrete staged route: Word Fields collection -> per-item Word Field properties -> FindFieldInActiveFields string match -> GetXmlFieldInfo / IXMLFieldType -> AddImagesToDoc -> GetCaptionItemFont. It is still not a same-document identity proof: the precise Word Field property and its equality relationship to the XML field id remain pending, as does the final Word picture destination and Writer anchor association.

## TCaptionItem is not the raw IXMLFieldType interface (2026-12-27)

GetCaptionItemFont is TD32-typed with a TCaptionItem argument. Its receiver uses virtual/interface calls at +0xC0 for the paramId comparison, +0xB8 for the separator, and +0xB4 for encryption. These offsets must not be attributed to IXMLFieldType:

- In the verified IXMLFieldType VTable, +0xB4 is Set_Encryption, +0xB8 is Set_Separator, and +0xC0 is Set_ParamId. The corresponding getters are at different slots (+0xCC for Get_Encryption, +0xD0 for Get_Separator, +0xD8 for Get_ParamId).
- Therefore the TCaptionItem receiver consumed by GetCaptionItemFont is not a raw IXMLFieldType pointer with the standard IXMLFieldType VTable. An intermediate TCaptionItem representation/wrapper is present between XML field-item metadata and the signData decoder.
- GetCaptionItems at 0x004C2B20 has a dynamic-array-of-TCaptionItem signature and copies eight dwords (32 bytes) per input item into its local record before populating an image/caption object. The Delphi VMT scan finds no TCaptionItem VMT candidate, consistent with a record/dynamic-array element rather than a class instance.

The XML collection-to-item chain is now verified through IXMLFieldsType -> IXMLFieldType. The separate conversion from IXMLFieldType to TCaptionItem, and the exact source of the three TCaptionItem getter slots, remain unresolved. Do not pass an IXMLFieldType object directly to GetCaptionItemFont or map its VTable slots by matching numeric offsets.

## Qualification: second XML FieldType interface is a separate candidate (2026-12-27)

The slot mismatch above is established only against the WordConfigRequestXML IXMLFieldType IID cbe7001d-902b-4edd-80a7-048e49c6bbd6. The same BPL also contains a separate WordRequestXML TXMLFieldType implementation at VMT 0x00617854, IID d9fbc309-e026-431e-a640-0b7476f0ef44, with a different interface VTable at 0x00617704. The two module-specific interfaces must not be conflated.

The expanded Delphi interface tracer now samples 60 slots for both TXMLFieldType implementations (and the related XML field classes), rather than only the first 20. The next artifact will determine whether the WordRequestXML interface's +0xB4/+0xB8/+0xC0 slots match the TCaptionItem calls. Until then, the accurate statement is: GetCaptionItemFont's receiver does not match the WordConfigRequestXML IXMLFieldType VTable at those offsets; the WordRequestXML TXMLFieldType candidate remains open.

The 32-byte TCaptionItem dynamic-array record still has no class VMT candidate, so it may contain an interface reference rather than being a class instance. The record-to-interface field offset and actual IID are not yet proven.

## Clarification: TCaptionItem copy width is not yet a proven record size

The 4C2B20 body copies eight dwords from the input pointer into a local block and then consumes those values separately. This is consistent with a 32-byte TCaptionItem record, but the copy width alone does not prove that it is one record rather than a packed group of values. Likewise, the current VMT scan's failure to find a TCaptionItem class VMT is a bounded negative result, not proof that the runtime receiver is not an object/interface wrapper. Keep the runtime receiver identity and exact record layout open until the full caller data flow and RTTI/type evidence agree.

## Receiver contract exposed by AddImagesToDoc and GetCaptionItemFont (2026-12-27)

The completed native-image literal trace resolves the AddImagesToDoc selector at 0x004C0510 as the UTF-16LE string image/*. At 0x004C0452, AddImagesToDoc calls VTable slot +0xB0 on ESI (the same receiver later passed as the first stack argument to GetCaptionItemFont), converts the returned value to a string, and compares it with image/*. Only the matching branch calls GetCaptionItemFont at 0x004C048C.

GetCaptionItemFont then calls slots +0xC0, +0xB8, and +0xB4 on that same receiver to obtain the value compared with signData, the separator, and the encryption value respectively. Therefore this receiver's observable contract is a field-metadata interface with at least these getters:

- +0xB0 -> mimetype (returned value compared with image/*)
- +0xB4 -> encryption
- +0xB8 -> separator
- +0xC0 -> paramId (compared with signData)

This receiver contract matches the expected shape of the separate WordRequestXML TXMLFieldType interface (IID d9fbc309-e026-431e-a640-0b7476f0ef44), not the WordConfigRequestXML IXMLFieldType interface whose same numeric slots are setters. The exact WordRequestXML VTable target-to-method crosswalk is being checked with the expanded 60-slot interface artifact; until that artifact confirms it, retain this as a receiver-contract match rather than an asserted IID identity.

The AddImagesToDoc signature also carries a distinct WordConfigRequestXML IXMLFieldType parameter. This indicates two separate XML field-item domains participate in the bridge: the receiver used for mimetype/paramId/separator/encryption, and a separate configuration field interface. Do not merge their IDs or assume their interface identities are interchangeable.

## signData segment-to-temporary-file writer (2026-12-27)

The completed native trace confirms that GetCaptionItemFont calls the bounded helper at 0x004C17CC twice (call sites 0x004C1BD9 and 0x004C1CAA). Its TD32 symbol is Createtiff.PrintWordDoc(UnicodeString). The helper obtains a temporary path through 0x00454B9C using a constant at 0x004C1924, then creates/uses a stream object and writes the supplied decoded string bytes through an indirect stream method at +0x10. It returns a Boolean status and the generated path to GetCaptionItemFont.

GetCaptionItemFont stores the returned path in its local temporary-path variable and then passes it to the image object at TWordViewer+0x24 through VTable slot +0x3C. The exact image-object method name and the final Word destination remain unresolved. The current trace therefore establishes the decoded signData -> temp-path -> file-stream write -> image-object load boundary, but not the later Word picture insertion.

The filename/template and log constants at 0x004C1924, 0x004C193C, 0x004C1970, and 0x004C1998 are now included in the next workflow artifact. Their exact strings, including the file extension, are intentionally not inferred from the earlier .jpg suffix observation until the new raw constant decode is available.


## TWordViewer+0x48 is the WordXP Document interface (2026-12-27)

The previously distinct TWordViewer member +0x48 can now be typed from independent procedure signatures and event comparisons. TWordViewer.FillPrintDocFields at 0x004CB638 has the TD32 signature WordXP._Document plus WordXP.Fields; its caller GetDocFieldName passes TWordViewer+0x48 as the document argument. WordAppDocumentBeforeSave at 0x004CD154 and WordAppNewDocument at 0x004CD54C compare their incoming WordXP._Document interface against TWordViewer+0x48. This establishes +0x48 as the active WordXP Document COM interface, distinct from the XML root interface at +0x40.

Consequently, GetCaptionItemFont's call to GetXmlFieldInfo at 0x004C1A82 / 0x004C2329 passes the active WordXP Document interface through EDX. GetXmlFieldInfo coordinates Word document field state with a separate WordConfigRequestXML IXMLFieldType argument; +0x48 is not itself the XML field-item interface. This clarifies the three separate objects in the native path: root XML document at +0x40, active WordXP Document at +0x48, and the field-metadata receiver passed as TCaptionItem to AddImagesToDoc/GetCaptionItemFont.

## FillImageField storage-path log literals (2026-12-27)

The literal-decoding artifact also recovered these native log strings from the FillImageField/GetCaptionItemFont region: `field value stored on Field.Result.Text area.`, `field value stored in CustomDocumentProperties[%d]`, `image[%d] added.`, and `No sign data. but calling (FillImageField) for clearing image fields area completed.` These messages show that the native implementation contains distinct field-result/custom-property storage paths and an explicit no-signData clearing branch. They are log evidence only; they do not prove that the signature image bytes are finally inserted through Field.Result.Text or CustomDocumentProperties, and the clearing behavior is not being reproduced in Linux while the mapping remains unresolved.

## Strong VTable match: TXMLCaptionType is the native signData receiver candidate (2026-12-27)

The expanded 60-slot interface artifact resolves a better candidate than either TXMLFieldType interface. WordConfigRequestXML.TXMLCaptionType has IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d, VTable 0x004765BC, and IOffset 0x70. Its VTable entries at the exact native call displacements are:

| Slot | VTable target | Native observed use |
|---:|---:|---|
| +0xB0 | 0x0044B650 | AddImagesToDoc reads value and compares with image/* |
| +0xB4 | 0x0044B640 | GetCaptionItemFont reads encryption value |
| +0xB8 | 0x0044B630 | GetCaptionItemFont reads separator |
| +0xC0 | 0x0047A598 | GetCaptionItemFont reads value compared with signData |

This is an exact slot-shape match to the receiver contract observed in AddImagesToDoc/GetCaptionItemFont. In contrast, WordRequestXML.TXMLFieldType has setter methods at +0xB0/+0xB4/+0xB8 and Get_Mimetype at +0xC0, so it is not a direct match for this receiver and is no longer the leading candidate.

The remaining proof step is object provenance: trace the output of GetXmlFieldInfo / the TXmlWordConfigField lookup through GetDocFieldIndex into AddImagesToDoc's first stack argument and verify that it is the TXMLCaptionType interface (IID b0fdd711...). The workflow now traces the three generic XML getter targets (0x0044B630/640/650) and the custom +0xC0 target 0x0047A598 to resolve their exact method bodies and property names. Until the provenance edge is confirmed, describe TXMLCaptionType as the exact VTable-shape match and leading receiver candidate, not yet as a fully proven object identity.

## TXMLCaptionsType collection candidate and item-return path (2026-12-27)

The same wide VTable artifact identifies WordConfigRequestXML.TXMLCaptionsType as a separate collection interface: IID 59ea4a02-3e68-4a6d-b795-8adf354fcf67, VTable 0x00476218, IOffset 0x70. Its tail methods at +0xC0, +0xC4, +0xC8, +0xCC, and +0xD0 dispatch to 0x0047A25C, 0x0047A3AC, 0x0047A31C, 0x0047A450, and 0x0047A4B8 respectively. The adjacent TXMLCaptionType item interface has IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d and the exact native signData receiver slot shape documented above.

This provides a plausible collection-to-item route for the TCaptionItem receiver: TXMLCaptionsType -> TXMLCaptionType. The five collection target bodies are now included in the native XML trace to determine which method returns an item and to verify the returned IID by its IntfCast bytes. Until that is complete, the collection-to-item relationship is a trace target, not yet a confirmed runtime assignment.

## Image object load/save receiver at TWordViewer+0x24 (2026-12-27)

After PrintWordDoc writes the decoded segment to its temporary file, GetCaptionItemFont loads the returned path through the object stored at TWordViewer+0x24 using VTable slot +0x3C. The receiver's concrete class and the +0x3C method name have not yet been proven. The next trace expands TWordViewer field-reference scanning to include +0x24 and adds ImageEn classes (TImageEnIO, TImageEnView, TImageEnProc, TImageEnMIO) to the Delphi VMT/symbol inventory, alongside LoadFromFile/SaveToFileJpeg/SaveToFile method searches.

The method is not named LoadFromFile solely from its path argument; it remains an unresolved image-object slot until the VMT and target body are matched.

### Class/interface offsets for the caption collection and item

- `TXMLCaptionType`: class VMT 0x00476704; interface-table pointer 0x0047E4D8; IOffset 0x70; IXMLCaptionType VTable 0x004765BC; IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d.
- `TXMLCaptionsType`: class VMT 0x00476368; interface-table pointer 0x0047E3A0; IOffset 0x70; IXMLCaptionsType VTable 0x00476218; IID 59ea4a02-3e68-4a6d-b795-8adf354fcf67.

The interface pointers are therefore adjusted by +0x70 from their concrete class instances. Any provenance trace must distinguish the class-instance pointer, the adjusted interface pointer, and the `TCaptionItem` value passed to the Wordviewer routine.

## Native same-document signText-to-image-field comparison discovered (2026-12-27)

The full GetCaptionItemFont body exposes a second, independent traversal after the image payload is loaded. It enumerates a collection obtained from TWordViewer+0x40 through root-interface slot +0xC0; it obtains the collection count through +0xAC and each item through collection slot +0xC0. For each item it calls item slot +0xAC and compares the returned string with the literal `signText` at 0x004C287C. When that comparison matches, it calls item slot +0xB4 and compares the returned string with item slot +0xAC on the current TCaptionItem receiver.

This is a native same-document value-to-value join, not an ordering heuristic: a `signText` item property is compared directly with a property of the current image/caption item. The leading interpretation is `signText.fieldId == imageItem.id`, because the two compared values are read from the signText item and the current TCaptionItem respectively, and the code uses the explicit `signText` discriminator. The exact attribute keys returned by +0xAC and +0xB4 are still pending the helper-body trace, so the fieldId/id labels remain provisional until 0x0044B648 and 0x0044B640 are decoded.

The interface-table evidence fits this traversal: TXMLCaptionsType has collection slots +0xAC/+0xC0, while TXMLCaptionType has item slots +0xAC/+0xB4 and the MIME/encryption/separator/paramId accessors used by AddImagesToDoc/GetCaptionItemFont. The next trace also checks the IntfCast GUIDs at the root +0xC0 and collection +0xC0 boundaries to prove the concrete collection and item IIDs.

This is the first native evidence of the exact same-document metadata join needed for signature ownership. It does not yet identify the final Writer graphic anchor; that remains a separate mapping stage. No Writer graphic is modified based on this finding until the raw property names and both IID transitions are confirmed.

## Correction: signText collection is TXMLOptionalattributesType, not TXMLCaptionsType (2026-12-27)

The raw root getter trace resolves the collection used by GetCaptionItemFont. TWordViewer+0x40 VTable slot +0xC0 dispatches to TXMLWorddocumentType.Get_Requestedtypes at 0x00477A34; its raw UTF-16LE key is `optional-attributes`, and its IntfCast IID is b45cd017-bc56-4543-af3f-78feb12719d8. The class/interface table identifies that IID as TXMLOptionalattributesType (class VMT 0x00475538, interface VTable 0x004753F0, IOffset 0x70).

Therefore the collection enumerated at 0x004C1D67 is TXMLOptionalattributesType, not TXMLCaptionsType. Its +0xAC slot supplies the count, and its item-dispatch tail is +0xC0 -> 0x00478DFC, +0xC4 -> 0x00478EA0, +0xC8 -> 0x00478F08. Those three bodies are now added to the XML trace to identify the exact item-return method and its IntfCast IID.

The previously documented TXMLCaptionsType interface (IID 59ea4a02-3e68-4a6d-b795-8adf354fcf67) is a distinct collection and is not the collection returned by the root `optional-attributes` property. Its presence remains valid, but it is no longer the leading source for the signText traversal.

TXMLCaptionType (IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d) remains the leading item-interface candidate because its +0xAC/+0xB4/+0xB0/+0xB8/+0xC0 slot shape matches the exact calls in GetCaptionItemFont/AddImagesToDoc. The TXMLOptionalattributesType item-dispatch IID must confirm or reject that candidate before it is treated as the proven item type.

## Nested signText item traversal after field-id match (2026-12-27)

After the signText discriminator and the value-to-value join, GetCaptionItemFont continues through the matched optional-attribute item. It calls item slot +0xC4 to obtain a nested interface, calls +0xC4 again on that returned object, and obtains a count through +0xAC. It then enumerates nested entries through +0xC4/+0xC0 and tests a Boolean-like value through +0x50. In the same routine, the nested count is compared with a count obtained from the current image object at TWordViewer+0x24.

This is a further native relationship between the matched signText metadata and the image object, but the nested interface IID, exact collection semantics, and the meaning of the +0x50 Boolean are not yet proven. The current trace includes TXMLCaptionType +0xC4/+0xC8 targets (0x0047A63C/0x0047A6A4); the next step is to decode their returned interface IIDs and follow the nested collection's item methods before assigning signer-specific meaning.

## Python join key review is gated on raw XML attribute keys

The current Python `_inspect_sign_text_fields` candidate join compares `signText.fieldId` with the image field's explicit `fieldId` attribute. The native disassembly instead compares the value returned by optional-attribute item slot +0xB4 with the value returned by the current TCaptionItem slot +0xAC. If the generic XML helpers resolve these to `fieldId` and `id` respectively, the correct parser join will be `signText.fieldId` -> image field XML `id` (WordConfigField.field_id), not image field `fieldId`. That change is intentionally deferred until the 0x0044B640/0x0044B648 helper bodies and collection/item IID transitions confirm the raw attribute keys. The current parser remains candidate-only and no signer identity is assigned.

## Join-key refinement from the captured XML shape (2026-12-27)

The existing parser/test fixture shows the native-style XML shape explicitly: an outer `<signText>` element contains the logical field identifier as its text (for example `SignOfSender`), and a nested `<signText>` child contains the caption text. The corresponding image `<field>` carries a separate explicit `fieldId="SignOfSender"` attribute while its XML `id` contains the technical Start/End twin name.

Accordingly, the most plausible reading of the native comparison is now `outer signText text/value == image TCaptionItem.fieldId`, not `signText.fieldId == image XML id`. In the disassembly, the optional-attribute item property at +0xB4 is compared directly with the current TCaptionItem property at +0xAC; the XML fixture and current parser map those values to the outer signText identifier and explicit image fieldId respectively. The earlier XML-id alternative is a rejected speculation unless the forthcoming raw helper trace proves otherwise.

The current Python parser already extracts the outer signText text as a fallback identifier and matches it only to the image field's explicit `fieldId` attribute; it does not derive signer identity from the technical Start/End twin name or array order. Keep that behavior candidate-only until the collection +0xC0 return IID and the +0xAC/+0xB4 helper property keys are confirmed.

## Working XML object graph for signText and nested caption items

The control flow suggests the two collection interfaces play different roles rather than competing as alternative roots:

1. Root TXMLWorddocumentType slot +0xC0 returns TXMLOptionalattributesType for the `optional-attributes` property (IID b45cd017-bc56-4543-af3f-78feb12719d8).
2. The root collection's +0xC0 item method (0x00478DFC) is expected to return a TXMLCaptionType-like item. The GetCaptionItemFont loop calls item +0xAC and compares it with `signText`, then calls item +0xB4 and compares it with the current image TCaptionItem's +0xAC value.
3. After the value match, the routine calls the matched item's +0xC4 method (0x0047A63C), then treats the returned interface as a collection: it calls +0xAC for a count and enumerates nested entries. The VTable shape of TXMLCaptionsType (IID 59ea4a02-3e68-4a6d-b795-8adf354fcf67) is a plausible match for this nested collection.
4. The nested TXMLCaptionsType collection's +0xC0/+0xC4/+0xC8/+0xCC/+0xD0 methods are the targets 0x0047A25C/0x0047A3AC/0x0047A31C/0x0047A450/0x0047A4B8, which are now being traced to identify signer/caption item enumeration.

This graph fits the observed XML fixture shape: an outer signText element carries the logical image-field identifier as its text, while nested signText/caption children carry caption text and formatting. It also explains why the native code compares the outer signText value to a property on the image item, then traverses a nested caption collection. Treat the item IIDs and exact property names as pending until the 0x00478DFC and 0x0047A63C bodies are decoded.

## TXMLAttributeType ruled out as the direct optional-attribute item receiver

The expanded VTable table shows that WordConfigRequestXML.TXMLAttributeType has setter targets at +0xAC/+0xB0/+0xB4/+0xB8, so it does not match the native code's use of +0xAC and +0xB4 as value-returning calls on the signText item. TXMLCaptionType remains the leading item-interface candidate because its +0xAC/+0xB0/+0xB4/+0xB8 entries dispatch to the generic XML value helpers 0x0044B648/0x0044B650/0x0044B640/0x0044B630, matching the native getter call pattern.

The most coherent object graph is therefore: root optional-attributes collection -> TXMLCaptionType signText item -> nested TXMLCaptionsType collection via item +0xC4 -> TXMLCaptionType caption items via nested collection item dispatch. The image field currently processed by AddImagesToDoc/GetCaptionItemFont is also a TXMLCaptionType-like item, with +0xB0/+0xB4/+0xB8/+0xC0 supplying the image MIME, encryption, separator, and signData parameter values. This graph is a VTable-based working model; the collection +0xC0 return IID (0x00478DFC) and item +0xC4 return IID (0x0047A63C) remain the final confirmation points.

## Additional TXMLCaptionType Get_Item symbol

The expanded WordXP symbol index contains `WordConfigRequestXML.TXMLCaptionType.Get_Item(Integer)` at 0x0047A52C. This method is now included in the native XML trace with its callers because it may participate in the nested caption-item enumeration. Its role is not assigned from the symbol name alone; the body and caller argument flow must establish whether it is a collection accessor or a separate helper.


## PR-head reconciliation — 2026-12-29: JPEG path list and direct Word insertion

The fresh PR-head artifacts are `emwat-signature-xml-trace` (run `52507986594`, artifact `18141676828`) and `imageenio-helper-crosswalk` (run `52507986604`, artifact `18141731174`). They refine the older bounded-scan note above; the earlier statement that no direct AddPicture callsite was found is superseded for the newly traced `GetXmlFieldInfo` body.

### Confirmed Word-side consumer

- TD32 identifies `0x004BCA88–0x004BFC17` as `TWordViwer.GetXmlFieldInfo`.
- Within its per-item loop, the input interface at `[EBP+0x10]` supplies a count through VMT displacement `+0x14` (`0x004BECD8`) and an indexed string through displacement `+0x0C` (`0x004BED33`). The exact interface type/slot semantic crosswalk for this receiver must remain tied to this concrete runtime receiver; do not borrow slot names from another XML interface.
- The returned string is copied to `[EBP-0x53C]` and pushed as the `FileName` argument before `Range.Get_InlineShapes` at `0x004BED60` and `InlineShapes.AddPicture` at `0x004BED74`. The Office 10 typelib crosswalk confirms Range `Get_InlineShapes` slot `+0x164` and InlineShapes `AddPicture` slot `+0x34`; the returned collection is `[EBP-0x544]` and the AddPicture result is `[EBP-0x10]`.

### Newly isolated JPEG destination producer

- In `GetCaptionItemFont` (`0x004C19C0`), the class reference imported at IAT `0x0062F810` is `System.Classes.TStringList`; the method constructs a local instance at `0x004C1AC2–0x004C1ACC`.
- The list count is read through displacement `+0x14` (`0x004C207B–0x004C2080`), and each indexed UnicodeString is read through displacement `+0x0C` (`0x004C209A–0x004C209F`, repeated at `0x004C2246–0x004C224B`).
- `GetCaptionItemFont` passes the indexed string as `EDX` to `ProcessWords` at `0x004C2259`. `ProcessWords` stores that value at `[EBP-0x1C]` and passes it to `TImageEnIO.SaveToFileJpeg` at `0x004C5684`. Thus each local TStringList entry is the destination filename for a JPEG save.
- The same `GetCaptionItemFont` body calls `Createtiff.PrintWordDoc` (`0x004C17CC`) with a temporary path held at `[EBP-0x0C]` and, on success, passes that path to the local TStringList receiver through displacement `+0x3C` (`0x004C1BFC` and `0x004C1CCD`). The call shape is consistent with adding the generated path to the list; until the exact TStringList VMT slot map is independently recovered, the `+0x3C` method name is intentionally left unassigned.

### Remaining bridge — deliberately unresolved

The current artifacts now establish both ends independently: `GetCaptionItemFont` builds a per-call list of JPEG destination paths, while `GetXmlFieldInfo` enumerates filename strings and passes them to Word `AddPicture`. They do **not yet** prove that the interface collection enumerated by `GetXmlFieldInfo` is populated from that exact local TStringList, nor that each item remains paired with its originating decoded `signData` segment and Word field descriptor. The call at `0x004C2329` and the object method at `0x004C2316` are the next bridge to resolve, preserving the original field/descriptor key across the call.

No production Writer graphic mutation is enabled. No Linux package, offline installer, merge, or release was produced by this trace.

## 2026-12-29 follow-up: separate the local JPEG list from the GetXmlFieldInfo receiver

A register/stack re-read of the complete `GetCaptionItemFont` body corrects a potentially misleading proximity-based interpretation:

- `[EBP-0x24]` is the local `TStringList` constructed at `0x004C1AC2–0x004C1ACC`. Its `Count` and indexed-string reads are the `+0x14` and `+0x0C` dispatches at `0x004C207B–0x004C209F` and `0x004C2246–0x004C224B`. Each indexed string is passed as `EDX` to `ProcessWords` (`0x004C2259`), then used as the JPEG destination in `SaveToFileJpeg` (`0x004C5684`).
- The path from `Createtiff.PrintWordDoc` (`0x004C17CC`) is passed to the `[EBP-0x24]` receiver at `+0x3C` (`0x004C1BFC` / `0x004C1CCD`). The call is consistent with appending a path to the list; its exact virtual method name remains unassigned pending a class/VMT crosswalk.
- `[EBP-0x18]` is a different value: it is saved directly from incoming `EDX` at the procedure prologue (`0x004C19D9`). The virtual calls at `0x004C1A43`, `0x004C1A72`, `0x004C22D8`, and `0x004C2316` use this receiver, **not** the local `TStringList` at `[EBP-0x24]`.
- At `0x004C2316`, the method called through `[EBP-0x18]`/VMT `+0x38` is followed by `GetXmlFieldInfo` at `0x004C2329`. The latter receives `EDX=[ESI+0x48]` and `ECX=[EBP-0x114]`. The value at `[EBP-0x114]` is prepared through the `[EBP-0x18]` path; it is not shown being fetched from the JPEG `TStringList`.
- The earlier `GetXmlFieldInfo` call at `0x004C1A82` follows the same separate receiver path. Therefore the AddPicture filename collection consumed inside `GetXmlFieldInfo` is not yet proven to be the local JPEG path list. The two paths must remain separate until a producer/consumer data-flow edge is found.

### Next bounded trace

Trace the concrete type and `+0x38` method of the incoming `[EBP-0x18]` receiver, then trace the origin of `[EBP-0x110]` / `[EBP-0x114]` and the `[ESI+0x48]` member passed to `GetXmlFieldInfo`. Preserve the exact field/segment key through these calls. Do not infer identity from equal list indices or adjacent callsites.

This correction supersedes any reading of the previous section that might imply `0x004C2316` is a call on the local JPEG `TStringList`. It does not change the confirmed `ProcessWords → SaveToFileJpeg` path or the confirmed `GetXmlFieldInfo → InlineShapes.AddPicture` callsite.

## 2026-12-29 follow-up: trace the formal TCaptionItem argument path to GetXmlFieldInfo

The complete TD32 signature for `GetCaptionItemFont` names its incoming `EDX` parameter as `TCaptionItem` (`@Wordviewer@TWordViwer@GetCaptionItemFont$qqrrx23Wordviewer@TCaptionItem21Wordviewer@TDirectionf`). The prologue saves that value at `[EBP-0x18]`. This narrows the previous unresolved receiver without assigning an unsupported concrete class or method name:

- The calls at `0x004C1A43`, `0x004C1A72`, `0x004C22D8`, and `0x004C2316` all load the first dword through the saved `TCaptionItem` argument and dispatch virtual/interface slot `+0x38`. The exact type of that first dword and the slot's declared member remain unresolved; the trace must not label it as a TStringList method.
- At `0x004C1A72`, the call's output interface is held in `[EBP-0x40]`; the next instructions pass that value in `ECX` to `GetXmlFieldInfo` at `0x004C1A82`. At the later call, the corresponding output is `[EBP-0x114]`, passed in `ECX` to `GetXmlFieldInfo` at `0x004C2329`. Thus the XML-field receiver consumed by these GetXmlFieldInfo calls is produced through the incoming TCaptionItem dispatch path.
- `AddImagesToDoc`'s TD32 signature independently includes an `IXMLFieldType` parameter, and its call at `0x004C048C` passes that argument (saved as `ESI=[EBP+8]`) into `GetCaptionItemFont`. Inside `GetCaptionItemFont`, this explicit `[EBP+8]` interface is separately used for the signData/optional-attribute traversal. Keep it distinct from the XML-field interface output by the TCaptionItem slot `+0x38` call.
- The confirmed downstream consumer remains `GetXmlFieldInfo`: its input collection is enumerated with count dispatch at `+0x14` and indexed-string dispatch at `+0x0C`; the returned filename is passed to `Range.Get_InlineShapes` / `InlineShapes.AddPicture` at `0x004BED60/0x004BED74`.
- This closes the provenance of the `GetXmlFieldInfo` receiver to the TCaptionItem dispatch boundary, but **does not** prove that the local JPEG list `[EBP-0x24]` is that collection, nor that the JPEG saved by `ProcessWords` is the same filename later supplied to AddPicture. The producer-to-consumer path join and the Writer graphic-anchor association remain open.

The active PR-head ImageEnIO and XML trace workflows are also extending this boundary: the ImageEnIO run is resolving the list/VCL methods and bitmap/canvas/font helpers; the XML run is tracing the interface accessor bodies and Word image-field update routines. Their in-progress status is not treated as validation until artifacts are completed and reviewed.

No production code or Writer mutation was changed by this documentation update.


## 2026-12-29 trace-artifact review: TCaptionItem layout and ABI caveat

Two completed parallel trace artifacts add a necessary qualification to the preceding hand-off note:

- The StrToAlign/Range-bound trace run `52517339922` completed successfully and produced artifact `18144090299`. Its TD32 record metadata identifies `TCaptionItem` as a 0x20-byte record. `GetCaptionItems` (`0x004C2B20`) copies eight dwords from its EDX input into a local 0x20-byte record. The field table identifies six string fields (`fontNameRTL`, `fontNameLTR`, `fontStyleRTL`, `fontStyleLTR`, `fontSizeRTL`, `fontSizeLTR`), `Align` at 0x18, `VAlign` at 0x19, and `Text` at 0x1C.
- The TD32 symbol for `GetCaptionItemFont` labels its EDX formal parameter as `TCaptionItem`; however, the observed slot-`+0x38` dispatch through the first dword of that saved value is not yet reconciled with the 0x20-byte record layout (whose first field is `fontNameRTL`). The direct call from `AddImagesToDoc` also requires a complete caller/callee register and stack reconciliation before assigning runtime object identity to the EDX value. Therefore the prior section establishes the TD32 formal label and data-flow boundary only; it does **not** prove that the first dword is a class VMT or that slot `+0x38` is a named TCaptionItem method.
- The ImageEnIO helper crosswalk run `52517340028` completed successfully and produced artifact `18142838843`. The expanded VMT scan did not find verified VMT candidates for `TStringList`, `TStrings`, `TImageEnIO`, `TImageEnMIO`, `TBitmap`, `TCanvas`, or `TFont`. Consequently the local-list `+0x3C` call remains unassigned, and this artifact does not provide a verified bitmap/canvas/font method crosswalk. The direct import evidence for `TImageEnIO.SaveToFileJpeg` remains valid.
- The ImageEnIO artifact also traces the separate `letterImages` file-generation path. It remains a separate TIFF/print-document path and is not used as evidence for the `signData` → `ProcessWords` JPEG pipeline.

The XML field trace run `52517340082` was still in progress at artifact review, currently tracing `LoadDocument` collection-versus-field interface dispatch; its later XML accessor and Word image-field update steps are not yet claimed. The LibreOffice UNO run `52517340284` still had no job records, so there is no new Writer integration result. No production behavior was changed.


## 2026-12-29 TWordViwer VMT field crosswalk: SignData gate and document receiver

The completed TWordViwer VMT artifact `18142868405` identifies the concrete class VMT at `0x004B10A4`, instance size `0x11C`, and its field table. The relevant offsets are now grounded by field names:

- `EmwatDocument` is at `+0x48`.
- `FieldsList` is at `+0xE8`, `ImgFieldsList` at `+0xEC`, and `SignData` at `+0xF4`.

This resolves two previously generic offsets in `GetCaptionItemFont`:

- `ESI=EAX` is the TWordViwer instance. The test at `0x004C1A18` (`cmp [ESI+0xF4],0`) is specifically a `SignData` presence test, not an arbitrary object-state check.
- At the `GetXmlFieldInfo` calls `0x004C1A82` and `0x004C2329`, `EDX=[ESI+0x48]` is the `EmwatDocument` field. Thus the document receiver passed to GetXmlFieldInfo is now identified.

The early branch at `0x004C1A12–0x004C1A82` checks the explicit `[EBP+8]` XML collection count; when that count is zero it also checks `SignData`. If both are empty, execution calls `GetXmlFieldInfo` directly and returns. If either the collection is nonempty or `SignData` is present, execution enters the local JPEG-list / `ProcessWords` path. This ties the rasterizer branch to the SignData field without claiming that the JPEG list is the later AddPicture filename collection.

Keep the three inputs separate: (1) the explicit `IXMLFieldType` argument from `AddImagesToDoc`, passed as `GetCaptionItemFont[EBP+8]`; (2) the `EmwatDocument` object passed as `GetXmlFieldInfo` EDX; and (3) the XML-field interface passed as `GetXmlFieldInfo` ECX after the still-unresolved slot-`+0x38` call through the saved formal TCaptionItem argument. The TCaptionItem record/dispatch ABI discrepancy documented above remains open. No JPEG-to-AddPicture identity is asserted.

No production code was changed.


## 2026-12-29 mediated hand-off found: JPEG list enters the interface producer

A re-read of the complete `GetCaptionItemFont` call boundary closes one part of the previously open dataflow:

- At `0x004C22EF`, the local JPEG `TStringList` at `[EBP-0x24]` is pushed as an argument.
- The routine then pushes the accumulated text at `[EBP-0x10]`, its length, an initialized output-interface location `[EBP-0x114]`, the saved direction value `[EBP-0x1C]`, and the saved formal argument `[EBP-0x18]`.
- At `0x004C2316`, the virtual/interface call through slot `+0x38` is invoked on the object reached through the first dword of `[EBP-0x18]`. The call's output interface is held at `[EBP-0x114]`.
- Immediately afterward, `[EBP-0x114]` is passed in `ECX` to `GetXmlFieldInfo` at `0x004C2329`; `EDX` is the TWordViwer `EmwatDocument` field at `[ESI+0x48]`.

Therefore the JPEG list is **not merely adjacent** to the AddPicture path: it is an explicit input to the virtual/interface producer that returns the interface subsequently supplied to `GetXmlFieldInfo`. This is a mediated producer-to-consumer hand-off. The exact slot-`+0x38` target/member and the internal mapping from the returned interface to the collection enumerated inside `GetXmlFieldInfo` are still unresolved. In particular, do not yet claim one-to-one identity between each `ProcessWords.SaveToFileJpeg` output and the filename passed to `InlineShapes.AddPicture`; the collection enumerated at `GetXmlFieldInfo[EBP+0x10]` is a distinct parameter location and still needs an exact ABI/field mapping.

This supersedes the earlier wording that described the JPEG list as having no demonstrated data-flow connection to the AddPicture consumer: the connection is now proven through the slot-`+0x38` interface producer, while the final collection/item identity remains open. No production code was changed.


## 2026-12-29 FieldsArray element type split: the slot receiver is not the rasterizer record

The caller chain and raw type metadata resolve the earlier TCaptionItem/slot-`+0x38` mismatch:

- `TWordViwer.FieldsArray` is at instance offset `+0xA4`. Its type metadata is `TFieldsArray` at `0x004B09EC`, with 4-byte elements and element-type descriptor pointer `0x0040D970`.
- `GetDocFieldName` loads one 4-byte element from `FieldsArray[index]` and passes it in EDX to `GetDocFieldIndex` (`0x004C0550`). `GetDocFieldIndex` saves that element at `[EBP-0x20]`, invokes its virtual/interface methods at `+0x28` and `+0x38`, and passes the same element as EAX to `AddImagesToDoc` (`0x004C0410`).
- `AddImagesToDoc` saves that incoming EAX element in EDI and passes EDI as EDX to `GetCaptionItemFont` (`0x004C19C0`). Therefore `GetCaptionItemFont[EBP-0x18]` is the FieldsArray element pointer. Its slot-`+0x38` dispatch is through that element's interface/object table, not a dispatch on the first string field of the separate 0x20-byte rasterizer record.
- The raw type metadata at `0x004B09B8` distinguishes `TCaptionItems` (0x20-byte records whose element type points to the `TCaptionItem` record at `0x004B08AC`) from `TFieldsArray` (4-byte elements with descriptor `0x0040D970`). The former is used by `GetCaptionItems` / `ProcessWords` for font/style settings; it is not the same collection as the latter.
- This resolves the receiver provenance and explains why the slot call can be virtual/interface-dispatched. The exact declared interface/class behind element descriptor `0x0040D970` and the slot-`+0x38` member name are still open; do not rename it to `IXMLFieldType` until the descriptor/interface map is proven.

Combined with the preceding mediated hand-off, the grounded chain is now: `TWordViwer.FieldsArray[index]` → `GetCaptionItemFont` → slot-`+0x38` producer (receives the local JPEG `TStringList`) → output interface `[EBP-0x114]` → `GetXmlFieldInfo` → Word `InlineShapes.AddPicture` consumer. The final question is whether the returned interface's enumerated filenames are exactly the JPEG paths saved by `ProcessWords`; that requires resolving descriptor `0x0040D970` and the collection accessor/argument mapping inside `GetXmlFieldInfo`. No production code was changed.


## 2026-12-29 superseding stack-balance result: same JPEG list reaches AddPicture

This section supersedes the earlier 2026-12-29 notes in this file that said the local JPEG list was separate from the GetXmlFieldInfo collection, and also corrects the later wording that called the list an input to the slot +0x38 producer.

The completed caller/callee stack map in `WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md` establishes that the slot +0x38 interface call consumes its own three arguments. The three earlier pushed arguments remain for GetXmlFieldInfo:

- `[EBP+0x08]` is the high bound of the dynamic array.
- `[EBP+0x0C]` is the dynamic-array data pointer.
- `[EBP+0x10]` is exactly the local TStringList at GetCaptionItemFont `[EBP-0x24]`.

GetXmlFieldInfo enumerates that `[EBP+0x10]` TStringList using the +0x14 count call and +0x0C indexed-string call. The resulting filename is passed to Range.Get_InlineShapes and InlineShapes.AddPicture at 0x004BED60 and 0x004BED74. The same list entries were previously passed to ProcessWords and used as SaveToFileJpeg destinations. This proves the native file-path identity from JPEG output to Word AddPicture; it is not inferred from equal indices or adjacency.

The +0x14 and +0x0C call shapes match TStrings.GetCount and TStrings.Get. The import crosswalk contains those RTL methods, though a verified TStringList VMT candidate is still unavailable. The 0x20-byte TCaptionItem record is the separate font/style record used by GetCaptionItems and ProcessWords; do not conflate it with the field-descriptor/interface receiver at slot +0x38.

The remaining gap is on Linux: reproduce the native rasterizer output and establish the corresponding Writer graphic occurrence/anchor mapping. No production code was changed.


## 2026-12-29 rasterizer helper crosswalk: bitmap, canvas, and DPI

The completed ImageEnIO helper crosswalk on PR head `6d2b4eb3f30b9e1b0e5671183579b95ec9e4f535` provides a concrete VCL boundary for the native JPEG rasterizer. This is a behavioral constraint for Linux parity, not a claim that LibreOffice already reproduces it.

- `ProcessWords` constructs a VCL `TBitmap` (call `0x00404614`), creates `TImageEnIO` (call `0x004B02FC`), and attaches that bitmap through `TImageEnIO.SetAttachedBitmap` (call `0x004B031C`).
- The bitmap's canvas is obtained through `TBitmap.GetCanvas` (`0x00404654`). The renderer assigns a `TFont` to the canvas through `TCanvas.SetFont` (`0x00404574`), and measures text through `TCustomCanvas.TextWidth` (`0x00404564`) and `TextHeight` (`0x0040455C`). The brush color is set through `TBrush.SetColor` (`0x00404544`).
- The draw operation at `0x004C559F` is a virtual call at canvas VMT displacement `+0x90`; its exact method name is not established by the available VMT evidence and is intentionally left unnamed.
- The `ProcessWords` formal argument at `[EBP+0x08]` is passed to `TIOParamsVals.SetDpi` (`0x004B0304`) immediately before `TImageEnIO.SaveToFileJpeg` (`0x004B030C`). It is therefore a DPI setting, not a filename or a proven width/height argument. Earlier arithmetic also uses this value while computing the rasterizer's scale ratio.
- The source-path operation at `0x004C4F02` is dispatched through Delphi `CallDynaInst` on the `TImageEnIO` instance with the path in EDX. The dynamic method identifier is `-20`; its semantic name is not yet resolved, so this note does not label it as a particular load method.

**Linux parity implications:** matching the JPEG extension and file existence is insufficient. The native path explicitly depends on VCL bitmap/canvas behavior, font selection and text metrics, brush color, a DPI parameter, and a final ImageEnIO JPEG encoder. A Writer-side UNO text shape or direct image insertion does not by itself reproduce this rasterization contract. Before enabling production graphic mutation, compare a controlled same-input fixture at the pixel/output-dimension level and separately verify Writer anchor placement. Keep the TIFF `letterImages` pipeline separate.

This helper crosswalk is analysis-only. It does not change production code, enable Writer mutation, build a package, or authorize a release.


## 2026-12-29 LibreOffice Draw raster-composite feasibility probe

A local headless LibreOffice/UNO probe was run with the same Draw page geometry and RTL caption used by the new integration feasibility test on commit `7827062da05cbdc93b7b3b81789ad745fc66eff6`:

- A synthetic SVG signature stroke was loaded through `GraphicProvider` and placed as a `GraphicObjectShape`.
- A Persian caption (`امضای مدیر و مسئول دفتر`) was placed in a separate `TextShape` with RTL writing mode, right paragraph alignment, and DejaVu Sans.
- The Draw page was exported through `draw_jpg_Export` at 96 DPI.
- The resulting JPEG was 760×260 pixels and 6,966 bytes. A pixel-level inspection found 3,667 dark pixels and 1,943 mid-tone pixels, with non-white content spanning x=19..717 and y=24..222. The output was visibly nonblank and contained both the signature stroke and Persian caption.

This establishes that the installed LibreOffice Draw renderer can composite a vector signature source with Persian RTL text and export a nonblank JPEG. It is a **feasibility result only**: the signature is synthetic, the font is a test font, and the dimensions/placement are fixture values. It does not establish parity with the Windows VCL/ImageEnIO rasterizer, real Almas signature payloads, native DPI/geometry, or the correct Writer occurrence/anchor. The new automated test is also a feasibility gate, not a production feature test; its workflow result must be reviewed separately.

No production code, automatic rasterization path, or Writer graphic mutation was enabled.


## 2026-12-29 implementation-boundary audit: native JPEG output is proven; Linux rasterizer is not wired

A source audit of PR head `dd884c483abd4b9569bdf90b17f735089f7f5f35` compared the native path trace with the current adapter and Writer helpers.

- `LibreOfficeAdapter.open_document` decodes and stages qualifying `signData` payload bytes in a private per-session directory. The staged `.jpg` suffix is only the native-compatible temporary-file convention; the bytes are the input payload, not a JPEG produced by Linux.
- `_apply_staged_signature_graphics` explicitly returns `skipped_no_exact_mapping` with `signature_segment_occurrence_mapping_unverified` when staged data exists. It does not call `build_staged_writer_graphic_updates`, does not invoke a rasterizer, and does not mutate a Writer graphic.
- `build_staged_writer_graphic_updates` requires a separate existing `rasterized_path`, validates it as a JPEG, requires a unique same-document `twin_end_anchor_offset` candidate, and currently rejects multiple staged segments for one field because the native descending insertion order has not been joined to Writer occurrence order.
- `writer_graphics.insert_inline_graphic_at_docproperty_result_end` is a separately callable primitive for an exact, unique named DocProperty anchor. Its passing fixture proves that generic insertion behavior, not that any particular `signData` item belongs at that property.
- `apply_writer_graphic_updates` replaces a caller-named existing graphic and verifies the anchor is unchanged. It does not derive the target name or signer identity.

This audit narrows the next implementation task: build and validate a Linux rasterizer that consumes the staged source bytes plus the native caption/font/DPI metadata, then prove a per-document mapping from each native JPEG list entry to the corresponding Writer graphic occurrence. Only after both are established can the existing fail-closed update helper be connected to the automatic path.

The Draw feasibility fixture remains synthetic and deliberately separate from this missing production rasterizer. No production behavior was changed.


## 2026-12-29 follow-up: caption-item direction enum and font-selection boundary

The refreshed complete TD32 artifact (`GetCaptionItems-procedure.md`, run `52527656538`) provides a useful bounded contract for the caption-item stage:

- The RTTI-backed `TDirection` enumeration is ordered `dUnknown=0`, `dRTL=1`, `dLTR=2`. This is distinct from the per-fragment selector byte in `TStrPart`; do not interchange them.
- `GetCaptionItems` (`0x004C2B20–0x004C2DDF`) copies exactly eight dwords (32 bytes) from its `TCaptionItem` input into a local record. It creates a temporary VCL string-list-like object and, when direction byte equals `2`, selects the record's `+0x20` and `+0x10` values; otherwise it selects `+0x00` and `+0x0C`. This is direct branch evidence, not a fully named property mapping.
- The routine then loads further string-valued options from the selected object, applies fallback/default values when a lookup is empty, and computes a numeric result as `Round(value * scale)` using the incoming floating-point scale. `GetCaptionItemFont` supplies the scale derived in `ProcessWords` from image width and the caller-visible resolution scalar.
- The exact string-key → font-name/style/size mapping is still not fully proven from this routine alone. The field names in `TCaptionItem` RTTI (`fontNameRTL/LTR`, `fontStyleRTL/LTR`, `fontSizeRTL/LTR`, `Align`, `VAlign`, `Text`) remain the source-level schema, but a full per-field offset crosswalk is still required before implementing a parity renderer.

This narrows the next trace: map the eight dwords of the 32-byte caption record to RTTI field offsets, then map the temporary string-list lookups and defaults to the exact RTL/LTR font properties. No production rendering or Writer insertion behavior is changed by this finding.


## 2026-12-29 exact-head before-close image-field route

The refreshed Word field print/refresh trace on PR head `7f62fba1d2dd1d80c23f7f0c5102d8557be7b4df` (workflow `52538125609`, artifact `18151691945`) exposes an additional caller path into the already traced `GetXmlFieldInfo` consumer:

- `FillImgFldsForPrint` (`0x004CCDC8–0x004CD153`) calls `WordAppDocumentBeforeClose` at `0x004CCF8F` from its per-entry loop, after checking the selected ImgFieldsList item has a positive count.
- `WordAppDocumentBeforeClose` (`0x004CCBBC–0x004CCDC7`) receives the current field-list index in EAX and a byte selector in DL. It reads the corresponding `TWordViwer.FieldsList` entry at `+0xE8`, follows its byte index into `ImgFieldsList` at `+0xEC`, and obtains an interface through a virtual `+0x38` call.
- It then gathers the selected FieldsList/ImgFieldsList entry values and makes a second `+0x38` interface call. The resulting local interface at `[EBP-0x10]` is passed as ECX to `GetXmlFieldInfo` at `0x004CCCC9`; EDX is the separate receiver/interface value at `[EBP+8]-8`, and EAX is the TWordViewer instance at `[EBP+8]-4`.
- This establishes that `GetXmlFieldInfo` is reached not only from `GetCaptionItemFont`, but also through the before-close image-field route driven by `FillImgFldsForPrint`. It is a distinct lifecycle/caller path and should be traced separately from the before-print field refresh.
- The artifact's disassembly does **not** resolve the semantics of the DL selector, the two returned interfaces' exact types, the generated JPEG-list-to-AddPicture filename identity, or the corresponding Writer graphic occurrence/anchor. No signer identity or image-to-target pairing is inferred from array order or index.

This is static trace evidence only. It does not enable Writer mutation, change production behavior, or establish Linux rasterizer parity.


## Exact-head native string conversion and field-key comparison helpers — 2026-12-29

The refreshed Word field print/refresh artifact (`52568544643`, `emwat-word-field-refresh-trace`) ties two previously generic thunk call sites to exact RTL imports:

- In `GetXmlFieldInfo`, the indexed string-list value is passed through local thunk `0x00401358` at `0x004BE6A9`. The thunk's IAT target `0x0062ECAC` resolves to `System.WStrFromUStr(WideString, UnicodeString)`. The following code pushes the converted WideString value as the filename argument to the Word inline-shape insertion path. This confirms a UnicodeString-to-WideString conversion at the native filename handoff; it does not prove which Writer graphic is the resulting inserted shape.
- The field-key comparison thunk `0x00403248` resolves through IAT `0x0062F2F4` to `System.SysUtils.CompareText(UnicodeString, UnicodeString)`. The adjacent import at `0x0062F2F8` is `CompareMem`, but this artifact's call-site window does not justify attributing every nearby comparison to that import. This supports case-insensitive Delphi text comparison for the traced key-comparison call site.

**Boundary:** these imports tighten the native string contract only. They do not decode the unresolved Range.Start/End producer, the `TWordViwer +0x38` interface types, or the signData segment-to-JPEG-to-Writer graphic join. No production mapping change follows from this evidence.

## Exact-head XML FieldId and TWordViewer metadata cross-check — 2026-12-29

Two completed exact-head artifacts add useful separation between the XML configuration object and the runtime image-field viewer:

- The WordResponseXML TD32 trace identifies TXMLAttributeType.Get_FieldId at 0x00479200–0x00479283. It calls the shared XML helper thunk 0x0044B4C0 with a constant key pointer (call site 0x0047923B; key address 0x00479278). The corresponding setter 0x00479284–0x0047933B calls helper 0x0044B488, then performs interface dispatches at +0x10 and +0x50. This is evidence for an XML-attribute-backed FieldId property path; the helper's precise DOM method name and the relationship between this configuration FieldId and a specific runtime signData segment are not established here.
- The same TXMLAttributeType metadata candidate at 0x0047590C has a self-pointer match, instance size 0x5C, a parent class-name target identifying TXMLNode, and one interface-table entry. The scanner still labels the candidate unverified because its wider pointer profile is incomplete. Its interface table contains setter wrappers for Type, FieldId, MultiCaptionSupport, and Content. Do not treat this XML metadata candidate as the TWordViwer VMT.
- The exact-head TWordViwer class metadata candidate at 0x004B10A4 reports instance size 0x11C and class name TWordViwer. Its +0x38 entry remains 0x0F7C0000, outside the file-backed PE image; the separate rebased parent-slot candidate is also not a valid resolution. The new artifact therefore does not identify the two +0x38 interfaces used by WordAppDocumentBeforeClose.
- The TWordViwer constructor trace (0x004D08B4–0x004D0D23) initializes object members at offsets +0xA8, +0xB8, +0xC8, and +0xD8, then iterates an array member at +0xA4 and invokes a helper using a member at +0x98. This is construction/layout evidence only; it does not identify these members as the signer list or establish the mapping from their entries to the JPEG filename list.
- A separate all-module slot scan finds +0x80 calls in GetCaptionItemFont at 0x004C21AF and 0x004C21E3, but the same displacement is used across unrelated Word/Excel COM wrappers. Without the receiver's interface table, neither call can be assigned a method name or equated with the Word Range/InlineShapes path.

Artifacts: emwat-explicit-fieldid-contract (run 52569193004), emwat-fieldid-dom-crosswalk (run 52569193167), emwat-twordviewer-vmt-slot-trace (run 52569193070), and emwat-wordxp-com-helper-trace (run 52569193379), all on PR head 3ffa2e6c64d797d80cc00131c7a81c3478f5afbe.

**Boundary:** this narrows XML FieldId storage and TWordViewer construction, but does not close the signData segment → native rasterizer → Word InlineShape → Writer graphic occurrence join. No production renderer, automatic Writer mutation, package, or release was changed.

## Exact-head WordXP interface-slot reuse boundary — 2026-12-29

The exact-head WordXP COM helper artifact (run 52570424376, artifact 18166286016) adds an important guard against assigning a COM method name from a displacement alone:

- A new all-module scan finds calls through slot +0x2EC in WordXP Document Protect/Unprotect wrappers, TWordViewer.FillImageField (0x004BC577), and TWordViewer.GetXmlFieldInfo (0x004BE7A9 and 0x004BEE6A), as well as other Word/Excel wrapper families. Re-reading the complete GetXmlFieldInfo prologue establishes that `[EBP-0x4]` is the saved incoming EDX argument, `[EBP-0x8]` is the saved incoming ECX argument, and `[EBP-0x4C]` is the EAX TWordViewer instance. Thus the +0x2EC/+0x2F0 receiver is the EDX argument, but its exact interface/class type is not established by this trace; the earlier attribution to `EmwatDocument` was too strong and is withdrawn. The ECX argument remains separate.
- Slot +0x2F0 is likewise shared across Word Document and other interface families; in FillImageField the +0x2F0 and +0x2EC calls are made on the same incoming interface receiver but with different argument shapes. This is not sufficient to label either call as a Word Field property/method without the exact interface table.
- The Office 10 WordXP typelib crosswalk confirms the previously identified Range.Get_InlineShapes (+0x164) and InlineShapes.AddPicture (+0x34) slots, but it does not license assigning +0x2EC/+0x2F0 to those methods or to Field.Result. The new scan contains no verified receiver-specific vtable mapping for these callsites.
- Therefore the two +0x2EC calls inside GetXmlFieldInfo are confirmed calls on its separate EmwatDocument receiver at the image-index gate, not calls on the IXMLFieldType collection and not a proven AddPicture operation. The actual AddPicture call remains the separately verified Range.Get_InlineShapes → InlineShapes.AddPicture path.

Artifacts: emwat-wordxp-com-helper-trace (run 52570424376), emwat-word-field-refresh-trace (run 52570424447), and the all-module WordXP slot scan. All source artifacts are from PR head f99fc900300424a4a3c8b6f62a6f7ef70016c24a.

**Boundary:** this resolves receiver separation and prevents a false slot-name attribution. It does not resolve the EmwatDocument +0x2EC target, the FillImageField interface +0x2EC/+0x2F0 targets, the JPEG filename handoff, or the Writer graphic anchor. No production change follows.

## GetXmlFieldInfo register-argument provenance correction — 2026-12-29

The complete procedure prologue (`0x004BCA88–0x004BCAFB`) was re-read after comparing the slot scan with the full procedure artifact. It saves `EDX` to `[EBP-0x4]`, `ECX` to `[EBP-0x8]`, and `EAX` (the TWordViewer instance) to `[EBP-0x4C]`. Consequently, the `+0x2EC` calls at `0x004BE7A9` and `0x004BEE6A`, and the `+0x2F0` calls at `0x004BE594` and `0x004BE949`, dispatch through the incoming EDX argument. The exact declared type of that argument and the method identities remain unresolved; the earlier `EmwatDocument` label is withdrawn. This correction supersedes the over-specific receiver wording in the 2026-12-29 slot-reuse note. It does not alter the independently established `Range.Get_InlineShapes → InlineShapes.AddPicture` call boundary.


## Connector image-payload keys and document-side image extraction boundary — 2026-12-29

The exact-head ImageEnIO/Word trace artifact adds a useful separation between two image-related payload fields and the older Word document image extraction path:

- `TScanDocument.PerformMethod` (`0x005EE82C–0x005EEB47`, module `Winapi.MMSystem`) performs dictionary lookups for the distinct keys `wordConfig` (`0x005EE9F4`), `wordBody` (`0x005EEA88`), `letterImages` (`0x005EEAA0`), and `signData` (`0x005EEABC`). `wordConfig` and `wordBody` are existence-checked and retrieved in separate steps. `letterImages` and `signData` are separately retrieved into different locals and passed as distinct arguments to helper `0x004B7724`. This proves the connector ingress does not treat `letterImages` and `signData` as one interchangeable field; the helper's value types and downstream serialization semantics remain unresolved.
- `TWordViwer.LoadDocument` has two direct callsites into `Createtiff.SeparteImages` (`0x004A0148–0x004A0A67`), at `0x004B7A9C` and `0x004B7ABD`, selected by separate branches. `SeparteImages` in turn calls `THidePrintingThread.Execute` at `0x004A02B8` and a separate helper at `0x004A02FB`, then enumerates a returned string collection using Count (`+0x14`) and indexed Item (`+0x0C`) calls. This is a document-load-side image extraction/splitting route, distinct in call graph from the previously traced `GetCaptionItemFont → ProcessWords → SaveToFileJpeg → GetXmlFieldInfo → InlineShapes.AddPicture` route. The output list's exact class and file format are not established by this artifact.
- `PrintWordDoc` (`0x004A0A68–0x004A0BA7`) is called by `CreateImageFile` at `0x004A0C96`; the bounded helper takes a UnicodeString and uses an interface call at `+0x10` before returning a Boolean-like status. This confirms another TIFF/document conversion helper boundary, but does not establish that its output is the signer JPEG list consumed by `GetXmlFieldInfo`.
- The attempted VMT scan for `TStringList` did not find a verified `TStringList` VMT. Its only reported candidate is `TfrmSimpleImageEditor`, explicitly marked unverified; it cannot be used to assign `+0x0C`, `+0x14`, or `+0x3C` methods to TStringList. The earlier Add/Item method naming remains a call-shape inference, not a resolved VMT mapping.

Artifacts: `emwat-signData-imageenio-helper-crosswalk` (run 52570922292, artifact 18167260161) and `emwat-signature-strtoalign-range-trace` (run 52570921640, artifact 18165912265), analyzed from the prior code head `8e3d8e9`. The correction to GetXmlFieldInfo register provenance is separately recorded in commit `7c02400`.

**Implementation consequence:** preserve `letterImages` and `signData` as separate ingress channels in the Linux bridge and diagnostics. Do not feed one into the other's decoder or infer that the `SeparteImages` output is the `signData` JPEG list until the helper at `0x004B7724` and the CreateImageFile return path are resolved. No production code change is justified yet.