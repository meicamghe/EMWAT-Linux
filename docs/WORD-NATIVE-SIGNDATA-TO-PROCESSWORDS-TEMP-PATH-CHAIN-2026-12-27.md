# Native signature raster path: signData segment through TStringList to JPEG output (2026-12-27)

## Evidence set

- Workflow run `52075875816`, artifact `17962702059`, source head `dc016e795cdb596344d2baf69ae5d53af88f3956`.
- `procedure-004C19C0.md`: `TWordViwer.GetCaptionItemFont`, `0x004C19C0–0x004C2B1F`.
- `procedure-004C17CC.md`: `Createtiff.PrintWordDoc`, `0x004C17CC–0x004C19BF`.
- `procedure-004C4DBC.md`: `ProcessWords`, `0x004C4DBC–0x004C57D3`.
- `xmlrtl-package-imports.md`: class import `0x0062F810` resolves to `System.Classes.TStringList`.
- Existing ImageEnIO method crosswalk: artifact `17960888363`, workflow run `52071890591`.

## Concrete data flow

1. In `GetCaptionItemFont`, the native code constructs the object at `[EBP-0x24]` using class reference `[0x0062F810]` at `0x004C1AC2`. The Delphi package-import table resolves this class reference to `System.Classes.TStringList`.
2. The method processes signData segments. In each accepted branch, it invokes `Createtiff.PrintWordDoc` at `0x004C1BD9` or `0x004C1CAA`, passing the decoded segment and receiving a path string in `[EBP-0x0C]`.
3. It adds that returned path string to the TStringList at `0x004C1C01` or `0x004C1CD2` through the list's virtual dispatch slot `+0x3C`. The receiver is the known TStringList instance at `[EBP-0x24]`.
4. Later, the method obtains the indexed path string from that same list at `0x004C224B`, through slot `+0x0C`, with index EBX and output string pointer `[EBP-0x10C]`. The same list count is queried through slot `+0x14`.
5. That indexed string is passed in EDX to `ProcessWords` at `0x004C2259`.
6. `ProcessWords` preserves the input string and passes it to the exact package method `TImageEnIO.SaveToFileJpeg(WideString)` at `0x004C5684`.

## Confirmed conclusion

The JPEG output destination is not an arbitrary path assembled inside `ProcessWords`, nor merely an unknown caption collection value. It is the temporary-path string returned by `Createtiff.PrintWordDoc`, collected in a `TStringList`, retrieved by index, and passed to `ProcessWords` for the final ImageEnIO JPEG save.

The native transformation chain is therefore:

`signData segment → Createtiff.PrintWordDoc → temporary path → TStringList.Add → TStringList.Strings[index] → ProcessWords → TImageEnIO.SaveToFileJpeg`.

This materially narrows the signature image failure investigation: the staged Linux `signData` segment is an input to a native transformation, while the path passed to the final JPEG writer is a generated temporary path. A Linux implementation must not treat the original segment bytes as already-final JPEG output.

## Downstream hand-off into the Word-field preparation layer

After iterating the temporary-path list and calling `ProcessWords` for its indexed entries, `GetCaptionItemFont` passes the same TStringList object `[EBP-0x24]` to `FillMSWFields` at `0x004C2294`, together with the generated index array and the caller's field-selection arguments. It then invokes `GetXmlFieldInfo` at `0x004C2329` with the distinct WordXP document receiver stored at `[ESI+0x48]`.

This is a concrete hand-off from the raster path into the Word-field preparation pipeline. The currently decoded `FillMSWFields` body identifies Word Field.Type reads and internal field-array/dictionary handling, but does not establish a direct Word picture insertion or an exact per-path-to-Field.Result association. Treat this as the next data-flow boundary to resolve, not as proof that the JPEG has already been attached to a picture field.

## Still unproven

- The exact byte format/content emitted by `Createtiff.PrintWordDoc`; its name and extension do not prove TIFF/JPEG encoding.
- Whether `ProcessWords` overwrites the same temporary file or performs another write to a path with a different extension/normalization. The call argument is the same indexed string; exact file-open semantics are not yet proven.
- The final Word consumer of the JPEG path and the same-document field association.
- The corresponding LibreOffice Writer graphic anchor.
- Signer identity. Segment index and TStringList index are processing order only, not signer identity.

## Safe implementation boundary

Do not change Writer graphics or infer signer identity from this list index. Keep `_apply_staged_signature_graphics` fail-closed until the generated image is joined to a same-document Word field and an exact Writer anchor using explicit field metadata. No application code was changed. No package or release was built.
