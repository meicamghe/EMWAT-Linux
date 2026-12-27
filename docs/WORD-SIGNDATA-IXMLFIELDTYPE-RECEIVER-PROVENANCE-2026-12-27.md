# Native signData receiver: IXMLFieldType provenance (2026-12-27)

## Finding

The direct configuration receiver used by GetCaptionItemFont for the signData branch is the IXMLFieldType argument, implemented by TXMLFieldType. It is not the separate IXMLCaptionType/TXMLCaptionType interface that was previously considered as a candidate.

This is established by the typed AddImagesToDoc signature and the exact same parameter pointer being forwarded to GetCaptionItemFont, then read at the signData property slots.

## Call-boundary proof

1. AddImagesToDoc at 0x004C0410 has TD32 signature:
   TWordViwer.AddImagesToDoc(WordXP.Fields, Integer, Integer, UnicodeString, IXMLFieldType).
2. Its first stack interface argument is loaded into ESI at 0x004C0429.
3. At 0x004C0450–0x004C0452, that exact ESI pointer is used as the receiver for interface slot +0xB0 to read the descriptor mimetype.
4. When the mimetype branch proceeds, AddImagesToDoc pushes the same ESI pointer at 0x004C0480 and calls GetCaptionItemFont at 0x004C048C.
5. In GetCaptionItemFont, the parameter at [EBP+8] is used as the receiver for the descriptor properties. At 0x004C1AF3 it reads +0xC0, converts the result, and compares it with the literal signData at 0x004C1AFC–0x004C1B06. The same receiver is then read at +0xB8 (separator) and +0xB4 (encryption) at 0x004C1B23–0x004C1B3C.
6. The matching branch splits/decodes signData segments, calls Createtiff.PrintWordDoc for each accepted segment, and adds each returned temporary path to the TStringList later passed to ProcessWords.

## Interface identity

- IXMLFieldType IID: cbe7001d-902b-4edd-80a7-048e49c6bbd6.
- Implementing class: TXMLFieldType, VMT 0x004751E4.
- Interface VTable: 0x00475084; IOffset 0x50.
- Property accessor pairs in the same class:
  - Mimetype: Get 0x00478568 / Set 0x004785E8.
  - Encryption: Get 0x004786A4 / Set 0x00478730.
  - Separator: Get 0x004787F0 / Set 0x00478880.
  - Concator: Get 0x0047893C / Set 0x004789C8.
  - ParamId: Get 0x00478A84 / Set 0x00478B10.
  - IsNew: Get 0x00478BC8 / Set 0x00478C50.

The direct signData receiver is therefore identified from the function's declared IXMLFieldType argument, pointer forwarding, and matching class/interface implementation—not from slot displacement alone.

## Correction to the TXMLCaptionType candidate

TXMLCaptionType is a distinct interface:
- IID b0fdd711-a31e-4822-a3ad-d983d16a7b6d.
- Implementing class TXMLCaptionType, VMT 0x00476704.
- Interface VTable 0x004765BC; IOffset 0x70.

It is not the direct receiver passed from AddImagesToDoc into GetCaptionItemFont in the traced call. The earlier hypothesis that TXMLCaptionType itself was the signData config receiver is withdrawn. TXMLCaptionsType is also a separate collection interface (IID 59ea4a02-3e68-4a6d-b795-8adf354fcf67); this trace does not establish that it participates in this direct parameter path.

## What this proves—and does not prove

Proven:
- The native signData processing branch is selected by IXMLFieldType.ParamId == signData.
- The same IXMLFieldType descriptor supplies mimetype, encryption, and separator properties.
- Accepted signData segments are transformed by the native temporary-file/raster path before being handed to the later TStringList/ProcessWords path.

Not yet proven:
- The exact Word Range interface method behind slot +0x164 and the returned interface's +0x34 method.
- The exact Word picture insertion API or final Word Field.Result association for each generated JPEG.
- The one-to-one join from a native Word field/signData path to a particular Writer graphic anchor.

## Provenance

Static trace artifact: workflow run 52094715698, artifact 17970722702 (emwat-signature-xml-trace), source head 4abf5942288deac1861e79703f1b8af3d631da6d. The later branch commits in this workstream change Writer TextFrame identity diagnostics and documentation, not the native Word binary input.

Documentation-only. No production signature mapping, Writer graphic, or document content was modified. No package or final installer was built.
## Exact descriptor acquisition in GetDocFieldIndex

The later Word-field-refresh trace closes the preceding descriptor lookup boundary:

1. GetDocFieldIndex (0x004C0550–0x004C1793) initializes output interface local [EBP-0x1C] and calls the overloaded GetXmlFieldInfo at 0x004C07B3. The key input is [EBP-0x08]; the call also receives output record/index storage and a flag byte.
2. The exact overload is 0x004BFC18–0x004BFD34, TD32 symbol TWordViwer.GetXmlFieldInfo(UnicodeString, TXmlWordConfigField). It selects a TXmlWordConfigField record and copies the selected interface member at record offset +0x08 or +0x10 into the caller's output interface location [EBP+0x08]. The selected record index is copied from +0x04.
3. The output interface remains in GetDocFieldIndex local [EBP-0x1C]. At 0x004C0A51, that exact pointer is pushed as an argument to AddImagesToDoc at 0x004C0A5D.
4. AddImagesToDoc's declared argument type for that parameter is IXMLFieldType, and it forwards the same pointer to GetCaptionItemFont. This makes the selected XML field descriptor—not a guessed caption object—the receiver for the signData ParamId/encryption/separator reads.

This adds a key-based descriptor-selection step before the previously documented AddImagesToDoc → GetCaptionItemFont property path. It still does not resolve the Word Range +0x164 method or the final Word-picture/Writer-anchor join.