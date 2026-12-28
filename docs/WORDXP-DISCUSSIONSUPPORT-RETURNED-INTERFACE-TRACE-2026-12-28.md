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

The Office XP PIA names the three by-reference `Object` parameters `Range`, `cid`, and `piCSE`, and marks the method reserved for internal use. The wrapper symbol encodes three `OleVariant`-typed parameters. At the four callsites, the caller supplies an EDX interface-variable address, an ECX register value, and one stack argument; the helper saves/clears EDX and preserves the other call context while obtaining the Word.Application interface. By Delphi register-parameter order, EDX/ECX/stack are consistent with the PIA's `Range`/`cid`/`piCSE` order. The first `Range` variable is therefore a strong receiver candidate: the caller dereferences it after the call and invokes `+0x80`. However, the exact forwarding convention for ECX into the COM call and the concrete IID/type returned in `Range` still need a complete ABI crosswalk. Do not model this method as a one-argument property getter.

## Consumers and remaining ambiguity

Four direct callers are present:
- `GetCaptionItemFont`: `0x004C21A1`, `0x004C21D5`;
- `ProcessWords`: `0x004C4E11`, `0x004C4E4C`.

After the call, each caller dereferences the interface variable that was cleared before the COM call and invokes VTable displacement `+0x80` on it.

In `GetCaptionItemFont`, the scalar returned by `+0x80` participates in a comparison and assignment used by the caption/field-index path. In `ProcessWords`, the first scalar returned by `+0x80` is divided by the caller-supplied DPI value and used as a scale factor before caption rasterization. A second scalar is retained in a separate local.

The returned interface's IID/type, the exact member behind `+0x80`, and the argument mapping of the internal `DiscussionSupport` method remain unresolved. The use of the scalar in two contexts does not prove that it is a Word Range boundary.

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
