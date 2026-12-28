# WordXP DiscussionSupport argument and returned-interface boundary trace — 2026-12-28

## Scope and evidence

This note records native trace evidence from:
- StrToAlign / Range-bound workflow run `52275344886`, artifact `18042725882`;
- ImageEnIO / ProcessWords workflow run `52275344566`, artifact `18041083491`;
- XML field workflow run `52275344577`, artifact `18042931029`.

The Office XP Word PIA cross-check identifies `_Application.DiscussionSupport(Object, Object, Object)` as a method reserved for internal use:
https://learn.microsoft.com/en-us/dotnet/api/microsoft.office.interop.word._application?view=word-pia

## Confirmed native call path

The helper at `0x00445B70` is the TD32-named `TWordApplication.DiscussionSupport` wrapper, not a `Document.Range` getter and not a property getter.

Its disassembly:
- saves the first Delphi register argument (EDX) as the caller's interface-variable address;
- clears that interface variable with RTL `@System@@IntfClear` at `0x00401420`;
- obtains the `TWordApplication` COM interface through `0x0043E210`;
- invokes the Word.Application interface at VTable displacement `+0x2CC`, cross-walked to `DiscussionSupport`.

The Office XP PIA names the three by-reference `Object` parameters `Range`, `cid`, and `piCSE`, and marks the method reserved for internal use. The Office XP PIA method has three by-reference `Object` parameters named `Range`, `cid`, and `piCSE`. Native callsites clearly provide an EDX interface-variable address (which the helper clears) and a caller-stack argument. ECX is left unchanged by the helper, but the callsites do not establish that it is a valid second parameter: in `GetCaptionItemFont`, ECX is not reloaded after `0x004C436C`, whose tail calls GEAR32 `IG_image_delete` and does not restore ECX; in `ProcessWords`, ECX is left by a preceding indirect call. Therefore the EDX/ECX/stack-to-PIA mapping is not proven. The cleared EDX interface is consistent with the `Range` output, and the caller subsequently invokes `+0x80` on it, but the output IID/type and exact parameter mapping remain unresolved. Do not model this method as a one-argument property getter.

## Consumers and remaining ambiguity

Four direct callers are present:
- `GetCaptionItemFont`: `0x004C21A1`, `0x004C21D5`;
- `ProcessWords`: `0x004C4E11`, `0x004C4E4C`.

After the call, each caller dereferences the interface variable that was cleared before the COM call and invokes VTable displacement `+0x80` on it.

The preceding call in `GetCaptionItemFont` is `GetImageResolution` (`0x004C436C`), which uses GEAR32 `IG_load_file`, `IG_image_resolution_get`, `IG_image_resolution_set`, and `IG_image_delete`; its output local is a normalized image-resolution value. The scalar local associated with `DiscussionSupport` is compared against that resolution value and may replace/cap it before caption processing. In `ProcessWords`, the scalar associated with the same helper path is divided by the caller-supplied DPI value and used as a scale factor before caption rasterization. This context makes a numeric image-layout/resolution property plausible, but does not identify the returned interface's `+0x80` member.

The returned interface's IID/type, the exact member behind `+0x80`, and the argument mapping of the internal `DiscussionSupport` method remain unresolved. In particular, do not call the scalar a field index or a Word Range boundary; the confirmed consumer context is image-resolution comparison and raster scaling.

## Consequence for Linux implementation

Do not model `0x00445B70` as `Document.Range`, `Range.End`, or a generic range-bound helper. Keep both consumers unresolved until the interface output type, the `+0x80` member, and the three-argument Office XP method contract are independently cross-walked.

No Writer graphic mutation or signer-image association is authorized by this trace.

## All-module VTable cross-check

The follow-up all-module TD32 scan (workflow run `52278177258`, artifact `18043216147`) finds `+0x80` on several independently typed WordXP receivers:
- `TWordDocument.Get_Fields`;
- `TWordFont.Get_Size`;
- `TWordParagraphFormat.Get_SpaceBefore`;
- `TWordLetterContent.Get_RecipientReference`;
- `TWordApplication.Get_Visible`;
- the four signature-path consumers listed above.

It also finds `+0x2CC` as `TWordDocument.Activate` and `TWordApplication.DiscussionSupport` in different wrapper contexts. This confirms both offsets are receiver-specific and cannot be named from displacement alone.

The PIA parameter name `Range` makes a Word Range object a plausible receiver for the first output, but the native-to-PIA argument mapping and concrete IID remain unproven. No `Range.End` or other Range member name is assigned to `+0x80`.

## Caller-side scalar type and lifetime

The full caller windows in the WordXP COM helper artifact (run `52280108839`, artifact `18044980965`) sharpen the output contract without resolving the member name:

- In `GetCaptionItemFont`, the first call writes through the output local at `[EBP-0x100]`; the returned integer is compared with the current resolution cap at `[EBP-0x28]`. The second call writes through the same `[EBP-0x100]` local and then copies it to `[EBP-0x28]`.
- In `ProcessWords`, the first call writes through `[EBP-0x60]`; that value is loaded as a signed 32-bit integer (`FILD dword ptr [EBP-0x60]`) and divided by the caller-supplied DPI (`FILD dword ptr [EBP+8]`) to form the raster scale factor. The second call writes through `[EBP-0x60]` again; that value is copied to `[EBP-0x74]` before the caption draw path continues.

This establishes that the consumed output is a 32-bit integer scalar used in image-resolution/raster-scaling arithmetic. It does not identify the COM member at `+0x80`, the returned interface IID, or any Word field/anchor. The scalar must not be interpreted as a field ordinal.
