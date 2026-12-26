# Native Word signature image trace — follow-up 2026-12-26

This addendum records the completed 24-step native trace in GitHub Actions run `51987682110`, job `160738438227`, artifact `17927323260`. The trace used the checked-in `analysis-input/EmwatMethods.bpl1` and TD32 procedure bounds. Conclusions below are deliberately limited to the scanned binary/modules.

## New confirmed call path detail

1. `TWordViwer.AddImagesToDoc` at `0x004C0410` receives an `IXMLFieldsType` collection and requests a node using collection slot `+0xB0` (the `GetNode` target already established in the interface map). It then passes the retrieved XML item and associated arguments to `GetCaptionItemFont` at `0x004C19C0`.
2. `GetCaptionItemFont` at `0x004C19C0` reads `paramId` from its field-item interface at `+0xC0`, compares it with the literal `signData`, reads the configured separator and encryption values, decodes candidate content, and applies the native `0x400` size gate. Payloads passing that gate are handed to `0x004C17CC` for temporary-file staging.
3. The same routine later traverses a nested XML object reachable from `[ESI+0x40]`, using repeated interface dispatches at `0x004C1D6F`, `0x004C1D9A`, `0x004C1DEC` and subsequent sites. The new trace records the concrete instruction sequences and separate collection/item VMT calls in `procedure-004C19C0.md`; it does not yet prove a stable relation between each decoded segment, a particular Word field range, and a particular cached graphic.
4. `0x004C17CC` (`Createtiff.PrintWordDoc`) creates a temporary file and writes supplied bytes. The caller supplies a `.jpg` suffix, which is not proof of payload format. Later ImageGear processing and JPEG saving are a separate transform/staging stage.
5. `FillImageField` at `0x004BC30C` remains a separate Word `Field.Result.Text` / `Range.Text` and lock/unlock path. This trace does not show it inserting or replacing an InlineShape.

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
