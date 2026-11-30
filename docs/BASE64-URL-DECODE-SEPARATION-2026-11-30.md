# Base64 versus URL decoding regression — 2026-11-30

The native SetFieldValue path has distinct URL-decoding, Base64-conversion, and
direct-text branches. Linux decoding must continue to select a transform only
from the field's own encryption attribute.

The regression test uses the valid Base64 token +///, whose decoded bytes are
FB FF FF. A URL-decoder would change plus to space and corrupt this token.
The test asserts that the Base64 path returns bytes and preserves those values.

This test does not claim that every Base64 field is an image or that all native
Base64 callers share one output interpretation. The bytes remain opaque until
caller-specific evidence establishes a text or image contract. No production
behavior was changed.
