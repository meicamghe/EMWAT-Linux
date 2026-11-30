# Native signature-field exclusion audit — 2026-11-30

## Recovered native behavior

The GetDocFieldIndex path uses System.RegularExpressions.TRegEx.IsMatch
with the case-sensitive pattern:

    ^sign.*end[0-2]?[0-9]?$

Names matching this expression are logged as skipped by native business-field
logic. The input to the regex is the resolved active-field name. Do not assume
that an XML field ID is always identical to that resolved name.

## Linux diagnostic

native_signature_field_audit.py applies the already recovered predicate to
an ordered sequence of resolved active-field names. Its output contains only
the source ordinal and a Boolean exclusion result. It does not expose field
names, values, signature payloads, or binary data.

## Explicit non-conclusions

- This rule identifies an exclusion from the native business-field scan; it
  does not describe signature rendering or image insertion.
- It does not identify signature start/end pairs or establish a concatenation
  grammar for signData.
- It does not prove that every field whose name contains “sign” is a signature
  field.
- It is not connected to production request processing or Writer mutation.

Focused synthetic tests have been authored. They have not been executed in
this environment; no Almas desktop validation or CI run is claimed.
