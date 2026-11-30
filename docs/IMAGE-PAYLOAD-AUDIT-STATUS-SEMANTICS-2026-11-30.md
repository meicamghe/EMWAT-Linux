# Image payload audit status semantics — 2026-11-30

## Why the status was narrowed

The previous audit returned the status valid after recognizing a short magic
prefix and checking the declared MIME type. A prefix match does not establish
that the full PNG/JPEG/GIF/TIFF/BMP container is complete, internally
consistent, or decodable. The status has therefore been renamed to
signature_match.

## Status contract

- signature_match: a known magic prefix was found and the declared MIME is
  compatible (or is the exact image/* sentinel). This is not full format
  validation.
- mimetype_mismatch: a known prefix conflicts with the declared concrete
  MIME type.
- unknown_signature: no supported prefix was recognized.
- external_parameter: the field references a separately supplied method
  parameter; inline bytes are not inspected.
- empty / not_binary: the inline value is empty or remains text.

The audit still does not decode, render, write, or insert images. It does not
inspect container checksums, chunks, dimensions, offsets, or decoder success.
In particular, this change does not establish how signData is assembled.

Focused tests have been updated/added but have not been executed here. No
target-template or offline Almas test is claimed.
