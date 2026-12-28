# WordXP DiscussionSupport getter and returned-interface boundary trace — 2026-12-28

## Scope and evidence

This note records the new exact-head native trace evidence from workflow run `52275344886` (artifact `18042725882`) and the independent ImageEnIO / ProcessWords trace run `52275344566` (artifact `18041083491`). The XML field trace run `52275344577` (artifact `18042931029`) independently contains the complete `GetCaptionItemFont` procedure.

## Confirmed helper semantics

The helper at `0x00445B70` is not a Word `Document.Range` getter.

Its disassembly:
- clears the caller-provided interface output with RTL `@System@@IntfClear` at `0x00401420`;
- calls `0x0043E210` to obtain the `TWordApplication` COM interface;
- invokes that interface at VTable displacement `+0x2CC`;
- the TD32 caller/procedure crosswalk names this wrapper `TWordApplication.DiscussionSupport`.

The exact call at `0x00445B70` therefore resolves to the WordXP `TWordApplication.DiscussionSupport` getter. The helper returns an interface reference to the caller; it does not itself calculate a Range endpoint.

## Consumers and remaining ambiguity

Four direct callers are present:
- `GetCaptionItemFont`: `0x004C21A1`, `0x004C21D5`;
- `ProcessWords`: `0x004C4E11`, `0x004C4E4C`.

Each caller invokes VTable displacement `+0x80` on the returned interface.

In `GetCaptionItemFont`, the scalar returned by `+0x80` participates in a comparison and assignment used by the caption/field-index path. In `ProcessWords`, the first scalar returned by `+0x80` is divided by the caller-supplied DPI value and used as a scale factor before caption rasterization. The second scalar is retained in a separate local.

The receiver IID/type and exact WordXP typelib member behind the returned-interface `+0x80` call are not yet established. The fact that the scalar is used in two contexts does not prove it is a Word Range boundary, nor does the displacement alone justify assigning a method name.

## Consequence for Linux implementation

Do not model `0x00445B70` as `Document.Range`, `Range.End`, or a generic range-bound helper. Keep both consumers unresolved until the returned interface type and the `+0x80` member are independently cross-walked against the Office XP typelib.

No Writer graphic mutation or signer-image association is authorized by this trace.
