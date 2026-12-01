# Native image-field route audit — 2026-11-30

## Purpose

This audit turns one recovered native branch condition into an explicit,
testable diagnostic boundary. In AddImagesToDoc, EMWAT compares the
declared MIME value to the exact string image/* using a case-insensitive
string comparison. This is not a general MIME wildcard rule.

## Route classifications

- outside_native_add_images_gate: the MIME value does not exactly match
  image/* after case folding. For example, image/png is outside this
  particular branch.
- external_parameter_unresolved: the exact gate matches, but the field
  references a separately supplied request parameter such as signData.
  Its assembly and decoding are not inferred.
- inline_binary_candidate: the exact gate matches and the parser already
  holds decoded bytes. This is a candidate for further investigation only.
- inline_text_unresolved: the exact gate matches but the value is still
  text.

## Deliberate scope limits

This audit mirrors only the AddImagesToDoc MIME gate. It does not cover the
separate EmbedTextToImage path, infer that all images must use this sentinel,
validate image container integrity, identify Writer anchors, or mutate Writer.
A concrete MIME such as image/png being outside this one gate does not mean
it is unused by every other native image workflow.

No production request-path wiring or target-desktop behavior is claimed.
Focused synthetic tests have been authored but not executed here.


## Empty external-parameter presence regression

The metadata-only field payload audit now distinguishes an absent external parameter (`None`) from an explicitly present empty parameter (`""`). The implementation uses an identity-to-None check, not truthiness, and a regression test covers both values. This preserves declaration presence without exposing parameter names or values. Test authored but not executed.
